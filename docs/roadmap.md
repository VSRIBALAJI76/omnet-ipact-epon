# Roadmap: from IPACT to next-generation PONs

The work is the first stage of a longer plan to build a validated, modular simulator for passive optical networks.
Each phase reuses the OLT/ONU structure, the traffic generator, the measurement framework and the validation method
(closed-form bound plus Little's law) of this repository. The scope and order will be refined with the supervisor.

| Phase | Goal | Main additions | Validation |
|---|---|---|---|
| 1. Consolidate IPACT | Remove known deviations | Correct the OFF-time formula (true mean burst), add a generated-bytes counter, send the Request at the end of the window, give channels a data rate (exact RTT), 95% confidence intervals (done in the analysis scripts), reproduce the per-ONU delay and loss surfaces of the reference paper | Realised load equals nominal load; Little's-law ratio near 1.0; knee near 0.6 |
| 2. EPON and 10G-EPON | Parameterise the line rate | Upstream rate 1 and 10 Gb/s (10/1 asymmetric), recompute W_MAX, T_MAX and guard time (about 150,000 B at 10 Gb/s for 16 ONUs), priority queues, REPORT/GATE-style messages | Saturation bound at the new rate; comparison with Phase 1 |
| 3. GPON, XG-PON, XGS-PON | Frame-based DBA | 125 µs frames, bandwidth map and DBRu reports, T-CONTs, status-reporting and non-status-reporting DBA, fragmentation | Frame-level throughput bound; delay and queue compared with IPACT |
| 4. TWDM-PON (NG-PON2) | Wavelength dimension | Several wavelengths, wavelength manager, tunable ONUs, edge-computing and anomalous (for example DDoS) traffic scenarios | Per-wavelength and aggregate capacity checks |

## Open research questions

* How much of the fixed-versus-dynamic gap survives at higher line rates, when the guaranteed rate per ONU exceeds the burst rate of the access link?
* How do DBA policies behave under heavy-tailed traffic when ONUs misbehave (inflated reports, flooding)?
* Which parts of the IPACT results transfer to frame-based DBA in GPON-family systems?
