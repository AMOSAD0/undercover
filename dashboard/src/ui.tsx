import type { ReactNode } from "react";
import type { Status } from "./api";
import { STATUS_LABELS } from "./format";

export function StatusLabel({ status }: Readonly<{ status: Status }>) {
  return (
    <span className="status">
      <span className={`dot ${status}`} aria-hidden="true" />
      {STATUS_LABELS[status]}
    </span>
  );
}

export function Panel(props: Readonly<{ title: string; children: ReactNode }>) {
  return (
    <section className="panel" aria-label={props.title}>
      <h2>{props.title}</h2>
      {props.children}
    </section>
  );
}

export function Notice({ error }: Readonly<{ error: string | null }>) {
  return error ? (
    <p className="notice" role="alert">
      {error}
    </p>
  ) : null;
}
