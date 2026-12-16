# Outline Presentasi Proyek 2 — Business Intelligence 2026

Topik: Customer Retention Analytics — RFM, Churn, dan CLV
Durasi: 10 menit · Dashboard: Streamlit · Dataset: simulasi `ecommerce_dataset_10000.csv`

## 1. Judul & Identitas
- Judul: Customer Retention Analytics: RFM, Churn, dan CLV
- Topik Proyek 2: Customer Lifetime Value (CLV), dengan RFM sebagai segmentasi dan churn sebagai lensa retensi
- Nama anggota, NIM, kelas

## 2. Latar Belakang & Tujuan
- Bisnis e-commerce perlu memahami pelanggan bernilai tinggi dan risiko churn.
- Tujuan:
  - Menyegmentasi pelanggan dengan RFM.
  - Mengukur churn dan nilai pelanggan (CLV).
  - Membangun dashboard interaktif untuk mendukung keputusan retensi.
- Pertanyaan bisnis: siapa yang bernilai, siapa yang berisiko, dan tindakan apa yang perlu diambil?

## 3. Dataset & Sumber Data
- Sumber: `ecommerce_dataset_10000.csv` — data simulasi/sintetis.
- Ukuran: 10.000 baris × 20 kolom.
- Periode: 25 Agustus 2022 – 24 Agustus 2025; snapshot 24 Agustus 2025.
- Variabel utama: `customer_id`, `order_id`, `order_date`, `quantity`, `unit_price`, `order_status`, `category`, `country`, `rating`.
- Setelah cleaning: 6.068 order valid, 3.532 pelanggan, total revenue 4.557.268.
- Jelaskan bahwa data sintetis digunakan untuk simulasi, bukan data riil perusahaan.

## 4. Data Cleaning & Preprocessing
- Exclude order dengan status `Cancelled` dan `Returned` → 6.068 order valid.
- Revenue dihitung dari `quantity × unit_price` (dataset mentah tidak punya kolom revenue).
- `signup_date` diabaikan karena anomali; tenure dihitung dari order pertama.
- `review_text` dibuang karena tidak konsisten dengan rating.
- Membentuk star schema: `fact_orders`, `dim_customer`, `dim_product`, `dim_date`.
- Fitur RFM: recency, frequency, monetary, skor R/F/M, segmen RFM.

## 5. Metode Analisis atau Algoritma
- **RFM:** skoring 1–5 untuk recency, frequency, monetary; segmentasi aturan.
- **Churn deskriptif:** pelanggan dianggap churn jika `recency > 180 hari`.
- **Model churn:** XGBoost dengan desain cutoff + horizon 180 hari.
  - Train cutoff 2024-08-24; test cutoff 2025-02-25.
  - Fitur: frequency, monetary, avg order value, tenure, recency at cutoff, purchase rate, gender, age group, country, dominant category.
  - Anti-leakage: fitur dihitung sampai cutoff; target dari 180 hari setelah cutoff.
- **Model CLV:** 2-stage XGBoost: classifier active × regressor amount.
- **CLV historis:** `monetary` aktual; dipakai sebagai acuan keputusan.
- Baseline: semua pelanggan dianggap churn (churn) dan rata-rata train (CLV).

## 6. Hasil Analisis & Model
- **Lapis 1 — distribusi skor model:** histogram `churn_probability` dan `clv_predicted`; bukan ukuran akurasi.
- **Lapis 2 — actual vs predicted:** churn (confusion, kalibrasi, ROC/PR, bar actual vs prediksi, Brier); CLV (scatter, decile, total bar, error histogram, MAE/RMSE/WAPE/R²).
- **Business overview:** revenue 4.557.268 dari 6.068 order dan 3.532 pelanggan; AOV 751; repeat rate 48,1%; churn rate 74,52%.
- **RFM:** Champions 600 pelanggan; Hibernating 1.091; At Risk 321; Lost 184.
- **CLV historis (tercile monetary):** High 1.177 pelanggan (33,3%), Medium 1.173, Low 1.182; High CLV mulai ≥ 1.176.
- **Churn model vs baseline:**
  - AUC 0,4978; F1 0,8063; precision 0,8257; recall 0,7878; Brier 0,2066.
  - Baseline semua-churn: F1 0,9025; accuracy 0,8224; Brier 0,1776.
  - Confusion matrix: TP 2.079, FP 439, FN 560, TN 131.
  - Prediksi churn 2.518 vs aktual 2.639; baseline 3.209.
