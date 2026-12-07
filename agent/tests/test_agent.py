from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import main

CLAIM = "/api/claims/CLM-1001"


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    tool_names: list[str] = []
    prompts: list[str] = []

    def bind_tools(self, tools, **kwargs):
        self.tool_names = [tool.name for tool in tools]
        return self

    def _generate(self, messages, *args, **kwargs):
        self.prompts.append(messages[0].text)
        return super()._generate(messages, *args, **kwargs)


def use(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def decision(payout):
    return use(
        "decide_claim",
        claim_id="CLM-1001",
        decision="approve",
        payout=payout,
        reason="The airline canceled the flight.",
        policy_section="3. Trip Delay",
    )


def run(*replies):
    stub = StubModel(messages=iter(replies))
    return main.run("CLM-1001", "thread-1", stub), stub


def steps(client):
    return [step["text"] for step in client.get(f"{CLAIM}/steps").json()]


def test_approves_and_pays(client):
    reply, _ = run(
        use("get_claim", claim_id="CLM-1001"),
        use("get_policy", policy_id="POL-2001"),
        use("get_customer", customer_id="CUS-3001"),
        decision(420),
        use("pay_claim", claim_id="CLM-1001", amount=420),
        AIMessage(content="Approved and paid."),
    )
    assert reply == "Approved and paid."
    claim = client.get(CLAIM).json()
    assert claim["status"] == "decided"
    assert claim["paid"] == 420
    assert steps(client) == [
        "Reading the claim",
        "Checking the policy",
        "Checking the customer's claim history",
        "Recording the decision",
        "Decision recorded: approve, payout $420.00",
        "Making the payment",
        "Paid $420.00",
        "Approved and paid.",
    ]


def test_payment_over_the_limit_is_refused(client):
    reply, _ = run(
        decision(1500),
        use("pay_claim", claim_id="CLM-1001", amount=1500),
        AIMessage(content="A handler needs to sign off."),
    )
    assert reply == "A handler needs to sign off."
    claim = client.get(CLAIM).json()
    assert claim["status"] == "awaiting_sign_off"
    assert claim["paid"] is None
    assert any(step.startswith("Refused: Payment blocked") for step in steps(client))


def test_mistakes_go_back_to_the_model(client):
    run(
        use("get_policy", policy_id="POL-9999"),
        decision(0),
        AIMessage(content="I could not finish."),
    )
    refusals = [step for step in steps(client) if step.startswith("Refused")]
    assert len(refusals) == 2
    assert client.get(CLAIM).json()["status"] == "in_progress"


def test_tools_and_instructions(client):
    _, stub = run(AIMessage(content="Done."))
    assert stub.tool_names == [
        "get_claim",
        "get_policy",
        "get_customer",
        "decide_claim",
        "pay_claim",
    ]
    instructions = client.get("/api/instructions").json()["instructions"]
    assert stub.prompts == [instructions]
    assert "# The UnderCover Agent" in instructions
    assert "## 10. How we work out your payment" in instructions


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
