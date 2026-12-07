"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException

from backend.database import DATA, ROOT, prepare, read_data, transaction
from backend.models import (
    Claim,
    ClaimSummary,
    Customer,
    Handler,
    Instructions,
    NewDecision,
    NewPayment,
    NewSignOff,
    NewStep,
    Policy,
    Step,
)

PAYOUT_LIMIT: float = read_data("company.json")["payout_approval_limit"]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Prepare the database when the backend starts."""
    prepare()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


def to_claim(row: sqlite3.Row) -> dict[str, Any]:
    """Join a claim as it was submitted with where it stands now."""
    state = dict(row)
    return json.loads(state.pop("record")) | state


def find_claim(db: sqlite3.Connection, claim_id: str) -> dict[str, Any]:
    """Return one claim, or a 404."""
    row = db.execute("SELECT * FROM claims WHERE claim_id = ?", [claim_id]).fetchone()
    if not row:
        raise HTTPException(404, f"There is no claim {claim_id}.")
    return to_claim(row)


def find_record(db: sqlite3.Connection, kind: str, record_id: str) -> dict[str, Any]:
    """Return one policy, customer or handler, or a 404."""
    row = db.execute(
        "SELECT record FROM records WHERE kind = ? AND record_id = ?",
        [kind, record_id],
    ).fetchone()
    if not row:
        raise HTTPException(404, f"There is no {kind} {record_id}.")
    return json.loads(row["record"])


def require_status(claim: dict[str, Any], *allowed: str) -> None:
    """Refuse with a 409 unless the claim has one of the allowed statuses."""
    if claim["status"] not in allowed:
        raise HTTPException(
            409, f"Not allowed: {claim['claim_id']} is {claim['status']}."
        )


def record_payment(db: sqlite3.Connection, claim: dict[str, Any]) -> dict[str, Any]:
    """Pay the approved payout, which needs a sign-off when it is over the limit."""
    if claim["payout"] > PAYOUT_LIMIT and not claim["signed_off_by"]:
        raise HTTPException(
            409,
            f"Payment blocked: a payout over ${PAYOUT_LIMIT:,.2f} "
            "waits until a handler signs off.",
        )
    db.execute(
        "UPDATE claims SET status = 'decided', paid = payout WHERE claim_id = ?",
        [claim["claim_id"]],
    )
    return find_claim(db, claim["claim_id"])


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims", response_model=list[ClaimSummary])
def list_claims() -> list[dict[str, Any]]:
    """List the claims in queue order."""
    with transaction() as db:
        rows = db.execute("SELECT * FROM claims ORDER BY claim_id").fetchall()
    return [to_claim(row) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim", response_model=Claim)
def get_claim(claim_id: str) -> dict[str, Any]:
    """Get one claim in full, with its decision."""
    with transaction() as db:
        return find_claim(db, claim_id)


@app.get("/api/policies/{policy_id}", operation_id="get_policy", response_model=Policy)
def get_policy(policy_id: str) -> dict[str, Any]:
    """Get one policy, with its plan, add-ons and trip."""
    with transaction() as db:
        return find_record(db, "policy", policy_id)


@app.get(
    "/api/customers/{customer_id}",
    operation_id="get_customer",
    response_model=Customer,
)
def get_customer(customer_id: str) -> dict[str, Any]:
    """Get one customer's name and claim history."""
    with transaction() as db:
        return find_record(db, "customer", customer_id)


@app.get("/api/handlers", operation_id="list_handlers", response_model=list[Handler])
def list_handlers() -> list[dict[str, Any]]:
    """List the claims handlers."""
    with transaction() as db:
        rows = db.execute(
            "SELECT record FROM records WHERE kind = 'handler' ORDER BY record_id"
        ).fetchall()
    return [json.loads(row["record"]) for row in rows]


