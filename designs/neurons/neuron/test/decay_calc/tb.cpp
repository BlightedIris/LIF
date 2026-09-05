#include "cpp/Vdecay_calc.h"
#include <cstdint>
#include <cstdio>

void tick(Vdecay_calc *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vdecay_calc *dut) {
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

void print_result(int result) {
	if (!result) {
		printf("=== Test passed ===\n");
	} else {
		printf("=== Test Failed ===\n");
	}
}

int test_reset(Vdecay_calc *dut) {
	int fail = 0;

	dut->en = 0;
	dut->threshold = 100;
	reset(dut);

	fail += expect("dut->final_potential", dut->final_potential, 0);
	fail += expect("dut->valid_o", dut->valid_o, 0);
	fail += expect("dut->sOUT", dut->sOUT, 0);

	print_result(fail);
	return fail;
}

int test_accumulate(Vdecay_calc *dut) {
	int fail = 0;
	reset(dut);

	// gate/bias 0 and a large decay shift so the leak term vanishes and
	// the membrane should just integrate weight_in every cycle.
	dut->en = 1;
	dut->weight_in = 100;
	dut->bias = 0;
	dut->gate = 0;
	dut->decay = 11;
	dut->refractory_power = 11;
	dut->threshold = 100000;

	tick(dut);
	fail += expect("dut->valid_o", dut->valid_o, 1);
	fail += expect("dut->final_potential (1 tick)", dut->final_potential, 100);

	tick(dut);
	fail += expect("dut->final_potential (2 ticks)", dut->final_potential, 200);

	dut->en = 0;

	print_result(fail);
	return fail;
}

int test_spike(Vdecay_calc *dut) {
	int fail = 0;
	reset(dut);

	dut->en = 1;
	dut->weight_in = 100;
	dut->bias = 0;
	dut->gate = 0;
	dut->decay = 11;
	dut->refractory_power = 11;
	dut->threshold = 150;

	tick(dut);
	fail += expect("dut->sOUT (below threshold)", dut->sOUT, 0);

	tick(dut);
	// membrane should now be at 200 >= 150
	fail += expect("dut->sOUT (above threshold)", dut->sOUT, 1);

	dut->en = 0;

	print_result(fail);
	return fail;
}

int test_seed(Vdecay_calc *dut) {
	// On the cycle en rises the membrane starts from potential_in rather than
	// from zero, so a neuron resumes the potential its record was holding.
	int fail = 0;
	reset(dut);

	dut->bias = 0;
	dut->gate = 0;
	dut->decay = 11;
	dut->refractory_power = 11;
	dut->threshold = 100000;
	dut->weight_in = 100;
	dut->potential_in = 50;

	dut->en = 1;
	tick(dut);
	// seed 50, gate 0 so no leak, + weight_in 100
	fail += expect("dut->final_potential (seeded)", dut->final_potential, 150);

	// While en stays high it keeps integrating its own state, ignoring
	// potential_in.
	tick(dut);
	fail += expect("dut->final_potential (2nd tick)", dut->final_potential, 250);

	dut->en = 0;
	dut->potential_in = 0;

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vdecay_calc *dut = new Vdecay_calc(&context);
	int fails = 0;

	printf("=== Testing reset ===\n");
	fails += test_reset(dut);

	printf("=== Testing accumulate ===\n");
	fails += test_accumulate(dut);

	printf("=== Testing spike ===\n");
	fails += test_spike(dut);

	printf("=== Testing seed from potential_in ===\n");
	fails += test_seed(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
