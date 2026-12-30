# Portfolio & Stock Research Terminal

A local educational portfolio monitor and stock research terminal built with Streamlit, pandas, Plotly, yfinance, and SQLite.

## What it provides

- Portfolio Overview with total value, cash, cost basis, unrealized P/L, realized FIFO ledger P/L, day change, position count, allocation, concentration, and benchmark comparisons.
- Holdings and Transactions for a separate quick-add workflow, manual holdings, cash, local transactions, CSV import/export, and an SQLite position ledger.
- Stock Research with company facts, latest available closes, Plotly charts, candlesticks or line fallback, volume, SMA/EMA, RSI, MACD, Bollinger Bands, ATR, swing pivots, and news.
- Watchlist with local symbols and notes.
- Methodology and Settings with data assumptions, backup download, and risk-free-rate settings.

This app is educational research software. It does not place orders or provide tax, investment, or financial advice.

## One-click Windows launch

After cloning or downloading this repository:

1. Double-click `launch_app.bat`.
2. On the first launch, it creates `.venv` and installs `requirements.txt` automatically.
3. It opens `http://localhost:8504` in the default browser.
4. Keep the launcher terminal open while using the app.

For a setup-only step, double-click `setup_windows.bat`. It does not start the app.

The repository also includes [START_HERE.txt](START_HERE.txt) with this same short launch instruction.

## Windows PowerShell setup

Python 3.10 or newer is recommended. Open PowerShell in the project folder.

```powershell
python -m venv .venv
& ".\.venv\Scripts\Activate.ps1"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m streamlit run .\portfolio_research_analyzer.py --server.port 8504
```

PowerShell execution-policy error:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& ".\.venv\Scripts\Activate.ps1"
```

To select a port:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run .\portfolio_research_analyzer.py --server.port 8503
```

## Local data and backups

Portfolio holdings, transactions, watchlist entries, cash, and settings are stored locally in:

```text
portfolio_analyzer.sqlite3
```

An older `portfolio_data.json` file is migrated once if SQLite is empty. The JSON file is not deleted. The app can download an SQLite backup from **Methodology and Settings**.

CSV holdings import requires these columns:

```text
Ticker,Shares,Average cost per share ($),Manual/current price ($),Asset type,Sector,Notes
```

CSV imports show a preview and require an explicit replacement action. They do not overwrite SQLite holdings automatically.

## Data and calculation limitations

- The provider is Yahoo Finance through free `yfinance`; no API key or paid account is required.
- Yahoo can delay, reject, limit, or omit prices and news. A close date is the latest close returned, not necessarily a live quote.
- News is retrieved through yfinance search/ticker endpoints and may be unavailable because of provider outages or rate limits.
- Chart defaults use adjusted closes, where yfinance provides adjusted history. OHLC candles and volume are shown only when returned.
- Indicators use established formulas but can show no value until enough observations exist.
- RSI 30/70 and Bollinger Bands are reference overlays, not buy or sell signals.
- Swing points are historical analytical reference points, not predictions or guaranteed support/resistance levels.
- Realized gains use a simple FIFO ledger preview and are not tax-lot or tax-report calculations.
- Volatility uses 252 periods per year. The Sharpe ratio uses the configured risk-free rate assumption.
- Beta and correlation require at least 30 aligned observations and are omitted otherwise.
- The app does not place orders and does not upload portfolio holdings externally.
- The Holdings page supports immediate provider refresh and optional 1-, 5-, or 15-minute refresh while the page remains open. Yahoo may provide delayed daily closes rather than intraday live quotes. Manual prices are marked as manual and are not overwritten by provider refreshes.

## Troubleshooting

- **No module named streamlit:** activate the project environment or run the exact virtual-environment Python command above.
- **Invalid ticker:** use the primary exchange ticker symbol and verify that Yahoo Finance provides it.
- **Missing chart data:** check network access, ticker validity, selected range/interval, and Yahoo provider availability.
- **Network or rate-limit errors:** wait, retry, and reduce the number of research/watchlist calls. yfinance is not guaranteed and may change its response format.
- **Corrupted local database:** do not delete the file immediately. Use the downloaded SQLite backup workflow; for a copy, rename `portfolio_analyzer.sqlite3` and restart to preserve evidence of the old file.

## Lightweight validation

```powershell
& ".\.venv\Scripts\python.exe" -m py_compile .\portfolio_research_analyzer.py .\portfolio.py .\market_data.py .\local_db.py .\analytics.py .\charting.py
& ".\.venv\Scripts\python.exe" -m unittest test_portfolio.py
```
