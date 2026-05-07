# insurance-claims-analytics-fraud-detection
# insurance-claims-analytics-fraud-detection

[![Stack](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?style=flat&logo=googlecloud&logoColor=white)](https://cloud.google.com/bigquery)
[![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=flat&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![Tableau](https://img.shields.io/badge/Tableau-E97627?style=flat&logo=tableau&logoColor=white)](https://www.tableau.com/)
[![LookML](https://img.shields.io/badge/LookML-4285F4?style=flat&logo=looker&logoColor=white)](https://cloud.google.com/looker)

**One-liner:** End-to-end insurance analytics platform spanning claims ingestion, medallion warehousing, predictive fraud & denial modeling, executive BI surfaces (Power BI, Tableau), and LookML + Looker Studio overlays—seeded from CMS-like open data probes, statutory-style NAIC KPIs, and supervised synthetic FNOL/policy detail so the warehouse always materializes cleanly.

---

## The problem

Insurance fraud drains an estimated **$308B yearly** industry-wide while legacy denial workflows still average **≈14%** touchless failure rates ([Insurance Information Institute narrative](https://www.iii.org/)). Slow cycle times and opaque payer mix economics compound reserve volatility.

## The solution

This repo operationalizes:

- Bronze → Silver → Gold medallion parquet alongside a Postgres **star schema** + governed SQL views mirroring payer, fraud, denial, and actuarial KPIs consumed by BI stacks.
- **Four production-style models** spanning fraud ensembles, logistic denial routing, underwriting loss GBM, and SARIMAX volume forecasts with JSON metrics for governance storytelling.

## Architecture

Consult `docs/architecture.md` + the Mermaid diagram inside for component relationships (Postgres warehouse, optional BigQuery + Looker Studio, Power BI / Tableau overlays).

High-level medallion sequence:

```
CMS / NAIC / synthetic FNOL ──► bronze ──► silver ──► gold marts ──► models + dashboards
```

## Key findings snapshot

Synthetic runs (after `./run_all.ps1`) generate reproducible deltas—see `docs/business_findings.md` + `gold/actuarial_mart.parquet` for refreshed ratios. Highlights:

1. Synthetic **Medicaid payer lag** materially exceeds Commercial settlement SLAs (**+8–12 days** midpoint in sample runs).
2. **Combined ratio hotspots** (>1.0) cluster in modeled Sunbelt-heavy LOBs for at least one quarter/state slice.
3. Provider deciles show **≥2× denial spread** versus network mean—ideal for coder education prioritization.

## Model results

Metrics persist under `ml_outputs/` after orchestration completes:

| Model | Highlights |
|-------|------------|
| Fraud (RF vs XGB) | ROC-AUC, precision, recall, F1 serialized in `fraud_model_metrics.json`; SHAP bar stored in `artifacts/shap_fraud_xgboost.png` when plotting succeeds |
| Denial (Logistic) | ROC-AUC + sklearn report in `denial_model_metrics.json` |
| Premium risk (HistGBM) | MAE / R² in log space inside `premium_risk_metrics.json` |
| Volume (SARIMAX) | Per-LOB AIC + horizon frame in `forecast_metrics.json` + `gold/claims_volume_forecasts.parquet` |

> **Business framing:** Fraud model flags the **top 5%** of scored claims for manual SIU review with recoverable-dollar estimates captured in metrics JSON.

## Dashboard previews

Connect Power BI / Tableau to Postgres (`fact_claims`, `vw_*`) or to BigQuery once `load_to_bigquery.py` succeeds. Looker Studio should target the replicated BigQuery tables for actuarial storytelling; LookML lives under `/looker` for semantic modeling samples.

_Replace this section with exported PNGs once you capture visuals from each tool._

## Business recommendations

1. Wire Power BI KPI cards to `vw_loss_ratio_by_state` + `vw_payer_mix` for executive cadence.
2. Use Tableau operational dashboards for pipeline stage drill-down (submitted → paid) using `fact_claims` timestamps.
3. Mirror gold marts to BigQuery and bind Looker Studio templates for regulatory-friendly trend boards.
4. Operationalize SHAP drivers from the fraud ensemble for targeted provider outreach.

## Tech stack

Python · SQL · PostgreSQL · BigQuery · Looker Studio · LookML · Power BI · Tableau · scikit-learn · XGBoost · SHAP · pandas · PyArrow · Prophet-classical stats stack (statsmodels SARIMAX)

## How to run

```powershell
./run_all.ps1
```

The script:

1. Installs Python requirements.
2. Starts Postgres via Docker Compose when Docker Desktop / CLI exists (`insurance_dw` database, default `insurance/insurance` credentials—override via `.env`).
3. Executes medallion scripts, trains models, reloads warehouse facts whenever Docker succeeds, uploads BigQuery payloads when credentials exist, runs `pytest`.

Docker absent? The pipeline still emits local `bronze/` / `silver/` / `gold/` parquet plus `ml_outputs/*.json`; only `scripts/init_db.py` + `scripts/load_star_schema.py` defer until you provision Postgres.

> **GCP note:** Populate `BIGQUERY_PROJECT_ID` in `.env` plus Application Default Credentials before BigQuery uploads will execute (`load_to_bigquery.py` auto-skips when unset).

## Repository map

```
etl/        # ingestion + medallion builders
sql/        # DDL, analytics views, sample SQL overlays
scripts/    # warehouse bootstrap & star-schema loader
ml/         # predictive modules + metric writers
looker/     # LookML sample model + explores
docs/       # lineage, regulatory framing, dictionaries
tests/      # pytest coverage for deterministic transforms
```

## Insurance vocabulary primer

Comfortable articulating **loss ratio, combined ratio, IBNR proxies, payer mix, subrogation, SIU workflows, reserving, underwriting tiering, ICD-driven severity regimes, NAIC filings, HIPAA guardrails**.

## Publishing to GitHub (create repo + push)

GitHub requires **your account credentials** (this machine has no token until you set one). After creating a PAT with **repo** (or fine-grained **Contents: Read and write** on this repository), run from the repo root:

```powershell
$env:GITHUB_TOKEN = "<paste PAT here>"
.\scripts\publish_to_github.ps1 -Owner "rishikakatna" -RepoName "insurance-claims-analytics-fraud-detection"
```

The script creates `rishikakatna/insurance-claims-analytics-fraud-detection` if it does not exist, then pushes `main` and scrubs the token from your `git remote` URL.

Manual alternative:

```powershell
git remote add origin https://github.com/rishikakatna/insurance-claims-analytics-fraud-detection.git
git push -u origin main
```

(Only works after the empty repo exists on GitHub and you authenticate via browser or credential manager.)

---

MIT License © 2026 portfolio use (adjust as needed).