- **CLV model vs baseline:**
  - MAE 203,26; RMSE 571,93; WAPE 136,7%; R² -0,0314.
  - Baseline mean: MAE 248,09; RMSE 563,17; WAPE 166,8%; R² 0,0000.
  - Total actual 477.164 vs prediksi 262.636 vs baseline 476.626.
  - Actual mean 148,70 vs predicted mean 81,84; 82,24% actual = 0.
  - Decile 1: prediksi 16 vs aktual 144; decile 10: prediksi 244 vs aktual 139.
- **Aktual vs model:** model CLV lebih baik di MAE/WAPE, tetapi lebih buruk di RMSE/R² dan tidak bisa ranking pelanggan bernilai tinggi; model churn kalah dari baseline.
- **Dashboard:** tunjukkan halaman Business Overview, RFM, Churn, CLV, Evaluasi Model, Pelanggan. Halaman utama hanya data aktual/RFM/CLV historis; semua output model di halaman Evaluasi Model.

## 7. Insight
- Champions dan pelanggan High CLV historis menjadi prioritas retensi.
- Churn tinggi (74,52%) dan At Risk/Hibernating menyimpan nilai historis besar.
- Model churn/CLV belum layak untuk targeting: AUC ≈ 0,5; F1 churn di bawah baseline; R² CLV negatif.
- CLV: MAE/WAPE lebih baik dari baseline, tetapi RMSE/R² lebih buruk; model under-predict pelanggan bernilai tinggi.
- Penyebab: dataset simulasi tidak memiliki sinyal prediktif yang cukup (korelasi fitur vs target mendekati 0).
- Skor model dihitung pada cutoff 25 Februari 2025 dan tidak berubah mengikuti filter dashboard.

## 8. Rekomendasi
- Gunakan RFM dan CLV historis (monetary) untuk prioritas retensi dan alokasi anggaran.
- Retensi/upsell Champions dan pelanggan High CLV historis.
- Win-back bertahap untuk At Risk/Hibernating; onboarding untuk New Customers.
- Untuk pengembangan model: gunakan data transaksi nyata yang lebih kaya, fitur perilaku, dan evaluasi berkala.
- Jangan menjadikan skor model sebagai dasar keputusan sampai performa membaik.

## 9. Limitasi
- Dataset sintetis/acak; tidak merepresentasikan perilaku pelanggan riil.
- Model churn/CLV belum memiliki daya pisah; threshold dan kalibrasi belum layak.
- Filter dashboard tidak menghitung ulang skor model; skor bersifat snapshot cutoff.
- Segmen CLV historis memakai tercile monetary, bukan nilai prediksi.
- Hanya satu horizon prediksi 180 hari; ini bukan forecast time-series bulanan.

## 10. Kesimpulan
- Proyek menghasilkan dashboard 2 halaman utama (Business Overview dan Analytics & Insights) dengan 6 halaman navigasi.
- Analisis RFM, churn, dan CLV historis menghasilkan insight yang dapat ditindaklanjuti.
- Evaluasi model dilakukan secara jujur di halaman **Evaluasi Model**: distribusi skor, actual vs predicted, metrik vs baseline, dan limitasi; model belum layak dipakai sehingga keputusan tetap berbasis RFM/CLV historis.
- Dashboard interaktif, dataset, kode, dan dokumentasi tersedia untuk direplikasi.

## 11. Referensi
- Dataset: `ecommerce_dataset_10000.csv` (data simulasi proyek).
- Projek: `analysis/01_eda_preprocessing.ipynb`, `analysis/02_model_evaluation.py`.
- Dashboard: Streamlit, pandas, numpy, Plotly.
- Model: XGBoost (Chen & Guestrin, 2016); scikit-learn untuk preprocessing/metrik pada notebook.
- Referensi tambahan: dokumentasi Streamlit, pandas, Plotly, XGBoost.

## Catatan Presentasi
- Demo dashboard live, bukan screenshot.
- Tunjukkan halaman **Evaluasi Model** untuk menjelaskan distribusi skor, actual vs predicted, metrik vs baseline, dan limitasi.
- Jangan mengklaim model memiliki akurasi tinggi; tekankan transparansi metode dan keputusan berbasis data aktual.
- Sebutkan bahwa dataset adalah simulasi dan sumber referensi.
