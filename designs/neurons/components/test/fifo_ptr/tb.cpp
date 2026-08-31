#include "cpp/Vfifo_ptr.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <stdio.h>
#include <string>

// Parameters are handed to the test bench as plusargs (+NAME=value) by the
// CI test runner so they stay in sync with the -G values the module was
// verilated with.
int get_param(int argc, char **argv, const char *name, int fallback) {
	std::string prefix = std::string("+") + name + "=";
	for (int i = 1; i < argc; i++) {
		std::string arg(argv[i]);
		if (arg.rfind(prefix, 0) == 0) {
			return std::stoi(arg.substr(prefix.size()));
		}
	}
	return fallback;
}

void print_result(int result) {
	if (!result) {
		printf("=== Test passed ===\n");
	} else {
		printf("=== Test Failed ===\n");
	}
}

void dump_state(Vfifo_ptr *dut) {
	printf("FULL: %d\n", dut->full);
	printf("EMPTY: %d\n", dut->empty);
	printf("READ_PTR: %d\n", dut->read_ptr);
	printf("WRITE_PTR: %d\n", dut->write_ptr);
}

void tick(Vfifo_ptr *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vfifo_ptr *dut) {
	dut->rst = 1;
	tick(dut);
	dut->rst = 0;
	tick(dut);
}

int test_reset(Vfifo_ptr *dut) {
	int fail = 0;

	reset(dut);
	printf("--- Assert state ---\n");
	printf("dut->empty == 1: ");
	if (dut->empty != 1) {
		printf("Reset logic doesn't make empty high\n");
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->full == 0: ");
	if (dut->full != 0) {
		printf("Reset logic doesn't make full low\n");
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->read_ptr == 0: ");
	if (dut->read_ptr != 0) {
		printf("Reset logic doesn't make read_ptr be at 0\n");
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->write_ptr == 0: ");
	if (dut->write_ptr != 0) {
		printf("Reset logic doesn't make read_ptr be at 0\n");
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	print_result(fail);
	return fail;
}

void push_fifo(Vfifo_ptr *dut) {
	dut->push = 1;
	tick(dut);
	dut->push = 0;
	tick(dut);
}

void pop_fifo(Vfifo_ptr *dut) {
	dut->pop = 1;
	tick(dut);
	dut->pop = 0;
	tick(dut);
}

void pop_and_push_fifo(Vfifo_ptr *dut) {
	dut->pop = 1;
	dut->push = 1;
	tick(dut);
	dut->pop = 0;
	dut->push = 0;
	tick(dut);
}

void fill_fifo(Vfifo_ptr *dut, int fifo_depth) {
	for (int i = 0; i < std::pow(2, fifo_depth) + 1; i++) {
		push_fifo(dut);
	}
}

void empty_fifo(Vfifo_ptr *dut, int fifo_depth) {
	for (int i = 0; i < std::pow(2, fifo_depth) + 1; i++) {
		pop_fifo(dut);
	}
}

int test_push(Vfifo_ptr *dut, int fifo_depth) {
	int fail = 0;
	reset(dut);

	printf("--- Push ---\n");
	push_fifo(dut);
	printf("write_ptr == 1: ");
	if (dut->write_ptr != 1) {
		printf("Write Pointer should be 1 -> it is %d\n", dut->write_ptr);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("full == 0: ");
	if (dut->full != 0) {
		printf("fifo is indicating it is full when it shouldn't be.\n");
		fail = 1;
		printf("Fail\n");

	} else {
		printf("Pass\n");
	}

	printf("empty == 0: ");
	if (dut->empty != 0) {
		printf("fifo is is empty when it shouldn't be.\n");
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	reset(dut);

	fill_fifo(dut, fifo_depth);
	pop_fifo(dut);
	push_fifo(dut);

	printf("--- Overflow ---\n");
	printf("write_ptr == 1: ");
	// Here we expect the fifo to have overflown so it shouldl be 1
	if (dut->write_ptr != 1) {
		printf("Fifo isn't full\n -> Should be: %d\n -> Is: %d\n",
			   fifo_depth - 1, dut->write_ptr);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("full == 1: ");
	if (dut->full != 1) {
		printf("Should be full, but it is indicating it isn't\n");
		dump_state(dut);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	print_result(fail);

	return fail;
};

int test_pop(Vfifo_ptr *dut, int fifo_depth) {
	int fail = 0;
	reset(dut);
	fill_fifo(dut, fifo_depth);

	pop_fifo(dut);
	printf("--- Pop fifo ---\n");

	printf("!dut->empty && !dut->full: ");
	if (dut->empty || dut->full) {
		printf("Buffer is either empty of full when it shouldn't be\n");
		dump_state(dut);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	printf("dut->read_ptr == 1: ");
	if (dut->read_ptr != 1) {
		printf("read pointer should be 1, is %d\n", dut->read_ptr);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	empty_fifo(dut, fifo_depth);

	printf("dut->empty: ");
	if (!dut->empty) {
		printf("Should be empty, but it's not...\n");
		dump_state(dut);
		fail = 1;
		printf("Fail\n");
	} else {
		printf("Pass\n");
	}

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);
	int depth = get_param(argc, argv, "DEPTH", 4);

	Vfifo_ptr *dut = new Vfifo_ptr(&context);
	int fails = 0;

	printf("=== Testing reset ===\n");
	fails += test_reset(dut);

	printf("=== Testing push ===\n");
	fails += test_push(dut, depth);

	printf("=== Testing pop ===\n");
	fails += test_pop(dut, depth);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
