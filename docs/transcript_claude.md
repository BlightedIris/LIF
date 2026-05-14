# Norse / SNN Learning Session — Full Transcript

Chat can be read in it's entirety [here](https://claude.ai/share/dfa9bb6b-90d5-4616-8649-9ab9fb6462c2).
---

## Opening

**Ricardo:** I am trying to learn norse but I am getting insanely overwhelmed. I don't understand anything of what I am doing and need to learn the thought process of designing a neural network as well as the conventions. Can you give me a plan for learning this?

**Claude:** Norse is genuinely a tricky entry point because it assumes you already think in two overlapping frameworks simultaneously: PyTorch (tensor ops, modules, training loops) and spiking neural network theory (membrane dynamics, spike encoding, temporal credit assignment). If either leg is shaky, Norse just looks like magic incantations.

Diagnostic: where does the overwhelm actually hit?

*(Ricardo answered: Norse wrapping PyTorch / comfortable with backprop and autograd but not in code)*

**Claude:** That's a precise and useful breakdown. Your conceptual foundation is solid — the gap is the translation layer between "I understand the maths" and "I know what to actually write."

The core problem with Norse: it has two parallel APIs (functional and stateful/module), and most tutorials mix them without explaining why they exist or which one you should reach for.

**The real mental model first:** SNNs are recurrent. At every timestep, a neuron takes input and its own previous state (membrane voltage) and produces an output spike + new state. Everything in Norse is just PyTorch infrastructure for managing that loop cleanly.

**Learning ladder:**
- Stage 1: PyTorch mechanics — write a minimal nn.Module and training loop from scratch
- Stage 2: Norse functional API — stateless, you carry state explicitly
- Stage 3: State objects — LIFState is just a NamedTuple
- Stage 4: Norse module API — LIFCell wraps functional, state still passed explicitly
- Stage 5: A trainable network — Linear → LIF, BPTT, surrogate gradients

---

## Neuron Implementation Review

**Ricardo:** *(submitted initial Neuron class with NeuronState, calculate_decay, forward)*

**Claude:** Good progress. Issues in order of importance:

1. **Branching on tensor values breaks autograd** — `if z:` and `if inp:` use Python booleans on tensors. Autograd can't trace through Python branches. Norse uses soft thresholding / surrogate gradients instead.

2. **Hard reset via `1 - int(z)` is fragile** — `int(z)` is an implicit cast. Idiomatic version: `v_new = state.v * (1.0 - spike)` keeps everything in tensor arithmetic.

3. **`calculate_decay` uses `math.floor` not `torch.floor`** — forces CPU scalar conversion. Use `torch.floor()`.

4. **`forward` structure is wrong** — decay and spike detection are independent. Correct order: decay → integrate → threshold → reset. Your original entangled these.

5. **`threshold: int` type annotations** — fine for now, but if you want learnable parameters they need to be `nn.Parameter` tensors.

*(Claude provided fixed neuron.py)*

---

## Branchless Programming

**Ricardo:** This file highlights to me: branchless programming is necessary, and branchless programming functions exist already in PyTorch and I need to know which ones they are.

**Claude:** Correct on both counts. PyTorch operates on entire tensors at once — a Python `if` makes one decision, a tensor op makes it for every element simultaneously.

**Core branchless ops:**
- `torch.where(condition, a, b)` — elementwise ternary, primary replacement for if/else
- `.clamp(min, max)` — replaces `if x < low: x = low`
- `(condition).float()` — boolean cast to 0.0/1.0 for arithmetic masking
- `torch.floor`, `torch.ceil`, `torch.round` — always use these, never `math` module on tensors
- `torch.max(a, b)` / `torch.min(a, b)` — elementwise form (distinct from reduction max)
- `torch.lerp(a, b, weight)` — linear interpolation, used in soft resets and decay approximations
- `torch.sign(x)` — returns -1, 0, or 1 elementwise

Mental shift: don't ask "which branch does this element take?" — ask "what is the value of this element under each possible outcome, then blend or select."

---

## Surrogate Gradient

**Ricardo:** Regarding the surrogate gradient for the spike, is there a standard function I can use?

**Claude:** Yes. Norse provides it:

```python
from norse.torch.functional.threshold import threshold
spike = threshold(v_integrated - self.threshold, method="super", alpha=100.0)
```

The argument is threshold-subtracted voltage. Forward pass: returns 0 or 1 exactly. Backward pass: smooth gradient instead of zero everywhere (SuperSpike — scaled sigmoid derivative).

`alpha` controls sharpness: higher = closer to true step function but risks vanishing gradients. `100.0` is the Norse default.

Other methods: `"heaviside"` (no surrogate, useless for training), `"triangle"` (piecewise linear), `"circ"` (arctan-based). SuperSpike is the standard.

