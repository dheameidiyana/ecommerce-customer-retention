# Power BI Project — EcommerceAnalytics

Buka `EcommerceAnalytics.pbip` di Power BI Desktop, lalu **Refresh**.

- Panduan lengkap: lihat `dashboard_spec.md`.
- Measure siap tempel: `DAX_measures.dax`.
- Data berasal dari `../data/processed/` melalui parameter `CsvFolder`
  (saat ini diarahkan ke `D:\SEMESTER 5\Intelijen Bisnis\Project\Dashboard\data\processed`).
- Custom theme `EcommercePalette` ada di `EcommerceAnalytics.Report/StaticResources/RegisteredResources/`.
- Setiap halaman analitik punya kotak **Temuan & Rekomendasi**.
- Setelah rapi: **File → Save As → .pbix**.

## Halaman
1. Executive Overview
2. RFM
3. Churn
4. CLV
5. Customer Detail (+ drill-through, lihat build guide bagian 7)

## Jika model gagal refresh
Ubah parameter `CsvFolder` ke path absolut folder `data/processed` di mesin Anda
(Power Query → Manage Parameters), lalu Refresh.
