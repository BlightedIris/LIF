// Integration test for the input layer: refresh an image over the loader, run
// timesteps, and check that each neuron's spike train matches its pixel's
// brightness.
//
// See tb.yaml for the parameters. 4 neurons across 2 cores, so core 0 owns
// neurons 0-1 and core 1 owns neurons 2-3, and the pixel buffer holds 2
// addresses of { core 1 pixel, core 0 pixel, 20 packing bits }.
#include "cpp/Vinput_layer.h"
#include <cstdint>
#include <cstdio>

#define NEURON_COUNT 4
#define CORE_COUNT 2
#define DATA_DEPTH 8
#define ADDR_WIDTH 36
#define THRESHOLD 255
#define NEURONS_PER_CORE (NEURON_COUNT / CORE_COUNT)
#define PACKING_BITS (ADDR_WIDTH - CORE_COUNT * DATA_DEPTH)
#define MAX_TICKS 1000

// Pixel per input neuron: full brightness, half, dark, quarter.
static const int PIXELS[NEURON_COUNT] = {255, 128, 0, 64};

void tick(Vinput_layer *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

void reset(Vinput_layer *dut) {
	dut->rst = 1;
	dut->start = 0;
	dut->load_start = 0;
	dut->load_valid = 0;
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

// The same packing picture_sorter.py performs: address i carries the i-th
// pixel of every core, cores low to high, padding in the bottom bits.
uint64_t pack_word(int address) {
	uint64_t word = 0;
	for (int core = 0; core < CORE_COUNT; core++) {
		uint64_t pixel = PIXELS[core * NEURONS_PER_CORE + address];
		word |= pixel << (PACKING_BITS + core * DATA_DEPTH);
	}
	return word;
}

// Wait for the layer to finish clearing its membranes after reset.
int wait_done(Vinput_layer *dut) {
	int ticks = 0;
	while (!dut->done && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}
	return ticks;
}

int load_image(Vinput_layer *dut) {
	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;

	for (int address = 0; address < NEURONS_PER_CORE; address++) {
		dut->load_valid = 1;
		dut->load_data = pack_word(address);
		tick(dut);
	}
	dut->load_valid = 0;
	dut->eval();
	return 0;
}

// Run one timestep and return the spikes it produced.
uint32_t run_timestep(Vinput_layer *dut) {
	dut->start = 1;
	tick(dut);
	dut->start = 0;

	int ticks = 0;
	while (!dut->done && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}
	return dut->sOUTs;
}

int test_reset_clears(Vinput_layer *dut) {
	int fail = 0;
	reset(dut);

	fail += expect("dut->sOUTs", dut->sOUTs, 0);
	fail += expect("dut->image_valid", dut->image_valid, 0);

	int ticks = wait_done(dut);
	printf("membrane clear finished after %d tick(s)\n", ticks);
	fail += expect("dut->done", dut->done, 1);

	print_result(fail);
	return fail;
}

int test_ignores_start_without_image(Vinput_layer *dut) {
	// Running before an image has been loaded would stream whatever the buffer
	// happens to hold, so start must be refused until image_valid.
	int fail = 0;
	reset(dut);
	wait_done(dut);

	fail += expect("dut->image_valid", dut->image_valid, 0);

	dut->start = 1;
	tick(dut);
	dut->start = 0;
	for (int i = 0; i < 10; i++) {
		tick(dut);
	}

	fail += expect("dut->done (never left idle)", dut->done, 1);
	fail += expect("dut->sOUTs (no spikes)", dut->sOUTs, 0);

	print_result(fail);
	return fail;
}

int test_load_image(Vinput_layer *dut) {
	int fail = 0;
	reset(dut);
	wait_done(dut);

	load_image(dut);

	fail += expect("dut->image_valid", dut->image_valid, 1);
	fail += expect("dut->done (still idle)", dut->done, 1);

	print_result(fail);
	return fail;
}

int test_first_timestep(Vinput_layer *dut) {
	// Only the fully bright pixel reaches the threshold in one step.
	int fail = 0;
	reset(dut);
	wait_done(dut);
	load_image(dut);

	uint32_t spikes = run_timestep(dut);
	printf("timestep 1 sOUTs: 0b%d%d%d%d\n", (spikes >> 3) & 1,
		   (spikes >> 2) & 1, (spikes >> 1) & 1, spikes & 1);
	fail += expect("dut->sOUTs", spikes, 0b0001);

	print_result(fail);
	return fail;
}

int test_spike_trains(Vinput_layer *dut) {
	// Over four timesteps each neuron's spike pattern must follow its pixel:
	//   neuron 0 (255) fires every step
	//   neuron 1 (128) fires on steps 2 and 4
	//   neuron 2 (0)   never fires
	//   neuron 3 (64)  fires on step 4
	int fail = 0;
	reset(dut);
	wait_done(dut);
	load_image(dut);

	const uint32_t expected[4] = {0b0001, 0b0011, 0b0001, 0b1011};
	int counts[NEURON_COUNT] = {0, 0, 0, 0};

	for (int step = 0; step < 4; step++) {
		uint32_t spikes = run_timestep(dut);

		char label[48];
		snprintf(label, sizeof(label), "timestep %d sOUTs", step + 1);
		fail += expect(label, spikes, expected[step]);

		for (int n = 0; n < NEURON_COUNT; n++) {
			counts[n] += (spikes >> n) & 1;
		}
	}

	const int expected_counts[NEURON_COUNT] = {4, 2, 0, 1};
	for (int n = 0; n < NEURON_COUNT; n++) {
		char label[64];
		snprintf(label, sizeof(label), "neuron %d (pixel %d) spikes in 4 steps",
				 n, PIXELS[n]);
		fail += expect(label, counts[n], expected_counts[n]);
	}

	print_result(fail);
	return fail;
}

int test_refresh_changes_the_spike_train(Vinput_layer *dut) {
	// Reloading must take effect on the next timestep, which is the whole
	// point of the refresh path.
	int fail = 0;
	reset(dut);
	wait_done(dut);
	load_image(dut);
	run_timestep(dut);

	// Second image: blank it out entirely.
	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;
	for (int address = 0; address < NEURONS_PER_CORE; address++) {
		dut->load_valid = 1;
		dut->load_data = 0;
		tick(dut);
	}
	dut->load_valid = 0;

	fail += expect("dut->image_valid (after refresh)", dut->image_valid, 1);

	// Neuron 0 landed back on zero when it fired, and every pixel is now dark,
	// so nothing should reach the threshold again.
	uint32_t spikes = run_timestep(dut);
	fail += expect("dut->sOUTs (blank image)", spikes, 0);
	spikes = run_timestep(dut);
	fail += expect("dut->sOUTs (blank image, again)", spikes, 0);

	print_result(fail);
	return fail;
}

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	Vinput_layer *dut = new Vinput_layer(&context);
	int fails = 0;

	printf("=== Testing reset clears membranes ===\n");
	fails += test_reset_clears(dut);

	printf("=== Testing start ignored without an image ===\n");
	fails += test_ignores_start_without_image(dut);

	printf("=== Testing image load ===\n");
	fails += test_load_image(dut);

	printf("=== Testing first timestep ===\n");
	fails += test_first_timestep(dut);

	printf("=== Testing spike trains ===\n");
	fails += test_spike_trains(dut);

	printf("=== Testing image refresh ===\n");
	fails += test_refresh_changes_the_spike_train(dut);

	printf("=== %s: %d failing test(s) ===\n", fails ? "FAIL" : "PASS", fails);
	delete dut;
	return fails;
}
