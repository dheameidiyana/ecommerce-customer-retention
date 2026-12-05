# Ringkasan EDA & Preprocessing

## Dataset
- Baris mentah: 10,000
- Order valid (exclude Cancelled & Returned): 6,068
- Customer unik: 3,532
- Total revenue: 4,557,268
- Rentang: 2022-08-25 s/d 2025-08-24
- Snapshot: 2025-08-24

## Kualitas Data
- Missing value: 0
- Duplikat order_id: 0
- Order sebelum signup_date: 3,103
- Review sebelum order_date: 4,960
- review_text dibuang (tidak reliabel vs rating)

## RFM
- Segmen: Hibernating, Champions, Loyal Customers, New Customers, At Risk, Potential Loyalist, Lost, Need Attention
- Segmen terbesar: Hibernating

## Churn
- Definisi label: recency > 180 hari
- Churn rate deskriptif: 74.52%
- Model churn AUC: 0.498
- Model churn F1: 0.806

## CLV
- Horizon target: 180 hari
- Active classifier AUC: 0.487
- Model RMSE: 571.93
- Baseline RMSE: 563.17
- Model R2: -0.031
- Rata-rata CLV prediksi: 82

## Catatan Penting
- Dataset ini bersifat sintetis/acak: perilaku antar-customer hampir tidak
  memiliki sinyal prediktif (korelasi fitur vs target ~0). Akibatnya model
  churn/CLV tidak lebih baik dari baseline.
- Metrik **CLV historis** (monetary) tetap valid dan menjadi acuan utama
  dashboard; CLV prediktif disajikan sebagai benchmark.
- `signup_date` diabaikan; tenure dihitung dari order pertama.
- `review_text` dibuang karena tidak konsisten dengan rating.

## File Output
- data/processed/orders_clean.csv
- data/processed/customer_features.csv
- data/processed/fact_orders.csv
- data/processed/dim_customer.csv
- data/processed/dim_product.csv
- data/processed/dim_date.csv
- outputs/figures/*.png
