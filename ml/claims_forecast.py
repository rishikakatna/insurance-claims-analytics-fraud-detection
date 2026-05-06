"""Monthly claims volume forecasting by line of business (SARIMAX-style)."""

from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.path_utils import load_yaml_config, repo_root


def main() -> None:
    cfg = load_yaml_config()
    root = repo_root()
    df = pd.read_parquet(root / cfg["paths"]["silver"] / "claims.parquet")
    df["month"] = pd.to_datetime(df["submission_dt"]).dt.to_period("M").dt.to_timestamp()

    out_dir = root / cfg["paths"]["ml_outputs"]
    out_dir.mkdir(parents=True, exist_ok=True)
    gold_dir = root / cfg["paths"]["gold"]
    gold_dir.mkdir(parents=True, exist_ok=True)

    summaries = []
    rows = []
    for lob, g in df.groupby("line_of_business"):
        ts = g.groupby("month").size().astype(float)
        ts = ts.sort_index()
        if ts.sum() < 30 or len(ts) < 6:
            summaries.append({"line_of_business": lob, "status": "skipped_insufficient_history", "points": int(len(ts))})
            continue
        use_season = int(len(ts)) >= 24
        seasonal_order = (1, 0, 1, 12) if use_season else (0, 0, 0, 0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                model = SARIMAX(ts, order=(1, 1, 1), seasonal_order=seasonal_order, trend="c")
                res = model.fit(disp=False)
            except Exception:
                model = SARIMAX(ts, order=(1, 1, 1), seasonal_order=(0, 0, 0, 0), trend="c")
                res = model.fit(disp=False)
        fc = res.get_forecast(steps=6)
        mean = fc.predicted_mean
        for dt, val in mean.items():
            rows.append({"line_of_business": lob, "forecast_month": dt, "forecast_claim_volume": float(val)})
        summaries.append(
            {
                "line_of_business": lob,
                "status": "fitted",
                "aic": float(res.aic),
                "history_months": int(len(ts)),
            }
        )

    fc_df = pd.DataFrame(rows)
    fc_path = gold_dir / "claims_volume_forecasts.parquet"
    fc_df.to_parquet(fc_path, index=False)

    (out_dir / "forecast_metrics.json").write_text(json.dumps({"per_lob": summaries}, indent=2), encoding="utf-8")
    print(f"Forecasting complete: wrote {fc_path} ({len(fc_df)} horizon rows)")


if __name__ == "__main__":
    main()
