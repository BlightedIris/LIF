// input_neuron_calc is a slave: the parent walks indices through it as a two
// stage pipeline. Stage 0 presents rd_index so the membrane state is fetched,
// stage 1 presents wr_index plus the pixel so the result is written back.
//
// sOUT is combinational off the fetched state, so it must be sampled after
// eval() but before the tick that commits the write.
#include "cpp/Vinput_neuron_calc.h"
#include "cpp/Vinput_neuron_calc__Syms.h"
#include <cstdint>
#include <cstdio>

#define NEURON_COUNT 4
#define THRESHOLD 255

void tick(Vinput_neuron_calc *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

uint64_t membrane_at(Vinput_neuron_calc *dut, int index) {
	return dut->input_neuron_calc->membrane[index];
}

int expect(const char *label, uint64_t got, uint64_t want) {
	printf("%s == %llu: ", label, (unsigned long long)want);
	if (got != want) {
		printf("Fail (is %llu)\n", (unsigned long long)got);
		return 1;
	}
	printf("Pass\n");
	return 0;
}

void print_result(int result) {
	if (!result) {
		printf("=== Test passed ===\n");
	} else {
		printf("=== Test Failed ===\n");
	}
}

// Walk every index with clear asserted, the way the layer does after reset.
void clear_all(Vinput_neuron_calc *dut) {
	dut->update = 0;
	dut->clear = 1;
	for (int i = 0; i < NEURON_COUNT; i++) {
		dut->wr_index = i;
		tick(dut);
	}
	dut->clear = 0;
}

// One full pipeline pass over a neuron: fetch its state, then fold in a pixel.
// Returns whether it spiked.
int step_neuron(Vinput_neuron_calc *dut, int index, int pixel) {
	dut->clear = 0;
	dut->update = 0;
	dut->rd_index = index;
	tick(dut);

	dut->wr_index = index;
	dut->pixel = pixel;
	dut->update = 1;
	dut->eval();
	int spiked = dut->sOUT;
	tick(dut);
	dut->update = 0;

	return spiked;
}

int test_clear(Vinput_neuron_calc *dut) {
	int fail = 0;
	clear_all(dut);

	for (int i = 0; i < NEURON_COUNT; i++) {
		char label[48];
		snprintf(label, sizeof(label), "membrane[%d] after clear", i);
		fail += expect(label, membrane_at(dut, i), 0);
	}

	print_result(fail);
	return fail;
}

int test_accumulates(Vinput_neuron_calc *dut) {
	int fail = 0;
	clear_all(dut);

	int spiked = step_neuron(dut, 0, 128);
	fail += expect("sOUT (128, below threshold)", spiked, 0);
	fail += expect("membrane[0]", membrane_at(dut, 0), 128);

	spiked = step_neuron(dut, 0, 100);
	fail += expect("sOUT (228, still below)", spiked, 0);
	fail += expect("membrane[0]", membrane_at(dut, 0), 228);

	print_result(fail);
	return fail;
}

int test_fires_and_carries_remainder(Vinput_neuron_calc *dut) {
	int fail = 0;
	clear_all(dut);

	step_neuron(dut, 1, 128);
	int spiked = step_neuron(dut, 1, 128);
	fail += expect("sOUT (256 crosses threshold)", spiked, 1);
	fail += expect("membrane[1] (256 - 255)", membrane_at(dut, 1), 1);

	print_result(fail);
	return fail;
}

int test_neurons_are_independent(Vinput_neuron_calc *dut) {
	// Each index must keep its own membrane; a bright neuron must not drag its
	// neighbours over the threshold.
	int fail = 0;
	clear_all(dut);

	for (int step = 0; step < 3; step++) {
		step_neuron(dut, 0, THRESHOLD);
		step_neuron(dut, 1, 0);
		step_neuron(dut, 2, 64);
		step_neuron(dut, 3, 0);
	}

	fail += expect("membrane[0] (fires every step)", membrane_at(dut, 0), 0);
	fail += expect("membrane[1] (dark)", membrane_at(dut, 1), 0);
	fail += expect("membrane[2] (3 x 64)", membrane_at(dut, 2), 192);
	fail += expect("membrane[3] (dark)", membrane_at(dut, 3), 0);

	print_result(fail);
	return fail;
}

int test_firing_rate(Vinput_neuron_calc *dut) {
	// Brightness maps onto rate: over 8 timesteps a full pixel fires every
	// time, a half pixel every other, a quarter pixel every fourth.
	int fail = 0;
	clear_all(dut);

	const int pixels[NEURON_COUNT] = {THRESHOLD, 128, 64, 0};
	const int expected[NEURON_COUNT] = {8, 4, 2, 0};
	int spikes[NEURON_COUNT] = {0, 0, 0, 0};

	for (int step = 0; step < 8; step++) {
		for (int i = 0; i < NEURON_COUNT; i++) {
			spikes[i] += step_neuron(dut, i, pixels[i]);
		}
	}

	for (int i = 0; i < NEURON_COUNT; i++) {
		char label[64];
		snprintf(label, sizeof(label), "neuron %d (pixel %d) spike count", i,
				 pixels[i]);
		fail += expect(label, spikes[i], expected[i]);
	}

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vinput_neuron_calc *dut = new Vinput_neuron_calc(&context);
	int fails = 0;

	printf("=== Testing clear ===\n");
	fails += test_clear(dut);

	printf("=== Testing accumulate ===\n");
	fails += test_accumulates(dut);

	printf("=== Testing fire and carry remainder ===\n");
	fails += test_fires_and_carries_remainder(dut);

	printf("=== Testing neurons are independent ===\n");
	fails += test_neurons_are_independent(dut);

	printf("=== Testing firing rate ===\n");
	fails += test_firing_rate(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
