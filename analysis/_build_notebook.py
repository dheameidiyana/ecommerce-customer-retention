from pathlib import Path
import nbformat as nbf

cells = []


def md(src):
    cells.append(nbf.v4.new_markdown_cell(src.strip("\n")))


def code(src):
    cells.append(nbf.v4.new_code_cell(src.strip("\n")))


md("""
# EDA & Preprocessing — RFM, Customer Churn, CLV

Notebook ini melakukan eksplorasi data, pembersihan, feature engineering, dan
pemodelan untuk tiga tujuan:

1. **RFM** — segmentasi pelanggan berbasis Recency, Frequency, Monetary.
2. **Customer Churn** — label churn (recency > 180 hari) + probabilitas churn.
3. **Customer Lifetime Value (CLV)** — prediksi revenue 180 hari ke depan.

Dataset: `ecommerce_dataset_10000.csv` (10.000 order, 4.327 customer).
""")

code(r"""
import warnings
warnings.filterwarnings("ignore")

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score,
    roc_auc_score, f1_score, classification_report,
)
from xgboost import XGBRegressor, XGBClassifier

sns.set_theme(style="whitegrid")
pd.set_option("display.max_columns", 100)
pd.set_option("display.width", 160)

ROOT = Path.cwd()
if ROOT.name == "analysis":
    ROOT = ROOT.parent

RAW = ROOT / "ecommerce_dataset_10000.csv"
PROC = ROOT / "data" / "processed"
FIG = ROOT / "outputs" / "figures"
REP = ROOT / "outputs" / "reports"
for p in (PROC, FIG, REP):
    p.mkdir(parents=True, exist_ok=True)

CHURN_DAYS = 180
HORIZON_DAYS = 180
print("ROOT :", ROOT)
print("RAW  :", RAW, RAW.exists())
""")

md("## 1. Load Data")

code(r"""
df = pd.read_csv(RAW)
for c in ["customer_id", "product_id", "order_id", "review_id"]:
    df[c] = df[c].astype("string")

for c in ["signup_date", "order_date", "review_date"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")

print("Shape:", df.shape)
print("\nTipe kolom:")
print(df.dtypes)
df.head()
""")

md("## 2. Kualitas Data (Missing, Duplikat, Anomali)")

code(r"""
print("Missing value per kolom:")
print(df.isna().sum())

print("\nDuplikat order_id:", df["order_id"].duplicated().sum())
print("Duplikat baris penuh:", df.duplicated().sum())

n_before_signup = (df["order_date"] < df["signup_date"]).sum()
n_review_before_order = (df["review_date"] < df["order_date"]).sum()
print("\nOrder sebelum signup_date :", n_before_signup)
print("Review sebelum order_date :", n_review_before_order)

# konsistensi review_text vs rating
xtab = pd.crosstab(df["rating"], df["review_text"])
xtab
""")

code(r"""
# anomali signup per rentang waktu
anom = df.loc[df["order_date"] < df["signup_date"], ["order_date", "signup_date"]].copy()
anom["selisih_hari"] = (anom["signup_date"] - anom["order_date"]).dt.days
print("Statistik selisih (signup - order) saat order mendahului signup:")
print(anom["selisih_hari"].describe())
print("\nContoh baris anomali:")
anom.head()
""")

md("""
**Temuan kualitas data**

- Tidak ada missing value dan tidak ada duplikat.
- `signup_date` tidak dapat dipercaya: ribuan order terjadi sebelum tanggal signup.
- `review_date` sering mendahului `order_date`.
- `review_text` tidak berkorelasi dengan `rating` (acak) sehingga akan dibuang.
""")

md("## 3. EDA Univariat")

