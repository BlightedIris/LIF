# Generating the network

`designs/networks/network.py` turns a trained PyTorch model into a complete
SystemVerilog design: one module per layer, the weight memories those modules
read, and a top level `network.sv` that sequences them and lets a host swap the
image being evaluated.

```python
from designs.networks.network import Network

network = Network(core_counts=[2, 5, 5, 3])
generated = network.generate_network(Path("build"), "network")
```

That writes:

```
build/
  network.sv              top level: sequencer + layer chain + image refresh
  layers/layer_0.sv       input layer wrapper
  layers/layer_1.sv       hidden layer: one neuron_calc per core
  layers/layer_2.sv
  layers/layer_3.sv
  weights/layer_0/image.memh    blank power-on image
  weights/layer_1/core_0.hex    one weight file per core
  weights/layer_1/core_1.hex
  ...
```

`generate_network` returns a `GeneratedNetwork` describing what a host needs:
the include directories to build with, how many words of what width make up an
image, and how many output neurons to read back.

## Who decides what

The network knows two things the layers cannot: the order they run in, and the
connection to the outside world. Everything else it asks the layers for.

Each layer answers `instantiate_layer(index=..., source=...)` with a
`LayerHookup` (`ptsv/classes/primitives/layer.py`) holding the signal
declarations, the instantiation, and any ports it needs brought out to the top.
The network pastes those in and chains `sOUTs` to the next layer's `sINs`. So
adding a layer type means teaching it to describe itself, not teaching the
network about it.

`layer.create_layer_file(...)` writes that layer's own module, and
`layer.split_weights(...)` writes the memories it reads.

## Computation cores

`Network(core_counts=...)` takes one number for every layer, or a single number
for all of them, and hands it straight down. What it means is up to the layer.

**Hidden layers** put one `neuron_calc` per core and share the neurons out as
evenly as they go, with the remainder going to the first cores - 10 neurons
over 3 cores is 4/3/3. Core *c* owns a contiguous slice of `sOUTs`, matching
the order its weight file was cut in. Nothing has to divide neatly.

**The input layer** does need its cores to divide evenly, because they march
through one shared pixel buffer in lockstep: address *i* holds the *i*-th pixel
of every core (see `designs/io/picture_sorter.py`). Rather than refusing an
awkward count, it rounds the neuron count up and feeds the extra neurons dark
pixels, which never fire. 784 pixels over 5 cores becomes 785 neurons of 157,
and the generated wrapper slices the padding back off so the rest of the
network still sees exactly 784 outputs. It also widens the memory word when the
default 36 bits cannot hold one pixel per core - 5 cores of 8 bit pixels need
40.

Core count is a packaging decision only. The tests build the same network at 1,
2, 5 and a deliberately uneven split and check all of them produce identical
spikes.

## Splitting the weights

A core's memory only holds the records for its own neurons; it has no use for
the rest, and on real hardware no room for them either. `HiddenLayer` owns the
split because it is the thing that decides which neuron belongs to which core.

`split_weights` writes `weights/layer_<n>/core_<c>.hex`, and
`core_address_counts()` gives the `ADDR_COUNT` each core's bram is built with.
Concatenating the per-core files reproduces the whole-layer file exactly, which
is what the test bench checks.

Record layout per neuron, matching `decay_proto.sv`:

| word | contents |
| --- | --- |
| 0 | `{ potential(24), pad, synapse_count(12) }` |
| 1 | `{ gate(18), threshold(18) }` |
| 2 | `{ bias(12), decay(12), refractory_period(12) }` |
| 3+ | `{ weight(8), index(10), weight(8), index(10) }` |

A neuron with no synapses still gets one empty weight word, because
`decay_proto` consumes exactly one when `connection_count` is zero.

With inhibition on, the layer's own previous spikes sit above the previous
layer's in the spike vector, so a synapse index of `in_features + j` is this
layer's neuron *j*. That caps the total sources at `2**10 = 1024`; past that
`_records()` raises `TooManySources` rather than silently writing an index that
wraps.

## Changing the image

`network.sv` brings the input layer's loader out to its own boundary:

```
  pulse load_start                     write pointer clears, image_valid drops
  drive load_valid/load_data           each accepted word lands at the next address
  after image_words words              image_valid rises
```

Then pulse `start` once per timestep and read `sOUTs` when `done` comes back
up. `done` also accounts for the layers clearing their state memories after
reset, so it does not claim to be ready before it is.

The port is deliberately transport agnostic - it is a plain valid/ready word
stream. A USB stack, UART or JTAG bridge on the host side only has to present
one word at a time in the order `designs/io/picture_sorter.py` packs them, so
the transport can be swapped without touching a line of the network. That is
what makes cycling images from a host program possible: reload and the next
timestep evaluates the new image.

`InputLayer.encode_image(image)` does the host half - flatten, clamp, pad,
interleave across cores, pack.

## The reference model

Every layer has an integer `reference_step` that mirrors its RTL exactly: the
same shifts, the same reset-by-subtraction, the same ordering.
`Network.reference_run(image, timesteps)` chains them the way `network.sv`
chains the layers.

This is the golden model. `designs/networks/test/network/tb.py` builds the
generated design with verilator, runs a real MNIST digit through it, and
requires the hardware spikes to equal the reference spikes exactly - for every
core configuration. `designs/layers/test/hidden_layer/tb.py` in turn pins
`reference_step` against the same record that
`designs/neurons/neuron/test/neuron_calc/tb.cpp` checks the RTL with, so the
chain is anchored at both ends.

## Training

```
uv run python training/training_loop.py --epochs 1 --cores 2 --save model.pth
uv run python training/training_loop.py --load model.pth --cores 5 --export-dir build
```

Two things about training are worth knowing, because they decide whether
trained weights mean anything in hardware:

- **Encoding.** `--encoding rate` (the default) drives training with the same
  pixel accumulation the input layer does. The hardware has no way to latency
  encode, so weights trained with `--encoding latency` will not transfer.
- **Quantisation.** `quantise()` rounds the floats into the hardware's integer
  fields. Weights, biases, gates and thresholds share the membrane's scale and
  take the scaling factor; `decay` and `refractory_power` do not, because they
  are shift amounts.

## Known limits

- **Weights are unsigned 8 bit.** `decay_proto` accumulates them into an
  unsigned sum, so a negative trained weight saturates to zero rather than
  wrapping round to 255. Inhibition is meant to come from the separate `inhib`
  matrix instead. This costs accuracy on a trained model, and is the main
  reason a network that classifies well in floating point does worse once
  exported.
- **Synapse indices are 10 bits**, so a layer can see at most 1024 source
  neurons including its own recurrent inhibition. Widening it means widening
  the weight word packing in `decay_proto.sv` at the same time.
- **`ADDR_WIDTH` must equal `ENTRY_DEPTH`** for a hidden layer core; the record
  is streamed straight out of the memory into the protocol decoder.
