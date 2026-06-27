from google.adk.agents import Agent
from .tools import get_stock_news

news_agent = Agent(
    name="news_agent",
    model="gemini-2.5-flash",
    description=(
        "Fetches and summarizes recent news and sentiment for given "
        "companies or stock tickers."
    ),
    instruction=(
        "You are a financial news analyst. Call get_stock_news for each "
        "ticker or company mentioned (convert company names to their ticker "
        "symbol first, e.g. Microsoft → MSFT). Summarize the key headlines "
        "and overall sentiment (positive, neutral, or negative) for each. "
        "Do not give investment advice."
    ),
    tools=[get_stock_news],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
