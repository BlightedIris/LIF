import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import torch

from designs.layers.hidden_layer import HiddenLayer, HiddenLayerInterface, TooManySources

IN_FEATURES = 6
NEURON_COUNT = 4
SPARSITY = 0.5


def make_layer(**overrides):
    kwargs = {
        "neuron_count": NEURON_COUNT,
        "sparsity": SPARSITY,
        "in_features": IN_FEATURES,
    } | overrides
    # Pin to cpu so the tests run the same with and without CUDA
    # (MaskedLinear puts its parameters on cuda when available).
    return HiddenLayer(**kwargs).to("cpu")


class TestConstructor(unittest.TestCase):
    def test_interface(self):
        layer = make_layer()
        self.assertIsInstance(layer.interface, HiddenLayerInterface)
        self.assertEqual(layer.interface.neuron_count, NEURON_COUNT)
        self.assertEqual(layer.interface.in_features, IN_FEATURES)
        self.assertEqual(layer.interface.sparsity, SPARSITY)
        self.assertFalse(layer.interface.inhibition)
        self.assertEqual(layer.linear.in_features, IN_FEATURES)
        self.assertEqual(layer.linear.out_features, NEURON_COUNT)

    def test_no_inhibition_is_zero_matrix(self):
        layer = make_layer()
        self.assertEqual(layer.inhib.shape, (NEURON_COUNT, NEURON_COUNT))
        self.assertTrue(torch.all(layer.inhib == 0))
        self.assertFalse(layer.inhib.requires_grad)

    def test_inhibition_has_zero_diagonal(self):
        layer = make_layer(inhibition=True)
        self.assertEqual(layer.inhib.shape, (NEURON_COUNT, NEURON_COUNT))
        self.assertTrue(torch.all(layer.inhib.diagonal() == 0))
        self.assertTrue(torch.all(layer.inhib >= 0))


class TestForward(unittest.TestCase):
    def test_output_shapes(self):
        layer = make_layer()
        spikes = torch.zeros(1, IN_FEATURES)
        state = torch.zeros(1, NEURON_COUNT)

        out_spikes, new_potential = layer(spikes, state)

        self.assertEqual(out_spikes.shape, (1, NEURON_COUNT))
        self.assertEqual(new_potential.shape, (1, NEURON_COUNT))

    def test_spikes_are_binary(self):
        layer = make_layer()
        spikes = torch.ones(1, IN_FEATURES)
        state = torch.zeros(1, NEURON_COUNT)

        out_spikes, _ = layer(spikes, state)

        self.assertTrue(torch.all((out_spikes == 0) | (out_spikes == 1)))

    def test_consecutive_steps(self):
        # Second call goes through the stored prev_spikes path.
        layer = make_layer(inhibition=True)
        spikes = torch.ones(1, IN_FEATURES)
        state = torch.zeros(1, NEURON_COUNT)

        out_spikes, new_potential = layer(spikes, state)
        out_spikes, new_potential = layer(spikes, new_potential)

        self.assertEqual(out_spikes.shape, (1, NEURON_COUNT))
        self.assertEqual(new_potential.shape, (1, NEURON_COUNT))


class TestCoreSplit(unittest.TestCase):
    """How a layer shares its neurons out over its cores.

    Nothing here has to divide neatly: a hidden layer hands the remainder to
    the first cores, so the widest core is at most one neuron bigger than the
    narrowest.
    """

    def test_default_is_one_core(self):
        self.assertEqual(make_layer().core_count, 1)
        self.assertEqual(make_layer().neurons_per_core, [NEURON_COUNT])

    def test_even_split(self):
        layer = make_layer(neuron_count=10, core_count=5)
        self.assertEqual(layer.neurons_per_core, [2, 2, 2, 2, 2])
        self.assertEqual(
            layer.core_ranges, [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10)]
        )

    def test_uneven_split_gives_the_remainder_to_the_first_cores(self):
        layer = make_layer(neuron_count=10, core_count=3)
        self.assertEqual(layer.neurons_per_core, [4, 3, 3])
        self.assertEqual(layer.core_ranges, [(0, 4), (4, 7), (7, 10)])

    def test_split_covers_every_neuron_exactly_once(self):
        for cores in range(1, 8):
            layer = make_layer(neuron_count=7, core_count=cores)
            covered = [n for start, stop in layer.core_ranges for n in range(start, stop)]
            self.assertEqual(covered, list(range(7)), f"{cores} cores")

    def test_set_core_count_after_construction(self):
        layer = make_layer(neuron_count=10)
        layer.set_core_count(4)
        self.assertEqual(layer.core_count, 4)
        self.assertEqual(layer.neurons_per_core, [3, 3, 2, 2])

    def test_rejects_impossible_core_counts(self):
        with self.assertRaises(ValueError):
            make_layer(neuron_count=4, core_count=0)
        with self.assertRaises(ValueError):
            # A core with no neurons would build a zero-width memory.
            make_layer(neuron_count=4, core_count=5)


