"""Local SQLite persistence for holdings, transactions, watchlist, and settings."""

import json
import sqlite3
from pathlib import Path
from typing import Iterable

import pandas as pd


DB_PATH = Path(__file__).resolve().parent / "portfolio_analyzer.sqlite3"


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize() -> None:
    with connect() as connection:
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS holdings (
            ticker TEXT PRIMARY KEY,
            shares REAL NOT NULL CHECK(shares >= 0),
            average_cost REAL NOT NULL DEFAULT 0 CHECK(average_cost >= 0),
            manual_price REAL CHECK(manual_price >= 0),
            asset_type TEXT NOT NULL DEFAULT 'Stock',
            sector TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            price_source TEXT NOT NULL DEFAULT 'Not fetched',
            price_as_of TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date TEXT NOT NULL,
            ticker TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            quantity REAL NOT NULL CHECK(quantity >= 0),
            price REAL NOT NULL CHECK(price >= 0),
            fee REAL NOT NULL DEFAULT 0 CHECK(fee >= 0)
        );

        CREATE TABLE IF NOT EXISTS watchlist (
            ticker TEXT PRIMARY KEY,
            notes TEXT NOT NULL DEFAULT '',
            added_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cash (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            balance REAL NOT NULL DEFAULT 0 CHECK(balance >= 0)
        );
        """)
        connection.execute("INSERT OR IGNORE INTO cash(id, balance) VALUES(1, 0)")


def load_settings() -> dict:
    initialize()
    with connect() as connection:
        rows = connection.execute("SELECT key, value FROM settings").fetchall()
    return {key: value for key, value in rows}


def save_setting(key: str, value: str) -> None:
    initialize()
    with connect() as connection:
        connection.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (str(key), str(value)),
        )


def get_cash() -> float:
    initialize()
    with connect() as connection:
        row = connection.execute("SELECT balance FROM cash WHERE id=1").fetchone()
    return float(row[0]) if row else 0.0


def set_cash(balance: float) -> None:
    initialize()
    with connect() as connection:
        connection.execute("UPDATE cash SET balance=? WHERE id=1", (max(0.0, float(balance)),))


def load_holdings() -> pd.DataFrame:
    initialize()
    with connect() as connection:
        frame = pd.read_sql_query("SELECT * FROM holdings ORDER BY ticker", connection)
    if frame.empty:
        return pd.DataFrame(columns=[
            "Ticker", "Shares", "Average cost per share ($)", "Manual/current price ($)",
            "Asset type", "Sector", "Notes", "Price source", "Price as of",
        ])
    frame = frame.rename(columns={
        "ticker": "Ticker",
        "shares": "Shares",
        "average_cost": "Average cost per share ($)",
        "manual_price": "Manual/current price ($)",
        "asset_type": "Asset type",
        "sector": "Sector",
        "notes": "Notes",
        "price_source": "Price source",
        "price_as_of": "Price as of",
    })
    return frame[[
        "Ticker", "Shares", "Average cost per share ($)", "Manual/current price ($)",
        "Asset type", "Sector", "Notes", "Price source", "Price as of",
    ]]


def save_holdings(frame: pd.DataFrame) -> None:
    initialize()
    now = pd.Timestamp.now(tz="UTC").isoformat()
    with connect() as connection:
        connection.execute("DELETE FROM holdings")
        for _, row in frame.iterrows():
            ticker = str(row.get("Ticker", "")).strip().upper()
            shares = pd.to_numeric(pd.Series([row.get("Shares")]), errors="coerce").iloc[0]
            if not ticker or pd.isna(shares) or float(shares) <= 0:
                continue
            cost = pd.to_numeric(pd.Series([row.get("Average cost per share ($)")]), errors="coerce").iloc[0]
            price = pd.to_numeric(pd.Series([row.get("Manual/current price ($)")]), errors="coerce").iloc[0]
            connection.execute(
                """INSERT INTO holdings
                (ticker, shares, average_cost, manual_price, asset_type, sector, notes, price_source, price_as_of, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    ticker,
                    float(shares),
                    float(cost) if pd.notna(cost) and float(cost) >= 0 else 0.0,
                    float(price) if pd.notna(price) and float(price) >= 0 else None,
                    str(row.get("Asset type", "Stock") or "Stock"),
                    str(row.get("Sector", "") or ""),
                    str(row.get("Notes", "") or ""),
                    str(row.get("Price source", "Not fetched") or "Not fetched"),
                    str(row.get("Price as of", "") or ""),
                    now,
                ),
            )


def load_transactions() -> pd.DataFrame:
    initialize()
    with connect() as connection:
        frame = pd.read_sql_query("SELECT * FROM transactions ORDER BY trade_date, id", connection)
    if frame.empty:
        return pd.DataFrame(columns=["id", "trade_date", "ticker", "transaction_type", "quantity", "price", "fee"])
    return frame


