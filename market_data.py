"""Yahoo Finance market-data helpers using yfinance."""

from datetime import datetime, timezone
from typing import Optional

import pandas as pd

try:
    import yfinance as yf
except ImportError:
    yf = None


def is_available() -> bool:
    return yf is not None


def get_latest_price(ticker: str) -> dict:
    """Get the latest available daily close and its date."""
    if not is_available():
        return {"price": None, "as_of": None, "error": "yfinance is not installed."}

    try:
        history = yf.Ticker(ticker).history(period="5d", auto_adjust=True)
        if history.empty or "Close" not in history:
            return {"price": None, "as_of": None, "error": "No recent closing price was returned."}

        close = history["Close"].dropna()
        if close.empty:
            return {"price": None, "as_of": None, "error": "No valid closing price was returned."}

        price = float(close.iloc[-1])
        as_of_index = close.index[-1]
        if hasattr(as_of_index, "strftime"):
            as_of = as_of_index.strftime("%Y-%m-%d")
        else:
            as_of = str(as_of_index)[:10]
        return {"price": price, "as_of": as_of, "error": None}
    except Exception as error:
        return {"price": None, "as_of": None, "error": f"Price lookup failed: {type(error).__name__}."}


def get_day_move(ticker: str) -> dict:
    """Return available latest-close and prior-close session movement."""
    if not is_available():
        return {"previous_close": None, "day_change": None, "day_change_pct": None, "error": "yfinance is not installed."}

    try:
        history = yf.Ticker(ticker).history(period="5d", auto_adjust=True)
        if history.empty or "Close" not in history:
            return {"previous_close": None, "day_change": None, "day_change_pct": None, "error": "No session history returned."}

        close = history["Close"].dropna()
        if len(close) < 2:
            return {"previous_close": None, "day_change": None, "day_change_pct": None, "error": "Previous close unavailable."}

        previous_close = float(close.iloc[-2])
        latest_close = float(close.iloc[-1])
        day_change = latest_close - previous_close
        day_change_pct = day_change / previous_close * 100 if previous_close else None
        return {
            "previous_close": previous_close,
            "day_change": day_change,
            "day_change_pct": day_change_pct,
            "error": None,
        }
    except Exception:
        return {"previous_close": None, "day_change": None, "day_change_pct": None, "error": "Session history unavailable."}


def get_history(ticker: str, period: str, interval: str = "1d") -> tuple[pd.DataFrame, Optional[str]]:
    if not is_available():
        return pd.DataFrame(), "yfinance is not installed."

    try:
        history = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=True)
        if history.empty:
            return pd.DataFrame(), "No historical prices were returned for this period and interval."
        if interval not in ("1d", "1wk", "1mo") and len(history) > 0:
            return history, None
        return history, None
    except Exception:
        return pd.DataFrame(), "Historical price lookup failed. Check that the selected interval is supported."


def get_quote(ticker: str) -> dict:
    if not is_available():
        return {}

    try:
        info = yf.Ticker(ticker).info or {}
        return {
            "company": info.get("longName") or info.get("shortName") or ticker,
            "sector": info.get("sector") or "Not available",
            "industry": info.get("industry") or "Not available",
            "exchange": info.get("fullExchangeName") or info.get("exchange") or "Not available",
            "currency": info.get("currency") or "Not available",
            "market_cap": info.get("marketCap"),
            "week_52_low": info.get("fiftyTwoWeekLow"),
            "week_52_high": info.get("fiftyTwoWeekHigh"),
            "trailing_pe": info.get("trailingPE"),
            "dividend_yield": info.get("dividendYield"),
            "beta": info.get("beta"),
        }
    except Exception:
        return {}


def get_news(ticker: str, limit: int = 8) -> tuple[list[dict], Optional[str]]:
    if not is_available():
        return [], "yfinance is not installed."

    raw_items = []
    upstream_error = None

    try:
        search = yf.Search(ticker, news_count=limit)
        raw_items = search.news or []
    except Exception as error:
        upstream_error = str(error).strip()

    if not raw_items:
        try:
            raw_items = yf.Ticker(ticker).news or []
        except Exception as error:
            upstream_error = str(error).strip() or upstream_error

    result = []
    for item in raw_items[:limit]:
        related_tickers = item.get("relatedTickers")
        if isinstance(related_tickers, list) and ticker.upper() not in [str(value).upper() for value in related_tickers]:
            continue

        content = item.get("content", item)
        title = content.get("title") or item.get("title") or "Headline unavailable"
        url = content.get("canonicalUrl", {}).get("url") or item.get("link")
        provider = content.get("provider", {}).get("displayName") or item.get("publisher") or "Source unavailable"
        published = content.get("pubDate") or item.get("providerPublishTime") or ""
        if isinstance(published, (int, float)):
            try:
                published = datetime.fromtimestamp(published, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            except (ValueError, OverflowError, OSError):
                published = ""
        result.append({"title": title, "url": url, "provider": provider, "date": str(published)})

    if not result:
        if upstream_error:
            return [], f"Yahoo Finance news is unavailable upstream: {upstream_error[:180]}"
        return [], "No recent headlines were returned for this ticker."
    return result, None


def compact_currency(value) -> str:
    if value is None or pd.isna(value):
        return "Not available"
    value = float(value)
    for suffix, divisor in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(value) >= divisor:
            return f"${value / divisor:.2f}{suffix}"
    return f"${value:,.2f}"
