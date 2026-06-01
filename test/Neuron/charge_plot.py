import argparse
import re
from pathlib import Path

import matplotlib.pyplot as plt


def parse_log(log_path: Path):
    pattern = re.compile(
        r"\[(\d+)\]\s+sIN=(\d)\s+w=(-?\d+)\s+v\[0/100/200/400/800\]=(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+sOUT\[0/100/200/400/800\]=(\d)\s+(\d)\s+(\d)\s+(\d)\s+(\d)"
    )

    time_vals = []
    s_in_vals = []
    weight_vals = []
    v_bias0 = []
    v_bias100 = []
    v_bias200 = []
    v_bias400 = []
    v_bias800 = []
    s_out_bias0 = []
    s_out_bias100 = []
    s_out_bias200 = []
    s_out_bias400 = []
    s_out_bias800 = []

    with log_path.open("r", encoding="utf-8") as f:
        for line in f:
            m = pattern.search(line)
            if not m:
                continue

            time_vals.append(int(m.group(1)))
            s_in_vals.append(int(m.group(2)))
            weight_vals.append(int(m.group(3)))
            v_bias0.append(int(m.group(4)))
            v_bias100.append(int(m.group(5)))
            v_bias200.append(int(m.group(6)))
            v_bias400.append(int(m.group(7)))
            v_bias800.append(int(m.group(8)))
            s_out_bias0.append(int(m.group(9)))
            s_out_bias100.append(int(m.group(10)))
            s_out_bias200.append(int(m.group(11)))
            s_out_bias400.append(int(m.group(12)))
            s_out_bias800.append(int(m.group(13)))

    return {
        "time": time_vals,
        "s_in": s_in_vals,
        "weight": weight_vals,
        "v_0": v_bias0,
        "v_100": v_bias100,
        "v_200": v_bias200,
        "v_400": v_bias400,
        "v_800": v_bias800,
        "sout_0": s_out_bias0,
        "sout_100": s_out_bias100,
        "sout_200": s_out_bias200,
        "sout_400": s_out_bias400,
        "sout_800": s_out_bias800,
    }


def main():
    parser = argparse.ArgumentParser(description="Plot charge_tb bias sweep console output.")
    parser.add_argument(
        "--log",
        default="./test/plotting/charge.log",
        help="Path to simulator log file from charge_tb.",
    )
    parser.add_argument(
        "--out",
        default="charge_plot.png",
        help="Output image file.",
    )
    parser.add_argument(
        "--prefix",
        default="charge_neuron",
        help="Filename prefix for per-neuron figures.",
    )
    parser.add_argument(
        "--no-overview",
        action="store_true",
        help="Skip generating the combined overview figure.",
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Do not open interactive windows; only save figures.",
    )
    args = parser.parse_args()

    log_path = Path(args.log)
    if not log_path.exists():
        raise FileNotFoundError(f"Log file not found: {log_path}")

    data = parse_log(log_path)
    if not data["time"]:
        raise ValueError(
            "No matching charge_tb lines found. Check your display format and log path."
        )

    biases = [0, 100, 200, 400, 800]
    v_keys = ["v_0", "v_100", "v_200", "v_400", "v_800"]
    sout_keys = ["sout_0", "sout_100", "sout_200", "sout_400", "sout_800"]

    if not args.no_overview:
        fig, axes = plt.subplots(4, 1, figsize=(13, 10), sharex=True)
        fig.suptitle("Charge Test: Bias Sweep Output", fontsize=14)

        for bias, v_key in zip(biases, v_keys):
            axes[0].step(data["time"], data[v_key], where="post", label=f"bias={bias}")
        axes[0].set_ylabel("membrane V")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend(loc="upper right")

        axes[1].step(data["time"], data["s_in"], where="post", color="darkorange")
        axes[1].set_ylabel("sIN.fire")
        axes[1].set_yticks([0, 1])
        axes[1].grid(True, alpha=0.3)

        axes[2].step(data["time"], data["weight"], where="post", color="slateblue")
        axes[2].set_ylabel("sIN.weight")
        axes[2].grid(True, alpha=0.3)

        for bias, sout_key in zip(biases, sout_keys):
            axes[3].step(data["time"], data[sout_key], where="post", label=f"bias={bias}")
        axes[3].set_ylabel("sOUT")
        axes[3].set_yticks([0, 1])
        axes[3].set_xlabel("Time (sim units)")
        axes[3].grid(True, alpha=0.3)
        axes[3].legend(loc="upper right")

        plt.tight_layout()
        fig.savefig(args.out, dpi=150)

    for bias, v_key, sout_key in zip(biases, v_keys, sout_keys):
        fig_n, ax_n = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
        fig_n.suptitle(f"Charge Test: Neuron With Bias={bias}", fontsize=13)

        ax_n[0].step(data["time"], data[v_key], where="post", color="steelblue")
        ax_n[0].set_ylabel("membrane V")
        ax_n[0].grid(True, alpha=0.3)

        ax_n[1].step(data["time"], data[sout_key], where="post", color="crimson")
        ax_n[1].set_ylabel("sOUT")
        ax_n[1].set_yticks([0, 1])
        ax_n[1].grid(True, alpha=0.3)

        ax_n[2].step(data["time"], data["s_in"], where="post", color="darkorange", label="sIN.fire")
        ax_n[2].set_ylabel("sIN.fire")
        ax_n[2].set_yticks([0, 1])
        ax_n[2].grid(True, alpha=0.3)

        ax_w = ax_n[2].twinx()
        ax_w.step(data["time"], data["weight"], where="post", color="slateblue", alpha=0.75, label="sIN.weight")
        ax_w.set_ylabel("sIN.weight")

        ax_n[2].set_xlabel("Time (sim units)")
        plt.tight_layout()
        fig_n.savefig(f"{args.prefix}_{bias}.png", dpi=150)

    if args.no_show:
        plt.close("all")
    else:
        plt.show()


if __name__ == "__main__":
    main()
