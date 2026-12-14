# Phase 6–8 | Bottleneck ranking, verification status and design decisions

[Back to project](../README.md)

## Bottleneck ranking

The original report's ranking is an engineering prioritization, not a universal quantitative ranking. The final-source reruns preserve its principal conclusions:

| Rank | Impairment | Evidence | Priority |
|---:|---|---|---|
| 1 | Deep spectral notch | Q 2.2265, 1,391 bit errors, DFE workload ~7.9× nominal | Channel/SI root cause |
| 2 | Crosstalk | Q 3.3760, little DFE workload change | Interference margin |
| 3 | Reflection | FFE penalty 0.29415 / 0.3 dB | Equalizer headroom and channel echo |
| 4 | ADC nonideality | Historical idealization recovers +1.2541 Q | Nominal margin contributor |
| 5 | RLM proxy | Historical idealization recovers +1.2506 Q | TX level-spacing optimization |
| 6 | Timing jitter / CDR | Nominal timing std 0.020954 UI; no slip proxy event | Monitor; not observed limiting cause |
| 7 | Static frequency offset | Historical 50→0 ppm has little Q effect; +500 ppm compensated in combined | Keep frequency loop |
| 8 | RX DC offset | Historical offset idealization has ~0 Q effect | Calibration absorbs tested offset |

## Verification matrix

The following distinguishes checks exercised by the final script from items inherited from Project 9 or left open. “Pass” is project-specific, not industry compliance.

| Check | Requirement | Evidence | Status |
|---|---|---|---|
| Nominal Q | ≥3.0 | 7.0061 | PASS |
| Nominal CDR | Stable / no slip proxy | False 0.5-UI proxy | PASS for observed interval |
| Nominal pre-FEC | Statistical reporting | 0 / 326,400 bits | Reported |
| FFE penalty | ≤0.3 dB | All cases; reflection 0.29415 | PASS / low headroom |
| Deep notch Q | ≥3.0 | 2.2265 | FAIL |
| Crosstalk Q | ≥3.0 | 3.3760 | PASS / low margin |
| Combined Q | ≥3.0 | 2.5760 | FAIL |
| Combined CDR | Stable at +500 ppm | -499.627 ppm; no slip proxy | PASS for observed interval |
| Post-FEC proxy | ≤1e-5 at 95% confidence | 0 errors; nominal IID bound 9.178e-6 | Proxy PASS only |
| Horizontal opening | ≥0.15 UI at BER 1e-3 | Original notes cite 0.1765 UI previously in Project 9 | OPEN for integrated link |
| BER-qualified JTOL | Project mask | Original notes inherit Project 9 pass | Not rerun / OPEN for integrated link |
| ADC saturation | Controlled range | Clipping statistics logged; no explicit independent limit | Reported / not separately qualified |
| Burst robustness | Explicit evaluation | Original notes identify risk; incidental burst lengths logged | OPEN RISK |
| Full corner sign-off | All required criteria | Two vertical failures plus open items | FAIL / OPEN |

[Original historical matrix image](../figures/original_signoff_matrix.png) is retained for traceability. It contains historical numbers (e.g., notch Q 2.237, crosstalk Q 3.417) that differ slightly from the rerun. The final-source CSV and logs govern the reproduced result. No claim of an actual post-FEC BER is made: 544-bit groups have no encoded parity and correction uses TX truth. The zero-error bound `1 - 0.05^(1/N)` requires independent, constant-probability trials; correlated residual errors violate that simple model.

## Architecture trade-off and disposition

- **Retain** second-order CDR gains for the examined cases: combined timing tracking is adequate in the observed interval; more bandwidth is not a direct remedy for vertical failure.
- **Retain** 3-tap FFE while managing reflection headroom; avoid raising its penalty budget merely to manufacture a pass.
- **Retain** 3-tap DFE provisionally. Notch-induced residual distortion and interference remain after adaptation; added taps are a candidate for a separate sweep, not a proven fix.
- **Retain** 6-bit / ENOB-5 ADC as the nominal behavioral choice. Ideal ADC improves nominal Q, but it does not directly repair a spectral notch.
- **Improve first** the channel/package SI environment: resonant notch, lane coupling, echo/impedance discontinuities, loss profile. The present simulator cannot establish which physical component causes these effects.
- **Next verification** would use realistic measured channel data and independent aggressor waveforms, repeat integrated bathtub/JTOL, characterize burst behavior with a real FEC code, and sweep physical corners and seeds. These are recommendations, not completed experiments.

**Final disposition: nominal executed checks PASS; full-corner sign-off FAIL with additional open verification items.**
