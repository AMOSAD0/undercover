import { useApi, type ClaimSummary, type Status } from "./api";
import { STATUS_LABELS, label, money } from "./format";
import { Notice, StatusLabel } from "./ui";

const STATUSES = Object.keys(STATUS_LABELS) as Status[];

function Row({ claim }: Readonly<{ claim: ClaimSummary }>) {
  return (
    <tr>
      <td>
        <a className="mono" href={`#/claims/${claim.claim_id}`}>
          {claim.claim_id}
        </a>
      </td>
      <td>{claim.summary}</td>
      <td className="wide">{label(claim.claim_type)}</td>
      <td className="wide mono number">{money(claim.amount_claimed)}</td>
      <td>
        <StatusLabel status={claim.status} />
      </td>
      <td>{claim.decision && label(claim.decision)}</td>
      <td className="wide mono number">
        {claim.payout !== null && money(claim.payout)}
      </td>
    </tr>
  );
}

export function Queue() {
  const { data: claims, error } = useApi("claims", "/api/claims", true);

  return (
    <>
      <h1>Claims queue</h1>
      <Notice error={error} />
      {claims && (
        <>
          <dl className="counts">
            {STATUSES.map((status) => (
              <div key={status} className={status}>
                <dt>{STATUS_LABELS[status]}</dt>
                <dd>
                  {claims.filter((claim) => claim.status === status).length}
                </dd>
              </div>
            ))}
          </dl>
          <div className="panel">
            <table className="queue">
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Summary</th>
                  <th className="wide">Type</th>
                  <th className="wide number">Claimed</th>
                  <th>Status</th>
                  <th>Decision</th>
                  <th className="wide number">Payout</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((claim) => (
                  <Row key={claim.claim_id} claim={claim} />
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