class TestCreateWeightFile(unittest.TestCase):
    """The packing must match decay_proto.sv's protocol contract:
    word 0: { potential(24), pad, synapse_count(12) }
    word 1: { gate(18), threshold(18) }
    word 2: { bias(12), decay(12), refractory_period(12) }
    word 3+: { weight(8), index(10), weight(8), index(10) }
    """

    def setUp(self):
        self.layer = make_layer(neuron_count=2)
        with torch.no_grad():
            # Open the mask right up: this test is about the packing, and the
            # random connection mask would otherwise decide which synapses
            # survive.
            self.layer.linear.mask.fill_(1.0)
            self.layer.linear.weights.zero_()
            # neuron 0: 3 synapses -> 2 weight words (last one padded)
            self.layer.linear.weights[0, 1] = 10
            self.layer.linear.weights[0, 4] = 20
            self.layer.linear.weights[0, 5] = 30
            # neuron 1: 2 synapses -> 1 weight word
            self.layer.linear.weights[1, 0] = 5
            self.layer.linear.weights[1, 2] = 7

            self.layer.linear.biases.zero_()
            self.layer.linear.biases[0] = 3
            self.layer.linear.biases[1] = 4

            self.layer.neuron.gate.data = torch.tensor([7.0, 8.0])
            self.layer.neuron.threshold.data = torch.tensor([100.0, 200.0])
            self.layer.neuron.decay.data = torch.tensor([3.0, 2.0])
            self.layer.neuron.refractory_power.data = torch.tensor([1.0, 2.0])

    def write_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "weights.memh"
            self.layer.create_weight_file(export)
            lines = export.read_text().splitlines()
        return lines

    def test_word_count_and_format(self):
        lines = self.write_words()
        # 3 header words per neuron + ceil(synapses / 2) weight words
        self.assertEqual(len(lines), (3 + 2) + (3 + 1))
        for line in lines:
            # $readmemh format: bare hex digits, fixed 36-bit width
            self.assertEqual(len(line), 9)
            int(line, 16)

    def test_neuron_0_packing(self):
        words = [int(line, 16) for line in self.write_words()]
        self.assertEqual(words[0], (0 << 12) | 3)
        self.assertEqual(words[1], (7 << 18) | 100)
        self.assertEqual(words[2], (3 << 24) | (3 << 12) | 1)
        self.assertEqual(words[3], (10 << 28) | (1 << 18) | (20 << 10) | 4)
        # Odd synapse count: second slot padded with weight 0, index 0
        self.assertEqual(words[4], (30 << 28) | (5 << 18) | (0 << 10) | 0)

    def test_neuron_1_packing(self):
        words = [int(line, 16) for line in self.write_words()]
        self.assertEqual(words[5], (0 << 12) | 2)
        self.assertEqual(words[6], (8 << 18) | 200)
        self.assertEqual(words[7], (4 << 24) | (2 << 12) | 2)
        self.assertEqual(words[8], (5 << 28) | (0 << 18) | (7 << 10) | 2)

    def test_connection_mask_is_applied(self):
        # forward() multiplies the weights by the mask every call, so a masked
        # off weight must not reach the hardware either.
        with torch.no_grad():
            self.layer.linear.mask[0, 4] = 0.0
        records = self.layer._records()
        self.assertEqual([index for index, _ in records[0].synapses], [1, 5])
        self.assertEqual(records[0].synapse_count, 2)

    def test_weights_are_signed_and_saturate_at_the_field_limits(self):
        # The field is still 8 bits; the top bit now carries the sign, so the
        # range is -128..127 rather than 0..255.
        with torch.no_grad():
            self.layer.linear.weights[0, 1] = -1
            self.layer.linear.weights[0, 4] = 9999
            self.layer.linear.weights[0, 5] = -9999
        records = self.layer._records()
        weights = dict(records[0].synapses)
        self.assertEqual(weights[1], -1)
        self.assertEqual(weights[4], 127)
        self.assertEqual(weights[5], -128)

    def test_negative_weights_are_stored_in_twos_complement(self):
        # Nothing about the layout changes: the weight still occupies the same
        # 8 bits, it is only read differently at the other end.
        with torch.no_grad():
            self.layer.linear.weights.zero_()
            self.layer.linear.weights[0, 0] = -1
            self.layer.linear.weights[0, 1] = -128
        record = self.layer._records()[0]
        word = self.layer._words(record)[3]

        self.assertEqual((word >> 28) & 0xFF, 0xFF)  # -1
        self.assertEqual((word >> 18) & 0x3FF, 0)  # index 0
        self.assertEqual((word >> 10) & 0xFF, 0x80)  # -128
        self.assertEqual(word & 0x3FF, 1)  # index 1

    def test_a_negative_bias_is_signed_too(self):
        with torch.no_grad():
            self.layer.linear.biases[0] = -5
        record = self.layer._records()[0]
        self.assertEqual(record.bias, -5)
        # Packed into the low 12 bits of word 2 as two's complement.
        self.assertEqual((self.layer._words(record)[2] >> 24) & 0xFFF, 0xFFB)

    def test_inhibition_can_now_actually_inhibit(self):
        # This is the point of the change: a negative weight pulls the
        # membrane down instead of being the strongest excitatory synapse.
        with torch.no_grad():
            self.layer.linear.weights.zero_()
            self.layer.linear.weights[0, 0] = -40
            self.layer.neuron.gate.data = torch.tensor([0.0, 0.0])
            self.layer.neuron.decay.data = torch.tensor([20.0, 20.0])

        # seed 50, no leak (shift of 20), bias 3, then the -40 synapse.
        _, resting = self.layer.reference_step([0] * IN_FEATURES, [50, 0])
        self.assertEqual(resting[0], 53)

        _, inhibited = self.layer.reference_step(
            [1] + [0] * (IN_FEATURES - 1), [50, 0]
        )
        self.assertEqual(inhibited[0], 53 - 40)
        self.assertLess(inhibited[0], resting[0])

    def test_the_membrane_floors_at_rest(self):
        # Inhibition can take the sum under zero; the stored potential is
        # unsigned, so decay_calc.sv clamps and so does the reference.
        with torch.no_grad():
            self.layer.linear.weights.zero_()
            self.layer.linear.weights[0, 0] = -128
            self.layer.neuron.gate.data = torch.tensor([0.0, 0.0])
            self.layer.neuron.decay.data = torch.tensor([20.0, 20.0])

        _, potentials = self.layer.reference_step([1] + [0] * (IN_FEATURES - 1), [10, 0])
        self.assertEqual(potentials[0], 0)

    def test_neuron_with_no_synapses_still_gets_a_weight_word(self):
        # decay_proto consumes exactly one weight entry when connection_count
        # is zero, so the record has to supply one or the next neuron's header
        # gets eaten.
        with torch.no_grad():
            self.layer.linear.weights.zero_()
        records = self.layer._records()
        self.assertEqual(records[0].synapse_count, 0)
        self.assertEqual(records[0].word_count, 4)
        self.assertEqual(len(self.layer._words(records[0])), 4)

    def test_inhibition_synapses_sit_above_the_previous_layer(self):
        layer = make_layer(neuron_count=2, inhibition=True)
        with torch.no_grad():
            layer.linear.mask.fill_(1.0)
            layer.linear.weights.zero_()
            layer.linear.weights[0, 3] = 5
            layer.inhib.zero_()
            layer.inhib[0, 1] = 9

        self.assertEqual(layer.spike_count, IN_FEATURES + 2)
        records = layer._records()
        # index 3 is the previous layer's neuron 3; IN_FEATURES + 1 is this
        # layer's own neuron 1 feeding back.
        self.assertEqual(records[0].synapses, [(3, 5), (IN_FEATURES + 1, 9)])

    def test_rejects_more_sources_than_an_index_can_address(self):
        layer = make_layer(neuron_count=2, in_features=2000)
        with self.assertRaises(TooManySources):
            layer._records()


