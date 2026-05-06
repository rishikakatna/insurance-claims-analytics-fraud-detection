"""Interpretable denial classifier using logistic regression."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver = root / cfg["paths"]["silver"]
    out_dir = root / cfg["paths"]["ml_outputs"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (root / cfg["paths"]["gold"]).mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(silver / "claims.parquet")
    y = df["claim_status"].str.lower().eq("denied").astype(int)
    df["amount_z"] = (df["claim_amount"] - df.groupby("icd_category")["claim_amount"].transform("median")) / df.groupby(
        "icd_category"
    )["claim_amount"].transform("std").replace(0, np.nan)
    df["amount_z"] = df["amount_z"].fillna(0)
    df["days_to_submit"] = (pd.to_datetime(df["submission_dt"]) - pd.to_datetime(df["fnol_dt"])).dt.total_seconds() / 86400.0

    feature_cols = [
        "claim_type",
        "payer_type",
        "provider_denial_hist",
        "icd_category",
        "amount_z",
        "days_to_submit",
    ]
    X = df[feature_cols]
    cats = ["claim_type", "payer_type", "icd_category"]
    nums = [c for c in feature_cols if c not in cats]
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cats), ("num", StandardScaler(), nums)])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=17, stratify=y)
    clf = Pipeline(
        steps=[
            ("prep", pre),
            ("model", LogisticRegression(max_iter=200, class_weight="balanced", solver="saga")),
        ]
    )
    clf.fit(X_train, y_train)
    prob_test = clf.predict_proba(X_test)[:, 1]
    roc = roc_auc_score(y_test, prob_test)
    report = classification_report(y_test, (prob_test >= 0.5).astype(int), output_dict=True, zero_division=0)

    full_prob = clf.predict_proba(df[feature_cols])[:, 1]
    out_df = df[["claim_id"]].assign(denial_probability=full_prob)
    out_df.to_parquet(root / cfg["paths"]["gold"] / "denial_scores.parquet", index=False)

    payload = {"roc_auc": float(roc), "classification_report": report, "framing": "pre_submission high-risk routing"}
    (out_dir / "denial_model_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Denial model complete: ROC-AUC={roc:.3f}")


if __name__ == "__main__":
    main()
