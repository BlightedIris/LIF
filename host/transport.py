"""How the host reaches the FPGA.

There is one thing the design needs from a transport: shift a value into a
named virtual JTAG register, and give back what shifted out. Everything above
this - packing an image, running timesteps, reading spikes - is written against
that, so swapping the USB-Blaster for a UART or an HPS bridge later means
writing one class, not touching the rest.
"""

import re
import shutil
import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path

# Must match designs/io/jtag_image_source.sv.
IR_DATA = 1
IR_CONTROL = 2
IR_STATUS = 3

CONTROL_LOAD_START = 1 << 0
CONTROL_RUN = 1 << 1


class TransportError(Exception):
    """The board could not be reached, or did not answer as expected."""


class Transport(ABC):
    """Shift values in and out of the design's virtual JTAG registers."""

    #: How many bits every register is shifted as. jtag_image_source sizes its
    #: shift register to the widest one and expects all of them to be shifted
    #: at that length, so a value always lands in the low bits.
    shift_width: int

    @abstractmethod
    def shift(self, ir: int, value: int = 0) -> int:
        """Select `ir`, shift `value` in, return what came back out."""

    def shift_many(self, ir: int, values: list[int]) -> None:
        """Shift a run of values into the same register.

        Overridden by transports that can batch, which matters: an image is
        hundreds of words and a round trip per word is what makes a naive JTAG
        driver feel slow.
        """
        for value in values:
            self.shift(ir, value)

    def close(self) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class LoopbackTransport(Transport):
    """An in-memory stand-in, for testing everything above the cable.

    Records what was shifted where, and hands back whatever `status` is set to,
    so the host protocol can be tested without a board attached.
    """

    def __init__(self, shift_width: int = 36, status: int = 0) -> None:
        self.shift_width = shift_width
        self.status = status
        self.words: list[int] = []
        self.controls: list[int] = []
        self.log: list[tuple[int, int]] = []

    def shift(self, ir: int, value: int = 0) -> int:
        mask = (1 << self.shift_width) - 1
        value &= mask
        self.log.append((ir, value))

        if ir == IR_DATA:
            self.words.append(value)
            return 0
        if ir == IR_CONTROL:
            self.controls.append(value)
            return 0
        if ir == IR_STATUS:
            return self.status & mask
        raise TransportError(f"unknown instruction register {ir}")


class VirtualJtagTransport(Transport):
    """Talks to the board over the USB-Blaster, via Quartus' own TCL.

    `quartus_stp` is the shell that ships with Quartus for exactly this: it
    exposes the JTAG chain to TCL, including the virtual instruments that
    sld_virtual_jtag creates. Driving it means no extra drivers, no libusb, and
    nothing on the board except the design itself.

    Each call spawns a shell, so `shift_many` batches a whole image into one
    script rather than paying that cost hundreds of times.
    """

    def __init__(
        self,
        shift_width: int,
        hardware: str | None = None,
        device: int = 1,
        instance: int = 0,
        quartus_stp: str | None = None,
        timeout: int = 120,
    ) -> None:
        self.shift_width = shift_width
        self.device = device
        self.instance = instance
        self.timeout = timeout
        self.quartus_stp = quartus_stp or shutil.which("quartus_stp") or "quartus_stp"
        self.hardware = hardware or self._first_cable()

    # ------------------------------------------------------------------
    def _run_tcl(self, body: str) -> list[str]:
        script = f"""
set failed 0
if {{[catch {{
{body}
}} message]}} {{
    puts "ERROR: $message"
    set failed 1
}}
exit $failed
"""
        with tempfile.NamedTemporaryFile("w", suffix=".tcl", delete=False) as handle:
            handle.write(script)
            path = Path(handle.name)

        try:
            proc = subprocess.run(
                [self.quartus_stp, "-t", path.as_posix()],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except FileNotFoundError as error:
            raise TransportError(
                f"{self.quartus_stp} not found. Quartus' bin directory has to be "
                "on PATH - see docs/quartus.md."
            ) from error
        except subprocess.TimeoutExpired as error:
            raise TransportError(f"quartus_stp timed out after {self.timeout}s") from error
        finally:
            path.unlink(missing_ok=True)

        output = (proc.stdout or "") + (proc.stderr or "")
        if proc.returncode != 0:
            raise TransportError(f"quartus_stp failed:\n{output}")
        return output.splitlines()

    def _first_cable(self) -> str:
        """Whatever USB-Blaster is plugged in, since there is usually one."""
        lines = self._run_tcl('foreach name [get_hardware_names] { puts "CABLE $name" }')
        cables = [line[6:].strip() for line in lines if line.startswith("CABLE ")]
        if not cables:
            raise TransportError(
                "No JTAG cable found. Check the board is powered and the "
                "USB-Blaster udev rule is installed - see docs/quartus.md."
            )
        return cables[0]

    @staticmethod
    def _tcl_literal(value: str) -> str:
        """Quote a string so Tcl passes it through as text.

        Cable names carry their USB address in brackets - "CV SoCKit
        [5-2.3.4]" - and Tcl runs command substitution on [...] even inside
        double quotes, so an unescaped name gets *evaluated*: it reports
        `invalid command name "5-2.3.4"` rather than opening the device.
        """
        return '"' + re.sub(r'([\[\]$\\"])', r"\\\1", value) + '"'

    def _preamble(self) -> str:
        hardware = self._tcl_literal(self.hardware)
        return f"""
set hw {hardware}
open_device -hardware_name $hw -device_name [lindex [get_device_names -hardware_name $hw] {self.device - 1}]
device_lock -timeout 10000
"""

    def _postamble(self) -> str:
        return """
device_unlock
close_device
"""

    def shift(self, ir: int, value: int = 0) -> int:
        return self.shift_many_with_reads(ir, [value])[0]

    def shift_many(self, ir: int, values: list[int]) -> None:
        self.shift_many_with_reads(ir, values)

    def shift_many_with_reads(self, ir: int, values: list[int]) -> list[int]:
        """One quartus_stp invocation for however many values are given."""
        digits = -(-self.shift_width // 4)
        body = [self._preamble()]
        for value in values:
            masked = value & ((1 << self.shift_width) - 1)
            body.append(
                f'device_virtual_ir_shift -instance_index {self.instance} '
                f"-ir_value {ir} -no_captured_ir_value"
            )
            body.append(
                f"set out [device_virtual_dr_shift -instance_index {self.instance} "
                f"-length {self.shift_width} -dr_value "
                f'"{masked:0{digits}X}" -value_in_hex]'
            )
            body.append('puts "OUT $out"')
        body.append(self._postamble())

        lines = self._run_tcl("\n".join(body))
        results = [
            int(line[4:].strip(), 16) for line in lines if line.startswith("OUT ")
        ]
        if len(results) != len(values):
            raise TransportError(
                f"expected {len(values)} shift results, got {len(results)}"
            )
        return results
