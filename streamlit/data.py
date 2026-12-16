from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "outputs" / "model"

CUSTOMER_COLUMNS = [
    "customer_id",
    "gender",
    "age_group",
    "country",
    "first_order_date",
    "last_order_date",
    "recency_days",
    "frequency",
    "monetary",
    "avg_order_value",
    "total_quantity",
    "tenure_days",
    "r_score",
    "f_score",
    "m_score",
    "rfm_score",
    "rfm_segment",
    "churn",
    "churn_probability",
    "clv_predicted",
    "clv_segment",
    "clv_hist_segment",
    "dominant_category",
]


@st.cache_data(show_spinner=False)
def load_data():
    fact = pd.read_csv(DATA_DIR / "fact_orders.csv", parse_dates=["order_date"])
    customers = pd.read_csv(
        DATA_DIR / "dim_customer.csv",
        parse_dates=["first_order_date", "last_order_date"],
    )
    customers["clv_hist_segment"] = pd.qcut(
        customers["monetary"], q=3, labels=["Low", "Medium", "High"]
    )
    products = pd.read_csv(DATA_DIR / "dim_product.csv")
    dates = pd.read_csv(DATA_DIR / "dim_date.csv", parse_dates=["date"])

    orders = fact.merge(customers, on="customer_id", how="left", suffixes=("", "_cust"))
    orders = orders.merge(products, on="product_id", how="left", suffixes=("", "_product"))
    orders["year"] = orders["order_date"].dt.year
    orders["year_month"] = orders["order_date"].dt.to_period("M").astype(str)
    orders["month_label"] = orders["order_date"].dt.strftime("%b %Y")

    return orders, customers, products, dates


@st.cache_data(show_spinner=False)
def load_model_artifacts():
    return {
        "meta": json.loads((MODEL_DIR / "model_meta.json").read_text(encoding="utf-8")),
        "churn_metrics": pd.read_csv(MODEL_DIR / "churn_metrics.csv"),
        "churn_roc": pd.read_csv(MODEL_DIR / "churn_roc.csv"),
        "churn_roc_logreg": (
            pd.read_csv(MODEL_DIR / "churn_roc_logreg.csv")
            if (MODEL_DIR / "churn_roc_logreg.csv").exists()
            else None
        ),
        "churn_pr": pd.read_csv(MODEL_DIR / "churn_pr.csv"),
        "churn_pr_logreg": (
            pd.read_csv(MODEL_DIR / "churn_pr_logreg.csv")
            if (MODEL_DIR / "churn_pr_logreg.csv").exists()
            else None
        ),
        "churn_confusion": pd.read_csv(MODEL_DIR / "churn_confusion.csv"),
        "churn_calibration": pd.read_csv(MODEL_DIR / "churn_calibration.csv"),
        "churn_feature_assoc": pd.read_csv(MODEL_DIR / "churn_feature_assoc.csv"),
        "churn_scores": pd.read_csv(MODEL_DIR / "churn_scores.csv"),
        "clv_metrics": pd.read_csv(MODEL_DIR / "clv_metrics.csv"),
        "clv_scatter": pd.read_csv(MODEL_DIR / "clv_scatter.csv"),
        "clv_decile": pd.read_csv(MODEL_DIR / "clv_decile.csv"),
        "sample_compare": pd.read_csv(MODEL_DIR / "sample_compare.csv"),
    }


def customer_frame(orders: pd.DataFrame) -> pd.DataFrame:
    columns = [column for column in CUSTOMER_COLUMNS if column in orders.columns]
    return orders.drop_duplicates("customer_id")[columns].copy()


def apply_filters(orders, date_range, countries, categories, segments):
    filtered = orders.copy()

    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start, end = date_range
        filtered = filtered[
            (filtered["order_date"] >= pd.Timestamp(start))
            & (filtered["order_date"] <= pd.Timestamp(end))
        ]
    elif date_range is not None:
        filtered = filtered[filtered["order_date"].dt.date == date_range]

    if countries:
        filtered = filtered[filtered["country"].isin(countries)]
    if categories:
        filtered = filtered[filtered["category"].isin(categories)]
    if segments:
        filtered = filtered[filtered["rfm_segment"].isin(segments)]

    return filtered
