"""Test bench for the host side of the board protocol.

Everything here runs against LoopbackTransport, so the protocol is tested
without a board attached: what gets shifted, in what order, into which
register. The one thing that cannot be tested here is the cable itself.

The expectations are pinned against designs/io/jtag_image_source.sv - its own
test bench checks the other end of the same protocol - so if the register map
moves, one of the two benches will say so.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from host.network import RemoteNetwork, Status
from host.transport import (
    CONTROL_LOAD_START,
    CONTROL_RUN,
    IR_CONTROL,
    IR_DATA,
    IR_STATUS,
    LoopbackTransport,
    TransportError,
)

WORDS = 4
OUTPUTS = 10

# done set, image_valid set, no spikes.
IDLE = 0b11


def make_board(status: int = IDLE, **kwargs) -> tuple[RemoteNetwork, LoopbackTransport]:
    transport = LoopbackTransport(shift_width=36, status=status)
    board = RemoteNetwork(
        transport=transport, image_words=WORDS, output_neurons=OUTPUTS, **kwargs
    )
    return board, transport


class TestStatus(unittest.TestCase):
    """The status word is packed {spikes, done, image_valid}."""

    def test_decodes_the_flags(self):
        self.assertEqual(Status.decode(0b00, OUTPUTS), Status(False, False, 0))
        self.assertEqual(Status.decode(0b01, OUTPUTS), Status(True, False, 0))
        self.assertEqual(Status.decode(0b10, OUTPUTS), Status(False, True, 0))

    def test_decodes_the_spikes_above_the_flags(self):
        status = Status.decode((0b1010101010 << 2) | 0b11, OUTPUTS)
        self.assertTrue(status.done)
        self.assertTrue(status.image_valid)
        self.assertEqual(status.spikes, 0b1010101010)

    def test_spikes_come_back_neuron_zero_first(self):
        status = Status.decode((0b0000000101 << 2) | 0b11, OUTPUTS)
        self.assertEqual(status.bits(OUTPUTS), [1, 0, 1, 0, 0, 0, 0, 0, 0, 0])

    def test_ignores_bits_above_the_output_layer(self):
        status = Status.decode((0xFFFF << 2) | 0b11, OUTPUTS)
        self.assertEqual(status.spikes, (1 << OUTPUTS) - 1)


class TestLoadImage(unittest.TestCase):
    def test_sends_a_start_then_every_word(self):
        board, transport = make_board()
        board.load_image([1, 2, 3, 4])

        self.assertEqual(transport.words, [1, 2, 3, 4])
        self.assertIn(CONTROL_LOAD_START, transport.controls)

    def test_the_start_comes_before_the_words(self):
        # The loader clears its write pointer on load_start; a word that
        # arrived first would land at the wrong address and be overwritten.
        board, transport = make_board()
        board.load_image([1, 2, 3, 4])

        control_at = next(
            index for index, (ir, _) in enumerate(transport.log) if ir == IR_CONTROL
        )
        first_word_at = next(
            index for index, (ir, _) in enumerate(transport.log) if ir == IR_DATA
        )
        self.assertLess(control_at, first_word_at)

    def test_refuses_an_image_of_the_wrong_length(self):
        # Sending too few words leaves the loader waiting and image_valid low;
        # too many writes past the end of the buffer.
        board, _ = make_board()
        with self.assertRaises(ValueError):
            board.load_image([1, 2, 3])
        with self.assertRaises(ValueError):
            board.load_image([1, 2, 3, 4, 5])

    def test_notices_when_the_image_did_not_take(self):
        board, _ = make_board(status=0b10)  # done, but image_valid low
        with self.assertRaises(TransportError):
            board.load_image([1, 2, 3, 4])

    def test_waits_for_the_design_to_be_idle_first(self):
        board, transport = make_board()
        board.load_image([1, 2, 3, 4])
        self.assertEqual(transport.log[0][0], IR_STATUS)

    def test_gives_up_rather_than_hanging_if_the_design_never_idles(self):
        board, _ = make_board(status=0b01, poll_limit=5)  # image_valid, never done
        with self.assertRaises(TransportError):
            board.load_image([1, 2, 3, 4])


class TestRun(unittest.TestCase):
    def test_a_step_pulses_run_and_reads_the_spikes(self):
        board, transport = make_board(status=(0b0000000110 << 2) | 0b11)
        spikes = board.step()

        self.assertIn(CONTROL_RUN, transport.controls)
        self.assertEqual(spikes, [0, 1, 1, 0, 0, 0, 0, 0, 0, 0])

    def test_running_several_timesteps(self):
        board, transport = make_board()
        history = board.run(5)

        self.assertEqual(len(history), 5)
        self.assertEqual(transport.controls.count(CONTROL_RUN), 5)

    def test_classify_loads_then_runs(self):
        board, transport = make_board(status=(0b0000001000 << 2) | 0b11)
        winner, history = board.classify([1, 2, 3, 4], timesteps=3)

        self.assertEqual(transport.words, [1, 2, 3, 4])
        self.assertEqual(transport.controls.count(CONTROL_RUN), 3)
        self.assertEqual(len(history), 3)
        # Neuron 3 is the only one firing, so it wins.
        self.assertEqual(winner, 3)

    def test_classify_breaks_ties_towards_the_earliest(self):
        # Same rule as Network.classify, so the board and the reference model
        # cannot disagree just over how the winner was picked.
        board, _ = make_board()
        history = [
            [0, 1, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        ]
        counts = [sum(step[n] for step in history) for n in range(OUTPUTS)]
        self.assertEqual(counts[0], counts[1])

        from designs.networks.network import Network

        self.assertEqual(Network.classify(history), 1)


class TestTransportContract(unittest.TestCase):
    def test_values_are_masked_to_the_shift_width(self):
        # jtag_image_source only ever sees ShiftWidth bits; sending more would
        # silently drop the top of the word on the real cable too.
        transport = LoopbackTransport(shift_width=8)
        transport.shift(IR_DATA, 0x1FF)
        self.assertEqual(transport.words, [0xFF])

    def test_unknown_registers_are_rejected(self):
        transport = LoopbackTransport()
        with self.assertRaises(TransportError):
            transport.shift(7, 0)

    def test_shift_many_is_equivalent_to_shifting_each(self):
        one = LoopbackTransport()
        many = LoopbackTransport()
        for value in (1, 2, 3):
            one.shift(IR_DATA, value)
        many.shift_many(IR_DATA, [1, 2, 3])
        self.assertEqual(one.words, many.words)


if __name__ == "__main__":
    unittest.main()