code(r"""
fig, axes = plt.subplots(1, 3, figsize=(18, 4))
for ax, col in zip(axes, ["order_status", "payment_method", "category"]):
    counts = df[col].value_counts()
    sns.barplot(x=counts.values, y=counts.index, ax=ax, palette="viridis")
    ax.set_title(f"Distribusi {col}")
    ax.set_xlabel("Jumlah order")
    ax.set_ylabel("")
plt.tight_layout()
plt.savefig(FIG / "univariate_categorical.png", dpi=120, bbox_inches="tight")
plt.show()

fig, axes = plt.subplots(1, 3, figsize=(18, 4))
for ax, col in zip(axes, ["gender", "age_group", "country"]):
    counts = df[col].value_counts().head(10)
    sns.barplot(x=counts.values, y=counts.index, ax=ax, palette="mako")
    ax.set_title(f"Distribusi {col}")
    ax.set_xlabel("Jumlah order")
    ax.set_ylabel("")
plt.tight_layout()
plt.savefig(FIG / "univariate_demography.png", dpi=120, bbox_inches="tight")
plt.show()
""")

code(r"""
df["revenue"] = df["quantity"] * df["unit_price"]

fig, axes = plt.subplots(1, 3, figsize=(18, 4))
sns.countplot(data=df, x="quantity", ax=axes[0], palette="crest")
axes[0].set_title("Distribusi Quantity")

sns.histplot(df["revenue"], bins=50, ax=axes[1], color="#2a9d8f")
axes[1].set_title("Distribusi Revenue per Order")
axes[1].set_xlabel("Revenue")

sns.boxplot(data=df, x="category", y="revenue", ax=axes[2], palette="Set2")
axes[2].set_title("Revenue per Kategori")
axes[2].tick_params(axis="x", rotation=30)
plt.tight_layout()
plt.savefig(FIG / "univariate_numeric.png", dpi=120, bbox_inches="tight")
plt.show()

print(df["revenue"].describe())
print("\nSkewness revenue:", round(df["revenue"].skew(), 3))
""")

md("## 4. EDA Temporal")

code(r"""
df["order_month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
monthly = df.groupby("order_month").agg(
    orders=("order_id", "nunique"),
    revenue=("revenue", "sum"),
).reset_index()

fig, axes = plt.subplots(2, 1, figsize=(15, 8), sharex=True)
axes[0].plot(monthly["order_month"], monthly["orders"], marker="o", color="#264653")
axes[0].set_title("Jumlah Order per Bulan")
axes[0].set_ylabel("Orders")

axes[1].plot(monthly["order_month"], monthly["revenue"], marker="o", color="#e76f51")
axes[1].set_title("Revenue per Bulan")
axes[1].set_ylabel("Revenue")
axes[1].tick_params(axis="x", rotation=30)
plt.tight_layout()
plt.savefig(FIG / "temporal_monthly.png", dpi=120, bbox_inches="tight")
plt.show()

print("Rentang order:", df["order_date"].min(), "->", df["order_date"].max())
print("Jumlah hari unik order:", df["order_date"].nunique())
""")

md("## 5. EDA Perilaku Customer")

code(r"""
orders_per_cust = df.groupby("customer_id")["order_id"].nunique()

fig, axes = plt.subplots(1, 3, figsize=(18, 4))
sns.countplot(x=orders_per_cust.values, ax=axes[0], color="#457b9d")
axes[0].set_title("Jumlah Order per Customer")
axes[0].set_xlabel("Jumlah order")

SNAPSHOT = df["order_date"].max()
recency = (SNAPSHOT - df.groupby("customer_id")["order_date"].max()).dt.days
sns.histplot(recency, bins=40, ax=axes[1], color="#e9c46a")
axes[1].axvline(CHURN_DAYS, color="red", linestyle="--", label=f"{CHURN_DAYS} hari")
axes[1].set_title("Distribusi Recency (hari)")
axes[1].legend()

monetary = df.groupby("customer_id")["revenue"].sum()
sns.histplot(np.log1p(monetary), bins=40, ax=axes[2], color="#2a9d8f")
axes[2].set_title("Distribusi log(1 + Monetary)")
plt.tight_layout()
plt.savefig(FIG / "customer_behavior.png", dpi=120, bbox_inches="tight")
plt.show()

print("Customer unik:", df["customer_id"].nunique())
print("Rata-rata order/customer:", round(orders_per_cust.mean(), 2))
print("Customer dengan 1 order:", int((orders_per_cust == 1).sum()))
print("Customer churn (recency > %d hari):" % CHURN_DAYS, int((recency > CHURN_DAYS).sum()))
""")

md("## 6. Cleaning & Pembentukan `orders_clean`")

