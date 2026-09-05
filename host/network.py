"""Driving the network on the board: load an image, run it, read the answer.

This is the host half of the protocol in designs/io/jtag_image_source.sv. It
knows nothing about how the bits get there - that is the transport's job - so
the same code drives a real board, or a loopback in a test.
"""

from dataclasses import dataclass

from host.transport import (
    CONTROL_LOAD_START,
    CONTROL_RUN,
    IR_CONTROL,
    IR_DATA,
    IR_STATUS,
    Transport,
    TransportError,
)


@dataclass
class Status:
    """What the status register says about the design right now."""

    image_valid: bool
    done: bool
    spikes: int

    @classmethod
    def decode(cls, value: int, output_neurons: int) -> "Status":
        # Packed as {spikes, done, image_valid} - see the top level generated
        # by designs/networks/quartus.py.
        return cls(
            image_valid=bool(value & 1),
            done=bool((value >> 1) & 1),
            spikes=(value >> 2) & ((1 << output_neurons) - 1),
        )

    def bits(self, output_neurons: int) -> list[int]:
        """Spikes as one entry per neuron, neuron 0 first."""
        return [(self.spikes >> bit) & 1 for bit in range(output_neurons)]


class RemoteNetwork:
    """A network running on the board.

    `image_words` and `output_neurons` come from what
    Network.generate_network returned, so the host and the bitstream are
    describing the same design rather than agreeing by luck.
    """

    def __init__(
        self,
        transport: Transport,
        image_words: int,
        output_neurons: int,
        poll_limit: int = 200,
    ) -> None:
        self.transport = transport
        self.image_words = image_words
        self.output_neurons = output_neurons
        self.poll_limit = poll_limit

    # ------------------------------------------------------------------
    def status(self) -> Status:
        return Status.decode(
            self.transport.shift(IR_STATUS), self.output_neurons
        )

    def wait_until_idle(self) -> Status:
        """Give the design time to finish whatever it is doing.

        A timestep is thousands of clock cycles and a JTAG round trip is far
        slower than that, so in practice this returns on the first read.
        """
        for _ in range(self.poll_limit):
            status = self.status()
            if status.done:
                return status
        raise TransportError(
            "the network never went idle; is the design's clock running?"
        )

    # ------------------------------------------------------------------
    def load_image(self, words: list[int]) -> Status:
        """Reprogram the image the network is evaluating.

        This is the part that lets you cycle images: nothing is rebuilt and
        nothing is reprogrammed, the pixel buffer is simply rewritten and the
        next timestep sees the new picture.
        """
        if len(words) != self.image_words:
            raise ValueError(
                f"the design takes {self.image_words} words per image, got "
                f"{len(words)}. Pack with InputLayer.encode_image so the core "
                "interleaving matches."
            )

        self.wait_until_idle()
        self.transport.shift(IR_CONTROL, CONTROL_LOAD_START)
        self.transport.shift_many(IR_DATA, words)

        status = self.status()
        if not status.image_valid:
            raise TransportError(
                "the image did not take: the loader is still waiting for "
                f"words after all {len(words)} were sent."
            )
        return status

    def step(self) -> list[int]:
        """Run one timestep and return the output spikes it produced."""
        self.transport.shift(IR_CONTROL, CONTROL_RUN)
        return self.wait_until_idle().bits(self.output_neurons)

    def run(self, timesteps: int) -> list[list[int]]:
        """Run several timesteps, returning the spikes from each."""
        return [self.step() for _ in range(timesteps)]

    def classify(self, words: list[int], timesteps: int = 8) -> tuple[int, list[list[int]]]:
        """Load an image, integrate over `timesteps`, and pick a winner.

        The tie-break matches Network.classify, so the board's answer and the
        reference model's answer are decided the same way.
        """
        self.load_image(words)
        history = self.run(timesteps)

        counts = [sum(step[n] for step in history) for n in range(self.output_neurons)]
        first = [
            next((t for t, step in enumerate(history) if step[n]), len(history))
            for n in range(self.output_neurons)
        ]
        winner = max(
            range(self.output_neurons), key=lambda n: (counts[n], -first[n])
        )
        return winner, history
