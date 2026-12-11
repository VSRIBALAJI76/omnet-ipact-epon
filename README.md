# IPACT for Ethernet PON in OMNeT++

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![OMNeT++ 6.x](https://img.shields.io/badge/OMNeT%2B%2B-6.x-informational)
![Python 3](https://img.shields.io/badge/Python-3-blue)

A discrete-event simulation of **Interleaved Polling with Adaptive Cycle Time (IPACT)** for Ethernet passive optical networks (EPON),
written in C++ for OMNeT++. It compares five grant-sizing services under self-similar traffic, reproduces the delay and queue behaviour of
the reference paper (Kramer, Mukherjee and Pesavento, 2002), and **documents where and why the simulation differs from it**.
All 950 simulation runs, the analysis scripts and the analytical checks are included, so every number below can be regenerated.

> Author: Sri Balaji V, G. S. Sanyal School of Telecommunications, IIT Kharagpur.
> Report: [`docs/IPACT_report.pdf`](docs/IPACT_report.pdf)

## Why this project

In an EPON many optical network units (ONUs) share one upstream wavelength and cannot hear each other, so the optical line terminal (OLT)
must schedule their transmissions. Static TDMA wastes capacity under bursty traffic. IPACT lets the OLT poll ONUs with grants sized from the
queue each ONU reports, so the polling cycle follows the load. This repository is the first stage of a longer plan to build a validated,
modular PON simulator that extends towards 10G-EPON, GPON, XG(S)-PON and TWDM-PON (see the [roadmap](docs/roadmap.md)).

## What is implemented

* **IPACT protocol:** Grant/Request polling, RTT estimation, polling table, interleaved scheduling
  `t_arr = max(t + RTT, t_busy + T_g)`.
* **Five grant services:** fixed, limited, constant credit, linear credit, elastic.
* **Traffic:** four Pareto ON/OFF sub-sources per ONU (shape 1.4, Hurst parameter 0.8), packet sizes uniform in 64-1518 B.
* **Measurements:** per-packet delay, exact time-averaged queue, dropped bytes, with a 30 s warm-up.
* **Experiment:** 5 services x 19 loads x 10 seeds = 950 runs of 300 s.
* **Analysis:** scripts that aggregate the runs with 95% confidence intervals and test the results against analytical bounds.

```mermaid
sequenceDiagram
    participant OLT
    participant ONU as ONU i
    OLT->>ONU: Grant(w bytes)
    ONU->>OLT: DataBurst (whole packets, at most w bytes)
    ONU->>OLT: Request(Q bytes still queued)
    Note over OLT: update RTT, w' = service(Q)<br/>t_arr = max(t + RTT, t_busy + Tg)
    OLT->>ONU: Grant(w')  (sent RTT before the burst should arrive)
```

## Results

Setup: 1 OLT, 16 ONUs, 1 Gb/s upstream, 100 Mb/s access links, 10 MB buffers, channel delay uniform 50-100 µs each way,
guard time 5 µs, W_MAX = 15,000 B (guaranteed 60 Mb/s per ONU). Mean over 10 runs, plus or minus the 95% confidence half-width.

| Offered load | Fixed | Limited | Const. credit | Linear credit | Elastic |
|---|---|---|---|---|---|
| **Delay at 0.05** | 16.0 ± 9.3 ms | 0.28 ± 0.01 ms | 0.31 ± 0.00 ms | 0.27 ± 0.01 ms | 0.28 ± 0.01 ms |
| **Delay at 0.30** | 30.9 ± 5.2 ms | 0.37 ms | 0.66 ms | 0.45 ms | 0.37 ms |
| **Delay at 0.50** | 952 ms | 738 ms | 778 ms | 770 ms | 435 ms |
| **Delay at 0.95** | 1.377 s | 1.377 s | 1.377 s | 1.377 s | 1.59 ± 0.09 s |
| **Queue at 0.05** | 14.6 kB | 207 B | 248 B | 205 B | 207 B |
| **Queue at 0.95** | 9.99 MB | 9.99 MB | 9.99 MB | 9.99 MB | 9.82 MB |

![Mean delay versus load](results/figures/delay_vs_load_ci.png)
![Average queue versus load](results/figures/queue_vs_load_ci.png)

**What the data show**

* At light load the dynamic services have about **0.3 ms** delay and the fixed service about **16 ms**: a factor of about **57**
  (limited versus fixed). Because the fixed result varies strongly between seeds (heavy-tailed bursts), the 95% interval of that factor is wide,
  roughly 24 to 90.
* The four non-elastic services saturate at **1.377 s** and a queue of 10 MB. The drain bound for a full 10 MB buffer at the guaranteed
  rate is 8 x 10^7 bit / 60 Mb/s = **1.333 s**; the simulated plateau is about 3% higher, which is consistent with whole-packet windows never
  being filled exactly (estimate, not separately measured).
* **Elastic** differs from the others at high load: lower delay between loads 0.5 and 0.7, but a higher plateau at 0.95 (1.59 s).
* The **fixed service drops bytes even at load 0.05** (about 1 MB per ONU over the measurement interval) because very long bursts overflow
  the buffer while the dynamic services drop nothing up to load 0.3. Loss is recorded in the result files but was not part of the
  original delay and queue figures.
* The delay curves rise steeply between loads 0.45 and 0.5. The paper reports the knee at 0.55-0.6.

## Validation

| Check | Expectation | Observed |
|---|---|---|
| Saturation bound | 10 MB / 60 Mb/s = 1.333 s | plateau 1.377 s |
| Little's law (Q = lambda W, lambda = load x 12.5 MB/s) | ratio 1.0 | 1.18 (limited) to 1.27 (constant credit) at loads 0.05-0.3 |
| Effective load | realised = nominal | generator equations give 1.17-1.19 times nominal (burst rounding: mean 4.11 instead of 3.5 packets) |

The Little's-law ratio above 1.0 and the early knee (nominal about 0.47-0.5 instead of 0.55-0.6) are explained by an effective load above the
nominal value. That explanation follows from the generator equations and **has not yet been confirmed with a generated-bytes counter**
(first item of the roadmap).

`python analysis/validate.py` runs these checks automatically (also on every push through GitHub Actions).

## Repository layout

```
src/                 OMNeT++ model: OLT, ONU, Traffic (C++), ipact.msg, Project5.ned, omnetpp.ini
analysis/            summarize_results.py, plot_results.py, validate.py, plotting_original.py
results/raw/         the 950 raw .sca result files (zip)
results/summary/     summary.csv (means and 95% confidence intervals)
results/figures/     original figures and confidence-interval figures
docs/                algorithm.md (model details), reproducing.md, roadmap.md, IPACT_report.pdf
.github/workflows/   automatic analysis checks
```

## Quick start

Regenerate all tables and figures from the stored results (no OMNeT++ required):

```bash
git clone https://github.com/<your-github-username>/ipact-omnetpp.git
cd ipact-omnetpp
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python analysis/summarize_results.py
python analysis/plot_results.py
python analysis/validate.py
```

To rebuild and re-run the simulation in OMNeT++ 6.x, follow [`docs/reproducing.md`](docs/reproducing.md).
Model details, formulas and parameters are in [`docs/algorithm.md`](docs/algorithm.md).

## Limitations and known issues

1. The Request is sent when the Grant arrives (not at the end of the window), so it is slightly stale.
2. Channels have delay but no data rate, so bursts are not serialised and the RTT estimate subtracts a transmission time that was not spent
   in the channel (the estimate is slightly low).
3. Delay excludes the burst's transmission time and upstream propagation. No ranging or in-band signalling is modelled.
4. The traffic generator realises about 1.17-1.19 times the nominal load; this is why the knee appears early.
5. The fixed-service results at light load have large seed-to-seed variance (heavy tails); more runs would narrow the interval.
6. The paper's per-ONU delay and loss surfaces were not reproduced.
7. The code was developed with OMNeT++ 6.4; other versions have not been tested.

## Citation

If you use this work, cite it with [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button), and cite the reference paper:

* G. Kramer, B. Mukherjee and G. Pesavento, "IPACT: A dynamic protocol for an Ethernet PON (EPON)", *IEEE Communications Magazine*, vol. 40, no. 2, pp. 74-80, 2002.
* G. Kramer and G. Pesavento, "Ethernet passive optical network (EPON): Building a next-generation optical access network", *IEEE Communications Magazine*, vol. 40, no. 2, pp. 66-73, 2002.
* M. P. McGarry, M. Maier and M. Reisslein, "Ethernet PONs: A survey of dynamic bandwidth allocation (DBA) algorithms", *IEEE Communications Magazine*, vol. 42, no. 8, pp. S8-S15, 2004.
* W. E. Leland, M. S. Taqqu, W. Willinger and D. V. Wilson, "On the self-similar nature of Ethernet traffic (extended version)", *IEEE/ACM Transactions on Networking*, vol. 2, no. 1, pp. 1-15, 1994.

## Acknowledgements

Developed under the guidance of Prof. Aneek Adhya, G. S. Sanyal School of Telecommunications, IIT Kharagpur.

## License

The code and analysis scripts are released under the [MIT License](LICENSE). OMNeT++ is a separate product with its own license terms,
which apply to its use.