code(r"""
# Kebijakan: transaksi valid = semua status KECUALI Cancelled & Returned
EXCLUDE = ["Cancelled", "Returned"]
orders = df.loc[~df["order_status"].isin(EXCLUDE)].copy()

# buang review_text (tidak reliabel); rating tetap disimpan
orders = orders.drop(columns=["review_text"])

orders["order_year"] = orders["order_date"].dt.year
orders["order_month"] = orders["order_date"].dt.month
orders["order_day_of_week"] = orders["order_date"].dt.day_name()
orders["revenue"] = orders["quantity"] * orders["unit_price"]

orders = orders.drop_duplicates(subset=["order_id"]).sort_values("order_date").reset_index(drop=True)
orders.to_csv(PROC / "orders_clean.csv", index=False)

print("Order sebelum filter :", len(df))
print("Order setelah filter :", len(orders))
print("Customer unik        :", orders["customer_id"].nunique())
print("Total revenue        : {:,.0f}".format(orders["revenue"].sum()))
print("Rentang              :", orders["order_date"].min().date(), "->", orders["order_date"].max().date())
orders.head()
""")

code(r"""
status_df = pd.DataFrame({
    "status": ["Sebelum filter", "Setelah filter"],
    "orders": [len(df), len(orders)],
})
print(status_df)
print("\nStatus yang dipertahankan:")
print(orders["order_status"].value_counts())
""")

md("## 7. Task A — RFM")

code(r"""
SNAPSHOT = orders["order_date"].max()
print("Snapshot date:", SNAPSHOT.date())

rfm = orders.groupby("customer_id").agg(
    recency_days=("order_date", lambda s: (SNAPSHOT - s.max()).days),
    frequency=("order_id", "nunique"),
    monetary=("revenue", "sum"),
    total_quantity=("quantity", "sum"),
    avg_order_value=("revenue", "mean"),
    first_order_date=("order_date", "min"),
    last_order_date=("order_date", "max"),
    gender=("gender", "last"),
    age_group=("age_group", "last"),
    country=("country", "last"),
).reset_index()

rfm["tenure_days"] = (SNAPSHOT - rfm["first_order_date"]).dt.days.clip(lower=1)
rfm["purchase_rate"] = rfm["frequency"] / rfm["tenure_days"]

# kategori dominan per customer
dom = (
    orders.groupby(["customer_id", "category"]).size().reset_index(name="n")
    .sort_values(["customer_id", "n"], ascending=[True, False])
    .drop_duplicates("customer_id")
    .rename(columns={"category": "dominant_category"})[["customer_id", "dominant_category"]]
)
rfm = rfm.merge(dom, on="customer_id", how="left")

def score_high(s):
    # nilai besar -> skor besar (1..5)
    pct = s.rank(method="average", pct=True)
    return np.ceil(pct * 5).clip(1, 5).astype(int)

def score_low(s):
    # nilai kecil -> skor besar (1..5)
    pct = s.rank(method="average", pct=True)
    return (6 - np.ceil(pct * 5)).clip(1, 5).astype(int)

rfm["r_score"] = score_low(rfm["recency_days"])
rfm["f_score"] = score_high(rfm["frequency"])
rfm["m_score"] = score_high(rfm["monetary"])
rfm["rfm_score"] = rfm["r_score"] * 100 + rfm["f_score"] * 10 + rfm["m_score"]

print(rfm[["recency_days", "frequency", "monetary"]].describe())
print("\nDistribusi skor R/F/M:")
print(rfm[["r_score", "f_score", "m_score"]].apply(pd.Series.value_counts).fillna(0).astype(int))
""")

