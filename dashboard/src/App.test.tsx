import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";
import type { Claim, Customer, Policy } from "./api";

const claim: Claim = {
  claim_id: "CLM-1001",
  claim_type: "trip_delay",
  summary: "Flight home canceled",
  submitted_on: "2026-06-24",
  amount_claimed: 1420,
  status: "waiting",
  decision: null,
  payout: null,
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "My flight home was canceled.",
  items: [{ description: "Hotel", category: "accommodation", amount: 1420 }],
  documents: [{ name: "Hotel receipt", type: "receipt", content: "Paid." }],
  reason: null,
  policy_section: null,
  signed_off_by: null,
  paid: null,
};

const approved: Claim = {
  ...claim,
  status: "awaiting_sign_off",
  decision: "approve",
  payout: 1250,
  reason: "The airline confirmed the delay.",
  policy_section: "3. Trip Delay",
};

const policy: Policy = {
  policy_id: "POL-2001",
  plan: "premium",
  add_ons: ["electronics_plus"],
  purchased_on: "2026-04-22",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
  status: "active",
};

const customer: Customer = {
  customer_id: "CUS-3001",
  name: "Maya Patel",
  customer_since: "2023-04-11",
  previous_claims: [
    {
      claim_id: "CLM-0412",
      filed_on: "2024-08-19",
      claim_type: "baggage_delay",
      summary: "Bag arrived late",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
};

let responses: Record<string, unknown>;
const request = vi.fn<typeof fetch>();

beforeEach(() => {
  responses = {
    "/api/claims": [claim, { ...approved, claim_id: "CLM-1002" }],
    "/api/claims/CLM-1001": claim,
    "/api/policies/POL-2001": policy,
    "/api/customers/CUS-3001": customer,
  };
  request.mockReset();
  request.mockImplementation((input) => {
    const path = input as string;
    return Promise.resolve(
      path in responses
        ? Response.json(responses[path])
        : new Response("{}", { status: 404 }),
    );
  });
  vi.stubGlobal("fetch", request);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open(hash: string) {
  window.location.hash = hash;
  render(<App />);
}

it("shows the queue with statuses, decisions and amounts", async () => {
  open("#/");
  const row = await screen.findByRole("row", { name: /CLM-1002/ });
  expect(within(row).getByText("Waiting for sign-off")).toBeDefined();
  expect(within(row).getByText("Approve")).toBeDefined();
  expect(within(row).getByText("$1,250.00")).toBeDefined();
});

it("shows a claim in full", async () => {
  open("#/claims/CLM-1001");
  expect(await screen.findByText(claim.story)).toBeDefined();
  expect(screen.getByText("No decision yet.")).toBeDefined();
  expect(screen.getByText("Hotel receipt")).toBeDefined();
  expect(await screen.findByText("Electronics plus")).toBeDefined();
  expect(await screen.findByText("CLM-0412")).toBeDefined();
});

it("shows the decision and its reasons", async () => {
  responses["/api/claims/CLM-1001"] = approved;
  open("#/claims/CLM-1001");
  expect(await screen.findByText("$1,250.00")).toBeDefined();
  expect(screen.getByText("The airline confirmed the delay.")).toBeDefined();
  expect(screen.getByText("3. Trip Delay")).toBeDefined();
  expect(screen.getByText("Not paid")).toBeDefined();
});

it("says when a claim doesn't exist", async () => {
  open("#/claims/CLM-9999");
  expect(await screen.findByText("We can't find that record.")).toBeDefined();
});

it("says when the backend is down", async () => {
  request.mockRejectedValue(new TypeError("offline"));
  open("#/");
  expect(
    await screen.findByText("The backend isn't responding."),
  ).toBeDefined();
});
