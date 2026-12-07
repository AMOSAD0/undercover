import { useCallback, useEffect, useState } from "react";

export type Status =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";

export interface ClaimSummary {
  claim_id: string;
  claim_type: string;
  summary: string;
  submitted_on: string;
  amount_claimed: number;
  status: Status;
  decision: "approve" | "decline" | "refer" | null;
  payout: number | null;
}

export interface Claim extends ClaimSummary {
  policy_id: string;
  customer_id: string;
  incident_date: string;
  incident_location: string;
  story: string;
  items: { description: string; category: string; amount: number }[];
  documents: { name: string; type: string; content: string }[];
  reason: string | null;
  policy_section: string | null;
  signed_off_by: string | null;
  paid: number | null;
}

export interface Policy {
  policy_id: string;
  plan: string;
  add_ons: string[];
  purchased_on: string;
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
  travelers: string[];
  status: string;
}

export interface Customer {
  customer_id: string;
  name: string;
  customer_since: string;
  previous_claims: {
    claim_id: string;
    filed_on: string;
    claim_type: string;
    summary: string;
    outcome: string;
    amount_paid: number;
  }[];
}

export interface Step {
  step_id: number;
  created_at: string;
  text: string;
}

export interface Handler {
  handler_id: string;
  name: string;
  role: string;
}

interface Responses {
  claims: ClaimSummary[];
  claim: Claim;
  policy: Policy;
  customer: Customer;
  steps: Step[];
  handlers: Handler[];
  instructions: { instructions: string };
}

const BACKEND_DOWN = "The backend isn't responding.";
const POLL_MS = 2000;

async function load(path: string): Promise<unknown> {
  const response = await fetch(path);
  if (response.status === 404) throw new Error("We can't find that record.");
  if (!response.ok) throw new Error(BACKEND_DOWN);
  return response.json();
}

/** Loads from the API, again every two seconds if live, and until it succeeds. */
export function useApi<K extends keyof Responses>(
  kind: K,
  path: string,
  live = false,
) {
  const [data, setData] = useState<Responses[K] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;

    async function poll() {
      let failed = false;
      try {
        const result = (await load(path)) as Responses[K];
        if (stopped) return;
        setData(result);
        setError(null);
      } catch (reason) {
        if (stopped) return;
        failed = true;
        setError(
          reason instanceof TypeError
            ? BACKEND_DOWN
            : (reason as Error).message,
        );
      }
      if (live || failed) timer = window.setTimeout(() => void poll(), POLL_MS);
    }

    void poll();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [path, live, version]);

  const refresh = useCallback(() => {
    setVersion((current) => current + 1);
  }, []);

  return { data, error, refresh };
}
