from __future__ import annotations

import html

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import data as D
import theme as T

st.set_page_config(
    page_title="Ecometrics — Retensi Pelanggan",
    page_icon="◧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

T.inject_css()

NAV_OPTIONS = ["Ringkasan", "Segmentasi", "Churn", "CLV", "Pelanggan"]

SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalist",
    "New Customers",
    "Need Attention",
    "At Risk",
    "Hibernating",
    "Lost",
]

SEGMENT_SHORT = {
    "Loyal Customers": "Loyal",
    "Potential Loyalist": "Potential",
    "New Customers": "New",
    "Need Attention": "Perlu Perhatian",
}

SEGMENT_STRATEGY = {
    "Champions": "Reward loyalitas, early access produk baru, dan minta referral.",
    "Loyal Customers": "Upsell & cross-sell, program membership bertingkat.",
    "Potential Loyalist": "Dorong program loyalitas bertahap dan edukasi produk.",
    "New Customers": "Onboarding terarah dan insentif pembelian kedua.",
    "Need Attention": "Reminder personal dan penawaran terbatas.",
    "At Risk": "Win-back campaign dengan insentif kuat.",
    "Hibernating": "Reaktivasi via email/push dan survei alasan tidak aktif.",
    "Lost": "Kampanye reaktivasi terakhir atau hentikan biaya akuisisi.",
}


# ---------------------------------------------------------------------------
# Metrics & small helpers
# ---------------------------------------------------------------------------
def compute_metrics(orders: pd.DataFrame, customers: pd.DataFrame) -> dict:
    revenue = float(orders["revenue"].sum())
    order_count = int(orders["order_id"].nunique())
    total = int(customers["customer_id"].nunique())
    aov = revenue / order_count if order_count else 0.0
    repeat = int((customers["frequency"] > 1).sum())
    repeat_rate = repeat / total if total else 0.0
    churned = int((customers["churn"] == 1).sum())
    active = int((customers["churn"] == 0).sum())
    churn_rate = churned / len(customers) if len(customers) else 0.0

    champions = customers[customers["rfm_segment"] == "Champions"]
    at_risk = customers[customers["rfm_segment"] == "At Risk"]
    hibernating = customers[customers["rfm_segment"] == "Hibernating"]
    high = customers[customers["clv_segment"] == "High"]
    lost = customers[customers["rfm_segment"] == "Lost"]

    total_monetary = float(customers["monetary"].sum())
    champion_share = (
        float(champions["monetary"].sum()) / total_monetary if total_monetary else 0.0
    )

    return {
        "revenue": revenue,
        "order_count": order_count,
        "total": total,
        "aov": aov,
        "repeat": repeat,
        "repeat_rate": repeat_rate,
        "churned": churned,
        "active": active,
        "churn_rate": churn_rate,
        "avg_recency": float(customers["recency_days"].mean()),
        "champions": champions,
        "champions_count": len(champions),
        "champion_share": champion_share,
        "champions_avg": float(champions["monetary"].mean()) if len(champions) else 0.0,
        "champion_churn": float(champions["churn"].mean()) if len(champions) else 0.0,
        "at_risk": at_risk,
        "at_risk_count": len(at_risk),
        "at_risk_revenue": float(at_risk["monetary"].sum()),
        "hibernating": hibernating,
        "hibernating_count": len(hibernating),
        "high": high,
        "high_count": len(high),
        "avg_clv": float(customers["monetary"].mean()),
        "avg_pred": float(customers["clv_predicted"].mean()),
        "lost_avg": float(lost["monetary"].mean()) if len(lost) else 0.0,
        "revenue_at_risk": float(customers.loc[customers["churn"] == 1, "monetary"].sum()),
        "total_monetary": total_monetary,
        "orders_per_customer": order_count / total if total else 0.0,
    }


def short_segment(segment: str) -> str:
    return SEGMENT_SHORT.get(segment, segment)


def blank_fig(text: str = "Tidak ada data pada filter ini."):
    fig = go.Figure()
    fig.add_annotation(
        text=text,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(color=T.MUTED, size=11),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def avatars_from(frame: pd.DataFrame, limit: int = 8) -> list[dict]:
    avatars = []
    for _, row in frame.head(limit).iterrows():
        avatars.append(
            {
                "label": str(row["customer_id"])[-2:],
                "color": T.SEGMENT_COLOR.get(str(row["rfm_segment"]), T.CHART1),
            }
        )
    return avatars


# ---------------------------------------------------------------------------
# Chart helpers
# ---------------------------------------------------------------------------
def hbar_light(
    data: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    mode: str = "money",
    top_n: int | None = None,
):
    d = data.copy()
    if top_n:
        d = d.nlargest(top_n, x)
    d = d.sort_values(x)
    if d.empty:
        return blank_fig()
    fig = px.bar(d, x=x, y=y, orientation="h", color_discrete_sequence=[color], text=x)
    if mode == "pct":
        template = "%{x:.1%}"
        fig.update_xaxes(tickformat=".0%", range=[0, 1.08])
    elif mode == "money":
        template = "$%{x:,.0f}"
        fig.update_xaxes(tickprefix="$", tickformat="~s")
    else:
        template = "%{x:,.0f}"
    fig.update_traces(
        texttemplate=template,
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=9.5),
    )
    fig.update_layout(yaxis=dict(categoryorder="total ascending"), showlegend=False, bargap=0.35)
    if mode in {"money", "count"}:
        max_value = float(d[x].max()) if len(d) else 1.0
        fig.update_xaxes(range=[0, max_value * 1.3 if max_value else 1])
    return fig


def hbar_dark(
    data: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    mode: str = "money",
    top_n: int | None = None,
):
    d = data.copy()
    if top_n:
        d = d.nlargest(top_n, x)
    d = d.sort_values(x)
    if d.empty:
        return blank_fig()
    fig = px.bar(d, x=x, y=y, orientation="h", text=x)
    if mode == "pct":
        template = "%{x:.1%}"
        fig.update_xaxes(tickformat=".0%", range=[0, 1.08])
    elif mode == "money":
        template = "$%{x:,.0f}"
        fig.update_xaxes(tickprefix="$", tickformat="~s")
    else:
        template = "%{x:,.0f}"
    fig.update_traces(
        marker_color=color,
        texttemplate=template,
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=9, color="#E8F0DC"),
    )
    fig.update_layout(yaxis=dict(categoryorder="total ascending"), showlegend=False, bargap=0.35)
    if mode in {"money", "count"}:
        max_value = float(d[x].max()) if len(d) else 1.0
        fig.update_xaxes(range=[0, max_value * 1.3 if max_value else 1])
    return fig


