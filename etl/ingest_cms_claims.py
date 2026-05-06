"""
Bronze ingestion for CMS-style claims proxy data.

Attempts a lightweight pull from CMS open data; falls back to reproducible synthetic
rows so the pipeline runs offline (typical for local portfolio environments).
"""

from __future__ import annotations

import random

import pandas as pd
import requests

from src.path_utils import ensure_dirs, load_yaml_config, repo_root

CMS_SAMPLE = (
    "https://data.cms.gov/provider-data/api/1/datastore/query/"
    "4ucr-ynxf/0?limit=500&offset=0"
)


def _fetch_cms_sample() -> pd.DataFrame | None:
    try:
        r = requests.get(CMS_SAMPLE, timeout=30)
        r.raise_for_status()
        payload = r.json()
        rows = payload.get("data") or payload.get("results") or payload.get("records")
        if not rows:
            return None
        return pd.DataFrame(rows)
    except Exception:
        return None


def _synthetic_cms_rows(n: int, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    npis = [f"{rng.randint(10**9, 10**10-1)}" for _ in range(max(50, n // 50))]
    rows = []
    for i in range(n):
        npi = npis[rng.randint(0, len(npis) - 1)]
        rows.append(
            {
                "claim_id_raw": f"CMS-BRNZ-{i:06d}",
                "prvdr_npi": npi,
                "clm_type": rng.choice(["MED", "medical", "PHARM", ""]),
                "clm_amt": rng.choice([None, round(rng.uniform(200, 90000), 2)]),
                "srvc_from_dt": rng.choice(["2023-13-40", "2023-01-15", "01/15/2023", "2023-01-15"]),
                "payer_cd": rng.choice(["MEDICARE", "COMM", "medicaid ", ""]),
                "diag_cat": rng.choice(["circulatory", "injury", "respiratory", ""]),
                "encoding_issue": "Renée\u2019s Clinic" if i % 97 == 0 else "Generic Provider",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    bronze = root / cfg["paths"]["bronze"]
    ensure_dirs(cfg["paths"])
    bronze.mkdir(parents=True, exist_ok=True)

    df = _fetch_cms_sample()
    if df is None or df.empty:
        n = int(cfg.get("cms", {}).get("fallback_synthetic_rows", 5000))
        df = _synthetic_cms_rows(n)
        source = "synthetic_fallback"
    else:
        source = "cms_open_data_sample"

    raw_path = bronze / "cms_claims_raw.parquet"
    df.to_parquet(raw_path, index=False)
    meta = pd.DataFrame([{"source": source, "rows": len(df)}])
    meta.to_csv(bronze / "cms_ingest_metadata.csv", index=False)
    print(f"CMS bronze written: {raw_path} ({len(df)} rows, {source})")


if __name__ == "__main__":
    main()
