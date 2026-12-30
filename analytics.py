"""Established financial calculations with explicit observation requirements."""

import numpy as np
import pandas as pd


def aligned_returns(portfolio: pd.Series, benchmark: pd.Series) -> tuple[pd.Series, pd.Series]:
    aligned = pd.concat([portfolio.rename("portfolio"), benchmark.rename("benchmark")], axis=1).dropna()
    portfolio_returns = aligned["portfolio"].pct_change().dropna()
    benchmark_returns = aligned["benchmark"].pct_change().dropna()
    common = portfolio_returns.index.intersection(benchmark_returns.index)
    return portfolio_returns.loc[common], benchmark_returns.loc[common]


def annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float | None:
    returns = pd.to_numeric(returns, errors="coerce").dropna()
    if len(returns) < 2:
        return None
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year))


def maximum_drawdown(prices: pd.Series) -> float | None:
    prices = pd.to_numeric(prices, errors="coerce").dropna()
    if len(prices) < 2:
        return None
    peak = prices.cummax()
    drawdown = prices / peak - 1
    return float(drawdown.min())


def sharpe_ratio(returns: pd.Series, risk_free_annual: float = 0.0, periods_per_year: int = 252) -> float | None:
    returns = pd.to_numeric(returns, errors="coerce").dropna()
    if len(returns) < 2:
        return None
    risk_free_period = risk_free_annual / periods_per_year
    excess = returns - risk_free_period
    standard_deviation = excess.std(ddof=1)
    if standard_deviation == 0 or pd.isna(standard_deviation):
        return None
    return float(excess.mean() / standard_deviation * np.sqrt(periods_per_year))


def beta_and_correlation(portfolio_returns: pd.Series, benchmark_returns: pd.Series) -> tuple[float | None, float | None]:
    aligned = pd.concat([portfolio_returns.rename("portfolio"), benchmark_returns.rename("benchmark")], axis=1).dropna()
    if len(aligned) < 30:
        return None, None
    benchmark_variance = aligned["benchmark"].var(ddof=1)
    if benchmark_variance == 0 or pd.isna(benchmark_variance):
        return None, None
    covariance = aligned["portfolio"].cov(aligned["benchmark"])
    beta = float(covariance / benchmark_variance)
    correlation = float(aligned["portfolio"].corr(aligned["benchmark"]))
    return beta, correlation


def calculate_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    close = pd.to_numeric(data.get("Close"), errors="coerce")

    for period in (20, 50, 100, 200):
        data[f"SMA {period}"] = close.rolling(period, min_periods=period).mean() if len(close) >= period else np.nan
    for period in (20, 50):
        data[f"EMA {period}"] = close.ewm(span=period, adjust=False, min_periods=period).mean()

    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    average_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    average_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    relative_strength = average_gain / average_loss.replace(0, np.nan)
    data["RSI 14"] = 100 - (100 / (1 + relative_strength))

    ema12 = close.ewm(span=12, adjust=False, min_periods=12).mean()
    ema26 = close.ewm(span=26, adjust=False, min_periods=26).mean()
    data["MACD"] = ema12 - ema26
    data["MACD signal"] = data["MACD"].ewm(span=9, adjust=False, min_periods=9).mean()
    data["MACD histogram"] = data["MACD"] - data["MACD signal"]

    data["BB middle"] = close.rolling(20, min_periods=20).mean()
    bb_std = close.rolling(20, min_periods=20).std(ddof=0)
    data["BB upper"] = data["BB middle"] + 2 * bb_std
    data["BB lower"] = data["BB middle"] - 2 * bb_std

    high = pd.to_numeric(data.get("High"), errors="coerce")
    low = pd.to_numeric(data.get("Low"), errors="coerce")
    previous_close = close.shift(1)
    true_range = pd.concat([
        high - low,
        (high - previous_close).abs(),
        (low - previous_close).abs(),
    ], axis=1).max(axis=1)
    data["ATR 14"] = true_range.rolling(14, min_periods=14).mean()

    if all(column in data for column in ("High", "Low", "Close")):
        plus_dm = high.diff()
        minus_dm = -low.diff()
        plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
        minus_dm = minus_dm.where((minus_dm > plus_dm.shift(1)) & (minus_dm > 0), 0.0)
        atr14 = data["ATR 14"].replace(0, np.nan)
        plus_di = 100 * (plus_dm.rolling(14, min_periods=14).mean() / atr14)
        minus_di = 100 * (minus_dm.rolling(14, min_periods=14).mean() / atr14)
        dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
        data["ADX 14"] = dx.rolling(14, min_periods=14).mean()
        data["+DI 14"] = plus_di
        data["-DI 14"] = minus_di

    if "Volume" in data:
        data["Average volume 20"] = pd.to_numeric(data["Volume"], errors="coerce").rolling(20, min_periods=20).mean()

    if all(column in data for column in ("High", "Low", "Close", "Volume")):
        typical = (high + low + close) / 3
        volume = pd.to_numeric(data["Volume"], errors="coerce")
        data["VWAP"] = (typical * volume).cumsum() / volume.cumsum().replace(0, np.nan)

    return data


def realized_fifo(transactions: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    """Calculate realized gains using FIFO lot consumption. This is not tax-lot reporting."""
    if transactions.empty:
        return 0.0, pd.DataFrame(columns=["ticker", "remaining_quantity", "average_cost"])

    lots: dict[str, list[list[float]]] = {}
    realized = 0.0
    for row in transactions.sort_values(["trade_date", "id"]).itertuples(index=False):
        ticker = str(row.ticker).upper()
        kind = str(row.transaction_type).lower()
        quantity = float(row.quantity)
        price = float(row.price)
        fee = float(row.fee)

        if kind in ("buy", "dividend reinvestment"):
            lots.setdefault(ticker, []).append([quantity, price])
        elif kind == "sell":
            remaining = quantity
            cost_removed = 0.0
            for lot in lots.setdefault(ticker, []):
                if remaining <= 0:
                    break
                used = min(remaining, lot[0])
                cost_removed += used * lot[1]
                lot[0] -= used
                remaining -= used
            lots[ticker] = [lot for lot in lots[ticker] if lot[0] > 1e-10]
            realized += quantity * price - cost_removed - fee

    preview = []
    for ticker, ticker_lots in sorted(lots.items()):
        remaining = sum(lot[0] for lot in ticker_lots)
        if remaining > 0:
            average_cost = sum(lot[0] * lot[1] for lot in ticker_lots) / remaining
            preview.append({"ticker": ticker, "remaining_quantity": remaining, "average_cost": average_cost})
    return float(realized), pd.DataFrame(preview)


def find_pivots(frame: pd.DataFrame, sensitivity: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Find local swing highs/lows using the neighboring close pivot method."""
    if frame.empty or "Close" not in frame:
        return pd.DataFrame(), pd.DataFrame()
    close = pd.to_numeric(frame["Close"], errors="coerce")
    highs = []
    lows = []
    for position in range(sensitivity, len(close) - sensitivity):
        window = close.iloc[position - sensitivity:position + sensitivity + 1]
        value = close.iloc[position]
        if value == window.max():
            highs.append({"Date": close.index[position], "Price": float(value), "Kind": "Swing high"})
        if value == window.min():
            lows.append({"Date": close.index[position], "Price": float(value), "Kind": "Swing low"})
    return pd.DataFrame(highs), pd.DataFrame(lows)
