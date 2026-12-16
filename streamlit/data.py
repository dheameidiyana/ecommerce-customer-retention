from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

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
    "dominant_category",
]


@st.cache_data(show_spinner=False)
def load_data():
    fact = pd.read_csv(DATA_DIR / "fact_orders.csv", parse_dates=["order_date"])
    customers = pd.read_csv(
        DATA_DIR / "dim_customer.csv",
        parse_dates=["first_order_date", "last_order_date"],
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
def load_raw_orders() -> pd.DataFrame:
    raw = pd.read_csv(
        BASE_DIR / "ecommerce_dataset_10000.csv",
        usecols=[
            "order_id",
            "order_date",
            "country",
            "category",
            "order_status",
            "payment_method",
            "quantity",
            "unit_price",
        ],
        parse_dates=["order_date"],
    )
    raw["revenue"] = raw["quantity"] * raw["unit_price"]
    raw["is_lost_order"] = raw["order_status"].isin(["Cancelled", "Returned"])
    return raw


def filter_raw_orders(raw: pd.DataFrame, date_range, countries, categories) -> pd.DataFrame:
    filtered = raw.copy()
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
    return filtered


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
