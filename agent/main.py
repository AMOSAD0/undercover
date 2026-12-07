"""The UnderCover Agent."""

import os
from collections.abc import Iterator
from typing import Literal

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

load_dotenv(override=True)

BACKEND_URL = "http://127.0.0.1:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
MAX_GRAPH_STEPS = 40
STEPS = {
    "get_claim": "Reading the claim",
    "get_policy": "Checking the policy",
    "get_customer": "Checking the customer's claim history",
    "decide_claim": "Recording the decision",
    "pay_claim": "Making the payment",
}


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def call(method: str, path: str, body: dict[str, object] | None = None) -> str:
    """Call the backend for a tool, returning a refusal as text for the model."""
    with backend() as client:
        response = client.request(method, path, json=body)
    if response.is_client_error:
        return f"Refused: {response.json()['detail']}"
    return response.raise_for_status().text


@tool
def get_claim(claim_id: str) -> str:
    """Read a claim: the customer's story, the items claimed and the documents."""
    return call("GET", f"/api/claims/{claim_id}")


@tool
def get_policy(policy_id: str) -> str:
    """Read a policy: the plan, add-ons, purchase date, trip and travelers."""
    return call("GET", f"/api/policies/{policy_id}")


@tool
def get_customer(customer_id: str) -> str:
    """Read a customer's name and claim history."""
    return call("GET", f"/api/customers/{customer_id}")


@tool
def decide_claim(
    claim_id: str,
    decision: Literal["approve", "decline", "refer"],
    payout: float,
    reason: str,
    policy_section: str,
) -> str:
    """Record the decision on a claim. The payout is 0 unless you approve."""
    body: dict[str, object] = {
        "decision": decision,
        "payout": payout,
        "reason": reason,
        "policy_section": policy_section,
    }
    result = call("POST", f"/api/claims/{claim_id}/decision", body)
    if result.startswith("Refused"):
        return result
    return f"Decision recorded: {decision}, payout ${payout:,.2f}"


@tool
def pay_claim(claim_id: str, amount: float) -> str:
    """Pay an approved claim the amount of its payout."""
    result = call("POST", f"/api/claims/{claim_id}/payment", {"amount": amount})
    return result if result.startswith("Refused") else f"Paid ${amount:,.2f}"


TOOLS = [get_claim, get_policy, get_customer, decide_claim, pay_claim]


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def describe(message: AnyMessage) -> Iterator[str]:
    """Describe a message as steps for the claims handlers."""
    if isinstance(message, AIMessage):
        if message.text:
            yield message.text
        for tool_call in message.tool_calls:
            yield STEPS.get(tool_call["name"], tool_call["name"])
    elif isinstance(message, ToolMessage) and (
        message.name in {"decide_claim", "pay_claim"}
        or message.text.startswith("Refused")
    ):
        yield message.text


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    with backend() as client:
        client.post(f"/api/claims/{claim_id}/start").raise_for_status()
        instructions = client.get("/api/instructions").raise_for_status().json()
        agent = create_agent(
            llm or model(), tools=TOOLS, system_prompt=instructions["instructions"]
        )
        reply = ""
        for update in agent.stream(
            {"messages": [{"role": "user", "content": f"Decide claim {claim_id}."}]},
            config={
                "configurable": {"thread_id": thread_id},
                "recursion_limit": MAX_GRAPH_STEPS,
            },
            stream_mode="updates",
        ):
            for node in update.values():
                for message in node["messages"]:
                    reply = message.text
                    for text in describe(message):
                        client.post(
                            f"/api/claims/{claim_id}/steps", json={"text": text}
                        ).raise_for_status()
    return reply