Key insight: the surrogate is a lie we tell the backward pass so training doesn't stall. It works well enough in practice.

---

## Building the Training Loop — Temporal Coding on MNIST

*(Ricardo chose temporal coding / MNIST)*

**Claude:** Straight away — MNIST with temporal coding is harder than rate coding. The tension: MNIST pixels are static, temporal coding needs spike times. Latency encoding adds complexity before you've touched the network.

Recommendation: start with rate coding to learn the loop, then swap encoding. Ricardo chose to proceed with temporal coding directly.

**Full pipeline:**
```
MNIST pixel (0-255)
      ↓
Latency encoding → spike time t_i ∈ [0, T]
      ↓
Linear → LIF → Linear → LIF
      ↓
Output: one neuron per class (10 neurons)
      ↓
Loss: first spike time of each output neuron
      ↓
Target: correct class neuron spikes first
```

**Latency encoding:** `spike_times = (1.0 - x) * T` — bright pixel → early spike. Vectorised construction using broadcasting avoids Python loop.

**Training loop structure:** standard PyTorch loop with an additional timestep loop inside the forward pass. State reset to None at start of every batch.

**First spike loss:** find first spike time per neuron, assign T to silent neurons, negate times to get logits, apply cross-entropy.

**Lateral inhibition:** fixed weight matrix at output layer enforcing WTA competition. Earlier spike suppresses other neurons next timestep.

---

## Latency Encoding Deep Dive

**Ricardo:** Why is spike time defined like that? Isn't latency encoding a way of simply balancing the weight of the synapse? What about the other layers?

**Claude:**
- Latency encoding is not about synaptic weight — it converts a static scalar into a temporal event. The `(1 - x) * T` mapping is a design choice (could be exponential for more biological plausibility).
- Other layers don't need explicit encoding — they receive spikes already. Encoding only happens at the static/dynamic boundary.
- Synaptic weight controls how much a spike contributes. Latency encoding controls when a spike arrives. These are independent axes.
- In temporal coding, time does the work that magnitude does in ANNs.
- The for loop in `latency_encode` can be replaced with vectorised broadcasting: `t_indices = torch.arange(T).view(T, 1, 1)`.

**Ricardo:** So basically: we need a list of spikes to run dynamics for X steps. For real-time data I could skip the encoder entirely.

**Claude:** Exactly right.

---

## Neuroscience Detour — Rate vs Temporal Coding

**Ricardo:** What is the actual functional difference in the human brain of "keeping timing"? Is rate coding completely absent? Could timing + weight give a better approximation?

**Claude:**
- Both are well evidenced in the brain. Rate coding: Hubel and Wiesel visual cortex work. Temporal coding: olfaction (piriform cortex), auditory system (microsecond timing for sound localisation), visual system (latency of first spike in feedforward sweep).
- The brain probably uses both, region-dependent.
- Timing + weight combined: the spike response model — `contribution = w_ij * K(t - t_j)` where K is a temporal kernel decaying over time. More biologically plausible, closer to real synaptic behaviour (EPSP shape, depression, facilitation).
- STDP is a learning rule operating in this combined space — adjusts weight based on relative spike timing.
- Most frameworks don't implement this by default because it breaks clean BPTT. Tractable but complex.

---

## Output Representation and Lateral Inhibition

**Ricardo:** If output can have information encoded two ways, how would I pick which one? How can I do autograd if I don't know which represents the result? Would inhibitory synapses be a way of combating that?

**Claude:**
- You don't pick arbitrarily — the loss function decides. Loss over spike counts = rate coding. Loss over first spike times = temporal coding. Loss over both = joint constraint with competing objectives.
- Autograd requires commitment before training. Ambiguous loss = ambiguous gradients = uninterpretable solutions. Combined losses are possible but introduce training instability.
- Lateral inhibition doesn't resolve rate/temporal ambiguity. It enforces WTA competition — once the first neuron fires, it suppresses others, making the readout unambiguous. It's the right tool for a different sub-problem.
- Coherent design: first spike loss + lateral inhibition + BPTT with surrogate gradients.

---

## Adding Lateral Inhibition

**Ricardo:** How do I add lateral inhibition to my neuron?

**Claude:** You don't add it to the neuron — lateral inhibition is a connection pattern between neurons, not a property of a single neuron.

```python
W_inh = -w * (torch.ones(10, 10) - torch.eye(10))  # [10, 10]
```

