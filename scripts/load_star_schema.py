"""Load star schema from silver/gold parquet files."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sqlalchemy import text

from src.db_connection import get_engine
from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver = root / cfg["paths"]["silver"]
    gold = root / cfg["paths"]["gold"]

    claims = pd.read_parquet(silver / "claims.parquet")
    policies = pd.read_parquet(silver / "policies.parquet")
    fraud = pd.read_parquet(gold / "fraud_mart.parquet")

    eng = get_engine()

    with eng.begin() as conn:
        conn.execute(text("TRUNCATE fact_payments, fact_claims, dim_claimant, dim_provider, dim_policy RESTART IDENTITY CASCADE"))

    dim_policy = (
        policies[
            [
                "policy_id",
                "policy_type",
                "line_of_business",
                "premium_annual",
                "coverage_amount",
                "region",
                "state_code",
                "effective_date",
            ]
        ]
        .drop_duplicates("policy_id")
        .reset_index(drop=True)
    )
    dim_policy.to_sql("dim_policy", eng, if_exists="append", index=False)

    prov = (
        claims[["provider_npi", "provider_name", "specialty", "provider_state", "network_tier"]]
        .drop_duplicates(subset=["provider_npi"])
        .rename(columns={"provider_state": "state_code"})
    )
    prov.to_sql("dim_provider", eng, if_exists="append", index=False)

    clam = claims[["claimant_id", "age_band", "gender_code", "claimant_state", "risk_tier"]].drop_duplicates(subset=["claimant_id"])
    clam = clam.rename(columns={"claimant_state": "state_code"})
    clam.to_sql("dim_claimant", eng, if_exists="append", index=False)

    pol_map = pd.read_sql(text("SELECT policy_sk, policy_id FROM dim_policy"), eng).set_index("policy_id")["policy_sk"].to_dict()
    pr_map = pd.read_sql(text("SELECT provider_sk, provider_npi FROM dim_provider"), eng).set_index("provider_npi")["provider_sk"].to_dict()
    cl_map = pd.read_sql(text("SELECT claimant_sk, claimant_id FROM dim_claimant"), eng).set_index("claimant_id")["claimant_sk"].to_dict()

    fact = claims.merge(fraud[["claim_id", "fraud_probability", "fraud_flag"]], on="claim_id", how="left")
    fact["fraud_probability"] = fact["fraud_probability"].fillna(0.0)
    fact["fraud_flag"] = fact["fraud_flag"].fillna(False).astype(bool)
    fact["policy_sk"] = fact["policy_id"].map(pol_map)
    fact["provider_sk"] = fact["provider_npi"].astype(str).map(pr_map)
    fact["claimant_sk"] = fact["claimant_id"].map(cl_map)

    fact_rows = pd.DataFrame(
        {
            "claim_id": fact["claim_id"],
            "policy_sk": fact["policy_sk"].astype(int),
            "provider_sk": fact["provider_sk"].astype(int),
            "claimant_sk": fact["claimant_sk"].astype(int),
            "payer_type": fact["payer_type"].astype(str),
            "claim_type": fact["claim_type"].astype(str),
            "claim_status": fact["claim_status"].astype(str),
            "denial_reason_code": fact.get("denial_reason_code"),
            "claim_amount": fact["claim_amount"].astype(float),
            "claims_paid": fact["claims_paid"].astype(float),
            "premiums_earned": fact["premiums_earned_period"].astype(float),
            "operating_expenses": fact["operating_expenses"].astype(float),
            "submission_dt": pd.to_datetime(fact["submission_dt"]).dt.date,
            "decision_dt": pd.to_datetime(fact["decision_dt"]).dt.date,
            "payment_dt": pd.to_datetime(fact["paid_dt"]).dt.date,
            "settlement_days": fact["settlement_days"].astype(int),
            "icd_category": fact["icd_category"].astype(str),
            "fnol_dt": pd.to_datetime(fact["fnol_dt"]),
            "fraud_flag": fact["fraud_flag"].astype(bool),
            "fraud_probability": fact["fraud_probability"].astype(float),
        }
    )
    fact_rows.to_sql("fact_claims", eng, if_exists="append", index=False)

    pays = pd.DataFrame(
        {
            "claim_id": fact["claim_id"],
            "payer_type": fact["payer_type"],
            "payment_amount": fact["claims_paid"].clip(lower=0),
            "payment_dt": pd.to_datetime(fact["paid_dt"]).dt.date,
            "payment_lag_days": np.maximum((pd.to_datetime(fact["paid_dt"]) - pd.to_datetime(fact["submission_dt"])).dt.days, 0),
            "payment_type": np.where(fact["claim_status"].str.lower().eq("denied"), "denied_zero", "indemnity"),
            "reversal_flag": False,
        }
    )
    pays.to_sql("fact_payments", eng, if_exists="append", index=False)
    print("Star schema populated from parquet.")


if __name__ == "__main__":
    main()
