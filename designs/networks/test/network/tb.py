"""Test bench for the generated network.

Two halves. The first only generates and reads the text back, so it runs
anywhere and is quick. The second builds the generated design with verilator
and runs a real MNIST digit through it, checking the hardware produces exactly
the spikes the integer reference model says it should - for one core per layer,
two, five, and a split that does not divide neatly.

The reference model is the thing worth trusting here: it mirrors decay_calc.sv
and pixel_accumulator.sv arithmetic exactly, and
designs/layers/test/hidden_layer/tb.py pins it against the same record
designs/neurons/neuron/test/neuron_calc/tb.cpp checks the RTL with. So "the
network agrees with the reference" is a statement about the whole chain:
weights split per core, packed, loaded, streamed and integrated.
"""

import sys
import tempfile
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent))

import mnist
import simulate

from designs.layers.hidden_layer import HiddenLayer
from designs.layers.input_layer import InputLayer
from designs.networks.network import (
    CONFIG_FILE,
    GeneratedNetwork,
    Network,
    build_network,
    layers_from_config,
    read_network_config,
)
from lib.config import ConfigError

IN_NEURONS = mnist.PIXELS  # 784
HIDDEN = 64
OUTPUTS = 10
TIMESTEPS = 8

# Core counts worth proving out. 784 splits evenly by 1 and 2; by 5 it does
# not, which is exactly why the input layer pads. The hidden layers get an
# awkward count of their own in the last case: 64 over 7 and 10 over 3.
CORE_CONFIGS = [
    ("one core per layer", [1, 1, 1]),
    ("two cores per layer", [2, 2, 2]),
    ("five cores per layer", [5, 5, 5]),
    ("uneven hidden splits", [2, 7, 3]),
]


def make_network(core_counts, seed: int = 0) -> Network:
    """A small but real network: 784 pixels in, 10 classes out.

    Quantised into the integer ranges the hardware fields actually hold, and
    scaled so every layer genuinely spikes - a network that never fires would
    match its reference trivially and prove nothing.

    The spread is deliberately wide enough that a good fraction of the weights
    come out negative, so the two's complement path is exercised rather than
    just declared. test_the_weights_are_genuinely_signed holds that in place.
    """
    torch.manual_seed(seed)
    network = Network(
        layers=[
            InputLayer(neuron_count=IN_NEURONS, input_range=255),
            HiddenLayer(neuron_count=HIDDEN, sparsity=0.05, in_features=IN_NEURONS),
            HiddenLayer(
                neuron_count=OUTPUTS, sparsity=0.2, in_features=HIDDEN, inhibition=True
            ),
        ],
        core_counts=core_counts,
    ).to("cpu")

    with torch.no_grad():
        for layer in network.layers[1:]:
            layer.linear.weights.data = (layer.linear.weights * 600).round() + 8
            # Scaled hard enough to actually round to something: at the
            # default init a bias is about 0.03, so a small factor rounded
            # every one of them to zero and the signed bias path went
            # completely untested. It hid a real bug.
            layer.linear.biases.data = (layer.linear.biases * 200).round()
            layer.neuron.gate.data = (layer.neuron.gate * 6).round()
            layer.neuron.threshold.data = (layer.neuron.threshold * 60).round() + 30
            layer.neuron.decay.data = (layer.neuron.decay * 4).round() + 1
            layer.neuron.refractory_power.data = (
                layer.neuron.refractory_power * 4
            ).round() + 1
            layer.inhib.data = (layer.inhib * 10).round()

    return network


