"""Silver: clean CMS bronze + generate synthetic claim-level fact rows for analytics."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from src.path_utils import load_yaml_config, repo_root


def _clean_naic_for_join(root, cfg) -> pd.DataFrame:
    naic = pd.read_csv(root / cfg["paths"]["bronze"] / "naic_financials_raw.csv")
    naic["state_code"] = naic["state_code"].str.upper().str.strip()
    naic["line_of_business"] = naic["line_of_business"].str.strip()
    return naic


def _parse_messy_date(val) -> pd.Timestamp | pd.NaT:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return pd.NaT
    s = str(val).strip()
    if not s:
        return pd.NaT
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return pd.to_datetime(datetime.strptime(s, fmt))
        except ValueError:
            continue
    try:
        return pd.to_datetime(s, errors="coerce")
    except Exception:
        return pd.NaT


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    bronze = root / cfg["paths"]["bronze"]
    silver_dir = root / cfg["paths"]["silver"]
    silver_dir.mkdir(parents=True, exist_ok=True)

    cms = pd.read_parquet(bronze / "cms_claims_raw.parquet")
    naic = _clean_naic_for_join(root, cfg)

    rng = np.random.default_rng(42)
    n = min(12000, max(6000, len(cms) * 2))

    lob_choices = naic["line_of_business"].unique().tolist()
    state_choices = naic["state_code"].unique().tolist()

    claim_ids = [f"CLM-{i:07d}" for i in range(n)]
    policy_ids = [f"POL-{rng.integers(1, n // 40):06d}" for _ in range(n)]
    claimant_ids = [f"CTM-{rng.integers(1, max(700, n // 25)):06d}" for _ in range(n)]

    if "prvdr_npi" in cms.columns:
        npi_pool = cms["prvdr_npi"].dropna().astype(str).unique().tolist()
    else:
        npi_pool = [str(rng.integers(10**9, 10**10 - 1)) for _ in range(200)]
    if len(npi_pool) < 20:
        npi_pool = [str(rng.integers(10**9, 10**10 - 1)) for _ in range(200)]

    prov_npi = [str(rng.choice(npi_pool)) for _ in range(n)]

    payer_type = rng.choice(["Medicare", "Medicaid", "Commercial", "Self-pay"], size=n, p=[0.25, 0.15, 0.55, 0.05])
    claim_type = rng.choice(["medical", "auto", "property", "liability"], size=n, p=[0.45, 0.25, 0.2, 0.1])
    line_of_business = rng.choice(lob_choices, size=n)
    state_code = rng.choice(state_choices, size=n)

    base_amt = rng.lognormal(mean=8.5, sigma=1.1, size=n).clip(150, 250_000)
    claim_amount = np.round(base_amt, 2)

    provider_denial_hist = rng.uniform(0.02, 0.28, size=n)
    payer_adj = np.where(payer_type == "Medicare", 0.92, np.where(payer_type == "Medicaid", 0.88, 1.0))
    denial_prob = np.clip(0.08 + provider_denial_hist * 0.35 + (payer_type == "Self-pay") * 0.12, 0.02, 0.55)
    denied = rng.binomial(1, denial_prob)
    claim_status = np.where(denied, "denied", rng.choice(["approved", "approved", "approved", "paid"], size=n))

    claims_paid = np.where(denied, 0, np.round(claim_amount * payer_adj * rng.uniform(0.65, 1.0, size=n), 2))

    prem_by_pol = pd.Series(policy_ids).groupby(policy_ids).transform("count")
    premiums_earned_period = np.round(claim_amount / np.maximum(prem_by_pol, 1) * rng.uniform(0.9, 1.4, size=n), 2)
    operating_expenses = np.round(premiums_earned_period * rng.uniform(0.18, 0.32, size=n), 2)

    submission_dt = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 650, size=n), unit="D")
    decision_lag = rng.integers(2, 60, size=n)
    pay_lag = np.where(denied, 0, rng.integers(5, 120, size=n))
    decision_dt = submission_dt + pd.to_timedelta(decision_lag, unit="D")
    paid_dt = np.where(denied, pd.NaT, decision_dt + pd.to_timedelta(pay_lag, unit="D"))
    settlement_days = np.where(denied, decision_lag, decision_lag + pay_lag).astype(int)

    icd_category = rng.choice(["circulatory", "injury", "respiratory", "endo", "msk"], size=n)
    fnol_dt = submission_dt - pd.to_timedelta(rng.integers(0, 36, size=n), unit="h")

    fraud_features = (
        np.log1p(claim_amount) * 0.15
        + provider_denial_hist * 0.4
        + (payer_type == "Commercial") * 0.2
        + rng.normal(0, 0.35, size=n)
    )
    fraud_label = (fraud_features > np.quantile(fraud_features, 0.88)).astype(int)

    df_o = pd.DataFrame({"_i": np.arange(n), "policy_id": policy_ids, "submission_dt": submission_dt}).sort_values(
        ["policy_id", "submission_dt"]
    )
    df_o["days_since_last_claim"] = df_o.groupby("policy_id")["submission_dt"].diff().dt.days.fillna(999).astype(int)
    df_o = df_o.sort_values("_i")
    days_since_last = df_o["days_since_last_claim"].to_numpy()

    geo_anomaly = ((claim_type == "auto") & (state_code == "NY") & (rng.random(size=n) < 0.07)).astype(int)

    denial_reason_code = np.where(
        denied,
        rng.choice(["CO-16", "CO-50", "PR-96", "PROC", "ELG"], size=n),
        None,
    )

    prov_name = [re.sub(r"[^\x00-\x7F]+", " ", str(x))[:120] for x in rng.choice(["Acme Health", "Summit Care", "Lakeview", "Metro"], size=n)]

    claims = pd.DataFrame(
        {
            "claim_id": claim_ids,
            "policy_id": policy_ids,
            "claimant_id": claimant_ids,
            "provider_npi": prov_npi,
            "provider_name": prov_name,
            "specialty": rng.choice(["Internal Med", "Ortho", "ER", "FP", "PT"], size=n),
            "provider_state": state_code,
            "network_tier": rng.choice(["preferred", "standard", "oop"], size=n, p=[0.45, 0.45, 0.1]),
            "payer_type": payer_type,
            "claim_type": claim_type,
            "line_of_business": line_of_business,
            "state_code": state_code,
            "claim_status": claim_status,
            "denial_reason_code": denial_reason_code,
            "claim_amount": claim_amount,
            "claims_paid": claims_paid,
            "premiums_earned_period": premiums_earned_period,
            "operating_expenses": operating_expenses,
            "submission_dt": submission_dt,
            "decision_dt": decision_dt,
            "paid_dt": paid_dt,
            "settlement_days": settlement_days,
            "icd_category": icd_category,
            "fnol_dt": fnol_dt,
            "age_band": rng.choice(["18-34", "35-54", "55-64", "65+"], size=n, p=[0.2, 0.35, 0.25, 0.2]),
            "gender_code": rng.choice(["M", "F"], size=n),
            "claimant_state": state_code,
            "risk_tier": rng.choice(["low", "medium", "high"], size=n, p=[0.55, 0.35, 0.1]),
            "fraud_label": fraud_label,
            "days_since_last_claim": days_since_last,
            "geo_anomaly_flag": geo_anomaly,
            "submission_hour": rng.integers(0, 24, size=n),
            "provider_denial_hist": np.round(provider_denial_hist, 4),
            "diag_category": icd_category,
        }
    )

    if "clm_amt" in cms.columns:
        cms_clean = cms.rename(
            columns={
                "prvdr_npi": "provider_npi_raw",
                "clm_type": "claim_type_raw",
                "payer_cd": "payer_raw",
            }
        )
        cms_clean["clm_amt"] = pd.to_numeric(cms_clean["clm_amt"], errors="coerce")
        if "srvc_from_dt" in cms_clean.columns:
            cms_clean["srvc_from_dt_parsed"] = cms_clean["srvc_from_dt"].apply(_parse_messy_date)
        cms_clean.to_parquet(silver_dir / "cms_clean.parquet", index=False)

    claims.to_parquet(silver_dir / "claims.parquet", index=False)
    print(f"Silver claims written: {silver_dir / 'claims.parquet'} ({len(claims)} rows)")


if __name__ == "__main__":
    main()
