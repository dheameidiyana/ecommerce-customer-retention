# Ecommerce Analytics - RFM, Churn, CLV + Power BI

Proyek analisis dataset `ecommerce_dataset_10000.csv` untuk tiga tujuan:
segmentasi **RFM**, **Customer Churn**, dan **Customer Lifetime Value (CLV)**,
lengkap dengan dashboard **Power BI** (5 halaman) dan **Streamlit** (6 halaman).

## Struktur

```text
.
- ecommerce_dataset_10000.csv          # data mentah
- analysis/
  - 01_eda_preprocessing.ipynb         # notebook EDA + preprocessing + modeling
  - 02_model_evaluation.py             # ekspor artefak evaluasi model (pandas/numpy)
  - _build_notebook.py                 # generator notebook (opsional)
  - _build_pbip.py / _validate_pbip.py
- data/processed/                      # star schema siap Power BI & Streamlit
  - orders_clean.csv
  - customer_features.csv
  - fact_orders.csv
  - dim_customer.csv
  - dim_product.csv
  - dim_date.csv
- outputs/
  - figures/                           # grafik EDA
  - reports/eda_summary.md             # ringkasan hasil
  - model/                             # artefak evaluasi model untuk dashboard
- docs/
  - PPT_OUTLINE.md                     # outline presentasi 11 bagian
- streamlit/                           # dashboard Streamlit
  - app.py                             # shell + 6 halaman via sidebar nav + filter
  - data.py                            # loader, filter, artefak model
  - theme.py                           # design system Forest Workspace
  - requirements.txt
- .streamlit/config.toml               # tema Streamlit
- .venv/                               # environment Python 3.13
- powerbi/
  - EcommerceAnalytics.pbip            # buka di Power BI Desktop
  - EcommerceAnalytics.SemanticModel/
  - EcommerceAnalytics.Report/
  - DAX_measures.dax
  - dashboard_spec.md                  # build guide lengkap
  - README.md
```

## Palet Warna

**Power BI** memakai palet proyek awal: `#191B50` Deep Navy, `#3159F5` Royal
Blue, `#F45A00` Vibrant Orange, `#F7B936` Golden Yellow, `#FFF9F3` Warm Cream,
dan `#FFFFFF` White. Palet ini terdaftar sebagai tema kustom `EcommercePalette`.

**Streamlit** memakai **Forest Workspace - Palette V1**:

- Forest Canvas `#24482F`, Forest Deep `#1B3025`
- Lime Accent `#C9EA8D`, Cream Panel `#E9E6DC`
- Ink `#111A15`, Muted `#6F7A71`, Line `#D0D7CA`
- Success `#3C7A54`, Warning `#D9772F`, Danger `#B42318`, Info `#4E6B57`
- Chart 1-3: `#6F9A4E`, `#2F5D45`, `#7A9A5A`
- Tint: `#E7F6DF` (success), `#F8EDDA` (warning), `#F7E3E1` (danger)
- Segmen: Champions `#3C7A54`, Loyal `#2F5D45`, Potential `#7A9A5A`,
  New `#4E6B57`, At Risk `#D9772F`, Hibernating `#6F7A71`

Token dan CSS ada di `streamlit/theme.py`; warna dasar Streamlit ada di
`.streamlit/config.toml`.

## Menjalankan Notebook

```powershell
python -m jupyter nbconvert --to notebook --execute --inplace `
  --ExecutePreprocessor.timeout=900 analysis/01_eda_preprocessing.ipynb
