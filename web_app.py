"""FastAPI-hosted brokerage-style interface for the local portfolio analyzer."""

from datetime import date, datetime
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import analytics
import local_db
import market_data
import portfolio


BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Portfolio Research Terminal", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def utc_now() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def legacy_holdings() -> pd.DataFrame:
    frame = local_db.load_holdings()
    if frame.empty:
        return pd.DataFrame(columns=[
            "Ticker", "Shares", "Average cost per share ($)", "Current price ($)",
            "Asset type", "Sector", "Notes", "Price source", "Price as of",
        ])
    frame = frame.rename(columns={"Manual/current price ($)": "Current price ($)"})
    frame = frame.replace([float("inf"), float("-inf")], pd.NA)
    for column in ("Shares", "Average cost per share ($)", "Current price ($)"):
        if column in frame:
            frame[column] = pd.to_numeric(frame[column], errors="coerce").where(lambda values: values.notna(), None)
    return frame


def save_holdings(frame: pd.DataFrame) -> None:
    sqlite_frame = frame.copy()
    if "Current price ($)" in sqlite_frame:
        sqlite_frame = sqlite_frame.rename(columns={"Current price ($)": "Manual/current price ($)"})
    if "Sector" not in sqlite_frame:
        sqlite_frame["Sector"] = ""
    local_db.save_holdings(sqlite_frame)


@app.on_event("startup")
def startup() -> None:
    local_db.initialize()
    local_db.migrate_legacy_json(BASE_DIR / "portfolio_data.json")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})


@app.get("/api/overview")
def overview():
    holdings = legacy_holdings()
    valued, metrics = portfolio.analyze_holdings(holdings)
    cash = local_db.get_cash()
    total_value = float(metrics["market_value"]) + cash

    day_change = 0.0
    day_change_available = False
    positions = []
    for _, row in valued.iterrows():
        move = market_data.get_day_move(str(row["Ticker"]))
        session_change = None
        session_change_pct = None
        if move["previous_close"] is not None:
            session_change = float(row["Current price ($)"]) - float(move["previous_close"])
            session_change_pct = session_change / float(move["previous_close"]) * 100
            day_change += float(row["Shares"]) * session_change
            day_change_available = True

        positions.append({
            "ticker": str(row["Ticker"]),
            "shares": float(row["Shares"]),
            "asset_type": str(row["Asset type"]),
            "last_price": float(row["Current price ($)"]),
            "day_change": None if session_change is not None and not pd.notna(session_change) else session_change,
            "day_change_pct": session_change_pct,
            "market_value": float(row["Market value ($)"]),
            "average_cost": float(row["Average cost per share ($)"]),
            "cost_basis": float(row["Cost basis ($)"]),
            "gain_loss": float(row["Gain / loss ($)"]),
            "return_pct": None if pd.isna(row["Return (%)"]) else float(row["Return (%)"]),
            "weight": float(row["Portfolio weight (%)"]),
            "price_source": str(row["Price source"]),
            "price_as_of": str(row["Price as of"]),
            "notes": str(row["Notes"]),
        })

    transactions = local_db.load_transactions()
    realized_gain, _ = analytics.realized_fifo(transactions)

    allocation = []
    if not valued.empty:
        for asset_type, group in valued.groupby("Asset type"):
            market_value = float(group["Market value ($)"].sum())
            allocation.append({
                "name": str(asset_type),
                "value": market_value,
                "weight": market_value / float(metrics["market_value"]) * 100 if metrics["market_value"] else 0,
            })

    largest = sorted(positions, key=lambda item: item["market_value"], reverse=True)[:5]

    benchmark_ticker = "SPY"
    benchmark_history, benchmark_error = market_data.get_history(benchmark_ticker, "6mo", "1d")
    benchmark_metrics = {
        "ticker": benchmark_ticker,
        "return_pct": None,
        "volatility": None,
        "drawdown": None,
        "sharpe": None,
        "beta": None,
        "correlation": None,
        "error": benchmark_error,
    }

    if not benchmark_history.empty and "Close" in benchmark_history:
        benchmark_close = pd.to_numeric(benchmark_history["Close"], errors="coerce").dropna()
        if len(benchmark_close) >= 2:
            benchmark_metrics["return_pct"] = float(benchmark_close.iloc[-1] / benchmark_close.iloc[0] - 1) * 100

            weighted_proxy = None
            for _, position in valued.iterrows():
                history, error = market_data.get_history(str(position["Ticker"]), "6mo", "1d")
                if error or history.empty or "Close" not in history:
                    continue
                close = pd.to_numeric(history["Close"], errors="coerce").dropna()
                if close.empty:
                    continue
                normalized = close / close.iloc[0]
                weighted = normalized * float(position["Portfolio weight (%)"]) / 100
                weighted_proxy = weighted if weighted_proxy is None else weighted_proxy.add(weighted, fill_value=0)

            if weighted_proxy is not None:
                proxy_values = weighted_proxy.dropna() * total_value
                proxy_values.name = "portfolio"
                portfolio_returns, benchmark_returns = analytics.aligned_returns(proxy_values, benchmark_close.rename("benchmark"))
                if len(portfolio_returns) >= 30:
                    settings = local_db.load_settings()
                    risk_free = float(settings.get("risk_free_rate", "0") or 0.0) / 100
                    benchmark_metrics["volatility"] = analytics.annualized_volatility(portfolio_returns)
                    benchmark_metrics["volatility"] = None if benchmark_metrics["volatility"] is None else benchmark_metrics["volatility"] * 100
                    benchmark_metrics["drawdown"] = analytics.maximum_drawdown(proxy_values)
                    benchmark_metrics["drawdown"] = None if benchmark_metrics["drawdown"] is None else benchmark_metrics["drawdown"] * 100
                    benchmark_metrics["sharpe"] = analytics.sharpe_ratio(portfolio_returns, risk_free)
                    beta, correlation = analytics.beta_and_correlation(portfolio_returns, benchmark_returns)
                    benchmark_metrics["beta"] = beta
                    benchmark_metrics["correlation"] = correlation

    return {
        "total_value": total_value,
        "cash": cash,
        "market_value": float(metrics["market_value"]),
        "cost_basis": float(metrics["cost_basis"]),
        "gain_loss": float(metrics["gain_loss"]),
        "return_pct": float(metrics["return_pct"]),
        "realized_gain": float(realized_gain),
        "day_change": day_change if day_change_available else None,
        "positions_count": len(positions),
        "unpriced_count": int(metrics["unresolved_positions"]),
        "positions": positions,
        "largest": largest,
        "allocation": allocation,
        "benchmark": benchmark_metrics,
        "data_as_of": utc_now(),
        "data_source": "Yahoo Finance via yfinance",
    }


