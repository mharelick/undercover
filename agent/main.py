"""The UnderCover Agent."""

import os
from typing import Any

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelCallLimitMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.api import Backend, ClaimRecord
from agent.connection import ConnectionStatus, ModelUnavailable
from agent.tools import ClaimTools

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
MODEL_TIMEOUT_SECONDS = 120
MODEL_CALL_LIMIT = 12


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise ModelUnavailable("No API key")
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(key),
        reasoning_effort=None if name else "low",
        timeout=MODEL_TIMEOUT_SECONDS,
    )


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Work one waiting claim and return the agent's final reply."""
    with backend() as client:
        api = Backend(client)
        try:
            llm = llm or model()
        except ModelUnavailable as error:
            api.set_agent_status("cant_connect", str(error))
            raise
        claim = api.start_claim(claim_id).claim
        try:
            return _work(api, claim, thread_id, llm)
        finally:
            api.release_claim(claim_id)


def _work(api: Backend, claim: ClaimRecord, thread_id: str, llm: BaseChatModel) -> str:
    limit = ModelCallLimitMiddleware(run_limit=MODEL_CALL_LIMIT, exit_behavior="end")
    middleware: list[AgentMiddleware[Any, Any, Any]] = [limit, ConnectionStatus(api)]
    agent = create_agent(
        llm,
        tools=ClaimTools(api, claim).tools(),
        system_prompt=api.get_instructions(),
        middleware=middleware,
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": f"Decide claim {claim.claim_id}"}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].text
