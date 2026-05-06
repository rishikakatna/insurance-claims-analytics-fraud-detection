"""Gold mart: actuarial aggregates (loss ratio, combined ratio proxies) by geo and LOB."""

from __future__ import annotations

import pandas as pd

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    perf = pd.read_parquet(root / cfg["paths"]["gold"] / "claims_performance_mart.parquet")

    pol_counts = perf.groupby(["state_code", "line_of_business", "submission_quarter"], as_index=False).agg(
        policy_exposure=("policy_id", pd.Series.nunique)
    )
    g = perf.groupby(["state_code", "line_of_business", "submission_quarter"], as_index=False).agg(
        claims_paid=("claims_paid", "sum"),
        premiums_earned=("premiums_earned_period", "sum"),
        operating_expenses=("operating_expenses", "sum"),
        claim_volume=("claim_id", "count"),
        avg_severity=("claim_amount", "mean"),
        denial_count=("is_denied", "sum"),
    )
    g = g.merge(pol_counts, on=["state_code", "line_of_business", "submission_quarter"], how="left")
    g["loss_ratio"] = g["claims_paid"] / g["premiums_earned"].replace(0, pd.NA)
    g["expense_ratio"] = g["operating_expenses"] / g["premiums_earned"].replace(0, pd.NA)
    g["combined_ratio"] = g["loss_ratio"] + g["expense_ratio"]
    g["denial_rate"] = g["denial_count"] / g["claim_volume"].replace(0, pd.NA)
    g["frequency"] = g["claim_volume"] / g["policy_exposure"].replace(0, pd.NA)

    out = root / cfg["paths"]["gold"] / "actuarial_mart.parquet"
    g.to_parquet(out, index=False)
    print(f"Gold actuarial mart: {out} ({len(g)} rows)")


if __name__ == "__main__":
    main()
