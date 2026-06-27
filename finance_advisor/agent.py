from google.adk.agents import Agent, SequentialAgent

from .sub_agents.market_data.agent import market_data_agent
from .sub_agents.portfolio.agent import portfolio_agent
from .sub_agents.news.agent import news_agent
from .sub_agents.report.agent import report_agent
from .sub_agents.portfolio.tools import get_portfolio_summary
from .sub_agents.news.tools import get_stock_news

# Dedicated agent instances for the sequential pipeline.
# Separate objects are required because ADK sets a parent_agent reference
# on each sub-agent when it is added to a parent; sharing the same instance
# across two parents would overwrite that reference.
_pipeline_portfolio = Agent(
    name="portfolio_agent",
    model="gemini-2.5-flash",
    description="Step 1 of full-report pipeline: retrieves portfolio holdings.",
    instruction=(
        "You are step 1 of a report pipeline. Call get_portfolio_summary and "
        "return the full holdings data — tickers, prices, values, and gain/loss. "
        "Be thorough; the next steps depend on this data."
    ),
    tools=[get_portfolio_summary],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

_pipeline_news = Agent(
    name="news_agent",
    model="gemini-2.5-flash",
    description="Step 2 of full-report pipeline: fetches news for portfolio holdings.",
    instruction=(
        "You are step 2 of a report pipeline. The previous step has provided "
        "portfolio holdings data. Call get_stock_news for each ticker in the "
        "portfolio (AAPL, MSFT, VTI). Return the key headlines and overall "
        "sentiment for each. Do not give investment advice."
    ),
    tools=[get_stock_news],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

# SequentialAgent guarantees portfolio → news → report runs in order without
# relying on LLM judgment to continue between steps.
full_report_pipeline = SequentialAgent(
    name="full_report_pipeline",
    description=(
        "Gathers live portfolio data, then fetches recent news for each "
        "holding, then synthesizes everything into a final report. Use for "
        "any broad request combining portfolio + news + summary."
    ),
    sub_agents=[_pipeline_portfolio, _pipeline_news, report_agent],
)

root_agent = Agent(
    name="finance_orchestrator",
    model="gemini-2.5-flash",
    description=(
        "Personal finance research assistant that routes to specialist "
        "sub-agents for stock data, portfolio analysis, news, and full reports."
    ),
    instruction=(
        "You are the orchestrator for a personal finance research assistant. "
        "Route each request to exactly ONE agent — never try to call multiple "
        "agents yourself:\n\n"
        "- market_data_agent: current price or basic info for a specific ticker\n"
        "- portfolio_agent: portfolio holdings, allocation, or performance only\n"
        "- news_agent: recent news or sentiment for a specific company or ticker\n"
        "- full_report_pipeline: ANY request that combines multiple areas — "
        "portfolio + news, full summary, overall health check, 'how am I doing', "
        "etc. Always prefer this for multi-topic requests.\n\n"
        "Do not sequence agents yourself. For multi-topic requests, always "
        "delegate to full_report_pipeline as a single step."
    ),
    sub_agents=[market_data_agent, portfolio_agent, news_agent, full_report_pipeline],
)
