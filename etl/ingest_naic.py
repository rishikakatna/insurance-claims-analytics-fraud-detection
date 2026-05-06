"""Bronze ingestion for NAIC-style statutory financial aggregates (proxy / synthetic)."""

from __future__ import annotations

import random

import numpy as np
import pandas as pd

from src.path_utils import ensure_dirs, load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    ensure_dirs(cfg["paths"])
    bronze = root / cfg["paths"]["bronze"]
    bronze.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)
    states = [
        "CA",
        "TX",
        "FL",
        "NY",
        "PA",
        "IL",
        "OH",
        "GA",
        "NC",
        "MI",
    ]
    lines = ["Personal Auto", "Homeowners", "Commercial Multi-Peril", "Workers Comp", "General Liability"]
    rows = []
    for st in states:
        for lob in lines:
            direct_premiums = rng.uniform(50e6, 400e6)
            loss_ratio_core = rng.uniform(0.55, 0.95)
            expense_ratio = rng.uniform(0.22, 0.34)
            claims_incurred = direct_premiums * loss_ratio_core
            uw_expenses = direct_premiums * expense_ratio
            rows.append(
                {
                    "state_code": st,
                    "line_of_business": lob,
                    "direct_premiums_written": round(direct_premiums, 2),
                    "claims_incurred": round(claims_incurred, 2),
                    "underwriting_expenses": round(uw_expenses, 2),
                    "policyholders_surplus_proxy": round(rng.uniform(80e6, 600e6), 2),
                    "loss_ratio_reported": round(loss_ratio_core, 4),
                    "combined_ratio_proxy": round(loss_ratio_core + expense_ratio, 4),
                    "year": 2023,
                }
            )
    df = pd.DataFrame(rows)
    # introduce a few raw issues for silver to clean
    noise_idx = np.random.default_rng(11).choice(df.index, size=3, replace=False)
    df.loc[noise_idx, "state_code"] = df.loc[noise_idx, "state_code"].apply(lambda x: x.lower())
    out = bronze / "naic_financials_raw.csv"
    df.to_csv(out, index=False)
    print(f"NAIC bronze written: {out} ({len(df)} rows)")


if __name__ == "__main__":
    main()
