# Figure catalog

[Back to project](../README.md)

## Per-case simulation plots

The channel loss plot shows the common underlying synthetic loss law. Duplicate base-channel plots from the stress cases are omitted; the configured analytic notch response is provided separately. The case-specific timing and distribution plots were captured during earlier reruns. They are not measurements or oversampled eye diagrams.

| Case | PAM4 decision distributions | Residual timing | Frequency tracking |
|---|---|---|---|
| Nominal | [Clusters](nominal_pam4_clusters.png) | [Timing](nominal_residual_timing.png) | [Frequency](nominal_frequency_tracking.png) |
| Reflection | [Clusters](reflection_pam4_clusters.png) | [Timing](reflection_residual_timing.png) | [Frequency](reflection_frequency_tracking.png) |
| Deep notch | [Clusters](deep_notch_pam4_clusters.png) | [Timing](deep_notch_residual_timing.png) | [Frequency](deep_notch_frequency_tracking.png) |
| Crosstalk | [Clusters](crosstalk_pam4_clusters.png) | [Timing](crosstalk_residual_timing.png) | [Frequency](crosstalk_frequency_tracking.png) |
| Combined | [Clusters](combined_pam4_clusters.png) | [Timing](combined_residual_timing.png) | [Frequency](combined_frequency_tracking.png) |

## Summary and reference figures

- [Configured Notch Response](configured_notch_response.png)
- [Corner Dfe Taps](corner_dfe_taps.png)
- [Corner Dfe Workload](corner_dfe_workload.png)
- [Corner Fec Workload](corner_fec_workload.png)
- [Corner Ffe Penalty](corner_ffe_penalty.png)
- [Corner Pre Fec Errors](corner_pre_fec_errors.png)
- [Corner Three Eye Q](corner_three_eye_q.png)
- [Corner Vertical Q](corner_vertical_q.png)
- [Historical Nominal Ablation](historical_nominal_ablation.png)
- [Nominal Channel Response](nominal_channel_response.png)
- [Original Signoff Matrix](original_signoff_matrix.png)

Historical ablation is reconstructed from the original notebook; the original sign-off matrix is a source image. The remaining summary charts are computed from the prior final-source rerun logs/CSV, except the configured notch curve, which is analytic.