class TestCoreCounts(unittest.TestCase):
    """The network hands core counts down; each layer decides what to do."""

    def test_one_number_applies_to_every_layer(self):
        network = make_network(2)
        self.assertEqual(network.core_counts, [2, 2, 2])

    def test_a_list_gives_each_layer_its_own(self):
        network = make_network([1, 4, 5])
        self.assertEqual(network.core_counts, [1, 4, 5])

    def test_rejects_the_wrong_number_of_counts(self):
        network = make_network(1)
        with self.assertRaises(ValueError):
            network.set_core_counts([1, 2])

    def test_layers_interpret_their_count_themselves(self):
        network = make_network([5, 7, 3])
        # The input layer pads 784 up to 785 so 5 cores divide it.
        self.assertEqual(network.input_layer.neurons_per_core, 157)
        self.assertEqual(network.input_layer.padded_neuron_count, 785)
        # The hidden layers just share the remainder out.
        self.assertEqual(network.layers[1].neurons_per_core, [10, 9, 9, 9, 9, 9, 9])
        self.assertEqual(network.layers[2].neurons_per_core, [4, 3, 3])

    def test_core_counts_can_change_after_construction(self):
        network = make_network(1)
        network.set_core_counts([2, 4, 2])
        self.assertEqual(network.core_counts, [2, 4, 2])


def strip_comments(source: str) -> str:
    """Drop // comments, so prose about genvar is not mistaken for genvar."""
    return "\n".join(line.split("//", 1)[0] for line in source.splitlines())


def assert_no_generate_loop(case: unittest.TestCase, path: Path) -> None:
    code = strip_comments(path.read_text())
    for banned in ("genvar", "generate", "endgenerate"):
        case.assertNotIn(banned, code, f"{path.name} uses {banned}")


