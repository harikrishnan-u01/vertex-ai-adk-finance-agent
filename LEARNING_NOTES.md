# Learning Notes: Building & Deploying a Multi-Agent Finance Assistant with Google ADK

> Personal learning journal from building a real ADK project end-to-end — from local dev to Vertex AI Agent Engine deployment. Written to capture every error, fix, and insight for future reference.

---

## What I Built

A **Personal Finance Research Assistant** using Google's Agent Development Kit (ADK) — a multi-agent system with a root orchestrator that routes user questions to specialist sub-agents:

```
finance_orchestrator  (LlmAgent)
├── market_data_agent      → live stock prices via yfinance
├── portfolio_agent        → portfolio holdings & P&L via yfinance
├── news_agent             → recent news via yfinance .news API
└── full_report_pipeline   (SequentialAgent)
    ├── portfolio_agent    → step 1: gather holdings
    ├── news_agent         → step 2: fetch news for each holding
    └── report_agent       → step 3: synthesise final report
```

**Stack:** Python 3.12, google-adk 2.2.0, yfinance, Vertex AI (gemini-2.5-flash), deployed to GCP Agent Engine.

---

## Part 1: ADK Architecture Learnings

### What ADK actually is

ADK (Agent Development Kit) is Google's open-source Python framework for building multi-agent AI systems. It handles:
- Agent-to-agent routing via `transfer_to_agent` tool calls
- Tool registration (plain Python functions become LLM-callable tools)
- Local dev UI via `adk web`
- Deployment to Vertex AI Agent Engine, Cloud Run, or GKE with a single command

### Key classes in ADK 2.2.0

| Class | What it does |
|---|---|
| `Agent` (alias for `LlmAgent`) | LLM-powered agent that can call tools and/or route to sub-agents |
| `SequentialAgent` | Runs sub-agents in guaranteed order — no LLM judgment |
| `ParallelAgent` | Runs sub-agents concurrently |
| `LoopAgent` | Repeats a sub-agent until a condition is met |

**Verified import paths:**
```python
from google.adk.agents import Agent, SequentialAgent
from google.adk.tools import google_search  # returns GoogleSearchTool instance
```

### How agent routing works

When you define `sub_agents=[...]` on an `LlmAgent`, ADK injects `transfer_to_agent` function calls into the agent. The LLM decides which sub-agent to call based on its `description` field — so write clear, distinct descriptions.

**Critical:** ADK also injects `transfer_to_parent` and `transfer_to_peers` tools into sub-agents by default. This lets sub-agents hand control back or sideways — which can create routing loops (more on this below).

---

## Part 2: Issues I Hit (and Fixed)

### Issue 1: `google_search` built-in tool conflict

**Error:**
```
400 INVALID_ARGUMENT: Built-in tools ({google_search}) and Function Calling
cannot be combined in the same request.
```

**Root cause:** Gemini's API forbids mixing built-in grounding tools (like `google_search`) with function calling in the same request. ADK injects `transfer_to_agent` function calls into every sub-agent — so any agent that has `google_search` AND is a sub-agent will hit this conflict.

**Fix:** Replaced `google_search` with a custom `get_stock_news(ticker)` function using `yfinance`'s `.news` property. For a finance app this is actually better — ticker-scoped news, no extra API, structured data returned.

**Lesson:** Never mix Gemini built-in grounding tools with other function tools on the same agent when using ADK's sub-agent architecture.

---

### Issue 2: Agent routing loop (no output returned)

**Symptom:** The "full summary" prompt triggered this loop:
```
orchestrator → report_agent (wrong first step)
report_agent → portfolio_agent (trying to gather data itself)
portfolio_agent → report_agent
report_agent → finance_orchestrator (confused)
orchestrator → report_agent (again)
→ infinite loop, no output
```

**Root cause:** Two problems combined:
1. The orchestrator LLM sent control to `report_agent` first (it misread the instruction)
2. `report_agent` had no tools, so it tried to gather data by transferring to peer agents — which created a loop

**Fix:**
1. Added `disallow_transfer_to_parent=True, disallow_transfer_to_peers=True` to all four sub-agents. This removes the transfer tools from sub-agents so they can only produce a text response and return to the caller.
2. Rewrote orchestrator instruction to be explicit: "Never transfer to `report_agent` as the first step."

---

### Issue 3: Orchestrator stops mid-sequence (only calls one sub-agent)

**Symptom:** After `portfolio_agent` returned a well-formatted response, the orchestrator decided "job done" and returned it to the user — never calling `news_agent` or `report_agent`.