@app.get("/api/holdings")
def get_holdings():
    frame = legacy_holdings()
    if frame.empty:
        return {"holdings": []}

    rows = []
    for _, row in frame.iterrows():
        def safe_float(column):
            value = row.get(column)
            if value is None:
                return None
            try:
                number = float(value)
            except (TypeError, ValueError):
                return None
            return number if pd.notna(number) else None

        rows.append({
            "Ticker": str(row.get("Ticker", "") or ""),
            "Shares": safe_float("Shares"),
            "Average cost per share ($)": safe_float("Average cost per share ($)"),
            "Current price ($)": safe_float("Current price ($)"),
            "Asset type": str(row.get("Asset type", "Stock") or "Stock"),
            "Sector": str(row.get("Sector", "") or ""),
            "Notes": str(row.get("Notes", "") or ""),
            "Price source": str(row.get("Price source", "Not fetched") or "Not fetched"),
            "Price as of": str(row.get("Price as of", "") or ""),
        })
    return {"holdings": rows}


@app.post("/api/holdings/quick-add")
def quick_add(payload: dict):
    ticker = str(payload.get("ticker", "")).strip().upper()
    try:
        shares = float(payload.get("shares", 0) or 0)
        bought_at = float(payload.get("bought_at", 0) or 0)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Shares and purchase price must be numeric.")
    asset_type = str(payload.get("asset_type", "Stock") or "Stock")

    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required.")
    if shares <= 0:
        raise HTTPException(status_code=400, detail="Shares must be greater than zero.")

    frame = legacy_holdings()
    if asset_type == "Cash":
        ticker = "CASH"
        fetched_price = 1.0
        source = "Cash value"
        as_of = datetime.now().strftime("%Y-%m-%d %H:%M")
    else:
        result = market_data.get_latest_price(ticker)
        fetched_price = result["price"]
        source = "Yahoo Finance (yfinance)" if fetched_price is not None else "Unavailable"
        as_of = result["as_of"] or datetime.now().strftime("%Y-%m-%d %H:%M")

    if frame.empty:
        matches = frame.iloc[0:0]
    else:
        matches = frame[frame["Ticker"].fillna("").astype(str).str.upper() == ticker]

    if not matches.empty:
        index = matches.index[0]
        old_shares = float(frame.at[index, "Shares"] or 0)
        old_cost = float(frame.at[index, "Average cost per share ($)"] or 0)
        total_shares = old_shares + shares
        if bought_at > 0:
            average_cost = ((old_shares * old_cost) + (shares * bought_at)) / total_shares if old_cost > 0 else bought_at
        else:
            average_cost = old_cost
        frame.at[index, "Shares"] = total_shares
        frame.at[index, "Average cost per share ($)"] = average_cost
        frame.at[index, "Current price ($)"] = fetched_price
        frame.at[index, "Asset type"] = asset_type
        frame.at[index, "Sector"] = str(payload.get("sector", "") or "")
        frame.at[index, "Notes"] = str(payload.get("notes", "") or "")
        frame.at[index, "Price source"] = source
        frame.at[index, "Price as of"] = as_of
    else:
        frame = pd.concat([frame, pd.DataFrame([{
            "Ticker": ticker,
            "Shares": shares,
            "Average cost per share ($)": bought_at,
            "Current price ($)": fetched_price,
            "Asset type": asset_type,
            "Sector": str(payload.get("sector", "") or ""),
            "Notes": str(payload.get("notes", "") or ""),
            "Price source": source,
            "Price as of": as_of,
        }])], ignore_index=True)

    save_holdings(frame)
    return {"status": "ok", "ticker": ticker, "price": fetched_price, "price_source": source, "price_as_of": as_of}


