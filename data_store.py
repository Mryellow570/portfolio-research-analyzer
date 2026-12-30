"""Local JSON persistence for portfolio holdings."""

import json
from pathlib import Path

import pandas as pd

from portfolio import COLUMNS, empty_holdings


STORE_PATH = Path(__file__).resolve().parent / "portfolio_data.json"


def load_holdings() -> pd.DataFrame:
    """Load holdings locally. Missing or invalid files return an editable default."""
    if not STORE_PATH.exists():
        return empty_holdings()

    try:
        with STORE_PATH.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        rows = payload.get("holdings", []) if isinstance(payload, dict) else payload
        frame = pd.DataFrame(rows)
        if frame.empty:
            return empty_holdings()
        for column in COLUMNS:
            if column not in frame:
                frame[column] = None
        return frame[COLUMNS]
    except (json.JSONDecodeError, OSError, AttributeError, TypeError):
        return empty_holdings()


def save_holdings(frame: pd.DataFrame) -> Path:
    """Save holdings only to the local JSON file beside this app."""
    rows = []
    for _, row in frame.iterrows():
        cleaned = {}
        for column in COLUMNS:
            value = row.get(column)
            if pd.isna(value):
                cleaned[column] = None
            elif hasattr(value, "item"):
                cleaned[column] = value.item()
            else:
                cleaned[column] = value
        rows.append(cleaned)

    payload = {"format_version": 1, "holdings": rows}
    temporary = STORE_PATH.with_suffix(".json.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    temporary.replace(STORE_PATH)
    return STORE_PATH
