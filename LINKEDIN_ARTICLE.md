# LinkedIn Article Draft

> **Instructions before posting:**
> - Replace [YOUR SCREENSHOT X] placeholders with actual screenshots
> - Replace [YOUR GITHUB LINK] with your repo URL after pushing
> - Adjust the opening line if your office announcement is worded differently
> - Review and personalise any sentence that doesn't sound like your voice

---

## Article Title (pick one)

**Option A (direct):**
From Zero to Multi-Agent AI: How I Built and Deployed a Finance Assistant on Google's Agent Platform

**Option B (story-driven):**
I Built a Multi-Agent AI System on Google's Agentic Platform — Here's Everything I Learned (and Every Error I Hit)

**Option C (manager-friendly):**
Why I'm Excited About Our Move to Gemini Enterprise Agent Platform — and What I Did to Get Ready

---

## Article Body

---

Our organisation is moving to **Gemini Enterprise Agent Platform** (Vertex AI). So I decided to stop reading about it and actually build something with it.

Over the past two weeks I built a **Personal Finance Research Assistant** — a multi-agent AI system that routes user questions to specialist AI agents, fetches live market data, analyses a portfolio, retrieves real news, and synthesises everything into a single report. Then I deployed it to **Google Agent Engine** so it runs entirely in the cloud.

Here is everything I learned — including the parts that went wrong.

---

### What I Built

A multi-agent system using **Google ADK (Agent Development Kit) 2.2.0** with five agents working together:

```
finance_orchestrator  ← routes user intent
├── market_data_agent     ← live stock prices
├── portfolio_agent       ← holdings & P&L analysis  
├── news_agent            ← recent news per ticker
└── full_report_pipeline  ← guaranteed sequential execution
    ├── portfolio_agent
    ├── news_agent
    └── report_agent      ← final synthesised summary
```

**[SCREENSHOT 1: ADK web UI showing the agent graph with all 5 agents and their tools visible]**

The system can answer questions like:

- *"What's the current price of AAPL?"* → routes to market_data_agent only
- *"How is my portfolio doing?"* → routes to portfolio_agent only
- *"Give me a full summary of my portfolio including recent news"* → runs the full pipeline

**[SCREENSHOT 2: ADK event trace showing the routing decision and tool calls for a simple query]**

---

### The Technology Stack

| Layer | What I Used |
|---|---|
| Agent framework | Google ADK 2.2.0 |
| LLM | Gemini 2.5 Flash (via Vertex AI) |
| Market data | yfinance (Python) |
| Local dev | `adk web` (built-in browser UI) |
| Cloud runtime | Vertex AI Agent Engine (formerly Reasoning Engine) |
| Auth | Application Default Credentials (gcloud ADC) |
| Language | Python 3.12 |

---

### Key Learning 1: ADK Makes Multi-Agent Architecture Surprisingly Simple

Each agent is literally two files — `agent.py` and `tools.py`. A tool is just a Python function with a docstring. ADK converts it into something the LLM can call.

```python
def get_stock_quote(ticker: str) -> dict:
    """Fetches the latest price and daily change for a stock ticker."""
    ...

market_data_agent = Agent(
    name="market_data_agent",
    model="gemini-2.5-flash",
    instruction="You are a market data specialist...",
    tools=[get_stock_quote],
)
```

Run `adk web` and you instantly get a local browser UI with a full event trace showing every agent handoff, every tool call, and every LLM decision. For learning and debugging, it's excellent.

**[SCREENSHOT 3: adk web showing the full event trace for the "full summary" prompt — visible agent transfers and tool calls]**

---

### Key Learning 2: Use the Right Agent Type for the Job

ADK has four agent types. I made the mistake of trying to do everything with `LlmAgent`:

| Agent type | When to use it |
|---|---|
| `LlmAgent` (aka `Agent`) | Routing decisions — "which sub-agent should handle this?" |
| `SequentialAgent` | Guaranteed execution order — runs sub-agents one after another |
| `ParallelAgent` | Run sub-agents concurrently |
| `LoopAgent` | Repeat until a condition is met |

My biggest early bug: the orchestrator would call `portfolio_agent`, receive a complete-looking portfolio summary, and decide "job done" — never continuing to `news_agent` or `report_agent`.

**You cannot instruct an LLM to "keep going" after it gets a satisfying answer.** The fix was `SequentialAgent` — it runs `portfolio → news → report` in guaranteed order regardless of what each step returns. No LLM judgment involved.

```python
full_report_pipeline = SequentialAgent(
    name="full_report_pipeline",
    sub_agents=[portfolio_agent, news_agent, report_agent],
)
```

**[SCREENSHOT 4: Event trace showing the SequentialAgent running all three steps in order for the full summary prompt]**

---

### Key Learning 3: Gemini's Built-in Tools Can't Mix With Function Calling

I originally used `google_search` as a tool on the news agent. It immediately broke with:

```
400 INVALID_ARGUMENT: Built-in tools (google_search) and Function Calling 
cannot be combined in the same request.
```

**Why:** ADK injects `transfer_to_agent` function calls into every sub-agent (so the orchestrator can route between them). Gemini's API forbids mixing its built-in grounding tools with any other function calls in the same request.

**Fix:** I replaced `google_search` with a custom `get_stock_news(ticker)` function using yfinance's built-in `.news` property. For a finance use case this is actually better — structured data, no extra API key, ticker-scoped results.

---

### Key Learning 4: Agent Routing Loops Are Real

Before I added the correct flags, the agents went in circles:

```
orchestrator → report_agent (wrong first step)
report_agent → portfolio_agent (trying to gather data)
portfolio_agent → report_agent
report_agent → orchestrator (confused)
orchestrator → report_agent (again)
→ infinite loop, no output
```

