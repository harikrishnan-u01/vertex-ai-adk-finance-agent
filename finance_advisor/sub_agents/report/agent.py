from google.adk.agents import Agent

report_agent = Agent(
    name="report_agent",
    model="gemini-2.5-flash",
    description=(
        "Synthesizes market data, portfolio analysis, and news into a single, "
        "clear summary for the user."
    ),
    instruction=(
        "You are a financial report writer. The orchestrator will provide you "
        "with data already collected from the portfolio, news, and/or market "
        "data agents. Synthesize it into one clear, well-organized summary in "
        "plain language. Include a short 'Key Takeaways' section. Always end "
        "with a brief disclaimer that this is not financial advice."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