code(r"""
def rfm_segment(row):
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3 and m >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New Customers"
    if r >= 3 and f <= 2 and m <= 2:
        return "Potential Loyalist"
    if r == 3 and f <= 3:
        return "Need Attention"
    if r <= 2 and f >= 3 and m >= 3:
        return "At Risk"
    if r <= 2 and f >= 2:
        return "Hibernating"
    return "Lost"

rfm["rfm_segment"] = rfm.apply(rfm_segment, axis=1)

seg_summary = rfm.groupby("rfm_segment").agg(
    customers=("customer_id", "count"),
    revenue=("monetary", "sum"),
    avg_monetary=("monetary", "mean"),
).sort_values("customers", ascending=False).reset_index()
seg_summary["revenue_share_pct"] = (seg_summary["revenue"] / seg_summary["revenue"].sum() * 100).round(2)

fig, axes = plt.subplots(1, 2, figsize=(16, 5))
sns.barplot(data=seg_summary, x="customers", y="rfm_segment", ax=axes[0], palette="viridis")
axes[0].set_title("Jumlah Customer per Segmen RFM")
axes[0].set_xlabel("Customers"); axes[0].set_ylabel("")

sns.barplot(data=seg_summary, x="revenue_share_pct", y="rfm_segment", ax=axes[1], palette="magma")
axes[1].set_title("Pangsa Revenue per Segmen RFM (%)")
axes[1].set_xlabel("% Revenue"); axes[1].set_ylabel("")
plt.tight_layout()
plt.savefig(FIG / "rfm_segments.png", dpi=120, bbox_inches="tight")
plt.show()

seg_summary
""")

md("## 8. Task B — Customer Churn")

code(r"""
# Label churn deskriptif pada snapshot
rfm["churn"] = (rfm["recency_days"] > CHURN_DAYS).astype(int)

print("Churn rate deskriptif: {:.2%}".format(rfm["churn"].mean()))
print(rfm["churn"].value_counts().rename({0: "Active", 1: "Churned"}))
""")

md("""
### Model probabilitas churn (anti-leakage)

Label churn deskriptif diturunkan dari recency pada snapshot, sehingga recency
tidak boleh dipakai sebagai fitur. Untuk probabilitas churn, dipakai desain
**cutoff + horizon**: fitur dihitung s/d cutoff, target = tidak ada order pada
180 hari setelah cutoff. Model dilatih pada cutoff lama dan dievaluasi pada
cutoff terbaru (time-based).
""")

code(r"""
NUM_FEATS = ["frequency", "monetary", "avg_order_value", "tenure_days",
             "recency_at_cutoff", "purchase_rate"]
CAT_FEATS = ["gender", "age_group", "country", "dominant_category"]

def build_snapshot_features(data, cutoff, horizon_days):
    cutoff = pd.Timestamp(cutoff)
    horizon_end = cutoff + pd.Timedelta(days=horizon_days)
    obs = data[data["order_date"] <= cutoff]
    fut = data[(data["order_date"] > cutoff) & (data["order_date"] <= horizon_end)]

    g = obs.groupby("customer_id").agg(
        frequency=("order_id", "nunique"),
        monetary=("revenue", "sum"),
        avg_order_value=("revenue", "mean"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
    )
    g["tenure_days"] = (cutoff - g["first_order_date"]).dt.days.clip(lower=1)
    g["recency_at_cutoff"] = (cutoff - g["last_order_date"]).dt.days
    g["purchase_rate"] = g["frequency"] / g["tenure_days"]

    attrs = obs.sort_values("order_date").groupby("customer_id").agg(
        gender=("gender", "last"),
        age_group=("age_group", "last"),
        country=("country", "last"),
    )
    dom = (
        obs.groupby(["customer_id", "category"]).size().reset_index(name="n")
        .sort_values(["customer_id", "n"], ascending=[True, False])
        .drop_duplicates("customer_id")
        .rename(columns={"category": "dominant_category"})[["customer_id", "dominant_category"]]
        .set_index("customer_id")
    )
    g = g.join(attrs).join(dom)

    future_rev = fut.groupby("customer_id")["revenue"].sum()
    g["future_revenue"] = g.index.map(future_rev).fillna(0.0)
    g["churn_future"] = (g["future_revenue"] == 0).astype(int)
    return g.reset_index()

TRAIN_CUTOFF = SNAPSHOT - pd.Timedelta(days=365)
TEST_CUTOFF = SNAPSHOT - pd.Timedelta(days=HORIZON_DAYS)
print("Train cutoff:", TRAIN_CUTOFF.date(), "| Test cutoff:", TEST_CUTOFF.date())

train_df = build_snapshot_features(orders, TRAIN_CUTOFF, HORIZON_DAYS)
test_df = build_snapshot_features(orders, TEST_CUTOFF, HORIZON_DAYS)
print("Train customers:", len(train_df), "| churn rate: {:.2%}".format(train_df["churn_future"].mean()))
print("Test customers :", len(test_df), "| churn rate: {:.2%}".format(test_df["churn_future"].mean()))
""")