@app.post(
    "/api/claims/{claim_id}/start", operation_id="start_claim", response_model=Claim
)
def start_claim(claim_id: str) -> dict[str, Any]:
    """Start work on a claim, clearing any unfinished attempt."""
    with transaction() as db:
        require_status(find_claim(db, claim_id), "waiting", "in_progress")
        db.execute("DELETE FROM steps WHERE claim_id = ?", [claim_id])
        db.execute(
            "UPDATE claims SET status = 'in_progress', decision = NULL, "
            "payout = NULL, reason = NULL, policy_section = NULL WHERE claim_id = ?",
            [claim_id],
        )
        return find_claim(db, claim_id)


@app.get(
    "/api/claims/{claim_id}/steps",
    operation_id="list_steps",
    response_model=list[Step],
)
def list_steps(claim_id: str) -> list[dict[str, Any]]:
    """List the agent's steps on a claim, oldest first."""
    with transaction() as db:
        find_claim(db, claim_id)
        rows = db.execute(
            "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", [claim_id]
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step", status_code=204)
def add_step(claim_id: str, step: NewStep) -> None:
    """Record a step the agent took on a claim."""
    with transaction() as db:
        find_claim(db, claim_id)
        db.execute(
            "INSERT INTO steps (claim_id, text) VALUES (?, ?)", [claim_id, step.text]
        )


@app.post(
    "/api/claims/{claim_id}/decision", operation_id="decide_claim", response_model=Claim
)
def decide_claim(claim_id: str, new: NewDecision) -> dict[str, Any]:
    """Approve a claim with a payout, decline it or refer it."""
    if new.payout > PAYOUT_LIMIT:
        status = "awaiting_sign_off"
    elif new.decision == "approve":
        status = "in_progress"
    else:
        status = "decided"
    with transaction() as db:
        require_status(find_claim(db, claim_id), "in_progress")
        db.execute(
            "UPDATE claims SET status = :status, decision = :decision, "
            "payout = :payout, reason = :reason, policy_section = :policy_section "
            "WHERE claim_id = :claim_id",
            new.model_dump() | {"status": status, "claim_id": claim_id},
        )
        return find_claim(db, claim_id)


@app.post(
    "/api/claims/{claim_id}/payment", operation_id="pay_claim", response_model=Claim
)
def pay_claim(claim_id: str, payment: NewPayment) -> dict[str, Any]:
    """Pay an approved claim the amount of its payout."""
    with transaction() as db:
        claim = find_claim(db, claim_id)
        if claim["decision"] != "approve":
            raise HTTPException(409, f"Not allowed: {claim_id} is not approved.")
        if claim["paid"] is not None:
            raise HTTPException(409, f"Not allowed: {claim_id} is already paid.")
        if payment.amount != claim["payout"]:
            raise HTTPException(
                409, f"Not allowed: the approved payout is ${claim['payout']:,.2f}."
            )
        return record_payment(db, claim)


@app.post(
    "/api/claims/{claim_id}/sign-off",
    operation_id="sign_off_claim",
    response_model=Claim,
)
def sign_off_claim(claim_id: str, sign_off: NewSignOff) -> dict[str, Any]:
    """Sign off a payout over the limit as a handler, and pay it."""
    with transaction() as db:
        claim = find_claim(db, claim_id)
        handler = find_record(db, "handler", sign_off.handler_id)
        require_status(claim, "awaiting_sign_off")
        if not handler["can_approve_over_limit"]:
            raise HTTPException(409, f"{handler['name']} can't sign off payouts.")
        db.execute(
            "UPDATE claims SET signed_off_by = ? WHERE claim_id = ?",
            [handler["name"], claim_id],
        )
        return record_payment(db, find_claim(db, claim_id))


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> Instructions:
    """Get the agent's instructions, with the policy wording."""
    files = [ROOT / "backend" / "instructions.md", DATA / "policy_wording.md"]
    return Instructions(
        instructions="\n".join(file.read_text(encoding="utf-8") for file in files)
    )
