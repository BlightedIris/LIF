// Integration test for a generated hidden layer: reset it, run timesteps, and
// check the spikes against the software reference.
//
// There is no hand written layer_0.sv - the module is emitted by
// designs/layers/hidden_layer.py - so this bench is driven from
// TestGeneratedRtl in tb.py, which generates the module and its weight files
// first and then passes the reference answers in as plusargs.
//
// Everything the layer should do is decided in software: tb.py builds a layer
// with known parameters, asks reference_step() what the spikes are, and hands
// them here as +expect. This side only drives the handshake and compares.
#include "cpp/Vlayer_0.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

// A small layer settles in a few hundred cycles; this is only here to stop a
// layer that never finishes from hanging the suite.
#define MAX_TICKS 20000

void tick(Vlayer_0 *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vlayer_0 *dut) {
	dut->rst = 1;
	dut->start = 0;
	dut->sINs = 0;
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

static const char *plusarg(int argc, char **argv, const char *name) {
	for (int i = 1; i < argc; i++) {
		if (argv[i][0] == '+' && strncmp(argv[i] + 1, name, strlen(name)) == 0 &&
			argv[i][1 + strlen(name)] == '=') {
			return argv[i] + 2 + strlen(name);
		}
	}
	return nullptr;
}

static uint32_t plusarg_value(int argc, char **argv, const char *name,
							  uint32_t fallback) {
	const char *raw = plusarg(argc, argv, name);
	return raw ? (uint32_t)strtoul(raw, nullptr, 0) : fallback;
}

// Wait for the layer to come back to idle. Returns the ticks it took, which
// the caller compares against MAX_TICKS to tell "slow" from "never".
int wait_done(Vlayer_0 *dut) {
	int ticks = 0;
	while (!dut->done && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}
	return ticks;
}

// One timestep: present the input spikes, pulse start, wait for done.
// `ticks` comes back so a caller can tell whether the layer actually finished.
uint32_t run_timestep(Vlayer_0 *dut, uint32_t sins, int *ticks) {
	dut->sINs = sins;
	dut->start = 1;
	tick(dut);
	dut->start = 0;

	*ticks = wait_done(dut);
	return dut->sOUTs;
}

int test_reset(Vlayer_0 *dut) {
	// done is `!running`, so a layer that has never been started is idle from
	// the first cycle - there is no clear pass here, unlike the input layer.
	int fail = 0;
	reset(dut);

	fail += expect("dut->done (idle after reset)", dut->done, 1);
	fail += expect("dut->sOUTs (no spikes)", dut->sOUTs, 0);

	print_result(fail);
	return fail;
}

int test_idle_without_start(Vlayer_0 *dut) {
	// Without a start pulse the layer must sit still: the cores are held in
	// reset between timesteps precisely so they only run when asked.
	int fail = 0;
	reset(dut);

	dut->sINs = 0x3F;
	for (int i = 0; i < 20; i++) {
		tick(dut);
	}

	fail += expect("dut->done (never left idle)", dut->done, 1);
	fail += expect("dut->sOUTs (no spikes)", dut->sOUTs, 0);

	print_result(fail);
	return fail;
}

int test_timestep_completes(Vlayer_0 *dut, uint32_t sins) {
	// The handshake on its own, before anything is said about the spikes: a
	// start pulse has to take the layer out of idle, and the layer has to come
	// back. The network sequencer waits on this `done` and stalls forever if
	// it never rises.
	int fail = 0;
	reset(dut);

	dut->sINs = sins;
	dut->start = 1;
	tick(dut);
	dut->start = 0;

	fail += expect("dut->done (low once running)", dut->done, 0);

	int ticks = wait_done(dut);
	if (ticks >= MAX_TICKS) {
		printf("  the layer took its start pulse and never returned to idle "
			   "(%d ticks)\n",
			   ticks);
	} else {
		printf("  timestep finished after %d tick(s)\n", ticks);
	}
	fail += expect("dut->done (back to idle)", dut->done, 1);

	print_result(fail);
	return fail;
}

int test_matches_the_reference(Vlayer_0 *dut, uint32_t sins, uint32_t want) {
	int fail = 0;
	reset(dut);

	int ticks = 0;
	uint32_t spikes = run_timestep(dut, sins, &ticks);
	if (ticks >= MAX_TICKS) {
		printf("  layer never finished; the spikes below are whatever the "
			   "outputs happened to hold\n");
		fail += 1;
	}
	fail += expect("dut->sOUTs (step 1)", spikes, want);

	print_result(fail);
	return fail;
}

int test_consecutive_timesteps(Vlayer_0 *dut, uint32_t sins_1, uint32_t want_1,
							   uint32_t sins_2, uint32_t want_2) {
	// The membranes carry over between timesteps, so the second step is only
	// right if the first one wrote its state back.
	int fail = 0;
	reset(dut);

	int ticks = 0;
	uint32_t spikes = run_timestep(dut, sins_1, &ticks);
	if (ticks >= MAX_TICKS) {
		printf("  layer never finished step 1\n");
		fail += 1;
	}
	fail += expect("dut->sOUTs (step 1)", spikes, want_1);

	spikes = run_timestep(dut, sins_2, &ticks);
	if (ticks >= MAX_TICKS) {
		printf("  layer never finished step 2\n");
		fail += 1;
	}
	fail += expect("dut->sOUTs (step 2)", spikes, want_2);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	uint32_t sins_1 = plusarg_value(argc, argv, "sins", 0x07);
	uint32_t want_1 = plusarg_value(argc, argv, "expect", 0);
	uint32_t sins_2 = plusarg_value(argc, argv, "sins2", 0x07);
	uint32_t want_2 = plusarg_value(argc, argv, "expect2", 0);

	int fails = 0;

	// A fresh model per test, not a shared one that gets reset between them.
	// `rst` does not clear the membranes - they live in the cores' brams and
	// are only ever written by $readmemh at power on - so a layer that has run
	// a timestep is not the same layer afterwards, however hard it is reset.
	// Constructing the model again is the only way back to a known state.
	// (This is the same gap TODO.md records for images on a running board.)
	{
		Vlayer_0 dut(&context);
		printf("=== Testing reset ===\n");
		fails += test_reset(&dut);
	}
	{
		Vlayer_0 dut(&context);
		printf("=== Testing idle without start ===\n");
		fails += test_idle_without_start(&dut);
	}
	{
		Vlayer_0 dut(&context);
		printf("=== Testing a timestep completes ===\n");
		fails += test_timestep_completes(&dut, sins_1);
	}
	{
		Vlayer_0 dut(&context);
		printf("=== Testing spikes match the reference ===\n");
		fails += test_matches_the_reference(&dut, sins_1, want_1);
	}
	{
		Vlayer_0 dut(&context);
		printf("=== Testing consecutive timesteps ===\n");
		fails += test_consecutive_timesteps(&dut, sins_1, want_1, sins_2, want_2);
	}

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	return fails;
}
