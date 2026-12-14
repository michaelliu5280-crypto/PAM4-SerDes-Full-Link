# 112 Gbps PAM4 Full SerDes Link Design & Sign-off Capstone

**Project 10 | Python / NumPy | Behavioral system design | Link characterization | Corner verification**

## Overview

This capstone integrates TX equalization, synthetic channel modeling, receiver front-end impairments, timing recovery, adaptive equalization, threshold calibration and error-rate assessment into a 56 GBd PAM4 behavioral link. The objective is to identify architecture-level bottlenecks under project-defined verification criteria rather than force every corner to pass.

**Disposition: nominal PASS; full-corner sign-off FAIL.** All five selectable cases were rerun from the supplied source. Deep notch and combined stress fail vertical Q; crosstalk reduces vertical margin, and reflection nearly exhausts the FFE noise-penalty budget. These are simulation results, not silicon measurements or standards compliance.

## Architecture

```text
Behavioral codeword packing → PAM4 / Gray mapping + level compression
 → TX FIR → Oversampling → TX bandwidth → Synthetic channel + SI stress
 → RX bandwidth → CTLE → Offset calibration → AGC → ADC
 → Training-based coarse alignment → Second-order early/late CDR
 → 3-tap FFE + 3-tap DFE → Calibrated PAM4 slicer
 → Frozen-EQ validation → Pre-FEC BER → Behavioral FEC proxy
```

| Parameter | Configuration |
|---|---|
| Data rate / symbol rate | 112 Gb/s raw / 56 GBd |
| UI / Nyquist / samples per UI | 17.857 ps / 28 GHz / 8 |
| PAM4 levels | [-3, -0.85, +0.85, +3] (level-compression proxy) |
| Gray mapping | 00 / 01 / 11 / 10 |
| TX FIR / bandwidth | [0.82, -0.18] / 35 GHz |
| Channel | Synthetic minimum-phase model, 11.981 dB loss at Nyquist, 1 ns delay |
| RX bandwidth / CTLE | 32 GHz / 4 dB asymptotic boost, 10 GHz zero |
| ADC | 6-bit, ENOB proxy 5 |
| CDR | Second-order early/late; Kp=0.02, Ki=2.5e-5; 32-UI TED average; 8-UI latency |
| Timing stress | RJ 0.01 UI RMS; SJ 0.05 UI peak-to-peak at 40 MHz |
| FFE / DFE | 3 taps each; FFE main fixed at 1; noise-penalty proxy budget 0.3 dB |
| Validation length | 163,200 symbols / 326,400 bits (600 behavioral codewords) |
| Behavioral FEC | 544-bit groups; up to 15 bit errors corrected using TX truth (not a codec) |

## Verification cases

| Case | Offset | Echo at +3 UI | Gaussian notch at 18 GHz | Crosstalk proxy |
|---|---:|---:|---:|---:|
| Nominal | 50 ppm | — | — | — |
| Reflection | 50 ppm | 12% | — | — |
| Deep notch | 50 ppm | — | 12 dB | — |
| Crosstalk | 50 ppm | — | — | -20 dB RMS |
| Combined | 500 ppm | 8% | 6 dB | -24 dB RMS |

The notch uses a 4 GHz Gaussian-shape FWHM parameter. All cases use the same architecture and nominal timing jitter; calibration and training are performed per case, then EQ is frozen for validation. This is not a test of one common frozen coefficient set across all corners.

## Reproduced results

Five cases were executed with Python 3.13.5, NumPy 2.3.5 and Matplotlib 3.10.8. Only `SIM_CASE` was changed in temporary test copies; the distributed simulation source is byte-for-byte identical to the original upload under a new filename. Results below are from these reruns, not copied from the earlier report.

| Case | Worst Q (>=3) | FFE penalty (<=0.3 dB) | Pre-FEC bit errors / 326,400 | Case result |
|---|---:|---:|---:|---|
| Nominal | 7.0061 | 0.1546 | 0 | PASS |
| Reflection | 7.3644 | 0.2942 | 0 | PASS |
| Deep notch | 2.2265 | 0.1180 | 1,391 | FAIL / OPEN |
| Crosstalk | 3.3760 | 0.2076 | 0 | PASS |
| Combined | 2.5760 | 0.1139 | 357 | FAIL / OPEN |

![Worst vertical Q across five reproduced cases](figures/corner_vertical_q.png)

![FFE noise penalty proxy across five reproduced cases](figures/corner_ffe_penalty.png)

- Deep notch produces 1,391 bit errors before the FEC proxy (BER 4.26e-3) and fails the vertical-Q criterion.
- Combined stress produces 357 pre-FEC bit errors (BER 1.09e-3). Mean CDR frequency correction is -499.627 ppm against a +500 ppm injected offset. The 0.5-UI slip proxy is false in the measured interval.
- Reflection leaves about 0.00585 dB of FFE penalty headroom under the 0.3 dB project limit.
- All five cases report zero post-FEC proxy bit errors; the bitwise zero-error 95% upper estimate is 9.178e-6 under an IID Bernoulli assumption. Correlated errors and truth-assisted correction limit this interpretation; it does not establish a real post-FEC BER or compliance.

### Engineering decision

Retain the current CDR and nominal equalizer architecture in this behavioral study. Prioritize channel/package SI improvements: deep spectral notch, crosstalk-related margin loss and reflection-related resource headroom. The combined failure is not resolved merely by increasing timing-loop gain. No hardware cost or external standard is evaluated.

### Historical report comparison