```

Atau buka `analysis/01_eda_preprocessing.ipynb` di Jupyter dan **Run All**.

## Dashboard Power BI

1. Buka `powerbi/EcommerceAnalytics.pbip` di Power BI Desktop.
2. **Refresh** data (membaca CSV dari parameter `CsvFolder` yang sudah diarahkan
   ke `data/processed` di mesin ini).
3. Ikuti `powerbi/dashboard_spec.md` untuk detail visual & drill-through.
4. **Save As** `.pbix` bila perlu.

5 halaman: Executive Overview, RFM, Churn, CLV, Customer Detail. Setiap halaman
analitik memiliki kotak **Temuan & Rekomendasi**, dan tema `EcommercePalette`
sudah terdaftar di `report.json`.

## Dashboard Streamlit

Tampilan Streamlit memakai arah editorial dashboard retensi dengan palet
Forest Workspace:

- Frame luar forest gelap + panel utama cream rounded; sidebar berisi
  **Halaman 1 — Business Overview** dan **Halaman 2 — Analytics & Insights**
  dengan navigasi Ringkasan / Segmentasi / Churn / CLV / Evaluasi Model / Pelanggan.
- Judul editorial per halaman + ring gauge (repeat rate, churn, Champions,
  High CLV historis); KPI strip 4 metrik dengan garis pemisah.
- Filter pill segmen + toolbar filter lanjutan (tanggal, negara, kategori).
- **Dark feature card** untuk tren/segmentasi/churn/Pareto, **white risk card**,
  **lime recommendation card**, dan tabel prioritas win-back.
- Visual halaman utama: tren revenue, heatmap **Recency x Frequency**, donut
  status churn, churn rate per negara, donut komposisi CLV historis, dan Pareto.
  Halaman utama hanya memakai data aktual, RFM, churn deskriptif, dan CLV historis.
- Halaman **Evaluasi Model** memusatkan seluruh output model:
  - **Distribusi Skor Model:** histogram probabilitas churn dan CLV prediksi.
  - **Churn — Actual vs Predicted:** confusion matrix, kalibrasi, ROC/PR, bar jumlah churn
    aktual vs prediksi, Brier score, tabel model vs baseline, contoh pelanggan.
  - **CLV — Actual vs Predicted:** scatter actual vs predicted, decile actual vs predicted,
    total actual vs prediksi, histogram error, MAE/RMSE/WAPE/R², contoh pelanggan.
  - Kesimpulan: satu horizon 180 hari, bukan forecast time-series; model belum
    layak untuk targeting.
- Font **Manrope + Sora**, bukan Inter; halaman model dipisah dari halaman
  analitik aktual agar tidak mencampur skor model dengan keputusan.
- Tabel pelanggan lengkap tetap interaktif (`st.dataframe`) dengan pencarian ID.
- Data dibaca dari `data/processed/*.csv`; artefak evaluasi dari `outputs/model/`.

```powershell
# sekali saja: environment + dependensi
& "C:\Program Files\Python313\python.exe" -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r streamlit\requirements.txt

# jalankan
& ".\.venv\Scripts\streamlit.exe" run streamlit\app.py
```

Buka `http://localhost:8501`. Hentikan dengan `Ctrl+C`.

### Menjalankan evaluasi model

```powershell
& ".\.venv\Scripts\python.exe" "analysis\02_model_evaluation.py"
```

Script ini hanya memakai pandas/numpy dan membaca skor existing dari
`data/processed/dim_customer.csv`. Artefak ditulis ke `outputs/model/`.

## Halaman Dashboard Streamlit

| Grup | Halaman | Isi |
|---|---|---|
| Halaman 1 — Business Overview | Ringkasan | KPI, tren, kategori/negara, prioritas win-back, sumber & metodologi |
| Halaman 2 — Analytics & Insights | Segmentasi RFM | Segmen, heatmap R×F, karakter & strategi |
| Halaman 2 — Analytics & Insights | Churn & Retensi | Churn aktual, churn per segmen/negara, faktor terkait, top 25 churn bernilai historis |
| Halaman 2 — Analytics & Insights | Customer Value | CLV historis (tercile), Pareto, top 25 CLV historis |
| Halaman 2 — Analytics & Insights | Evaluasi Model | Distribusi skor model, actual vs predicted churn & CLV, metrik vs baseline, contoh pelanggan, limitasi |
| Halaman 2 — Analytics & Insights | Pelanggan | Profil, riwayat transaksi, tabel detail |

## Keputusan Analisis

- Transaksi valid: **exclude** status `Cancelled` dan `Returned` -> 6.068 order.
- Churn: label deskriptif `recency > 180 hari`; model churn hanya dievaluasi di
  halaman Evaluasi Model dan tidak dipakai untuk keputusan.
- CLV: historis (`monetary`, tercile Low/Medium/High) dipakai di halaman utama;
  model prediktif dua tahap (P(active) x expected amount) hanya dievaluasi di
  halaman Evaluasi Model.
- `clv_hist_segment` adalah segmen CLV historis untuk dashboard;
  `clv_segment` dan `clv_predicted` adalah keluaran model dan tidak ditampilkan
  di halaman analitik utama; evaluasinya ada di halaman Evaluasi Model.
- `signup_date` diabaikan (banyak anomali); tenure dari order pertama.
- `review_text` dibuang (tidak konsisten dengan rating).
- Skor model dihitung sekali pada cutoff 25 Februari 2025 (horizon 180 hari)
  dan tidak dihitung ulang saat filter dashboard berubah.

## Catatan

Dataset bersifat sintetis/acak sehingga model prediktif memiliki daya pisah
sangat rendah. Churn: AUC 0,498; F1 0,806 di bawah baseline 0,903; Brier 0,207
di bawah baseline 0,178. CLV: MAE/WAPE lebih baik dari baseline, tetapi RMSE
571,93 > 563,17 dan R² -0,031 < 0. Hasil model dilaporkan apa adanya di halaman
**Evaluasi Model** dan `outputs/model/model_evaluation.md`. Detail EDA di
`outputs/reports/eda_summary.md`; outline presentasi di `docs/PPT_OUTLINE.md`.

## Deploy Streamlit Community Cloud

- Repository: branch `main`; main file `streamlit/app.py`.
- Requirements: `streamlit/requirements.txt`.
- Pastikan `data/processed/` dan `outputs/model/` ikut ter-commit.
- Tidak ada secret yang dibutuhkan.
