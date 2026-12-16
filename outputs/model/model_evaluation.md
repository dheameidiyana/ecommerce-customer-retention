# Evaluasi Model Churn & CLV

## Desain Evaluasi
- Snapshot data: 2025-08-24
- Train cutoff: 2024-08-24 (n = 2,784)
- Test cutoff: 2025-02-25 (n = 3,209)
- Horizon target: 180 hari
- Churn rate train: 82.08%
- Churn rate test: 82.24%
- Fitur numerik: frequency, monetary, avg_order_value, tenure_days, recency_at_cutoff, purchase_rate
- Anti-leakage: fitur dihitung sampai cutoff; target dari periode setelah cutoff.

## Churn
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (semua churn) | 0.8224 | 0.8224 | 1.0000 | 0.9025 | 0.5000 | 0.1776 |
| XGBoost churn | 0.6887 | 0.8257 | 0.7878 | 0.8063 | 0.4978 | 0.2066 |

Confusion matrix (threshold 0.5): TP 2,079, FP 439, FN 560, TN 131.
Jumlah churn: aktual 2,639; prediksi model 2,518; baseline 3,209.

## CLV
| Model | MAE | RMSE | WAPE | R2 |
|---|---:|---:|---:|---:|
| Baseline (mean) | 248.09 | 563.17 | 166.8% | 0.0000 |
| XGBoost 2-stage CLV | 203.26 | 571.93 | 136.7% | -0.0314 |

- Total actual: 477,164; prediksi model: 262,636; baseline mean: 476,626.
- Actual mean: 148.70; predicted mean: 81.84.
- Actual median: 0.00; porsi actual = 0: 82.24%.
- AUC skor CLV untuk active vs inactive: 0.4851.
- Decile 1: prediksi 16.14 vs aktual 144.14.
- Decile tengah: prediksi 56.20 vs aktual 106.81.
- Decile 10: prediksi 244.36 vs aktual 139.15.

## Kesimpulan
- Model churn tidak lebih baik dari baseline: F1 0.8063 vs 0.9025; ROC-AUC 0.4978; Brier 0.2066 vs 0.1776.
- Model CLV: MAE/WAPE lebih baik dari baseline mean, tetapi RMSE/R2 lebih buruk; model under-predict pelanggan bernilai tinggi.
- Dataset simulasi tidak memiliki sinyal prediktif yang cukup; skor model tidak dipakai untuk targeting.
- Keputusan bisnis menggunakan RFM dan CLV historis (monetary).
- Ini prediksi cross-sectional satu horizon 180 hari, bukan forecast time-series.
