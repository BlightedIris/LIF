#include "Vi_decay_proto_i_decay_proto.h"
#include "cpp/Vi_decay_proto.h"
#include <cstdint>
#include <cstdio>

// Packing offsets below assume the parameter values in tb.yaml:
// ENTRY 36, POTENTIAL 24, GATE 18, THRESHOLD 18, BIAS 12, DECAY 12, REFR 12.

void tick(Vi_decay_proto *dut) {
	dut->clk = 1;
	dut->eval();
	dut->clk = 0;
	dut->eval();
}

void reset(Vi_decay_proto *dut) {
	dut->rst = 1;
	tick(dut);
	dut->rst = 0;
	tick(dut);
}

void stream(Vi_decay_proto *dut) {
	dut->start = 1;
	tick(dut);
	dut->start = 0;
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

int test_reset(Vi_decay_proto *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->done", dut->done, 0);
	fail += expect("dut->membrane_potential", dut->membrane_potential, 0);
	fail += expect("dut->gate", dut->gate, 0);
	fail += expect("dut->threshold", dut->threshold, 0);
	fail += expect("dut->bias", dut->bias, 0);
	fail += expect("dut->decay", dut->decay, 0);
	fail += expect("dut->refractory_power", dut->refractory_power, 0);
	fail += expect("dut->store", dut->store, 0);

	print_result(fail);
	return fail;
}

int test_stream(Vi_decay_proto *dut) {
	int fail = 0;
	reset(dut);

	// word 0: { membrane_potential, pad }
	int potential = 100;
	dut->entry = (uint64_t)potential << 12;
	stream(dut);

	fail += expect("dut->membrane_potential", dut->membrane_potential, potential);
	fail += expect("dut->store", dut->store, 1);
	fail += expect("dut->done", dut->done, 0);

	// word 1: { gate, pad, threshold }
	int gate = 100;
	int threshold = 200;
	dut->entry = ((uint64_t)gate << 18) | threshold;
	stream(dut);

	fail += expect("dut->gate", dut->gate, gate);
	fail += expect("dut->threshold", dut->threshold, threshold);
	fail += expect("dut->store", dut->store, 0);
	fail += expect("dut->done", dut->done, 0);

	// word 2: { bias, decay, refractory_power }
	int bias = 50;
	int decay = 8;
	int refractory_power = 2;
	dut->entry =
		((uint64_t)bias << 24) | ((uint64_t)decay << 12) | refractory_power;
	stream(dut);

	fail += expect("dut->bias", dut->bias, bias);
	fail += expect("dut->decay", dut->decay, decay);
	fail += expect("dut->refractory_power", dut->refractory_power, refractory_power);
	fail += expect("dut->store", dut->store, 0);
	fail += expect("dut->done", dut->done, 1);

	print_result(fail);
	return fail;
}

int test_cleanup(Vi_decay_proto *dut) {
	int fail = 0;

	if (!dut->done) {
		printf("Bad DUT state, skipping...\n");
		return 0;
	}

	dut->ack = 1;
	tick(dut);
	dut->ack = 0;

	fail += expect("dut->done", dut->done, 0);
	fail += expect("dut->count", dut->i_decay_proto->count, 0);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vi_decay_proto *dut = new Vi_decay_proto(&context);
	int fails = 0;

	printf("=== Test Reset ===\n");
	fails += test_reset(dut);

	printf("=== Test Stream ===\n");
	fails += test_stream(dut);

	printf("=== Test cleanup ===\n");
	fails += test_cleanup(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
