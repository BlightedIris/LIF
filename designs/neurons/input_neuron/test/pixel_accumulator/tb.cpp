// pixel_accumulator is purely combinational, so every case is just drive and
// evaluate. THRESHOLD is 255 (see tb.yaml), the brightest 8-bit pixel.
#include "cpp/Vpixel_accumulator.h"
#include <cstdint>
#include <cstdio>

#define THRESHOLD 255

void print_result(int result) {
	if (!result) {
		printf("=== Test passed ===\n");
	} else {
		printf("=== Test Failed ===\n");
	}
}

int check(Vpixel_accumulator *dut, int potential, int pixel, int want_spike,
		  int want_potential) {
	dut->potential_in = potential;
	dut->pixel_data_in = pixel;
	dut->eval();

	int fail = 0;
	printf("v=%d + pixel=%d -> spike %d, v' %d: ", potential, pixel, want_spike,
		   want_potential);
	if (dut->sOUT != want_spike || (int)dut->potential_out != want_potential) {
		printf("Fail (got spike %d, v' %d)\n", dut->sOUT,
			   (int)dut->potential_out);
		fail = 1;
	} else {
		printf("Pass\n");
	}
	return fail;
}

int test_below_threshold(Vpixel_accumulator *dut) {
	int fail = 0;

	fail += check(dut, 0, 0, 0, 0);
	fail += check(dut, 0, 128, 0, 128);
	fail += check(dut, 100, 54, 0, 154);
	// Exactly one short of firing.
	fail += check(dut, 0, THRESHOLD - 1, 0, THRESHOLD - 1);

	print_result(fail);
	return fail;
}

int test_fires_and_resets(Vpixel_accumulator *dut) {
	int fail = 0;

	// The brightest pixel fires straight from rest and lands back on zero, so
	// it keeps firing every timestep.
	fail += check(dut, 0, THRESHOLD, 1, 0);
	// Exactly at the threshold counts as a spike.
	fail += check(dut, 200, 55, 1, 0);

	print_result(fail);
	return fail;
}

int test_reset_by_subtraction(Vpixel_accumulator *dut) {
	int fail = 0;

	// Overshoot is carried forward rather than thrown away, which is what
	// keeps the firing rate proportional to brightness.
	fail += check(dut, 128, 128, 1, 1);
	fail += check(dut, THRESHOLD, THRESHOLD, 1, THRESHOLD);

	print_result(fail);
	return fail;
}

int test_rate_is_proportional(Vpixel_accumulator *dut) {
	// Walk the cell the way a core does - feed the same pixel every timestep
	// and count spikes - to confirm brightness maps onto rate.
	int fail = 0;

	const int pixels[] = {THRESHOLD, 128, 64, 0};
	const int expected[] = {8, 4, 2, 0};

	for (int p = 0; p < 4; p++) {
		int potential = 0;
		int spikes = 0;
		for (int step = 0; step < 8; step++) {
			dut->potential_in = potential;
			dut->pixel_data_in = pixels[p];
			dut->eval();
			spikes += dut->sOUT;
			potential = dut->potential_out;
		}
		printf("pixel %d spikes %d times in 8 steps: ", pixels[p], expected[p]);
		if (spikes != expected[p]) {
			printf("Fail (fired %d)\n", spikes);
			fail = 1;
		} else {
			printf("Pass\n");
		}
	}

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vpixel_accumulator *dut = new Vpixel_accumulator(&context);
	int fails = 0;

	printf("=== Testing below threshold ===\n");
	fails += test_below_threshold(dut);

	printf("=== Testing fires and resets ===\n");
	fails += test_fires_and_resets(dut);

	printf("=== Testing reset by subtraction ===\n");
	fails += test_reset_by_subtraction(dut);

	printf("=== Testing rate is proportional to brightness ===\n");
	fails += test_rate_is_proportional(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
