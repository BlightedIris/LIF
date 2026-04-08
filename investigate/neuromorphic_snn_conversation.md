# Neuromorphic Computing & SNN Architecture
*Conversation export*
[Chat](https://claude.ai/share/33e2b357-e5bc-487f-be23-70c749fef521)
---

## Synaptic Connections Per Neuron

**Q:** How many neurons connect to a single neuron on average?

**A:** The numbers vary significantly by source and brain region:

- **~7,000 synapses per neuron** — most widely cited, specific to neocortical neurons (Drachman 2005). Often misquoted as a brain-wide average.
- **Up to 10,000 connections** — common upper-bound figure.
- **Up to 15,000 connections** — cited in developmental neuroscience contexts.
- **~38,000 synapses per neuron** — from direct density counting in neurosurgical specimens (older PubMed study), notably higher than extrapolation-based estimates.

Cerebellar Purkinje cells receive input from ~100,000–200,000 granule cells — orders of magnitude above cortical averages.

**Important distinction:** a *synapse* and a *neuron-to-neuron connection* are not the same. Connectomics work shows neuron-to-neuron connections in cortical microcircuits are typically realised by multiple synapses — ~10 synapses per connection in barrel cortex.

---

## SNN Architecture for FPGA

### Input Layer — Latency Coding
- Neuron per pixel (retinal layer)
- Brighter pixel → fires sooner (latency/time-to-first-spike coding)
- Rate coding as emergent population property, not per-neuron encoding
- Greyscale sufficient for MNIST; RGB adds no discriminative benefit for handwriting

### Processing Layer — WTA + STDP
- **Winner-Take-All (WTA):** neurons compete, first to fire inhibits others, only winner gets weight update
- **STDP** (Spike-Timing Dependent Plasticity): local unsupervised learning rule
  - Δw = A+ · exp(-Δt/τ+) if pre fires before post (strengthen)
  - Δw = -A- · exp(-Δt/τ-) if post fires before pre (weaken)
- Neurons self-organise into feature detectors (edge detectors, orientation selectivity)
- **Homeostatic plasticity** required — prevents dominant neurons monopolising representation, normalises weights periodically

### Readout Layer
- Supervised or reward-modulated STDP
- STDP alone gives unsupervised feature extraction but not labelled classification
- Hybrid: STDP for feature layers, linear classifier or reward-modulated STDP for readout

---

## Weights vs Bias

These are distinct — do not conflate:

- **Weight** — scales influence of a specific synaptic input. One per synapse. Modified by STDP.
- **Bias** — constant offset added to membrane potential regardless of input. One per neuron.

### Synaptic input structure (HDL):
- `IN[n_synapses-1:0]` — spike signals (1 bit each)
- `W[n_synapses-1:0][WEIGHT_BITS-1:0]` — weight per synapse (e.g. 8-bit fixed point)
- Neuron input = Σ(IN[i] · W[i])

### STDP requires per-neuron:
- **Spike timestamp** or **eligibility trace** — decaying value representing how recently neuron fired
- Pre-synaptic trace: increments on presynaptic fire, decays otherwise
- Post-synaptic trace: increments on postsynaptic fire, decays otherwise
- Weight update: Δw = f(pre-trace, post-trace)

---

## Training vs Deployment Architecture

### Key separation:
- **Training neurons** include timestamping mechanism, full STDP infrastructure
- **Model neurons** are pruned — synapses with near-zero weights removed
- A **netlist generator / compiler** takes trained weight matrix and emits hardware topology

### Weight storage on FPGA:
- Store weights in **Block RAM (BRAM)**, not registers
- Use **memory-mapped interface** for runtime weight updates — avoids full resynthesis cycle
- Reflashing only required when *architecture* changes, not when weights change
- Fixed-point weights (8-16 bit) preferred for hardware efficiency

### Training location options:
- **On-chip online learning:** STDP computed in hardware, weights updated in real time. Logic-intensive.
- **Off-chip training loop:** spikes streamed to host, weights computed in software, written back to FPGA BRAM. Easier to debug.
- **Software simulation then deploy:** train in Python (Brian2, Norse), extract weights, compile to FPGA. Decouples training scale from deployment hardware.

---

## Continual Learning & Synaptic Consolidation

### The problem:
New task learning can overwrite previously learned weights — **catastrophic interference**.

### Solution: Synaptic Consolidation (EWC — Elastic Weight Consolidation)
Weight update resistance scales with consolidation score:

```
C(t) = α · C(t-1) + (1-α) · |w(t)|
```

- High weight + long stability → high consolidation → slow to change
- Low weight → low consolidation → fast to change
- Resist **both** potentiation and depression of consolidated weights (not just depression)

### External state control (software advantage over biology):

| State | α value | Behaviour |
|---|---|---|
| Normal operation | High | Consolidation accumulates |
| Forced forget | 0 | Weight decay uninhibited |
| Rapid learn | Low | High plasticity window |
| Locked | 1 | Weights frozen |

### Limitation:
Targeted forgetting of specific skills is hard — STDP produces **distributed representations**. Task knowledge is spread across the network, not localised to specific synapses. You can control *when* and *how fast* consolidation changes, but not *which* skills are forgotten without collateral degradation.

For limited-scope robots (household tasks), shared low-level representations (edges, spatial relationships) are useful across all tasks anyway — collateral damage is less of a concern.

### Weight checkpointing:
- Snapshot known-good generalised weight state
- Open plasticity window for new task
- If performance degrades beyond threshold → restore checkpoint
- If successful → consolidate and update checkpoint

---

## Unsupervised vs Supervised Learning

### What STDP gives you unsupervised:
- Feature detectors (edge detectors, orientation selectivity, blob detectors)
- Analogous to V1 (primary visual cortex)
- No labels needed

### What STDP does NOT give you:
- Recognition — feature detection ≠ meaning
- The network discovers structure, not necessarily *your* structure

### Genuinely unsupervised mechanisms:
- **Hebbian learning** — neurons that fire together wire together
- **Homeostatic plasticity** — neurons regulate own excitability
- **Predictive coding** — learn a generative model of inputs, propagate only prediction errors. Unsupervised because you predict your own input.

### Practical reality:
Pure unsupervised end-to-end classification is an open research problem. Achievable today:
1. Unsupervised feature extraction via STDP (layers 1-2)
2. Supervised or semi-supervised readout (final layer)

---

## Federated Learning (Multi-Robot)

Distributed agents learn locally, aggregate weights periodically into shared model, redistribute. No raw data shared.

### Selective aggregation (preferred approach):
Only share weights that are highly consolidated **independently** across multiple robots. If robot A and robot B both strongly consolidate a weight through different experiences, that weight encodes something genuinely generalisable.

### Problems:
- **Weight space interference** — naive averaging of STDP-trained weights from different environments may produce worse result than either individual
- Consolidation score aggregation is non-trivial
- Even federated weight sharing can leak information about local data via **model inversion attacks**

---

## Decoding Layer

### Avoid grandmother cell representation:
"Neuron 3 fired = digit 3" is biologically implausible and brittle.

### Population code:
Pattern of activity across many neurons encodes output.

### Generative decoder approach:
- **Autoencoder architecture** — encode input to compressed spike representation, decode back to output image
- Recognition without explicit label assignment
- More biologically faithful
- Significantly harder to train and evaluate

### Practical recommendation:
Implement classification readout first to validate spike dynamics and STDP. Replace with generative decoder as second step.

---

## Sim-to-Real Transfer

- Train in simulation, deploy on hardware
- **Reality gap** — simulated and real physics diverge
- SNN advantage: online STDP at deployment partially corrects the sim-to-real gap automatically

---

## Near-Term Build Target (Cyclone V)

1. Image feed into Cyclone V (USB or board memory)
2. LIF neurons fire based on pixel intensity via latency coding
3. STDP updates weights between two layers
4. Readout produces correct digit

This is a publishable result and a fundable demo. Everything else is downstream of this working.

### Recommended SNN software frameworks for off-chip training:
- **Brian2** — Python, biologically detailed
- **Norse** — PyTorch-based SNN library, gradient-friendly

---

## Key Terms Reference

| Term | Definition |
|---|---|
| LIF | Leaky Integrate-and-Fire neuron model |
| STDP | Spike-Timing Dependent Plasticity |
| WTA | Winner-Take-All competitive learning |
| Latency coding | Stimulus intensity encoded as spike timing |
| Rate coding | Stimulus intensity encoded as firing rate |
| Population coding | Information encoded across pattern of many neurons |
| Receptive field | Spatially localised region a neuron responds to |
| Homeostatic plasticity | Neuron self-regulates excitability to maintain target firing rate |
| Predictive coding | Network learns generative model of inputs, propagates prediction errors |
| EWC | Elastic Weight Consolidation — protects important weights from overwriting |
| Synaptic consolidation | Resistance to weight change scales with weight magnitude and stability |
| Catastrophic interference | New task learning overwrites previously learned weights |
| Federated learning | Distributed agents share weights, not raw data |
| Sim-to-real transfer | Train in simulation, deploy on hardware |
| Grandmother cell | Single neuron encodes single concept — brittle, biologically implausible |
| Netlist generator | Compiler that takes weight matrix and emits hardware topology |
| Eligibility trace | Decaying per-neuron signal representing recent firing history, used in STDP |
