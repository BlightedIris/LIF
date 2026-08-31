import tempfile
import unittest
from pathlib import Path

import torch

from designs.layers.hidden_layer import HiddenLayer, HiddenLayerInterface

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


if __name__ == "__main__":
    unittest.main()
