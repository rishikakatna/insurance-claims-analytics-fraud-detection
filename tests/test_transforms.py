import pandas as pd

from src.transforms import normalize_state_codes, parse_currency


def test_normalize_states():
    s = pd.Series(["ca ", "Ny", "OH"])
    out = normalize_state_codes(s)
    assert out.iloc[0] == "CA"
    assert out.iloc[1] == "NY"


def test_parse_currency():
    s = pd.Series(["1,234.50", "$900", "n/a"])
    out = parse_currency(s)
    assert abs(out.iloc[0] - 1234.5) < 1e-9
    assert abs(out.iloc[1] - 900) < 1e-9
    assert pd.isna(out.iloc[2])
