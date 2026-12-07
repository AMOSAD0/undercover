import pytest
from fastapi.testclient import TestClient

from backend.database import reset, transaction
from backend.main import app


def test_queue(client):
    claims = client.get("/api/claims").json()
    assert [claim["claim_id"] for claim in claims] == [
        f"CLM-{number}" for number in range(1001, 1026)
    ]
    assert {claim["status"] for claim in claims} == {"waiting"}


def test_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"].startswith("My flight home from Rome")
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["amount_claimed"] == 420


def test_policy(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    assert policy["trip"]["departs_on"] == "2026-06-10"
    assert policy["trip"]["returns_on"] == "2026-06-18"


def test_customer_has_no_contact_details(client):
    customer = client.get("/api/customers/CUS-3001").json()
    assert set(customer) == {
        "customer_id",
        "name",
        "customer_since",
        "previous_claims",
    }
    assert customer["previous_claims"][0]["claim_id"] == "CLM-0412"


def test_handlers(client):
    names = [handler["name"] for handler in client.get("/api/handlers").json()]
    assert names == ["Dana Whitfield", "Marcus Oyelaran", "Priya Raman"]


@pytest.mark.parametrize(
    "path", ["claims/CLM-9999", "policies/POL-9999", "customers/HND-01"]
)
def test_unknown_id(client, path):
    assert client.get(f"/api/{path}").status_code == 404


def test_restart_keeps_changes_and_reset_clears_them(client):
    with transaction() as db:
        db.execute("UPDATE claims SET status = 'decided' WHERE claim_id = 'CLM-1001'")
    with TestClient(app) as restarted:
        assert restarted.get("/api/claims/CLM-1001").json()["status"] == "decided"
    reset()
    assert client.get("/api/claims/CLM-1001").json()["status"] == "waiting"
