"""Test bench for the training loop.

The parts worth pinning are the ones that have to agree with something else:
the readout has to pick the same winner the board does, the encoder has to
produce what the input layer produces, and the quantiser has to round each
field the way the hardware reads it. Training itself is not tested here - a
loss going down is what the deploy pipeline's train step is for.
"""

import random
import unittest

import torch

from designs.layers.hidden_layer import HiddenLayer
from designs.layers.input_layer import InputLayer
from designs.networks.network import Network
from training.training_loop import (
    LOSSES,
    ce_rate_loss,
    encode,
    first_spike_loss,
    predict,
    quantise,
    rate_loss,
    run_batch,
)

CLASSES = 10


def make_network(core_counts=1) -> Network:
    torch.manual_seed(0)
    return Network(
        layers=[
            InputLayer(neuron_count=16, input_range=255),
            HiddenLayer(neuron_count=8, sparsity=0.5, in_features=16),
            HiddenLayer(
                neuron_count=CLASSES, sparsity=0.5, in_features=8, inhibition=True
            ),
        ],
        core_counts=core_counts,
    ).to("cpu")


class TestReadout(unittest.TestCase):
    """predict() has to pick the same winner Network.classify does.

    The training loop reports accuracy with one and the board reports it with
    the other; if they disagree, a number measured here means nothing there.
    """

    def test_agrees_with_the_networks_own_rule(self):
        random.seed(0)
        torch.manual_seed(0)

        for trial in range(200):
            steps = random.randint(2, 8)
            spikes = (torch.rand(steps, 1, CLASSES) < 0.3).float()

            history = [
                [int(spikes[t, 0, c]) for c in range(CLASSES)] for t in range(steps)
            ]
            with self.subTest(trial=trial):
                self.assertEqual(predict(spikes)[0].item(), Network.classify(history))

    def test_most_spikes_wins(self):
        spikes = torch.zeros(4, 1, CLASSES)
        spikes[:, 0, 3] = 1.0
        spikes[:2, 0, 7] = 1.0
        self.assertEqual(predict(spikes)[0].item(), 3)

    def test_ties_break_towards_the_earliest(self):
        spikes = torch.zeros(4, 1, CLASSES)
        spikes[2, 0, 5] = 1.0  # one spike, late
        spikes[0, 0, 8] = 1.0  # one spike, early
        self.assertEqual(predict(spikes)[0].item(), 8)

    def test_silence_is_not_a_winner(self):
        # Every class silent except one that fired once.
        spikes = torch.zeros(3, 1, CLASSES)
        spikes[1, 0, 4] = 1.0
        self.assertEqual(predict(spikes)[0].item(), 4)

    def test_handles_a_batch(self):
        spikes = torch.zeros(3, 2, CLASSES)
        spikes[:, 0, 1] = 1.0
        spikes[:, 1, 6] = 1.0
        self.assertEqual(predict(spikes).tolist(), [1, 6])