**Fix:** Set `disallow_transfer_to_parent=True, disallow_transfer_to_peers=True` on all sub-agents. This removes the unwanted transfer tools so sub-agents can only produce a response and return — they can't initiate new transfers themselves.

---

### Key Learning 5: Multi-Agent = Multiplied Quota Usage

One user query triggers 6–8 separate LLM API calls. The free tier on Gemini API exhausted within minutes of testing:

- `gemini-2.5-flash`: 20 req/day cap (experimental preview model)
- `gemini-2.0-flash`: 1,500 req/day cap — gone in one afternoon of debugging
- `gemini-1.5-flash-8b`: 404 Not Found on my API key — doesn't exist on that endpoint

**Lesson:** Enable billing before building multi-agent systems. At pay-as-you-go rates, a full day of active development costs under $1. The free tier is designed for single-agent prototyping.

---

### Key Learning 6: AI Studio and Vertex AI Have Different Model Catalogs

When I switched from AI Studio to **Vertex AI / Google Agent Platform**, `gemini-2.0-flash` returned 404 — it simply isn't available on Vertex AI. I had to verify with a live API call to see what's actually available and switch to `gemini-2.5-flash`.

Always verify model availability programmatically, not from a blog post:

```python
client = genai.Client(vertexai=True, project="your-project", location="us-central1")
for model in client.models.list():
    print(model.name)
```

---

### Deploying to Agent Engine

After getting everything working locally, I deployed to **Vertex AI Agent Engine** with a single command:

```bash
adk deploy agent_engine \
  --project=finance-advisor-agent \
  --region=us-central1 \
  --display_name="Finance Advisor Agent" \
  finance_advisor
```

ADK handles the entire deployment pipeline — builds a Docker container, runs it in Google's managed infrastructure, wires up session management and the A2A (Agent-to-Agent) protocol endpoint. The deployed agent is **private by default** — protected by Google Cloud IAM, not publicly accessible.

**[SCREENSHOT 5: Vertex AI Agent Engine console showing the deployed "Finance Advisor Agent" as ACTIVE]**

**[SCREENSHOT 6: Agent Engine Playground in GCP console — chat UI with a live response showing portfolio summary or AAPL price]**

---

### Deployment Challenges I Hit

Getting to a successful `adk deploy` took several attempts. The errors and fixes, in order:

**1. `No module named 'vertexai'`**
The standalone `vertexai` pip package conflicts with `google-cloud-aiplatform`. Solution: uninstall `vertexai`, install `google-cloud-aiplatform[agent_engines]>=1.100.0` instead — it includes `vertexai` as a submodule.

**2. `module 'vertexai' has no attribute 'Client'`**
`google-cloud-aiplatform` 1.71.1 is too old. Needed 1.158.0+.

**3. `No module named 'a2a'`**
ADK automatically adds `--a2a` (Agent-to-Agent protocol) to the deployed container's startup command but doesn't install the package. Had to add it manually to the agent's requirements file.

**4. `No module named 'a2a.server.apps'`**
`a2a-sdk` 1.1.0 reorganised its module paths, breaking compatibility with ADK 2.2.0. Had to pin `a2a-sdk==0.3.26`.

None of these are in the official docs. You find them by reading the container logs in Cloud Logging.

---

### What "Google Agent Platform" Actually Gives You

Once deployed to Agent Engine, you get things you can't easily replicate yourself:

- **Managed session state** — conversations persist across calls without you managing a database
- **Built-in memory service** — agents can recall context across sessions
- **A2A protocol endpoint** — your agent can be called by other agents (agent-to-agent communication)
- **IAM security** — no public exposure, every call requires a valid GCP identity
- **Cloud Logging + Monitoring** — full observability out of the box
- **Scale to zero** — no idle compute costs

This is what separates "running an LLM" from "building on an enterprise agent platform."

---

### What's Next

This was a learning project, but the same patterns apply to real enterprise use cases — a customer service agent that routes to CRM, billing, and knowledge base sub-agents, or an internal research assistant that queries multiple internal APIs.

My next step is exploring **Agent-to-Agent (A2A) communication** — where separate agents deployed independently can discover and call each other. That's where multi-agent systems get genuinely powerful at enterprise scale.

Full code and setup instructions: **[YOUR GITHUB LINK]**

All the errors, fixes, and lessons captured here are also in the LEARNING_NOTES.md in the repo — raw notes written as I went, not cleaned up for the blog.

---

*Built with Google ADK 2.2.0, Gemini 2.5 Flash, Vertex AI Agent Engine, yfinance. Deployed on Google Cloud project `finance-advisor-agent`, `us-central1`.*

---

**#GoogleCloud #VertexAI #AgentAI #GoogleADK #GeminiAI #MultiAgentSystems #ArtificialIntelligence #MachineLearning #EnterpriseAI #Python #LLM #AgentEngine #GenerativeAI**

---

## Screenshot Checklist

Before posting, make sure you have these 6 screenshots:

| # | What to capture | Where to get it |
|---|---|---|
| 1 | Agent graph showing all 5 agents + tools | `adk web` → click the graph icon (top left of agent panel) |
| 2 | Event trace for a simple prompt (e.g. AAPL price) | `adk web` → Events tab after sending a prompt |
| 3 | Event trace for the full summary — shows SequentialAgent steps | `adk web` → Events tab for the full summary prompt |
| 4 | SequentialAgent trace (portfolio → news → report in order) | Same as above, scroll through the events |
| 5 | Agent Engine console showing deployed agent as ACTIVE | console.cloud.google.com → Vertex AI → Agent Engine |
| 6 | Agent Engine Playground with a live chat response | The playground URL from your deployment output |
