# Data Lineage

| Stage | Artifact | Sources | Transform intent |
|-------|----------|---------|------------------|
| Bronze | `bronze/cms_claims_raw.parquet` | CMS open-data API probe + synthetic failover | Persist messy strings, malformed dates, mixed-case payer descriptors for silver profiling. |
| Bronze | `bronze/naic_financials_raw.csv` | Programmatic statutory-style proxy | Simulate NAIC worksheet fields (DPW, incurred losses, expense pressure, combined ratios). |
| Silver | `silver/claims.parquet` | Bronze CMS sample + stochastic claim generator seeded with empirical ratios | Normalize types, unify claim financial fields, synthesize payer mix and operational SLAs for analytics. |
| Silver | `silver/policies.parquet` | Derived from claim policy universe | Emit FNOL-ready policy attributes (coverage, premium, geography). |
| Silver | `silver/cms_clean.parquet` (optional) | CMS bronze | Capture cleaned Part-D / FFS proxy columns for transparency. |
| Gold | `gold/claims_performance_mart.parquet` | Silver claims + policies + NAIC uplift | Produce executive-ready KPI base with benchmarking columns. |
| Gold | `gold/actuarial_mart.parquet` | Performance mart | Summarize ratios, denial pressure, frequencies. |
| Gold | `gold/fraud_mart.parquet` | Silver supervised labels + ensembles | Persist fraud scores for SIU triage overlays. |
| Gold | Additional ML exports | Specialized model scripts | Denial scorer, underwriting risk scorer, forecasting horizon table. |

Downstream lineage:

1. Postgres star schema ingest (`scripts/load_star_schema.py`) mirrors facts/dimensions plus SQL views powering Power BI / Tableau.
2. Optional BigQuery load (`load_to_bigquery.py`) reproduces gold tables for Looker Studio + LookML staging.
3. LookML models (see `/looker`) document semantic measures that match SQL view logic for consistent governance.