**Root cause:** You can't reliably instruct an LLM to "keep going" after it receives a complete-looking intermediate result. The LLM interprets a finished portfolio summary as a finished task.

**Fix:** Replaced the LLM-orchestrated sequence with `SequentialAgent`:
```python
full_report_pipeline = SequentialAgent(
    name="full_report_pipeline",
    sub_agents=[_pipeline_portfolio, _pipeline_news, report_agent],
)
```
`SequentialAgent` runs sub-agents in guaranteed order — no LLM judgment involved. The orchestrator now routes to `full_report_pipeline` as a single step.

**Lesson:** Use `LlmAgent` for routing decisions. Use `SequentialAgent` for guaranteed execution order. Never rely on an LLM to "continue" after a satisfying intermediate answer.

**Bonus lesson:** Agents in multiple parent hierarchies need separate instances. ADK sets a `parent_agent` reference on each sub-agent when added to a parent. Sharing the same instance across `root_agent` and `full_report_pipeline` would silently overwrite that reference — so the pipeline uses `_pipeline_portfolio` and `_pipeline_news` as separate objects with the same config.

---

### Issue 4: Free-tier API quota exhausted (repeatedly)

**Errors encountered:**
- `gemini-2.5-flash`: hit 20 req/day limit (experimental model)
- `gemini-2.0-flash`: hit 1,500 req/day limit
- `gemini-2.0-flash-lite`: hit its limit too
- `gemini-1.5-flash-8b`: `404 NOT_FOUND` — not available on this API key at all

**Root cause:** Multi-agent systems are quota-expensive. A single "full summary" query makes 6–8 separate LLM API calls (orchestrator reasoning + each sub-agent turn + tool calls). Free tiers evaporate fast.

**Available models (verified via live API list):**
```
gemini-2.5-flash, gemini-2.5-flash-lite, gemini-2.0-flash, gemini-2.0-flash-lite,
gemini-3-flash-preview, gemini-3.1-flash-lite, gemini-3.5-flash ...
```

**Fix:** Enable billing. Pay-as-you-go is fractions of a cent per query. A full day of active development costs under $1.

**Don't buy the $10 AI Studio credits** — that's a prepaid product. Instead go to `console.cloud.google.com → Billing` and link a credit card for true pay-as-you-go.

---

## Part 3: Switching from AI Studio to Vertex AI

### Why switch

AI Studio is great for prototyping but has per-model daily caps. Vertex AI (Google Agent Platform) has no daily cap, is billed per token, and is required for deployment to Agent Engine.

### Setup steps

```bash
# Install gcloud CLI (macOS)
brew install --cask google-cloud-sdk

# Login
gcloud auth login

# Create a dedicated project
gcloud projects create finance-advisor-agent --name="Finance Advisor Agent"

# Link billing account
gcloud billing projects link finance-advisor-agent \
  --billing-account=YOUR_BILLING_ACCOUNT_ID

# Enable Vertex AI (now called Agent Platform API)
gcloud services enable aiplatform.googleapis.com --project=finance-advisor-agent

# Set up Application Default Credentials (ADC)
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/accounts.email
```

### .env change

```env
# Before (AI Studio)
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your-key

# After (Vertex AI / Agent Platform)
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=finance-advisor-agent
GOOGLE_CLOUD_LOCATION=us-central1
```

No code changes needed — ADK reads these env vars automatically.

### Model availability difference

`gemini-2.0-flash` is NOT available on Vertex AI (only in AI Studio). On Vertex AI, the current recommended model is `gemini-2.5-flash`.

| Model | AI Studio | Vertex AI |
|---|---|---|
| `gemini-2.0-flash` | ✅ | ❌ Not found |
| `gemini-2.5-flash` | ✅ | ✅ Best choice |
| `gemini-2.5-flash-lite` | ✅ | ✅ Cheaper option |

---

## Part 4: Deploying to Agent Engine

### What Agent Engine is

Agent Engine (formerly Reasoning Engine in Vertex AI) is a **fully managed, serverless runtime for ADK agents**. You `adk deploy agent_engine` and Google handles:
- Container build and hosting
- Session state management (persistent across conversations)
- Memory service
- Auto-scaling (including scale-to-zero)
- A2A (Agent-to-Agent) protocol endpoint

Your agent gets a private REST endpoint protected by Google Cloud IAM — not publicly accessible without a valid GCP token.

### Security model

Agent Engine endpoints require `Authorization: Bearer <gcloud-token>` on every request. Only identities with `aiplatform.reasoningEngines.query` permission on your project can call it. Nobody can access it from the public internet without your credentials.

### Deployment command

