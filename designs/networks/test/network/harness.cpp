// Drives a generated network the way a host would: push an image in over the
// refresh port, then pulse start once per timestep and read the output layer's
// spikes back out.
//
// Deliberately knows nothing about the network it is driving. The image is
// handed to it as a file of packed hex words (exactly what
// designs/io/picture_sorter.py produces), and the spikes are printed one line
// per timestep for the Python side to compare against its reference model.
//
//   +image=<path>      packed image words, one hex word per line
//   +timesteps=<n>     how many timesteps to run
//
// Prints "SPIKES <t> <hex>" per timestep and "OK" at the end.
// The build directory is passed on the compiler's include path, because
// unlike the checked in test benches this one is built into a temporary
// directory rather than a fixed `cpp/` next to the source.
#include "Vnetwork.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#define MAX_TICKS 2000000

static void tick(Vnetwork *dut) {
	dut->clk = 0;
	dut->eval();
	dut->clk = 1;
	dut->eval();
}

static void reset(Vnetwork *dut) {
	dut->rst = 1;
	dut->start = 0;
	dut->load_start = 0;
	dut->load_valid = 0;
	dut->load_data = 0;
	tick(dut);
	tick(dut);
	dut->rst = 0;
	tick(dut);
}

// The layers clear their state memories after reset before parking in idle,
// so nothing may be asked of the network until done comes back up.
static int wait_done(Vnetwork *dut) {
	int ticks = 0;
	while (!dut->done && ticks < MAX_TICKS) {
		tick(dut);
		ticks++;
	}
	return ticks;
}

static std::vector<uint64_t> read_words(const char *path) {
	std::vector<uint64_t> words;
	FILE *file = fopen(path, "r");
	if (!file) {
		fprintf(stderr, "harness: cannot open image file %s\n", path);
		exit(2);
	}
	char line[256];
	while (fgets(line, sizeof(line), file)) {
		if (line[0] == '\n' || line[0] == '\0') {
			continue;
		}
		words.push_back(strtoull(line, nullptr, 16));
	}
	fclose(file);
	return words;
}

static void load_image(Vnetwork *dut, const std::vector<uint64_t> &words) {
	dut->load_start = 1;
	tick(dut);
	dut->load_start = 0;

	for (size_t i = 0; i < words.size(); i++) {
		dut->load_valid = 1;
		dut->load_data = words[i];
		tick(dut);
	}
	dut->load_valid = 0;
	dut->eval();
}

// One timestep: pulse start, wait for the whole layer chain to drain.
static uint64_t run_timestep(Vnetwork *dut, int *ticks) {
	dut->start = 1;
	tick(dut);
	dut->start = 0;

	// done is still high on the cycle after start, so step past it before
	// waiting for the network to come back.
	tick(dut);
	*ticks = wait_done(dut);
	return (uint64_t)dut->sOUTs;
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

int main(int argc, char **argv) {
	VerilatedContext context;
	context.commandArgs(argc, argv);

	const char *image_path = plusarg(argc, argv, "image");
	const char *timesteps_arg = plusarg(argc, argv, "timesteps");
	if (!image_path || !timesteps_arg) {
		fprintf(stderr, "harness: need +image=<path> and +timesteps=<n>\n");
		return 2;
	}
	int timesteps = atoi(timesteps_arg);

	Vnetwork *dut = new Vnetwork(&context);

	reset(dut);
	int ticks = wait_done(dut);
	printf("READY after %d tick(s)\n", ticks);

	std::vector<uint64_t> words = read_words(image_path);
	load_image(dut, words);
	printf("LOADED %zu word(s), image_valid=%d\n", words.size(),
		   (int)dut->image_valid);

	if (!dut->image_valid) {
		fprintf(stderr, "harness: image did not take\n");
		delete dut;
		return 1;
	}

	for (int t = 0; t < timesteps; t++) {
		int step_ticks = 0;
		uint64_t spikes = run_timestep(dut, &step_ticks);
		printf("SPIKES %d %llx %d\n", t, (unsigned long long)spikes, step_ticks);
		if (step_ticks >= MAX_TICKS) {
			fprintf(stderr, "harness: timestep %d never finished\n", t);
			delete dut;
			return 1;
		}
	}

	printf("OK\n");
	delete dut;
	return 0;
}
