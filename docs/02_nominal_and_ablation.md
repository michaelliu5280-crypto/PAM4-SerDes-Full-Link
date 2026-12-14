# Phase 3–4 | Nominal integration and sensitivity analysis

[Back to project](../README.md)

## Final-source nominal rerun

The baseline includes 50 ppm frequency offset, 0.01 UI RMS RJ and 0.05 UIpp sinusoidal jitter at 40 MHz. 163,200 symbols (326,400 bits) are evaluated after adaptation. The figures and table below are from the previous final-source rerun, not the earlier ablation notebook.

| Quantity | Result |
|---|---:|
| Residual RX offset | +0.000834 |
| AGC gain | 2.517440 |
| ADC clipping fraction | 0.067602 |
| Coarse alignment correlation | 0.977509 |
| Mean CDR frequency correction | -50.124 ppm |
| Timing bias / standard deviation | -0.030795 / 0.020954 UI |
| Maximum absolute timing error | 0.102240 UI |
| FFE noise penalty | 0.154625 dB |
| DFE sum of absolute taps | 0.060894 |
| Lower / middle / upper worst Q | 8.8855 / 7.0061 / 8.8794 |
| Pre-FEC observed bit errors | 0 / 326,400 |

![Nominal timing](../figures/nominal_residual_timing.png)

![Nominal frequency tracking](../figures/nominal_frequency_tracking.png)

![Nominal cluster distributions](../figures/nominal_pam4_clusters.png)

The middle-eye spacing is 1.705384, lower than the outer-eye spacings near 2.14. The four cluster standard deviations are roughly 0.119–0.121. The level compression is therefore a direct contributor to the nominal middle-eye margin bottleneck. The ADC clipping fraction is nonzero; it is reported rather than treated as absence of clipping. The nominal result passes the four checks executed by the final script, not the entire verification plan.

## Historical ablation

The original notebook (pp. 35–46) changes one impairment at a time. Its own nominal Q is **7.5153**, not the final-source nominal Q of 7.0061. The ablation is historical evidence; these six experiments have not been rerun with the final source in this update.

| Idealized condition | Worst Q | Change vs historical nominal | Interpretation |
|---|---:|---:|---|
| Nominal | 7.5153 | — | Historical baseline |
| Inner level 0.85 → 1.0 | 8.7659 | +1.2506 | Restores middle-eye spacing; FFE / DFE almost unchanged |
| RX offset 0.35 → 0 | 7.5153 | ~0 | Offline offset calibration already absorbs the tested offset |
| ADC 16-bit / ENOB 16 / FS 1.05 | 8.7694 | +1.2541 | Narrows clusters; does not restore compressed level spacing |
| RX BW 32 → 1000 GHz | 9.2113 | +1.6960 | Raises Q but increases EQ workload |
| TX BW 35 → 1000 GHz | 8.6599 | +1.1446 | Raises Q; changes FIR/CTLE/EQ interaction |
| Frequency offset 50 → 0 ppm | 7.5198 | +0.0045 | Tested nominal CDR already compensates offset |

![Historical ablation chart](../figures/historical_nominal_ablation.png)

### Why bandwidth is not an independent additive impairment

With near-ideal RX bandwidth, historical FFE penalty increases from 0.154 to 0.230 dB and DFE absolute tap sum from 0.0616 to 0.1769. Removing a low-pass limitation changes the spectral balance seen by the already selected 4 dB CTLE. Similarly, near-ideal TX bandwidth changes the effective pre-emphasis reaching the channel. Higher Q and higher equalizer workload can occur together. These one-factor sensitivities are not independent losses and should not be summed into a link budget.

### Engineering takeaway

RLM and ADC nonidealities affect distinct components of vertical margin: spacing and spread. Offset and nominal frequency offset are largely absorbed by calibration and the timing loop in the tested configuration. The bandwidth results reveal coupling rather than an argument for an unrealistic 1000 GHz front end.

Data: [historical ablation CSV](../results/historical_nominal_ablation.csv), [final nominal console log](../results/nominal.txt). Historical numerical differences are preserved and not silently reconciled.
