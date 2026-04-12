# SNN FPGA Project — Summary & Roadmap
Link to the [chat](https://claude.ai/share/ba83dea2-66eb-430b-ae8a-8c0ea4c404b7)

## Architecture Decisions (Settled)

### Neuron Model
- **Type**: Leaky Integrate-and-Fire (LIF)
- **Decay**: Exponential, synchronous (per clock tick) — maps directly to Norse's discretisation
- **Threshold**: Fixed
- **Reset**: Hard reset to 0 on spike (hardware simplification over biological soft reset)
- **Resting potential**: Configurable "gate" value — decay trends toward resting potential, not necessarily zero. Implemented as `v_leak` in Norse's `LIFParameters`

### Synapse Model
- Per-connection weights (not per-neuron)
- Each neuron has an input bus; each bus entry has its own weight
- Spike input is binary (0 or 1); receiving neuron accumulates `weight_i * spike_i`
- **Signed weights via 2s complement** — required for inhibitory synapses

### Weight Format
- 12-bit signed integer (2s complement)
- Training in float32 with quantisation-aware training (QAT) before weight export
- Clamp and round weights to target range during forward pass so the network trains to be robust to precision loss

### Inhibition & WTA
- Inhibitory synapses are negative weights — no special hardware required beyond 2s complement
- **Winner-Take-All (WTA)** implemented as a fixed large negative weight broadcast to all neurons in a layer when any neuron fires
- WTA is added post-training as a structural constraint, not a learned parameter
- Purely feedforward topology first; lateral connections added later

### Training Pipeline
- **Framework**: Norse (PyTorch-based SNN library)
- **Task**: MNIST handwritten digit recognition
- **Weight extraction**: `model.state_dict()` → prune → quantise → load to FPGA
- **Pruning strategy**: Iterative magnitude pruning (train → prune small weights → retrain → repeat)
- Norse's `LIFParameters` must be configured to match hardware constants *before* training, not after

### Key LIFParameters to Lock In
| Parameter | Hardware behaviour |
|---|---|
| `tau_mem_inv` | Inverse membrane time constant — must match FPGA decay rate |
| `v_th` | Firing threshold |
| `v_reset` | Hard reset value (0) |
| `v_leak` | Resting potential (gate value) |
| `method` | Surrogate gradient — `super` is default, fine to keep |

---

## What Was Deferred

- **Elapsed-time decay**: Architecturally required for STDP. Not implemented now — synchronous decay is used instead. Revisit when moving to online learning.
- **Writable weight storage**: STDP requires mutable on-chip weights. Current design uses fixed weights loaded at startup. Don't close off this option in the memory architecture.
- **Custom board**: Dev board for now; dedicated PCB is long-term.

---

## Roadmap

### Phase 1 — Software Foundation (Now)
- [ ] Work through Norse introductory notebooks ([intro to spikes](https://norse.github.io/notebooks/intro_spikes.html), [MNIST classifier](https://norse.github.io/notebooks/mnist_classifiers.html))
- [ ] Train a small feedforward SNN on MNIST with Norse
- [ ] Lock in `LIFParameters` to match hardware neuron constants
- [ ] Implement basic QAT: fake-quantise weights to 12-bit range during training
- [ ] Extract weights via `model.state_dict()` and verify shapes match intended topology
- [ ] Validate numerics: does the extracted weight set produce correct classifications in software simulation?

### Phase 2 — Dev Board Validation
- [ ] Implement weight loading from extracted weight file
- [ ] Run MNIST inference on FPGA with fixed small topology
- [ ] Verify neuron dynamics match Norse simulation (membrane trace comparison)
- [ ] Add WTA connectivity as hardcoded structural layer post-training
- [ ] Iterative pruning: establish how aggressively you can prune before accuracy degrades

### Phase 3 — Architecture Maturation
- [ ] Formalise the compile step: topology + weights → HDL/netlist generation
- [ ] Automate the Norse → prune → quantise → export pipeline
- [ ] Investigate topology search: use Norse to evaluate multiple architectures, pick the one that prunes most cleanly for your resource budget
- [ ] Add elapsed-time tracking to the neuron (prerequisite for STDP)
- [ ] Design writable weight storage (prerequisite for on-chip learning)

### Phase 4 — Custom Board
- [ ] Select target FPGA chip sized to your pruned topology's resource requirements
- [ ] Design PCB: power, I/O, memory, programming interface
- [ ] Port validated HDL from dev board
- [ ] Implement STDP learning rule on hardware
- [ ] Evaluate on tasks beyond MNIST

---

## Considerations by Horizon

### Short Term
- **Synchronous decay is load-bearing**: the entire Norse training pipeline assumes fixed `Δt`. Don't drift toward elapsed-time before the baseline is working.
- **Match parameters before training**: if `v_th`, `tau_mem_inv`, or `v_leak` differ between Norse and your hardware, the weight transfer breaks silently — the network will run but produce wrong results.
- **Start tiny**: on a dev board, a small network that validates the full pipeline end-to-end is more valuable than a large network that almost fits.
- **QAT from the start**: retrofitting quantisation after training is painful. Fake-quantise during training from day one.

### Medium Term
- **Pruning is not free**: post-training pruning degrades accuracy. Plan for a retrain cycle after each pruning pass (iterative magnitude pruning).
- **WTA weight magnitude**: must be large enough to reliably suppress competing neurons within one timestep, but not so large it causes cascading suppression across layers. Tune empirically after training.
- **Elapsed-time tracking cost**: when you implement this, each neuron needs a timestamp register and a variable-exponent computation on spike arrival. Assess whether a lookup table approximation of `e^(-Δt/τ)` is sufficient for your precision requirements.
- **STDP implies writable weights**: plan memory architecture now so it doesn't require a redesign later. Even if weights are ROM today, structure the address space as if they could be RAM.

### Long Term
- **STDP training loop on hardware**: this is a fundamentally different paradigm from the Norse pipeline — online, local, unsupervised. Norse won't help here; you'll need to design and validate the learning rule in simulation first (Brian2 or custom) before committing to silicon.
- **Board design**: FPGA selection should be driven by your pruned topology's resource count, not chosen speculatively. Run the full software pipeline first, prune aggressively, then size the chip to what remains.
- **Inhibitory topology beyond WTA**: as tasks grow in complexity, you may need structured inhibition beyond broadcast WTA — e.g., lateral inhibition with distance-dependent weights, or feedback inhibition across layers. These are connectivity patterns, not new neuron types, but they add weight storage and routing complexity.

---

## Resources

| Resource | Purpose |
|---|---|
| [Norse intro notebooks](https://norse.github.io/notebooks/intro_spikes.html) | First stop — spiking neuron fundamentals in Norse |
| [Norse MNIST tutorial](https://norse.github.io/notebooks/mnist_classifiers.html) | Primary target for Phase 1 |
| [3Blue1Brown Neural Networks](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi) | Standard NN fundamentals before tackling SNNs |
| [PyTorch 60-minute blitz](https://pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html) | PyTorch basics — tensors, modules, training loop |
| [Norse GitHub](https://github.com/norse/norse) | Source, issues, examples |
