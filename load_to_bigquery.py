"""
Push gold analytics marts into BigQuery for Looker Studio connectivity.

Loads only when BIGQUERY_PROJECT_ID is set and Application Default Credentials
are configured (recommended: `gcloud auth application-default login`).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    root = repo_root()
    load_dotenv(root / ".env")
    cfg = load_yaml_config()
    project_id = os.environ.get("BIGQUERY_PROJECT_ID") or os.environ.get("GCP_PROJECT_ID")
    dataset_id = os.environ.get("BIGQUERY_DATASET", "insurance_analytics")
    if not project_id:
        print("Skipping BigQuery upload: BIGQUERY_PROJECT_ID unset.")
        return

    gold = root / cfg["paths"]["gold"]
    targets = [
        ("claims_performance_mart", gold / "claims_performance_mart.parquet"),
        ("actuarial_mart", gold / "actuarial_mart.parquet"),
        ("fraud_mart", gold / "fraud_mart.parquet"),
        ("denial_scores", gold / "denial_scores.parquet"),
        ("premium_risk_scores", gold / "premium_risk_scores.parquet"),
        ("claims_volume_forecasts", gold / "claims_volume_forecasts.parquet"),
    ]

    from google.cloud import bigquery

    client = bigquery.Client(project=project_id)

    ds_ref = bigquery.Dataset(f"{project_id}.{dataset_id}")
    ds_ref.location = os.environ.get("BIGQUERY_LOCATION", "US")
    try:
        client.create_dataset(ds_ref, exists_ok=True)
    except Exception:
        pass

    for table_suffix, parquet_path in targets:
        if not parquet_path.exists():
            print(f"Skip missing parquet: {parquet_path}")
            continue
        table_id = f"{project_id}.{dataset_id}.{table_suffix}"
        df = pd.read_parquet(parquet_path)
        job_config = bigquery.LoadJobConfig()
        load_job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
        load_job.result()
        print(f"Loaded {len(df)} rows -> {table_id}")


if __name__ == "__main__":
    main()