code(r"""
def make_preprocessor():
    return ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUM_FEATS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_FEATS),
        ],
        remainder="drop",
    )

X_train_c = train_df[NUM_FEATS + CAT_FEATS]
y_train_c = train_df["churn_future"].to_numpy(dtype=int)
X_test_c = test_df[NUM_FEATS + CAT_FEATS]
y_test_c = test_df["churn_future"].to_numpy(dtype=int)

pos = max(y_train_c.sum(), 1)
neg = max(len(y_train_c) - pos, 1)
spw = neg / pos

churn_model = Pipeline([
    ("prep", make_preprocessor()),
    ("clf", XGBClassifier(
        n_estimators=300, max_depth=4, learning_rate=0.05,
        subsample=0.85, colsample_bytree=0.85,
        scale_pos_weight=spw, eval_metric="logloss",
        random_state=42, n_jobs=4,
    )),
])
churn_model.fit(X_train_c, y_train_c)

churn_proba = churn_model.predict_proba(X_test_c)[:, 1]
churn_pred = (churn_proba >= 0.5).astype(int)

print("AUC  : {:.3f}".format(roc_auc_score(y_test_c, churn_proba)))
print("F1   : {:.3f}".format(f1_score(y_test_c, churn_pred)))
print("\nClassification report:")
print(classification_report(y_test_c, churn_pred, target_names=["Active", "Churn"]))
""")

code(r"""
# Skor probabilitas untuk populasi cutoff terbaru (test_df)
churn_pred_df = test_df[["customer_id"]].copy()
churn_pred_df["churn_probability"] = churn_proba

fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(churn_proba, bins=30, ax=ax, color="#e76f51")
ax.axvline(0.5, color="black", linestyle="--")
ax.set_title("Distribusi Probabilitas Churn (populasi cutoff terbaru)")
ax.set_xlabel("P(churn)")
plt.tight_layout()
plt.savefig(FIG / "churn_probability.png", dpi=120, bbox_inches="tight")
plt.show()
""")

md("## 9. Task C — CLV Prediktif")

md("""
Desain sama dengan churn: fitur dari periode observasi, target = total revenue
180 hari setelah cutoff. Karena target sangat skewed (mayoritas 0), dipakai
model dua tahap:

1. **Classifier active** — peluang customer bertransaksi lagi dalam 180 hari.
2. **Regressor amount** — ekspektasi revenue jika bertransaksi lagi.

`CLV_pred = P(active) × E[revenue | active]`. Model dilatih pada cutoff lama dan
dievaluasi pada cutoff terbaru.
""")

code(r"""
X_train_r = train_df[NUM_FEATS + CAT_FEATS]
y_train_r = train_df["future_revenue"].to_numpy(dtype=float)
X_test_r = test_df[NUM_FEATS + CAT_FEATS]
y_test_r = test_df["future_revenue"].to_numpy(dtype=float)

# Tahap 1: probabilitas active (ada pembelian pada horizon)
active_train = (y_train_r > 0).astype(int)
active_clf = Pipeline([
    ("prep", make_preprocessor()),
    ("clf", XGBClassifier(
        n_estimators=300, max_depth=4, learning_rate=0.05,
        subsample=0.85, colsample_bytree=0.85,
        eval_metric="logloss", random_state=42, n_jobs=4,
    )),
])
active_clf.fit(X_train_r, active_train)
p_active_test = active_clf.predict_proba(X_test_r)[:, 1]
active_auc = roc_auc_score((y_test_r > 0).astype(int), p_active_test)

# Tahap 2: ekspektasi amount jika active
reg = Pipeline([
    ("prep", make_preprocessor()),
    ("reg", XGBRegressor(
        n_estimators=400, max_depth=4, learning_rate=0.05,
        subsample=0.85, colsample_bytree=0.85,
        objective="reg:squarederror", random_state=42, n_jobs=4,
    )),
])
mask = active_train == 1
reg.fit(X_train_r[mask], np.log1p(y_train_r[mask]))
exp_amount = np.clip(np.expm1(reg.predict(X_test_r)), 0, None)

pred_test = p_active_test * exp_amount
baseline = np.full_like(y_test_r, float(np.mean(y_train_r)), dtype=float)

def metrics(y_true, y_pred, name):
    return {
        "model": name,
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": np.sqrt(mean_squared_error(y_true, y_pred)),
        "R2": r2_score(y_true, y_pred),
    }

metric_df = pd.DataFrame([
    metrics(y_test_r, baseline, "Baseline (mean)"),
    metrics(y_test_r, pred_test, "XGBoost 2-stage CLV"),
])
print("Active classifier AUC: {:.3f}".format(active_auc))
print(metric_df.round(4).to_string(index=False))
""")

