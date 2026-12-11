#!/usr/bin/env python3
"""Plot mean delay and mean queue size versus offered load with 95% confidence intervals.

Reads the CSV written by summarize_results.py (no OMNeT++ needed).
    python analysis/plot_results.py --summary results/summary/summary.csv --outdir results/figures
"""
import argparse, csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CONFIGS = ["Fixed", "Limited", "ConstCredit", "LinearCredit", "Elastic"]
LABELS = {"Fixed": "Fixed service", "Limited": "Limited service", "ConstCredit": "Constant credit",
          "LinearCredit": "Linear credit", "Elastic": "Elastic service"}
MARKERS = {"Fixed": "o", "Limited": "D", "ConstCredit": "^", "LinearCredit": "x", "Elastic": None}
STYLES = {"Fixed": "-", "Limited": "-", "ConstCredit": "-", "LinearCredit": "-", "Elastic": "--"}


def load_summary(path):
    data = {c: [] for c in CONFIGS}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["config"] in data:
                data[r["config"]].append({k: (float(v) if k not in ("config",) else v) for k, v in r.items()})
    for c in data:
        data[c].sort(key=lambda r: r["load"])
    return data


def draw(data, mean_key, ci_key, ylabel, title, out):
    plt.figure(figsize=(7, 5))
    for c in CONFIGS:
        x = [r["load"] for r in data[c]]
        y = [r[mean_key] for r in data[c]]
        lo = [max(r[mean_key] - r[ci_key], r[mean_key] * 0.02) for r in data[c]]   # keep the lower bar visible on a log axis
        hi = [r[mean_key] + r[ci_key] for r in data[c]]
        plt.semilogy(x, y, marker=MARKERS[c], linestyle=STYLES[c], label=LABELS[c], markersize=4)
        plt.fill_between(x, lo, hi, alpha=0.12)
    plt.xlabel("Offered load (nominal)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.grid(True, which="both", alpha=0.4)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summary", default="results/summary/summary.csv")
    ap.add_argument("--outdir", default="results/figures")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    data = load_summary(a.summary)
    draw(data, "mean_delay_s", "ci95_delay_s", "Delay (s)", "Mean packet delay (shaded: 95% CI over 10 runs)",
         os.path.join(a.outdir, "delay_vs_load_ci.png"))
    draw(data, "mean_queue_bytes", "ci95_queue_bytes", "Bytes", "Average queue size (shaded: 95% CI over 10 runs)",
         os.path.join(a.outdir, "queue_vs_load_ci.png"))
    print("figures written to", a.outdir)


if __name__ == "__main__":
    main()
