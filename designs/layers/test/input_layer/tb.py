import tempfile
import unittest
from pathlib import Path

import torch

from designs.layers.input_layer import InputLayer, InputLayerInterface

NEURON_COUNT = 4
INPUT_RANGE = 255
TIME_STEPS = 8

# Matches designs/layers/test/input_layer/tb.cpp so the software model and the
# RTL are checked against the same image.
IMAGE = [255, 128, 0, 64]


def make_layer(**overrides):
    kwargs = {
        "neuron_count": NEURON_COUNT,
        "input_range": INPUT_RANGE,
        "inhibition": False,
    } | overrides
    # Pin to cpu so the tests run the same with and without CUDA
    # (MaskedLinear puts its parameters on cuda when available).
    return InputLayer(**kwargs).to("cpu")


class TestConstructor(unittest.TestCase):
    def test_interface(self):
        layer = make_layer()
        self.assertIsInstance(layer.interface, InputLayerInterface)
        self.assertEqual(layer.interface.neuron_count, NEURON_COUNT)
        self.assertEqual(layer.interface.input_value_range, INPUT_RANGE)
        self.assertEqual(layer.interface.sparsity, 1)
        self.assertEqual(layer.linear.in_features, NEURON_COUNT)
        self.assertEqual(layer.linear.out_features, NEURON_COUNT)

    def test_threshold_is_the_brightest_pixel(self):
        layer = make_layer()
        self.assertEqual(layer.threshold, INPUT_RANGE)

    def test_neurons_per_core(self):
        layer = make_layer(core_count=2)
        self.assertEqual(layer.neurons_per_core, NEURON_COUNT // 2)

    def test_cores_that_do_not_divide_are_padded_up(self):
        # Every core has to own the same number of neurons because they share
        # one pixel buffer, so rather than refusing an awkward core count the
        # layer builds a few extra neurons and feeds them dark pixels.
        layer = make_layer(core_count=3)
        self.assertEqual(layer.neurons_per_core, 2)
        self.assertEqual(layer.padded_neuron_count, 6)
        self.assertEqual(layer.padding, 2)
        # The layer still presents one output per real pixel.
        self.assertEqual(layer.interface.neuron_count, NEURON_COUNT)

    def test_padding_pixels_are_dark(self):
        layer = make_layer(core_count=3)
        padded = layer.pad_pixels(IMAGE)
        self.assertEqual(padded, IMAGE + [0, 0])

    def test_padding_neurons_never_fire(self):
        layer = make_layer(core_count=3)
        spikes, _ = layer.reference_step(layer.pad_pixels([255] * NEURON_COUNT))
        self.assertEqual(spikes[NEURON_COUNT:], [0, 0])

    def test_address_widens_when_the_cores_will_not_fit(self):
        # 5 cores of 8 bit pixels need 40 bits, more than the 36 bit default.
        layer = make_layer(neuron_count=20, core_count=5)
        self.assertEqual(layer.interface.address_width, 40)
        self.assertEqual(len(layer.encode_image([1] * 20)), 4)

    def test_rejects_impossible_core_counts(self):
        with self.assertRaises(ValueError):
            make_layer(core_count=0)
        with self.assertRaises(ValueError):
            # More cores than pixels would leave a core with nothing to do.
            make_layer(core_count=NEURON_COUNT + 1)

    def test_core_count_can_change_after_construction(self):
        layer = make_layer(neuron_count=12)
        layer.set_core_count(5)
        self.assertEqual(layer.neurons_per_core, 3)
        self.assertEqual(layer.padded_neuron_count, 15)
        self.assertEqual(layer.padding, 3)

    def test_no_inhibition_is_zero_matrix(self):
        layer = make_layer()
        self.assertTrue(torch.all(layer.inhib == 0))

    def test_inhibition_has_zero_diagonal(self):
        layer = make_layer(inhibition=True)
        self.assertTrue(torch.all(layer.inhib.diagonal() == 0))


class TestForward(unittest.TestCase):
    """The software twin of pixel_accumulator.sv: accumulate, fire, subtract."""

    def test_below_threshold_does_not_fire(self):
        layer = make_layer()
        pixels = torch.tensor([[128.0, 64.0, 0.0, 1.0]])
        state = torch.zeros(1, NEURON_COUNT)

        spikes, new_state = layer(pixels, state)

        self.assertTrue(torch.all(spikes == 0))
        self.assertTrue(torch.equal(new_state, pixels))

    def test_brightest_pixel_fires_immediately(self):
        layer = make_layer()
        pixels = torch.tensor([[255.0, 0.0, 0.0, 0.0]])
        state = torch.zeros(1, NEURON_COUNT)

        spikes, new_state = layer(pixels, state)

        self.assertEqual(spikes[0, 0].item(), 1)
        self.assertEqual(new_state[0, 0].item(), 0)

    def test_reset_is_by_subtraction(self):
        layer = make_layer()
        pixels = torch.tensor([[128.0, 0.0, 0.0, 0.0]])
        state = torch.tensor([[128.0, 0.0, 0.0, 0.0]])

        spikes, new_state = layer(pixels, state)

        self.assertEqual(spikes[0, 0].item(), 1)
        # 256 - 255, carried forward rather than thrown away.
        self.assertEqual(new_state[0, 0].item(), 1)

    def test_firing_rate_tracks_brightness(self):
        # Same expectation as the RTL test bench: over 8 timesteps a full pixel
        # fires every step, a half pixel every other, a quarter every fourth.
        layer = make_layer()
        pixels = torch.tensor([[255.0, 128.0, 0.0, 64.0]])
        state = torch.zeros(1, NEURON_COUNT)

        counts = torch.zeros(NEURON_COUNT)
        for _ in range(TIME_STEPS):
            spikes, state = layer(pixels, state)
            counts += spikes[0]

        self.assertEqual(counts.tolist(), [8.0, 4.0, 0.0, 2.0])

    def test_matches_the_rtl_first_four_timesteps(self):
        # designs/layers/test/input_layer/tb.cpp asserts exactly this sequence.
        layer = make_layer()
        pixels = torch.tensor([[255.0, 128.0, 0.0, 64.0]])
        state = torch.zeros(1, NEURON_COUNT)

        expected = [
            [1.0, 0.0, 0.0, 0.0],
            [1.0, 1.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 0.0],
            [1.0, 1.0, 0.0, 1.0],
        ]
        for step, want in enumerate(expected):
            spikes, state = layer(pixels, state)
            with self.subTest(timestep=step + 1):
                self.assertEqual(spikes[0].tolist(), want)


class TestEncodeImage(unittest.TestCase):
    def test_packs_for_the_pixel_buffer(self):
        layer = make_layer(core_count=2)

        words = layer.encode_image(IMAGE)

        # Same layout the RTL slices: | core 1 | core 0 | 20 packing bits |
        self.assertEqual(words, [(255 << 20) | (0 << 28), (128 << 20) | (64 << 28)])

    def test_accepts_a_nested_image(self):
        layer = make_layer(core_count=2)
        self.assertEqual(layer.encode_image([[255, 128], [0, 64]]),
                         layer.encode_image(IMAGE))

    def test_accepts_a_tensor(self):
        layer = make_layer(core_count=2)
        self.assertEqual(
            layer.encode_image(torch.tensor(IMAGE)), layer.encode_image(IMAGE)
        )

    def test_clamps_out_of_range_pixels(self):
        layer = make_layer(core_count=1)
        words = layer.encode_image([300, -5, 0, 0])
        # 300 clamps to 255 and -5 to 0.
        self.assertEqual(words[0] >> 28, 255)
        self.assertEqual(words[1] >> 28, 0)

    def test_rejects_the_wrong_pixel_count(self):
        layer = make_layer()
        with self.assertRaises(ValueError):
            layer.encode_image([1, 2, 3])


class TestGeneration(unittest.TestCase):
    def test_weight_file_is_a_blank_image(self):
        layer = make_layer(core_count=2)
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "layer_0.hex"
            layer.create_weight_file(export)
            lines = export.read_text().splitlines()

        self.assertEqual(len(lines), layer.neurons_per_core)
        for line in lines:
            self.assertEqual(len(line), 9)
            self.assertEqual(int(line, 16), 0)

    def test_layer_file_pins_the_parameters(self):
        layer = make_layer(core_count=2)
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "layer_0.sv"
            layer.create_layer_file(export, layer_index=0)
            source = export.read_text()

        self.assertIn("module layer_0", source)
        self.assertIn("input_layer #(", source)
        self.assertIn(f".NEURON_COUNT({NEURON_COUNT})", source)
        self.assertIn(".CORE_COUNT(2)", source)
        self.assertIn(f".THRESHOLD({INPUT_RANGE})", source)
        self.assertIn("endmodule", source)

    def test_wrapper_hides_the_padding_neurons(self):
        # The instance is built with the padded count, but the module the
        # network sees still has exactly one output per real pixel.
        layer = make_layer(core_count=3)
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "layer_0.sv"
            layer.create_layer_file(export, layer_index=0)
            source = export.read_text()

        self.assertIn(f"output logic [{NEURON_COUNT - 1}:0] sOUTs", source)
        self.assertIn(f".NEURON_COUNT({layer.padded_neuron_count})", source)
        self.assertIn(f"logic [{layer.padded_neuron_count - 1}:0] padded_sOUTs;", source)
        self.assertIn(f"assign sOUTs = padded_sOUTs[{NEURON_COUNT - 1}:0];", source)

    def test_blank_image_covers_the_padded_buffer(self):
        layer = make_layer(core_count=3)
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "layer_0.hex"
            layer.create_weight_file(export)
            lines = export.read_text().splitlines()
        self.assertEqual(len(lines), layer.neurons_per_core)

    def test_split_weights_writes_one_shared_image(self):
        # Every core reads the same pixel buffer, so unlike a hidden layer
        # there is nothing to cut up.
        layer = make_layer(core_count=2)
        with tempfile.TemporaryDirectory() as tmp:
            paths = layer.split_weights(Path(tmp), layer_index=0)
            self.assertEqual(len(paths), 1)
            self.assertEqual(paths[0].name, "image.memh")
            self.assertEqual(paths[0].parent.name, "layer_0")

    def test_hookup_brings_the_refresh_path_to_the_top(self):
        layer = make_layer(core_count=2)
        hookup = layer.instantiate_layer(index=0)

        self.assertEqual(hookup.spikes, "layer_0_spikes")
        self.assertIn(".load_start(load_start)", hookup.instantiation)
        self.assertIn(".image_valid(image_valid)", hookup.instantiation)
        ports = "\n".join(hookup.top_ports)
        self.assertIn("input logic load_start,", ports)
        self.assertIn("output logic image_valid,", ports)
        self.assertIn(
            f"input logic [{layer.interface.address_width - 1}:0] load_data,", ports
        )


class TestLatencyEncode(unittest.TestCase):
    def test_shape(self):
        layer = make_layer()
        intensity = torch.rand(1, NEURON_COUNT)

        spikes = layer.latency_encode(intensity, TIME_STEPS)

        self.assertEqual(spikes.shape, (TIME_STEPS, 1, NEURON_COUNT))

    def test_each_neuron_spikes_exactly_once(self):
        layer = make_layer()
        intensity = torch.rand(1, NEURON_COUNT)

        spikes = layer.latency_encode(intensity, TIME_STEPS)

        self.assertTrue(torch.all(spikes.sum(dim=0) == 1))

    def test_important_input_spikes_early(self):
        layer = make_layer()
        intensity = torch.tensor([[1.0, 0.5, 0.0]])

        spikes = layer.latency_encode(intensity, TIME_STEPS)

        spike_times = spikes.argmax(dim=0)
        self.assertEqual(spike_times[0, 0].item(), 0)
        self.assertEqual(spike_times[0, 1].item(), TIME_STEPS // 2)
        self.assertEqual(spike_times[0, 2].item(), TIME_STEPS - 1)


if __name__ == "__main__":
    unittest.main()
