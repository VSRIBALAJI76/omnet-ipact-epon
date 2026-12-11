#!/usr/bin/env python3
"""Consistency checks on the aggregated IPACT results (no OMNeT++ needed).

These are the analytical sanity checks used in the study, turned into automatic tests:
  1. the result grid is complete (5 services x 19 loads x 10 runs);
  2. the fixed service has far larger light-load delay than the dynamic services;
  3. saturation: delay plateau close to the buffer-drain bound  8*B / R_g  (R_g = 60 Mb/s guaranteed rate);
  4. queue plateau equals the 10 MB buffer;
  5. Little's law: mean queue = arrival rate x mean delay (ratio about 1.2, explained by an effective load above nominal);
  6. no packet loss at light load for the dynamic services.
Exit code 1 if any check fails.
    python analysis/validate.py --summary results/summary/summary.csv
"""
import argparse, csv, sys

CONFIGS = ["Fixed", "Limited", "ConstCredit", "LinearCredit", "Elastic"]
DYNAMIC = ["Limited", "ConstCredit", "LinearCredit", "Elastic"]
BUFFER_BYTES = 10_000_000
GUARANTEED_RATE = 8 * 15000 / 2e-3          # 60 Mb/s = 15,000 B per 2 ms cycle
DRAIN_BOUND_S = 8 * BUFFER_BYTES / GUARANTEED_RATE   # 1.333 s
ACCESS_RATE_BYTES = 100e6 / 8               # 12.5 MB/s: nominal per-ONU rate at load 1.0


def load(path):
    d = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            d[(r["config"], round(float(r["load"]), 2))] = {k: float(v) for k, v in r.items() if k != "config"}
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summary", default="results/summary/summary.csv")
    d = load(ap.parse_args().summary)
    results = []

    def check(name, ok, detail):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    loads = sorted({k[1] for k in d})
    check("grid complete", len(loads) == 19 and all((c, l) in d and d[(c, l)]["n_runs"] == 10 for c in CONFIGS for l in loads),
          f"{len(d)} points, loads {loads[0]}..{loads[-1]}")

    ratio = d[("Fixed", 0.05)]["mean_delay_s"] / d[("Limited", 0.05)]["mean_delay_s"]
    check("fixed vs dynamic delay at load 0.05", 20 <= ratio <= 100,
          f"fixed/limited = {ratio:.1f}x (fixed {d[('Fixed', 0.05)]['mean_delay_s']*1e3:.1f} ms, limited {d[('Limited', 0.05)]['mean_delay_s']*1e3:.2f} ms)")

    for c in ["Fixed", "Limited", "ConstCredit", "LinearCredit"]:
        w = d[(c, 0.95)]["mean_delay_s"]
        check(f"delay plateau at 0.95 ({c})", 1.0 * DRAIN_BOUND_S * 0.97 <= w <= 1.15 * DRAIN_BOUND_S,
              f"{w:.3f} s vs drain bound {DRAIN_BOUND_S:.3f} s (whole-packet windows make it slightly larger)")

    for c in CONFIGS:
        q = d[(c, 0.95)]["mean_queue_bytes"]
        check(f"queue plateau at 0.95 ({c})", 0.95 * BUFFER_BYTES <= q <= 1.01 * BUFFER_BYTES, f"{q:.3g} B vs buffer {BUFFER_BYTES:.0e} B")

    for c in DYNAMIC:
        rs = []
        for l in [0.05, 0.1, 0.2, 0.3]:
            p = d[(c, l)]
            rs.append(p["mean_queue_bytes"] / (l * ACCESS_RATE_BYTES * p["mean_delay_s"]))
        check(f"Little's law ratio ({c}, loads 0.05-0.3)", all(1.10 <= r <= 1.30 for r in rs),
              "Q / (lambda W) = " + ", ".join(f"{r:.2f}" for r in rs))

    for c in DYNAMIC:
        drops = [d[(c, l)]["mean_dropped_bytes_per_onu"] for l in [0.05, 0.1, 0.2, 0.3]]
        check(f"no loss at light load ({c})", all(x == 0 for x in drops), f"dropped bytes per ONU at loads 0.05-0.3: {drops}")

    check("fixed service already drops bytes at light load", d[("Fixed", 0.05)]["mean_dropped_bytes_per_onu"] > 0,
          f"{d[('Fixed', 0.05)]['mean_dropped_bytes_per_onu']:.3g} B per ONU at load 0.05 (giant bursts overflow the buffer)")

    print(f"\n{sum(results)}/{len(results)} checks passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
