from google.adk.agents import Agent
from .tools import get_portfolio_summary

portfolio_agent = Agent(
    name="portfolio_agent",
    model="gemini-2.5-flash",
    description=(
        "Analyzes the user's current sample investment portfolio: holdings, "
        "allocation, total value, and gain/loss."
    ),
    instruction=(
        "You are a portfolio analyst. Call get_portfolio_summary to retrieve "
        "the user's current holdings and report total value, allocation "
        "percentages, and gain/loss per holding. Be factual and concise."
    ),
    tools=[get_portfolio_summary],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
