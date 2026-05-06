"""Pure functions for reusable ETL transforms (unit-tested)."""

from __future__ import annotations

import pandas as pd


def normalize_state_codes(series: pd.Series) -> pd.Series:
    return series.astype(str).str.upper().str.strip().str.slice(0, 2)


def parse_currency(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")
