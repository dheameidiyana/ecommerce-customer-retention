# Ecommerce Analytics - RFM, Churn, CLV + Power BI

Proyek analisis dataset `ecommerce_dataset_10000.csv` untuk tiga tujuan:
segmentasi **RFM**, **Customer Churn**, dan **Customer Lifetime Value (CLV)**,
lengkap dengan dashboard **Power BI** (5 halaman) dan **Streamlit** (5 halaman).

## Struktur

```text
.
- ecommerce_dataset_10000.csv          # data mentah
- analysis/
  - 01_eda_preprocessing.ipynb         # notebook EDA + preprocessing + modeling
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
- streamlit/                           # dashboard Streamlit
  - app.py                             # shell + 5 halaman via top nav + filter
  - data.py                            # loader & filter data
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

- Frame luar forest gelap + panel utama cream rounded; top nav pill berisi
  brand, **Ringkasan / Segmentasi / Churn / CLV / Pelanggan**, dan snapshot data.
- Judul editorial per halaman + ring gauge (repeat rate, churn, Champions,
  High CLV); KPI strip 4 metrik dengan garis pemisah.
- Filter pill segmen + popover filter lanjutan (tanggal, negara, kategori).
- **Dark feature card** untuk tren/segmentasi/churn/Pareto, **white risk card**,
  **lime recommendation card**, dan tabel prioritas win-back.
- Visual: tren revenue, heatmap **Recency x Frequency**, donut status churn,
  histogram probabilitas, donut komposisi CLV, dan kurva Pareto.
- Font **Manrope + Sora**, bukan Inter; catatan benchmark model tetap ada.
- Tabel pelanggan lengkap tetap interaktif (`st.dataframe`) dengan pencarian ID.
- Data dibaca dari `data/processed/*.csv` di folder proyek ini.

```powershell
# sekali saja: environment + dependensi
& "C:\Program Files\Python313\python.exe" -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r streamlit\requirements.txt

# jalankan
& ".\.venv\Scripts\streamlit.exe" run streamlit\app.py
```

Buka `http://localhost:8501`. Hentikan dengan `Ctrl+C`.

## Keputusan Analisis

- Transaksi valid: **exclude** status `Cancelled` dan `Returned` -> 6.068 order.
- Churn: label `recency > 180 hari`; probabilitas churn dari model cutoff.
- CLV: historis (`monetary`) + prediktif dua tahap (P(active) x expected amount).
- `signup_date` diabaikan (banyak anomali); tenure dari order pertama.
- `review_text` dibuang (tidak konsisten dengan rating).

## Catatan

Dataset bersifat sintetis/acak sehingga model prediktif memiliki daya pisah
sangat rendah (AUC ~0.5). Hasil model dilaporkan apa adanya; CLV historis
menjadi acuan utama dashboard. Detail di `outputs/reports/eda_summary.md`.
