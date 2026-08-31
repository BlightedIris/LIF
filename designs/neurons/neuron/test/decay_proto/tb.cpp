#include "Vdecay_proto_decay_proto.h"
#include "cpp/Vdecay_proto.h"
#include <cstdint>
#include <cstdio>
#include <string>

void tick(Vdecay_proto *dut) {
	dut->clk = 1;
	dut->eval();
	dut->clk = 0;
	dut->eval();
}

void print_result(int result) {
	if (!result) {
		printf("=== Test passed ===\n");
	} else {
		printf("=== Test Failed ===\n");
	}
}

void reset(Vdecay_proto *dut) {
	dut->rst = 1;
	tick(dut);
	dut->rst = 0;
	tick(dut);
}

int test_reset(Vdecay_proto *dut) {
	int fail = 0;

	reset(dut);
	printf("dut->done == 0: ");
	if (dut->done != 0) {
		fail = 1;
		printf("Fail\n");
		printf("Done is not set to 0\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->membrane_potential == 0: ");
	if (dut->membrane_potential != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->gate == 0: ");
	if (dut->gate != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->threshold == 0: ");
	if (dut->threshold != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->bias == 0: ");
	if (dut->bias != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->decay == 0: ");
	if (dut->decay != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->refractory_power == 0: ");
	if (dut->refractory_power != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	printf("dut->store == 0: ");
	if (dut->store != 0) {
		fail = 1;
		printf("Fail\n");
		printf("\n");
	} else {
		printf("Pass\n");
	}
	print_result(fail);

	return fail;
}

void stream(Vdecay_proto *dut) {
	dut->start = 1;
	tick(dut);
	dut->start = 0;
	tick(dut);
}

int test_stream(Vdecay_proto *dut) {
	int fail = 0;
	reset(dut);

	int potential = 100;
	int connections = 6;
	dut->entry = ((uint64_t)potential << 12) | connections;

	stream(dut);

	printf("dut->membrane_potential == %d: ", potential);
	if (dut->membrane_potential != potential) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->store == 1: ");
	if (!dut->store) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	int gate = 100;
	int threshold = 200;
	dut->entry = ((uint64_t)gate << 18) | threshold;
	stream(dut);

	printf("dut->store == 0: ");
	if (dut->store) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->gate == 100: ");
	if (dut->gate != gate) {
		fail = 1;
		printf("Fail\n");
		printf("Should be: %d\nIs: %d\n", gate, dut->gate);
	} else {
		printf("Pass\n");
	}

	printf("dut->threshold == 200: ");
	if (dut->threshold != threshold) {
		fail = 1;
		printf("Fail\n");
		printf("Should be: %d\nIs: %d\n", threshold, dut->threshold);
	} else {
		printf("Pass\n");
	}

	int bias = 50;
	int decay = 8;
	int refractory_power = 2;
	dut->entry =
		((uint64_t)bias << 24) | ((uint64_t)decay << 12) | refractory_power;
	stream(dut);

	printf("dut->store == 0: ");
	if (dut->store) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->bias == %d: ", bias);
	if (dut->bias != bias) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->decay == %d: ", decay);
	if (dut->decay != decay) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->refractory_power == %d: ", refractory_power);
	if (dut->refractory_power != refractory_power) {
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	int weights[] = {10, 10, 10, 10, 10, 10};
	int sINs = (1 << 4) | (1 << 3) | 1;

	dut->sINs = sINs;

	for (int i = 0; i < 3; i++) {
		dut->entry =
			(((uint64_t)weights[2 * i] << 28) | ((uint64_t)(2 * i) << 18) |
			 ((uint64_t)weights[2 * i + 1] << 10) | (2 * i + 1));
		stream(dut);
	}

	printf("dut->done == 1: ");
	if (!dut->done) {
		printf("Fail\n");
		printf("End flag didn't raise\n");
		fail = 1;
	} else {
		printf("Pass\n");
	}

	printf("weight_sum == 30: ");
	if (dut->weight_sum != 30) {
		fail = 1;
		printf("Fail\n");
		printf("Should be: %d\nIs: %d\n", 30, dut->weight_sum);
	} else {
		printf("Pass\n");
	}

	return fail;
}

int test_cleanup(Vdecay_proto *dut) {
	int fail = 0;

	if (!dut->done) {
		printf("Bad DUT state, skipping...\n");
		return 0;
	}

	dut->ack = 1;
	tick(dut);

	printf("dut->done == 0: ");
	if (dut->done) {
		fail=1;
		printf("Fail\n");	
	} else {
		printf("Pass\n");
	}

	printf("dut->count == 0: ");
	if (dut->decay_proto->count != 0) {
		fail=1;
		printf("Fail\n");	
	} else {
		printf("Pass\n");
	}

	printf("dut->connection_count == 0: ");
	if (dut->connection_count != 0) {
		fail=1;
		printf("Fail\n");	
	} else {
		printf("Pass\n");
	}
	
	printf("dut->current_weight_sum == 0: ");
	if (dut->decay_proto->current_weight_sum != 0) {
		fail=1;
		printf("Fail\n");	
	} else {
		printf("Pass\n");
	}

	printf("dut->weight_sum == 0: ");
	if (dut->weight_sum != 0) {
		fail=1;
		printf("Fail\n");	
	} else {
		printf("Pass\n");
	}



	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vdecay_proto *dut = new Vdecay_proto(&context);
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