- Zeros on diagonal (neuron doesn't inhibit itself)
- Negative off-diagonal (every other neuron gets inhibited)
- Applied as feedback: `inhibition = x @ W_inh.T`, injected next timestep (causal)
- Use `register_buffer` not `nn.Parameter` — fixed structural constraint, not learnable
- For hidden layers: lateral inhibition encourages sparse representations but complicates training. Leave fixed for first implementation.

---

## Network and Training Loop Files

*(Claude provided 1_network.py and 2_training_loop.py, then later refactored to ModuleList versions)*

---

## Network Architecture Questions

**Ricardo:** What does fc stand for? Is this just 3 layers? Could I pass a list of hidden inputs?

**Claude:**
- `fc` = fully connected. `nn.Linear` is PyTorch's name for it — "Linear" because the operation is `output = input @ W.T + b`.
- Yes, 3 layers in the basic version. Variable depth via `nn.ModuleList`:
  ```python
  self.fc_layers = nn.ModuleList([
      nn.Linear(a, b) for a, b in zip(layer_sizes[:-1], layer_sizes[1:])
  ])
  ```
- Critical: use `nn.ModuleList` not a plain Python list. Plain list = PyTorch can't see the layers = optimiser never updates them.

**Ricardo:** Where does LIFCell come from? Why 2 LIF cells?

**Claude:**
- `LIFCell` is from `norse.torch` — Norse's implementation of LIF dynamics with surrogate gradient already wired in.
- Two LIFCells because each represents an independent neuron population with its own membrane state. `lif1` = hidden population (256 neurons), `lif2` = output population (10 neurons).
- `fc` layers are stateless (matrix multiply, no memory). `LIF` layers are the actual neurons with temporal state.

**Ricardo:** Why is W_inh only at the output? Go into the syntax.

**Claude:**
- At hidden layers, lateral inhibition encourages sparsity — valid but complicates training. At output, it solves a specific problem (ambiguous readout). One problem at a time.
- `torch.ones(n, n) - torch.eye(n)` = all-ones matrix minus identity = zeros on diagonal, ones off-diagonal.
- Multiply by `-inh_strength` = negative off-diagonal = inhibitory connections.

**Ricardo:** What is `register_buffer`? Where is `self.n_outputs` used?

**Claude:**
- Three categories of tensor in nn.Module:

| Category | Registration | Moves to device | Saved | Optimised |
|---|---|---|---|---|
| Parameter | `nn.Parameter` | Yes | Yes | Yes |
| Buffer | `register_buffer()` | Yes | Yes | No |
| Plain tensor | `self.x = tensor` | No | No | No |

- `W_inh` needs to be a buffer: must move to GPU, must be saved in checkpoints, must NOT be updated by optimiser.
- `self.n_outputs` is just a plain Python integer stored as instance attribute for potential later use — not a tensor, no registration needed.

---

## LIFCell Count Rule

**Ricardo:** Why only 2 LIFCells? Is it because they need to match the number of connection gaps?

**Claude:** Exactly right. One LIFCell per neuron population that needs independent membrane state. `fc` layers are stateless projections. `LIF` layers are the neurons. Count = number of populations = number of `fc` layers. Adding a hidden layer adds one `fc` and one `LIF`.

---

## Training Loop Walkthrough

### Section 1: Hyperparameters
- `n_epochs`: full passes through the dataset
- `T`: timesteps per sample — computation graph is T steps deep during backprop
- `batch_size`: samples per weight update — balance between gradient noise and efficiency
- `lr`: learning rate — step size for weight updates
- `device`: hardware target, everything must be on the same device

### Section 2: Data Loading
- `transforms.Compose`: chains preprocessing steps left to right
- `transforms.ToTensor()`: PIL → tensor, scales 0–255 to 0.0–1.0, output `[1, 28, 28]`
- `transforms.Lambda(lambda x: x.view(-1))`: reshapes `[1, 28, 28]` → `[784]` for `nn.Linear`
- `datasets.MNIST`: downloads and wraps dataset, applies transform on retrieval
- `DataLoader`: handles batching, shuffling, parallel loading. Shuffle prevents order overfitting.

### Section 3: Model and Optimiser
- `SpikingMNIST().to(device)`: builds structure, initialises weights, moves everything to device
- `torch.optim.Adam(model.parameters(), lr=lr)`: stores references to parameter tensors, maintains per-parameter running mean and variance of gradients
- Adam update: `effective_lr = lr / (sqrt(variance) + epsilon)`, `param -= effective_lr * mean`
- Optimiser holds references not copies — `loss.backward()` writes to `.grad`, `optimizer.step()` reads it

### Section 4: Epoch and Batch Loops
- Outer loop resets logging accumulators each epoch
- Inner loop: DataLoader yields `(x: [64, 784], targets: [64])` per iteration
- `.to(device)` inside batch loop because DataLoader creates new tensors each iteration

### Section 5: Encoding and Timestep Loop
- `latency_encode` converts `[64, 784]` → `[T, 64, 784]` outside computation graph
- State reset to `None` every batch — critical, membrane voltage must not bleed across batches
- Timestep loop builds computation graph T steps deep incrementally
- `prev_out` carries lateral inhibition signal from t to t+1
- `torch.stack(output_spikes)` converts list of T tensors to `[T, 64, 10]`

### Section 6: Loss, Backward, Update
- `first_spike_loss`: finds first spike time, assigns T to silent neurons, negates for logits, cross-entropy
- `optimizer.zero_grad()`: clears `.grad` — forgetting this accumulates gradients across batches
- `loss.backward()`: walks graph backwards, surrogate gradient handles non-differentiable spikes
- `optimizer.step()`: adjusts parameters using accumulated gradients

---

## Learnable Dynamics Parameters

**Ricardo:** Could I expose threshold, gate, refractory time, decay to the optimiser?

**Claude:** Yes — wrap in `nn.Parameter`. Whether you should depends on the parameter:
- Threshold: reasonable, biologically plausible
- Gate (resting potential): possible but can chase threshold during training — constrain `gate < threshold`
- Decay: useful (neurons can learn integration window), needs clamping to prevent negative values
- Refractory power: probably leave fixed, weak gradient signal

**Critical for FPGA:** if a parameter is fixed by your hardware implementation, don't learn it. Only learn parameters that correspond to configurable hardware registers.

Post-step constraints in training loop:
```python
with torch.no_grad():
    model.neuron.threshold.clamp_(min=1.0)
    model.neuron.decay.clamp_(min=1.0)
    model.neuron.gate.clamp_(max=model.neuron.threshold.item() - 1)
```

---

## Power-of-2 Quantisation

**Ricardo:** Could I quantise these parameters to a range and enforce that during training? Like decay being a power of 2?

**Claude:** Yes, and power of 2 is smart — maps directly to a bitshift, free in silicon.

Snap to nearest power of 2:
```python
log2 = torch.log2(self.decay.abs())
rounded = torch.round(log2)
self.decay.copy_(2.0 ** rounded)
```

Rounding is non-differentiable — same problem as spikes. Solution: straight-through estimator via `torch.autograd.Function`. Forward: hard snap. Backward: pass gradient unchanged.

For a fixed valid set, snap to nearest element in that set using `torch.argmin` of distances.

**Ricardo:** Is `torch.no_grad()` a common way of making fixes to weights in a mathematically plausible way?

**Claude:** Closer framing: `torch.no_grad()` tells PyTorch not to build a computation graph for anything inside the block. It appears in three situations:
1. Post-step parameter corrections
2. Inference/evaluation (no gradients needed, saves memory)
3. Weight initialisation

**Ricardo:** Is `torch.autograd.Function` a class Norse understands, or a general PyTorch thing?

**Claude:** General PyTorch — not Norse-specific. You define `forward` and `backward` as static methods, then `.apply()` makes it callable like a regular function. `ctx` passes information from forward to backward (via `ctx.save_for_backward`). This is the escape hatch for any non-differentiable or pathological operation: spikes, quantisation, argmax, sorting.

---

## Quantisation Strategy

**Ricardo:** Should we train for higher precision in software and only apply corrections at the end?

**Claude:** Yes — standard approach in production QAT pipelines.

Pipeline:
1. Train in float32 (baseline)
2. Add soft regularisation losses toward target quantisation
3. Fine-tune briefly (not from scratch)
4. Hard snap all parameters to hardware values
5. Measure performance gap — if acceptable, done; if too large, more fine-tuning

Track: `gap = float_accuracy - quantised_accuracy`. Small gap = float training was robust. Large gap = network was relying on precision the hardware can't provide.

For 12-bit weights, gap should be small. Dynamics parameters (decay, threshold) are the bigger risk — errors compound across T timesteps.

**Ricardo:** The divider we created would be costly for non-power-of-2 decay values.

**Claude:** The practical question is: how much does restricting decay to powers of 2 actually hurt? Train with unconstrained float decay, observe converged value. If it's already near a power of 2, the constraint costs almost nothing.

Alternative: don't make decay learnable at all. The `fc` weights have far more expressive power. Fixed dynamics, learned weights, quantise at end — is the right first-pass approach. Add learnable dynamics only if fixed values prove to be a genuine bottleneck.

---

## ModuleList Refactor

*(Ricardo asked for final network.py and training_loop.py using ModuleList)*

Final architecture:
```python
self.fc_layers = nn.ModuleList([
    nn.Linear(a, b) for a, b in zip(layer_sizes[:-1], layer_sizes[1:])
])
self.lif_layers = nn.ModuleList([
    LIFCell() for _ in layer_sizes[1:]
])
```

States travel as a list: `states = [None] * len(model.lif_layers)`, updated each timestep. Lateral inhibition index tracked via `self.output_idx = len(self.lif_layers) - 1`.