code(r"""
clv_pred_df = test_df[["customer_id"]].copy()
clv_pred_df["clv_predicted"] = pred_test

fig, axes = plt.subplots(1, 2, figsize=(15, 4))
sns.histplot(np.log1p(pred_test), bins=30, ax=axes[0], color="#2a9d8f")
axes[0].set_title("Distribusi log(1 + CLV Prediksi)")
axes[0].set_xlabel("log(1 + CLV)")

sns.scatterplot(x=y_test_r, y=pred_test, ax=axes[1], alpha=0.4, color="#264653")
lim = max(y_test_r.max(), pred_test.max())
axes[1].plot([0, lim], [0, lim], "r--")
axes[1].set_title("Aktual vs Prediksi Revenue 180 Hari")
axes[1].set_xlabel("Aktual"); axes[1].set_ylabel("Prediksi")
plt.tight_layout()
plt.savefig(FIG / "clv_prediction.png", dpi=120, bbox_inches="tight")
plt.show()
""")

md("## 10. Gabung Fitur Customer & Simpan")

code(r"""
features = rfm.merge(
    churn_pred_df.rename(columns={"churn_probability": "churn_probability"}),
    on="customer_id", how="left",
).merge(
    clv_pred_df, on="customer_id", how="left",
)

features["clv_segment"] = pd.cut(
    features["clv_predicted"],
    bins=[-1, 100, 500, 1500, np.inf],
    labels=["Low", "Medium", "High", "VIP"],
)

features = features.sort_values("monetary", ascending=False).reset_index(drop=True)
features.to_csv(PROC / "customer_features.csv", index=False)

print("customer_features:", features.shape)
print("\nKolom:", list(features.columns))
print("\nMissing per kolom penting:")
print(features[["churn_probability", "clv_predicted"]].isna().sum())
print("\nCustomer tanpa skor model (baru setelah cutoff):",
      int(features["clv_predicted"].isna().sum()))
features.head()
""")

code(r"""
print("Ringkasan segmen RFM:")
print(features["rfm_segment"].value_counts())
print("\nRingkasan CLV segmen:")
print(features["clv_segment"].value_counts(dropna=False))
print("\nChurn rate:", "{:.2%}".format(features["churn"].mean()))
print("Rata-rata CLV prediksi (customer dgn skor): {:,.0f}".format(features["clv_predicted"].mean()))
""")

md("## 11. Star Schema untuk Power BI")

