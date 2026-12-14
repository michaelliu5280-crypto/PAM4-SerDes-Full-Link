# Phase 5 | Channel corner experiments

[Back to project](../README.md)

All five cases use the same architecture, but train/calibrate independently and freeze EQ for validation. This is not validation of a single frozen coefficient set across all corners. Results below are from the prior final-source runs.

![Three-eye margin](../figures/corner_three_eye_q.png)

## Reflection — resource headroom rather than vertical failure

A +12% echo at +3 UI reshapes the pulse. The third DFE tap becomes dominant (`b3 = -0.14699` in the implementation sign convention). Worst Q = 7.3644, but FFE penalty = 0.29415 dB, leaving only 0.00585 dB under the 0.3 dB constraint. A particular echo can improve a sampled distribution while consuming equalizer resources; it is not evidence that reflections are generally beneficial.

![Reflection clusters](../figures/reflection_pam4_clusters.png)

![DFE tap allocation](../figures/corner_dfe_taps.png)

## Deep notch — vertical margin failure

The configured stress uses a 12 dB Gaussian magnitude notch centered at 18 GHz, with a 4 GHz FWHM parameter. It is a synthetic impairment, not a causal measured notch model. The final inner spacing is still 1.6662, but cluster sigma rises to approximately 0.372–0.373 (nominal ~0.12). Worst Q drops to 2.2265; DFE absolute tap sum is 0.4810 (about 7.9× nominal), reflecting greater residual ISI workload. Pre-FEC errors = 1,391 / 326,400.

![Configured analytic notch](../figures/configured_notch_response.png)

![Deep notch clusters](../figures/deep_notch_pam4_clusters.png)

## Crosstalk — interference margin

The -20 dB RMS stress is a delayed, RMS-scaled victim-waveform proxy, not an independent aggressor lane. In this case Q = 3.3760, close to the threshold 3.0, with sigma about 0.244–0.249. DFE workload (0.0595) is near nominal; the impairment is not resolved merely by allocating more DFE taps. A real aggressor model would be required to generalize this finding.

![Crosstalk clusters](../figures/crosstalk_pam4_clusters.png)

## Combined corner — distinguish timing from voltage margin

Combined stress: +500 ppm, +8% echo at 3 UI, 6 dB notch and -24 dB RMS interference proxy, plus nominal RJ/SJ. Worst Q = 2.5760 and pre-FEC errors = 357. FFE penalty is only 0.11391 dB; DFE tap sum increases to 0.2090. Middle spacing drops to 1.6455 while cluster sigma grows to about 0.316. Mean frequency correction is -499.627 ppm, and the defined 0.5-UI slip proxy does not trigger in its observation window. The evidence points to vertical residual distortion/interference rather than CDR acquisition or FFE budget as the limiting factor for this case.

![Combined clusters](../figures/combined_pam4_clusters.png)

![Combined frequency tracking](../figures/combined_frequency_tracking.png)

![Combined residual timing](../figures/combined_residual_timing.png)

## Cross-corner workload

![FFE penalty](../figures/corner_ffe_penalty.png)

![DFE absolute tap sum](../figures/corner_dfe_workload.png)

![Pre-FEC errors](../figures/corner_pre_fec_errors.png)

![FEC error-count workload](../figures/corner_fec_workload.png)

| Case | Mean errors/group | P99 | Max | Max contiguous bit-error burst |
|---|---:|---:|---:|---:|
| Nominal | 0 | 0 | 0 | 0 |
| Reflection | 0 | 0 | 0 | 0 |
| Deep notch | 2.3183 | 12 | 14 | 2 |
| Crosstalk | 0 | 0 | 0 | 0 |
| Combined | 0.5950 | 3 | 4 | 1 |

No observed group exceeds the truth-assisted correction capacity of 15. Deep notch comes close (maximum 14), even though observed post-proxy errors are zero. This is not a proof of burst robustness or actual FEC compliance; a controlled burst experiment and real codec are separate work.

[All figures](../figures/README.md) · [Summary CSV](../results/corner_summary.csv) · [Diagnostic CSV](../results/corner_diagnostics.csv)
