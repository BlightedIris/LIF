// image_loader accepts a stream of packed bram words and writes them into the
// pixel buffer in order. ADDR_COUNT is 4 (see tb.yaml).
#include "cpp/Vimage_loader.h"
#include <cstdint>
#include <cstdio>

#define ADDR_COUNT 4

static const uint64_t IMAGE[ADDR_COUNT] = {0x0FF00000ULL, 0x408000000ULL,
										   0x123456789ULL, 0x0ABCDEF01ULL};

void tick(Vimage_loader *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vimage_loader *dut) {
	dut->rst = 1;
	dut->load_start = 0;
	dut->in_valid = 0;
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

int test_reset(Vimage_loader *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->busy", dut->busy, 0);
	fail += expect("dut->image_valid", dut->image_valid, 0);
	fail += expect("dut->in_ready", dut->in_ready, 0);
	fail += expect("dut->wr_en", dut->wr_en, 0);

	print_result(fail);
	return fail;
}

int test_ignores_data_before_start(Vimage_loader *dut) {
	// Without a load_start the loader must not write anything, so a noisy
	// transport cannot corrupt the buffer between images.
	int fail = 0;
	reset(dut);

	dut->in_valid = 1;
	dut->in_data = IMAGE[0];
	dut->eval();

	fail += expect("dut->wr_en (no load_start)", dut->wr_en, 0);
	fail += expect("dut->in_ready (no load_start)", dut->in_ready, 0);

	dut->in_valid = 0;

	print_result(fail);
	return fail;
}

int load_image(Vimage_loader *dut, const uint64_t *words, int count) {
	int fail = 0;

	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;
	dut->eval();

	fail += expect("dut->busy (after load_start)", dut->busy, 1);
	fail += expect("dut->image_valid (mid load)", dut->image_valid, 0);
	fail += expect("dut->in_ready (mid load)", dut->in_ready, 1);

	for (int i = 0; i < count; i++) {
		dut->in_valid = 1;
		dut->in_data = words[i];
		dut->eval();

		char label[64];
		snprintf(label, sizeof(label), "dut->wr_en (word %d)", i);
		fail += expect(label, dut->wr_en, 1);
		snprintf(label, sizeof(label), "dut->wr_addr (word %d)", i);
		fail += expect(label, dut->wr_addr, i);
		snprintf(label, sizeof(label), "dut->wr_data (word %d)", i);
		fail += expect(label, dut->wr_data, words[i]);

		tick(dut);
	}

	dut->in_valid = 0;
	dut->eval();
	return fail;
}

int test_full_load(Vimage_loader *dut) {
	int fail = 0;
	reset(dut);

	fail += load_image(dut, IMAGE, ADDR_COUNT);

	fail += expect("dut->busy (after last word)", dut->busy, 0);
	fail += expect("dut->image_valid (after last word)", dut->image_valid, 1);
	fail += expect("dut->wr_en (after last word)", dut->wr_en, 0);

	print_result(fail);
	return fail;
}

int test_stalls_when_source_pauses(Vimage_loader *dut) {
	// The host is allowed to go quiet mid image; the write pointer must hold
	// its place rather than skipping addresses.
	int fail = 0;
	reset(dut);

	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;

	dut->in_valid = 1;
	dut->in_data = IMAGE[0];
	dut->eval();
	fail += expect("dut->wr_addr (word 0)", dut->wr_addr, 0);
	tick(dut);

	// Source goes quiet for a few cycles.
	dut->in_valid = 0;
	for (int i = 0; i < 3; i++) {
		dut->eval();
		fail += expect("dut->wr_en (stalled)", dut->wr_en, 0);
		tick(dut);
	}

	dut->in_valid = 1;
	dut->in_data = IMAGE[1];
	dut->eval();
	fail += expect("dut->wr_addr (resumed at word 1)", dut->wr_addr, 1);
	fail += expect("dut->busy (still loading)", dut->busy, 1);

	dut->in_valid = 0;

	print_result(fail);
	return fail;
}

int test_restart_abandons_partial_image(Vimage_loader *dut) {
	// A fresh load_start mid transfer restarts at address zero, so the host can
	// abandon a half sent image.
	int fail = 0;
	reset(dut);

	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;

	dut->in_valid = 1;
	dut->in_data = IMAGE[0];
	dut->eval();
	tick(dut);
	dut->in_valid = 0;

	// Restart before the image finished.
	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;

	dut->in_valid = 1;
	dut->in_data = IMAGE[3];
	dut->eval();
	fail += expect("dut->wr_addr (restarted at 0)", dut->wr_addr, 0);
	fail += expect("dut->image_valid (restarted)", dut->image_valid, 0);
	dut->in_valid = 0;

	print_result(fail);
	return fail;
}

int test_reload_replaces_image(Vimage_loader *dut) {
	int fail = 0;
	reset(dut);

	fail += load_image(dut, IMAGE, ADDR_COUNT);
	fail += expect("dut->image_valid (first image)", dut->image_valid, 1);

	// A second full image must be accepted the same way.
	fail += load_image(dut, IMAGE, ADDR_COUNT);
	fail += expect("dut->image_valid (second image)", dut->image_valid, 1);
	fail += expect("dut->busy (second image done)", dut->busy, 0);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vimage_loader *dut = new Vimage_loader(&context);
	int fails = 0;

	printf("=== Testing reset ===\n");
	fails += test_reset(dut);

	printf("=== Testing data ignored before start ===\n");
	fails += test_ignores_data_before_start(dut);

	printf("=== Testing full load ===\n");
	fails += test_full_load(dut);

	printf("=== Testing stall mid image ===\n");
	fails += test_stalls_when_source_pauses(dut);

	printf("=== Testing restart abandons partial image ===\n");
	fails += test_restart_abandons_partial_image(dut);

	printf("=== Testing reload replaces image ===\n");
	fails += test_reload_replaces_image(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