@app.post("/api/holdings/save")
def save_holdings_api(payload: dict):
    holdings = payload.get("holdings", [])
    frame = pd.DataFrame(holdings)
    required = {"Ticker", "Shares", "Average cost per share ($)", "Asset type"}
    if frame.empty:
        save_holdings(frame)
        return {"status": "ok", "saved": 0}
    if missing := sorted(required - set(frame.columns)):
        raise HTTPException(status_code=400, detail="Missing columns: " + ", ".join(missing))

    clean = []
    for row in holdings:
        ticker = str(row.get("Ticker", "")).strip().upper()
        try:
            shares = float(row.get("Shares", 0) or 0)
            cost = float(row.get("Average cost per share ($)", 0) or 0)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Shares and average cost must be numeric.")
        if not ticker:
            raise HTTPException(status_code=400, detail="Every holding needs a ticker.")
        if shares <= 0 or cost < 0:
            raise HTTPException(status_code=400, detail="Shares must be positive and cost cannot be negative.")

        price_value = row.get("Current price ($)")
        try:
            price = None if price_value in (None, "") else float(price_value)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Current price must be numeric or blank.")
        if price is not None and price < 0:
            raise HTTPException(status_code=400, detail="Current price cannot be negative.")

        clean.append({
            "Ticker": ticker,
            "Shares": shares,
            "Average cost per share ($)": cost,
            "Current price ($)": price,
            "Asset type": str(row.get("Asset type", "Stock") or "Stock"),
            "Sector": str(row.get("Sector", "") or ""),
            "Notes": str(row.get("Notes", "") or ""),
            "Price source": str(row.get("Price source", "Manual entry") or "Manual entry"),
            "Price as of": str(row.get("Price as of", "") or ""),
        })

    clean_frame = pd.DataFrame(clean)
    save_holdings(clean_frame)
    return {"status": "ok", "saved": len(clean_frame)}


@app.post("/api/holdings/refresh")
def refresh_holdings():
    frame = legacy_holdings()
    refreshed = 0
    for index, row in frame.iterrows():
        ticker = str(row["Ticker"])
        if ticker == "CASH" or str(row["Price source"]) == "Manual entry":
            continue
        result = market_data.get_latest_price(ticker)
        if result["price"] is not None:
            frame.at[index, "Current price ($)"] = result["price"]
            frame.at[index, "Price source"] = "Yahoo Finance (yfinance)"
            frame.at[index, "Price as of"] = result["as_of"]
            refreshed += 1
    save_holdings(frame)
    return {"status": "ok", "refreshed": refreshed, "data_as_of": utc_now()}


@app.post("/api/cash")
def set_cash(payload: dict):
    try:
        balance = float(payload.get("balance", 0) or 0)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Cash balance must be numeric.")
    if balance < 0:
        raise HTTPException(status_code=400, detail="Cash balance cannot be negative.")
    local_db.set_cash(balance)
    return {"status": "ok"}


