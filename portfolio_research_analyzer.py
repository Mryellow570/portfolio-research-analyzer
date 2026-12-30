"""Professional portfolio and stock research app built with Streamlit."""

from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

import analytics
import charting
import data_store
import local_db
import market_data
import portfolio


st.set_page_config(
    page_title="Portfolio & Stock Research",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root { color-scheme: dark; }
    html, body, [data-testid="stAppViewContainer"] {
        background: #0b1016 !important;
        color: #e8edf3 !important;
    }
    [data-testid="stHeader"] {
        background: #0b1016 !important;
        border-bottom: 1px solid #1e2a36;
    }
    [data-testid="stSidebar"] {
        background: #101820 !important;
        border-right: 1px solid #263541;
    }
    [data-testid="stSidebar"] * { color: #dbe4ec !important; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
    [data-testid="stSidebar"] [role="radio"] {
        padding: 7px 8px;
        border-radius: 4px;
    }
    [data-testid="stSidebar"] [aria-checked="true"] {
        background: #1b2a38 !important;
        border-left: 3px solid #48a9f8 !important;
    }

    .block-container {
        max-width: 1320px;
        padding: 1.25rem 2rem 2.5rem 2rem;
    }
    h1, h2, h3, h4, h5, h6 { color: #f1f5f9 !important; }
    h2 { font-size: 1.35rem !important; font-weight: 650 !important; }
    h3 { font-size: 1.05rem !important; font-weight: 650 !important; }
    p, li, label, legend, small,
    [data-testid="stCaptionContainer"],
    [data-testid="stMarkdownContainer"] { color: #aeb9c5 !important; }
    strong, b { color: #edf3f8 !important; }

    [data-testid="stMetric"] {
        background: #111922;
        border: 1px solid #263541;
        border-radius: 6px;
        min-height: 94px;
        padding: 12px 14px;
        box-shadow: none;
    }
    [data-testid="stMetricLabel"] {
        color: #9eabb7 !important;
        font-size: 0.78rem !important;
        font-weight: 650 !important;
        text-transform: uppercase;
    }
    [data-testid="stMetricValue"] {
        color: #f5f8fb !important;
        font-size: 1.55rem !important;
        font-variant-numeric: tabular-nums;
    }
    [data-testid="stMetricDelta"] { color: #98a7b5 !important; }

    [data-baseweb="tab"] { color: #9eabb7 !important; }
    [aria-selected="true"] {
        color: #e8edf3 !important;
        border-bottom: 2px solid #48a9f8 !important;
    }

    .stButton > button, .stDownloadButton > button {
        min-height: 38px;
        background: #1d5f91 !important;
        color: #ffffff !important;
        border: 1px solid #3e87b9 !important;
        border-radius: 4px !important;
        font-weight: 650 !important;
        box-shadow: none !important;
    }
    .stButton > button p,
    .stDownloadButton > button p,
    .stButton > button span,
    .stDownloadButton > button span,
    .stButton > button div,
    .stDownloadButton > button div {
        color: #ffffff !important;
        font-weight: 650 !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: #2773a7 !important;
        border-color: #48a9f8 !important;
    }
    .stButton > button:disabled, .stDownloadButton > button:disabled {
        background: #1a242d !important;
        color: #7f8c98 !important;
        border: 1px solid #34434f !important;
        opacity: 1 !important;
    }

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] div,
    [data-testid="stTextArea"] textarea {
        background: #111922 !important;
        color: #edf3f8 !important;
        border: 1px solid #394957 !important;
        border-radius: 4px !important;
    }
    [data-testid="stTextInput"] input { text-transform: uppercase; }
    ::placeholder { color: #7f8c98 !important; opacity: 1 !important; }

    [data-testid="stDataFrame"] {
        background: #0f161d !important;
        border: 1px solid #263541 !important;
        border-radius: 5px;
        overflow: hidden;
    }
    [data-testid="stDataFrame"] * { color: #dfe7ee !important; }
    [data-testid="stDataFrame"] th {
        background: #17232e !important;
        color: #b9c6d2 !important;
        font-size: 0.75rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        border-bottom: 1px solid #3a4a57 !important;
    }
    [data-testid="stDataFrame"] td {
        background: #111820 !important;
        border-bottom: 1px solid #202d38 !important;
        font-variant-numeric: tabular-nums;
    }
    [data-testid="stDataFrame"] tr:nth-child(even) td { background: #0f171e !important; }
    [data-testid="stDataFrame"] tr:hover td { background: #182732 !important; }

    [data-testid="stDataEditor"],
    [data-testid="stDataEditor"] * {
        background-color: #111820 !important;
        color: #dfe7ee !important;
    }
    [data-testid="stExpander"] {
        background: #111820 !important;
        border: 1px solid #263541 !important;
        border-left: 3px solid #48a9f8 !important;
        border-radius: 5px !important;
        margin-bottom: 6px;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary * { color: #edf3f8 !important; }
    [data-testid="stExpander"] summary:hover { background: #17232e !important; }
    [data-testid="stExpander"] [data-testid="stMetric"] {
        background: #0f161d;
        border: 1px solid #263541;
        border-left: 3px solid #48a9f8;
        box-shadow: none;
        padding: 9px;
        min-height: 78px;
    }

    [data-testid="stAlert"] {
        background: #17222c;
        border: 1px solid #394957;
        color: #dfe7ee !important;
    }
    [data-testid="stAlert"] * { color: #dfe7ee !important; }
    hr { border-color: #263541 !important; }
    a, a * { color: #65b7ef !important; }
    ::placeholder { color: #7f8c98 !important; }
    ::selection { background: #315d78; color: #ffffff; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=300, show_spinner=False)
def cached_history(ticker: str, period: str, interval: str = "1d") -> tuple[pd.DataFrame, str | None]:
    return market_data.get_history(ticker, period, interval)


@st.cache_data(ttl=300, show_spinner=False)
def cached_day_move(ticker: str) -> dict:
    return market_data.get_day_move(ticker)


@st.cache_data(ttl=900, show_spinner=False)
def cached_quote(ticker: str) -> dict:
    return market_data.get_quote(ticker)


@st.cache_data(ttl=300, show_spinner=False)
def cached_news(ticker: str) -> tuple[list[dict], str | None]:
    return market_data.get_news(ticker)


def initialize_holdings() -> None:
    local_db.initialize()
    legacy_path = Path(__file__).resolve().parent / "portfolio_data.json"
    if not local_db.load_holdings().empty:
        pass
    else:
        local_db.migrate_legacy_json(legacy_path)

    if "holdings" not in st.session_state:
        st.session_state.holdings = db_holdings_as_legacy()
        st.session_state.holdings_baseline = st.session_state.holdings.copy()


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def db_holdings_as_legacy() -> pd.DataFrame:
    frame = local_db.load_holdings()
    if frame.empty:
        return portfolio.empty_holdings() if False else pd.DataFrame(columns=[
            "Ticker", "Shares", "Average cost per share ($)", "Current price ($)",
            "Asset type", "Sector", "Notes", "Price source", "Price as of",
        ])
    frame = frame.rename(columns={"Manual/current price ($)": "Current price ($)"})
    return frame.rename(columns={"Current price ($)": "Current price ($)"})


def save_legacy_frame(frame: pd.DataFrame) -> None:
    sqlite_frame = frame.copy()
    if "Current price ($)" in sqlite_frame:
        sqlite_frame = sqlite_frame.rename(columns={"Current price ($)": "Manual/current price ($)"})
    if "Sector" not in sqlite_frame:
        sqlite_frame["Sector"] = ""
    local_db.save_holdings(sqlite_frame)


def show_portfolio_overview() -> None:
    st.header("Portfolio Overview")
    st.caption("Local educational portfolio monitor; values use available Yahoo Finance closes, not a live brokerage feed.")

    holdings = db_holdings_as_legacy()
    cash = local_db.get_cash()
    valued, position_metrics = portfolio.analyze_holdings(holdings)

    market_value = float(position_metrics["market_value"])
    total_value = market_value + cash
    cost_basis = float(position_metrics["cost_basis"])
    gain_loss = float(position_metrics["gain_loss"])

    day_change = 0.0
    day_change_available = False
    if not valued.empty:
        for _, row in valued.iterrows():
            move = cached_day_move(str(row["Ticker"]))
            if move["previous_close"] is not None:
                day_change += float(row["Shares"]) * (float(row["Current price ($)"]) - float(move["previous_close"]))
                day_change_available = True

    transactions = local_db.load_transactions()
    realized_gain, _ = analytics.realized_fifo(transactions)

    account_strip = st.columns(6)
    account_strip[0].metric("Total account value", format_currency(total_value))
    account_strip[1].metric("Cash & cash invest", format_currency(cash))
    account_strip[2].metric("Total market value", format_currency(market_value))
    account_strip[3].metric("Day change", format_currency(day_change) if day_change_available else "Not available", "latest close vs prior close" if day_change_available else None)
    account_strip[4].metric("Total cost basis", format_currency(cost_basis))
    account_strip[5].metric("Unrealized gain/loss", format_currency(gain_loss), f"{position_metrics['return_pct']:.2f}%")

    detail_strip = st.columns(4)
    detail_strip[0].metric("Realized gain/loss", format_currency(realized_gain), "FIFO ledger preview")
    detail_strip[1].metric("Positions", str(position_metrics["valued_positions"]))
    detail_strip[2].metric("Unpriced positions", str(position_metrics["unresolved_positions"]))
    detail_strip[3].metric("Cash weight", f"{cash / total_value * 100:.2f}%" if total_value > 0 else "0.00%")

    refresh_col, data_col = st.columns([1, 4])
    with refresh_col:
        if st.button("Refresh market data"):
            st.cache_data.clear()
            st.rerun()
    with data_col:
        st.caption("Data source: Yahoo Finance through yfinance; last refresh: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S local time") + ".")

    allocation = portfolio.allocation_by_asset_type(valued)
    allocation_col, concentration_col = st.columns([2, 1])
    with allocation_col:
        st.subheader("Allocation by holding")
        if valued.empty:
            st.info("No valued holdings are available yet.")
        else:
            holding_chart = valued.sort_values("Market value ($)", ascending=False).set_index("Ticker")
            st.bar_chart(holding_chart["Portfolio weight (%)"], use_container_width=True, height=260)

    with concentration_col:
        st.subheader("Largest positions")
        if valued.empty:
            st.info("No concentration data yet.")
        else:
            largest = valued.sort_values("Market value ($)", ascending=False).head(5)
            for _, row in largest.iterrows():
                st.write(f"**{row['Ticker']}**  \n{float(row['Portfolio weight (%)']):.2f}% of valued holdings")

    st.subheader("Benchmark comparison")
    benchmark = st.text_input("Benchmark ticker", value="SPY", key="benchmark_ticker").strip().upper()
    benchmark_period = st.selectbox("Benchmark range", ["1mo", "3mo", "6mo", "1y", "5y"], index=2, key="benchmark_period")
    if benchmark:
        benchmark_history, benchmark_error = market_data.get_history(benchmark, benchmark_period, "1d")
        if benchmark_error:
            st.warning(benchmark_error)
        elif benchmark_history.empty or "Close" not in benchmark_history:
            st.warning("Benchmark history is unavailable for the selected range.")
        else:
            benchmark_close = pd.to_numeric(benchmark_history["Close"], errors="coerce").dropna()
            if len(benchmark_close) >= 2:
                benchmark_return = benchmark_close.iloc[-1] / benchmark_close.iloc[0] - 1
                st.metric(f"{benchmark} period return", f"{benchmark_return * 100:.2f}%")
                st.line_chart(benchmark_close.rename(benchmark).to_frame(), use_container_width=True)

                weighted_proxy = None
                for _, position in valued.iterrows():
                    history, error = market_data.get_history(str(position["Ticker"]), benchmark_period, "1d")
                    if error or history.empty or "Close" not in history:
                        continue
                    close = pd.to_numeric(history["Close"], errors="coerce").dropna()
                    if close.empty:
                        continue
                    normalized = close / close.iloc[0]
                    weighted = normalized * float(position["Portfolio weight (%)"]) / 100
                    weighted_proxy = weighted if weighted_proxy is None else weighted_proxy.add(weighted, fill_value=0)

                if weighted_proxy is not None and len(weighted_proxy.dropna()) >= 30:
                    proxy_values = weighted_proxy.dropna() * float(total_value)
                    proxy_returns = proxy_values.pct_change().dropna()
                    benchmark_returns = benchmark_close.pct_change().dropna()
                    portfolio_returns, benchmark_returns = analytics.aligned_returns(proxy_values, benchmark_close)
                    volatility = analytics.annualized_volatility(portfolio_returns)
                    drawdown = analytics.maximum_drawdown(proxy_values)
                    settings = local_db.load_settings()
                    risk_free = float(settings.get("risk_free_rate", "0") or 0.0) / 100
                    sharpe = analytics.sharpe_ratio(portfolio_returns, risk_free)
                    beta, correlation = analytics.beta_and_correlation(portfolio_returns, benchmark_returns)

                    r1, r2, r3, r4, r5 = st.columns(5)
                    r1.metric("Proxy volatility", f"{volatility * 100:.2f}%" if volatility is not None else "Not enough data")
                    r2.metric("Maximum drawdown", f"{drawdown * 100:.2f}%" if drawdown is not None else "Not enough data")
                    r3.metric("Sharpe ratio", f"{sharpe:.2f}" if sharpe is not None else "Not enough data")
                    r4.metric(f"{benchmark} beta", f"{beta:.2f}" if beta is not None else "Not enough data")
                    r5.metric(f"{benchmark} correlation", f"{correlation:.2f}" if correlation is not None else "Not enough data")
                    st.caption("Risk metrics use a weighted historical close proxy for valued holdings and the selected benchmark. They are not a verified brokerage time-weighted return.")
                else:
                    st.caption("Portfolio proxy risk metrics require at least 30 aligned observations and are not shown.")
                st.caption("Benchmark comparison only; this is not the historical return of the full portfolio.")


def show_holdings_transactions() -> None:
    st.header("Holdings and Transactions")

    cash = st.number_input("Cash balance ($)", min_value=0.0, value=float(local_db.get_cash()), step=100.0, format="%.2f")
    if st.button("Save cash balance"):
        local_db.set_cash(cash)
        st.success("Cash balance saved locally.")

    holdings = db_holdings_as_legacy()

    with st.container(border=True):
        st.subheader("Quick add holding")
        st.caption("Enter a ticker and shares. The app fetches the latest available Yahoo Finance close immediately and stores the source/date.")
        q1, q2, q3, q4 = st.columns([1.2, 1, 1.2, 1])
        with q1:
            quick_ticker = st.text_input("Ticker", key="quick_holdings_ticker", placeholder="AAPL", max_chars=20).strip().upper()
        with q2:
            quick_shares = st.number_input("Shares", min_value=0.0, value=0.0, step=1.0, format="%.4f", key="quick_holdings_shares")
        with q3:
            quick_cost = st.number_input("Price bought at ($)", min_value=0.0, value=0.0, step=0.01, format="%.2f", key="quick_holdings_cost")
        with q4:
            quick_asset = st.selectbox("Asset type", portfolio.ASSET_TYPES, key="quick_holdings_asset")

        q5, q6, q7 = st.columns([1, 3, 1])
        with q5:
            quick_sector = st.text_input("Sector", key="quick_holdings_sector", placeholder="Optional")
        with q6:
            quick_notes = st.text_input("Notes", key="quick_holdings_notes", placeholder="Optional position note")
        with q7:
            st.write("")
            quick_add = st.button("Add and fetch price", type="primary", use_container_width=True)

        if quick_add:
            if not quick_ticker:
                st.error("Enter a ticker symbol or CASH.")
            elif quick_shares <= 0:
                st.error("Shares must be greater than zero.")
            else:
                frame = holdings.copy()
                existing = frame[
                    frame["Ticker"].fillna("").astype(str).str.upper() == quick_ticker
                ]

                if quick_asset == "Cash":
                    quick_ticker = "CASH"
                    fetched_price = 1.0
                    fetched_source = "Cash value"
                    fetched_date = datetime.now().strftime("%Y-%m-%d %H:%M")
                else:
                    market = market_data.get_latest_price(quick_ticker)
                    fetched_price = market["price"]
                    fetched_source = "Yahoo Finance (yfinance)" if fetched_price is not None else "Unavailable"
                    fetched_date = market["as_of"] or datetime.now().strftime("%Y-%m-%d %H:%M")

                if not frame.empty:
                    existing = frame[
                        frame["Ticker"].fillna("").astype(str).str.upper() == quick_ticker
                    ]
                else:
                    existing = frame.iloc[0:0]

                if not existing.empty:
                    index = existing.index[0]
                    old_shares = float(frame.at[index, "Shares"] or 0)
                    old_cost = float(frame.at[index, "Average cost per share ($)"] or 0)
                    total_shares = old_shares + float(quick_shares)
                    if quick_cost > 0:
                        weighted_cost = (
                            old_shares * old_cost + float(quick_shares) * quick_cost
                        ) / total_shares if old_cost > 0 else quick_cost
                    else:
                        weighted_cost = old_cost
                    frame.at[index, "Shares"] = total_shares
                    frame.at[index, "Average cost per share ($)"] = weighted_cost
                    frame.at[index, "Current price ($)"] = fetched_price
                    frame.at[index, "Asset type"] = quick_asset
                    frame.at[index, "Sector"] = quick_sector.strip()
                    frame.at[index, "Notes"] = quick_notes.strip()
                    frame.at[index, "Price source"] = fetched_source
                    frame.at[index, "Price as of"] = fetched_date
                    st.success(f"Expanded {quick_ticker} to {total_shares:.4f} shares/units.")
                else:
                    new_row = pd.DataFrame([{
                        "Ticker": quick_ticker,
                        "Shares": float(quick_shares),
                        "Average cost per share ($)": float(quick_cost),
                        "Current price ($)": fetched_price,
                        "Asset type": quick_asset,
                        "Notes": quick_notes.strip(),
                        "Sector": quick_sector.strip(),
                        "Price source": fetched_source,
                        "Price as of": fetched_date,
                    }])
                    frame = pd.concat([frame, new_row], ignore_index=True)
                    st.success(f"Added {quick_ticker} with {quick_shares:.4f} shares/units.")

                save_legacy_frame(frame)
                st.rerun()

    st.subheader("Holdings")
    edited = st.data_editor(
        holdings,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Ticker": st.column_config.TextColumn("Ticker"),
            "Shares": st.column_config.NumberColumn("Shares / units", min_value=0.0001, step=1.0, format="%.4f"),
            "Average cost per share ($)": st.column_config.NumberColumn("Average cost", min_value=0.0, format="$%.2f"),
            "Current price ($)": st.column_config.NumberColumn("Latest/manual price", min_value=0.0, format="$%.2f", help="A provider-fetched value is refreshed only through the provider button. Manual entry is never overwritten."),
            "Asset type": st.column_config.SelectboxColumn("Asset type", options=portfolio.ASSET_TYPES),
            "Sector": st.column_config.TextColumn("Sector"),
            "Notes": st.column_config.TextColumn("Notes", width="medium"),
            "Price source": st.column_config.TextColumn("Price source", disabled=True),
            "Price as of": st.column_config.TextColumn("Price as of", disabled=True),
        },
        key="sqlite_holdings_editor",
        height=280,
    )

    baseline_holdings = st.session_state.get("holdings_editor_baseline")
    if baseline_holdings is None:
        st.session_state.holdings_editor_baseline = holdings.copy()

    action1, action2 = st.columns(2)
    with action1:
        if st.button("Save holdings locally", type="primary"):
            marked = edited.copy()
            baseline = st.session_state.holdings_editor_baseline
            for index in range(min(len(marked), len(baseline))):
                old = baseline.iloc[index].get("Current price ($)")
                new = marked.iloc[index].get("Current price ($)")
                if not ((pd.isna(old) and pd.isna(new)) or (pd.notna(old) and pd.notna(new) and float(old) == float(new))):
                    marked.at[index, "Price source"] = "Manual entry"
                    marked.at[index, "Price as of"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            save_legacy_frame(marked)
            st.session_state.holdings_editor_baseline = marked.copy()
            st.success("Holdings saved to the local SQLite database.")
    with action2:
        refresh_action_col, interval_col = st.columns([1, 1])
        with interval_col:
            refresh_interval = st.selectbox("Auto refresh", ["Off", "1 minute", "5 minutes", "15 minutes"], index=0, key="holdings_refresh_interval")

        if st.button("Refresh provider prices", disabled=not market_data.is_available()):
            updated = edited.copy()
            count = 0
            for index, row in updated.iterrows():
                ticker = str(row.get("Ticker", "")).strip().upper()
                manual = row.get("Current price ($)")
                source = str(row.get("Price source", "") or "")
                if ticker and ticker != "CASH" and source != "Manual entry":
                    result = market_data.get_latest_price(ticker)
                    if result["price"] is not None:
                        updated.at[index, "Current price ($)"] = result["price"]
                        updated.at[index, "Price source"] = "Yahoo Finance (yfinance)"
                        updated.at[index, "Price as of"] = result["as_of"]
                        count += 1
            save_legacy_frame(updated)
            st.success(f"Fetched {count} available price(s). Manual prices were left unchanged.")
            st.rerun()

    if refresh_interval != "Off":
        st.caption(f"Auto refresh preference: {refresh_interval}. Manual prices are never overwritten; provider-owned positions refresh while this page stays open.")
        auto_refresh_holdings_fragment()
    else:
        st.caption("Auto refresh is off. Use 'Refresh provider prices' for an immediate provider call.")

    valued_positions, _ = portfolio.analyze_holdings(edited)
    st.subheader("Position summary")
    if valued_positions.empty:
        st.info("Add or fetch a current price to display valued positions.")
    else:
        position_view = valued_positions.copy()
        position_view["Day change ($)"] = None
        position_view["Day change (%)"] = None
        for _, row in position_view.iterrows():
            move = cached_day_move(str(row["Ticker"]))
            if move["previous_close"] is not None:
                day_change = float(row["Current price ($)"]) - float(move["previous_close"])
                position_view.at[row.name, "Day change ($)"] = day_change
                position_view.at[row.name, "Day change (%)"] = day_change / float(move["previous_close"]) * 100

        position_columns = [
            "Ticker", "Shares", "Current price ($)", "Day change ($)", "Day change (%)",
            "Market value ($)", "Average cost per share ($)", "Cost basis ($)",
            "Gain / loss ($)", "Return (%)", "Portfolio weight (%)",
        ]

        def position_colors(value):
            if isinstance(value, str) or pd.isna(value):
                return ""
            color = "#2f9e44" if float(value) >= 0 else "#c92a2a"
            return f"color: {color}; font-weight: 700"

        styled_positions = position_view[position_columns].style.format({
            "Shares": "{:.4f}",
            "Current price ($)": "${:,.2f}",
            "Day change ($)": lambda value: "N/A" if pd.isna(value) else f"{float(value):+,.2f}",
            "Day change (%)": lambda value: "N/A" if pd.isna(value) else f"{float(value):+.2f}%",
            "Market value ($)": "${:,.2f}",
            "Average cost per share ($)": "${:,.2f}",
            "Cost basis ($)": "${:,.2f}",
            "Gain / loss ($)": "${:,.2f}",
            "Return (%)": lambda value: "N/A" if pd.isna(value) else f"{float(value):+.2f}%",
            "Portfolio weight (%)": "{:.2f}%",
        }).applymap(position_colors, subset=["Day change ($)", "Day change (%)", "Gain / loss ($)", "Return (%)"])

        st.dataframe(styled_positions, use_container_width=True, hide_index=True, height=300)

    st.subheader("Transaction ledger")
    transactions = local_db.load_transactions()
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        trade_date = st.date_input("Date", value=datetime.now().date())
    with c2:
        tx_ticker = st.text_input("Ticker", key="tx_ticker").strip().upper()
    with c3:
        tx_type = st.selectbox("Type", ["Buy", "Sell", "Dividend", "Fee"])
    with c4:
        tx_quantity = st.number_input("Quantity", min_value=0.0, value=0.0, step=1.0, format="%.4f")
    with c5:
        tx_price = st.number_input("Price ($)", min_value=0.0, value=0.0, step=0.01, format="%.2f")
    with c6:
        tx_fee = st.number_input("Fee ($)", min_value=0.0, value=0.0, step=0.01, format="%.2f")

    if st.button("Add transaction"):
        if not tx_ticker:
            st.error("Enter a ticker symbol.")
        elif tx_type != "Dividend" and tx_quantity <= 0:
            st.error("Quantity must be greater than zero.")
        else:
            local_db.add_transaction(trade_date.isoformat(), tx_ticker, tx_type, tx_quantity, tx_price, tx_fee)
            st.success("Transaction added locally.")
            st.rerun()

    if transactions.empty:
        st.info("No transactions recorded. Manual holdings remain available.")
    else:
        st.dataframe(transactions, use_container_width=True, hide_index=True)
        delete_id = st.number_input("Transaction ID to delete", min_value=1, step=1, value=1)
        if st.button("Delete selected transaction"):
            local_db.delete_transaction(int(delete_id))
            st.success("Transaction deleted.")
            st.rerun()

    realized, ledger_holdings = analytics.realized_fifo(transactions)
    st.metric("FIFO realized gain/loss", format_currency(realized), "Educational estimate; not tax-lot reporting")

    st.subheader("CSV import and export")
    csv_template = pd.DataFrame(columns=["Ticker", "Shares", "Average cost per share ($)", "Manual/current price ($)", "Asset type", "Sector", "Notes"])
    st.download_button("Download CSV template", csv_template.to_csv(index=False).encode("utf-8"), "portfolio_template.csv", "text/csv")
    uploaded = st.file_uploader("Import holdings CSV", type=["csv"])
    if uploaded:
        preview, errors = local_db.preview_holdings_csv(uploaded.getvalue())
        if errors:
            for error in errors:
                st.error(error)
        else:
            st.caption("Preview before import")
            st.dataframe(preview, use_container_width=True, hide_index=True)
            if st.button("Replace local holdings with this preview"):
                save_legacy_frame(preview)
                st.success("CSV holdings imported into SQLite.")
                st.rerun()


def show_research_terminal() -> None:
    st.header("Stock Research")
    ticker = st.text_input("Ticker", value="MSFT", placeholder="Example: MSFT", key="research_ticker").strip().upper()
    if not ticker:
        st.info("Enter a ticker symbol to begin.")
        return

    latest = market_data.get_latest_price(ticker)
    quote = cached_quote(ticker)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Latest available close", format_currency(latest["price"]) if latest["price"] is not None else "Not available")
    c2.metric("Market cap", market_data.compact_currency(quote.get("market_cap")))
    c3.metric("Exchange", quote.get("exchange", "Not available"))
    c4.metric("Currency", quote.get("currency", "Not available"))

    st.caption(f"Company: {quote.get('company', ticker)}  |  Sector: {quote.get('sector', 'Not available')}  |  Industry: {quote.get('industry', 'Not available')}")
    if latest["error"]:
        st.warning(latest["error"])
    else:
        st.caption(f"Latest close source: Yahoo Finance (yfinance). Price date: {latest['as_of']}. Data may be delayed.")

    control1, control2, control3 = st.columns([1, 1, 2])
    with control1:
        period = st.selectbox("Date range", ["1mo", "3mo", "6mo", "1y", "5y"], index=2)
    with control2:
        interval = st.selectbox("Interval", ["1d", "1wk", "1mo"], index=0)
    with control3:
        sensitivity = st.slider("Pivot sensitivity", min_value=2, max_value=10, value=3)

    history, history_error = cached_history(ticker, period, interval)
    if history_error:
        st.warning(history_error)
        return
    if history.empty:
        st.warning("No historical chart data was returned.")
        return

    indicator_frame = analytics.calculate_indicators(history)

    show_sma = st.checkbox("20 / 50 / 100 / 200 SMA", value=True)
    show_ema = st.checkbox("20 / 50 EMA", value=False)
    show_bbands = st.checkbox("Bollinger Bands", value=False)
    show_volume = st.checkbox("Volume", value=True)
    show_vwap = st.checkbox("VWAP", value=False)

    chart_frame = indicator_frame.copy()
    if not show_sma:
        chart_frame = chart_frame.drop(columns=[column for column in chart_frame if column.startswith("SMA")], errors="ignore")
    if not show_ema:
        chart_frame = chart_frame.drop(columns=[column for column in chart_frame if column.startswith("EMA")], errors="ignore")
    if not show_bbands:
        chart_frame = chart_frame.drop(columns=[column for column in chart_frame if column in ("BB middle", "BB upper", "BB lower")], errors="ignore")
    if not show_vwap:
        chart_frame = chart_frame.drop(columns=[column for column in chart_frame if column == "VWAP"], errors="ignore")

    price_chart = charting.build_stock_chart(history, ticker, chart_frame)

    swing_highs, swing_lows = analytics.find_pivots(history, sensitivity)
    for _, point in swing_highs.iterrows():
        price_chart.add_trace(charting.go.Scatter(
            x=[point["Date"]], y=[point["Price"]], mode="markers",
            marker=dict(color=charting.COLORS["green"], size=8, symbol="triangle-up"),
            name="Analytical swing high",
        ))
    for _, point in swing_lows.iterrows():
        price_chart.add_trace(charting.go.Scatter(
            x=[point["Date"]], y=[point["Price"]], mode="markers",
            marker=dict(color=charting.COLORS["red"], size=8, symbol="triangle-down"),
            name="Analytical swing low",
        ))

    if len(swing_highs) >= 2:
        recent_highs = swing_highs.tail(2)
        price_chart.add_shape(type="line", x0=recent_highs.iloc[0]["Date"], y0=recent_highs.iloc[0]["Price"], x1=recent_highs.iloc[1]["Date"], y1=recent_highs.iloc[1]["Price"], line=dict(color=charting.COLORS["green"], width=1, dash="dot"), name="Analytical trend reference")
    if len(swing_lows) >= 2:
        recent_lows = swing_lows.tail(2)
        price_chart.add_shape(type="line", x0=recent_lows.iloc[0]["Date"], y0=recent_lows.iloc[0]["Price"], x1=recent_lows.iloc[1]["Date"], y1=recent_lows.iloc[1]["Price"], line=dict(color=charting.COLORS["red"], width=1, dash="dot"), name="Analytical trend reference")

    for pivot_label, pivot_frame in (("Analytical historical high cluster", swing_highs), ("Analytical historical low cluster", swing_lows)):
        if pivot_frame.empty:
            continue
        prices = pivot_frame["Price"]
        if len(prices) >= 2:
            cluster = float(prices.quantile(0.75)) if "high" in pivot_label else float(prices.quantile(0.25))
            price_chart.add_hline(y=cluster, line_dash="dot", line_width=1, line_color=charting.COLORS["yellow"], annotation_text=pivot_label)

    st.plotly_chart(price_chart, use_container_width=True)
    if show_volume:
        st.plotly_chart(charting.build_volume_chart(history), use_container_width=True)

    rsi_chart, macd_chart, atr_chart, adx_chart = charting.build_indicator_panels(indicator_frame)
    st.plotly_chart(rsi_chart, use_container_width=True)
    st.plotly_chart(macd_chart, use_container_width=True)
    st.plotly_chart(atr_chart, use_container_width=True)
    st.plotly_chart(adx_chart, use_container_width=True)

    st.caption("Adjusted close convention: yfinance history requests adjusted prices. Indicators use these closes and require enough observations; partial lines are not forecasts.")

    st.subheader("Indicator method")
    st.markdown("""
    - **SMA / EMA:** simple and exponential moving averages for trend context.
    - **RSI 14:** momentum oscillator; 30 and 70 are chart reference levels, not automatic signals.
    - **MACD 12/26/9:** difference of exponential averages with a 9-period signal line.
    - **Bollinger Bands 20, 2σ:** volatility bands around a 20-period mean.
    - **ATR 14:** average true range for price movement magnitude.
    - **ADX / directional indicators:** available only when OHLC data and enough observations support a correct calculation.
    - **VWAP:** shown for valid intraday-style OHLC/volume data; it is not appropriate to treat a full-period chart VWAP as a live institutional benchmark.
    """)

    show_news = st.checkbox("Show recent news", value=True)
    if show_news:
        st.subheader("Recent news")
        news, news_error = cached_news(ticker)
        if news_error:
            st.warning(news_error)
        else:
            for item in news:
                if item["url"]:
                    st.markdown(f"### [{item['title']}]({item['url']})")
                else:
                    st.markdown(f"### {item['title']}")
                st.caption(f"{item['provider']} · {item['date'] or 'Date unavailable'}")


def show_watchlist_page() -> None:
    st.header("Watchlist")
    watchlist = local_db.load_watchlist()

    c1, c2, c3 = st.columns([1, 3, 1])
    with c1:
        ticker = st.text_input("Add ticker", key="watch_ticker").strip().upper()
    with c2:
        notes = st.text_input("Notes", key="watch_notes")
    with c3:
        st.write("")
        if st.button("Add watchlist item", type="primary", use_container_width=True):
            if not ticker:
                st.error("Enter a ticker symbol.")
            else:
                local_db.add_watchlist_ticker(ticker, notes)
                st.success(f"Added {ticker}.")
                st.rerun()

    if watchlist.empty:
        st.info("Your watchlist is empty.")
        return

    for row in watchlist.itertuples(index=False):
        ticker = str(row.ticker).upper()
        latest = market_data.get_latest_price(ticker)
        day_move = cached_day_move(ticker)
        quote = cached_quote(ticker)
        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
        with col1:
            st.write(f"**{ticker}**  \n{quote.get('company', ticker)}")
        with col2:
            st.write("**Latest close**  \n" + (format_currency(latest["price"]) if latest["price"] is not None else "Not available"))
        with col3:
            change = day_move["day_change"]
            pct = day_move["day_change_pct"]
            st.write("**Day change**  \n" + (f"{change:+,.2f} ({pct:+.2f}%)" if change is not None and pct is not None else "Not available"))
        with col4:
            if st.button("Remove", key=f"remove_watch_{ticker}"):
                local_db.remove_watchlist_ticker(ticker)
                st.rerun()
        st.caption(f"Notes: {row.notes or 'None'}")
        news_items, news_error = cached_news(ticker)
        if news_error:
            st.caption("Recent headline unavailable: " + news_error)
        elif news_items:
            headline = news_items[0]
            if headline["url"]:
                st.markdown(f"Recent headline: [{headline['title']}]({headline['url']})")
            else:
                st.caption("Recent headline: " + headline["title"])
        else:
            st.caption("Recent headline unavailable.")


def show_methodology_settings() -> None:
    st.header("Methodology and Settings")
    st.subheader("Market data")
    st.write("Provider: Yahoo Finance through yfinance, cached for 5 to 15 minutes.")
    st.write("Daily closes are adjusted closes unless the provider UI or yfinance response states otherwise.")

    benchmark = st.text_input("Default benchmark", value=local_db.load_settings().get("benchmark", "SPY")).strip().upper()
    risk_free = st.number_input("Risk-free rate assumption (%)", min_value=0.0, max_value=20.0, value=float(local_db.load_settings().get("risk_free_rate", "0") or 0.0), step=0.25)
    if st.button("Save settings"):
        local_db.save_setting("benchmark", benchmark)
        local_db.save_setting("risk_free_rate", str(risk_free))
        st.success("Settings saved locally.")

    st.subheader("Back up local database")
    if st.button("Create SQLite backup"):
        backup_path = Path(__file__).resolve().parent / f"portfolio_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"
        local_db.export_backup(backup_path)
        with backup_path.open("rb") as handle:
            st.download_button("Download backup", handle.read(), backup_path.name, "application/x-sqlite3")

    st.subheader("Methodology")
    st.markdown("""
    - Unrealized P/L = market value minus cost basis.
    - Cost basis uses manually entered average cost unless a FIFO transaction ledger is used for preview calculations.
    - Portfolio weights use valued holdings only.
    - Volatility annualizes daily returns using 252 periods.
    - Sharpe ratio uses the settings risk-free rate divided across 252 periods.
    - Swing pivots identify local maxima or minima using configurable neighboring observations; they are analytical references, not forecasts.
    - The app does not place orders or provide tax reporting.
    """)


@st.fragment(run_every=timedelta(minutes=1))
def auto_refresh_holdings_fragment() -> None:
    """Refresh provider-owned prices at the selected interval without touching manual values."""
    interval = st.session_state.get("holdings_refresh_interval", "Off")
    interval_minutes = {"1 minute": 1, "5 minutes": 5, "15 minutes": 15}.get(interval)
    if interval_minutes is None:
        return

    now = datetime.now()
    last_refresh = st.session_state.get("holdings_last_auto_refresh")
    if last_refresh:
        elapsed = now - last_refresh
        if elapsed < timedelta(minutes=interval_minutes):
            return

    frame = db_holdings_as_legacy()
    if frame.empty:
        return

    changed = 0
    for index, row in frame.iterrows():
        ticker = str(row.get("Ticker", "")).strip().upper()
        source = str(row.get("Price source", "") or "")
        if ticker and ticker != "CASH" and source != "Manual entry":
            result = market_data.get_latest_price(ticker)
            if result["price"] is not None:
                frame.at[index, "Current price ($)"] = result["price"]
                frame.at[index, "Price source"] = "Yahoo Finance (yfinance)"
                frame.at[index, "Price as of"] = result["as_of"]
                changed += 1

    if changed:
        save_legacy_frame(frame)
    st.session_state.holdings_last_auto_refresh = now


def mark_manual_edits(frame: pd.DataFrame) -> pd.DataFrame:
    """Mark any price changed in the editor as manually entered."""
    baseline = st.session_state.get("holdings_baseline", pd.DataFrame())
    updated = frame.copy()
    for index in range(len(updated)):
        if index >= len(baseline):
            continue
        old = baseline.iloc[index].get("Current price ($)")
        new = updated.iloc[index].get("Current price ($)")
        changed = not (
            (pd.isna(old) and pd.isna(new))
            or (pd.notna(old) and pd.notna(new) and float(old) == float(new))
        )
        if changed:
            updated.at[index, "Price source"] = "Manual entry"
            updated.at[index, "Price as of"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return updated


def show_portfolio() -> None:
    st.header("Portfolio")
    st.caption("Add a position quickly, or edit existing holdings in the table below.")

    with st.container(border=True):
        st.subheader("Add holding")
        ticker_col, shares_col, cost_col = st.columns([1.2, 1, 1.2])

        with ticker_col:
            ticker = st.text_input("Ticker", key="quick_ticker", placeholder="AAPL", max_chars=20).strip().upper()
        with shares_col:
            shares = st.number_input("Shares", min_value=0.0, value=0.0, step=1.0, format="%.4f", key="quick_shares")
        with cost_col:
            bought_at = st.number_input("Price bought at ($)", min_value=0.0, value=0.0, step=0.01, format="%.2f", key="quick_bought_at")

        asset_col, notes_col, button_col = st.columns([1, 3, 1])
        with asset_col:
            asset_type = st.selectbox("Asset type", portfolio.ASSET_TYPES, key="quick_asset_type")
        with notes_col:
            notes = st.text_input("Notes", key="quick_notes", placeholder="Optional position note")
        with button_col:
            st.write("")
            add_holding = st.button("Add position", type="primary", use_container_width=True)

        if add_holding:
            ticker = ticker.strip().upper()
            if not ticker:
                st.error("Enter a ticker or CASH.")
            elif shares <= 0:
                st.error("Shares must be greater than zero.")
            else:
                if asset_type == "Cash" and ticker == "":
                    ticker = "CASH"

                cost_value = bought_at if bought_at > 0 else 0.0
                if asset_type == "Cash":
                    ticker = "CASH"
                    cost_value = 1.0 if cost_value == 0 else cost_value

                new_row = pd.DataFrame([{
                    "Ticker": ticker,
                    "Shares": float(shares),
                    "Average cost per share ($)": float(cost_value),
                    "Current price ($)": None,
                    "Asset type": asset_type,
                    "Notes": notes.strip(),
                    "Price source": "Not fetched",
                    "Price as of": "",
                }])

                existing = st.session_state.holdings[
                    st.session_state.holdings["Ticker"].fillna("").astype(str).str.upper() == ticker
                ]

                if not existing.empty:
                    index = existing.index[0]
                    existing_shares = float(existing.iloc[0].get("Shares") or 0)
                    existing_cost = float(existing.iloc[0].get("Average cost per share ($)") or 0)
                    total_shares = existing_shares + float(shares)

                    if cost_value > 0:
                        weighted_cost = (
                            existing_shares * existing_cost + float(shares) * cost_value
                        ) / total_shares if existing_cost > 0 else cost_value
                    else:
                        weighted_cost = existing_cost

                    st.session_state.holdings.at[index, "Shares"] = total_shares
                    st.session_state.holdings.at[index, "Average cost per share ($)"] = weighted_cost
                    if notes.strip():
                        old_notes = str(st.session_state.holdings.at[index, "Notes"] or "").strip()
                        st.session_state.holdings.at[index, "Notes"] = f"{old_notes}; {notes.strip()}" if old_notes else notes.strip()
                    st.session_state.holdings.at[index, "Asset type"] = asset_type
                    st.success(f"Expanded {ticker} to {total_shares:.4f} shares/units.")
                else:
                    st.session_state.holdings = pd.concat([st.session_state.holdings, new_row], ignore_index=True)
                    st.success(f"Added {ticker} with {shares:.4f} shares/units.")

                st.session_state.holdings_baseline = st.session_state.holdings.copy()
                st.rerun()

    st.subheader("Holdings editor")
    holdings = st.data_editor(
        st.session_state.holdings,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Ticker": st.column_config.TextColumn("Ticker", help="A ticker symbol, or CASH for cash."),
            "Shares": st.column_config.NumberColumn("Shares / units", min_value=0.0001, step=1.0, format="%.4f"),
            "Average cost per share ($)": st.column_config.NumberColumn("Average cost", min_value=0.0, format="$%.2f"),
            "Current price ($)": st.column_config.NumberColumn("Current price", min_value=0.0, format="$%.2f"),
            "Asset type": st.column_config.SelectboxColumn("Asset type", options=portfolio.ASSET_TYPES),
            "Notes": st.column_config.TextColumn("Notes", width="medium"),
            "Price source": st.column_config.TextColumn("Price source", disabled=True),
            "Price as of": st.column_config.TextColumn("Price as of", disabled=True),
        },
        key="holdings_editor",
    )
    st.session_state.holdings = holdings

    action_col, status_col = st.columns([2, 3])
    with action_col:
        lookup_button = st.button("Fetch missing prices", type="primary", disabled=not market_data.is_available())
        save_button = st.button("Save holdings locally")
    with status_col:
        if not market_data.is_available():
            st.error("yfinance is unavailable. Install requirements before fetching prices.")

    if lookup_button:
        updated = st.session_state.holdings.copy()
        fetch_count = 0
        for index, row in updated.iterrows():
            ticker = str(row.get("Ticker", "")).strip().upper()
            asset_type = str(row.get("Asset type", "Stock")).strip()
            manual_price = row.get("Current price ($)")

            if asset_type == "Cash":
                if ticker == "":
                    updated.at[index, "Ticker"] = "CASH"
                if pd.isna(manual_price) or manual_price is None:
                    updated.at[index, "Current price ($)"] = 1.0
                    updated.at[index, "Average cost per share ($)"] = 1.0
                updated.at[index, "Price source"] = "Cash value"
                updated.at[index, "Price as of"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                fetch_count += 1
                continue

            if ticker and (pd.isna(manual_price) or manual_price is None):
                result = market_data.get_latest_price(ticker)
                if result["price"] is not None:
                    updated.at[index, "Current price ($)"] = result["price"]
                    updated.at[index, "Price source"] = "Yahoo Finance (yfinance)"
                    updated.at[index, "Price as of"] = result["as_of"]
                    fetch_count += 1
                else:
                    updated.at[index, "Price source"] = "Unavailable"
                    updated.at[index, "Price as of"] = datetime.now().strftime("%Y-%m-%d %H:%M")

        st.session_state.holdings = updated
        st.session_state.holdings_baseline = updated.copy()
        st.session_state.holdings_save_message = f"Updated {fetch_count} position price(s). Unavailable prices remain blank."
        st.rerun()

    if save_button:
        updated = mark_manual_edits(st.session_state.holdings)
        updated = portfolio.normalize_holdings(updated)
        st.session_state.holdings = updated
        st.session_state.holdings_baseline = updated.copy()
        try:
            data_store.save_holdings(updated)
            st.success("Holdings saved locally to portfolio_data.json.")
        except OSError as error:
            st.error(f"Could not save holdings locally: {error}")

    if st.session_state.get("holdings_save_message"):
        st.info(st.session_state.holdings_save_message)
        st.session_state.holdings_save_message = None

    valued, metrics = portfolio.analyze_holdings(st.session_state.holdings)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Portfolio value", format_currency(metrics["market_value"]))
    m2.metric("Cost basis", format_currency(metrics["cost_basis"]))
    m3.metric("Unrealized gain/loss", format_currency(metrics["gain_loss"]))
    m4.metric("Total return", f"{metrics['return_pct']:.2f}%")

    if metrics["unresolved_positions"]:
        st.caption(f"{metrics['unresolved_positions']} position(s) have no valid current price and are excluded from portfolio totals.")

    allocation = portfolio.allocation_by_asset_type(valued)
    allocation_col, summary_col = st.columns([2, 3])
    with allocation_col:
        st.subheader("Allocation")
        if allocation.empty:
            st.info("Add a valued position to view allocation.")
        else:
            st.bar_chart(allocation.set_index("Asset type")["Market value ($)"], use_container_width=True, height=220)

    with summary_col:
        st.subheader("Position monitor")
        valued_count = len(valued)
        gain_count = int((valued["Gain / loss ($)"] > 0).sum()) if valued_count else 0
        loss_count = int((valued["Gain / loss ($)"] < 0).sum()) if valued_count else 0
        s1, s2, s3 = st.columns(3)
        s1.metric("Positions", str(valued_count))
        s2.metric("Gain positions", str(gain_count))
        s3.metric("Loss positions", str(loss_count))
        st.caption("Live-style monitor: latest available closes, prior-close moves, and local cost basis.")

    st.subheader("Holdings")
    if valued.empty:
        st.info("No valued positions yet. Enter or fetch current prices.")
    else:
        position_table = valued.copy()
        position_table["Day change ($)"] = None
        position_table["Day change (%)"] = None

        st.caption("Expand a ticker to review position details.")
        for _, holding in valued.sort_values("Ticker").iterrows():
            day_move = cached_day_move(str(holding["Ticker"]))
            current_price = float(holding["Current price ($)"])
            if day_move["previous_close"] is not None:
                position_day_change = current_price - float(day_move["previous_close"])
                position_day_change_pct = position_day_change / float(day_move["previous_close"]) * 100
            else:
                position_day_change = None
                position_day_change_pct = None

            position_table.at[holding.name, "Day change ($)"] = position_day_change
            position_table.at[holding.name, "Day change (%)"] = position_day_change_pct

            day_change_text = f"{position_day_change:+,.2f}" if position_day_change is not None else "N/A"
            with st.expander(
                f"{holding['Ticker']}  |  {holding['Shares']:.4f} shares  |  "
                f"{format_currency(float(holding['Market value ($)']))}  |  {day_change_text} today"
            ):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Last price", format_currency(current_price))
                c2.metric("Day change", day_change_text)
                c3.metric("Day change %", f"{position_day_change_pct:+.2f}%" if position_day_change_pct is not None else "N/A")
                c4.metric("Portfolio weight", f"{float(holding['Portfolio weight (%)']):.2f}%")

                c5, c6, c7, c8 = st.columns(4)
                c5.metric("Shares", f"{float(holding['Shares']):.4f}")
                c6.metric("Average cost", format_currency(float(holding["Average cost per share ($)"])))
                c7.metric("Total cost", format_currency(float(holding["Cost basis ($)"])))
                c8.metric("Unrealized return", f"{float(holding['Return (%)'] or 0):.2f}%")
                st.write(f"**Unrealized gain/loss:** {format_currency(float(holding['Gain / loss ($)']))}")
                st.write(f"**Asset type:** {holding['Asset type']}  |  **Price source:** {holding['Price source']}  |  **Price date:** {holding['Price as of'] or 'Not recorded'}")
                st.write(f"**Notes:** {holding['Notes'] or 'None'}")

        display_columns = [
            "Ticker", "Asset type", "Shares", "Current price ($)",
            "Day change ($)", "Day change (%)", "Market value ($)",
            "Average cost per share ($)", "Cost basis ($)",
            "Gain / loss ($)", "Return (%)", "Portfolio weight (%)",
            "Price source", "Price as of", "Notes",
        ]
        st.dataframe(
            position_table[display_columns].style.format({
                "Shares": "{:.4f}",
                "Current price ($)": "${:,.2f}",
                "Day change ($)": lambda value: "N/A" if pd.isna(value) else f"{float(value):+,.2f}",
                "Day change (%)": lambda value: "N/A" if pd.isna(value) else f"{float(value):+.2f}%",
                "Market value ($)": "${:,.2f}",
                "Average cost per share ($)": "${:,.2f}",
                "Cost basis ($)": "${:,.2f}",
                "Gain / loss ($)": "${:,.2f}",
                "Return (%)": lambda value: "N/A" if pd.isna(value) else f"{value:.2f}%",
                "Portfolio weight (%)": "{:.2f}%",
            }),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Export position monitor as CSV",
            position_table[display_columns].to_csv(index=False).encode("utf-8"),
            file_name="portfolio_analysis.csv",
            mime="text/csv",
        )


def show_research() -> None:
    st.header("Stock Research")
    ticker = st.text_input("Ticker", value="MSFT", placeholder="Example: MSFT").strip().upper()
    if not ticker:
        st.info("Enter a ticker symbol to begin.")
        return

    latest = market_data.get_latest_price(ticker)
    quote = cached_quote(ticker)

    overview, performance, news_tab = st.tabs(["Overview", "Recent performance", "News"])

    with overview:
        left, right = st.columns([1, 2])
        with left:
            st.subheader(quote.get("company", ticker))
            st.write(f"**Ticker:** {ticker}")
            st.write(f"**Sector:** {quote.get('sector', 'Not available')}")
            st.write(f"**Industry:** {quote.get('industry', 'Not available')}")
        with right:
            c1, c2, c3 = st.columns(3)
            c1.metric("Latest available close", format_currency(latest["price"]) if latest["price"] is not None else "Not available")
            c2.metric("Market cap", market_data.compact_currency(quote.get("market_cap")))
            c3.metric("Beta", f"{quote['beta']:.2f}" if quote.get("beta") is not None else "Not available")

            c4, c5, c6 = st.columns(3)
            low = quote.get("week_52_low")
            high = quote.get("week_52_high")
            c4.metric("52-week range", f"${low:,.2f} - ${high:,.2f}" if low is not None and high is not None else "Not available")
            pe = quote.get("trailing_pe")
            c5.metric("Trailing P/E", f"{pe:.2f}" if pe is not None else "Not available")
            dividend = quote.get("dividend_yield")
            if dividend is not None:
                dividend_decimal = float(dividend) / 100 if float(dividend) > 0.2 else float(dividend)
                dividend_text = f"{dividend_decimal * 100:.2f}%"
            else:
                dividend_text = "Not available"
            c6.metric("Dividend yield", dividend_text)

        if latest["error"]:
            st.warning(latest["error"])
        else:
            st.caption(f"Latest close source: Yahoo Finance (yfinance). Price date: {latest['as_of']}. Data may be delayed.")

    with performance:
        period = st.selectbox("Period", ["1mo", "3mo", "6mo", "1y", "5y"], index=2)
        history, history_error = cached_history(ticker, period)
        if history_error:
            st.warning(history_error)
        elif history.empty or "Close" not in history:
            st.warning("No historical closing prices were returned.")
        else:
            close = history["Close"].dropna()
            chart = close.rename(ticker).to_frame()
            st.line_chart(chart, use_container_width=True)
            if len(close) >= 2:
                first = float(close.iloc[0])
                last = float(close.iloc[-1])
                performance_pct = (last / first - 1) * 100 if first > 0 else 0.0
                st.metric(f"Period return ({period})", f"{performance_pct:.2f}%")
            st.caption("Source: Yahoo Finance (yfinance). Adjusted daily closing prices; availability varies by ticker.")

    with news_tab:
        news, news_error = cached_news(ticker)
        if news_error:
            st.warning(news_error)
        else:
            for item in news:
                if item["url"]:
                    st.markdown(f"### [{item['title']}]({item['url']})")
                else:
                    st.markdown(f"### {item['title']}")
                st.caption(f"{item['provider']} · {item['date'] or 'Date unavailable'}")
            st.caption("Source links point to third-party publishers. Headline completeness is not guaranteed.")


def show_about() -> None:
    st.header("About")
    st.markdown(
        """
        This app is an educational portfolio and stock research tool. It is not investment, tax, or financial advice.

        **How data is handled**

        - Yahoo Finance data is retrieved through the free `yfinance` package.
        - Prices and headlines may be delayed, incomplete, or unavailable.
        - A close labeled with a date is the latest daily close returned, not necessarily a live quote.
        - Portfolio holdings are saved only to `portfolio_data.json` in this project folder.
        - No credentials, paid API keys, or external portfolio database are used.

        **Local storage format**

        `portfolio_data.json` contains a format version and a `holdings` array. It is plain JSON and can be opened or backed up manually.
        """
    )


initialize_holdings()

st.sidebar.title("Research terminal")
page = st.sidebar.radio(
    "Navigation",
    ["Portfolio Overview", "Holdings and Transactions", "Stock Research", "Watchlist", "Methodology and Settings"],
)
st.sidebar.caption("Educational research only")

if page == "Portfolio Overview":
    show_portfolio_overview()
elif page == "Holdings and Transactions":
    show_holdings_transactions()
elif page == "Stock Research":
    show_research_terminal()
elif page == "Watchlist":
    show_watchlist_page()
else:
    show_methodology_settings()
