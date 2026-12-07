import { useApi, type Claim } from "./api";
import { date, label, money } from "./format";
import { SignOff } from "./SignOff";
import { Steps } from "./Steps";
import { Notice, Panel, StatusLabel } from "./ui";

function DecisionPanel({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <Panel title="Decision">
      {claim.decision ? (
        <>
          <p className="outcome">
            {label(claim.decision)}
            {claim.decision === "approve" && claim.payout !== null && (
              <span className="mono">{money(claim.payout)}</span>
            )}
          </p>
          <p>{claim.reason}</p>
          <dl className="facts">
            <dt>Policy section</dt>
            <dd>{claim.policy_section}</dd>
            {claim.decision === "approve" && (
              <>
                <dt>Payment</dt>
                <dd>
                  {claim.paid === null
                    ? "Not paid"
                    : `Paid ${money(claim.paid)}`}
                </dd>
              </>
            )}
            {claim.signed_off_by && (
              <>
                <dt>Signed off by</dt>
                <dd>{claim.signed_off_by}</dd>
              </>
            )}
          </dl>
        </>
      ) : (
        <p className="quiet">No decision yet.</p>
      )}
    </Panel>
  );
}

function ItemsPanel({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <Panel title="Items claimed">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Category</th>
            <th className="number">Amount</th>
          </tr>
        </thead>
        <tbody>
          {claim.items.map((item) => (
            <tr key={item.description}>
              <td>{item.description}</td>
              <td>{label(item.category)}</td>
              <td className="mono number">{money(item.amount)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <td colSpan={2}>Total</td>
            <td className="mono number">{money(claim.amount_claimed)}</td>
          </tr>
        </tfoot>
      </table>
    </Panel>
  );
}

function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data: policy, error } = useApi("policy", `/api/policies/${policyId}`);
  return (
    <Panel title="Policy">
      <Notice error={error} />
      {policy && (
        <dl className="facts">
          <dt>Policy</dt>
          <dd className="mono">{policy.policy_id}</dd>
          <dt>Status</dt>
          <dd>{label(policy.status)}</dd>
          <dt>Plan</dt>
          <dd>{label(policy.plan)}</dd>
          <dt>Add-ons</dt>
          <dd>{policy.add_ons.map(label).join(", ") || "None"}</dd>
          <dt>Bought</dt>
          <dd>{date(policy.purchased_on)}</dd>
          <dt>Trip</dt>
          <dd>
            {policy.trip.destination}, {date(policy.trip.departs_on)} to{" "}
            {date(policy.trip.returns_on)}
          </dd>
          <dt>Trip cost</dt>
          <dd className="mono">{money(policy.trip.trip_cost)}</dd>
          <dt>Travelers</dt>
          <dd>{policy.travelers.join(", ")}</dd>
        </dl>
      )}
    </Panel>
  );
}

function CustomerPanel({ customerId }: Readonly<{ customerId: string }>) {
  const { data: customer, error } = useApi(
    "customer",
    `/api/customers/${customerId}`,
  );
  return (
    <Panel title="Customer">
      <Notice error={error} />
      {customer && (
        <>
          <p>
            <strong>{customer.name}</strong>, customer since{" "}
            {date(customer.customer_since)}
          </p>
          <h3>Claim history</h3>
          {customer.previous_claims.length === 0 && (
            <p className="quiet">No earlier claims.</p>
          )}
          <ul className="plain">
            {customer.previous_claims.map((claim) => (
              <li key={claim.claim_id}>
                <span className="mono">{claim.claim_id}</span>,{" "}
                {date(claim.filed_on)}
                <br />
                {claim.summary}. {label(claim.outcome)},{" "}
                {money(claim.amount_paid)} paid.
              </li>
            ))}
          </ul>
        </>
      )}
    </Panel>
  );
}

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const {
    data: claim,
    error,
    refresh,
  } = useApi("claim", `/api/claims/${claimId}`, true);

  return (
    <>
      <a href="#/">Back to the queue</a>
      <h1>
        <span className="mono">{claimId}</span>
        {claim && <StatusLabel status={claim.status} />}
      </h1>
      <Notice error={error} />
      {claim && (
        <>
          <p className="lead">{claim.summary}</p>
          <div className="columns">
            <div>
              <DecisionPanel claim={claim} />
              {claim.status === "awaiting_sign_off" && (
                <SignOff claim={claim} onDone={refresh} />
              )}
              <Panel title="Customer's story">
                <p>{claim.story}</p>
                <dl className="facts">
                  <dt>Type</dt>
                  <dd>{label(claim.claim_type)}</dd>
                  <dt>Incident</dt>
                  <dd>
                    {date(claim.incident_date)}, {claim.incident_location}
                  </dd>
                  <dt>Submitted</dt>
                  <dd>{date(claim.submitted_on)}</dd>
                </dl>
              </Panel>
              <ItemsPanel claim={claim} />
              <Panel title="Documents">
                {claim.documents.length === 0 && (
                  <p className="quiet">No documents.</p>
                )}
                {claim.documents.map((document) => (
                  <article key={document.name}>
                    <h3>{document.name}</h3>
                    <p>{document.content}</p>
                  </article>
                ))}
              </Panel>
            </div>
            <div>
              <Steps claimId={claimId} />
              <PolicyPanel policyId={claim.policy_id} />
              <CustomerPanel customerId={claim.customer_id} />
            </div>
          </div>
        </>
      )}
    </>
  );
}
