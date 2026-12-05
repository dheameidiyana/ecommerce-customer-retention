# Build Guide — Dashboard Ecommerce Analytics (Power BI)

Panduan ini menjelaskan cara membuka proyek **PBIP** dan membangun/menyesuaikan
dashboard 5 halaman. Semua data sudah dibersihkan dan dibentuk menjadi
**star schema**.

---

## 1. File & Folder

```
powerbi/
├── EcommerceAnalytics.pbip                 # entry point (buka ini di Power BI Desktop)
├── EcommerceAnalytics.SemanticModel/       # model TMDL: tabel, relasi, measure
├── EcommerceAnalytics.Report/              # definisi report PBIR (5 halaman + visual)
│   └── StaticResources/RegisteredResources/
│       └── EcommercePalette.json           # tema kustom (palet proyek)
├── DAX_measures.dax                        # daftar measure siap tempel
├── dashboard_spec.md                       # dokumen ini
└── README.md
data/processed/
├── fact_orders.csv      (6.068 baris)
├── dim_customer.csv     (3.532 baris)
├── dim_product.csv      (15 baris)
└── dim_date.csv         (1.096 baris)
```

Tema kustom `EcommercePalette` sudah terdaftar di `report.json`
(`themeCollection.customTheme` + `resourcePackages`). Warnanya:
`#191B50` navy, `#3159F5` royal blue, `#F45A00` orange, `#F7B936` gold,
`#FFF9F3` cream, `#FFFFFF` white.

## 2. Cara Membuka

1. Buka **Power BI Desktop** (versi terbaru).
2. **File → Open** → pilih `powerbi/EcommerceAnalytics.pbip`.
3. Jika muncul peringatan, pilih **Open / Enable**.
4. Saat diminta refresh, klik **Refresh**. Model akan membaca CSV dari parameter
   `CsvFolder`.
5. Cek **Model view**: pastikan 4 tabel dan 3 relasi terbentuk.
6. **File → Save As → Power BI file (*.pbix)** untuk menghasilkan `.pbix`.

> PBIP adalah format proyek berbasis teks. `.pbix` final dibuat dengan
> *Save As* dari Power BI Desktop.

## 3. Menyesuaikan Lokasi Data

Model memakai parameter `CsvFolder` (lihat Model view → Edit parameters atau
Power Query → Manage Parameters). Nilainya saat ini:

```
D:\SEMESTER 5\Intelijen Bisnis\Project\Dashboard\data\processed
```

Jika folder dipindah, ubah `CsvFolder` ke lokasi baru lalu **Refresh**.
Alternatif: **Transform Data**, edit query `CsvFolder`, lalu **Close & Apply**.

## 4. Model Bintang (Star Schema)

| Tabel | Tipe | Kunci | Keterangan |
|---|---|---|---|
| `fact_orders` | Fakta | order_id | 1 baris = 1 order valid |
| `dim_customer` | Dimensi | customer_id | RFM, churn, CLV per customer |
| `dim_product` | Dimensi | product_id | 15 produk, kategori, harga |
| `dim_date` | Dimensi | date | Kalender harian |

**Relasi (semua many-to-one, arah tunggal dimensi → fakta):**

- `fact_orders[customer_id]` → `dim_customer[customer_id]`
- `fact_orders[product_id]` → `dim_product[product_id]`
- `fact_orders[order_date]` → `dim_date[date]`

> Jangan mengarahkan filter dua arah kecuali perlu; model sudah cukup.

## 5. Measure (DAX)

Measure sudah tertanam di `fact_orders`. Daftar lengkap ada di
`DAX_measures.dax`. Ringkasan:

| Measure | Formula inti |
|---|---|
| Total Revenue | `SUM(fact_orders[revenue])` |
| Total Orders | `DISTINCTCOUNT(fact_orders[order_id])` |
| Total Customers | `DISTINCTCOUNT(fact_orders[customer_id])` |
| Avg Order Value | `DIVIDE([Total Revenue],[Total Orders])` |
| Churned Customers | `CALCULATE(COUNTROWS(dim_customer), dim_customer[churn]=1)` |
| Churn Rate | `DIVIDE([Churned Customers], COUNTROWS(dim_customer))` |
| Repeat Rate | `DIVIDE([Repeat Customers], COUNTROWS(dim_customer))` |
| Avg Historical CLV | `AVERAGE(dim_customer[monetary])` |
| Avg Predicted CLV | `AVERAGE(dim_customer[clv_predicted])` |

## 6. Halaman Dashboard