class TestSignedWeights(unittest.TestCase):
    """Negative weights live in the same field, in two's complement.

    The packing is unchanged - a weight is still 8 bits - so the only thing
    that differs is that the top bit now carries the sign, at the cost of one
    bit of magnitude.
    """

    def test_the_weights_are_genuinely_signed(self):
        # If this stops holding, every hardware comparison below is still
        # passing but has quietly stopped covering the signed path.
        network = make_network([1, 1, 1])
        for index, layer in enumerate(network.layers[1:], start=1):
            weights = [
                weight
                for record in layer._neuron_data()
                for _, weight in record.synapses
            ]
            with self.subTest(layer=index):
                self.assertTrue(any(weight < 0 for weight in weights))
                self.assertTrue(any(weight > 0 for weight in weights))

    def test_negative_weights_round_trip_through_the_file(self):
        network = make_network([1, 1, 1])
        layer = network.layers[1]
        width = HiddenLayer.B_WEIGHT

        for record in layer._neuron_data()[:8]:
            words = layer._memory_addresses(record)
            pairs = record.synapses or [(0, 0)]
            for i in range(0, len(pairs), 2):
                word = words[3 + i // 2]
                stored = (word >> 28) & ((1 << width) - 1)
                # Decode the field the way decay_proto sign extends it.
                if stored >= 1 << (width - 1):
                    stored -= 1 << width
                self.assertEqual(stored, pairs[i][1])

    def test_the_biases_are_genuinely_signed(self):
        # decay_calc mixes the bias into an expression with the gate and the
        # threshold. Those arrive unsigned, and in SystemVerilog one unsigned
        # operand makes the whole expression unsigned - at which point the
        # bias is zero extended and -5 is read as +4091. Nothing catches that
        # unless the biases are actually negative.
        network = make_network([1, 1, 1])
        for index, layer in enumerate(network.layers[1:], start=1):
            biases = [record.bias for record in layer._neuron_data()]
            with self.subTest(layer=index):
                self.assertTrue(any(bias < 0 for bias in biases))
                self.assertTrue(any(bias > 0 for bias in biases))

    def test_negative_biases_are_stored_in_twos_complement(self):
        network = make_network([1, 1, 1])
        layer = network.layers[1]
        for record in layer._neuron_data():
            if record.bias < 0:
                word = layer._memory_addresses(record)[2]
                stored = (word >> 24) & 0xFFF
                self.assertEqual(stored, record.bias & 0xFFF)
                return
        self.fail("no negative bias to check")

    def test_the_field_width_did_not_change(self):
        # The ask was explicitly to keep the layout and spend a bit of
        # magnitude instead, so a weight word is still 36 bits of
        # weight/index/weight/index.
        self.assertEqual(HiddenLayer.B_WEIGHT, 8)
        self.assertEqual(HiddenLayer.B_INDEX, 10)
        self.assertEqual(
            2 * (HiddenLayer.B_WEIGHT + HiddenLayer.B_INDEX), HiddenLayer.B_ENTRY
        )

    def test_quantisation_saturates_at_the_signed_limits(self):
        self.assertEqual(HiddenLayer.clamp_signed(1000, 8), 127)
        self.assertEqual(HiddenLayer.clamp_signed(-1000, 8), -128)
        self.assertEqual(HiddenLayer.clamp_signed(-1, 8), -1)


class TestGeneration(unittest.TestCase):
    """What lands on disk, without going near verilator."""

    def generate(self, core_counts, directory) -> GeneratedNetwork:
        return make_network(core_counts).generate_network(Path(directory), "network")

    def test_writes_a_module_per_layer_and_a_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            network = make_network([1, 2, 2])
            generated = network.generate_network(Path(tmp), "network")

            self.assertTrue(generated.network.exists())
            self.assertEqual(len(generated.layers), 3)
            for index, (layer, path) in enumerate(
                zip(network.interface.layers, generated.layers)
            ):
                self.assertTrue(path.exists())
                module = layer.module_name(index)
                self.assertIn(f"module {module}", path.read_text())
                # Named after the module it holds, because that is how both
                # verilator's library search and Quartus find it.
                self.assertEqual(path.stem, module)

    def test_nothing_generated_uses_a_generate_loop(self):
        # Quartus will not elaborate genvar, so every repeated instance has to
        # be written out by the python side instead.
        with tempfile.TemporaryDirectory() as tmp:
            generated = self.generate([5, 5, 5], tmp)

            for path in [generated.network, *generated.layers]:
                assert_no_generate_loop(self, Path(path))

    def test_hand_written_rtl_is_free_of_generate_loops_too(self):
        for path in make_network(1).source_files():
            assert_no_generate_loop(self, path)

    def test_every_core_is_written_out_individually(self):
        with tempfile.TemporaryDirectory() as tmp:
            network = make_network([5, 7, 3])
            generated = network.generate_network(Path(tmp), "network")

            # The input layer's cores, then each hidden layer's.
            self.assertEqual(generated.layers[0].read_text().count(") core_"), 5)
            self.assertEqual(generated.layers[1].read_text().count(") core_"), 7)
            self.assertEqual(generated.layers[2].read_text().count(") core_"), 3)

    def test_weights_are_split_per_core(self):
        with tempfile.TemporaryDirectory() as tmp:
            generated = self.generate([1, 3, 2], tmp)

            # The input layer shares one pixel buffer, the hidden layers get
            # one weight file each per core.
            self.assertEqual([len(files) for files in generated.weights], [1, 3, 2])
            for files in generated.weights:
                for path in files:
                    self.assertTrue(path.exists())
                    self.assertGreater(len(path.read_text().splitlines()), 0)

    def test_core_weight_files_match_the_addr_counts_in_the_rtl(self):
        # A core whose bram is built with the wrong ADDR_COUNT reads past its
        # own records into whatever follows.
        with tempfile.TemporaryDirectory() as tmp:
            network = make_network([1, 3, 2])
            generated = network.generate_network(Path(tmp), "network")

            for index, layer in enumerate(network.layers[1:], start=1):
                source = generated.layers[index].read_text()
                counts = layer.core_address_counts()
                on_disk = [
                    len(path.read_text().splitlines())
                    for path in generated.weights[index]
                ]
                self.assertEqual(counts, on_disk, f"layer {index}")
                for count in counts:
                    self.assertIn(f".ADDR_COUNT({count}),", source)

    def test_layers_are_chained_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.generate([1, 1, 1], tmp).network.read_text()

            self.assertIn(".sINs(layer_0_spikes)", source)
            self.assertIn(".sINs(layer_1_spikes)", source)
            self.assertIn("assign sOUTs = layer_2_spikes;", source)

    def test_exposes_the_image_refresh_path(self):
        # This is how the host reprograms the image being evaluated.
        with tempfile.TemporaryDirectory() as tmp:
            generated = self.generate([1, 1, 1], tmp)
            source = generated.network.read_text()

            self.assertIn("input logic load_start,", source)
            self.assertIn("input logic load_valid,", source)
            self.assertIn(
                f"input logic [{generated.address_width - 1}:0] load_data,", source
            )
            self.assertIn("output logic load_ready,", source)
            self.assertIn("output logic image_valid,", source)
            self.assertIn(".load_data(load_data)", source)

    def test_will_not_run_before_an_image_is_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.generate([1, 1, 1], tmp).network.read_text()
            self.assertIn("if (start && layers_idle && image_valid)", source)

    def test_reports_the_refresh_contract_back_to_the_host(self):
        # image_words / address_width are what a host program has to push
        # through load_data, so they must follow the input layer's packing.
        with tempfile.TemporaryDirectory() as tmp:
            network = make_network([5, 1, 1])
            generated = network.generate_network(Path(tmp), "network")

            pixels, _ = [0] * IN_NEURONS, 0
            self.assertEqual(generated.address_width, 40)
            self.assertEqual(generated.image_words, 157)
            self.assertEqual(
                len(network.input_layer.encode_image(pixels)), generated.image_words
            )
            self.assertEqual(generated.output_neurons, OUTPUTS)

    def test_generated_sources_are_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            generated = self.generate([1, 1, 1], tmp)
            for directory in generated.include_dirs:
                self.assertTrue(Path(directory).is_dir(), directory)


class TestMnistImage(unittest.TestCase):
    """A real digit, all the way through the host side packing."""

    def setUp(self):
        try:
            self.pixels, self.label = mnist.load(0)
        except mnist.Unavailable as error:
            self.skipTest(str(error))

    def test_the_digit_is_a_real_image(self):
        self.assertEqual(len(self.pixels), IN_NEURONS)
        self.assertTrue(all(0 <= pixel <= 255 for pixel in self.pixels))
        self.assertGreater(sum(self.pixels), 0)
        self.assertEqual(max(self.pixels), 255)

    def test_packs_to_one_word_per_address_for_any_core_count(self):
        for _, core_counts in CORE_CONFIGS:
            network = make_network(core_counts)
            layer = network.input_layer
            with self.subTest(cores=core_counts[0]):
                words = layer.encode_image(self.pixels)
                self.assertEqual(len(words), layer.neurons_per_core)
                for word in words:
                    self.assertLess(word, 1 << layer.interface.address_width)

    def test_packing_keeps_every_pixel(self):
        # Unpack the interleaved words again and the image should come back,
        # padding aside. If this drifts the network reads a scrambled digit.
        network = make_network([5, 1, 1])
        layer = network.input_layer
        words = layer.encode_image(self.pixels)

        depth = layer.interface.data_depth
        pad = layer.interface.address_width - layer.core_count * depth
        mask = (1 << depth) - 1

        recovered = [0] * layer.padded_neuron_count
        for address, word in enumerate(words):
            for core in range(layer.core_count):
                pixel = (word >> (pad + core * depth)) & mask
                recovered[core * layer.neurons_per_core + address] = pixel

        self.assertEqual(recovered[: IN_NEURONS], self.pixels)
        self.assertEqual(recovered[IN_NEURONS:], [0] * layer.padding)

    def test_brightness_drives_the_firing_rate(self):
        network = make_network([1, 1, 1])
        layer = network.input_layer
        padded = layer.pad_pixels(self.pixels)

        counts = [0] * len(padded)
        state = None
        for _ in range(TIMESTEPS):
            spikes, state = layer.reference_step(padded, state)
            counts = [total + spike for total, spike in zip(counts, spikes)]

        brightest = max(range(IN_NEURONS), key=lambda n: self.pixels[n])
        self.assertEqual(counts[brightest], TIMESTEPS)
        for neuron in range(IN_NEURONS):
            if self.pixels[neuron] == 0:
                self.assertEqual(counts[neuron], 0)

    def test_the_reference_network_produces_a_classification(self):
        network = make_network([1, 1, 1])
        history = network.reference_run(self.pixels, TIMESTEPS)

        self.assertEqual(len(history), TIMESTEPS)
        for step in history:
            self.assertEqual(len(step), OUTPUTS)
        self.assertIn(Network.classify(history), range(OUTPUTS))

    def test_a_different_image_gives_a_different_answer(self):
        # Guards against a network that ignores its input entirely, which
        # would otherwise sail through the hardware comparison.
        network = make_network([1, 1, 1])
        blank = network.reference_run([0] * IN_NEURONS, TIMESTEPS)
        digit = network.reference_run(self.pixels, TIMESTEPS)
        self.assertNotEqual(blank, digit)


@unittest.skipUnless(simulate.available(), "verilator is not installed")
class TestAgainstHardware(unittest.TestCase):
    """Simulate the generated design and hold it to the reference model.

    Every core count is checked on the same real MNIST digit, so a difference
    between them can only come from the splitting.
    """

    @classmethod
    def setUpClass(cls):
        try:
            cls.pixels, cls.label = mnist.load(0)
        except mnist.Unavailable as error:
            raise unittest.SkipTest(str(error)) from error

    def simulate(self, core_counts, directory, timesteps=TIMESTEPS):
        network = make_network(core_counts)
        generated = network.generate_network(Path(directory), "network")
        executable = simulate.build(generated, Path(directory) / "build")
        words = network.input_layer.encode_image(self.pixels)
        spikes = simulate.run(
            executable,
            words,
            timesteps,
            generated.address_width,
            Path(directory) / "run",
        )
        hardware = [simulate.to_bits(word, OUTPUTS) for word in spikes]
        return network, hardware

    def test_hardware_matches_the_reference(self):
        for name, core_counts in CORE_CONFIGS:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                network, hardware = self.simulate(core_counts, tmp)
                reference = network.reference_run(self.pixels, TIMESTEPS)

                self.assertEqual(len(hardware), TIMESTEPS)
                self.assertEqual(hardware, reference)

    def test_the_network_actually_spikes(self):
        # A silent network would match its reference for the wrong reason, so
        # check there is something to compare in the first place.
        with tempfile.TemporaryDirectory() as tmp:
            network, hardware = self.simulate([1, 1, 1], tmp)

            self.assertGreater(sum(sum(step) for step in hardware), 0)

            # ... and that the layers in between are carrying traffic too.
            layer = network.input_layer
            padded = layer.pad_pixels(self.pixels)
            state = hidden_state = None
            hidden_total = 0
            for _ in range(TIMESTEPS):
                spikes, state = layer.reference_step(padded, state)
                hidden, hidden_state = network.layers[1].reference_step(
                    spikes[:IN_NEURONS], hidden_state
                )
                hidden_total += sum(hidden)
            self.assertGreater(hidden_total, 0)

    def test_every_core_count_classifies_the_digit_the_same_way(self):
        # Splitting a layer over more cores is a packaging decision; it must
        # not change what the network computes.
        answers = {}
        for name, core_counts in CORE_CONFIGS:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                _, hardware = self.simulate(core_counts, tmp)
                answers[name] = Network.classify(hardware)

        self.assertEqual(len(set(answers.values())), 1, answers)

    def test_reprogramming_the_image_changes_the_answer(self):
        # The whole point of the refresh path: the host can cycle images
        # without rebuilding anything.
        with tempfile.TemporaryDirectory() as tmp:
            network = make_network([2, 2, 2])
            generated = network.generate_network(Path(tmp), "network")
            executable = simulate.build(generated, Path(tmp) / "build")

            layer = network.input_layer
            digit = simulate.run(
                executable,
                layer.encode_image(self.pixels),
                TIMESTEPS,
                generated.address_width,
                Path(tmp) / "digit",
            )
            blank = simulate.run(
                executable,
                layer.encode_image([0] * IN_NEURONS),
                TIMESTEPS,
                generated.address_width,
                Path(tmp) / "blank",
            )

            self.assertNotEqual(digit, blank)
            self.assertEqual(
                [simulate.to_bits(word, OUTPUTS) for word in blank],
                network.reference_run([0] * IN_NEURONS, TIMESTEPS),
            )


class TestConfigFile(unittest.TestCase):
    """The shipped config has to describe the built-in default exactly.

    If these drift, a run that passes --network-config quietly builds a
    different network from one that does not, and the first sign of it is a
    board that disagrees with the host.
    """

    @staticmethod
    def shape(network):
        return [
            (type(layer).__name__, layer.interface.neuron_count)
            for layer in network.interface.layers
        ]

    def test_the_shipped_config_matches_the_built_in_default(self):
        self.assertEqual(
            self.shape(Network()),
            self.shape(Network.from_config(CONFIG_FILE)),
        )

    def test_in_features_are_taken_from_the_previous_layer(self):
        configured = Network.from_config(CONFIG_FILE)
        widths = [
            getattr(layer.interface, "in_features", None)
            for layer in configured.interface.layers
        ]
        default = [
            getattr(layer.interface, "in_features", None)
            for layer in Network().interface.layers
        ]
        self.assertEqual(widths, default)

    def test_inhibition_survives_the_round_trip(self):
        self.assertEqual(
            [l.interface.inhibition for l in Network.from_config(CONFIG_FILE).interface.layers],
            [l.interface.inhibition for l in Network().interface.layers],
        )

    def test_core_counts_given_explicitly_beat_the_file(self):
        self.assertEqual(Network.from_config(CONFIG_FILE, core_counts=3).core_counts,
                         [3, 3, 3, 3])

    def test_build_network_without_a_config_is_the_default(self):
        self.assertEqual(self.shape(build_network()), self.shape(Network()))

    def test_the_config_carries_no_unknown_settings(self):
        # read_network_config raises on anything it does not recognise, so
        # this fails the moment the file and the loader disagree.
        config = read_network_config(CONFIG_FILE)
        self.assertEqual(config.name, "network")
        self.assertEqual(len(config.layers), 4)


class TestConfigErrors(unittest.TestCase):
    """A config file that is wrong should say so, not quietly do something else."""

    def build(self, layers):
        return layers_from_config(layers)

    def test_an_unknown_layer_option_is_rejected(self):
        with self.assertRaises(ConfigError) as caught:
            self.build([{"type": "input", "neuron-count": 8, "sparsity": 0.1}])
        self.assertIn("sparsity", str(caught.exception))

    def test_an_unknown_layer_type_is_rejected(self):
        with self.assertRaises(ConfigError):
            self.build([{"type": "output", "neuron-count": 8}])

    def test_a_hidden_layer_first_needs_explicit_in_features(self):
        with self.assertRaises(ConfigError) as caught:
            self.build([{"type": "hidden", "neuron-count": 8, "sparsity": 0.1}])
        self.assertIn("in-features", str(caught.exception))

    def test_a_missing_neuron_count_is_rejected(self):
        with self.assertRaises(ConfigError):
            self.build([{"type": "input", "input-range": 255}])

    def test_an_empty_layer_list_is_rejected(self):
        with self.assertRaises(ConfigError):
            self.build([])

    def test_layers_chain_their_widths(self):
        layers = self.build([
            {"type": "input", "neuron-count": 16, "input-range": 255},
            {"type": "hidden", "neuron-count": 8, "sparsity": 0.5},
            {"type": "hidden", "neuron-count": 4, "sparsity": 0.5},
        ])
        self.assertEqual([l.interface.in_features for l in layers], [16, 16, 8])


if __name__ == "__main__":
    unittest.main()
