"""Gold mart: claims performance analytics-ready wide table."""

from __future__ import annotations

import pandas as pd

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver = root / cfg["paths"]["silver"]
    gold = root / cfg["paths"]["gold"]
    gold.mkdir(parents=True, exist_ok=True)

    claims = pd.read_parquet(silver / "claims.parquet")
    policies = pd.read_parquet(silver / "policies.parquet")
    naic = pd.read_csv(root / cfg["paths"]["bronze"] / "naic_financials_raw.csv")
    naic["state_code"] = naic["state_code"].str.upper().str.strip()

    pol_cols = ["policy_id", "policy_type", "premium_annual", "coverage_amount", "region", "effective_date"]
    m = claims.merge(policies[pol_cols], on="policy_id", how="left")
    naic_key = naic.rename(columns={"claims_incurred": "naic_claims_incurred_benchmark", "direct_premiums_written": "naic_direct_dw"})
    m = m.merge(
        naic_key[["state_code", "line_of_business", "naic_claims_incurred_benchmark", "naic_direct_dw", "combined_ratio_proxy"]],
        on=["state_code", "line_of_business"],
        how="left",
    )

    m["submission_quarter"] = pd.to_datetime(m["submission_dt"]).dt.to_period("Q").astype(str)
    m["is_denied"] = m["claim_status"].str.lower().eq("denied")
    m["ibnr_proxy"] = (m["claim_amount"] - m["claims_paid"]).clip(lower=0)

    out = gold / "claims_performance_mart.parquet"
    m.to_parquet(out, index=False)
    print(f"Gold claims performance mart: {out} ({len(m)} rows)")


if __name__ == "__main__":
    main()
