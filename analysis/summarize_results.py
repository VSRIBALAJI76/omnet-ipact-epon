#!/usr/bin/env python3
"""Aggregate the OMNeT++ scalar files (.sca) of the IPACT study into one CSV.

For every (configuration, offered load) the script takes the mean over the 16 ONUs
of each run, then reports the mean over the independent runs together with a 95%
confidence interval (Student t, over runs).

Usage:
    python analysis/summarize_results.py --results results/raw/ipact_results_sca.zip \
                                         --out results/summary/summary.csv
`--results` may be a directory of .sca files or a .zip archive containing them.
"""
import argparse, csv, glob, io, os, zipfile
from collections import defaultdict
import numpy as np

# two-sided 95% Student-t critical values, degrees of freedom 1..30
T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
       2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048,
       2.045, 2.042]
CONFIGS = ["Fixed", "Limited", "ConstCredit", "LinearCredit", "Elastic"]
METRICS = ["meanDelay", "avgQueueBytes", "droppedBytes"]


def iter_sca(path):
    """Yield (name, text) for every .sca file in a directory or zip archive."""
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for n in sorted(z.namelist()):
                if n.endswith(".sca"):
                    yield n, z.read(n).decode("utf-8", "replace")
    else:
        for n in sorted(glob.glob(os.path.join(path, "*.sca"))):
            with open(n, encoding="utf-8", errors="replace") as f:
                yield n, f.read()


def parse(text):
    cfg = load = None
    vals = defaultdict(list)
    for line in io.StringIO(text):
        line = line.strip()
        if line.startswith("attr configname"):
            cfg = line.split()[-1]
        elif line.startswith("itervar load"):
            load = float(line.split()[-1])
        elif line.startswith("scalar") and "onu[" in line:
            p = line.split()
            if len(p) >= 4 and p[2] in METRICS:
                try:
                    vals[p[2]].append(float(p[3]))
                except ValueError:
                    pass
    return cfg, load, vals


def ci95(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    t = T95[min(n - 1, 30) - 1]
    return float(t * x.std(ddof=1) / np.sqrt(n))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results/raw/ipact_results_sca.zip")
    ap.add_argument("--out", default="results/summary/summary.csv")
    a = ap.parse_args()

    runs = defaultdict(lambda: defaultdict(list))   # (cfg, load) -> metric -> [per-run mean over ONUs]
    nfiles = 0
    for name, text in iter_sca(a.results):
        cfg, load, vals = parse(text)
        if cfg not in CONFIGS or load is None:
            continue
        nfiles += 1
        for m in METRICS:
            if vals[m]:
                runs[(cfg, load)][m].append(float(np.mean(vals[m])))

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "load", "n_runs", "mean_delay_s", "ci95_delay_s", "mean_queue_bytes", "ci95_queue_bytes",
                    "mean_dropped_bytes_per_onu"])
        for cfg in CONFIGS:
            for load in sorted({k[1] for k in runs if k[0] == cfg}):
                r = runs[(cfg, load)]
                w.writerow([cfg, f"{load:.2f}", len(r["meanDelay"]),
                            f"{np.mean(r['meanDelay']):.6g}", f"{ci95(r['meanDelay']):.6g}",
                            f"{np.mean(r['avgQueueBytes']):.6g}", f"{ci95(r['avgQueueBytes']):.6g}",
                            f"{np.mean(r['droppedBytes']):.6g}"])
    print(f"Read {nfiles} result files -> {a.out}")


if __name__ == "__main__":
    main()
