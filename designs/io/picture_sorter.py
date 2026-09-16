"""Arrange and pack image data for the input layer's pixel buffer.

The input layer runs CORE_COUNT cores in lockstep off a single pixel buffer.
Core c owns neurons [c * neurons_per_core, (c + 1) * neurons_per_core), so to
keep every core fed from one bram read, address i holds the i-th pixel *of
every core*:

    address i --- pixel i --- core 0
              |-- pixel i --- core 1
              ...
              |-- pixel i --- core m

Within an address the cores are packed low-to-high with the leftover width as
padding in the least significant bits, matching the layout the RTL slices:

    xxxxxxxx xxxxxxxx xxxxxxxx xxxxxxxx xxxx
    ^        ^        ^        ^        ^
    c3 pix   c2 pix   c1 pix   c0 pix   packing bits

So core c sits at bits [packing_bits + c * data_depth +: data_depth], where
packing_bits = address_width - core_count * data_depth.
"""

# NOTE: I think the approach here is fundamentally flawed;
# If the data of a pixel exceeds half of an address, then it becomes a lot easier to
# have 1 memory bank per core to which the host can send image data to.

from pathlib import Path


class BadCoreCount(Exception):
    """The cores do not divide neatly into the neurons."""


class ImpossibleDataPacking(Exception):
    """The pixels for one address do not fit inside an address."""


def packing_bits(core_count: int, address_width: int, data_depth: int) -> int:
    """Unused low bits left over once every core's pixel is packed."""
    return address_width - core_count * data_depth


def validate(
    pixel_count: int, core_count: int, address_width: int, data_depth: int
) -> None:
    if core_count < 1:
        raise BadCoreCount(f"Need at least one core, got {core_count}")
    # TODO: Restored to get the pipeline green again - commenting this out left
    # test_cores_must_divide_pixels failing, because sort_pixels still floors
    # len(data) // core_count and silently drops the remainder pixels.
    # The original note stands: this should not have to be true. Removing it for
    # good means teaching sort_pixels/pack_data to handle an uneven split (give
    # the remainder to the first cores, as hidden_layer already does) and
    # dropping the test alongside it.
    if pixel_count % core_count:
        raise BadCoreCount(
            "Number of cores should divide neatly into the number of neurons!\n"
            f"NEURONS: {pixel_count}\nCORES: {core_count}"
        )
    if core_count * data_depth > address_width:
        raise ImpossibleDataPacking(
            "The data per address is larger than what the address can take...:\n"
            f"ADDRESS WIDTH: {address_width}\n"
            f"TOTAL PACKED DATA: {core_count * data_depth}"
        )


def sort_pixels(
    data, core_count: int, address_width: int, data_depth: int
) -> list[int]:
    """Reorder sequential pixels into core-interleaved order."""
    data = list(data)
    validate(len(data), core_count, address_width, data_depth)

    neurons_per_core = len(data) // core_count
    return [
        data[core * neurons_per_core + offset]
        for offset in range(neurons_per_core)
        for core in range(core_count)
    ]


def pack_data(
    sorted_pixels, core_count: int, address_width: int, data_depth: int
) -> list[int]:
    """Pack core-interleaved pixels into one bram word per address."""
    sorted_pixels = list(sorted_pixels)
    validate(len(sorted_pixels), core_count, address_width, data_depth)

    pad = packing_bits(core_count, address_width, data_depth)
    # TODO: the data needs to fit data_depth; if the two are not the same size
    # something bad has already happened;
    # REMOVE
    mask = (1 << data_depth) - 1

    words = []
    for base in range(0, len(sorted_pixels), core_count):
        word = 0
        for core in range(core_count):
            pixel = sorted_pixels[base + core] & mask
            word |= pixel << (pad + core * data_depth)
        words.append(word)
    return words


def pack_image(
    data, core_count: int, address_width: int, data_depth: int
) -> list[int]:
    """sort_pixels + pack_data, i.e. a whole image ready for the pixel buffer."""
    return pack_data(
        sort_pixels(data, core_count, address_width, data_depth),
        core_count,
        address_width,
        data_depth,
    )


def to_memh(words, address_width: int) -> str:
    """Render packed words as $readmemh text for the pixel buffer's INIT_DATA."""
    digits = -(-address_width // 4)
    return "".join(format(word, f"0{digits}x") + "\n" for word in words)


def write_memh(words, address_width: int, export_path: Path) -> Path:
    export_path.parent.mkdir(parents=True, exist_ok=True)
    export_path.write_text(to_memh(words, address_width))
    return export_path
