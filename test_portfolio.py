import unittest

import pandas as pd

from portfolio import analyze_holdings


class PortfolioTest(unittest.TestCase):
    def test_analysis_excludes_missing_price_and_zero_shares(self):
        frame = pd.DataFrame([
            {
                "Ticker": "AAPL",
                "Shares": 2,
                "Average cost per share ($)": 100,
                "Current price ($)": 150,
                "Asset type": "Stock",
                "Notes": "",
                "Price source": "Yahoo Finance (yfinance)",
                "Price as of": "2026-12-30",
            },
            {
                "Ticker": "CASH",
                "Shares": 50,
                "Average cost per share ($)": 1,
                "Current price ($)": 1,
                "Asset type": "Cash",
                "Notes": "",
                "Price source": "Cash value",
                "Price as of": "2026-12-30",
            },
            {
                "Ticker": "MSFT",
                "Shares": 1,
                "Average cost per share ($)": 400,
                "Current price ($)": None,
                "Asset type": "Stock",
                "Notes": "",
                "Price source": "Not fetched",
                "Price as of": "",
            },
            {
                "Ticker": "BAD",
                "Shares": 0,
                "Average cost per share ($)": 10,
                "Current price ($)": 20,
                "Asset type": "Stock",
                "Notes": "",
                "Price source": "Manual entry",
                "Price as of": "",
            },
        ])

        valued, metrics = analyze_holdings(frame)

        self.assertEqual(set(valued["Ticker"]), {"AAPL", "CASH"})
        self.assertEqual(metrics["market_value"], 350)
        self.assertEqual(metrics["cost_basis"], 250)
        self.assertEqual(metrics["gain_loss"], 100)
        self.assertEqual(metrics["unresolved_positions"], 1)