@app.get("/api/transactions")
def get_transactions():
    frame = local_db.load_transactions()
    return {"transactions": frame.to_dict(orient="records")}


@app.post("/api/transactions")
def add_transaction(payload: dict):
    ticker = str(payload.get("ticker", "")).strip().upper()
    transaction_type = str(payload.get("transaction_type", "")).strip().title()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required.")
    if transaction_type not in ("Buy", "Sell", "Dividend", "Fee"):
        raise HTTPException(status_code=400, detail="Unsupported transaction type.")
    try:
        quantity = float(payload.get("quantity", 0) or 0)
        price = float(payload.get("price", 0) or 0)
        fee = float(payload.get("fee", 0) or 0)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Quantity, price, and fee must be numeric.")
    if quantity < 0 or price < 0 or fee < 0:
        raise HTTPException(status_code=400, detail="Amounts cannot be negative.")

    trade_date = str(payload.get("trade_date", date.today().isoformat()))
    local_db.add_transaction(trade_date, ticker, transaction_type, quantity, price, fee)
    return {"status": "ok"}


@app.delete("/api/transactions/{transaction_id}")
def delete_transaction(transaction_id: int):
    local_db.delete_transaction(transaction_id)
    return {"status": "ok"}


@app.get("/api/watchlist")
def get_watchlist():
    frame = local_db.load_watchlist()
    items = []
    for row in frame.itertuples(index=False):
        ticker = str(row.ticker)
        latest = market_data.get_latest_price(ticker)
        move = market_data.get_day_move(ticker)
        items.append({
            "ticker": ticker,
            "notes": str(row.notes or ""),
            "price": latest["price"],
            "price_as_of": latest["as_of"],
            "day_change": move["day_change"],
            "day_change_pct": move["day_change_pct"],
        })
    return {"watchlist": items}


@app.post("/api/watchlist")
def add_watchlist(payload: dict):
    ticker = str(payload.get("ticker", "")).strip().upper()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required.")
    local_db.add_watchlist_ticker(ticker, str(payload.get("notes", "") or ""))
    return {"status": "ok"}


@app.delete("/api/watchlist/{ticker}")
def remove_watchlist(ticker: str):
    local_db.remove_watchlist_ticker(ticker)
    return {"status": "ok"}


@app.get("/api/research/{ticker}")
def research(ticker: str):
    ticker = ticker.strip().upper()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required.")

    latest = market_data.get_latest_price(ticker)
    quote = market_data.get_quote(ticker)
    history, history_error = market_data.get_history(ticker, "6mo", "1d")
    news, news_error = market_data.get_news(ticker, 8)

    history_rows = []
    if not history.empty:
        indicator = analytics.calculate_indicators(history)
        for index, row in history.iterrows():
            def value(column):
                if column not in indicator:
                    return None
                number = indicator.loc[index, column]
                return None if pd.isna(number) else float(number)

            history_rows.append({
                "date": index.strftime("%Y-%m-%d") if hasattr(index, "strftime") else str(index),
                "open": None if "Open" not in history or pd.isna(row.get("Open")) else float(row["Open"]),
                "high": None if "High" not in history or pd.isna(row.get("High")) else float(row["High"]),
                "low": None if "Low" not in history or pd.isna(row.get("Low")) else float(row["Low"]),
                "close": None if pd.isna(row.get("Close")) else float(row["Close"]),
                "volume": None if "Volume" not in history or pd.isna(row.get("Volume")) else float(row["Volume"]),
                "sma20": value("SMA 20"),
                "sma50": value("SMA 50"),
                "ema20": value("EMA 20"),
                "rsi14": value("RSI 14"),
            })

    pivot_highs, pivot_lows = analytics.find_pivots(history, 3) if not history.empty else (pd.DataFrame(), pd.DataFrame())

    def pivot_rows(frame):
        rows = []
        for row in frame.to_dict(orient="records"):
            date_value = row.get("Date")
            if hasattr(date_value, "strftime"):
                date_value = date_value.strftime("%Y-%m-%d")
            else:
                date_value = str(date_value)
            rows.append({"Date": date_value, "Price": float(row["Price"]), "Kind": row["Kind"]})
        return rows

    pivots = {
        "highs": pivot_rows(pivot_highs),
        "lows": pivot_rows(pivot_lows),
    }

    return {
        "ticker": ticker,
        "quote": quote,
        "latest": latest,
        "history_error": history_error,
        "history": history_rows,
        "news": news,
        "news_error": news_error,
        "pivots": pivots,
        "data_as_of": utc_now(),
    }