def trend_dark(monthly: pd.DataFrame):
    fig = px.area(monthly, x="year_month", y="revenue")
    fig.update_traces(
        line=dict(color=T.LIME, width=2.5),
        fillcolor="rgba(201,234,141,0.12)",
    )
    fig.update_layout(
        xaxis_title="Bulan",
        yaxis_title="Revenue",
        xaxis_tickangle=-35,
        showlegend=False,
    )
    return fig


def pareto_dark(customers: pd.DataFrame):
    series = customers["monetary"].sort_values(ascending=False).reset_index(drop=True)
    total = float(series.sum())
    if total <= 0 or len(series) == 0:
        return blank_fig()
    cumulative = series.cumsum() / total * 100
    x = (np.arange(len(series)) + 1) / len(series) * 100
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=cumulative,
            mode="lines",
            line=dict(color=T.LIME, width=3),
            fill="tozeroy",
            fillcolor="rgba(201,234,141,0.12)",
            hovertemplate="%{x:.1f}% pelanggan → %{y:.1f}% revenue<extra></extra>",
        )
    )
    idx80 = int(np.searchsorted(cumulative.values, 80))
    pct80 = min(100.0, (idx80 + 1) / len(series) * 100)
    fig.add_hline(y=80, line_dash="dash", line_color=T.LIME, line_width=1)
    fig.add_vline(x=pct80, line_dash="dash", line_color=T.LIME, line_width=1)
    fig.add_annotation(
        x=pct80,
        y=80,
        text=f"{pct80:.0f}% pelanggan = 80% revenue",
        showarrow=True,
        arrowhead=2,
        ay=-30,
        bgcolor=T.DEEP,
        bordercolor=T.LIME,
        font=dict(color="#FFFFFF", size=9),
    )
    fig.update_layout(
        xaxis_title="% Pelanggan",
        yaxis_title="% Revenue kumulatif",
        xaxis_range=[0, 100],
        yaxis_range=[0, 105],
        showlegend=False,
    )
    return fig


def heatmap_light(customers: pd.DataFrame):
    pivot = customers.pivot_table(
        index="f_score",
        columns="r_score",
        values="customer_id",
        aggfunc="nunique",
        fill_value=0,
    )
    pivot = pivot.reindex(index=range(1, 6), columns=range(1, 6), fill_value=0)
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=[f"R{int(c)}" for c in pivot.columns],
            y=[f"F{int(i)}" for i in pivot.index],
            colorscale=[
                [0.0, "#F7F5EE"],
                [0.45, "#D7E8C4"],
                [1.0, T.CHART1],
            ],
            zmin=0,
            zmax=max(1, int(pivot.values.max())),
            text=pivot.values,
            texttemplate="%{text}",
            textfont=dict(color=T.FOREST, size=10),
            hovertemplate="Recency %{x} · Frequency %{y}<br>%{z} pelanggan<extra></extra>",
            xgap=3,
            ygap=3,
            colorbar=dict(
                title="Pelanggan",
                thickness=10,
                outlinewidth=0,
                tickfont=dict(size=9),
            ),
        )
    )
    fig.update_layout(
        xaxis_title="Recency score (5 = paling baru)",
        yaxis_title="Frequency score (5 = paling sering)",
    )
    return fig


def donut_status(m: dict):
    status = pd.DataFrame(
        {"Status": ["Churned", "Active"], "Pelanggan": [m["churned"], m["active"]]}
    )
    fig = px.pie(
        status,
        names="Status",
        values="Pelanggan",
        hole=0.64,
        color="Status",
        color_discrete_map={"Churned": T.WARNING, "Active": T.SUCCESS},
    )
    fig.update_traces(
        textinfo="none",
        marker=dict(line=dict(color=T.WHITE, width=2)),
        hovertemplate="%{label}: %{value} pelanggan (%{percent})<extra></extra>",
    )
    fig.add_annotation(
        text=f"<b>{T.pct(m['churn_rate'])}</b><br>churn",
        showarrow=False,
        font=dict(size=13, color=T.FOREST),
    )
    return fig


def hist_churn(customers: pd.DataFrame):
    fig = px.histogram(
        customers,
        x="churn_probability",
        nbins=30,
        color_discrete_sequence=[T.WARNING],
    )
    fig.update_traces(marker_line_color=T.WHITE, marker_line_width=1)
    fig.add_vline(
        x=0.5,
        line_dash="dash",
        line_color=T.FOREST,
        annotation_text="0.50",
        annotation_position="top",
    )
    fig.update_layout(
        xaxis_title="Probabilitas churn",
        yaxis_title="Jumlah pelanggan",
        showlegend=False,
    )
    return fig


def donut_clv(clv_segment: pd.DataFrame, high_count: int):
    fig = px.pie(
        clv_segment,
        names="clv_segment",
        values="customers",
        hole=0.64,
        color="clv_segment",
        color_discrete_map={"High": T.SUCCESS, "Medium": T.CHART3, "Low": T.MUTED},
    )
    fig.update_traces(
        textinfo="none",
        marker=dict(line=dict(color=T.WHITE, width=2)),
        hovertemplate="%{label}: %{value} pelanggan (%{percent})<extra></extra>",
    )
    fig.add_annotation(
        text=f"<b>{high_count}</b><br>High",
        showarrow=False,
        font=dict(size=13, color=T.FOREST),
    )
    return fig


def hist_clv(customers: pd.DataFrame):
    distribution = customers[customers["monetary"] < customers["monetary"].quantile(0.99)]
    fig = px.histogram(
        distribution,
        x="monetary",
        nbins=30,
        color_discrete_sequence=[T.CHART3],
    )
    fig.update_traces(marker_line_color=T.WHITE, marker_line_width=1)
    fig.update_layout(
        xaxis_title="CLV historis",
        yaxis_title="Jumlah pelanggan",
        showlegend=False,
    )
    return fig


