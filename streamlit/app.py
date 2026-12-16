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

NAV_OPTIONS = ["Ringkasan", "Segmentasi", "Churn", "CLV", "Model", "Pelanggan"]

NAV_GROUPS = [
    (
        "Halaman 1 · Business Overview",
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
            {"value": "Model", "label": "Evaluasi Model", "icon": "model_training"},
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
    high = customers[customers["clv_hist_segment"] == "High"]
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
        "median_clv": float(customers["monetary"].median()),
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
        xaxis_title="Probabilitas churn (model)",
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
        customers.groupby("clv_hist_segment", as_index=False)["monetary"]
        .sum()
        .rename(columns={"monetary": "revenue", "clv_hist_segment": "clv_segment"})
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


def roc_chart(roc: pd.DataFrame, roc_logreg: pd.DataFrame | None = None):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=roc["fpr"],
            y=roc["tpr"],
            mode="lines",
            name="XGBoost",
            line=dict(color=T.CHART1, width=2.6),
            hovertemplate="XGBoost<br>FPR %{x:.3f}<br>TPR %{y:.3f}<extra></extra>",
        )
    )
    if roc_logreg is not None and not roc_logreg.empty:
        fig.add_trace(
            go.Scatter(
                x=roc_logreg["fpr"],
                y=roc_logreg["tpr"],
                mode="lines",
                name="Logistic Regression",
                line=dict(color=T.WARNING, width=2.2, dash="dot"),
                hovertemplate="LogReg<br>FPR %{x:.3f}<br>TPR %{y:.3f}<extra></extra>",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Acak",
            line=dict(color=T.MUTED, width=1.2, dash="dash"),
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        xaxis_title="False Positive Rate",
        yaxis_title="True Positive Rate",
        xaxis_range=[0, 1],
        yaxis_range=[0, 1.02],
    )
    return fig


def pr_chart(pr: pd.DataFrame, pr_logreg: pd.DataFrame | None = None):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=pr["recall"],
            y=pr["precision"],
            mode="lines",
            name="XGBoost",
            line=dict(color=T.CHART2, width=2.6),
            hovertemplate="XGBoost<br>Recall %{x:.3f}<br>Precision %{y:.3f}<extra></extra>",
        )
    )
    if pr_logreg is not None and not pr_logreg.empty:
        fig.add_trace(
            go.Scatter(
                x=pr_logreg["recall"],
                y=pr_logreg["precision"],
                mode="lines",
                name="Logistic Regression",
                line=dict(color=T.WARNING, width=2.2, dash="dot"),
                hovertemplate="LogReg<br>Recall %{x:.3f}<br>Precision %{y:.3f}<extra></extra>",
            )
        )
    fig.update_layout(
        xaxis_title="Recall",
        yaxis_title="Precision",
        xaxis_range=[0, 1],
        yaxis_range=[0, 1.02],
    )
    return fig


def confusion_heatmap(confusion: pd.DataFrame):
    pivot = (
        confusion.pivot(index="actual", columns="predicted", values="count")
        .reindex(index=["Aktif", "Churn"], columns=["Aktif", "Churn"])
        .fillna(0)
    )
    z = pivot.to_numpy()
    text = [[f"{int(value):,}" for value in row] for row in z]
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            text=text,
            texttemplate="%{text}",
            textfont=dict(color=T.FOREST, size=14),
            colorscale=[
                [0.0, "#F7F5EE"],
                [0.45, "#D7E8C4"],
                [1.0, T.CHART1],
            ],
            zmin=0,
            zmax=max(1, int(z.max())),
            showscale=False,
            xgap=4,
            ygap=4,
            hovertemplate="Aktual %{y} · Prediksi %{x}<br>%{z:,} pelanggan<extra></extra>",
        )
    )
    fig.update_layout(
        xaxis_title="Prediksi model",
        yaxis_title="Aktual",
        yaxis=dict(autorange="reversed"),
    )
    return fig


