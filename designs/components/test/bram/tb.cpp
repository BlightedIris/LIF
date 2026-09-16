#include "cpp/Vbram.h"
#include <cstdint>
#include <cstdio>

// Values must match init.memh next to this file.
static const uint32_t INIT_VALUES[] = {
	0xDEADBEEF, 0xCAFEF00D, 0x00000001, 0x00000002, 0x11111111, 0x22222222,
	0x33333333, 0x44444444, 0x55555555, 0x66666666, 0x77777777, 0x88888888,
};

void tick(Vbram *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vbram *dut) {
	dut->rst = 1;
	tick(dut);
	dut->rst = 0;
	dut->en = 0;
	dut->read = 0;
	dut->write = 0;
	tick(dut);
}

int expect(const char *label, uint64_t got, uint64_t want) {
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

int test_reset(Vbram *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->entry", dut->entry, 0);
	fail += expect("dut->ready", dut->ready, 1);
	fail += expect("dut->invalid_addr", dut->invalid_addr, 0);

	print_result(fail);
	return fail;
}

int test_read(Vbram *dut) {
	int fail = 0;
	reset(dut);

	dut->en = 1;
	dut->read = 1;

	dut->address = 0;
	tick(dut);
	fail += expect("dut->entry (addr 0)", dut->entry, INIT_VALUES[0]);

	dut->address = 1;
	tick(dut);
	fail += expect("dut->entry (addr 1)", dut->entry, INIT_VALUES[1]);

	fail += expect("dut->ready (while reading)", dut->ready, 0);

	dut->read = 0;
	dut->en = 0;

	print_result(fail);
	return fail;
}

int test_write(Vbram *dut) {
	int fail = 0;
	reset(dut);

	dut->en = 1;
	dut->write = 1;
	dut->address = 3;
	dut->write_value = 0x12345678;
	tick(dut);

	dut->write = 0;
	dut->read = 1;
	tick(dut);
	fail += expect("dut->entry (read back)", dut->entry, 0x12345678);

	dut->read = 0;
	dut->en = 0;

	print_result(fail);
	return fail;
}

int test_invalid_addr(Vbram *dut, int addr_count) {
	int fail = 0;
	reset(dut);

	// The address port is $clog2(ADDR_COUNT) bits wide, so this only has
	// something to catch when ADDR_COUNT is not a power of two.
	dut->address = addr_count;
	dut->eval();
	fail += expect("dut->invalid_addr (addr == ADDR_COUNT)", dut->invalid_addr, 1);

	dut->address = addr_count - 1;
	dut->eval();
	fail += expect("dut->invalid_addr (addr in range)", dut->invalid_addr, 0);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vbram *dut = new Vbram(&context);
	int fails = 0;

	printf("=== Testing reset ===\n");
	fails += test_reset(dut);

	printf("=== Testing read ===\n");
	fails += test_read(dut);

	printf("=== Testing write ===\n");
	fails += test_write(dut);

	printf("=== Testing invalid address ===\n");
	fails += test_invalid_addr(dut, 12);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
