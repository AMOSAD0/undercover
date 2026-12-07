import { useApi } from "./api";
import { Notice } from "./ui";

export function Instructions() {
  const { data, error } = useApi("instructions", "/api/instructions");

  return (
    <>
      <h1>Agent&apos;s instructions</h1>
      <p className="lead">
        What the UnderCover Agent is told before each claim, with the policy
        wording. Read only.
      </p>
      <Notice error={error} />
      {data && <pre className="panel">{data.instructions}</pre>}
    </>
  );
}
