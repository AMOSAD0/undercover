import json

import pytest

from backend.database import transaction

CLAIM = "/api/claims/CLM-1001"


def decide(client, decision, payout):
    return client.post(
        f"{CLAIM}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "reason": "The airline confirmed the delay.",
            "policy_section": "3. Trip Delay",
        },
    )


def pay(client, amount):
    return client.post(f"{CLAIM}/payment", json={"amount": amount})


def sign_off(client, handler_id="HND-01"):
    return client.post(f"{CLAIM}/sign-off", json={"handler_id": handler_id})


@pytest.fixture
def started(client):
    assert client.post(f"{CLAIM}/start").json()["status"] == "in_progress"
    return client


@pytest.mark.parametrize("payout", [370, 1000])
def test_payout_within_the_limit(started, payout):
    claim = decide(started, "approve", payout).json()
    assert claim["status"] == "in_progress"
    assert claim["paid"] is None
    claim = pay(started, payout).json()
    assert claim["status"] == "decided"
    assert claim["paid"] == payout
    assert claim["signed_off_by"] is None


def test_payout_over_the_limit_waits_for_sign_off(started):
    assert decide(started, "approve", 1000.01).json()["status"] == "awaiting_sign_off"
    blocked = pay(started, 1000.01)
    assert blocked.status_code == 409
    assert "until a handler signs off" in blocked.json()["detail"]
    assert started.get(CLAIM).json()["paid"] is None

    claim = sign_off(started).json()
    assert claim["status"] == "decided"
    assert claim["paid"] == 1000.01
    assert claim["signed_off_by"] == "Dana Whitfield"
    assert pay(started, 1000.01).status_code == 409


def test_sign_off_refused(started):
    assert sign_off(started).status_code == 409
    decide(started, "approve", 1500)
    assert sign_off(started, "HND-99").status_code == 404
    with transaction() as db:
        handler = {"name": "Priya Raman", "can_approve_over_limit": False}
        db.execute(
            "UPDATE records SET record = ? WHERE record_id = 'HND-03'",
            [json.dumps(handler)],
        )
    assert sign_off(started, "HND-03").status_code == 409
    assert started.get(CLAIM).json()["paid"] is None


def test_payment_must_match_and_happens_once(started):
    decide(started, "approve", 370)
    assert pay(started, 371).status_code == 409
    assert pay(started, 370).status_code == 200
    assert pay(started, 370).status_code == 409


def test_undecided_claim_is_not_paid(started):
    assert pay(started, 370).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_declined_and_referred_claims_are_decided_and_not_paid(started, decision):
    assert decide(started, decision, 0).json()["status"] == "decided"
    assert pay(started, 0).status_code == 409


def test_decision_needs_a_started_claim(client):
    assert decide(client, "decline", 0).status_code == 409
    client.post(f"{CLAIM}/start")
    decide(client, "decline", 0)
    assert decide(client, "approve", 370).status_code == 409


@pytest.mark.parametrize(
    ("decision", "payout"),
    [("approve", 0), ("approve", -5), ("decline", 100), ("refer", 100)],
)
def test_payout_must_fit_the_decision(started, decision, payout):
    assert decide(started, decision, payout).status_code == 422


def test_restart_clears_an_unfinished_attempt(started):
    started.post(f"{CLAIM}/steps", json={"text": "Read the claim"})
    decide(started, "approve", 370)
    steps = started.get(f"{CLAIM}/steps").json()
    assert [step["text"] for step in steps] == ["Read the claim"]

    claim = started.post(f"{CLAIM}/start").json()
    assert claim["status"] == "in_progress"
    assert claim["decision"] is None
    assert claim["payout"] is None
    assert started.get(f"{CLAIM}/steps").json() == []


@pytest.mark.parametrize(("decision", "payout"), [("approve", 1500), ("decline", 0)])
def test_finished_claim_is_not_restarted(started, decision, payout):
    decide(started, decision, payout)
    assert started.post(f"{CLAIM}/start").status_code == 409


def test_every_operation_is_described_with_no_optional_inputs(client):
    schema = client.get("/openapi.json").json()
    for path in schema["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert operation["description"]
            assert all(item["required"] for item in operation.get("parameters", []))
            if "requestBody" in operation:
                assert operation["requestBody"]["required"]
    for name, model in schema["components"]["schemas"].items():
        if name.startswith("New"):
            assert set(model["required"]) == set(model["properties"])
