# Results

| Path | Content |
|---|---|
| `raw/ipact_results_sca.zip` | The 950 OMNeT++ scalar files (`<Config>-<run>.sca`): 5 configurations x 19 loads x 10 repetitions |
| `summary/summary.csv` | Aggregated results written by `analysis/summarize_results.py` |
| `figures/figure3_delay.png`, `figures/figure4_queue.png` | Original figures from the project (`analysis/plotting_original.py`) |
| `figures/delay_vs_load_ci.png`, `figures/queue_vs_load_ci.png` | The same data with 95% confidence intervals (`analysis/plot_results.py`) |

## Columns of `summary.csv`

| Column | Meaning |
|---|---|
| `config` | Grant service: Fixed, Limited, ConstCredit, LinearCredit, Elastic |
| `load` | Nominal offered load (fraction of the 100 Mb/s access rate per ONU) |
| `n_runs` | Number of independent runs (seeds), 10 |
| `mean_delay_s`, `ci95_delay_s` | Mean packet delay and 95% Student-t confidence half-width over the runs |
| `mean_queue_bytes`, `ci95_queue_bytes` | Time-averaged queue size per ONU and its 95% half-width |
| `mean_dropped_bytes_per_onu` | Bytes dropped on buffer overflow per ONU (after warm-up) |

Each run value is the mean over the 16 ONUs of that run; the mean and interval are taken over the 10 runs.
Delay is measured from packet generation to arrival of the carrying Grant and counts only packets sent after the
30 s warm-up. The queue is the exact time average over the 270 s measurement interval.