def churn_factors_chart(customers: pd.DataFrame):
    if customers["churn"].nunique() < 2:
        return blank_fig("Filter aktif hanya mencakup satu status churn.")

    feature_labels = {
        "recency_days": "Recency (hari)",
        "frequency": "Frequency (order)",
        "monetary": "CLV Historis ($)",
        "avg_order_value": "Avg Order Value ($)",
        "tenure_days": "Tenure (hari)",
        "total_quantity": "Total Quantity",
    }
    rows = []
    for col, label in feature_labels.items():
        if col in customers.columns and customers[col].nunique() > 1:
            corr = float(customers[col].corr(customers["churn"]))
            if pd.notna(corr):
                rows.append({"feature": label, "corr": corr, "abs_corr": abs(corr)})
    if not rows:
        return blank_fig("Data tidak cukup untuk menghitung korelasi.")

    df_corr = pd.DataFrame(rows).sort_values("abs_corr", ascending=True)
    colors = [T.WARNING if v >= 0 else T.SUCCESS for v in df_corr["corr"]]
    fig = go.Figure(
        go.Bar(
            x=df_corr["corr"],
            y=df_corr["feature"],
            orientation="h",
            marker_color=colors,
            text=[f"{v:+.2f}" for v in df_corr["corr"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Korelasi vs Churn: %{x:+.3f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color=T.LINE, line_width=1.2)
    fig.update_layout(
        xaxis_title="Korelasi Pearson terhadap Churn (+ = lebih rentan churn)",
        yaxis_title="",
        xaxis_range=[-1.05, 1.05],
        showlegend=False,
        bargap=0.35,
    )
    return fig


def churn_comparison_rows(customers: pd.DataFrame) -> list[list[str]]:
    churned = customers[customers["churn"] == 1]
    active = customers[customers["churn"] == 0]

    def fmt(frame: pd.DataFrame, fn):
        return fn(frame) if len(frame) else "-"

    return [
        [
            T.muted("Jumlah Pelanggan"),
            T.strong(fmt(churned, lambda d: T.number(len(d)))),
            T.strong(fmt(active, lambda d: T.number(len(d)))),
        ],
        [
            T.muted("Rata-rata Recency"),
            T.strong(fmt(churned, lambda d: f"{d['recency_days'].mean():,.0f} hari")),
            T.strong(fmt(active, lambda d: f"{d['recency_days'].mean():,.0f} hari")),
        ],
        [
            T.muted("Rata-rata CLV Historis"),
            T.strong(fmt(churned, lambda d: T.money(d["monetary"].mean()))),
            T.strong(fmt(active, lambda d: T.money(d["monetary"].mean()))),
        ],
        [
            T.muted("Rata-rata Frequency"),
            T.strong(fmt(churned, lambda d: f"{d['frequency'].mean():.2f} order")),
            T.strong(fmt(active, lambda d: f"{d['frequency'].mean():.2f} order")),
        ],
        [
            T.muted("Rata-rata AOV"),
            T.strong(fmt(churned, lambda d: T.money(d["avg_order_value"].mean()))),
            T.strong(fmt(active, lambda d: T.money(d["avg_order_value"].mean()))),
        ],
        [
            T.muted("Rata-rata Tenure"),
            T.strong(fmt(churned, lambda d: f"{d['tenure_days'].mean():,.0f} hari")),
            T.strong(fmt(active, lambda d: f"{d['tenure_days'].mean():,.0f} hari")),
        ],
    ]


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------
def render_overview(
    orders: pd.DataFrame,
    customers: pd.DataFrame,
    m: dict,
    raw_orders: pd.DataFrame,
) -> None:
    monthly = (
        orders.groupby("year_month", as_index=False)["revenue"]
        .sum()
        .sort_values("year_month")
    )
    priority = customers[customers["churn"] == 1].sort_values("monetary", ascending=False).head(8)
    if priority.empty:
        priority = customers.nlargest(8, "monetary")
    footer = T.dark_footer(
        f"{len(priority)} pelanggan prioritas",
        "belanja tinggi & berisiko",
        avatars_from(priority),
    )

    raw_total = len(raw_orders)
    lost_orders = int(raw_orders["is_lost_order"].sum()) if raw_total else 0
    lost_rate = lost_orders / raw_total if raw_total else 0.0

    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Tren Pendapatan",
            "Pendapatan bulanan pada periode filter.",
            trend_dark(monthly),
            value=T.money(m["revenue"]),
            value_note="total revenue",
            pill=f"{len(monthly)} bulan",
            footer=footer,
            height=280,
            key="ov_trend",
        )
    with right:
        T.risk_card(
            "Pelanggan Berisiko",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.number(m['churned'])} churn · {T.number(m['hibernating_count'])} hibernating",
            "Prioritas win-back",
        )
        T.lime_card(
            "Rata-rata Order (AOV)",
            T.money(m["aov"]),
            f"{T.number(m['order_count'])} order valid · {T.pct(lost_rate)} order batal/retur ({T.number(lost_orders)} order).",
            "Dari data transaksi aktif",
        )

    T.section_header("Prioritas win-back", "Pelanggan bernilai tinggi yang sudah churn dan perlu dihubungi.")
    rows = []
    for _, row in priority.iterrows():
        status = T.chip("Churn", "danger") if row["churn"] == 1 else T.chip("Aktif", "success")
        rows.append(
            [
                T.muted(str(row["customer_id"])),
                html.escape(str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(f"{row['recency_days']:,.0f} hari"),
                T.strong(T.money(row["monetary"])),
                T.strong(T.number(row["frequency"])),
                status,
            ]
        )
    T.table_panel(
        "Prioritas win-back",
        "Top 8 pelanggan churn dengan CLV historis tertinggi.",
        ["Pelanggan", "Negara", "Segmen", "Recency", "CLV Historis", "Frequency", "Status"],
        rows,
        max_height=360,
        min_width=920,
    )

    T.section_header("Konteks bisnis", "Kategori, pasar, dan metode pembayaran pada periode filter.")
    category = (
        orders.groupby("category", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    country = (
        orders.groupby("country", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    payment = (
        orders.groupby("payment_method", as_index=False)["order_id"]
        .nunique()
        .rename(columns={"order_id": "orders"})
        .sort_values("orders", ascending=False)
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        T.chart_card(
            "Revenue per Kategori",
            "Kategori produk dengan kontribusi terbesar.",
            hbar_light(category, "revenue", "category", T.CHART1, "money", top_n=8),
            height=300,
            key="ov_category",
        )
    with c2:
        T.chart_card(
            "Revenue per Negara",
            "Pasar dengan kontribusi pendapatan terbesar.",
            hbar_light(country, "revenue", "country", T.CHART2, "money", top_n=8),
            height=300,
            key="ov_country",
        )
    with c3:
        T.chart_card(
            "Metode Pembayaran",
            "Jumlah order valid per metode pembayaran.",
            hbar_light(payment, "orders", "payment_method", T.CHART3, "count", top_n=8),
            height=300,
            key="ov_payment",
        )

    T.section_header(
        "Pembatalan, Retur & Demografi",
        "Tingkat order batal/retur (data mentah) serta kontribusi revenue per kelompok usia.",
    )
    cancel_cat = (
        raw_orders.groupby("category", as_index=False)["is_lost_order"]
        .mean()
        .rename(columns={"is_lost_order": "lost_rate"})
        .sort_values("lost_rate", ascending=False)
    )
    age_rev = (
        orders.groupby("age_group", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Tingkat Batal & Retur per Kategori",
            f"Total {T.number(lost_orders)} dari {T.number(raw_total)} order mentah ({T.pct(lost_rate)}) berstatus Cancelled/Returned.",
            hbar_light(cancel_cat, "lost_rate", "category", T.WARNING, "pct", top_n=8),
            height=290,
            key="ov_cancel",
        )
    with right:
        T.chart_card(
            "Revenue per Kelompok Usia",
            "Kontribusi pendapatan valid berdasarkan demografi usia.",
            hbar_light(age_rev, "revenue", "age_group", T.CHART1, "money"),
            height=290,
            key="ov_age",
        )

    top_category = category.iloc[0] if not category.empty else None
    share = (
        float(top_category["revenue"]) / m["revenue"]
        if m["revenue"] and top_category is not None
        else 0.0
    )
    T.insight_box(
        findings=[
            f"Total revenue valid mencapai {T.money(m['revenue'])} dari {T.number(m['order_count'])} order dan {T.number(m['total'])} pelanggan (AOV {T.money(m['aov'])}).",
            f"Kategori {top_category['category'] if top_category is not None else '-'} menyumbang {T.pct(share)} revenue; Champions menyumbang {T.pct(m['champion_share'])} nilai pelanggan.",
            f"Tingkat order batal & retur pada data mentah sangat tinggi ({T.pct(lost_rate)}, atau {T.number(lost_orders)} order) dan churn rate mencapai {T.pct(m['churn_rate'])}.",
        ],
        recommendations=[
            "Pertahankan pelanggan Champions melalui program loyalitas dan penawaran eksklusif.",
            "Audit alur checkout, pengiriman, dan kualitas produk pada kategori dengan tingkat batal/retur tertinggi.",
            "Jalankan kampanye win-back terarah untuk segmen At Risk & Hibernating dengan CLV historis tinggi.",
        ],
        title="Temuan Utama & Rekomendasi — Business Overview",
    )


def render_segmentation(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    segment_revenue = (
        orders.groupby("rfm_segment", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    champions = m["champions"].sort_values("monetary", ascending=False).head(8)
    footer = T.dark_footer(
        "Champions",
        f"{T.pct(m['champion_share'])} nilai pelanggan",
        avatars_from(champions),
    )

    seg_counts = customers["rfm_segment"].value_counts()
    top_seg_name = str(seg_counts.index[0]) if len(seg_counts) else "-"
    top_seg_count = int(seg_counts.iloc[0]) if len(seg_counts) else 0
    top_seg_share = top_seg_count / m["total"] if m["total"] else 0.0

    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Revenue per Segmen",
            "Kontribusi nilai historis tiap segmen.",
            hbar_dark(segment_revenue, "revenue", "rfm_segment", T.LIME, "money"),
            value=T.money(m["revenue"]),
            value_note="total revenue",
            pill=f"{len(segment_revenue)} segmen",
            footer=footer,
            height=300,
            key="seg_revenue",
        )
    with right:
        T.risk_card(
            "Segmen Prioritas",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.money(m['at_risk_revenue'])} revenue historis",
            "At Risk · butuh win-back",
        )
        T.lime_card(
            "Segmen Terbesar",
            short_segment(top_seg_name),
            f"{T.number(top_seg_count)} pelanggan ({T.pct(top_seg_share)} dari total filter).",
            "Berdasarkan populasi aktif",
        )

    T.section_header(
        "Matriks Recency × Frequency",
        "Kepadatan pelanggan pada kombinasi skor R dan F; sel gelap = populasi lebih besar.",
    )
    T.chart_card(
        "Heatmap Recency × Frequency",
        "Gunakan untuk melihat konsentrasi pelanggan pada skor tertentu.",
        heatmap_light(customers),
        height=340,
        key="seg_heatmap",
    )

    T.section_header(
        "Karakteristik & Strategi per Segmen",
        "Ringkasan metrik dan rekomendasi tindakan untuk setiap segmen.",
    )
    segment_table = (
        customers.groupby("rfm_segment")
        .agg(
            customers=("customer_id", "nunique"),
            avg_recency=("recency_days", "mean"),
            avg_clv=("monetary", "mean"),
            churn_rate=("churn", "mean"),
            repeat_rate=("frequency", lambda values: (values > 1).mean()),
        )
        .reset_index()
        .merge(segment_revenue, on="rfm_segment", how="left")
    )
    segment_table["revenue"] = segment_table["revenue"].fillna(0)
    segment_table["strategy"] = segment_table["rfm_segment"].map(SEGMENT_STRATEGY).fillna("-")
    segment_table = segment_table.sort_values("revenue", ascending=False)
    rows = []
    for _, row in segment_table.iterrows():
        rows.append(
            [
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(T.number(row["customers"])),
                T.strong(T.money(row["revenue"])),
                f"{row['avg_recency']:,.0f} hari",
                T.money(row["avg_clv"]),
                T.pct(row["churn_rate"]),
                T.pct(row["repeat_rate"]),
                f'<span class="cell-wrap">{html.escape(str(row["strategy"]))}</span>',
            ]
        )
    T.table_panel(
        "Ringkasan Segmen RFM",
        "Diurutkan berdasarkan kontribusi revenue.",
        ["Segmen", "Customers", "Revenue", "Avg Recency", "Avg CLV", "Churn", "Repeat", "Strategi"],
        rows,
        max_height=460,
        min_width=1120,
    )

    T.insight_box(
        findings=[
            f"Champions ({T.number(m['champions_count'])} pelanggan) menyumbang {T.pct(m['champion_share'])} total nilai pelanggan meskipun porsi populasinya kecil.",
            f"Segmen terbesar pada filter aktif adalah {top_seg_name} ({T.number(top_seg_count)} pelanggan / {T.pct(top_seg_share)}).",
            f"Segmen At Risk ({T.number(m['at_risk_count'])} pelanggan) menyimpan nilai historis {T.money(m['at_risk_revenue'])} namun seluruhnya sudah masuk status churn.",
        ],
        recommendations=[
            "Fokuskan program VIP, early access, dan referral untuk menjaga retensi Champions & Loyal Customers.",
            "Prioritaskan insentif win-back (voucher/diskon personal) ke At Risk terlebih dahulu karena nilai belanjanya jauh lebih tinggi daripada Lost.",
            "Bangun alur onboarding + promo pembelian kedua bagi New Customers & Potential Loyalist sebelum melewati 180 hari.",
        ],
        title="Temuan Utama & Rekomendasi — Segmentasi RFM",
    )


def render_churn(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    segment_churn = (
        customers.groupby("rfm_segment", as_index=False)
        .agg(churn_rate=("churn", "mean"), customers=("customer_id", "nunique"))
        .sort_values("churn_rate", ascending=False)
    )
    at_risk = m["at_risk"].sort_values("monetary", ascending=False).head(8)
    footer = T.dark_footer(
        "At Risk",
        f"{T.money(m['at_risk_revenue'])} revenue historis",
        avatars_from(at_risk),
    )

    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Churn Rate per Segmen",
            "Porsi pelanggan tidak aktif tiap segmen.",
            hbar_dark(segment_churn, "churn_rate", "rfm_segment", T.WARNING, "pct"),
            value=T.pct(m["churn_rate"]),
            value_note="churn rate",
            pill=f"{T.number(m['churned'])} churn",
            footer=footer,
            height=300,
            key="ch_segment",
        )
    with right:
        T.risk_card(
            "Pelanggan Berisiko",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.money(m['revenue_at_risk'])} revenue at risk",
            "Prioritas win-back",
        )
        T.lime_card(
            "Rata-rata Recency",
            f"{m['avg_recency']:,.0f} hari",
            "Batas churn = 180 hari tanpa transaksi.",
            "Semakin tinggi = makin lama tidak aktif",
        )

    country_churn = (
        customers[customers["churn"] == 1]
        .groupby("country", as_index=False)["customer_id"]
        .nunique()
        .rename(columns={"customer_id": "churned"})
        .sort_values("churned", ascending=False)
    )
    age_churn = (
        customers.groupby("age_group", as_index=False)["churn"]
        .mean()
        .rename(columns={"churn": "churn_rate"})
        .sort_values("churn_rate", ascending=False)
    )

    T.section_header(
        "Status & Sebaran Churn",
        "Komposisi status, demografi usia, dan wilayah dengan churn tertinggi.",
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        T.chart_card(
            "Status Pelanggan",
            "Churned vs active; angka tengah = churn rate.",
            donut_status(m),
            height=300,
            key="ch_status",
            legend=True,
        )
    with c2:
        T.chart_card(
            "Churn Rate per Kelompok Usia",
            "Proporsi pelanggan churn di tiap segmen usia.",
            hbar_light(age_churn, "churn_rate", "age_group", T.WARNING, "pct"),
            height=300,
            key="ch_age",
        )
    with c3:
        T.chart_card(
            "Churned per Negara",
            "Wilayah dengan jumlah churn tertinggi.",
            hbar_light(country_churn, "churned", "country", T.CHART1, "count", top_n=8),
            height=300,
            key="ch_country",
        )

    T.section_header(
        "Perbandingan Churn vs Active & Faktor Terkait",
        "Perbandingan profil metrik pelanggan churn vs aktif serta korelasi fitur terhadap churn.",
    )
    left, right = st.columns([1.05, 1.15])
    with left:
        T.table_panel(
            "Perbandingan Pelanggan Churn vs Active",
            "Ringkasan perilaku rata-rata kedua kelompok pada filter aktif.",
            ["Metrik", "Churned (recency > 180h)", "Active (≤ 180h)"],
            churn_comparison_rows(customers),
            max_height=340,
            min_width=420,
        )
    with right:
        T.chart_card(
            "Faktor yang Paling Terkait dengan Churn",
            "Korelasi Pearson fitur perilaku terhadap status churn (recency dominan karena definisi label; fitur lain lemah karena data simulasi).",
            churn_factors_chart(customers),
            height=300,
            key="ch_factors",
        )

    T.section_header(
        "Pelanggan Churn Bernilai Tinggi",
        "Diurutkan berdasarkan CLV historis tertinggi pada pelanggan churn (recency > 180 hari).",
    )
    risk = customers[customers["churn"] == 1].sort_values("monetary", ascending=False).head(25)
    if risk.empty:
        risk = customers.sort_values("monetary", ascending=False).head(25)
    rows = []
    for _, row in risk.iterrows():
        status = T.chip("Churn", "danger") if row["churn"] == 1 else T.chip("Aktif", "success")
        rows.append(
            [
                T.muted(str(row["customer_id"])),
                html.escape(str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(f"{row['recency_days']:,.0f} hari"),
                T.strong(T.money(row["monetary"])),
                T.strong(T.number(row["frequency"])),
                status,
            ]
        )
    T.table_panel(
        "Top 25 Prioritas Win-back",
        "Pelanggan churn dengan kontribusi belanja historis terbesar.",
        ["Pelanggan", "Negara", "Segmen", "Recency", "CLV Historis", "Frequency", "Status"],
        rows,
        max_height=420,
        min_width=920,
    )

    with st.expander("Evaluasi Model ML Churn (XGBoost Classifier — Benchmark Teknis)"):
        st.caption(
            "Model klasifikasi churn dilatih dengan desain time-based cutoff + horizon 180 hari (anti-leakage). "
            "Karena dataset bersifat simulasi/acak, daya pisah model setara baseline (AUC 0.498) sehingga probabilitas "
            "disajikan sebagai benchmark teknis, bukan acuan tunggal prioritas bisnis."
        )
        T.render_table(
            ["Algoritma", "Skema Validasi", "ROC-AUC", "F1-Score", "Interpretasi"],
            [
                [
                    T.strong("XGBoost Classifier"),
                    "Time-based cutoff (horizon 180 hari)",
                    T.strong("0.498"),
                    T.strong("0.806"),
                    "Setara tebak acak (data sintetis); prioritas bisnis gunakan RFM + CLV historis.",
                ]
            ],
            min_width=640,
        )
        st.plotly_chart(
            T.chart_theme(hist_churn(customers), height=240),
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
            key="ch_hist_bench",
        )

    T.insight_box(
        findings=[
            f"Churn rate deskriptif mencapai {T.pct(m['churn_rate'])} ({T.number(m['churned'])} pelanggan) dengan total nilai historis berisiko {T.money(m['revenue_at_risk'])}.",
            f"Champions mencatat churn terendah ({T.pct(m['champion_churn'])}), sedangkan At Risk & Hibernating mencapai 100%.",
            "Pada perbandingan Churn vs Active, faktor pembeda utama adalah jeda waktu beli (Recency), sedangkan AOV dan demografi relatif merata antar kelompok.",
        ],
        recommendations=[
            "Prioritaskan win-back pada Top 25 pelanggan churn dengan CLV historis tertinggi terlebih dahulu agar ROI kampanye maksimal.",
            "Pasang pengingat otomatis (email/push) pada hari ke-90 dan ke-150 sejak transaksi terakhir sebelum pelanggan melewati batas churn 180 hari.",
            "Gunakan pendekatan RFM + CLV historis untuk eksekusi retensi harian sambil mengumpulkan data perilaku nyata (klik, keranjang, komplain) untuk meningkatkan AUC model ML.",
        ],
        title="Temuan Utama & Rekomendasi — Churn & Retensi",
    )


def render_clv(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    clv_segment = (
        customers.groupby("clv_segment", as_index=False)["customer_id"]
        .nunique()
        .rename(columns={"customer_id": "customers"})
    )
    high = m["high"].sort_values("monetary", ascending=False).head(8)
    if high.empty:
        high = customers.nlargest(8, "monetary")
    footer = T.dark_footer(
        "High CLV",
        f"{T.number(m['high_count'])} pelanggan",
        avatars_from(high),
    )

    champ_mult = (m["champions_avg"] / m["avg_clv"]) if m["avg_clv"] else 0.0

    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Konsentrasi CLV",
            "Kurva Pareto nilai pelanggan.",
            pareto_dark(customers),
            value=T.money(m["revenue"]),
            value_note="total revenue",
            pill="Pareto",
            footer=footer,
            height=300,
            key="clv_pareto",
        )
    with right:
        T.risk_card(
            "High CLV",
            T.number(m["high_count"]),
            f"{T.pct(m['high_count'] / m['total'])} dari pelanggan",
            f"Avg {T.money(m['avg_clv'])} · Champions {T.money(m['champions_avg'])}",
            "Fokus retensi bernilai tinggi",
        )
        T.lime_card(
            "Rasio CLV Champions",
            f"{champ_mult:.1f}×",
            f"Champions ({T.money(m['champions_avg'])}) dibanding rata-rata ({T.money(m['avg_clv'])}).",
            "Acuan CLV historis",
        )

    T.section_header(
        "Komposisi, Distribusi & Perbandingan CLV per Segmen",
        "Sebaran segmen nilai, distribusi CLV historis, dan rata-rata CLV tiap segmen RFM.",
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Komposisi Segmen CLV",
            "Low / Medium / High; angka tengah = jumlah High CLV.",
            donut_clv(clv_segment, m["high_count"]),
            height=300,
            key="clv_donut",
            legend=True,
        )
    with right:
        T.chart_card(
            "Distribusi CLV Historis",
            "Sebaran monetary pelanggan (tanpa 1% outlier teratas).",
            hist_clv(customers),
            height=300,
            key="clv_hist",
        )

    seg_clv = (
        customers.groupby("rfm_segment", as_index=False)["monetary"]
        .mean()
        .rename(columns={"monetary": "avg_clv"})
        .sort_values("avg_clv", ascending=False)
    )
    T.chart_card(
        "Rata-rata CLV Historis per Segmen RFM",
        "Perbandingan langsung nilai belanja rata-rata pelanggan bernilai tinggi vs rendah.",
        hbar_light(seg_clv, "avg_clv", "rfm_segment", T.CHART2, "money"),
        height=300,
        key="clv_by_segment",
    )

    T.section_header(
        "Top Customer berdasarkan CLV Historis",
        "Pelanggan yang perlu diprioritaskan untuk retensi.",
    )
    top = customers.sort_values("monetary", ascending=False).head(25)
    rows = []
    for _, row in top.iterrows():
        prob = row["churn_probability"]
        predicted = row["clv_predicted"]
        rows.append(
            [
                T.muted(str(row["customer_id"])),
                html.escape(str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(T.number(row["frequency"])),
                T.strong(T.money(row["monetary"])),
                T.money(predicted) if pd.notna(predicted) else "-",
                T.strong(f"{prob:.2f}" if pd.notna(prob) else "-"),
            ]
        )
    T.table_panel(
        "Top 25 Pelanggan",
        "Diurutkan berdasarkan CLV historis.",
        ["Pelanggan", "Negara", "Segmen", "Frequency", "CLV Historis", "CLV Prediksi", "Prob. Churn"],
        rows,
        max_height=420,
        min_width=1000,
    )

    with st.expander("Evaluasi Model ML CLV (XGBoost 2-Stage — Benchmark Teknis)"):
        st.caption(
            "Model CLV prediktif 180 hari menggunakan pendekatan 2 tahap: P(active) × E[revenue | active]. "
            "Hasil evaluasi menunjukkan RMSE model belum mengalahkan baseline rata-rata karena sifat acak dataset sintetis."
        )
        T.render_table(
            ["Model", "Active AUC", "RMSE", "R²", "Keterangan"],
            [
                [
                    T.muted("Baseline (Mean)"),
                    "-",
                    T.strong("563.17"),
                    "0.000",
                    "Acuan rata-rata historis",
                ],
                [
                    T.strong("XGBoost 2-Stage CLV"),
                    T.strong("0.487"),
                    T.strong("571.93"),
                    T.strong("-0.031"),
                    "Belum melampaui baseline; gunakan CLV historis sebagai acuan utama.",
                ],
            ],
            min_width=640,
        )

    T.insight_box(
        findings=[
            f"Rata-rata CLV historis seluruh pelanggan sebesar {T.money(m['avg_clv'])}, dengan Champions mencapai {T.money(m['champions_avg'])} ({champ_mult:.1f}× rata-rata) dibanding Lost ({T.money(m['lost_avg'])}).",
            f"Hanya {T.number(m['high_count'])} pelanggan ({T.pct(m['high_count'] / m['total'])}) yang masuk kategori High pada segmen CLV prediktif (rata-rata prediksi {T.money(m['avg_pred'])}).",
            "Kurva Pareto dan perbandingan CLV antar segmen menunjukkan konsentrasi pendapatan yang kuat pada kelompok kecil pelanggan bernilai tinggi.",
        ],
        recommendations=[
            "Jadikan CLV historis (monetary) dan segmen RFM sebagai dasar alokasi anggaran retensi, bukan skor CLV prediksi semata.",
            "Berikan layanan prioritas dan program retensi khusus untuk Top 25 pelanggan serta segmen Champions.",
            "Dorong upsell & cross-sell produk bernilai lebih tinggi kepada Loyal Customers agar naik ke tier Champions.",
        ],
        title="Temuan Utama & Rekomendasi — Customer Lifetime Value (CLV)",
    )


def render_pelanggan(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    options = customers.sort_values("monetary", ascending=False)["customer_id"].tolist()
    with T.panel("Pilih Pelanggan", "Telusuri profil dan riwayat transaksi per pelanggan."):
        selected = st.selectbox("Pilih Customer ID", options, index=0, label_visibility="collapsed")
    customer = customers[customers["customer_id"] == selected].iloc[0]
    customer_orders = orders[orders["customer_id"] == selected].sort_values(
        "order_date", ascending=False
    )

    prob = customer["churn_probability"]
    predicted = customer["clv_predicted"]
    T.kpi_strip(
        [
            {"label": "CLV HISTORIS", "value": T.money(customer["monetary"]), "note": "monetary historis", "tone": "success"},
            {"label": "FREQUENCY", "value": T.number(customer["frequency"]), "note": "jumlah order"},
            {"label": "RECENCY", "value": f"{customer['recency_days']:,.0f} hari", "note": "sejak transaksi terakhir"},
            {"label": "PROB. CHURN", "value": f"{prob:.2f}" if pd.notna(prob) else "-", "note": "benchmark model", "tone": "warning"},
        ]
    )

    profile_rows = [
        [T.muted("Customer ID"), html.escape(str(customer["customer_id"]))],
        [T.muted("Gender"), html.escape(str(customer["gender"]))],
        [T.muted("Age Group"), html.escape(str(customer["age_group"]))],
        [T.muted("Negara"), html.escape(str(customer["country"]))],
        [T.muted("Segmen RFM"), T.segment_chip(str(customer["rfm_segment"]))],
        [T.muted("Skor R / F / M"), f"{customer['r_score']} / {customer['f_score']} / {customer['m_score']}"],
        [T.muted("Segmen CLV (prediktif)"), T.chip(str(customer["clv_segment"]), {"High": "success", "Medium": "lime", "Low": "gray"}.get(str(customer["clv_segment"]), "gray"))],
        [T.muted("Status"), T.chip("Churn", "danger") if customer["churn"] == 1 else T.chip("Active", "success")],
        [T.muted("CLV Prediksi (benchmark)"), T.money(predicted) if pd.notna(predicted) else "-"],
        [T.muted("Kategori Dominan"), html.escape(str(customer["dominant_category"]))],
    ]

    left, right = st.columns([1, 1.45])
    with left:
        T.section_header("Profil Pelanggan", "Atribut utama pelanggan terpilih.")
        with T.panel("Detail Profil", f"Customer {selected} · segmen CLV mengikuti prediksi (benchmark)."):
            T.render_table(["Atribut", "Nilai"], profile_rows, max_height=420, min_width=320)
    with right:
        T.section_header(
            "Riwayat Transaksi",
            f"{len(customer_orders)} order ditemukan untuk {selected}.",
        )
        history = customer_orders[
            ["order_id", "order_date", "product_name", "category", "quantity", "revenue", "order_status", "payment_method"]
        ].copy()
        history["order_date"] = history["order_date"].dt.strftime("%Y-%m-%d")
        with T.panel("Transaksi Pelanggan", "Riwayat order terbaru."):
            st.dataframe(
                history,
                width="stretch",
                hide_index=True,
                height=360,
                column_config={
                    "order_id": "Order ID",
                    "order_date": "Tanggal",
                    "product_name": "Produk",
                    "category": "Kategori",
                    "quantity": st.column_config.NumberColumn("Qty", format="%d"),
                    "revenue": st.column_config.NumberColumn("Revenue", format="$%d"),
                    "order_status": "Status",
                    "payment_method": "Pembayaran",
                },
            )

    T.section_header(
        "Daftar Pelanggan pada Filter Aktif",
        "Gunakan pencarian dan tabel untuk eksplorasi serta drill-down manual.",
    )
    detail = customers[
        [
            "customer_id",
            "gender",
            "age_group",
            "country",
            "rfm_segment",
            "frequency",
            "monetary",
            "recency_days",
            "churn",
            "churn_probability",
            "clv_predicted",
            "clv_segment",
        ]
    ].sort_values("monetary", ascending=False)
    query = st.text_input("Cari Customer ID", placeholder="Contoh: CUST1000")
    if query:
        detail = detail[detail["customer_id"].str.contains(query, case=False, na=False)]
    st.caption(f"{len(detail):,} pelanggan ditampilkan.")
    st.dataframe(
        detail,
        width="stretch",
        hide_index=True,
        height=380,
        column_config={
            "customer_id": "Customer ID",
            "gender": "Gender",
            "age_group": "Age Group",
            "country": "Negara",
            "rfm_segment": "Segmen RFM",
            "frequency": st.column_config.NumberColumn("Frequency", format="%d"),
            "monetary": st.column_config.NumberColumn("CLV Historis", format="$%.0f"),
            "recency_days": st.column_config.NumberColumn("Recency (hari)", format="%.0f"),
            "churn": st.column_config.NumberColumn("Churn (0/1)", format="%d"),
            "churn_probability": st.column_config.ProgressColumn(
                "Prob. Churn", format="%.2f", min_value=0.0, max_value=1.0
            ),
            "clv_predicted": st.column_config.NumberColumn("CLV Prediksi", format="$%.0f"),
            "clv_segment": "Segmen CLV",
        },
    )


# ---------------------------------------------------------------------------
# App shell
# ---------------------------------------------------------------------------
def render_filter_row(min_date, max_date, countries, categories) -> None:
    left, right = st.columns([0.82, 0.18], vertical_alignment="center")
    with left:
        st.pills(
            "Segmen",
            ["Semua"] + SEGMENT_ORDER,
            selection_mode="single",
            format_func=short_segment,
            key="segment_filter",
            label_visibility="collapsed",
            width="stretch",
        )
    with right:
        with st.popover("Filter", icon=":material/tune:", use_container_width=True):
            st.date_input(
                "Rentang tanggal",
                min_value=min_date,
                max_value=max_date,
                key="filter_date",
            )
            st.multiselect(
                "Negara",
                countries,
                key="filter_countries",
                placeholder="Semua negara",
            )
            st.multiselect(
                "Kategori produk",
                categories,
                key="filter_categories",
                placeholder="Semua kategori",
            )


def main() -> None:
    orders, _, _, _ = D.load_data()
    raw_orders = D.load_raw_orders()
    min_date = orders["order_date"].min().date()
    max_date = orders["order_date"].max().date()
    countries = sorted(orders["country"].dropna().unique().tolist())
    categories = sorted(orders["category"].dropna().unique().tolist())

    st.session_state.setdefault("nav", "Ringkasan")
    st.session_state.setdefault("segment_filter", "Semua")
    st.session_state.setdefault("filter_date", (min_date, max_date))
    st.session_state.setdefault("filter_countries", [])
    st.session_state.setdefault("filter_categories", [])

    nav_cols = st.columns([0.18, 0.64, 0.18], vertical_alignment="center")
    with nav_cols[0]:
        T.brand_mark("Ecometrics")
    with nav_cols[1]:
        page = st.pills(
            "Navigasi",
            NAV_OPTIONS,
            selection_mode="single",
            key="nav",
            label_visibility="collapsed",
            width="stretch",
        )
    with nav_cols[2]:
        T.nav_meta("Snapshot 24 Agu 2025")
    st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)
    page = page or st.session_state.get("nav", "Ringkasan")

    selected_segment = st.session_state.get("segment_filter", "Semua")
    date_range = st.session_state.get("filter_date", (min_date, max_date))
    selected_countries = st.session_state.get("filter_countries", [])
    selected_categories = st.session_state.get("filter_categories", [])
    segment_filter = [] if selected_segment in (None, "Semua") else [selected_segment]

    filtered = D.apply_filters(
        orders, date_range, selected_countries, selected_categories, segment_filter
    )
    raw_filtered = D.filter_raw_orders(
        raw_orders, date_range, selected_countries, selected_categories
    )

    if filtered.empty:
        st.warning("Tidak ada data untuk kombinasi filter ini. Silakan longgarkan filter.")
        render_filter_row(min_date, max_date, countries, categories)
        return

    customers = D.customer_frame(filtered)
    m = compute_metrics(filtered, customers)

    if page == "Ringkasan":
        title = "Retensi pelanggan"
        subtitle = "Ringkasan RFM, churn, dan CLV untuk prioritas retensi."
        gauge = m["repeat_rate"] * 100
        gauge_label = "REPEAT"
        gauge_note = f"{T.number(m['repeat'])} pelanggan kembali order"
        gauge_tone = "success"
        kpis = [
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata"},
            {"label": "PENDAPATAN", "value": T.money(m["revenue"]), "note": f"CLV rata-rata {T.money(m['avg_clv'])}"},
            {"label": "AT RISK", "value": T.number(m["at_risk_count"]), "note": f"{T.pct(m['at_risk_count'] / m['total'])} dari total", "tone": "warning"},
            {"label": "CHURN", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} sudah berhenti", "tone": "danger"},
        ]
    elif page == "Segmentasi":
        title = "Segmentasi pelanggan"
        subtitle = "Peta segmen RFM dan prioritas tindakan."
        gauge = (m["champions_count"] / m["total"] * 100) if m["total"] else 0.0
        gauge_label = "CHAMPIONS"
        gauge_note = f"{T.pct(m['champion_share'])} nilai pelanggan"
        gauge_tone = "success"
        kpis = [
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata"},
            {"label": "REPEAT RATE", "value": T.pct(m["repeat_rate"]), "note": f"{T.number(m['repeat'])} pelanggan repeat"},
            {"label": "CHAMPIONS", "value": T.number(m["champions_count"]), "note": f"{T.pct(m['champion_share'])} nilai pelanggan", "tone": "success"},
            {"label": "AVG CLV", "value": T.money(m["avg_clv"]), "note": "monetary historis"},
        ]
    elif page == "Churn":
        title = "Churn & retensi"
        subtitle = "Siapa yang berisiko, di mana, dan apa tindakannya."
        gauge = m["churn_rate"] * 100
        gauge_label = "CHURN"
        gauge_note = f"{T.number(m['churned'])} pelanggan sudah berhenti"
        gauge_tone = "warning"
        kpis = [
            {"label": "CHURN RATE", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} pelanggan", "tone": "warning"},
            {"label": "AT RISK", "value": T.number(m["at_risk_count"]), "note": f"{T.pct(m['at_risk_count'] / m['total'])} dari total", "tone": "danger"},
            {"label": "REVENUE AT RISK", "value": T.money(m["revenue_at_risk"]), "note": "nilai historis pelanggan churn", "tone": "warning"},
            {"label": "CHAMPIONS CHURN", "value": T.pct(m["champion_churn"]), "note": "terendah antar segmen", "tone": "success"},
        ]
    elif page == "CLV":
        title = "Nilai pelanggan"
        subtitle = "Konsentrasi CLV dan pelanggan bernilai tinggi."
        gauge = (m["high_count"] / m["total"] * 100) if m["total"] else 0.0
        gauge_label = "HIGH CLV"
        gauge_note = f"{T.number(m['high_count'])} pelanggan High CLV"
        gauge_tone = "success"
        kpis = [
            {"label": "AVG HISTORIS", "value": T.money(m["avg_clv"]), "note": "monetary aktual"},
            {"label": "AVG PREDIKSI", "value": T.money(m["avg_pred"]), "note": "benchmark model"},
            {"label": "HIGH CLV", "value": T.number(m["high_count"]), "note": f"{T.pct(m['high_count'] / m['total'])} dari pelanggan", "tone": "success"},
            {"label": "CHAMPIONS CLV", "value": T.money(m["champions_avg"]), "note": f"Lost {T.money(m['lost_avg'])}"},
        ]
    else:
        title = "Profil pelanggan"
        subtitle = "Telusuri profil dan riwayat transaksi per pelanggan."
        gauge = m["repeat_rate"] * 100
        gauge_label = "REPEAT"
        gauge_note = f"{T.number(m['repeat'])} pelanggan kembali order"
        gauge_tone = "success"
        kpis = [
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata"},
            {"label": "REPEAT RATE", "value": T.pct(m["repeat_rate"]), "note": f"{T.number(m['repeat'])} pelanggan repeat"},
            {"label": "AVG CLV", "value": T.money(m["avg_clv"]), "note": "monetary historis"},
            {"label": "CHURN RATE", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} pelanggan", "tone": "warning"},
        ]

    T.page_header(
        title=title,
        subtitle=subtitle,
        eyebrow="PROJECT 2 · BI 2026",
        gauge_value=gauge,
        gauge_label=gauge_label,
        gauge_note=gauge_note,
        gauge_tone=gauge_tone,
    )
    T.kpi_strip(kpis)
    render_filter_row(min_date, max_date, countries, categories)

    if page == "Ringkasan":
        render_overview(filtered, customers, m, raw_filtered)
    elif page == "Segmentasi":
        render_segmentation(filtered, customers, m)
    elif page == "Churn":
        render_churn(filtered, customers, m)
    elif page == "CLV":
        render_clv(filtered, customers, m)
    else:
        render_pelanggan(filtered, customers, m)

    T.note(
        "Sumber: ecommerce_dataset_10000.csv (data simulasi). Order valid mengecualikan status "
        "Cancelled dan Returned. Snapshot data: 24 Agustus 2025. Label churn = recency > 180 hari; "
        "churn_probability dan clv_predicted hanya benchmark karena model tidak lebih baik dari "
        "baseline. Gunakan monetary (CLV historis) sebagai acuan keputusan."
    )


if __name__ == "__main__":
    main()
