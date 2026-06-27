from google.adk.agents import Agent
from .tools import get_stock_quote

market_data_agent = Agent(
    name="market_data_agent",
    model="gemini-2.5-flash",
    description=(
        "Provides current stock prices, daily price changes, and basic company "
        "info for given ticker symbols."
    ),
    instruction=(
        "You are a market data specialist. When asked about a stock's price, "
        "performance, or basic info, call get_stock_quote for each relevant "
        "ticker mentioned. Return concise, factual data only - no investment "
        "advice or sentiment commentary."
    ),
    tools=[get_stock_quote],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