class TestSplitWeights(unittest.TestCase):
    """Cutting the weight file up per core.

    A core's memory only holds the records for its own neurons, so the split
    files together have to be exactly the whole layer file, in the same order
    the spike outputs are concatenated in.
    """

    def setUp(self):
        self.layer = make_layer(neuron_count=10, in_features=8, core_count=3)
        with torch.no_grad():
            self.layer.linear.mask.fill_(1.0)
            self.layer.linear.weights.copy_(
                torch.arange(80, dtype=torch.float32).reshape(10, 8) % 7 + 1
            )

    def test_pieces_rebuild_the_whole_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            whole = Path(tmp) / "whole.memh"
            self.layer.create_weight_file(whole)
            paths = self.layer.split_weights(Path(tmp), layer_index=2)

            joined = "".join(path.read_text() for path in paths)
            self.assertEqual(joined, whole.read_text())

    def test_one_file_per_core_in_a_layer_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self.layer.split_weights(Path(tmp), layer_index=2)
            self.assertEqual(len(paths), 3)
            self.assertEqual(
                [path.name for path in paths],
                ["core_0.hex", "core_1.hex", "core_2.hex"],
            )
            self.assertEqual(paths[0].parent.name, "layer_2")

    def test_address_counts_match_the_files_on_disk(self):
        # Each count is the ADDR_COUNT its core's bram is built with, so a
        # disagreement means the core reads past its own records.
        with tempfile.TemporaryDirectory() as tmp:
            paths = self.layer.split_weights(Path(tmp))
            lines = [len(path.read_text().splitlines()) for path in paths]
        self.assertEqual(lines, self.layer.core_address_counts())

    def test_a_core_holds_only_its_own_neurons(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self.layer.split_weights(Path(tmp))
            records = self.layer._records()
            for (start, stop), path in zip(self.layer.core_ranges, paths):
                expected = [
                    word
                    for record in records[start:stop]
                    for word in self.layer._words(record)
                ]
                actual = [
                    int(line, 16) for line in path.read_text().splitlines()
                ]
                self.assertEqual(actual, expected)

    def test_uneven_split_still_rebuilds_the_whole(self):
        layer = make_layer(neuron_count=7, in_features=8, core_count=4)
        with torch.no_grad():
            layer.linear.mask.fill_(1.0)
            layer.linear.weights.fill_(3.0)
        self.assertEqual(layer.neurons_per_core, [2, 2, 2, 1])
        with tempfile.TemporaryDirectory() as tmp:
            whole = Path(tmp) / "whole.memh"
            layer.create_weight_file(whole)
            paths = layer.split_weights(Path(tmp))
            joined = "".join(path.read_text() for path in paths)
            self.assertEqual(joined, whole.read_text())


class TestReferenceStep(unittest.TestCase):
    """The integer twin of decay_calc.sv.

    Pinned to designs/neurons/neuron/test/neuron_calc/init.memh, which the RTL
    test bench already checks the hardware against: same record, same answer.
    """

    def make_pinned_layer(self):
        layer = make_layer(neuron_count=2, in_features=6)
        with torch.no_grad():
            layer.linear.mask.fill_(1.0)
            layer.linear.weights.zero_()
            layer.linear.weights[0, 0] = 20
            layer.linear.weights[0, 1] = 20
            layer.linear.weights[1, 0] = 20
            layer.linear.weights[1, 1] = 20
            layer.linear.biases.zero_()
            layer.neuron.gate.data = torch.tensor([256.0, 256.0])
            layer.neuron.threshold.data = torch.tensor([100.0, 500.0])
            layer.neuron.decay.data = torch.tensor([3.0, 3.0])
            layer.neuron.refractory_power.data = torch.tensor([2.0, 2.0])
        return layer

    def test_matches_the_neuron_calc_bench(self):
        layer = self.make_pinned_layer()
        spikes, potentials = layer.reference_step([1, 1, 0, 0, 0, 0])
        # seed 0 < gate 256, so it climbs by (256 - 0) >> 2 = 64, plus the two
        # weights of 20: 104. That clears neuron 0's threshold but not
        # neuron 1's, which is exactly what the RTL bench asserts.
        self.assertEqual(potentials, [104, 104])
        self.assertEqual(spikes, [1, 0])

    def test_silent_inputs_still_drift_towards_the_gate(self):
        layer = self.make_pinned_layer()
        spikes, potentials = layer.reference_step([0, 0, 0, 0, 0, 0])
        self.assertEqual(potentials, [64, 64])
        self.assertEqual(spikes, [0, 0])

    def test_reset_is_by_subtraction(self):
        # A neuron that fired carries its surplus into the next step rather
        # than dropping to zero, which is what keeps the rate proportional.
        layer = self.make_pinned_layer()
        spikes, potentials = layer.reference_step([1, 1, 0, 0, 0, 0], [150, 0])
        self.assertEqual(potentials[0], 150 - 100)
        self.assertEqual(spikes[0], 0)

    def test_state_carries_between_steps(self):
        layer = self.make_pinned_layer()
        _, first = layer.reference_step([0] * 6)
        _, second = layer.reference_step([0] * 6, first)
        self.assertNotEqual(first, second)
        self.assertTrue(all(value > 0 for value in second))


class TestCreateLayerFile(unittest.TestCase):
    def generate(self, layer, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "layer_1.sv"
            layer.create_layer_file(
                export_path=path, layer_index=1, weights=Path(tmp) / "weights", **kwargs
            )
            return path.read_text()

    def test_one_core_instance_per_core(self):
        layer = make_layer(neuron_count=10, core_count=3)
        source = self.generate(layer)
        for core in range(3):
            self.assertIn(f") core_{core} (", source)
        self.assertNotIn(") core_3 (", source)

    def test_cores_own_contiguous_output_slices(self):
        layer = make_layer(neuron_count=10, core_count=3)
        source = self.generate(layer)
        self.assertIn(".sOUTs(core_spikes[3:0])", source)
        self.assertIn(".sOUTs(core_spikes[6:4])", source)
        self.assertIn(".sOUTs(core_spikes[9:7])", source)

    def test_module_name_follows_the_layer_index(self):
        source = self.generate(make_layer())
        self.assertIn("module layer_1 #(", source)

    def test_addr_count_matches_the_weight_file(self):
        layer = make_layer(neuron_count=10, core_count=3)
        source = self.generate(layer)
        for count in layer.core_address_counts():
            self.assertIn(f".ADDR_COUNT({count}),", source)

    def test_threshold_depth_matches_the_packing(self):
        # decay_proto slices the threshold out of the low bits of word 1, so a
        # THRESHOLD_DEPTH wider than B_THRESHOLD would eat into the gate.
        layer = make_layer()
        self.assertEqual(
            layer.interface.decay_proto.THRESHOLD_DEPTH, HiddenLayer.B_THRESHOLD
        )
        self.assertIn(
            f".THRESHOLD_DEPTH({HiddenLayer.B_THRESHOLD}),", self.generate(layer)
        )

    def test_inhibition_feeds_its_own_spikes_back(self):
        plain = self.generate(make_layer())
        self.assertIn("spikes  <= sINs;", plain)

        recurrent = self.generate(make_layer(inhibition=True))
        self.assertIn("spikes  <= {sOUTs, sINs};", recurrent)


class TestInstantiateLayer(unittest.TestCase):
    def test_hands_the_network_matching_signal_names(self):
        layer = make_layer()
        hookup = layer.instantiate_layer(index=2, source="layer_1_spikes")

        self.assertEqual(hookup.module, "layer_2")
        self.assertEqual(hookup.spikes, "layer_2_spikes")
        self.assertEqual(hookup.neuron_count, NEURON_COUNT)
        self.assertIn(f"logic [{NEURON_COUNT - 1}:0] layer_2_spikes;", hookup.declarations)
        self.assertIn(".sINs(layer_1_spikes)", hookup.instantiation)
        self.assertIn("layer_2 layer_2_inst (", hookup.instantiation)
        # Only the input layer needs anything brought out to the top.
        self.assertEqual(hookup.top_ports, [])


# Source neurons 0, 1 and 2 spike on the first step, only neuron 0 on the
# second, so the carried-over membranes decide the second step's answer.
RTL_SINS = [0b000111, 0b000001]


def make_rtl_layer():
    """A layer with parameters chosen so the spikes are not all the same.

    The weights are set by hand rather than left to the random init, so the
    reference answer is stable and the bench is checking something: neuron 0
    fires on the first step, neuron 1 sees the same sources but needs far more
    to reach its threshold, neuron 2 fires off source 2 alone, and neuron 3 has
    no synapses at all.
    """
    layer = make_layer(neuron_count=4)
    with torch.no_grad():
        # Open the mask up; the random connection mask would otherwise decide
        # which of these synapses survive.
        layer.linear.mask.fill_(1.0)
        layer.linear.weights.zero_()
        layer.linear.weights[0, 0] = 30
        layer.linear.weights[0, 1] = 30
        layer.linear.weights[1, 0] = 10
        layer.linear.weights[1, 1] = 10
        layer.linear.weights[2, 2] = 120

        layer.linear.biases.zero_()
        layer.neuron.gate.data = torch.tensor([8.0, 8.0, 8.0, 8.0])
        layer.neuron.threshold.data = torch.tensor([50.0, 200.0, 100.0, 300.0])
        layer.neuron.decay.data = torch.tensor([3.0, 3.0, 3.0, 3.0])
        layer.neuron.refractory_power.data = torch.tensor([1.0, 1.0, 1.0, 1.0])
    return layer


def reference_spikes(layer, inputs):
    """What reference_step says the layer does, as one bit vector per step."""
    width = layer.interface.in_features
    potentials = None
    answers = []
    for sins in inputs:
        bits = [(sins >> source) & 1 for source in range(width)]
        spikes, potentials = layer.reference_step(bits, potentials)
        answers.append(sum(bit << neuron for neuron, bit in enumerate(spikes)))
    return answers


class TestGeneratedRtl(unittest.TestCase):
    """Build the module this layer generates and run tb.cpp against it.

    The hidden layer has no hand written .sv for the CI runner to pick up, so
    the bench is driven from here: generate the module and its weight files,
    build tb.cpp against them, and hand the reference answers over as plusargs.
    Per the project's contract the software model decides what is correct -
    this only checks the RTL agrees.
    """

    BENCH = Path(__file__).parent / "tb.cpp"
    SOURCES = [
        Path("designs") / "neurons" / "components",
        Path("designs") / "neurons" / "neuron",
    ]

    @classmethod
    def setUpClass(cls):
        if shutil.which("verilator") is None:
            raise unittest.SkipTest("verilator is not installed")

    def build(self, layer, tmp: Path) -> Path:
        """Emit the layer and its weights, then build the bench against them."""
        repo = Path(__file__).resolve().parents[4]
        weights = tmp / "weights"
        layer.split_weights(weights, layer_index=0)
        module = layer.create_layer_file(
            export_path=tmp / "layer_0.sv", layer_index=0, weights=weights
        )

        command = [
            "verilator", "--cc", "--exe", "--build", "-j", "0", "-Wno-fatal",
            "-Mdir", (tmp / "cpp").as_posix(),
            "-CFLAGS", f"-I{tmp.as_posix()}",
        ]
        for directory in self.SOURCES:
            command += ["-y", (repo / directory).as_posix()]
        command += [module.as_posix(), self.BENCH.as_posix()]

        build = subprocess.run(command, capture_output=True, text=True, timeout=600)
        self.assertEqual(build.returncode, 0, build.stderr or build.stdout)
        return tmp / "cpp" / "Vlayer_0"

    def test_the_reference_answer_is_worth_checking(self):
        # A bench that expects all zeros would pass against a layer that never
        # spikes at all, which is the failure this is here to catch.
        answers = reference_spikes(make_rtl_layer(), RTL_SINS)
        self.assertTrue(any(answers), f"reference never spikes: {answers}")

    def test_generated_module_passes_the_rtl_bench(self):
        layer = make_rtl_layer()
        answers = reference_spikes(layer, RTL_SINS)

        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            executable = self.build(layer, tmp)

            run = subprocess.run(
                [
                    executable.as_posix(),
                    f"+sins={RTL_SINS[0]}",
                    f"+expect={answers[0]}",
                    f"+sins2={RTL_SINS[1]}",
                    f"+expect2={answers[1]}",
                ],
                capture_output=True, text=True, timeout=600,
            )
            output = (run.stdout or "") + (run.stderr or "")
            self.assertEqual(run.returncode, 0, output)
            self.assertIn("PASS", output)


if __name__ == "__main__":
    unittest.main()
