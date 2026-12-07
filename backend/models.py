"""What the API takes and returns."""

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, Field, model_validator

Status = Literal["waiting", "in_progress", "awaiting_sign_off", "decided"]
Decision = Literal["approve", "decline", "refer"]
Money = Annotated[
    float,
    Field(ge=0, allow_inf_nan=False),
    AfterValidator(lambda amount: round(amount, 2)),
]
Text = Annotated[str, Field(min_length=1)]


class Item(BaseModel):
    description: str
    category: str
    amount: float


class Document(BaseModel):
    name: str
    type: str
    content: str


class ClaimSummary(BaseModel):
    claim_id: str
    claim_type: str
    summary: str
    submitted_on: str
    amount_claimed: float
    status: Status
    decision: Decision | None
    payout: float | None


class Claim(ClaimSummary):
    policy_id: str
    customer_id: str
    incident_date: str
    incident_location: str
    story: str
    items: list[Item]
    documents: list[Document]
    reason: str | None
    policy_section: str | None
    signed_off_by: str | None
    paid: float | None


class Trip(BaseModel):
    destination: str
    departs_on: str
    returns_on: str
    trip_cost: float


class Policy(BaseModel):
    policy_id: str
    customer_id: str
    plan: str
    add_ons: list[str]
    purchased_on: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    claim_id: str
    filed_on: str
    incident_date: str
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class Customer(BaseModel):
    """A customer without their contact details or date of birth."""

    customer_id: str
    name: str
    customer_since: str
    previous_claims: list[PreviousClaim]


class Handler(BaseModel):
    handler_id: str
    name: str
    role: str


class Step(BaseModel):
    step_id: int
    created_at: str
    text: str


class NewStep(BaseModel):
    text: Text


class NewDecision(BaseModel):
    decision: Decision
    payout: Money
    reason: Text
    policy_section: Text

    @model_validator(mode="after")
    def check_payout(self) -> Self:
        """Only an approved claim has a payout."""
        if (self.decision == "approve") != (self.payout > 0):
            raise ValueError(
                "An approved claim needs a payout above 0. "
                "A declined or referred claim needs a payout of 0."
            )
        return self


class NewPayment(BaseModel):
    amount: Money


class NewSignOff(BaseModel):
    handler_id: str


class Instructions(BaseModel):
    instructions: str
