import unittest

from designs.io.picture_sorter import (
    BadCoreCount,
    ImpossibleDataPacking,
    pack_data,
    pack_image,
    packing_bits,
    sort_pixels,
    to_memh,
)

CORES = 2
ADDR_WIDTH = 36
DATA_DEPTH = 8

# The same image designs/layers/test/input_layer/tb.cpp streams in, so if the
# packing here and the slicing in input_layer.sv ever drift apart one of these
# two test benches breaks.
IMAGE = [255, 128, 0, 64]


def unpack(word, cores=CORES, address_width=ADDR_WIDTH, data_depth=DATA_DEPTH):
    """Pull the per-core pixels back out of a packed word."""
    pad = packing_bits(cores, address_width, data_depth)
    mask = (1 << data_depth) - 1
    return [(word >> (pad + core * data_depth)) & mask for core in range(cores)]


class TestValidation(unittest.TestCase):
    def test_cores_must_divide_pixels(self):
        with self.assertRaises(BadCoreCount):
            sort_pixels([1, 2, 3], 2, ADDR_WIDTH, DATA_DEPTH)

    def test_pixels_must_fit_in_an_address(self):
        # 8 cores x 8 bits needs 64 bits, more than a 36 bit address holds.
        with self.assertRaises(ImpossibleDataPacking):
            sort_pixels(list(range(8)), 8, ADDR_WIDTH, DATA_DEPTH)

    def test_zero_cores_rejected(self):
        with self.assertRaises(BadCoreCount):
            sort_pixels(IMAGE, 0, ADDR_WIDTH, DATA_DEPTH)


class TestSortPixels(unittest.TestCase):
    def test_interleaves_cores(self):
        # Core 0 owns pixels 0-1, core 1 owns pixels 2-3, and address i wants
        # the i-th pixel of each: [c0p0, c1p0, c0p1, c1p1].
        self.assertEqual(
            sort_pixels(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH), [255, 0, 128, 64]
        )

    def test_single_core_is_identity(self):
        self.assertEqual(sort_pixels(IMAGE, 1, ADDR_WIDTH, DATA_DEPTH), IMAGE)

    def test_length_is_preserved(self):
        pixels = list(range(12))
        for cores in (1, 2, 3, 4):
            with self.subTest(cores=cores):
                sorted_pixels = sort_pixels(pixels, cores, ADDR_WIDTH, DATA_DEPTH)
                self.assertEqual(sorted(sorted_pixels), pixels)

    def test_every_pixel_lands_in_the_right_core(self):
        pixels = list(range(12))
        cores = 3
        per_core = len(pixels) // cores

        sorted_pixels = sort_pixels(pixels, cores, ADDR_WIDTH, DATA_DEPTH)

        for offset in range(per_core):
            for core in range(cores):
                self.assertEqual(
                    sorted_pixels[offset * cores + core],
                    pixels[core * per_core + offset],
                )


class TestPackData(unittest.TestCase):
    def test_packing_bits(self):
        self.assertEqual(packing_bits(CORES, ADDR_WIDTH, DATA_DEPTH), 20)
        self.assertEqual(packing_bits(4, 36, 8), 4)

    def test_one_word_per_address(self):
        words = pack_image(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH)
        self.assertEqual(len(words), len(IMAGE) // CORES)

    def test_known_layout(self):
        # word = | core 1 pixel | core 0 pixel | 20 packing bits |
        words = pack_image(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH)
        self.assertEqual(words[0], (255 << 20) | (0 << 28))
        self.assertEqual(words[1], (128 << 20) | (64 << 28))

    def test_words_fit_the_address(self):
        words = pack_image(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH)
        for word in words:
            self.assertLess(word, 1 << ADDR_WIDTH)

    def test_round_trip(self):
        pixels = [7, 200, 13, 255, 0, 99]
        cores = 3
        per_core = len(pixels) // cores

        words = pack_image(pixels, cores, ADDR_WIDTH, DATA_DEPTH)

        for offset, word in enumerate(words):
            unpacked = unpack(word, cores)
            for core in range(cores):
                self.assertEqual(unpacked[core], pixels[core * per_core + offset])

    def test_pack_image_matches_sort_then_pack(self):
        self.assertEqual(
            pack_image(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH),
            pack_data(
                sort_pixels(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH),
                CORES,
                ADDR_WIDTH,
                DATA_DEPTH,
            ),
        )


class TestToMemh(unittest.TestCase):
    def test_format(self):
        words = pack_image(IMAGE, CORES, ADDR_WIDTH, DATA_DEPTH)
        lines = to_memh(words, ADDR_WIDTH).splitlines()

        self.assertEqual(len(lines), len(words))
        for line, word in zip(lines, words):
            # $readmemh wants bare hex digits, fixed to the address width.
            self.assertEqual(len(line), 9)
            self.assertEqual(int(line, 16), word)


if __name__ == "__main__":
    unittest.main()
