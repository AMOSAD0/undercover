import { useState } from "react";
import { useApi, type Claim } from "./api";
import { money } from "./format";
import { Notice, Panel } from "./ui";

interface Props {
  claim: Claim;
  onDone: () => void;
}

export function SignOff({ claim, onDone }: Readonly<Props>) {
  const { data: handlers, error } = useApi("handlers", "/api/handlers");
  const [handlerId, setHandlerId] = useState("");
  const [failed, setFailed] = useState(false);

  async function signOff() {
    const response = await fetch(`/api/claims/${claim.claim_id}/sign-off`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ handler_id: handlerId }),
    });
    setFailed(!response.ok);
    onDone();
  }

  return (
    <Panel title="Sign-off">
      <Notice error={failed ? "The sign-off didn't go through." : error} />
      <p>
        The payout of {money(claim.payout ?? 0)} is on hold until a handler
        signs off.
      </p>
      <div className="sign-off">
        <label>
          Handler{" "}
          <select
            value={handlerId}
            onChange={(event) => {
              setHandlerId(event.target.value);
            }}
          >
            <option value="">Choose your name</option>
            {handlers?.map((handler) => (
              <option key={handler.handler_id} value={handler.handler_id}>
                {handler.name}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          disabled={!handlerId}
          onClick={() => void signOff()}
        >
          Sign off and pay
        </button>
      </div>
    </Panel>
  );
}
