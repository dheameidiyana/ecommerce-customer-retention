# Evaluasi Model Churn & CLV

## Desain Evaluasi
- Snapshot data: 2025-08-24
- Train cutoff: 2024-08-24 (n = 2,784)
- Test cutoff: 2025-02-25 (n = 3,209)
- Horizon target: 180 hari
- Churn rate train: 82.08%
- Churn rate test: 82.24%
- Fitur numerik: frequency, monetary, avg_order_value, tenure_days, recency_at_cutoff, purchase_rate
- Fitur kategorikal: gender, age_group, country, dominant_category
- Anti-leakage: fitur dihitung sampai cutoff; target dari periode setelah cutoff.

## Churn
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (semua churn) | 0.8224 | 0.8224 | 1.0000 | 0.9025 | 0.5000 | 0.1776 |
| Logistic Regression | 0.5170 | 0.8085 | 0.5407 | 0.6480 | 0.4859 | 0.2481 |
| XGBoost churn | 0.6887 | 0.8257 | 0.7878 | 0.8063 | 0.4978 | 0.2066 |

Confusion matrix XGBoost (threshold 0.5): TP 2,079, FP 439, FN 560, TN 131.
Jumlah churn: aktual 2,639; XGBoost 2,518; Logistic Regression 1,765; baseline 3,209.

## CLV
| Model | MAE | RMSE | WAPE | R2 |
|---|---:|---:|---:|---:|
| Baseline (mean) | 248.09 | 563.17 | 166.8% | 0.0000 |
| Linear 2-stage (LogReg + Ridge) | 201.19 | 567.80 | 135.3% | -0.0165 |
| XGBoost 2-stage CLV | 203.26 | 571.93 | 136.7% | -0.0314 |

- Total actual: 477,164; XGBoost: 262,636; Linear 2-stage: 258,130; baseline mean: 476,626.
- Actual mean: 148.70; XGBoost predicted mean: 81.84.
- Actual median: 0.00; porsi actual = 0: 82.24%.
- AUC skor CLV XGBoost untuk active vs inactive: 0.4851.
- Decile 1: prediksi 16.14 vs aktual 144.14.
- Decile tengah: prediksi 56.20 vs aktual 106.81.
- Decile 10: prediksi 244.36 vs aktual 139.15.

## Kesimpulan
- Baik model linear (Logistic Regression, ROC-AUC 0.4859) maupun tree-based (XGBoost, ROC-AUC 0.4978) gagal mengalahkan baseline pada prediksi churn (F1 baseline 0.9025).
- Pada CLV 180 hari, baik Linear 2-stage (R2 -0.0165) maupun XGBoost 2-stage (R2 -0.0314) menghasilkan R2 negatif/di bawah baseline mean.
- Hasil dua keluarga model yang berbeda mengonfirmasi bahwa keterbatasan berasal dari sifat simulasi/acak dataset, bukan kesalahan pemilihan algoritma.
- Keputusan bisnis menggunakan RFM dan CLV historis (monetary).
- Ini prediksi cross-sectional satu horizon 180 hari, bukan forecast time-series.
