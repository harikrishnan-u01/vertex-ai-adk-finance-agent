import yfinance as yf


def get_stock_quote(ticker: str) -> dict:
    """Fetches the latest price, daily change percent, and basic info for a stock ticker.

    Args:
        ticker: The stock ticker symbol (e.g. "AAPL", "MSFT", "VTI").

    Returns:
        A dictionary with ticker, company name, price, currency, and day_change_pct,
        or a dict with an "error" key if the ticker could not be resolved.
    """
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="2d")
        if hist.empty:
            return {"error": f"No data found for ticker {ticker}"}

        last_close = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else last_close
        change_pct = ((last_close - prev_close) / prev_close) * 100

        info = stock.info
        return {
            "ticker": ticker.upper(),
            "company": info.get("longName", ticker),
            "price": round(last_close, 2),
            "currency": info.get("currency", "USD"),
            "day_change_pct": round(change_pct, 2),
        }
    except Exception as e:
        return {"error": str(e)}
