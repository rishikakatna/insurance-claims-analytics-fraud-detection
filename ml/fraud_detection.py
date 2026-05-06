"""Fraud classifier: Random Forest vs XGBoost with SHAP and business framing."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    auc,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver = root / cfg["paths"]["silver"]
    gold = root / cfg["paths"]["gold"]
    art = root / cfg["paths"]["artifacts"]
    out_dir = root / cfg["paths"]["ml_outputs"]
    gold.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    art.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(silver / "claims.parquet")
    y = df["fraud_label"].astype(int)
    feature_cols = [
        "claim_amount",
        "provider_denial_hist",
        "days_since_last_claim",
        "icd_category",
        "geo_anomaly_flag",
        "submission_hour",
        "payer_type",
        "claim_type",
    ]
    X = df[feature_cols]

    cat_cols = ["icd_category", "payer_type", "claim_type"]
    num_cols = [c for c in feature_cols if c not in cat_cols]

    pre = ColumnTransformer(
        [
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("num", "passthrough", num_cols),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    rf = Pipeline(
        steps=[
            ("prep", pre),
            (
                "model",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=12,
                    class_weight="balanced_subsample",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    rf.fit(X_train, y_train)
    rf_prob = rf.predict_proba(X_test)[:, 1]

    xgb_clf = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        random_state=42,
    )
    xgb_clf.fit(pre.fit_transform(X_train), y_train)
    xgb_prob = xgb_clf.predict_proba(pre.transform(X_test))[:, 1]

    def metrics(name: str, prob: np.ndarray) -> dict:
        pred = (prob >= 0.5).astype(int)
        fp_rate, tp_rate, _ = roc_curve(y_test, prob)
        return {
            "model": name,
            "auc": float(auc(fp_rate, tp_rate)),
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "f1": float(f1_score(y_test, pred, zero_division=0)),
            "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        }

    rf_m = metrics("random_forest", rf_prob)
    xgb_m = metrics("xgboost", xgb_prob)
    best = xgb_m if xgb_m["auc"] >= rf_m["auc"] else rf_m

    full_X = df[feature_cols]

    if best["model"] == "xgboost":
        full_prob = xgb_clf.predict_proba(pre.transform(full_X))[:, 1]
    else:
        full_prob = rf.predict_proba(full_X)[:, 1]

    review_threshold = float(np.quantile(full_prob, 0.95))
    fraud_mart = df[["claim_id"]].copy()
    fraud_mart["fraud_probability"] = full_prob
    fraud_mart["fraud_flag"] = full_prob >= review_threshold
    fraud_mart["fraud_label_true"] = df["fraud_label"].astype(int)
    fraud_mart.to_parquet(gold / "fraud_mart.parquet", index=False)

    top5_exposure = float(df.loc[fraud_mart["fraud_flag"], "claim_amount"].sum())
    metrics_payload = {"random_forest": rf_m, "xgboost": xgb_m, "selected": best}
    metrics_payload["business_framing"] = {
        "review_queue_rule": "top_5_percent_by_score",
        "estimated_exposure_flagged_usd": round(top5_exposure, 2),
        "note": "Exposure is simulated claim dollars in queue for manual SIU review.",
    }
    (out_dir / "fraud_model_metrics.json").write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    try:
        explainer = shap.TreeExplainer(xgb_clf)
        sample = pre.transform(full_X.iloc[: min(400, len(full_X))])
        shap_values = explainer.shap_values(sample)
        shap.summary_plot(shap_values, sample, show=False, plot_type="bar", max_display=12)
        plt.tight_layout()
        plt.savefig(art / "shap_fraud_xgboost.png", dpi=150)
        plt.close()
    except Exception as exc:  # pragma: no cover - visualization optional in headless
        print(f"SHAP plot skipped: {exc}")

    print(f"Fraud model complete. Selected: {best['model']} AUC={best['auc']:.3f}")


if __name__ == "__main__":
    main()
