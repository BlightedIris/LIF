// Test bench for jtag_image_source.
//
// Drives the tck side the way sld_virtual_jtag would - capture, shift, update
// - and checks what comes out on the clk side. The two clocks are stepped
// independently, because that is the whole point of the module: the host's
// JTAG clock has nothing to do with the design's.
//
// See tb.yaml for the parameters.
#include "cpp/Vjtag_image_source.h"
#include <cstdint>
#include <cstdio>

#define ADDR_WIDTH 36
#define STATUS_WIDTH 12
#define SHIFT_WIDTH ADDR_WIDTH

#define IR_DATA 1
#define IR_CONTROL 2
#define IR_STATUS 3

static int failures = 0;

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
	printf(result ? "=== Test Failed ===\n" : "=== Test passed ===\n");
}

// One design clock edge. tck is held still, so nothing on the JTAG side moves.
void tick_clk(Vjtag_image_source *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

// One JTAG clock edge. The design clock is held still.
void tick_tck(Vjtag_image_source *dut) {
	dut->tck = 0;
	dut->eval();
	dut->tck = 1;
	dut->eval();
}

void reset(Vjtag_image_source *dut) {
	dut->rst = 1;
	dut->tck = 0;
	dut->tdi = 0;
	dut->ir_in = 0;
	dut->virtual_state_cdr = 0;
	dut->virtual_state_sdr = 0;
	dut->virtual_state_udr = 0;
	dut->status = 0;
	tick_clk(dut);
	dut->rst = 0;
	tick_clk(dut);
}

// Let a toggle cross into the design domain and its pulse come and go.
void settle(Vjtag_image_source *dut, int cycles = 6) {
	for (int i = 0; i < cycles; i++) {
		tick_clk(dut);
	}
}

// Shift SHIFT_WIDTH bits in, least significant first, returning what came
// back out of tdo - which is how the host reads a register.
uint64_t shift_dr(Vjtag_image_source *dut, int ir, uint64_t value) {
	uint64_t captured = 0;

	dut->ir_in = ir;
	dut->virtual_state_cdr = 1;
	tick_tck(dut);
	dut->virtual_state_cdr = 0;

	dut->virtual_state_sdr = 1;
	for (int bit = 0; bit < SHIFT_WIDTH; bit++) {
		// tdo presents the current least significant bit before the edge.
		dut->tdi = (value >> bit) & 1;
		dut->eval();
		captured |= (uint64_t)(dut->tdo & 1) << bit;
		tick_tck(dut);
	}
	dut->virtual_state_sdr = 0;

	dut->virtual_state_udr = 1;
	tick_tck(dut);
	dut->virtual_state_udr = 0;
	dut->eval();

	return captured;
}

int test_reset(Vjtag_image_source *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->load_valid", dut->load_valid, 0);
	fail += expect("dut->load_start", dut->load_start, 0);
	fail += expect("dut->run", dut->run, 0);

	print_result(fail);
	return fail;
}

int test_word_arrives_once(Vjtag_image_source *dut) {
	// One update-DR must produce exactly one load_valid, carrying the word
	// that was shifted in. More than one would write the pixel buffer twice.
	int fail = 0;
	reset(dut);

	const uint64_t word = 0xDEADBEEF5ULL;
	shift_dr(dut, IR_DATA, word);

	int pulses = 0;
	uint64_t seen = 0;
	for (int i = 0; i < 12; i++) {
		tick_clk(dut);
		if (dut->load_valid) {
			pulses++;
			seen = dut->load_data;
		}
	}

	fail += expect("load_valid pulses", pulses, 1);
	fail += expect("dut->load_data", seen, word);

	print_result(fail);
	return fail;
}

int test_successive_words(Vjtag_image_source *dut) {
	// The toggle handshake has to work every time, not just on the first
	// word: an image is hundreds of these in a row.
	int fail = 0;
	reset(dut);

	const uint64_t words[4] = {0x000000001ULL, 0xFFFFFFFFFULL, 0x123456789ULL,
							   0x0ULL};
	for (int i = 0; i < 4; i++) {
		shift_dr(dut, IR_DATA, words[i]);

		int pulses = 0;
		uint64_t seen = 0;
		for (int c = 0; c < 12; c++) {
			tick_clk(dut);
			if (dut->load_valid) {
				pulses++;
				seen = dut->load_data;
			}
		}

		char label[48];
		snprintf(label, sizeof(label), "word %d pulses", i);
		fail += expect(label, pulses, 1);
		snprintf(label, sizeof(label), "word %d data", i);
		fail += expect(label, seen, words[i]);
	}

	print_result(fail);
	return fail;
}

int test_control_bits(Vjtag_image_source *dut) {
	int fail = 0;
	reset(dut);

	// bit 0 is load_start
	shift_dr(dut, IR_CONTROL, 0x1);
	int starts = 0, runs = 0;
	for (int i = 0; i < 12; i++) {
		tick_clk(dut);
		starts += dut->load_start;
		runs += dut->run;
	}
	fail += expect("load_start pulses", starts, 1);
	fail += expect("run pulses (none)", runs, 0);

	// bit 1 is run
	shift_dr(dut, IR_CONTROL, 0x2);
	starts = runs = 0;
	for (int i = 0; i < 12; i++) {
		tick_clk(dut);
		starts += dut->load_start;
		runs += dut->run;
	}
	fail += expect("run pulses", runs, 1);
	fail += expect("load_start pulses (none)", starts, 0);

	// A control word of zero must do nothing at all.
	shift_dr(dut, IR_CONTROL, 0x0);
	starts = runs = 0;
	for (int i = 0; i < 12; i++) {
		tick_clk(dut);
		starts += dut->load_start;
		runs += dut->run;
	}
	fail += expect("idle control starts", starts, 0);
	fail += expect("idle control runs", runs, 0);

	print_result(fail);
	return fail;
}

int test_status_readback(Vjtag_image_source *dut) {
	// This is how the host sees the classification, so it has to come back
	// exactly - and only when the status register is selected.
	int fail = 0;
	reset(dut);

	dut->status = 0xA5B;
	// Two tck edges for the synchroniser to take the new value.
	tick_tck(dut);
	tick_tck(dut);

	uint64_t read = shift_dr(dut, IR_STATUS, 0);
	fail += expect("status readback", read & ((1u << STATUS_WIDTH) - 1), 0xA5B);

	// The data register reads back as zero, not as the status.
	read = shift_dr(dut, IR_DATA, 0);
	fail += expect("data register reads zero", read, 0);

	print_result(fail);
	return fail;
}

int test_data_does_not_disturb_control(Vjtag_image_source *dut) {
	// Shifting an image word whose low bits happen to be set must not look
	// like a control command.
	int fail = 0;
	reset(dut);

	shift_dr(dut, IR_DATA, 0xFFFFFFFFFULL);
	int starts = 0, runs = 0;
	for (int i = 0; i < 12; i++) {
		tick_clk(dut);
		starts += dut->load_start;
		runs += dut->run;
	}
	fail += expect("load_start pulses", starts, 0);
	fail += expect("run pulses", runs, 0);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vjtag_image_source *dut = new Vjtag_image_source(&context);

	printf("=== Testing reset ===\n");
	failures += test_reset(dut);

	printf("=== Testing a word arrives exactly once ===\n");
	failures += test_word_arrives_once(dut);

	printf("=== Testing successive words ===\n");
	failures += test_successive_words(dut);

	printf("=== Testing control bits ===\n");
	failures += test_control_bits(dut);

	printf("=== Testing status readback ===\n");
	failures += test_status_readback(dut);

	printf("=== Testing data does not look like control ===\n");
	failures += test_data_does_not_disturb_control(dut);

	printf("=== %s: %d failing test(s) ===\n", failures ? "FAIL" : "PASS",
		   failures);
	delete dut;
	return failures;
}
