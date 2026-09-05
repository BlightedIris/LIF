// Integration test for the composite neuron_calc module.
//
// The expected values below are derived from init.memh (see tb.yaml for the
// record layout). Both neurons share the same parameters and weights and
// differ only in threshold:
//   base_voltage    = (gate >> refractory_power) + bias = (256 >> 2) + 0 = 64
//   weight_sum      = 20 (index 0) + 20 (index 1) = 40, both driven by sINs
//   final_potential = base_voltage + weight_sum = 104
//   neuron 0: threshold 100 -> 104 >= 100 -> spikes
//   neuron 1: threshold 500 -> 104 <  500 -> stays quiet
// Syms.h is included (rather than the parameter-mangled bram header) because
// its name is stable; it gives the tb access to the bram contents so the
// write-back can be checked.
#include "cpp/Vneuron_calc.h"
#include "cpp/Vneuron_calc__Syms.h"
#include <cstdint>
#include <cstdio>

#define MAX_TICKS 1000
#define WORDS_PER_RECORD 4

#define EXPECTED_POTENTIAL 104
#define EXPECTED_SOUTS 0b01
#define CONNECTION_COUNT 2

// Untouched init.memh words per record, to prove the write-back only hits
// word 0. The records differ in word 1 because their thresholds differ.
static const uint64_t UNTOUCHED[][WORDS_PER_RECORD - 1] = {
	{0x004000064ULL, 0x000003002ULL, 0x140005001ULL},
	{0x0040001f4ULL, 0x000003002ULL, 0x140005001ULL}};

void tick(Vneuron_calc *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vneuron_calc *dut) {
	dut->rst = 1;
	tick(dut);
	dut->rst = 0;
	tick(dut);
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

int expect_hex(const char *label, uint64_t got, uint64_t want) {
	printf("%s == 0x%llx: ", label, (unsigned long long)want);
	if (got != want) {
		printf("Fail (is 0x%llx)\n", (unsigned long long)got);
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

uint64_t ram_at(Vneuron_calc *dut, int addr) {
	return dut->neuron_calc->neuron_state->ram[addr];
}

int test_reset(Vneuron_calc *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->ready", dut->ready, 0);
	fail += expect("dut->sOUTs", dut->sOUTs, 0);

	print_result(fail);
	return fail;
}

int test_full_pass(Vneuron_calc *dut) {
	int fail = 0;
	reset(dut);

	// Neurons 0 and 1 of the previous layer spiked; both records in
	// init.memh reference exactly those two with weight 20 each.
	dut->sINs = 0b000011;

	int ticks = 0;
	while (!dut->ready && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}

	printf("ready after %d tick(s)\n", ticks);
	fail += expect("dut->ready", dut->ready, 1);
	fail += expect("dut->sOUTs", dut->sOUTs, EXPECTED_SOUTS);

	print_result(fail);
	return fail;
}

int test_write_back(Vneuron_calc *dut) {
	// Each record's word 0 must be rewritten in place as
	// { final_potential, connection_count }, leaving the rest of the
	// record alone.
	int fail = 0;
	uint64_t expected_word =
		((uint64_t)EXPECTED_POTENTIAL << 12) | CONNECTION_COUNT;

	for (int record = 0; record < 2; record++) {
		int base = record * WORDS_PER_RECORD;
		char label[64];

		snprintf(label, sizeof(label), "ram[%d] (neuron %d state)", base,
				 record);
		fail += expect_hex(label, ram_at(dut, base), expected_word);

		for (int i = 1; i < WORDS_PER_RECORD; i++) {
			snprintf(label, sizeof(label), "ram[%d] (untouched)", base + i);
			fail +=
				expect_hex(label, ram_at(dut, base + i), UNTOUCHED[record][i - 1]);
		}
	}

	print_result(fail);
	return fail;
}

int test_second_pass(Vneuron_calc *dut) {
	// The potentials written back by the first pass must be picked up as the
	// starting membrane voltage of the second. This is what makes the neuron
	// a leaky *integrate* and fire cell rather than a stateless function, and
	// it is the only thing that gives the write-back a purpose. rst does not
	// clear the bram, so a new timestep is just a reset plus another pass.
	//
	//   neuron 0 fired last pass, so it resets by subtraction:
	//     seed 104 > threshold 100 -> 104 - 100 = 4, no spike
	//   neuron 1 keeps integrating below its threshold:
	//     seed 104 < gate 256 -> 104 + ((256 - 104) >> 2) = 142
	//     142 + weight_sum 40 = 182, still under threshold 500 -> no spike
	int fail = 0;
	reset(dut);
	dut->sINs = 0b000011;

	int ticks = 0;
	while (!dut->ready && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}

	printf("ready after %d tick(s)\n", ticks);
	fail += expect("dut->ready", dut->ready, 1);
	fail += expect("dut->sOUTs", dut->sOUTs, 0b00);
	fail += expect_hex("ram[0] (neuron 0 resumed)", ram_at(dut, 0),
					   ((uint64_t)4 << 12) | CONNECTION_COUNT);
	fail += expect_hex("ram[4] (neuron 1 resumed)", ram_at(dut, 4),
					   ((uint64_t)182 << 12) | CONNECTION_COUNT);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vneuron_calc *dut = new Vneuron_calc(&context);
	int fails = 0;

	printf("=== Testing reset ===\n");
	fails += test_reset(dut);

	printf("=== Testing full pass ===\n");
	fails += test_full_pass(dut);

	printf("=== Testing write back ===\n");
	fails += test_write_back(dut);

	printf("=== Testing second pass (state carries over) ===\n");
	fails += test_second_pass(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
