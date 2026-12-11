# Model and algorithm

This document describes what the simulation implements. Source files are in [`../src`](../src).

## 1. Network model (`Project5.ned`)

* One `OLT` and `numONUs = 16` `ONU` modules.
* Two one-way channels per ONU, each with `delay = uniform(50us, 100us)`. The delay is a channel parameter evaluated
  once at network set-up, so every ONU has a fixed, independent upstream and downstream delay (mean round trip 150 µs).
* Channels carry **delay but no data rate**: bursts are not serialised in the channel; the OLT accounts for
  transmission time with `8·w / ruRate` in its own schedule.
* Messages (`ipact.msg`): `Grant {onuId, grantBytes}`, `Request {onuId, queueBytes}`, `DataBurst {onuId}`.
  Grant and Request are modelled as 4-byte packets, as in the reference paper.

## 2. Parameters (`omnetpp.ini`)

| Parameter | Value | Meaning |
|---|---|---|
| `sim-time-limit` | 300 s | Simulated time per run |
| `warmup-period` | 30 s | Statistics are discarded before this time |
| `repeat`, `seed-set` | 10, `${repetition}` | Independent seeded repetitions |
| `olt.ruRate` | 1 Gbps | Shared upstream rate |
| `olt.wMax` | 15,000 B | Maximum grant window |
| `olt.guardTime` | 5 µs | Guard time between bursts |
| `olt.creditConst` | 2,000 B | Constant credit |
| `olt.creditFactor` | 0.2 | Linear credit factor (grant = 1.2 Q) |
| `olt.service` | fixed, limited, constcredit, linearcredit, elastic | Selected by configuration |
| `onu.bufferBytes` | 10,000,000 B | ONU buffer |
| `onu.rdRate` | 100 Mbps | Access (user-side) rate |
| `onu.numSubSources` | 4 | ON/OFF sub-sources per ONU |
| `onu.paretoAlpha` | 1.4 | Pareto shape (Hurst parameter H = (3 - alpha)/2 = 0.8) |
| `onu.minPktSize`, `maxPktSize` | 64, 1518 B | Uniform packet size (mean 791 B) |
| `onu.offeredLoad` | 0.05 ... 0.95 (19 values) | Nominal load, fraction of `rdRate` per ONU |

Number of runs: 5 configurations x 19 loads x 10 repetitions = **950**, each 300 s.

## 3. Protocol logic

**Start-up.** The OLT sends a zero-byte Grant to ONU *i* at time *i* x guardTime and initialises every RTT estimate to 150 µs.

**ONU, on a Grant of window *w*:** dequeue whole packets from the head of the FIFO while the sum stays <= *w*; record each
packet's delay (now - generation time); send a `DataBurst`; send a `Request` carrying the bytes still queued.

**OLT, on a Request:**

1. update the RTT estimate: `(now - grantSentTime) - 8·w_prev / ruRate`, used if positive;
2. size the next window *w* with the selected service (table below);
3. schedule the Grant so that the burst arrives right after the previous one:

```
tau   = 8 w / ruRate
t_arr = max( t + RTT_i , t_busy + guardTime )
send the Grant at t_arr - RTT_i
t_busy = t_arr + tau
```

If the channel is idle the Grant leaves immediately. The polling order is not a fixed list: every Request triggers exactly one
Grant to the same ONU, so the order follows the order of Request arrivals.

## 4. Grant-sizing services

Notation: Q = bytes in the Request, W = `wMax`, N = 16, g_j = last grant given to ONU j.

| Service | Window w |
|---|---|
| Fixed | W |
| Limited | min(Q, W) |
| Constant credit | min(Q + 2000, W) |
| Linear credit | min(1.2 Q, W) |
| Elastic | min(Q, max(0, N·W - sum over j != i of g_j)) |

Properties: with all ONUs fully loaded each ONU receives W = 15,000 B per cycle; a slot is 120 µs of data + 5 µs guard = 125 µs;
16 slots give the 2 ms maximum cycle and a guaranteed rate of 15,000 x 8 / 2 ms = **60 Mb/s** per ONU.
`wMax = (T_MAX/N - guard) · ruRate / 8 = (125 - 5) µs x 125 B/µs = 15,000 B`.

## 5. Traffic model (`Traffic.cc`, `ONU.cc`)

* Each ONU aggregates `numSubSources = 4` independent Pareto ON/OFF sub-sources.
* **ON period:** burst length `n = ceil((1-U)^(-1/alpha))` packets (Pareto, minimum 1, alpha = 1.4); packets are emitted back to back at
  `rdRate` (spacing = packet size x 8 / rdRate).
* **OFF period:** Pareto with mean `m_off = m_on (1 - l)/l`, where `m_on = 3.5 · mean packet time`, `l = offeredLoad / numSubSources`.
* Nominal per-ONU rate = `offeredLoad x rdRate`.
* **Effective load:** the generator assumes a mean burst of alpha/(alpha-1) = 3.5 packets, but the rounded-up burst has mean
  1 + zeta(1.4) = 4.106 packets, so the realised load is about 1.17-1.19 times the nominal value (see the report, Chapter 4).

## 6. Measurements

* **Delay:** from packet generation to the arrival of the Grant that carries it. It excludes the burst's own transmission and upstream
  propagation. Only packets dequeued after the warm-up are counted.
* **Queue:** exact time integral of the buffer occupancy over the measurement interval divided by its length (270 s).
* **Dropped bytes:** bytes discarded on buffer overflow after the warm-up.
* Each ONU records `meanDelay`, `avgQueueBytes`, `droppedBytes`, `offeredLoad` at the end of the run.

## 7. Known simplifications

1. The Request is sent when the Grant arrives (reporting the queue after dequeuing), not at the end of the window.
2. Channels have no data rate, so the RTT estimate (which subtracts the Grant's transmission time) comes out slightly low.
3. Delay excludes transmission time and upstream propagation of the burst.
4. No ranging, in-band signalling or Grant-conflict handling; control messages are separate 4-byte packets.
5. The four sub-sources of an ONU may overlap, so the instantaneous arrival rate can exceed `rdRate`.
6. The effective-load explanation of the early knee is derived from the generator equations and has not yet been confirmed by a
   generated-bytes counter.
