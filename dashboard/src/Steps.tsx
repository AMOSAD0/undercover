import { useApi } from "./api";
import { Notice, Panel } from "./ui";

const time = new Intl.DateTimeFormat("en-US", { timeStyle: "medium" });

export function Steps({ claimId }: Readonly<{ claimId: string }>) {
  const { data: steps, error } = useApi(
    "steps",
    `/api/claims/${claimId}/steps`,
    true,
  );

  return (
    <Panel title="Agent's steps">
      <Notice error={error} />
      {steps?.length === 0 && (
        <p className="quiet">The agent hasn&apos;t started this claim.</p>
      )}
      <ol className="plain steps" aria-live="polite">
        {steps?.map((step) => (
          <li key={step.step_id}>
            <time className="mono quiet" dateTime={step.created_at}>
              {time.format(new Date(step.created_at))}
            </time>
            <p>{step.text}</p>
          </li>
        ))}
      </ol>
    </Panel>
  );
}
