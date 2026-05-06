# System Architecture

The platform follows an opinionated medallion layering pattern with PostgreSQL acting as the local warehouse star schema while BigQuery (optional) fronts Looker Studio for cloud-native dashboards.

```mermaid
flowchart TB
    subgraph sources [Trusted / Curated Proxies]
        CMS[CMS open data proxies]
        NAIC[NAIC-style statutory KPIs]
        Kaggle[Kaggle-derived labels optional]
        SYN[Synthetic FNOL & policies]
    end

    subgraph bronze [Bronze]
        BRZ[(Raw CSV / Parquet)]
    end

    subgraph silver [Silver]
        SLV[(Typed / cleaned claims & policies)]
    end

    subgraph gold [Gold]
        GCLAIMS[(claims_performance_mart)]
        GACT[(actuarial_mart)]
        GFRAUD[(fraud_mart)]
    end

    subgraph warehouse [Warehouse]
        PG[(PostgreSQL star schema)]
    end

    subgraph cloud [Cloud Analytics]
        BQ[(BigQuery datasets)]
        LKS[Looker Studio]
        PBI[Power BI]
        TB[Tableau]
    end

    subgraph ml [Predictive Models]
        M1[Fraud ensembles]
        M2[Denial classifier]
        M3[Premium GBM risk]
        M4[SARIMAX forecasts]
    end

    CMS --> BRZ
    NAIC --> BRZ
    Kaggle -. optional .-> SYN
    SYN --> BRZ

    BRZ --> SLV
    SLV --> GCLAIMS
    SLV --> GACT

    SLV --> M1
    SLV --> M2
    SLV --> M3
    SLV --> M4
    M1 --> GFRAUD
```

> Note: Mermaid aggregates the ML stage for readability—each model script writes parquet/JSON artifacts under `gold/` and `ml_outputs/`.

## Runtime components

| Component | Responsibility |
|-----------|----------------|
| Dockerized PostgreSQL (`docker-compose.yml`) | Holds `dim_*` tables, `fact_*` tables, and analytics views exposed to BI tools via JDBC/ODBC. |
| Python ETL | Materializes parquet in `bronze/`, `silver/`, `gold/` for medallion reproducibility independent of Postgres. |
| Machine learning notebooks-as-scripts | Persist metrics for README storytelling (`ml_outputs/*.json`). |
| `load_to_bigquery.py` | Optional bridge for Looker Studio + BigQuery (Google free tier tolerable loads). |

## Tooling overlays

Power BI attaches to Postgres or parquet via gateway; Tableau leverages the curated views for semantic consistency; Looker combines LookML semantic models (see `/looker`) with Studio dashboards pointed at BigQuery clones of the parquet tables.