code(r"""
# DimCustomer
dim_customer = features[[
    "customer_id", "gender", "age_group", "country",
    "first_order_date", "last_order_date", "recency_days",
    "frequency", "monetary", "avg_order_value", "total_quantity", "tenure_days",
    "r_score", "f_score", "m_score", "rfm_score", "rfm_segment",
    "churn", "churn_probability", "clv_predicted", "clv_segment", "dominant_category",
]].copy()
dim_customer.to_csv(PROC / "dim_customer.csv", index=False)

# DimProduct
dim_product = (
    orders.sort_values("order_date")
    .drop_duplicates("product_id", keep="last")[["product_id", "product_name", "category", "unit_price"]]
    .reset_index(drop=True)
)
dim_product.to_csv(PROC / "dim_product.csv", index=False)

# DimDate
full_range = pd.date_range(orders["order_date"].min(), orders["order_date"].max(), freq="D")
dim_date = pd.DataFrame({"date": full_range})
dim_date["year"] = dim_date["date"].dt.year
dim_date["quarter"] = "Q" + dim_date["date"].dt.quarter.astype(str)
dim_date["month"] = dim_date["date"].dt.month
dim_date["month_name"] = dim_date["date"].dt.month_name()
dim_date["year_month"] = dim_date["date"].dt.strftime("%Y-%m")
dim_date["day"] = dim_date["date"].dt.day
dim_date["day_name"] = dim_date["date"].dt.day_name()
dim_date["day_of_week"] = dim_date["date"].dt.dayofweek + 1
dim_date.to_csv(PROC / "dim_date.csv", index=False)

# FactOrders
fact_orders = orders[[
    "order_id", "customer_id", "product_id", "order_date", "quantity",
    "unit_price", "revenue", "order_status", "payment_method", "rating",
    "order_year", "order_month", "order_day_of_week",
]].rename(columns={"rating": "review_rating"}).copy()
fact_orders.to_csv(PROC / "fact_orders.csv", index=False)

print("dim_customer:", dim_customer.shape)
print("dim_product :", dim_product.shape)
print("dim_date    :", dim_date.shape)
print("fact_orders :", fact_orders.shape)
print("\nCek relasi kunci:")
print("fact customer_id ada di dim_customer:",
      fact_orders["customer_id"].isin(dim_customer["customer_id"]).all())
print("fact product_id ada di dim_product:",
      fact_orders["product_id"].isin(dim_product["product_id"]).all())
print("fact order_date ada di dim_date:",
      fact_orders["order_date"].isin(dim_date["date"]).all())
""")

md("## 12. Ringkasan & Ekspor Laporan")

code(r"""
summary = f'''# Ringkasan EDA & Preprocessing

## Dataset
- Baris mentah: {len(df):,}
- Order valid (exclude Cancelled & Returned): {len(orders):,}
- Customer unik: {orders["customer_id"].nunique():,}
- Total revenue: {orders["revenue"].sum():,.0f}
- Rentang: {orders["order_date"].min().date()} s/d {orders["order_date"].max().date()}
- Snapshot: {SNAPSHOT.date()}

## Kualitas Data
- Missing value: 0
- Duplikat order_id: 0
- Order sebelum signup_date: {(df["order_date"] < df["signup_date"]).sum():,}
- Review sebelum order_date: {(df["review_date"] < df["order_date"]).sum():,}
- review_text dibuang (tidak reliabel vs rating)

## RFM
- Segmen: {", ".join(features["rfm_segment"].value_counts().index.tolist())}
- Segmen terbesar: {features["rfm_segment"].value_counts().idxmax()}

## Churn
- Definisi label: recency > {CHURN_DAYS} hari
- Churn rate deskriptif: {features["churn"].mean():.2%}
- Model churn AUC: {roc_auc_score(y_test_c, churn_proba):.3f}
- Model churn F1: {f1_score(y_test_c, churn_pred):.3f}

## CLV
- Horizon target: {HORIZON_DAYS} hari
- Active classifier AUC: {active_auc:.3f}
- Model RMSE: {metric_df.loc[metric_df["model"]=="XGBoost 2-stage CLV","RMSE"].values[0]:,.2f}
- Baseline RMSE: {metric_df.loc[metric_df["model"]=="Baseline (mean)","RMSE"].values[0]:,.2f}
- Model R2: {metric_df.loc[metric_df["model"]=="XGBoost 2-stage CLV","R2"].values[0]:.3f}
- Rata-rata CLV prediksi: {features["clv_predicted"].mean():,.0f}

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
'''
(REP / "eda_summary.md").write_text(summary, encoding="utf-8")
print(summary)
""")

md("## 13. Selesai")
code(r"""
print("Notebook selesai. File tersimpan di:")
for p in sorted(PROC.glob("*.csv")):
    print(" -", p.relative_to(ROOT), f"({p.stat().st_size/1024:.1f} KB)")
for p in sorted(FIG.glob("*.png")):
    print(" -", p.relative_to(ROOT))
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
}

out = Path(__file__).parent / "01_eda_preprocessing.ipynb"
nbf.write(nb, str(out))
print("Notebook written:", out, "cells:", len(cells))
