import re
import matplotlib.pyplot as plt

LOG_FILE = "./test/plotting/log2.log"

time_vals = []
sIN_vals  = []
sOUT_vals = []
potential_vals   = []

pattern = re.compile(r'\[(\d+)\]\s+sIN=(\d)\s+sOUT=(\d)\s+potential=(\d+)')

with open(LOG_FILE) as f:
    for line in f:
        m = pattern.search(line)
        if m:
            time_vals.append(int(m.group(1)))
            sIN_vals.append(int(m.group(2)))
            sOUT_vals.append(int(m.group(3)))
            potential_vals.append(int(m.group(4)))

if not time_vals:
    raise ValueError(f"No matching data found in {LOG_FILE}. Check log format.")

fig, axes = plt.subplots(3, 1, figsize=(12, 7), sharex=True)
fig.suptitle("LIF Neuron Simulation", fontsize=14)

axes[0].step(time_vals, potential_vals, where='post', color='steelblue')
axes[0].set_ylabel("potential (membrane potential)")
axes[0].grid(True, alpha=0.3)

axes[1].step(time_vals, sIN_vals, where='post', color='darkorange')
axes[1].set_ylabel("sIN")
axes[1].set_yticks([0, 1])
axes[1].grid(True, alpha=0.3)

axes[2].step(time_vals, sOUT_vals, where='post', color='crimson')
axes[2].set_ylabel("sOUT (fired)")
axes[2].set_yticks([0, 1])
axes[2].set_xlabel("Time (sim units)")
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("lif_plot.png", dpi=150)
plt.show()

# This is a stupid comment
# This is another stupid comment
