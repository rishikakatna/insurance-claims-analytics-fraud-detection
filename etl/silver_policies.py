"""Silver: policy-level attributes (synthetic FNOL / policy dimension)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    silver_dir = root / cfg["paths"]["silver"]
    claims = pd.read_parquet(silver_dir / "claims.parquet")

    pol = (
        claims[
            [
                "policy_id",
                "line_of_business",
                "state_code",
            ]
        ]
        .drop_duplicates("policy_id")
        .rename(columns={"state_code": "policy_state"})
    )

    rng = np.random.default_rng(99)
    pol["policy_type"] = pol["line_of_business"].map(
        {
            "Personal Auto": "auto_package",
            "Homeowners": "ho3",
            "Commercial Multi-Peril": "commercial_package",
            "Workers Comp": "wc_statutory",
            "General Liability": "gl_occurrence",
        }
    ).fillna("package")
    pol["premium_annual"] = np.round(rng.uniform(900, 6200, size=len(pol)), 2)
    pol["coverage_amount"] = np.round(pol["premium_annual"].to_numpy() * rng.uniform(2.8, 6.5, size=len(pol)), 2)
    pol["region"] = pol["policy_state"].map(
        {
            "CA": "West",
            "TX": "South",
            "FL": "South",
            "NY": "Northeast",
            "PA": "Northeast",
            "IL": "Midwest",
            "OH": "Midwest",
            "GA": "South",
            "NC": "South",
            "MI": "Midwest",
        }
    ).fillna("Other")
    pol["state_code"] = pol["policy_state"]
    pol["effective_date"] = pd.to_datetime("2022-06-01")

    pol = pol[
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
    out = silver_dir / "policies.parquet"
    pol.to_parquet(out, index=False)
    print(f"Silver policies written: {out} ({len(pol)} rows)")


if __name__ == "__main__":
    main()
