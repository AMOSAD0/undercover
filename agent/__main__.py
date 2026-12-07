"""Work the queue with uv run -m agent, or one claim with uv run -m agent CLM-1001."""

import sys
from uuid import uuid4

from agent import main


def get_claim(claim_id: str) -> dict[str, str | float]:
    """Get one claim from the backend."""
    with main.backend() as client:
        return client.get(f"/api/claims/{claim_id}").raise_for_status().json()


def waiting_claims() -> list[str]:
    """List the waiting claims in queue order."""
    with main.backend() as client:
        claims = client.get("/api/claims").raise_for_status().json()
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def work(claim_id: str) -> None:
    """Run the agent on one claim and print where the claim stands."""
    if get_claim(claim_id)["status"] in {"awaiting_sign_off", "decided"}:
        print(f"{claim_id}: the agent has already decided this claim")
        return
    print(f"{claim_id}: working", flush=True)
    main.run(claim_id, str(uuid4()))
    claim = get_claim(claim_id)
    if claim["status"] == "in_progress":
        print(f"{claim_id}: the agent stopped without finishing")
    else:
        print(
            f"{claim_id}: {claim['decision']}, payout ${claim['payout']:,.2f}, "
            f"{str(claim['status']).replace('_', ' ')}"
        )


if __name__ == "__main__":
    for claim_id in sys.argv[1:] or waiting_claims():
        work(claim_id)
