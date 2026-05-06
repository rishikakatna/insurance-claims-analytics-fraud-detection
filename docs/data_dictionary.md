# Data Dictionary

Artifacts are generated dynamically by `./run_all.ps1`. Typical fields persist across silver and gold parquet exports alongside PostgreSQL counterparts.

## `silver/claims.parquet`

| Field | Description |
|-------|-------------|
| `claim_id` | Synthetic surrogate claim identifier bridging warehouse facts. |
| `policy_id`, `claimant_id` | Foreign keys aligning to policy and claimant grains. |
| `provider_*` | NPI-aligned provider attributes with specialty and contracting tier. |
| `payer_type` | Claim financing channel (`Medicare`, `Medicaid`, `Commercial`, `Self-pay`). |
| `claim_type` | Operational line (`medical`, `auto`, `property`, `liability`). |
| `line_of_business` | Actuarial book segment tied to statutory NAIC-style benchmarks. |
| `claim_amount` | Incurred indemnity expectation prior to netting recoveries. |
| `claims_paid` | Realized disbursements excluding outstanding reserves / IBNR. |
| `premiums_earned_period` | Earned premium dollars allocated within the analytic window for loss ratio denominators. |
| `submission_dt`, `paid_dt`, `settlement_days` | Cycle-time analytics for SLA/ALOS parallels. |
| `fraud_label` | Scenario label emulating supervised Kaggle-style fraud positives. |

## `silver/policies.parquet`

Premium, exposure, geography, effective dating for FNOL/policy analytics.

## `gold/claims_performance_mart.parquet`

Wide analytic table marrying policies, claimant/provider context, payer economics, benchmarks from NAIC-derived bronze inputs (`naic_claims_incurred_benchmark`, `combined_ratio_proxy`).

## `gold/actuarial_mart.parquet`

Quarterly KPIs aggregated by geography and LOB featuring `loss_ratio`, `expense_ratio`, `combined_ratio`, `frequency`, severity (`avg_severity`), and denial rate.

## Warehouse tables

| Table | Grain | Highlights |
|-------|-------|------------|
| `dim_policy` | Policy version | Coverage, geography, premiums. |
| `dim_provider`, `dim_claimant` | Role dimensions | Supporting population health & network analytics. |
| `fact_claims` | Claim | Monetary measures, payer mix anchors, adjudication timestamps, modeled fraud probabilities. |
| `fact_payments` | Payments | Tracks reimbursement cadence proxies for payer lag analytics. |

## ML outputs (`gold/` + `ml_outputs/`)

- `fraud_mart.parquet`: `fraud_probability`, `fraud_flag` (manual review heuristic), latent label comparisons.
- `denial_scores.parquet`: Probabilities from logistic regression scorer.
- `premium_risk_scores.parquet`: Log-space loss forecasts for underwriting uplift tests.
- `claims_volume_forecasts.parquet`: SARIMAX forward signals for staffing/reserves narratives.