def add_transaction(trade_date: str, ticker: str, transaction_type: str, quantity: float, price: float, fee: float) -> None:
    initialize()
    with connect() as connection:
        connection.execute(
            "INSERT INTO transactions(trade_date, ticker, transaction_type, quantity, price, fee) VALUES(?, ?, ?, ?, ?, ?)",
            (trade_date, ticker.upper(), transaction_type, quantity, price, fee),
        )


def delete_transaction(transaction_id: int) -> None:
    initialize()
    with connect() as connection:
        connection.execute("DELETE FROM transactions WHERE id=?", (int(transaction_id),))


def load_watchlist() -> pd.DataFrame:
    initialize()
    with connect() as connection:
        frame = pd.read_sql_query("SELECT ticker, notes, added_at FROM watchlist ORDER BY ticker", connection)
    if frame.empty:
        return pd.DataFrame(columns=["ticker", "notes", "added_at"])
    return frame


def add_watchlist_ticker(ticker: str, notes: str = "") -> None:
    initialize()
    now = pd.Timestamp.now(tz="UTC").isoformat()
    with connect() as connection:
        connection.execute(
            "INSERT INTO watchlist(ticker, notes, added_at) VALUES(?, ?, ?) ON CONFLICT(ticker) DO UPDATE SET notes=excluded.notes",
            (ticker.upper(), notes, now),
        )


def remove_watchlist_ticker(ticker: str) -> None:
    initialize()
    with connect() as connection:
        connection.execute("DELETE FROM watchlist WHERE ticker=?", (ticker.upper(),))


def migrate_legacy_json(json_path: Path) -> tuple[bool, str]:
    """One-time import of legacy JSON holdings; never deletes the JSON file."""
    initialize()
    if not json_path.exists():
        return False, "No legacy JSON file found."

    try:
        with json_path.open("r", encoding="utf-8"):
            pass
        with json_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        rows = payload.get("holdings", []) if isinstance(payload, dict) else payload
        frame = pd.DataFrame(rows)
        if frame.empty:
            return False, "Legacy JSON contained no holdings."

        with connect() as connection:
            existing = connection.execute("SELECT COUNT(*) FROM holdings").fetchone()[0]
        if existing:
            return False, "SQLite holdings already exist; legacy JSON was not overwritten."

        for column in (
            "Ticker", "Shares", "Average cost per share ($)", "Current price ($)",
            "Asset type", "Sector", "Notes", "Price source", "Price as of",
        ):
            if column not in frame:
                frame[column] = None
        frame = frame.rename(columns={"Current price ($)": "Manual/current price ($)"})
        save_holdings(frame)
        return True, "Imported legacy JSON holdings into SQLite without deleting the source file."
    except (json.JSONDecodeError, OSError, KeyError, TypeError, ValueError) as error:
        return False, f"Legacy JSON could not be migrated: {error}"


def preview_holdings_csv(csv_bytes: bytes) -> tuple[pd.DataFrame, list[str]]:
    """Parse and validate a holdings CSV; the caller must confirm before saving."""
    import io

    errors = []
    try:
        frame = pd.read_csv(io.BytesIO(csv_bytes))
    except Exception as error:
        return pd.DataFrame(), [f"Could not read CSV: {error}"]

    required = {"Ticker", "Shares", "Average cost per share ($)", "Asset type"}
    missing = sorted(required - set(frame.columns))
    if missing:
        errors.append("Missing required columns: " + ", ".join(missing))

    if errors:
        return frame, errors

    for column in ("Shares", "Average cost per share ($)"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    if "Manual/current price ($)" not in frame:
        frame["Manual/current price ($)"] = None
    else:
        frame["Manual/current price ($)"] = pd.to_numeric(frame["Manual/current price ($)"], errors="coerce")

    frame["Ticker"] = frame["Ticker"].fillna("").astype(str).str.strip().str.upper()
    frame["Asset type"] = frame["Asset type"].fillna("Stock").astype(str)
    frame["Sector"] = frame.get("Sector", "")
    frame["Notes"] = frame.get("Notes", "")
    frame["Price source"] = frame.get("Price source", "Manual import")
    frame["Price as of"] = frame.get("Price as of", "")

    invalid = frame[
        (frame["Ticker"] == "")
        | frame["Shares"].isna()
        | (frame["Shares"] <= 0)
        | frame["Average cost per share ($)"].isna()
        | (frame["Average cost per share ($)"] < 0)
    ]
    if not invalid.empty:
        errors.append(f"Rejected {len(invalid)} row(s): blank ticker, nonpositive shares, or invalid cost.")

    return frame.drop(index=invalid.index), errors


def export_backup(destination: Path) -> None:
    initialize()
    source = sqlite3.connect(DB_PATH)
    with sqlite3.connect(destination) as target:
        source.backup(target)
    source.close()
