import runpy

import pytest

from agent import main


@pytest.fixture
def worked(client, monkeypatch):
    """Replace the agent with one that declines every claim but CLM-1002."""
    claims = []

    def run(claim_id, thread_id):
        claims.append(claim_id)
        client.post(f"/api/claims/{claim_id}/start")
        if claim_id != "CLM-1002":
            decline(client, claim_id)

    monkeypatch.setattr(main, "run", run)
    return claims


def decline(client, claim_id):
    client.post(
        f"/api/claims/{claim_id}/decision",
        json={
            "decision": "decline",
            "payout": 0,
            "reason": "Not covered.",
            "policy_section": "9. General exclusions",
        },
    )


def command(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["agent", *args])
    runpy.run_module("agent", run_name="__main__")


def test_works_waiting_claims_in_order(client, worked, monkeypatch, capsys):
    client.post("/api/claims/CLM-1003/start")
    command(monkeypatch)
    assert worked == [f"CLM-{number}" for number in range(1001, 1026) if number != 1003]
    output = capsys.readouterr().out
    assert "CLM-1001: decline, payout $0.00, decided" in output
    assert "CLM-1002: the agent stopped without finishing" in output


def test_works_the_claim_named(worked, monkeypatch, capsys):
    command(monkeypatch, "CLM-1004")
    command(monkeypatch, "CLM-1004")
    assert worked == ["CLM-1004"]
    assert "already decided" in capsys.readouterr().out
