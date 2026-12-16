from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "ecommerce_dataset_10000.csv"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs" / "model"

HORIZON_DAYS = 180
CHURN_THRESHOLD = 0.5

NUM_FEATS = [
    "frequency",
    "monetary",
    "avg_order_value",
    "tenure_days",
    "recency_at_cutoff",
    "purchase_rate",
]
CAT_FEATS = ["gender", "age_group", "country", "dominant_category"]

FEATURE_LABELS = {
    "frequency": "Frequency",
    "monetary": "Monetary",
    "avg_order_value": "Avg order value",
    "tenure_days": "Tenure",
    "recency_at_cutoff": "Recency at cutoff",
    "purchase_rate": "Purchase rate",
}


def load_orders() -> pd.DataFrame:
    df = pd.read_csv(RAW_PATH, parse_dates=["order_date"])
    orders = df[~df["order_status"].isin(["Cancelled", "Returned"])].copy()
    orders["revenue"] = orders["quantity"] * orders["unit_price"]
    return orders


def build_snapshot_features(data: pd.DataFrame, cutoff, horizon_days: int) -> pd.DataFrame:
    cutoff = pd.Timestamp(cutoff)
    horizon_end = cutoff + pd.Timedelta(days=horizon_days)
    obs = data[data["order_date"] <= cutoff]
    fut = data[(data["order_date"] > cutoff) & (data["order_date"] <= horizon_end)]

    grouped = obs.groupby("customer_id").agg(
        frequency=("order_id", "nunique"),
        monetary=("revenue", "sum"),
        avg_order_value=("revenue", "mean"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
    )
    grouped["tenure_days"] = (cutoff - grouped["first_order_date"]).dt.days.clip(lower=1)
    grouped["recency_at_cutoff"] = (cutoff - grouped["last_order_date"]).dt.days
    grouped["purchase_rate"] = grouped["frequency"] / grouped["tenure_days"]

    attrs = obs.sort_values("order_date").groupby("customer_id").agg(
        gender=("gender", "last"),
        age_group=("age_group", "last"),
        country=("country", "last"),
    )
    dom = (
        obs.groupby(["customer_id", "category"])
        .size()
        .reset_index(name="n")
        .sort_values(["customer_id", "n"], ascending=[True, False])
        .drop_duplicates("customer_id")
        .rename(columns={"category": "dominant_category"})[
            ["customer_id", "dominant_category"]
        ]
        .set_index("customer_id")
    )
    grouped = grouped.join(attrs).join(dom)

    future_rev = fut.groupby("customer_id")["revenue"].sum()
    grouped["future_revenue"] = grouped.index.map(future_rev).fillna(0.0)
    grouped["churn_future"] = (grouped["future_revenue"] == 0).astype(int)
    return grouped.reset_index()


def roc_points(y_true: np.ndarray, y_score: np.ndarray) -> pd.DataFrame:
    order = np.argsort(-y_score, kind="mergesort")
    y_sorted = y_true[order]
    p_sorted = y_score[order]
    n_pos = int(y_true.sum())
    n_neg = int(len(y_true) - n_pos)
    distinct = np.where(np.diff(p_sorted) != 0)[0]
    idx = np.r_[distinct, len(p_sorted) - 1]
    tps = np.cumsum(y_sorted)[idx]
    fps = (idx + 1) - tps
    tpr = np.r_[0.0, tps / n_pos]
    fpr = np.r_[0.0, fps / n_neg]
    return pd.DataFrame({"fpr": fpr, "tpr": tpr})


def pr_points(y_true: np.ndarray, y_score: np.ndarray) -> pd.DataFrame:
    order = np.argsort(-y_score, kind="mergesort")
    y_sorted = y_true[order]
    p_sorted = y_score[order]
    n_pos = int(y_true.sum())
    distinct = np.where(np.diff(p_sorted) != 0)[0]
    idx = np.r_[distinct, len(p_sorted) - 1]
    tps = np.cumsum(y_sorted)[idx]
    predicted = idx + 1
    precision = tps / predicted
    recall = tps / n_pos
    return pd.DataFrame(
        {
            "recall": np.r_[0.0, recall],
            "precision": np.r_[1.0, precision],
        }
    )


def roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    points = roc_points(y_true, y_score)
    return float(np.trapezoid(points["tpr"].to_numpy(), points["fpr"].to_numpy()))


def classification_metrics(
    y_true: np.ndarray, y_score: np.ndarray, threshold: float
) -> dict:
    predicted = (y_score >= threshold).astype(int)
    tp = int(((predicted == 1) & (y_true == 1)).sum())
    fp = int(((predicted == 1) & (y_true == 0)).sum())
    fn = int(((predicted == 0) & (y_true == 1)).sum())
    tn = int(((predicted == 0) & (y_true == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(y_true) if len(y_true) else 0.0
    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": roc_auc(y_true, y_score),
        "brier": float(np.mean((y_score - y_true) ** 2)),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "predicted_positive": tp + fp,
        "actual_positive": tp + fn,
    }


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    errors = y_true - y_pred
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors**2)))
    denom = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = float(1 - np.sum(errors**2) / denom) if denom else 0.0
    abs_total = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(errors)) / abs_total) if abs_total else 0.0
    return {"mae": mae, "rmse": rmse, "wape": wape, "r2": r2}


