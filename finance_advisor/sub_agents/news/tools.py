import yfinance as yf


def get_stock_news(ticker: str, max_items: int = 5) -> dict:
    """Fetches recent news headlines and summaries for a stock ticker.

    Args:
        ticker: The stock ticker symbol (e.g. "MSFT", "AAPL", "VTI").
        max_items: Maximum number of articles to return (default 5).

    Returns:
        A dict with the ticker and a list of recent news items, each containing
        title, summary, publisher, pub_date, and url.
        Returns a dict with an "error" key if the ticker could not be resolved.
    """
    try:
        stock = yf.Ticker(ticker)
        raw = stock.news or []
        items = []
        for entry in raw[:max_items]:
            c = entry.get("content", {})
            items.append({
                "title": c.get("title", ""),
                "summary": c.get("summary", ""),
                "publisher": c.get("provider", {}).get("displayName", ""),
                "pub_date": c.get("pubDate", ""),
                "url": c.get("canonicalUrl", {}).get("url", ""),
            })
        return {"ticker": ticker.upper(), "news": items}
    except Exception as e:
        return {"error": str(e)}