The original notes' matrix is preserved [here](figures/original_signoff_matrix.png) for traceability. Its nominal and combined Q values agree with the reruns at the reported precision (7.006 and 2.576). The earlier deep-notch Q (2.237), crosstalk Q (3.417) and reflection FFE penalty (0.2939 dB) differ slightly from this source version; use the reproduced table above as the primary result. The cause of the historical numerical differences has not been established.

## Engineering study: specification to final decision

The project is organized into eight phases, following the original 67-page engineering notebook. The detailed documentation preserves the reasoning behind the design, not just the pass/fail outcome.

| Phase | Technical study | Documentation |
|---|---|---|
| 1 | System specification and resource constraints | [Architecture & requirements](docs/01_architecture.md) |
| 2 | Impairment ownership and workload sharing | [Architecture & requirements](docs/01_architecture.md#impairment-responsibility) |
| 3 | Nominal end-to-end integration | [Nominal & ablation](docs/02_nominal_and_ablation.md) |
| 4 | One-at-a-time impairment idealization | [Nominal & ablation](docs/02_nominal_and_ablation.md#historical-ablation) |
| 5 | Reflection, notch, crosstalk and combined stress | [Corner diagnostics](docs/03_corner_diagnostics.md) |
| 6–8 | Bottleneck ranking, sign-off and architecture decisions | [Verification disposition](docs/04_signoff_and_decisions.md) |

### Nominal link and impairment sensitivity

![Nominal channel insertion loss](figures/nominal_channel_response.png)

![Nominal PAM4 decision distributions](figures/nominal_pam4_clusters.png)

![Historical single-impairment ablation](figures/historical_nominal_ablation.png)

The ablation belongs to an earlier baseline (Q = 7.5153); the final rerun uses Q = 7.0061. They are intentionally not combined. The historical study distinguishes RLM-induced spacing compression, ADC-induced spread, and bandwidth/equalizer coupling.

### Why the link fails under channel stress

![Three-eye vertical Q per corner](figures/corner_three_eye_q.png)

![Deep-notch PAM4 decision distributions](figures/deep_notch_pam4_clusters.png)

![DFE tap coefficients](figures/corner_dfe_taps.png)

The reflection case has a dominant third DFE tap and nearly exhausted FFE penalty headroom. Deep notch broadens all four clusters, while crosstalk primarily reduces interference margin. The middle eye remains the limiting eye in these five cases. These distributions are truth-grouped slicer-input histograms, not oversampled eye diagrams.

### Timing recovery and FEC workload

![Combined corner frequency tracking at 500 ppm](figures/combined_frequency_tracking.png)

![Codeword error statistics](figures/corner_fec_workload.png)

The frequency-loop response and residual timing metrics support retaining the CDR for these conditions. The FEC proxy reports no failed groups, but it does not remove the vertical-margin failure or establish hardware post-FEC BER.

**Further evidence:** [figure index](figures/README.md) links all 26 figures, including timing and cluster plots for each case, FFE/DFE workload, historical sign-off matrix and the configured analytic notch response. [Expanded diagnostic CSV](results/corner_diagnostics.csv) preserves individual tap, eye, clipping and FEC statistics extracted from the existing logs.

## Reproduce the simulation

Requires Python and the packages in `requirements.txt`. From the repository root:

```bash
python -m pip install -r requirements.txt
python src/full_link.py
```

The default case is `nominal`. To run a different case, change the single `SIM_CASE = "nominal"` setting near the top of `src/full_link.py` to one of `reflection`, `deep_notch`, `crosstalk`, or `combined`, then rerun. The script prints the results and displays channel, timing, frequency and PAM4-cluster plots. Close each plot window to continue if the backend blocks. For headless execution, set `MPLBACKEND=Agg`; the original source does not save its plots automatically. Some plot titles say “Nominal” even for stress cases; use the console's active-case label to identify the run.

| Resource | Description |
|---|---|
| [Simulation source](src/full_link.py) | Original Python implementation, renamed only |
| [Corner summary](results/corner_summary.csv) | Parsed numeric results from all five reruns |
| [Nominal log](results/nominal.txt) | Full console results |
| [Reflection log](results/reflection.txt) | Full console results |
| [Deep notch log](results/deep_notch.txt) | Full console results |
| [Crosstalk log](results/crosstalk.txt) | Full console results |
| [Combined log](results/combined.txt) | Full console results |

## Limitations

- Synthetic channel; no measured PCB/package S-parameters. The Gaussian magnitude notch is a frequency-domain stress proxy, not a validated causal physical channel. Crosstalk uses a delayed, RMS-scaled copy of the victim waveform, not an independently generated aggressor lane.
- Offset and AGC estimates use samples beyond the acquisition interval, including later data; this is offline behavioral calibration, not a causal real-time receiver implementation. Coarse alignment and training use known transmitted symbols.
- CDR slip proxy tests residual timing error against 0.5 UI only in the acquisition-end to DD-end interval; it is not a full-stream cycle-slip detector. The reported timing RMS is calculated as standard deviation around the mean.
- FFE noise penalty is a coefficient-norm proxy. The behavioral FEC groups 544 bits with no parity overhead and uses TX truth to correct groups with <=15 errors; it is not RS-FEC or an actual decoder. The statistical confidence bound is conditional on its trial model.
- Integrated-link bathtub/horizontal opening and BER-qualified JTOL are not rerun by this script. Historical Project 9 evidence is inherited; burst robustness remains an open risk. No industry compliance or silicon sign-off claim is made.
- Reproduction was checked in one Linux Python environment; no cross-platform validation or exhaustive corner sweep was performed. No new algorithm tuning was performed.

## Related portfolio project

[Project 11 — PAM4 SerDes Receiver & CDR Characterization](https://github.com/michaelliu5280-crypto/PAM4-SerDes-CDR-Portfolio)