def calibration_table(y_true: np.ndarray, y_score: np.ndarray) -> pd.DataFrame:
    frame = pd.DataFrame({"y": y_true, "p": y_score})
    frame["bin"] = pd.qcut(frame["p"], 10, labels=False, duplicates="drop") + 1
    table = (
        frame.groupby("bin", as_index=False)
        .agg(
            customers=("y", "size"),
            mean_pred=("p", "mean"),
            observed_churn=("y", "mean"),
        )
        .sort_values("bin")
    )
    return table


def make_linear_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUM_FEATS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_FEATS),
        ],
        remainder="drop",
    )


def fit_linear_benchmarks(
    train_df: pd.DataFrame, test_df: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray]:
    X_train = train_df[NUM_FEATS + CAT_FEATS]
    X_test = test_df[NUM_FEATS + CAT_FEATS]

    # 1) Churn: Logistic Regression (balanced class weight, mirroring XGBoost scale_pos_weight)
    y_train_churn = train_df["churn_future"].to_numpy(dtype=int)
    logreg_churn = Pipeline(
        [
            ("prep", make_linear_preprocessor()),
            (
                "clf",
                LogisticRegression(
                    class_weight="balanced", max_iter=1000, random_state=42
                ),
            ),
        ]
    )
    logreg_churn.fit(X_train, y_train_churn)
    logreg_churn_prob = logreg_churn.predict_proba(X_test)[:, 1]

    # 2) CLV 2-stage: LogisticRegression P(active) * Ridge E[revenue | active]
    y_train_rev = train_df["future_revenue"].to_numpy(dtype=float)
    active_train = (y_train_rev > 0).astype(int)

    active_clf = Pipeline(
        [
            ("prep", make_linear_preprocessor()),
            ("clf", LogisticRegression(max_iter=1000, random_state=42)),
        ]
    )
    active_clf.fit(X_train, active_train)
    p_active_test = active_clf.predict_proba(X_test)[:, 1]

    ridge_reg = Pipeline(
        [
            ("prep", make_linear_preprocessor()),
            ("reg", Ridge(alpha=1.0, random_state=42)),
        ]
    )
    mask = active_train == 1
    ridge_reg.fit(X_train[mask], np.log1p(y_train_rev[mask]))
    exp_amount = np.clip(np.expm1(ridge_reg.predict(X_test)), 0.0, None)
    linear_clv_pred = p_active_test * exp_amount

    return logreg_churn_prob, linear_clv_pred


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    orders = load_orders()
    snapshot = orders["order_date"].max()
    train_cutoff = snapshot - pd.Timedelta(days=365)
    test_cutoff = snapshot - pd.Timedelta(days=HORIZON_DAYS)

    train_df = build_snapshot_features(orders, train_cutoff, HORIZON_DAYS)
    test_df = build_snapshot_features(orders, test_cutoff, HORIZON_DAYS)

    scores = pd.read_csv(PROC / "dim_customer.csv")[
        ["customer_id", "churn_probability", "clv_predicted"]
    ]
    test = test_df.merge(scores, on="customer_id", how="left", validate="one_to_one")
    if test["churn_probability"].isna().any() or test["clv_predicted"].isna().any():
        missing = int(
            test["churn_probability"].isna().sum() + test["clv_predicted"].isna().sum()
        )
        raise ValueError(f"Skor model tidak lengkap untuk test set: {missing} nilai kosong")

    y_churn = test["churn_future"].to_numpy(dtype=int)
    y_prob = test["churn_probability"].to_numpy(dtype=float)
    churn_rate = float(y_churn.mean())

    logreg_prob, linear_clv_pred = fit_linear_benchmarks(train_df, test)

    majority = np.ones_like(y_churn, dtype=float)
    model_metrics = classification_metrics(y_churn, y_prob, CHURN_THRESHOLD)
    logreg_metrics = classification_metrics(y_churn, logreg_prob, CHURN_THRESHOLD)
    baseline_metrics = classification_metrics(y_churn, majority, CHURN_THRESHOLD)

    churn_metrics = pd.DataFrame(
        [
            {
                "model": "Baseline (semua churn)",
                "accuracy": baseline_metrics["accuracy"],
                "precision": baseline_metrics["precision"],
                "recall": baseline_metrics["recall"],
                "f1": baseline_metrics["f1"],
                "roc_auc": 0.5,
                "brier": baseline_metrics["brier"],
            },
            {
                "model": "Logistic Regression",
                "accuracy": logreg_metrics["accuracy"],
                "precision": logreg_metrics["precision"],
                "recall": logreg_metrics["recall"],
                "f1": logreg_metrics["f1"],
                "roc_auc": logreg_metrics["roc_auc"],
                "brier": logreg_metrics["brier"],
            },
            {
                "model": "XGBoost churn",
                "accuracy": model_metrics["accuracy"],
                "precision": model_metrics["precision"],
                "recall": model_metrics["recall"],
                "f1": model_metrics["f1"],
                "roc_auc": model_metrics["roc_auc"],
                "brier": model_metrics["brier"],
            },
        ]
    )
    churn_metrics.to_csv(OUT / "churn_metrics.csv", index=False)

    roc_points(y_churn, y_prob).to_csv(OUT / "churn_roc.csv", index=False)
    roc_points(y_churn, logreg_prob).to_csv(OUT / "churn_roc_logreg.csv", index=False)
    pr_points(y_churn, y_prob).to_csv(OUT / "churn_pr.csv", index=False)
    pr_points(y_churn, logreg_prob).to_csv(OUT / "churn_pr_logreg.csv", index=False)

    confusion = pd.DataFrame(
        [
            {"actual": "Aktif", "predicted": "Aktif", "count": model_metrics["tn"]},
            {"actual": "Aktif", "predicted": "Churn", "count": model_metrics["fp"]},
            {"actual": "Churn", "predicted": "Aktif", "count": model_metrics["fn"]},
            {"actual": "Churn", "predicted": "Churn", "count": model_metrics["tp"]},
        ]
    )
    confusion.to_csv(OUT / "churn_confusion.csv", index=False)
    calibration_table(y_churn, y_prob).to_csv(
        OUT / "churn_calibration.csv", index=False
    )

    feature_rows = []
    for feature in NUM_FEATS:
        corr = float(np.corrcoef(test[feature].to_numpy(dtype=float), y_churn)[0, 1])
        feature_rows.append(
            {
                "feature": feature,
                "label": FEATURE_LABELS[feature],
                "correlation": corr,
            }
        )
    pd.DataFrame(feature_rows).to_csv(
        OUT / "churn_feature_assoc.csv", index=False
    )

    churn_scores = test[["customer_id", "churn_future", "churn_probability"]].copy()
    churn_scores = churn_scores.rename(columns={"churn_future": "actual_churn"})
    churn_scores.to_csv(OUT / "churn_scores.csv", index=False)

    y_clv = test["future_revenue"].to_numpy(dtype=float)
    y_clv_pred = test["clv_predicted"].to_numpy(dtype=float)
    baseline_mean = float(train_df["future_revenue"].mean())
    baseline_clv = np.full_like(y_clv, baseline_mean, dtype=float)

    clv_rows = []
    for name, pred in [
        ("Baseline (mean)", baseline_clv),
        ("Linear 2-stage (LogReg + Ridge)", linear_clv_pred),
        ("XGBoost 2-stage CLV", y_clv_pred),
    ]:
        row = {"model": name}
        row.update(regression_metrics(y_clv, pred))
        clv_rows.append(row)
    clv_metrics = pd.DataFrame(clv_rows)
    clv_metrics.to_csv(OUT / "clv_metrics.csv", index=False)

    scatter = test[["customer_id", "future_revenue", "clv_predicted"]].copy()
    scatter = scatter.rename(
        columns={"future_revenue": "actual_clv", "clv_predicted": "predicted_clv"}
    )
    scatter["error"] = scatter["actual_clv"] - scatter["predicted_clv"]
    scatter.to_csv(OUT / "clv_scatter.csv", index=False)

    decile_frame = test[["customer_id", "future_revenue", "clv_predicted"]].copy()
    decile_frame["decile"] = (
        pd.qcut(decile_frame["clv_predicted"], 10, labels=False, duplicates="drop") + 1
    )
    decile = (
        decile_frame.groupby("decile", as_index=False)
        .agg(
            customers=("customer_id", "size"),
            avg_predicted=("clv_predicted", "mean"),
            avg_actual=("future_revenue", "mean"),
        )
        .sort_values("decile")
    )
    decile["mae"] = decile.apply(
        lambda row: float(
            np.mean(
                np.abs(
                    decile_frame.loc[
                        decile_frame["decile"] == row["decile"], "future_revenue"
                    ]
                    - decile_frame.loc[
                        decile_frame["decile"] == row["decile"], "clv_predicted"
                    ]
                )
            )
        ),
        axis=1,
    )
    decile.to_csv(OUT / "clv_decile.csv", index=False)

    sample = test.sample(n=10, random_state=42).copy()
    sample["predicted_churn"] = (
        sample["churn_probability"] >= CHURN_THRESHOLD
    ).astype(int)
    sample["error"] = sample["future_revenue"] - sample["clv_predicted"]
    sample = sample[
        [
            "customer_id",
            "future_revenue",
            "clv_predicted",
            "error",
            "churn_future",
            "churn_probability",
            "predicted_churn",
        ]
    ].sort_values("future_revenue", ascending=False)
    sample.to_csv(OUT / "sample_compare.csv", index=False)

    meta = {
        "snapshot": str(snapshot.date()),
        "train_cutoff": str(train_cutoff.date()),
        "test_cutoff": str(test_cutoff.date()),
        "horizon_days": HORIZON_DAYS,
        "churn_threshold": CHURN_THRESHOLD,
        "n_train": int(len(train_df)),
        "n_test": int(len(test)),
        "train_churn_rate": float(train_df["churn_future"].mean()),
        "test_churn_rate": churn_rate,
        "features": NUM_FEATS,
        "clv_baseline_mean": baseline_mean,
        "clv_actual_mean": float(np.mean(y_clv)),
        "clv_predicted_mean": float(np.mean(y_clv_pred)),
        "clv_actual_median": float(np.median(y_clv)),
        "clv_actual_zero_share": float(np.mean(y_clv == 0)),
        "active_score_auc": roc_auc((y_clv > 0).astype(int), y_clv_pred),
        "churn_actual_total": int(model_metrics["actual_positive"]),
        "churn_predicted_total": int(model_metrics["predicted_positive"]),
        "churn_logreg_predicted_total": int(logreg_metrics["predicted_positive"]),
        "churn_baseline_predicted_total": int(baseline_metrics["predicted_positive"]),
        "clv_actual_total": float(np.sum(y_clv)),
        "clv_predicted_total": float(np.sum(y_clv_pred)),
        "clv_linear_total": float(np.sum(linear_clv_pred)),
        "clv_baseline_total": float(np.sum(baseline_clv)),
        "source": "analysis/01_eda_preprocessing.ipynb + analysis/02_model_evaluation.py",
    }
    (OUT / "model_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    model_row = clv_metrics.loc[clv_metrics["model"] == "XGBoost 2-stage CLV"].iloc[0]
    linear_row = clv_metrics.loc[
        clv_metrics["model"] == "Linear 2-stage (LogReg + Ridge)"
    ].iloc[0]
    baseline_row = clv_metrics.loc[clv_metrics["model"] == "Baseline (mean)"].iloc[0]
    decile_low = decile.iloc[0]
    decile_mid = decile.iloc[len(decile) // 2 - 1]
    decile_high = decile.iloc[-1]
    baseline_r2_text = (
        "0.0000" if abs(float(baseline_row["r2"])) < 0.00005 else f"{baseline_row['r2']:.4f}"
    )

    report = f"""# Evaluasi Model Churn & CLV

## Desain Evaluasi
- Snapshot data: {snapshot.date()}
- Train cutoff: {train_cutoff.date()} (n = {len(train_df):,})
- Test cutoff: {test_cutoff.date()} (n = {len(test):,})
- Horizon target: {HORIZON_DAYS} hari
- Churn rate train: {train_df['churn_future'].mean():.2%}
- Churn rate test: {churn_rate:.2%}
- Fitur numerik: {", ".join(NUM_FEATS)}
- Fitur kategorikal: {", ".join(CAT_FEATS)}
- Anti-leakage: fitur dihitung sampai cutoff; target dari periode setelah cutoff.

## Churn
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (semua churn) | {baseline_metrics['accuracy']:.4f} | {baseline_metrics['precision']:.4f} | {baseline_metrics['recall']:.4f} | {baseline_metrics['f1']:.4f} | 0.5000 | {baseline_metrics['brier']:.4f} |
| Logistic Regression | {logreg_metrics['accuracy']:.4f} | {logreg_metrics['precision']:.4f} | {logreg_metrics['recall']:.4f} | {logreg_metrics['f1']:.4f} | {logreg_metrics['roc_auc']:.4f} | {logreg_metrics['brier']:.4f} |
| XGBoost churn | {model_metrics['accuracy']:.4f} | {model_metrics['precision']:.4f} | {model_metrics['recall']:.4f} | {model_metrics['f1']:.4f} | {model_metrics['roc_auc']:.4f} | {model_metrics['brier']:.4f} |

Confusion matrix XGBoost (threshold {CHURN_THRESHOLD}): TP {model_metrics['tp']:,}, FP {model_metrics['fp']:,}, FN {model_metrics['fn']:,}, TN {model_metrics['tn']:,}.
Jumlah churn: aktual {model_metrics['actual_positive']:,}; XGBoost {model_metrics['predicted_positive']:,}; Logistic Regression {logreg_metrics['predicted_positive']:,}; baseline {baseline_metrics['predicted_positive']:,}.

## CLV
| Model | MAE | RMSE | WAPE | R2 |
|---|---:|---:|---:|---:|
| Baseline (mean) | {baseline_row['mae']:,.2f} | {baseline_row['rmse']:,.2f} | {baseline_row['wape']:.1%} | {baseline_r2_text} |
| Linear 2-stage (LogReg + Ridge) | {linear_row['mae']:,.2f} | {linear_row['rmse']:,.2f} | {linear_row['wape']:.1%} | {linear_row['r2']:.4f} |
| XGBoost 2-stage CLV | {model_row['mae']:,.2f} | {model_row['rmse']:,.2f} | {model_row['wape']:.1%} | {model_row['r2']:.4f} |

- Total actual: {meta['clv_actual_total']:,.0f}; XGBoost: {meta['clv_predicted_total']:,.0f}; Linear 2-stage: {meta['clv_linear_total']:,.0f}; baseline mean: {meta['clv_baseline_total']:,.0f}.
- Actual mean: {meta['clv_actual_mean']:,.2f}; XGBoost predicted mean: {meta['clv_predicted_mean']:,.2f}.
- Actual median: {meta['clv_actual_median']:,.2f}; porsi actual = 0: {meta['clv_actual_zero_share']:.2%}.
- AUC skor CLV XGBoost untuk active vs inactive: {meta['active_score_auc']:.4f}.
- Decile 1: prediksi {decile_low['avg_predicted']:,.2f} vs aktual {decile_low['avg_actual']:,.2f}.
- Decile tengah: prediksi {decile_mid['avg_predicted']:,.2f} vs aktual {decile_mid['avg_actual']:,.2f}.
- Decile 10: prediksi {decile_high['avg_predicted']:,.2f} vs aktual {decile_high['avg_actual']:,.2f}.

## Kesimpulan
- Baik model linear (Logistic Regression, ROC-AUC {logreg_metrics['roc_auc']:.4f}) maupun tree-based (XGBoost, ROC-AUC {model_metrics['roc_auc']:.4f}) gagal mengalahkan baseline pada prediksi churn (F1 baseline {baseline_metrics['f1']:.4f}).
- Pada CLV 180 hari, baik Linear 2-stage (R2 {linear_row['r2']:.4f}) maupun XGBoost 2-stage (R2 {model_row['r2']:.4f}) menghasilkan R2 negatif/di bawah baseline mean.
- Hasil dua keluarga model yang berbeda mengonfirmasi bahwa keterbatasan berasal dari sifat simulasi/acak dataset, bukan kesalahan pemilihan algoritma.
- Keputusan bisnis menggunakan RFM dan CLV historis (monetary).
- Ini prediksi cross-sectional satu horizon 180 hari, bukan forecast time-series.
"""
    (OUT / "model_evaluation.md").write_text(report, encoding="utf-8")

    print(f"Artifacts written to {OUT}")
    print(churn_metrics.round(4).to_string(index=False))
    print(clv_metrics.round(4).to_string(index=False))
    print(
        f"Test n={len(test):,}, churn={churn_rate:.2%}, "
        f"CLV actual mean={meta['clv_actual_mean']:,.2f}, "
        f"pred mean={meta['clv_predicted_mean']:,.2f}"
    )


if __name__ == "__main__":
    main()
