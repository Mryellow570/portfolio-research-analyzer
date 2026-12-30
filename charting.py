"""Plotly chart construction for stock research and indicator panels."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go


COLORS = {
    "background": "#05070a",
    "panel": "#090d12",
    "grid": "#1a2630",
    "text": "#f4f7fb",
    "cyan": "#00e5ff",
    "green": "#39ff14",
    "red": "#ff5c69",
    "yellow": "#ffe600",
}


def build_stock_chart(frame: pd.DataFrame, ticker: str, indicator_frame: pd.DataFrame | None = None) -> go.Figure:
    frame = frame.copy()
    if indicator_frame is None:
        indicator_frame = frame

    has_ohlc = all(column in frame for column in ("Open", "High", "Low", "Close"))
    figure = go.Figure()

    if has_ohlc:
        figure.add_trace(go.Candlestick(
            x=frame.index,
            open=frame["Open"],
            high=frame["High"],
            low=frame["Low"],
            close=frame["Close"],
            name="OHLC",
            increasing_line_color=COLORS["green"],
            decreasing_line_color=COLORS["red"],
        ))
    else:
        figure.add_trace(go.Scatter(
            x=frame.index,
            y=frame["Close"],
            mode="lines",
            line=dict(color=COLORS["cyan"], width=2),
            name="Close",
        ))

    overlay_colors = [COLORS["yellow"], "#ff8c42", "#a78bfa", "#60a5fa", "#2dd4bf", "#f472b6"]
    for index, column in enumerate(indicator_frame.columns):
        if column.startswith("SMA") or column.startswith("EMA") or column == "BB upper" or column == "BB lower" or column == "BB middle":
            figure.add_trace(go.Scatter(
                x=indicator_frame.index,
                y=indicator_frame[column],
                mode="lines",
                name=column,
                line=dict(color=overlay_colors[index % len(overlay_colors)], width=1.5),
            ))

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor=COLORS["background"],
        plot_bgcolor=COLORS["panel"],
        font=dict(color=COLORS["text"]),
        height=560,
        margin=dict(l=48, r=24, t=48, b=48),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        title=dict(text=f"{ticker} Price and overlays", x=0.01),
        xaxis=dict(showgrid=True, gridcolor=COLORS["grid"]),
        yaxis=dict(showgrid=True, gridcolor=COLORS["grid"], title="Price"),
    )
    figure.update_xaxes(rangeslider_visible=False)
    return figure


def build_volume_chart(frame: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    if "Volume" not in frame:
        figure.update_layout(title="Volume unavailable", template="plotly_dark")
        return figure

    if "Close" in frame:
        previous_close = frame["Close"].shift(1)
        colors = [COLORS["green"] if close >= previous else COLORS["red"]
                  for close, previous in zip(frame["Close"].iloc[1:], previous_close.iloc[1:])]
        colors.insert(0, COLORS["cyan"])
    else:
        colors = [COLORS["cyan"]] * len(frame)
    figure.add_trace(go.Bar(x=frame.index, y=frame["Volume"], marker_color=colors, name="Volume"))
    if "Average volume 20" in frame:
        figure.add_trace(go.Scatter(x=frame.index, y=frame["Average volume 20"], mode="lines", name="Average volume 20", line=dict(color=COLORS["yellow"])))
    figure.update_layout(template="plotly_dark", paper_bgcolor=COLORS["background"], plot_bgcolor=COLORS["panel"], height=220, margin=dict(l=48, r=24, t=38, b=38), hovermode="x unified", title="Volume")
    return figure


def build_indicator_panels(indicators: pd.DataFrame) -> tuple[go.Figure, go.Figure, go.Figure, go.Figure]:
    rsi = go.Figure()
    rsi.add_trace(go.Scatter(x=indicators.index, y=indicators.get("RSI 14"), mode="lines", name="RSI 14", line=dict(color=COLORS["yellow"])))
    rsi.add_hline(y=70, line_dash="dash", line_color=COLORS["red"])
    rsi.add_hline(y=30, line_dash="dash", line_color=COLORS["green"])
    rsi.update_layout(template="plotly_dark", paper_bgcolor=COLORS["background"], plot_bgcolor=COLORS["panel"], height=230, title="RSI (14)", margin=dict(l=48, r=24, t=38, b=38), yaxis=dict(range=[0, 100], gridcolor=COLORS["grid"]))

    macd = go.Figure()
    macd.add_trace(go.Scatter(x=indicators.index, y=indicators.get("MACD"), mode="lines", name="MACD", line=dict(color=COLORS["cyan"])))
    macd.add_trace(go.Scatter(x=indicators.index, y=indicators.get("MACD signal"), mode="lines", name="Signal", line=dict(color=COLORS["yellow"])))
    if "MACD histogram" in indicators:
        macd.add_trace(go.Bar(x=indicators.index, y=indicators["MACD histogram"], name="Histogram", marker_color="#718096"))
    macd.update_layout(template="plotly_dark", paper_bgcolor=COLORS["background"], plot_bgcolor=COLORS["panel"], height=230, title="MACD (12, 26, 9)", margin=dict(l=48, r=24, t=38, b=38), hovermode="x unified")

    atr = go.Figure()
    atr.add_trace(go.Scatter(x=indicators.index, y=indicators.get("ATR 14"), mode="lines", name="ATR 14", line=dict(color="#a78bfa")))
    atr.update_layout(template="plotly_dark", paper_bgcolor=COLORS["background"], plot_bgcolor=COLORS["panel"], height=230, title="ATR (14)", margin=dict(l=48, r=24, t=38, b=38), hovermode="x unified")

    adx = go.Figure()
    if "ADX 14" in indicators:
        adx.add_trace(go.Scatter(x=indicators.index, y=indicators["ADX 14"], mode="lines", name="ADX 14", line=dict(color=COLORS["yellow"])))
        adx.add_trace(go.Scatter(x=indicators.index, y=indicators.get("+DI 14"), mode="lines", name="+DI 14", line=dict(color=COLORS["green"])))
        adx.add_trace(go.Scatter(x=indicators.index, y=indicators.get("-DI 14"), mode="lines", name="-DI 14", line=dict(color=COLORS["red"])))
    adx.update_layout(template="plotly_dark", paper_bgcolor=COLORS["background"], plot_bgcolor=COLORS["panel"], height=230, title="ADX and directional indicators (14)", margin=dict(l=48, r=24, t=38, b=38), hovermode="x unified")
    return rsi, macd, atr, adx
