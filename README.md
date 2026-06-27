![Personal Finance Research Assistant](Gemini_Generated_Image_tzank9tzank9tzan.png)

# Personal Finance Research Assistant

A multi-agent AI app built with [Google ADK](https://google.github.io/adk-docs/) (v2.2.0) that routes finance questions to specialist sub-agents and synthesizes results into a plain-language summary. Deployable to **Vertex AI Agent Engine** (Google Agent Platform) with a single command.

> **Read the full write-up:** [I Built a Multi-Agent AI System on Google's Agentic Platform — Here's Everything I Learned](https://www.linkedin.com/pulse/i-built-multi-agent-ai-system-googles-agentic-platform-nair-dbmmc)

## Architecture

```
finance_orchestrator  (LlmAgent — routes single-topic queries)
├── market_data_agent      → fetches live stock prices via yfinance
├── portfolio_agent        → analyses sample portfolio holdings via yfinance
├── news_agent             → fetches recent news via yfinance (.news)
└── full_report_pipeline   (SequentialAgent — guaranteed order for multi-topic queries)
    ├── portfolio_agent    → step 1: gather holdings data
    ├── news_agent         → step 2: fetch news for each holding
    └── report_agent       → step 3: synthesise into final report
```

`SequentialAgent` is used for the full-report flow so the pipeline runs in guaranteed order without relying on LLM judgment to continue between steps.

## Prerequisites

- Python 3.12+
- One of:
  - **AI Studio API key** (free, quickest to start): https://aistudio.google.com/apikey
  - **Google Cloud project with Vertex AI** (no daily quota cap, required for Agent Engine deployment)

## Quick Start (AI Studio)

```bash
# 1. Create and activate the virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure — copy the example and add your key
cp finance_advisor/.env.example finance_advisor/.env
# Edit finance_advisor/.env and set GOOGLE_API_KEY

# 4. Run locally
adk web
```

Open http://localhost:8000, select **finance_advisor** → **finance_orchestrator**.

## Vertex AI Setup (Google Agent Platform)

```bash
# Authenticate
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/accounts.email

# Edit finance_advisor/.env:
# GOOGLE_GENAI_USE_VERTEXAI=TRUE
# GOOGLE_CLOUD_PROJECT=your-gcp-project-id
# GOOGLE_CLOUD_LOCATION=us-central1
```

## Deploy to Agent Engine

```bash
# Enable required APIs (first time only)
gcloud services enable aiplatform.googleapis.com cloudbuild.googleapis.com storage.googleapis.com

# Deploy
adk deploy agent_engine \
  --project=your-gcp-project-id \
  --region=us-central1 \
  --display_name="Finance Advisor Agent" \
  finance_advisor
```

## Test the Deployed Agent

```bash
# Run all four test prompts against the live Agent Engine instance
AGENT_ID=your-reasoning-engine-id python3 test_deployed_agent.py
```

Find your `AGENT_ID` in the GCP console: **Vertex AI → Agent Engine** → click your agent → copy the numeric ID from the URL.

## Test Prompts

| Prompt | Routes to |
|---|---|
| "What's the current price of AAPL?" | `market_data_agent` |
| "How is my portfolio doing?" | `portfolio_agent` |
| "What's the latest news on Microsoft?" | `news_agent` |
| "Give me a full summary of my portfolio including recent news on my holdings" | `full_report_pipeline` → `report_agent` |

## Sample Portfolio

Edit [finance_advisor/sub_agents/portfolio/sample_portfolio.json](finance_advisor/sub_agents/portfolio/sample_portfolio.json) to use your own holdings.

## Project Files

| File | Purpose |
|---|---|
| `finance_advisor/agent.py` | Root orchestrator + SequentialAgent pipeline |
| `finance_advisor/sub_agents/*/agent.py` | Individual specialist agents |
| `finance_advisor/sub_agents/*/tools.py` | Python functions exposed as LLM tools |
| `finance_advisor/requirements.txt` | Agent-level deps (used by Agent Engine deployment) |
| `requirements.txt` | Project-level deps for local dev |
| `test_deployed_agent.py` | Script to test a deployed Agent Engine instance |
| `LEARNING_NOTES.md` | Full notes on every issue hit and fixed during this build |

## Key Learnings

See [LEARNING_NOTES.md](LEARNING_NOTES.md) for a full journal of every bug, fix, and insight from building this — including all Agent Engine deployment errors and solutions.
