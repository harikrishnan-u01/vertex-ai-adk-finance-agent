import json
import os

import yfinance as yf

PORTFOLIO_FILE = os.path.join(os.path.dirname(__file__), "sample_portfolio.json")


def get_portfolio_summary() -> dict:
    """Returns the user's current sample portfolio holdings with live current values,
    allocation percentages, and unrealized gain/loss based on current market prices.

    Returns:
        A dictionary with total_value and a list of holdings, each containing
        ticker, shares, current_price, current_value, allocation_pct, and
        gain_loss_pct.
    """
    with open(PORTFOLIO_FILE) as f:
        data = json.load(f)

    holdings = []
    total_value = 0.0

    for h in data["holdings"]:
        ticker = h["ticker"]
        shares = h["shares"]
        cost_basis = h["cost_basis"]
        try:
            price = float(yf.Ticker(ticker).history(period="1d")["Close"].iloc[-1])
        except Exception:
            price = cost_basis

        value = shares * price
        gain_loss_pct = ((price - cost_basis) / cost_basis) * 100 if cost_basis else 0.0

        holdings.append({
            "ticker": ticker,
            "shares": shares,
            "current_price": round(price, 2),
            "current_value": round(value, 2),
            "gain_loss_pct": round(gain_loss_pct, 2),
        })
        total_value += value

    for h in holdings:
        h["allocation_pct"] = round((h["current_value"] / total_value) * 100, 2) if total_value else 0.0

    return {"total_value": round(total_value, 2), "holdings": holdings}