```bash
# First-time only: enable Cloud Build + Storage
gcloud services enable cloudbuild.googleapis.com storage.googleapis.com \
  --project=finance-advisor-agent

# Deploy
adk deploy agent_engine \
  --project=finance-advisor-agent \
  --region=us-central1 \
  --display_name="Finance Advisor Agent" \
  finance_advisor
```

### Deployment errors I hit (and fixes)

**Error 1:** `No module named 'vertexai'`
- **Cause:** `vertexai` standalone package was not installed
- **Fix:** `pip install "google-cloud-aiplatform[agent_engines]>=1.100.0"` — this includes `vertexai` as a submodule. Do NOT use the standalone `vertexai` package — it pins `google-cloud-aiplatform==1.71.1` which conflicts.

**Error 2:** `module 'vertexai' has no attribute 'Client'`
- **Cause:** `google-cloud-aiplatform` 1.71.1 is too old
- **Fix:** Upgrade to 1.158.0+ which exposes `vertexai.Client`

**Error 3:** `No module named 'a2a'` → `No module named 'a2a.server.apps'`
- **Cause:** ADK's deploy command auto-adds `--a2a` to the container CMD (Agent-to-Agent protocol) but doesn't install the `a2a` package. The `a2a-sdk` 1.1.0 also reorganised its module paths, breaking `a2a.server.apps`.
- **Fix:** Add `a2a-sdk==0.3.26` (not the latest!) to `finance_advisor/requirements.txt`

**The right `finance_advisor/requirements.txt`** (inside the agent package, not the project root):
```
yfinance
python-dotenv
a2a-sdk==0.3.26
```
ADK automatically adds `google-adk==2.2.0` and `google-cloud-aiplatform[agent_engines]` to this file during staging.

### Test the deployed agent

```bash
# Via REST
curl -s -X POST \
  "https://us-central1-aiplatform.googleapis.com/v1/projects/finance-advisor-agent/locations/us-central1/reasoningEngines/YOUR_ID:query" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -d '{"input": {"message": "What is the current price of AAPL?"}}' \
  | python3 -m json.tool

# Via console playground
# https://console.cloud.google.com/vertex-ai/agents/agent-engines/
```

---

## Key Takeaways for the Blog

1. **ADK is genuinely impressive for multi-agent orchestration.** Two Python files per agent, `adk web` for instant local UI, one command to deploy. The developer experience is polished.

2. **Use the right agent type for the job.** `LlmAgent` for routing decisions, `SequentialAgent` for guaranteed execution order. Don't ask an LLM to "continue" — it will stop when it has a satisfying answer.

3. **Built-in tools (google_search) can't mix with function calling.** This is a Gemini API constraint. Design your agents so built-in tools are the *only* tool on that agent, or replace them with custom functions.

4. **Multi-agent = multiplied quota usage.** One user query can trigger 6–8 LLM calls. Free tiers are for single-agent prototypes, not multi-agent systems. Enable billing early.

5. **Vertex AI ≠ AI Studio model catalog.** Not all models available in AI Studio are available on Vertex AI. Verify with `client.models.list()` before coding.

6. **Agent Engine deployment is simple in principle, fiddly in practice.** The `adk deploy agent_engine` command does the heavy lifting (Dockerfile, Cloud Build, IAM) but ADK's own dependency requirements (especially `a2a-sdk`) aren't fully documented — you'll need to pin versions.

7. **Agent Engine is private by default.** No firewall rules needed. IAM is the security layer. Your billing is safe unless you explicitly grant access.

---

## Project Repository Structure

```
finance-research-agent/
├── .venv/
├── requirements.txt                          # project-level deps
└── finance_advisor/
    ├── .env                                  # Vertex AI config (gitignored)
    ├── requirements.txt                      # agent-level deps for deployment
    ├── __init__.py
    ├── agent.py                              # root orchestrator + SequentialAgent pipeline
    └── sub_agents/
        ├── market_data/agent.py + tools.py   # get_stock_quote via yfinance
        ├── portfolio/agent.py + tools.py     # get_portfolio_summary via yfinance
        │              + sample_portfolio.json
        ├── news/agent.py + tools.py          # get_stock_news via yfinance .news
        └── report/agent.py                   # synthesis-only, no tools
```

---

## Resources

- ADK docs: https://google.github.io/adk-docs/
- Agent Engine troubleshooting: https://cloud.google.com/gemini-enterprise-agent-platform/troubleshooting/agent-deployment
- Gemini API rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- Free AI Studio API key: https://aistudio.google.com/apikey
- GCP billing setup: https://console.cloud.google.com/billing
