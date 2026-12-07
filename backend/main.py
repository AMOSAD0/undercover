"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException

from backend.database import prepare, transaction
from backend.models import Claim, ClaimSummary, Customer, Handler, Policy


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