def calibration_chart(calibration: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=calibration["mean_pred"],
            y=calibration["observed_churn"],
            mode="lines+markers",
            name="Model",
            line=dict(color=T.WARNING, width=2.4),
            marker=dict(size=8),
            text=calibration["customers"],
            hovertemplate=(
                "Prediksi %{x:.3f}<br>Aktual %{y:.3f}"
                "<br>%{text} pelanggan<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Sempurna",
            line=dict(color=T.MUTED, width=1.2, dash="dash"),
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        xaxis_title="Rata-rata probabilitas prediksi",
        yaxis_title="Churn aktual",
        xaxis_range=[0, 1],
        yaxis_range=[0, 1.02],
    )
    return fig


def feature_assoc_bar(assoc: pd.DataFrame):
    data = assoc.sort_values("correlation")
    colors = [T.CHART1 if value < 0 else T.WARNING for value in data["correlation"]]
    fig = go.Figure(
        go.Bar(
            x=data["correlation"],
            y=data["label"],
            orientation="h",
            marker_color=colors,
            text=[f"{value:+.3f}" for value in data["correlation"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:+.3f}<extra></extra>",
        )
    )
    limit = max(0.05, float(data["correlation"].abs().max()) * 1.6)
    fig.update_layout(
        xaxis_title="Korelasi Pearson vs churn 180 hari ke depan",
        yaxis_title="",
        showlegend=False,
        bargap=0.4,
    )
    fig.update_xaxes(range=[-limit, limit])
    fig.add_vline(x=0, line_color=T.LINE_STRONG, line_width=1)
    return fig


def clv_decile_chart(decile: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=decile["decile"],
            y=decile["avg_actual"],
            name="Aktual",
            marker_color=T.CHART1,
            hovertemplate="Decile %{x}<br>Aktual $%{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=decile["decile"],
            y=decile["avg_predicted"],
            name="Prediksi",
            marker_color=T.WARNING,
            hovertemplate="Decile %{x}<br>Prediksi $%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        xaxis_title="Decile skor CLV (1 = prediksi terendah)",
        yaxis_title="Rata-rata revenue 180 hari",
        bargap=0.25,
        bargroupgap=0.08,
    )
    fig.update_xaxes(dtick=1)
    return fig


def clv_scatter_chart(scatter: pd.DataFrame):
    x_max = float(scatter["actual_clv"].quantile(0.99)) or 1.0
    y_max = float(scatter["predicted_clv"].max()) or 1.0
    visible = scatter[scatter["actual_clv"] <= x_max]
    fig = go.Figure()
    fig.add_trace(
        go.Scattergl(
            x=visible["actual_clv"],
            y=visible["predicted_clv"],
            mode="markers",
            name="Pelanggan",
            marker=dict(color=T.CHART3, size=5, opacity=0.28),
            hovertemplate="Aktual $%{x:,.0f}<br>Prediksi $%{y:,.0f}<extra></extra>",
        )
    )
    limit = min(x_max, y_max)
    fig.add_trace(
        go.Scatter(
            x=[0, limit],
            y=[0, limit],
            mode="lines",
            name="Sempurna",
            line=dict(color=T.WARNING, width=1.6, dash="dash"),
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        xaxis_title="Actual revenue 180 hari",
        yaxis_title="Predicted CLV",
    )
    fig.update_xaxes(range=[0, x_max * 1.05])
    fig.update_yaxes(range=[0, y_max * 1.1])
    return fig


def hist_predicted_clv(scatter: pd.DataFrame):
    fig = px.histogram(
        scatter,
        x="predicted_clv",
        nbins=30,
        color_discrete_sequence=[T.CHART3],
    )
    fig.update_traces(marker_line_color=T.WHITE, marker_line_width=1)
    fig.update_layout(
        xaxis_title="CLV prediksi (model)",
        yaxis_title="Jumlah pelanggan",
        showlegend=False,
    )
    return fig


def residual_hist(scatter: pd.DataFrame):
    fig = px.histogram(
        scatter,
        x="error",
        nbins=40,
        color_discrete_sequence=[T.WARNING],
    )
    fig.update_traces(marker_line_color=T.WHITE, marker_line_width=1)
    fig.add_vline(x=0, line_color=T.FOREST, line_width=1)
    fig.update_layout(
        xaxis_title="Error (actual - prediksi)",
        yaxis_title="Jumlah pelanggan",
        showlegend=False,
    )
    return fig


def churn_count_compare(meta: dict):
    labels = ["Aktual", "XGBoost"]
    values = [meta["churn_actual_total"], meta["churn_predicted_total"]]
    colors = [T.CHART1, T.WARNING]
    if "churn_logreg_predicted_total" in meta:
        labels.append("LogReg")
        values.append(meta["churn_logreg_predicted_total"])
        colors.append(T.CHART3)
    labels.append("Baseline")
    values.append(meta["churn_baseline_predicted_total"])
    colors.append(T.MUTED)

    data = pd.DataFrame({"Kelompok": labels, "Jumlah": values})
    data["Label"] = [T.number(v) for v in data["Jumlah"]]
    fig = px.bar(data, x="Kelompok", y="Jumlah", text="Label")
    fig.update_traces(
        marker_color=colors,
        texttemplate="%{text}",
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=10, color=T.INK),
    )
    fig.update_layout(
        xaxis_title="",
        yaxis_title="Jumlah pelanggan churn",
        showlegend=False,
        bargap=0.4,
    )
    top = float(data["Jumlah"].max())
    fig.update_yaxes(range=[0, top * 1.18 if top else 1])
    return fig


def clv_total_compare(meta: dict):
    labels = ["Aktual", "XGBoost"]
    values = [meta["clv_actual_total"], meta["clv_predicted_total"]]
    colors = [T.CHART1, T.WARNING]
    if "clv_linear_total" in meta:
        labels.append("Linear 2-stage")
        values.append(meta["clv_linear_total"])
        colors.append(T.CHART3)
    labels.append("Baseline mean")
    values.append(meta["clv_baseline_total"])
    colors.append(T.MUTED)

    data = pd.DataFrame({"Kelompok": labels, "Total": values})
    data["Label"] = [f"${v:,.0f}" for v in data["Total"]]
    fig = px.bar(data, x="Kelompok", y="Total", text="Label")
    fig.update_traces(
        marker_color=colors,
        texttemplate="%{text}",
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        textfont=dict(size=10, color=T.INK),
    )
    fig.update_layout(
        xaxis_title="",
        yaxis_title="Total revenue 180 hari",
        showlegend=False,
        bargap=0.4,
    )
    top = float(data["Total"].max())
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
    has_churn_priority = not priority.empty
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
            "Repeat Order Rate",
            T.pct(m["repeat_rate"]),
            f"{T.number(m['repeat'])} dari {T.number(m['total'])} pelanggan melakukan pembelian berulang.",
        )

    T.section_header(
        "Prioritas win-back" if has_churn_priority else "Top pelanggan pada filter",
        (
            "Pelanggan yang sudah churn dengan nilai historis tertinggi."
            if has_churn_priority
            else "Tidak ada pelanggan churn pada filter aktif; menampilkan pelanggan aktif bernilai tertinggi."
        ),
    )
    rows = []
    for _, row in priority.iterrows():
        status_chip = (
            T.chip("Churn", "danger")
            if int(row["churn"]) == 1
            else T.chip("Aktif", "success")
        )
        rows.append(
            [
                T.avatar_cell(str(row["customer_id"]), str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(f"{row['recency_days']:,.0f} hari"),
                T.strong(T.money(row["monetary"])),
                T.strong(T.number(row["frequency"])),
                status_chip,
            ]
        )
    T.table_panel(
        (
            "Top 8 pelanggan churn bernilai historis tertinggi"
            if has_churn_priority
            else "Top 8 pelanggan aktif bernilai historis tertinggi"
        ),
        (
            "Dipilih dari pelanggan berstatus churn (recency > 180 hari), diurutkan berdasarkan monetary."
            if has_churn_priority
            else "Seluruh pelanggan pada filter aktif berstatus aktif (recency ≤ 180 hari)."
        ),
        ["Pelanggan", "Segmen", "Recency", "CLV Historis", "Frequency", "Status Churn"],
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
    with st.expander("Sumber & metodologi"):
        st.markdown(
            "- **Dataset:** `ecommerce_dataset_10000.csv` — data simulasi, 10.000 baris, 20 kolom.\n"
            "- **Order valid:** 6.068 order (exclude status Cancelled dan Returned), 3.532 pelanggan; "
            "periode 25 Agustus 2022 – 24 Agustus 2025; snapshot 24 Agustus 2025.\n"
            "- **Cleaning:** `signup_date` diabaikan karena anomali; tenure dihitung dari order pertama; "
            "`review_text` dibuang karena tidak konsisten dengan rating.\n"
            "- **Churn:** label deskriptif `recency > 180 hari`. Model churn memakai cutoff + horizon "
            "180 hari agar tidak leakage; skor dihitung pada cutoff 25 Februari 2025.\n"
            "- **CLV:** historis = `monetary` aktual. Prediktif = model 2 tahap XGBoost. Dashboard "
            "memakai CLV historis sebagai acuan keputusan; skor model hanya benchmark.\n"
            "- **Aktual vs model:** angka transaksi, RFM, churn deskriptif, dan monetary adalah data "
            "aktual dari dataset simulasi; `churn_probability`, `clv_predicted`, dan `clv_segment` "
            "adalah keluaran model."
        )


def render_segmentation(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    segment_revenue = (
        orders.groupby("rfm_segment", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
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
            "Segmen Terbesar",
            short_segment(top_seg_name),
            f"{T.number(top_seg_count)} pelanggan ({T.pct(top_seg_share)} dari total filter).",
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
            "Rata-rata Recency",
            f"{m['avg_recency']:,.0f} hari",
            "Jeda rata-rata sejak transaksi terakhir (batas churn = 180 hari).",
        )

    country_rate = (
        customers.groupby("country", as_index=False)
        .agg(churn_rate=("churn", "mean"), customers=("customer_id", "nunique"))
        .sort_values("churn_rate", ascending=False)
    )

    T.section_header(
        "Status & Sebaran Churn",
        "Komposisi status dan wilayah dengan churn rate tertinggi.",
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
            "Churn Rate per Negara",
            "Porsi pelanggan churn pada tiap negara (recency > 180 hari).",
            hbar_light(country_rate, "churn_rate", "country", T.CHART1, "pct", top_n=8),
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
        "Pelanggan Churn Bernilai Historis Tinggi",
        "Pelanggan yang sudah churn, diurutkan berdasarkan nilai historis untuk prioritas win-back.",
    )
    churned = customers[customers["churn"] == 1].sort_values("monetary", ascending=False).head(25)
    if churned.empty:
        st.info("Tidak ada pelanggan berstatus churn pada kombinasi filter aktif.")
    else:
        rows = []
        for _, row in churned.iterrows():
            rows.append(
                [
                    T.avatar_cell(str(row["customer_id"]), str(row["country"])),
                    T.segment_chip(str(row["rfm_segment"])),
                    T.strong(f"{row['recency_days']:,.0f} hari"),
                    T.strong(T.money(row["monetary"])),
                    T.strong(T.number(row["frequency"])),
                    T.chip("Churn", "danger"),
                ]
            )
        T.table_panel(
            "Top 25 Pelanggan Churn",
            "Sudah churn (recency > 180 hari), diurutkan berdasarkan monetary.",
            ["Pelanggan", "Segmen", "Recency", "CLV Historis", "Frequency", "Status Churn"],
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
        customers.groupby("clv_hist_segment", as_index=False)["customer_id"]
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
            "High CLV Historis",
            T.number(m["high_count"]),
            f"{T.pct(m['high_count'] / m['total'])} dari pelanggan",
            f"Avg {T.money(m['avg_clv'])} · Champions {T.money(m['champions_avg'])}",
            "Butuh retensi",
        )
        champ_mult = (m["champions_avg"] / m["avg_clv"]) if m["avg_clv"] else 0.0
        T.lime_card(
            "Rasio CLV Champions",
            f"{champ_mult:.1f}×",
            f"Champions ({T.money(m['champions_avg'])}) dibanding rata-rata ({T.money(m['avg_clv'])}).",
        )

    T.section_header(
        "Komposisi & Distribusi CLV",
        "Sebaran segmen nilai dan distribusi CLV historis.",
    )
    left, right = st.columns(2)
    with left:
        seg_counts = dict(zip(clv_segment["clv_hist_segment"], clv_segment["customers"]))
        clv_order = ["High", "Medium", "Low"]
        T.donut_card(
            "Komposisi Segmen CLV Historis",
            "Low / Medium / High berdasarkan tercile monetary historis.",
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
        "Revenue per Segmen CLV Historis",
        "Total monetary historis per segmen High / Medium / Low (tercile historis).",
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
        status = (
            T.chip("Churn", "danger")
            if row["churn"] == 1
            else T.chip("Aktif", "success")
        )
        rows.append(
            [
                T.avatar_cell(str(row["customer_id"]), str(row["country"])),
                T.segment_chip(str(row["rfm_segment"])),
                T.strong(T.number(row["frequency"])),
                T.strong(T.money(row["monetary"])),
                f"{row['recency_days']:,.0f} hari",
                status,
            ]
        )
    T.table_panel(
        "Top 25 Pelanggan",
        "Diurutkan berdasarkan CLV historis (monetary aktual).",
        ["Pelanggan", "Segmen", "Frequency", "CLV Historis", "Recency", "Status Churn"],
        rows,
        max_height=420,
        min_width=1000,
        key="clv_top",
    )

    T.note(
        f"Sebanyak {T.number(m['high_count'])} pelanggan ({T.pct(m['high_count'] / m['total'])}) "
        "masuk High CLV historis, yaitu tercile atas monetary. Rata-rata CLV historis "
        f"Champions {T.money(m['champions_avg'])} vs Lost {T.money(m['lost_avg'])}. "
        "CLV historis menjadi acuan prioritas retensi; evaluasi model prediktif tersedia di "
        "halaman Evaluasi Model."
    )


def render_pelanggan(orders: pd.DataFrame, customers: pd.DataFrame, m: dict) -> None:
    options = customers.sort_values("monetary", ascending=False)["customer_id"].tolist()
    with T.panel("Pilih Pelanggan", "Telusuri profil dan riwayat transaksi per pelanggan."):
        selected = st.selectbox("Pilih Customer ID", options, index=0, label_visibility="collapsed")
    customer = customers[customers["customer_id"] == selected].iloc[0]
    customer_orders = orders[orders["customer_id"] == selected].sort_values(
        "order_date", ascending=False
    )

    status = "Churn" if customer["churn"] == 1 else "Aktif"
    status_tone = "danger" if customer["churn"] == 1 else "success"
    T.kpi_strip(
        [
            {"label": "CLV HISTORIS", "value": T.money(customer["monetary"]), "note": "monetary historis", "tone": "success"},
            {"label": "FREQUENCY", "value": T.number(customer["frequency"]), "note": "jumlah order"},
            {"label": "RECENCY", "value": f"{customer['recency_days']:,.0f} hari", "note": "sejak transaksi terakhir"},
            {"label": "STATUS", "value": status, "note": "recency > 180 hari", "tone": status_tone},
        ]
    )

    profile_rows = [
        [T.muted("Customer ID"), html.escape(str(customer["customer_id"]))],
        [T.muted("Gender"), html.escape(str(customer["gender"]))],
        [T.muted("Age Group"), html.escape(str(customer["age_group"]))],
        [T.muted("Negara"), html.escape(str(customer["country"]))],
        [T.muted("Segmen RFM"), T.segment_chip(str(customer["rfm_segment"]))],
        [T.muted("Skor R / F / M"), f"{customer['r_score']} / {customer['f_score']} / {customer['m_score']}"],
        [T.muted("Segmen CLV Historis"), T.chip(str(customer["clv_hist_segment"]), {"High": "success", "Medium": "lime", "Low": "gray"}.get(str(customer["clv_hist_segment"]), "gray"))],
        [T.muted("Status"), T.chip("Churn", "danger") if customer["churn"] == 1 else T.chip("Aktif", "success")],
        [T.muted("Kategori Dominan"), html.escape(str(customer["dominant_category"]))],
    ]

    left, right = st.columns([1, 1.45])
    with left:
        T.section_header("Profil Pelanggan", "Atribut utama pelanggan terpilih.")
        with T.panel("Detail Profil", f"Customer {selected} · profil dan nilai historis."):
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
            "clv_hist_segment",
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
                "clv_hist_segment": "Segmen CLV Historis",
            },
        )
        if pages > 1:
            T.pagination_controls(pg_key, page, pages, start, end, total)


def render_model(artifacts: dict) -> None:
    meta = artifacts["meta"]
    churn_metrics = artifacts["churn_metrics"]
    clv_metrics = artifacts["clv_metrics"]
    model_churn = churn_metrics.loc[
        churn_metrics["model"].str.contains("XGBoost", case=False)
    ].iloc[0]
    base_churn = churn_metrics.loc[
        churn_metrics["model"].str.contains("Baseline", case=False)
    ].iloc[0]
    model_clv = clv_metrics.loc[
        clv_metrics["model"].str.contains("XGBoost", case=False)
    ].iloc[0]
    base_clv = clv_metrics.loc[
        clv_metrics["model"].str.contains("Baseline", case=False)
    ].iloc[0]
    base_r2_text = "0.000" if abs(float(base_clv["r2"])) < 0.0005 else f"{base_clv['r2']:.3f}"
    confusion = artifacts["churn_confusion"]
    predicted_churn = int(
        confusion.loc[confusion["predicted"] == "Churn", "count"].sum()
    )
    actual_churn = int(confusion.loc[confusion["actual"] == "Churn", "count"].sum())

    T.page_header(
        title="Hasil Model — Prediksi 180 Hari",
        subtitle="Evaluasi actual vs predicted; model belum layak untuk keputusan.",
        eyebrow="PROJECT 2 · BI 2026",
    )
    T.kpi_cards(
        [
            {
                "label": "ROC-AUC",
                "value": f"{model_churn['roc_auc']:.3f}",
                "note": "≈ acak (0,5)",
                "tone": "danger",
                "icon": "chart",
            },
            {
                "label": "F1 CHURN",
                "value": f"{model_churn['f1']:.3f}",
                "note": f"baseline {base_churn['f1']:.3f}",
                "tone": "warning",
                "icon": "trending",
            },
            {
                "label": "CLV R²",
                "value": f"{model_clv['r2']:.3f}",
                "note": f"baseline {base_r2_text}",
                "tone": "danger",
                "icon": "wallet",
            },
            {
                "label": "WAPE CLV",
                "value": T.pct(model_clv["wape"]),
                "note": f"baseline {T.pct(base_clv['wape'])}",
                "tone": "warning",
                "icon": "chart",
            },
        ]
    )
    T.kpi_strip(
        [
            {
                "label": "TRAIN CUTOFF",
                "value": meta["train_cutoff"],
                "note": f"n={T.number(meta['n_train'])} · churn {T.pct(meta['train_churn_rate'])}",
            },
            {
                "label": "TEST CUTOFF",
                "value": meta["test_cutoff"],
                "note": f"n={T.number(meta['n_test'])} · churn {T.pct(meta['test_churn_rate'])}",
            },
            {
                "label": "HORIZON",
                "value": f"{meta['horizon_days']} hari",
                "note": "target churn & revenue",
            },
            {
                "label": "ANTI-LEAKAGE",
                "value": "Cutoff",
                "note": "fitur s.d. cutoff; target setelahnya",
            },
        ]
    )
    T.note(
        f"Test set time-based: cutoff {meta['test_cutoff']} "
        f"(n={T.number(meta['n_test'])}; churn {T.pct(meta['test_churn_rate'])}). "
        "Prediksi untuk satu horizon 180 hari; skor model tidak berubah mengikuti filter. "
        "Ini bukan forecast time-series."
    )
    with st.expander("Metode & cara baca"):
        st.markdown(
            f"- **Cutoff train / test:** {meta['train_cutoff']} / {meta['test_cutoff']} "
            f"(train n={T.number(meta['n_train'])}, test n={T.number(meta['n_test'])}).\n"
            "- **Anti-leakage:** fitur dihitung sampai cutoff; target diambil dari 180 hari setelah cutoff.\n"
            "- **AKTUAL:** transaksi/aturan, misalnya `monetary` dan churn `recency > 180 hari`.\n"
            "- **MODEL:** `churn_probability`, `clv_predicted`, `clv_segment`.\n"
            f"- **Snapshot data:** {meta['snapshot']}."
        )

    T.section_header(
        "Distribusi Skor Model",
        "Sebaran skor model; bukan ukuran akurasi.",
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Distribusi Probabilitas Churn",
            "Histogram churn_probability pada test set; garis 0,50 = threshold.",
            hist_churn(artifacts["churn_scores"]),
            height=300,
            key="md_churn_hist",
        )
    with right:
        T.chart_card(
            "Distribusi CLV Prediksi",
            "Histogram clv_predicted pada test set.",
            hist_predicted_clv(artifacts["clv_scatter"]),
            height=300,
            key="md_clv_hist",
        )

    T.section_header(
        "Churn — Actual vs Predicted",
        "Perbandingan prediksi dengan kejadian aktual 180 hari setelah cutoff.",
    )
    churn_rows = []
    for _, row in churn_metrics.iterrows():
        churn_rows.append(
            [
                T.strong(str(row["model"])),
                f"{row['accuracy']:.4f}",
                f"{row['precision']:.4f}",
                f"{row['recall']:.4f}",
                f"{row['f1']:.4f}",
                f"{row['roc_auc']:.4f}",
                f"{row['brier']:.4f}",
            ]
        )
    T.table_panel(
        "Perbandingan Model Churn",
        "Threshold 0,50; baseline memprediksi semua pelanggan churn.",
        ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Brier"],
        churn_rows,
        max_height=260,
        min_width=900,
        key="md_churn_metrics",
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "ROC Curve",
            "True Positive Rate vs False Positive Rate (XGBoost vs Logistic Regression; diagonal = acak).",
            roc_chart(artifacts["churn_roc"], artifacts.get("churn_roc_logreg")),
            height=300,
            key="md_roc",
            legend=True,
        )
    with right:
        T.chart_card(
            "Precision-Recall",
            "Precision vs recall pada berbagai threshold (XGBoost vs Logistic Regression).",
            pr_chart(artifacts["churn_pr"], artifacts.get("churn_pr_logreg")),
            height=300,
            key="md_pr",
            legend=True,
        )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Confusion Matrix",
            "Baris = aktual, kolom = prediksi model; threshold 0,50.",
            confusion_heatmap(confusion),
            height=300,
            key="md_confusion",
        )
    with right:
        T.chart_card(
            "Kalibrasi Probabilitas",
            "Rata-rata probabilitas prediksi per bin vs churn aktual.",
            calibration_chart(artifacts["churn_calibration"]),
            height=300,
            key="md_calibration",
            legend=True,
        )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Jumlah Churn: Aktual vs Prediksi",
            "Aktual, prediksi model (threshold 0,50), dan baseline semua-churn.",
            churn_count_compare(meta),
            height=300,
            key="md_churn_compare",
        )
    with right:
        T.chart_card(
            "Asosiasi Fitur dengan Churn 180 Hari ke Depan",
            "Korelasi Pearson fitur numerik pada test set; nilai mendekati 0 berarti sinyal lemah.",
            feature_assoc_bar(artifacts["churn_feature_assoc"]),
            height=300,
            key="md_feature_assoc",
        )
    churn_sample_rows = []
    for _, row in artifacts["sample_compare"].iterrows():
        actual_status = (
            T.chip("Churn", "danger")
            if int(row["churn_future"]) == 1
            else T.chip("Aktif", "success")
        )
        predicted_status = (
            T.chip("Churn", "danger")
            if int(row["predicted_churn"]) == 1
            else T.chip("Aktif", "success")
        )
        churn_sample_rows.append(
            [
                T.avatar_cell(str(row["customer_id"])),
                actual_status,
                T.strong(f"{row['churn_probability']:.2f}"),
                predicted_status,
            ]
        )
    T.table_panel(
        "Contoh 10 Pelanggan: Churn Aktual vs Prediksi",
        "Sampel acak (seed 42) dari test set; prediksi churn memakai threshold 0,50.",
        ["Pelanggan", "Churn Aktual", "Prob. Churn (model)", "Churn Prediksi"],
        churn_sample_rows,
        max_height=None,
        min_width=720,
        key="md_churn_sample",
        page_size=10,
    )
    logreg_churn_rows = churn_metrics.loc[
        churn_metrics["model"].str.contains("Logistic", case=False)
    ]
    logreg_note = ""
    if not logreg_churn_rows.empty:
        lr_c = logreg_churn_rows.iloc[0]
        logreg_note = (
            f" Model pembanding Logistic Regression juga serupa "
            f"(AUC {lr_c['roc_auc']:.3f}, F1 {lr_c['f1']:.3f})."
        )
    T.note(
        f"Prediksi churn XGBoost {T.number(predicted_churn)} vs aktual {T.number(actual_churn)}; "
        f"F1 {model_churn['f1']:.3f} < baseline {base_churn['f1']:.3f}; "
        f"AUC {model_churn['roc_auc']:.3f}; Brier {model_churn['brier']:.4f} > baseline "
        f"{base_churn['brier']:.4f}.{logreg_note} Kedua model (linear & tree) belum layak untuk targeting."
    )

    T.section_header(
        "CLV — Actual vs Predicted",
        "Perbandingan revenue 180 hari aktual dengan prediksi CLV pada test set.",
    )
    clv_rows = []
    for _, row in clv_metrics.iterrows():
        r2_value = 0.0 if abs(float(row["r2"])) < 0.00005 else row["r2"]
        clv_rows.append(
            [
                T.strong(str(row["model"])),
                f"${row['mae']:,.2f}",
                f"${row['rmse']:,.2f}",
                f"{row['wape'] * 100:.1f}%",
                f"{r2_value:.4f}",
            ]
        )
    T.table_panel(
        "Perbandingan Model CLV",
        "Baseline memakai rata-rata revenue train; metrik dihitung pada test set.",
        ["Model", "MAE", "RMSE", "WAPE", "R²"],
        clv_rows,
        max_height=260,
        min_width=760,
        key="md_clv_metrics",
    )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Actual vs Predicted per Decile",
            "Rata-rata revenue aktual vs prediksi untuk tiap decile skor CLV.",
            clv_decile_chart(artifacts["clv_decile"]),
            height=300,
            key="md_decile",
            legend=True,
        )
    with right:
        T.chart_card(
            "Scatter Actual vs Predicted",
            "Sumbu x dipotong pada persentil 99; 82,2% actual bernilai 0; garis = prediksi sempurna.",
            clv_scatter_chart(artifacts["clv_scatter"]),
            height=300,
            key="md_scatter",
            legend=True,
        )
    left, right = st.columns(2)
    with left:
        T.chart_card(
            "Total CLV: Aktual vs Prediksi",
            "Total revenue 180 hari: aktual, prediksi model, dan baseline mean.",
            clv_total_compare(meta),
            height=300,
            key="md_total_clv",
        )
    with right:
        T.chart_card(
            "Distribusi Error CLV",
            "Error = actual - prediksi; mayoritas error positif karena model under-predict.",
            residual_hist(artifacts["clv_scatter"]),
            height=300,
            key="md_residual",
        )
    linear_clv_rows = clv_metrics.loc[
        clv_metrics["model"].str.contains("Linear", case=False)
    ]
    linear_clv_note = ""
    if not linear_clv_rows.empty:
        lr_r = linear_clv_rows.iloc[0]
        linear_clv_note = (
            f" Pembanding Linear 2-stage (LogReg + Ridge) mencatat RMSE ${lr_r['rmse']:,.2f} "
            f"dan R² {lr_r['r2']:.3f}."
        )
    T.note(
        f"Total actual 180 hari ${meta['clv_actual_total']:,.0f} vs prediksi XGBoost "
        f"${meta['clv_predicted_total']:,.0f} (baseline mean ${meta['clv_baseline_total']:,.0f})."
        f"{linear_clv_note} MAE/WAPE lebih baik dari baseline, tetapi RMSE/R² kedua model tetap lebih buruk "
        "karena under-predict pelanggan bernilai tinggi."
    )

    sample_rows = []
    for _, row in artifacts["sample_compare"].iterrows():
        error = float(row["error"])
        error_text = f"{'+' if error >= 0 else '-'}{T.money(abs(error))}"
        sample_rows.append(
            [
                T.avatar_cell(str(row["customer_id"])),
                T.strong(T.money(row["future_revenue"])),
                T.strong(T.money(row["clv_predicted"])),
                error_text,
            ]
        )
    T.table_panel(
        "Contoh 10 Pelanggan: CLV Aktual vs Prediksi",
        "Sampel acak (seed 42) dari test set; error = actual - prediksi.",
        ["Pelanggan", "Actual 180 Hari", "Prediksi CLV", "Error"],
        sample_rows,
        max_height=None,
        min_width=720,
        key="md_sample",
        page_size=10,
    )

    T.section_header(
        "Kesimpulan & Keputusan",
        "Model bukan alat targeting yang layak pada dataset ini.",
    )
    with st.container(key="model_conclusion"):
        left, right = st.columns(2)
        with left:
            T.risk_card(
                "Model belum layak",
                f"AUC {model_churn['roc_auc']:.3f}",
                "≈ acak",
                f"F1 {model_churn['f1']:.3f} < baseline {base_churn['f1']:.3f}",
            )
        with right:
            T.lime_card(
                "Keputusan",
                "RFM + CLV historis",
                "Gunakan monetary dan segmen RFM; skor model hanya benchmark.",
            )
    T.note(
        "Limitasi: baik model linear (Logistic Regression / Ridge) maupun tree-based (XGBoost) gagal "
        "melampaui baseline, membuktikan keterbatasan berasal dari sifat acak dataset simulasi — bukan "
        "pemilihan algoritma. Rekomendasi: gunakan RFM/CLV historis dan evaluasi ulang model bila "
        "tersedia data transaksi nyata."
    )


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

    if page == "Model":
        try:
            artifacts = D.load_model_artifacts()
        except FileNotFoundError:
            T.page_header(
                title="Evaluasi model",
                subtitle="Artefak evaluasi model belum tersedia.",
                eyebrow="PROJECT 2 · BI 2026",
            )
            st.warning(
                "Artefak evaluasi model belum tersedia. Jalankan "
                "`analysis/02_model_evaluation.py` terlebih dahulu."
            )
            return
        render_model(artifacts)
        T.note(
            "Sumber: ecommerce_dataset_10000.csv (data simulasi). Metrik dihitung pada test set "
            "time-based; model tidak dipakai untuk targeting. Detail ada di "
            "outputs/model/model_evaluation.md."
        )
        return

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
            {"label": "MEDIAN HISTORIS", "value": T.money(m["median_clv"]), "note": "median monetary", "icon": "chart"},
            {"label": "HIGH CLV HISTORIS", "value": T.number(m["high_count"]), "note": f"{T.pct(m['high_count'] / m['total'])} dari pelanggan", "tone": "success", "icon": "star"},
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
        "Cancelled dan Returned. Data per 24 Agustus 2025. Label churn = recency > 180 hari. "
        "Halaman analitik memakai data aktual, RFM, dan CLV historis. Skor model (churn_probability "
        "dan clv_predicted) hanya ditampilkan dan dievaluasi di halaman Evaluasi Model."
    )


if __name__ == "__main__":
    main()
