"""Premium / loss modeling with Gradient Boosted Trees regression."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver = root / cfg["paths"]["silver"]
    pol = pd.read_parquet(silver / "policies.parquet")
    df = pd.read_parquet(silver / "claims.parquet").merge(
        pol[["policy_id", "premium_annual", "coverage_amount", "policy_type", "region"]], on="policy_id"
    )

    grp = df.groupby("policy_id")["claim_id"].transform("count")
    df["prior_claim_count_proxy"] = grp - 1
    df["target_loss"] = np.log1p(df["claims_paid"].clip(lower=0))

    cats = ["age_band", "region", "policy_type", "claim_type"]
    nums = ["coverage_amount", "premium_annual", "prior_claim_count_proxy"]

    ambiguous = [c for c in cats + nums if c not in df.columns]
    if ambiguous:
        raise RuntimeError(f"Missing expected columns for premium risk model: {ambiguous}")

    X = df[cats + nums].copy()
    y = df["target_loss"]

    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cats), ("num", "passthrough", nums)])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=3)

    pipe = Pipeline(
        steps=[
            ("prep", pre),
            ("model", HistGradientBoostingRegressor(max_depth=8, learning_rate=0.06, max_iter=240, random_state=3)),
        ]
    )
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    metrics = {"mae_log_space": float(mean_absolute_error(y_test, pred)), "r2_log_space": float(r2_score(y_test, pred))}
    preds = pd.DataFrame({"claim_id": df["claim_id"], "predicted_log_loss": pipe.predict(df[cats + nums])})

    preds.to_parquet(root / cfg["paths"]["gold"] / "premium_risk_scores.parquet", index=False)
    out_dir = root / cfg["paths"]["ml_outputs"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "premium_risk_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Premium risk model complete MAE(log1p paid)={metrics['mae_log_space']:.3f}")


if __name__ == "__main__":
    main()