Setiap halaman analitik (Executive, RFM, Churn, CLV) memiliki text box
**Temuan & Rekomendasi** di bagian bawah yang menjawab pertanyaan bisnis dan
memberi tindakan konkret. Halaman Customer Detail memiliki catatan metodologi.

### Halaman 1 — Executive Overview
- **KPI cards:** Total Revenue, Total Orders, Total Customers, Avg Order Value.
- **Line chart:** `dim_date[year_month]` vs `[Total Revenue]` → tren bulanan.
- **Bar chart:** `dim_product[category]` vs `[Total Revenue]`.
- **Bar chart:** `dim_customer[country]` vs `[Total Revenue]`.
- **Bar chart:** `dim_customer[rfm_segment]` vs `[Total Revenue]`.
- **Slicer:** `dim_date[year]`.

### Halaman 2 — RFM
- **KPI cards:** Total Customers, Repeat Customers, Repeat Rate, Avg Recency Days.
- **Bar chart:** jumlah customer per `rfm_segment`.
- **Bar chart:** revenue per `rfm_segment`.
- **Table:** segmen, customers, revenue, avg recency, repeat rate.
- **Slicer:** `rfm_segment`.

### Halaman 3 — Churn
- **KPI cards:** Churned Customers, Active Customers, Churn Rate, Avg Recency Days.
- **Bar chart:** Churn Rate per `rfm_segment`.
- **Bar chart:** Churned Customers per `country`.
- **Table:** customer_id, segmen, recency, probabilitas churn, CLV historis.
- **Slicer:** `country`.

### Halaman 4 — CLV
- **KPI cards:** Avg Historical CLV, Avg Predicted CLV, Total Revenue, AOV.
- **Bar chart:** Avg Historical CLV per `rfm_segment`.
- **Bar chart:** jumlah customer per `clv_segment`.
- **Table:** customer_id, segmen, monetary, clv_predicted, churn_probability.
- **Slicer:** `clv_segment`.

### Halaman 5 — Customer Detail
- **KPI cards:** Total Customers, Total Revenue, Churn Rate, Avg Historical CLV.
- **Slicers:** `country`, `rfm_segment`.
- **Table detail:** customer_id, gender, age_group, country, rfm_segment,
  frequency, monetary, recency_days, churn, churn_probability, clv_predicted.

## 7. Drill-through ke Customer Detail

Halaman 5 adalah kandidat halaman drill-through:

1. Buka halaman **Customer Detail**.
2. Di panel **Visualizations**, buka **Drill through** (ikon panah).
3. Tarik `dim_customer[customer_id]` ke kotak **Add drill-through fields here**.
4. Aktifkan **Keep all filters** (opsional).
5. Di halaman RFM/Churn/CLV, klik kanan titik/baris customer → **Drill through →
   Customer Detail**.

## 8. Formatting Cepat
- Tema: **View → Themes**. Proyek memakai base theme CY24SU10 + custom theme
  `EcommercePalette` (navy/royal blue/orange/gold/cream). Jika tema tidak
  termuat, import `StaticResources/RegisteredResources/EcommercePalette.json`
  lewat **View → Themes → Browse for themes**.
- Format measure mata uang: `#,##0`; persen: `0.0%`.
- Aktifkan **Data labels** pada bar chart.
- Urutkan bar chart menurun berdasarkan measure (tombol sort).
- Gunakan **Slicer sync** (View → Sync slicers) untuk `country`/`rfm_segment`
  antar halaman.

## 9. Catatan Analitis Penting
- Dataset bersifat **sintetis/acak**: fitur customer hampir tidak punya sinyal
  prediktif. Model churn dan CLV prediktif **tidak lebih baik dari baseline**
  (lihat `outputs/reports/eda_summary.md`).
- Karena itu:
  - Metrik **CLV historis** (`monetary`) adalah acuan utama.
  - `clv_predicted` dan `churn_probability` ditampilkan sebagai **benchmark**,
    bukan keputusan final.
- `signup_date` diabaikan; tenure dihitung dari order pertama.
- `review_text` dibuang; `review_rating` tetap tersedia.
- Customer tanpa skor model (baru setelah cutoff) memiliki `clv_predicted`
  kosong; Power BI akan menampilkannya blank.

## 10. Jika PBIP Gagal Dibuka
Jika versi Power BI Desktop tidak kompatibel dengan struktur PBIR:
1. Buat file `.pbix` baru.
2. **Get Data → Text/CSV** untuk 4 CSV di `data/processed/`.
3. Buat relasi sesuai bagian 4.
4. Tempel measure dari `DAX_measures.dax`.
5. Susun visual sesuai bagian 6.

Data dan measure tetap bisa dipakai penuh.
