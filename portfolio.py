"""Portfolio validation and calculations.

This module only works with local Python data and pandas DataFrames.
"""

from typing import Iterable

import pandas as pd


COLUMNS = [
    "Ticker",
    "Shares",
    "Average cost per share ($)",
    "Current price ($)",
    "Asset type",
    "Notes",
    "Price source",
    "Price as of",
]

ASSET_TYPES = ["Stock", "ETF", "Fund", "Cash", "Crypto", "Other"]


def empty_holdings() -> pd.DataFrame:
    """Return an empty, documented, editable holdings table."""
    return pd.DataFrame(columns=COLUMNS)


def normalize_holdings(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize all editable fields and remove incomplete rows."""
    if not isinstance(frame, pd.DataFrame):
        frame = pd.DataFrame(columns=COLUMNS)

    result = frame.copy()
    for column in COLUMNS:
        if column not in result:
            result[column] = None

    result["Ticker"] = result["Ticker"].fillna("").astype(str).str.strip().str.upper()
    result["Asset type"] = result["Asset type"].fillna("Stock").astype(str).str.strip()
    result["Notes"] = result["Notes"].fillna("").astype(str)
    result["Price source"] = result["Price source"].fillna("Not fetched").astype(str)
    result["Price as of"] = result["Price as of"].fillna("").astype(str)

    for column in ["Shares", "Average cost per share ($)", "Current price ($)"]:
        result[column] = pd.to_numeric(result[column], errors="coerce")

    result = result[result["Ticker"] != ""]
    result = result[result["Shares"].notna() & (result["Shares"] > 0)]
    return result[COLUMNS]


def analyze_holdings(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Calculate position-level and portfolio-level values safely."""
    clean = normalize_holdings(frame)

    if clean.empty:
        metrics = {
            "market_value": 0.0,
            "cost_basis": 0.0,
            "gain_loss": 0.0,
            "return_pct": 0.0,
            "valued_positions": 0,
            "unresolved_positions": 0,
        }
        return clean, metrics

    clean["Cost basis ($)"] = clean["Shares"] * clean["Average cost per share ($)"].fillna(0)
    clean["Market value ($)"] = clean["Shares"] * clean["Current price ($)"].fillna(0)
    clean["Gain / loss ($)"] = clean["Market value ($)"].where(clean["Current price ($)"].notna(), 0) - clean["Cost basis ($)"]
    clean["Return (%)"] = clean.apply(
        lambda row: (
            row["Gain / loss ($)"] / row["Cost basis ($)"] * 100
            if pd.notna(row["Current price ($)"]) and row["Cost basis ($)"] > 0
            else None
        ),
        axis=1,
    )

    valued = clean[clean["Current price ($)"].notna()].copy()
    market_value = float(valued["Market value ($)"].sum())
    cost_basis = float(valued["Cost basis ($)"].sum())
    gain_loss = float(valued["Gain / loss ($)"].sum())
    valued["Portfolio weight (%)"] = valued["Market value ($)"].apply(
        lambda value: value / market_value * 100 if market_value > 0 else 0.0
    )

    metrics = {
        "market_value": market_value,
        "cost_basis": cost_basis,
        "gain_loss": gain_loss,
        "return_pct": gain_loss / cost_basis * 100 if cost_basis > 0 else 0.0,
        "valued_positions": len(valued),
        "unresolved_positions": len(clean) - len(valued),
    }
    return valued, metrics


def allocation_by_asset_type(frame: pd.DataFrame) -> pd.DataFrame:
    """Aggregate valued positions by asset type for charting."""
    if frame.empty:
        return pd.DataFrame(columns=["Asset type", "Market value ($)"])

    return (
        frame.groupby("Asset type", dropna=False)["Market value ($)"]
        .sum()
        .sort_values(ascending=False)
        .rename_axis("Asset type")
        .reset_index()
    )
