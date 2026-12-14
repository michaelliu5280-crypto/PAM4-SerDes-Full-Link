# Phase 1–2 | Architecture, specifications and impairment responsibility

[Back to project](../README.md)

## Design objective

A 56 GBd / 112 Gb/s PAM4 behavioral link with constrained receiver resources. The objective is to quantify residual impairments and determine which architectural changes deserve priority, rather than tune every block independently for the best possible eye.

```mermaid
flowchart TD
 A[Random bits and behavioral grouping] --> B[PAM4 Gray map and level compression]
 B --> C[2-tap TX FIR and 35 GHz TX bandwidth]
 C --> D[Synthetic channel plus reflection / notch / interference]
 D --> E[32 GHz RX bandwidth and CTLE]
 E --> F[Offset calibration and AGC]
 F --> G[6-bit ADC, ENOB proxy 5]
 G --> H[Coarse timing and second-order CDR]
 H --> I[Adaptive 3-tap FFE and 3-tap DFE]
 I --> J[Threshold calibration and PAM4 slicer]
 J --> K[Frozen-EQ validation and pre-FEC BER]
 K --> L[Truth-assisted behavioral FEC proxy]
```

This diagram represents the simulation implementation, not a real coded link. The FEC grouping has no parity overhead, and calibration uses offline observations.

## Model and resource definitions

| Block | Configuration | Design implication |
|---|---|---|
| Signaling | 56 GBd, 8 samples/UI, UI 17.857 ps, Nyquist 28 GHz | 112 Gb/s raw bits, Gray map 00/01/11/10 |
| TX levels | -3, -0.85, +0.85, +3 | Compressed inner levels; RLM proxy, not standard measured RLM |
| TX FIR | [0.82, -0.18] | Nominal de-emphasis; no unlimited TX swing |
| TX / RX bandwidth | 35 / 32 GHz | First-order behavioral filters |
| Channel | IL(f) = 1.1 sqrt(f_GHz) + 0.22 f_GHz dB; 256 taps; 1 ns delay | Minimum-phase reconstruction; 11.981 dB loss at 28 GHz |
| CTLE | Zero 10 GHz, pole 15.849 GHz, 4 dB asymptotic boost | Reduces high-frequency loss but can enhance noise |
| Offset / AGC | +0.35 injected offset, offline calibration and gain setting | Preserve ADC range, not SNR improvement |
| ADC | 6 bits, ENOB proxy 5; full scale 0.85 times observed peak | Resolution versus clipping trade-off |
| CDR | Early/late TED; Kp=0.02, Ki=2.5e-5; delta 1 sample; average 32 UI; latency 8 UI; phase step 0.25 sample = 1/32 UI | Phase/frequency correction with finite resolution |
| FFE / DFE | 3 taps each, FFE main fixed to 1 | Limit the linear equalizer's coefficient norm; DFE uses prior decisions |
| FEC | 544-bit group, t=15 | Error-count proxy, not an actual codec |

![Nominal channel loss](../figures/nominal_channel_response.png)

The pure propagation delay shifts alignment; it is not itself ISI. The minimum-phase approximation supplies a phase response for the analytic magnitude model; it does not reproduce a measured package or board.

## Equalizer and CDR update logic

The conceptual second-order loop updates frequency by an integral term and sampling phase by both frequency and proportional phase-error terms. The implementation includes TED averaging, latency and quantized phase correction. A first-order phase loop may track a constant frequency offset within its operating range but generally requires residual phase error; a second-order loop provides an explicit frequency state.

The receiver trains against known symbols, then adapts in decision-directed mode and freezes the EQ for validation. The FFE constraint is `10 log10(1 + w_pre² + w_post²) ≤ 0.3 dB`, equivalent to a side-tap norm limit of approximately 0.26743. This is a white-noise coefficient-norm proxy, not a measured noise figure.

| Stage | Groups (544 bits each) | PAM4 symbols |
|---|---:|---:|
| Acquisition | 20 | 5,440 |
| Training | 100 | 27,200 |
| Decision-directed | 50 | 13,600 |
| Validation | 600 | 163,200 |
| Guard | 2 | 544 |

## Impairment responsibility

| Impairment | Primary owner | Secondary mitigation / trade-off |
|---|---|---|
| TX level compression | TX linearity | Threshold calibration optimizes boundaries, not lost spacing |
| High-frequency attenuation | TX FIR, CTLE, FFE | Swing and noise-enhancement cost |
| Precursor ISI | FFE | TX FIR may assist |
| Postcursor ISI | DFE | TX FIR / FFE share workload; decision errors may propagate |
| Reflection | Channel / SI | DFE cancels some discrete echoes |
| Spectral notch | Channel / SI | CTLE / FFE limited by noise and available information |
| Crosstalk | Channel / SI | Receiver margin, FEC; no independent aggressor cancellation in this model |
| DC offset | Offset calibration | Preserve threshold and ADC headroom |
| Amplitude scaling | AGC | ADC full-scale selection |
| Quantization | ADC resolution / ENOB | Range utilization |
| Clipping | AGC / ADC full scale | Lost amplitude information cannot be uniquely recovered |
| Static phase / frequency offset | CDR P / I paths | Finite loop dynamics and resolution |
| Low/high-frequency jitter | CDR tracking / horizontal margin | JTOL must be separately assessed |
| Random noise | SNR / margin design | FEC corrects some remaining errors |
| Sparse / burst errors | FEC / interleaving | Burst-source mitigation and explicit codeword testing |

The table is the design responsibility map from the original report (pp. 28–30), translated and consolidated. It describes design intent, not proof that every mitigation has been implemented or verified.

## Project-defined verification targets

Worst vertical Q ≥ 3.0; horizontal opening ≥ 0.15 UI at BER 1e-3; stable CDR with no nominal slip; FFE penalty ≤ 0.3 dB; controlled ADC range; statistical BER reporting; JTOL project mask; pre-FEC margin below correction cliff; post-FEC proxy target ≤ 1e-5; explicit burst and combined-stress evaluation. Not all targets are exercised by the final script. See [sign-off disposition](04_signoff_and_decisions.md).
