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
    initial_sidebar_state="expanded",
)

T.inject_css()

NAV_OPTIONS = ["Ringkasan", "Segmentasi", "Churn", "CLV", "Pelanggan"]

NAV_GROUPS = [
    (
        "Halaman 1 · Overview",
        [
            {"value": "Ringkasan", "label": "Business Overview", "icon": "space_dashboard"},
        ],
    ),
    (
        "Halaman 2 · Analytics & Insights",
        [
            {"value": "Segmentasi", "label": "Segmentasi RFM", "icon": "groups"},
            {"value": "Churn", "label": "Churn & Retensi", "icon": "trending_down"},
            {"value": "CLV", "label": "Customer Value", "icon": "diamond"},
            {"value": "Pelanggan", "label": "Pelanggan", "icon": "person"},
        ],
    ),
]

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


def trend_white(series: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=series["period"],
            y=series["revenue"],
            mode="lines",
            line=dict(color=T.CHART1, width=2.6, shape="spline"),
            fill="tozeroy",
            fillcolor="rgba(111,154,78,0.16)",
            hovertemplate="%{x}<br>%{y:$,.0f}<extra></extra>",
        )
    )
    if len(series):
        last_x = series["period"].iloc[-1]
        last_y = float(series["revenue"].iloc[-1])
        fig.add_trace(
            go.Scatter(
                x=[last_x],
                y=[last_y],
                mode="markers",
                marker=dict(color=T.FOREST, size=9, line=dict(color=T.WHITE, width=2)),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_annotation(
            x=last_x,
            y=last_y,
            text=T.money(last_y),
            showarrow=False,
            yshift=16,
            font=dict(color=T.FOREST, size=11, family="Manrope"),
            bgcolor="rgba(255,255,255,0.92)",
            bordercolor=T.LINE,
            borderwidth=1,
            borderpad=4,
        )
    fig.update_layout(showlegend=False)
    return fig


def trend_series(orders: pd.DataFrame, granularity: str) -> pd.DataFrame:
    data = orders.copy()
    if granularity == "Tahunan":
        data["period"] = data["order_date"].dt.year.astype(str)
    elif granularity == "Kuartalan":
        data["period"] = data["order_date"].dt.to_period("Q").astype(str)
    else:
        data["period"] = data["order_date"].dt.to_period("M").astype(str)
    return (
        data.groupby("period", as_index=False)["revenue"]
        .sum()
        .sort_values("period")
    )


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


def segment_counts_bar(customers: pd.DataFrame):
    counts = (
        customers.groupby("rfm_segment", as_index=False)["customer_id"]
        .nunique()
        .rename(columns={"customer_id": "customers"})
        .sort_values("customers", ascending=False)
    )
    if counts.empty:
        return blank_fig()
    fig = px.bar(counts, x="rfm_segment", y="customers", text="customers")
    fig.update_traces(
        marker_color=[T.SEGMENT_COLOR.get(s, T.CHART1) for s in counts["rfm_segment"]],
        texttemplate="%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=10, color=T.INK),
    )
    fig.update_layout(xaxis_title="", yaxis_title="Pelanggan", bargap=0.4, showlegend=False)
    fig.update_xaxes(tickangle=-20)
    top = float(counts["customers"].max())
    fig.update_yaxes(range=[0, top * 1.18 if top else 1])
    return fig


def churn_metrics_compare(customers: pd.DataFrame):
    if customers.empty or customers["churn"].nunique() < 2:
        return blank_fig()
    grouped = (
        customers.groupby("churn")
        .agg(
            recency=("recency_days", "mean"),
            frequency=("frequency", "mean"),
            monetary=("monetary", "mean"),
            tenure=("tenure_days", "mean"),
        )
        .reindex([0, 1])
    )
    if grouped.isna().any().any():
        return blank_fig()
    labels = ["Recency", "Frequency", "Monetary", "Tenure"]
    keys = ["recency", "frequency", "monetary", "tenure"]
    active = grouped.loc[0]
    churned = grouped.loc[1]

    def facts(row) -> list[str]:
        return [
            f"{row['recency']:.0f} hari",
            f"{row['frequency']:.2f}",
            T.money(row["monetary"]),
            f"{row['tenure']:.0f} hari",
        ]

    active_idx = [100.0] * len(keys)
    churn_idx = [
        (float(churned[k]) / float(active[k]) * 100) if active[k] else 0.0 for k in keys
    ]
    fig = go.Figure()
    fig.add_bar(
        name="Aktif",
        x=labels,
        y=active_idx,
        marker_color=T.SUCCESS,
        customdata=facts(active),
        hovertemplate="%{x} · Aktif<br>%{customdata}<extra></extra>",
    )
    fig.add_bar(
        name="Churn",
        x=labels,
        y=churn_idx,
        marker_color=T.DANGER,
        customdata=facts(churned),
        hovertemplate="%{x} · Churn<br>%{customdata}<extra></extra>",
    )
    fig.update_layout(
        barmode="group",
        yaxis_title="Indeks (Aktif = 100)",
        legend=dict(orientation="h", y=1.14, x=0),
        bargap=0.35,
        bargroupgap=0.12,
    )
    fig.add_hline(y=100, line_dash="dot", line_color=T.LINE_STRONG, line_width=1)
    return fig


def churn_corr_bar(customers: pd.DataFrame):
    features = {
        "Tenure": "tenure_days",
        "Frequency": "frequency",
        "Total qty": "total_quantity",
        "Monetary": "monetary",
        "Avg order value": "avg_order_value",
    }
    available = {label: col for label, col in features.items() if col in customers.columns}
    if customers.empty or not available:
        return blank_fig()
    data = customers[list(available.values()) + ["churn"]].copy()
    corr = data.corr(numeric_only=True)["churn"].drop(labels=["churn"], errors="ignore")
    label_of = {col: label for label, col in available.items()}
    corr.index = [label_of.get(idx, idx) for idx in corr.index]
    corr = corr.sort_values()
    if corr.empty:
        return blank_fig()
    colors = [T.CHART1 if value < 0 else T.EMBER for value in corr.values]
    fig = go.Figure(
        go.Bar(
            x=corr.values,
            y=corr.index,
            orientation="h",
            marker_color=colors,
            text=[f"{value:+.2f}" for value in corr.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:+.3f}<extra></extra>",
        )
    )
    fig.update_layout(
        xaxis_title="Korelasi vs churn",
        yaxis_title="",
        showlegend=False,
        bargap=0.4,
    )
    max_abs = float(max(abs(corr.min()), abs(corr.max())))
    limit = max(0.1, max_abs * 1.4)
    fig.update_xaxes(range=[-limit, limit])
    fig.add_vline(x=0, line_color=T.LINE_STRONG, line_width=1)
    return fig


def clv_revenue_bar(customers: pd.DataFrame):
    if customers.empty:
        return blank_fig()
    order = ["High", "Medium", "Low"]
    revenue = (
        customers.groupby("clv_segment", as_index=False)["monetary"]
        .sum()
        .rename(columns={"monetary": "revenue"})
    )
    revenue["clv_segment"] = pd.Categorical(
        revenue["clv_segment"], categories=order, ordered=True
    )
    revenue = revenue.sort_values("clv_segment")
    if revenue.empty:
        return blank_fig()
    color_map = {"High": T.SUCCESS, "Medium": T.CHART1, "Low": T.MUTED}
    fig = px.bar(revenue, x="clv_segment", y="revenue", text="revenue")
    fig.update_traces(
        marker_color=[color_map.get(str(s), T.CHART1) for s in revenue["clv_segment"]],
        texttemplate="$%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=10, color=T.INK),
    )
    fig.update_layout(
        xaxis_title="",
        yaxis_title="Revenue historis",
        showlegend=False,
        bargap=0.45,
    )
    top = float(revenue["revenue"].max())
    fig.update_yaxes(range=[0, top * 1.18 if top else 1])
    return fig


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------
def render_overview(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    gran_options = ["Bulanan", "Kuartalan", "Tahunan"]
    gran = st.session_state.get("trend_gran", "Bulanan")
    if gran not in gran_options:
        gran = "Bulanan"
    series = trend_series(orders, gran)
    priority = customers[customers["churn"] == 1].sort_values("monetary", ascending=False).head(8)
    if priority.empty:
        priority = customers.nlargest(8, "monetary")

    def _gran_control() -> None:
        st.pills(
            "Granularitas",
            gran_options,
            key="trend_gran",
            label_visibility="collapsed",
            width="content",
        )

    left, right = st.columns([1.55, 1])
    with left:
        T.chart_card(
            "Tren Pendapatan",
            f"Pendapatan {gran.lower()} pada periode filter.",
            trend_white(series),
            height=250,
            key="ov_trend",
            control=_gran_control,
        )
    with right:
        T.risk_card(
            "Pelanggan Berisiko",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.number(m['churned'])} churn · {T.number(m['hibernating_count'])} hibernating",
        )
        T.lime_card(
            "Rekomendasi Siap Kirim",
            str(len(SEGMENT_STRATEGY)),
            "Aturan rekomendasi untuk tiap segmen dan status churn.",
        )

    T.section_header("Prioritas win-back", "Pelanggan bernilai tinggi yang perlu dihubungi.")
    rows = []
    for _, row in priority.iterrows():
        prob = row["churn_probability"]
        status = T.chip("Tinggi", "danger") if pd.notna(prob) and prob >= 0.7 else T.chip("Sedang", "warning")
        rows.append(
            [
                T.avatar_cell(str(row["customer_id"]), str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(f"{row['recency_days']:,.0f} hari"),
                T.strong(T.money(row["monetary"])),
                T.strong(f"{prob:.2f}" if pd.notna(prob) else "-"),
                status,
            ]
        )
    T.table_panel(
        "Top 8 pelanggan berisiko",
        "Top 8 pelanggan bernilai tinggi dengan risiko churn.",
        ["Pelanggan", "Segmen", "Recency", "CLV Historis", "Prob. Churn", "Status"],
        rows,
        max_height=360,
        min_width=980,
        key="ov_winback",
    )

    T.section_header("Konteks bisnis", "Kategori dan pasar utama pada periode filter.")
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
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Revenue per Kategori",
            "Kategori produk dengan kontribusi terbesar.",
            hbar_light(category, "revenue", "category", T.CHART1, "money", top_n=8),
            height=300,
            key="ov_category",
        )
    with right:
        T.chart_card(
            "Revenue per Negara",
            "Pasar dengan kontribusi pendapatan terbesar.",
            hbar_light(country, "revenue", "country", T.CHART2, "money", top_n=8),
            height=300,
            key="ov_country",
        )

    top_category = category.iloc[0] if not category.empty else None
    share = (
        float(top_category["revenue"]) / m["revenue"]
        if m["revenue"] and top_category is not None
        else 0.0
    )
    T.note(
        f"Revenue {T.money(m['revenue'])} berasal dari {T.number(m['order_count'])} order "
        f"dan {T.number(m['total'])} pelanggan. Kategori "
        f"{top_category['category'] if top_category is not None else '-'} mendominasi "
        f"{T.pct(share)} revenue; Champions menyumbang {T.pct(m['champion_share'])} nilai. "
        "Rekomendasi: pertahankan Champions, jalankan win-back untuk At Risk/Hibernating, "
        "dan dorong pembelian kedua New Customers."
    )


def render_segmentation(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    segment_revenue = (
        orders.groupby("rfm_segment", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Revenue per Segmen",
            "Kontribusi nilai historis tiap segmen.",
            hbar_dark(segment_revenue, "revenue", "rfm_segment", T.LIME, "money"),
            value=T.money(m["revenue"]),
            value_note="total revenue",
            pill="8 segmen",
            height=300,
            key="seg_revenue",
        )
    with right:
        T.risk_card(
            "Segmen Prioritas",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.money(m['at_risk_revenue'])} revenue historis",
        )
        T.lime_card(
            "Aturan Strategi",
            str(len(SEGMENT_STRATEGY)),
            "Rekomendasi untuk setiap segmen dan status churn.",
        )

    T.section_header(
        "Distribusi Pelanggan per Segmen",
        "Jumlah pelanggan pada setiap segmen RFM.",
    )
    T.chart_card(
        "Jumlah Pelanggan per Segmen",
        "Segmen terbesar menunjukkan ukuran basis pelanggan.",
        segment_counts_bar(customers),
        height=300,
        key="seg_counts",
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
        key="seg_summary",
    )

    T.note(
        f"Champions ({T.number(m['champions_count'])} customer) menyumbang "
        f"{T.pct(m['champion_share'])} nilai pelanggan. Hibernating "
        f"({T.number(m['hibernating_count'])} customer) adalah segmen besar yang sudah dorman, "
        f"sedangkan At Risk ({T.number(m['at_risk_count'])} customer) memiliki nilai historis "
        f"{T.money(m['at_risk_revenue'])} tetapi seluruhnya churn. Rekomendasi: retensi dan "
        "upsell Champions/Loyal, win-back Hibernating/At Risk, dan onboarding terarah untuk New Customers."
    )


def render_churn(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    segment_churn = (
        customers.groupby("rfm_segment", as_index=False)
        .agg(churn_rate=("churn", "mean"), customers=("customer_id", "nunique"))
        .sort_values("churn_rate", ascending=False)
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
            height=300,
            key="ch_segment",
        )
    with right:
        T.risk_card(
            "Pelanggan Berisiko",
            T.number(m["at_risk_count"]),
            f"{T.pct(m['at_risk_count'] / m['total'])} dari total",
            f"{T.money(m['revenue_at_risk'])} revenue at risk",
        )
        T.lime_card(
            "Rekomendasi Win-back",
            str(len(SEGMENT_STRATEGY)),
            "Prioritaskan At Risk & Hibernating dengan insentif kuat.",
        )

    country_churn = (
        customers[customers["churn"] == 1]
        .groupby("country", as_index=False)["customer_id"]
        .nunique()
        .rename(columns={"customer_id": "churned"})
        .sort_values("churned", ascending=False)
    )

    T.section_header(
        "Status & Sebaran Churn",
        "Komposisi status, probabilitas model, dan wilayah dengan churn tertinggi.",
    )
    left, right = st.columns([1, 1])
    with left:
        active = max(0, m["total"] - m["churned"])
        T.donut_card(
            "Status Pelanggan",
            "Churn vs aktif; angka tengah = churn rate.",
            ["Aktif", "Churn"],
            [active, m["churned"]],
            [T.SUCCESS, T.DANGER],
            center_value=T.pct(m["churn_rate"]),
            center_label="CHURN",
            key="ch_status",
        )
    with right:
        T.chart_card(
            "Probabilitas Churn",
            "Distribusi skor model (benchmark).",
            hist_churn(customers),
            height=270,
            key="ch_hist",
        )
    T.chart_card(
        "Churned per Negara",
        "Wilayah dengan jumlah churn tertinggi.",
        hbar_light(country_churn, "churned", "country", T.CHART1, "count", top_n=8),
        height=280,
        key="ch_country",
    )

    T.section_header(
        "Profil & Faktor Churn",
        "Perbandingan metrik churn vs aktif serta fitur yang berkaitan dengan churn.",
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Churn vs Aktif (indeks)",
            "Aktif = 100; angka aktual pada tooltip.",
            churn_metrics_compare(customers),
            height=300,
            key="ch_compare",
            legend=True,
        )
    with right:
        T.chart_card(
            "Faktor Terkait Churn",
            "Korelasi Pearson; recency dikecualikan karena definisi churn.",
            churn_corr_bar(customers),
            height=300,
            key="ch_corr",
        )

    T.section_header(
        "Pelanggan Berisiko Tinggi",
        "Diurutkan berdasarkan probabilitas churn dari model (benchmark).",
    )
    risk = customers.sort_values("churn_probability", ascending=False).head(25)
    rows = []
    for _, row in risk.iterrows():
        prob = row["churn_probability"]
        status = T.chip("Tinggi", "danger") if pd.notna(prob) and prob >= 0.7 else T.chip("Sedang", "warning")
        rows.append(
            [
                T.avatar_cell(str(row["customer_id"]), str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(f"{row['recency_days']:,.0f} hari"),
                T.strong(f"{prob:.2f}" if pd.notna(prob) else "-"),
                T.strong(T.money(row["monetary"])),
                status,
            ]
        )
    T.table_panel(
        "Top 25 Pelanggan Berisiko",
        "Prioritas win-back berdasarkan skor model.",
        ["Pelanggan", "Segmen", "Recency", "Prob. Churn", "CLV Historis", "Status"],
        rows,
        max_height=420,
        min_width=980,
        key="churn_top",
    )

    T.note(
        f"Churn rate {T.pct(m['churn_rate'])} (recency > 180 hari). Champions mencatat churn "
        f"terendah ({T.pct(m['champion_churn'])}), sementara At Risk, Hibernating, Potential "
        "Loyalist, dan Need Attention mencapai 100%. Rekomendasi: prioritaskan Loyal Customers "
        "yang mulai tidak aktif, jalankan reaktivasi bertahap untuk At Risk/Hibernating, dan "
        "tinjau ulang definisi churn agar mempertimbangkan nilai pelanggan."
    )


def render_clv(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    clv_segment = (
        customers.groupby("clv_segment", as_index=False)["customer_id"]
        .nunique()
        .rename(columns={"customer_id": "customers"})
    )
    left, right = st.columns([1.55, 1])
    with left:
        T.dark_feature_card(
            "Konsentrasi CLV",
            "Kurva Pareto nilai pelanggan.",
            pareto_dark(customers),
            value=T.money(m["revenue"]),
            value_note="total revenue",
            pill="Pareto",
            height=300,
            key="clv_pareto",
        )
    with right:
        T.risk_card(
            "High CLV",
            T.number(m["high_count"]),
            f"{T.pct(m['high_count'] / m['total'])} dari pelanggan",
            f"Avg {T.money(m['avg_clv'])} · Champions {T.money(m['champions_avg'])}",
            "Butuh retensi",
        )
        T.lime_card(
            "Rekomendasi CLV",
            str(len(SEGMENT_STRATEGY)),
            "Fokus retensi High CLV & Champions.",
        )

    T.section_header(
        "Komposisi & Distribusi CLV",
        "Sebaran segmen nilai dan distribusi CLV historis.",
    )
    left, right = st.columns(2)
    with left:
        seg_counts = dict(zip(clv_segment["clv_segment"], clv_segment["customers"]))
        clv_order = ["High", "Medium", "Low"]
        T.donut_card(
            "Komposisi Segmen CLV",
            "Low / Medium / High; nilai tengah = High CLV.",
            clv_order,
            [seg_counts.get(k, 0) for k in clv_order],
            [T.SUCCESS, T.WARNING, T.CHART1],
            center_value=T.number(m["high_count"]),
            center_label="HIGH CLV",
            key="clv_donut",
            height=280,
        )
    with right:
        T.chart_card(
            "Distribusi CLV Historis",
            "Sebaran monetary pelanggan (tanpa 1% outlier teratas).",
            hist_clv(customers),
            height=280,
            key="clv_hist",
        )

    T.section_header(
        "Kontribusi Revenue per Segmen CLV",
        "Porsi revenue historis yang disumbang tiap segmen nilai.",
    )
    T.chart_card(
        "Revenue per Segmen CLV",
        "Total monetary historis per segmen High / Medium / Low.",
        clv_revenue_bar(customers),
        height=300,
        key="clv_revenue",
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
                T.avatar_cell(str(row["customer_id"]), str(row["country"])),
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
        ["Pelanggan", "Segmen", "Frequency", "CLV Historis", "CLV Prediksi", "Prob. Churn"],
        rows,
        max_height=420,
        min_width=1000,
        key="clv_top",
    )

    T.note(
        f"Hanya {T.number(m['high_count'])} customer masuk segmen High CLV. Rata-rata CLV historis "
        f"Champions {T.money(m['champions_avg'])} vs Lost {T.money(m['lost_avg'])}. CLV prediktif "
        f"(rata-rata {T.money(m['avg_pred'])}) belum dapat diandalkan karena dataset simulasi memiliki "
        "daya pisah rendah. Rekomendasi: jadikan CLV historis sebagai acuan, fokuskan retensi pada "
        "pelanggan high-value, dan dorong upsell/cross-sell ke Loyal Customers."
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
                height=402,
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

    pg_key = "pg_cust_detail"
    if st.session_state.get("cust_query") != query:
        st.session_state["cust_query"] = query
        st.session_state[pg_key] = 0
    page_size = 10
    total = len(detail)
    pages = max(1, (total + page_size - 1) // page_size)
    page = max(0, min(int(st.session_state.get(pg_key, 0)), pages - 1))
    st.session_state[pg_key] = page
    start = page * page_size
    end = min(start + page_size, total)
    view = detail.iloc[start:end]
    with st.container():
        st.markdown('<span class="card-marker"></span>', unsafe_allow_html=True)
        st.caption(
            f"{total:,} pelanggan ditemukan"
            + (f" · menampilkan {start + 1}–{end}" if total else "")
        )
        st.dataframe(
            view,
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
        if pages > 1:
            T.pagination_controls(pg_key, page, pages, start, end, total)


# ---------------------------------------------------------------------------
# App shell
# ---------------------------------------------------------------------------
def render_filter_row(min_date, max_date, countries, categories) -> None:
    with st.container():
        st.markdown('<div class="toolbar-marker"></div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            st.markdown('<div class="toolbar-label">Rentang tanggal</div>', unsafe_allow_html=True)
            st.date_input(
                "Rentang tanggal",
                min_value=min_date,
                max_value=max_date,
                key="filter_date",
                label_visibility="collapsed",
            )
        with c2:
            st.markdown('<div class="toolbar-label">Negara</div>', unsafe_allow_html=True)
            st.multiselect(
                "Negara",
                countries,
                key="filter_countries",
                placeholder="Semua negara",
                label_visibility="collapsed",
            )
        with c3:
            st.markdown('<div class="toolbar-label">Kategori</div>', unsafe_allow_html=True)
            st.multiselect(
                "Kategori produk",
                categories,
                key="filter_categories",
                placeholder="Semua kategori",
                label_visibility="collapsed",
            )
        st.markdown(
            '<div class="side-sep" style="background:var(--line);margin:12px 2px 12px;"></div>',
            unsafe_allow_html=True,
        )
        st.pills(
            "Segmen",
            ["Semua"] + SEGMENT_ORDER,
            selection_mode="single",
            format_func=short_segment,
            key="segment_filter",
            label_visibility="collapsed",
            width="stretch",
            wrap=True,
        )


def main() -> None:
    orders, _, _, _ = D.load_data()
    min_date = orders["order_date"].min().date()
    max_date = orders["order_date"].max().date()
    countries = sorted(orders["country"].dropna().unique().tolist())
    categories = sorted(orders["category"].dropna().unique().tolist())

    st.session_state.setdefault("nav", "Ringkasan")
    st.session_state.setdefault("segment_filter", "Semua")
    st.session_state.setdefault("filter_date", (min_date, max_date))
    st.session_state.setdefault("filter_countries", [])
    st.session_state.setdefault("filter_categories", [])
    st.session_state.setdefault("trend_gran", "Bulanan")

    current_nav = st.session_state.get("nav", "Ringkasan")
    page = T.sidebar_nav(
        NAV_GROUPS,
        current_nav,
        order_count=len(orders),
    )
    if page != current_nav:
        st.session_state.nav = page
        st.rerun()

    T.app_bar()

    selected_segment = st.session_state.get("segment_filter", "Semua")
    date_range = st.session_state.get("filter_date", (min_date, max_date))
    selected_countries = st.session_state.get("filter_countries", [])
    selected_categories = st.session_state.get("filter_categories", [])
    segment_filter = [] if selected_segment in (None, "Semua") else [selected_segment]

    filtered = D.apply_filters(
        orders, date_range, selected_countries, selected_categories, segment_filter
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
        kpis = [
            {"label": "PENDAPATAN", "value": T.money(m["revenue"]), "note": f"AOV {T.money(m['revenue'] / m['order_count']) if m['order_count'] else '-'}", "icon": "wallet"},
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata", "icon": "users"},
            {"label": "TRANSAKSI", "value": T.number(m["order_count"]), "note": f"{T.pct(m['repeat_rate'])} repeat rate", "icon": "cart"},
            {"label": "CHURN", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} sudah berhenti", "tone": "danger", "icon": "trending"},
        ]
    elif page == "Segmentasi":
        title = "Segmentasi pelanggan"
        subtitle = "Peta segmen RFM dan prioritas tindakan."
        kpis = [
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata", "icon": "users"},
            {"label": "REPEAT RATE", "value": T.pct(m["repeat_rate"]), "note": f"{T.number(m['repeat'])} pelanggan repeat", "icon": "repeat"},
            {"label": "CHAMPIONS", "value": T.number(m["champions_count"]), "note": f"{T.pct(m['champion_share'])} nilai pelanggan", "tone": "success", "icon": "star"},
            {"label": "AVG CLV", "value": T.money(m["avg_clv"]), "note": "monetary historis", "icon": "wallet"},
        ]
    elif page == "Churn":
        title = "Churn & retensi"
        subtitle = "Siapa yang berisiko, di mana, dan apa tindakannya."
        kpis = [
            {"label": "CHURN RATE", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} pelanggan", "tone": "warning", "icon": "trending"},
            {"label": "AT RISK", "value": T.number(m["at_risk_count"]), "note": f"{T.pct(m['at_risk_count'] / m['total'])} dari total", "tone": "danger", "icon": "alert"},
            {"label": "REVENUE AT RISK", "value": T.money(m["revenue_at_risk"]), "note": "nilai historis pelanggan churn", "tone": "warning", "icon": "shield"},
            {"label": "CHAMPIONS CHURN", "value": T.pct(m["champion_churn"]), "note": "terendah antar segmen", "tone": "success", "icon": "star"},
        ]
    elif page == "CLV":
        title = "Nilai pelanggan"
        subtitle = "Konsentrasi CLV dan pelanggan bernilai tinggi."
        kpis = [
            {"label": "AVG HISTORIS", "value": T.money(m["avg_clv"]), "note": "monetary aktual", "icon": "wallet"},
            {"label": "AVG PREDIKSI", "value": T.money(m["avg_pred"]), "note": "benchmark model", "icon": "chart"},
            {"label": "HIGH CLV", "value": T.number(m["high_count"]), "note": f"{T.pct(m['high_count'] / m['total'])} dari pelanggan", "tone": "success", "icon": "star"},
            {"label": "CHAMPIONS CLV", "value": T.money(m["champions_avg"]), "note": f"Lost {T.money(m['lost_avg'])}", "icon": "target"},
        ]
    else:
        title = "Profil pelanggan"
        subtitle = "Telusuri profil dan riwayat transaksi per pelanggan."
        kpis = [
            {"label": "PELANGGAN", "value": T.number(m["total"]), "note": f"{m['orders_per_customer']:.1f} order rata-rata", "icon": "users"},
            {"label": "REPEAT RATE", "value": T.pct(m["repeat_rate"]), "note": f"{T.number(m['repeat'])} pelanggan repeat", "icon": "repeat"},
            {"label": "AVG CLV", "value": T.money(m["avg_clv"]), "note": "monetary historis", "icon": "wallet"},
            {"label": "CHURN RATE", "value": T.pct(m["churn_rate"]), "note": f"{T.number(m['churned'])} pelanggan", "tone": "warning", "icon": "trending"},
        ]

    T.page_header(
        title=title,
        subtitle=subtitle,
        eyebrow="PROJECT 2 · BI 2026",
    )
    render_filter_row(min_date, max_date, countries, categories)
    T.kpi_cards(kpis)

    if page == "Ringkasan":
        render_overview(filtered, customers, m)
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
        "Cancelled dan Returned. Data per 24 Agustus 2025. Label churn = recency > 180 hari; "
        "churn_probability dan clv_predicted hanya benchmark karena model tidak lebih baik dari "
        "baseline. Gunakan monetary (CLV historis) sebagai acuan keputusan."
    )


if __name__ == "__main__":
    main()
