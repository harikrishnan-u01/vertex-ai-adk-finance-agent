"""Quick interactive test for the deployed Finance Advisor Agent Engine.

Usage:
    AGENT_ID=<your-reasoning-engine-id> python3 test_deployed_agent.py

Find your AGENT_ID in the GCP console:
    Vertex AI → Agent Engine → click your agent → copy the numeric ID from the URL
"""
import os
import sys
import vertexai
from vertexai import agent_engines

PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "finance-advisor-agent")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
AGENT_ID = os.environ.get("AGENT_ID", "")

TEST_PROMPTS = [
    "What is the current price of AAPL?",
    "How is my portfolio doing?",
    "What is the latest news on Microsoft?",
    "Give me a full summary of my portfolio including recent news on my holdings",
]


def query(agent, session_id: str, message: str) -> str:
    parts = []
    for event in agent.stream_query(
        user_id="test_user",
        session_id=session_id,
        message=message,
    ):
        for part in event.get("content", {}).get("parts", []):
            if "text" in part:
                parts.append(part["text"])
    return "".join(parts)


def main():
    if not AGENT_ID:
        print("Error: set the AGENT_ID environment variable to your Reasoning Engine numeric ID.")
        print("Example: AGENT_ID=1234567890 python3 test_deployed_agent.py")
        sys.exit(1)

    vertexai.init(project=PROJECT, location=LOCATION)
    agent = agent_engines.get(AGENT_ID)
    print(f"Connected to: {agent.display_name}")
    print(f"Resource:     {agent.resource_name}\n")

    session = agent.create_session(user_id="test_user")
    session_id = session["id"]
    print(f"Session: {session_id}\n{'=' * 60}\n")

    for prompt in TEST_PROMPTS:
        print(f"USER:  {prompt}")
        print(f"AGENT: {query(agent, session_id, prompt)}")
        print("-" * 60)


if __name__ == "__main__":
    main()