class TestLosses(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(0)
        self.targets = torch.tensor([2, 5])

    def confident(self) -> torch.Tensor:
        """Spikes that clearly say class 2 then class 5."""
        spikes = torch.zeros(6, 2, CLASSES)
        spikes[:, 0, 2] = 1.0
        spikes[:, 1, 5] = 1.0
        return spikes

    def wrong(self) -> torch.Tensor:
        spikes = torch.zeros(6, 2, CLASSES)
        spikes[:, 0, 7] = 1.0
        spikes[:, 1, 9] = 1.0
        return spikes

    def test_every_loss_is_lower_when_the_answer_is_right(self):
        for name, loss_fn in LOSSES.items():
            with self.subTest(loss=name):
                self.assertLess(
                    loss_fn(self.confident(), self.targets).item(),
                    loss_fn(self.wrong(), self.targets).item(),
                )

    def test_every_loss_carries_a_gradient(self):
        # Without this the surrogate has nothing to push through and the
        # network never learns, which is quiet rather than loud.
        for name, loss_fn in LOSSES.items():
            with self.subTest(loss=name):
                spikes = self.confident().requires_grad_(True)
                loss_fn(spikes, self.targets).backward()
                self.assertIsNotNone(spikes.grad)
                self.assertGreater(spikes.grad.abs().sum().item(), 0)

    def test_rate_loss_counts_over_the_whole_window(self):
        # Not just the first spike: a class that fires late still counts, which
        # is the difference between this and first_spike_loss.
        early = torch.zeros(6, 1, CLASSES)
        early[0, 0, 2] = 1.0
        late = torch.zeros(6, 1, CLASSES)
        late[5, 0, 2] = 1.0
        target = torch.tensor([2])

        self.assertAlmostEqual(
            rate_loss(early, target).item(), rate_loss(late, target).item(), places=5
        )
        # first_spike_loss is the one that cares about when.
        self.assertLess(
            first_spike_loss(early, target).item(),
            first_spike_loss(late, target).item(),
        )

    def test_the_default_is_the_rate_loss(self):
        # It is the one that matches how the network is read out.
        self.assertIs(LOSSES["rate"], rate_loss)
        self.assertIs(LOSSES["ce-rate"], ce_rate_loss)


class TestEncoding(unittest.TestCase):
    def test_rate_encoding_is_the_input_layer_itself(self):
        # Reimplementing it would let the two drift; this checks they are the
        # same computation.
        network = make_network()
        images = torch.rand(3, 16)

        frames = encode(network, images, steps=5)

        layer = network.layers[0]
        pixels = images * layer.threshold
        state = torch.zeros_like(pixels)
        for step in range(5):
            spikes, state = layer(pixels, state)
            self.assertTrue(torch.equal(frames[step], spikes))

    def test_a_bright_pixel_fires_every_step(self):
        network = make_network()
        images = torch.ones(1, 16)
        frames = encode(network, images, steps=6)
        self.assertTrue(torch.all(frames == 1.0))

    def test_a_dark_pixel_never_fires(self):
        network = make_network()
        images = torch.zeros(1, 16)
        frames = encode(network, images, steps=6)
        self.assertTrue(torch.all(frames == 0.0))

    def test_latency_encoding_is_still_available(self):
        network = make_network()
        images = torch.rand(1, 16)
        frames = encode(network, images, steps=5, encoding="latency")
        # One spike per neuron, which is what time-to-first-spike means.
        self.assertTrue(torch.all(frames.sum(dim=0) == 1))


class TestRunBatch(unittest.TestCase):
    def test_shape_is_time_by_batch_by_class(self):
        network = make_network()
        spikes = run_batch(network, torch.rand(4, 16), steps=5, encoding="rate")
        self.assertEqual(spikes.shape, (5, 4, CLASSES))

    def test_recurrent_state_does_not_leak_between_batches(self):
        # prev_spikes is per-batch; carrying it over would make a result depend
        # on whatever ran before it.
        network = make_network()
        images = torch.rand(2, 16)

        first = run_batch(network, images, steps=4, encoding="rate")
        run_batch(network, torch.rand(2, 16), steps=4, encoding="rate")
        again = run_batch(network, images, steps=4, encoding="rate")

        self.assertTrue(torch.equal(first, again))


class TestQuantise(unittest.TestCase):
    """Each field is rounded the way the hardware reads it, or not at all."""

    def test_shift_amounts_are_not_scaled(self):
        # decay_calc.sv does `seed - ((seed - gate) >> decay)`. Multiplying a
        # shift by the scaling factor would ask it to shift the potential clean
        # off the end, which is the same as no decay at all.
        network = make_network()
        layer = network.layers[1]
        with torch.no_grad():
            layer.neuron.decay.fill_(1.4)
            layer.neuron.refractory_power.fill_(2.6)

        quantise(network, scaling_factor=24)

        self.assertTrue(torch.all(layer.neuron.decay == 1.0))
        self.assertTrue(torch.all(layer.neuron.refractory_power == 3.0))

    def test_membrane_scale_fields_are_scaled(self):
        network = make_network()
        layer = network.layers[1]
        with torch.no_grad():
            layer.linear.weights.fill_(0.5)
            layer.neuron.threshold.fill_(2.0)
            layer.neuron.gate.fill_(0.25)

        quantise(network, scaling_factor=24)

        self.assertTrue(torch.all(layer.linear.weights == 12.0))
        self.assertTrue(torch.all(layer.neuron.threshold == 48.0))
        self.assertTrue(torch.all(layer.neuron.gate == 6.0))

    def test_shift_amounts_never_go_negative(self):
        network = make_network()
        layer = network.layers[1]
        with torch.no_grad():
            layer.neuron.decay.fill_(-3.0)
        quantise(network, scaling_factor=24)
        self.assertTrue(torch.all(layer.neuron.decay >= 0))

    def test_the_input_layer_is_left_alone(self):
        # It has no weights, leak or gate to round - and nothing to round them
        # on, since it carries no parameters at all.
        network = make_network()
        self.assertIsNone(network.layers[0].linear)
        quantise(network, scaling_factor=24)
        self.assertIsNone(network.layers[0].linear)

    def test_negative_weights_survive_quantisation(self):
        # They are signed in the weight file now, so rounding must not clamp
        # them away before they ever reach it.
        network = make_network()
        layer = network.layers[1]
        with torch.no_grad():
            layer.linear.weights.fill_(-0.5)
        quantise(network, scaling_factor=24)
        self.assertTrue(torch.all(layer.linear.weights == -12.0))


class TestDeviceConsistency(unittest.TestCase):
    def test_a_fresh_network_is_all_on_one_device(self):
        # MaskedLinear used to force its parameters onto cuda while its mask
        # buffer stayed on the cpu, so forward() failed on any machine with a
        # GPU until .to(device) was called by hand.
        network = Network(core_counts=1)
        devices = {parameter.device.type for parameter in network.parameters()}
        devices |= {buffer.device.type for buffer in network.buffers()}
        self.assertEqual(len(devices), 1, devices)

    def test_a_fresh_network_runs_without_being_moved(self):
        network = make_network()
        spikes = run_batch(network, torch.rand(2, 16), steps=3, encoding="rate")
        self.assertEqual(spikes.shape[0], 3)


if __name__ == "__main__":
    unittest.main()
