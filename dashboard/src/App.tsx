import { useSyncExternalStore } from "react";
import { ClaimPage } from "./ClaimPage";
import { Queue } from "./Queue";

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => {
    window.removeEventListener("hashchange", onChange);
  };
}

function Page({ hash }: Readonly<{ hash: string }>) {
  const [, page, id] = hash.split("/");
  if (page === "claims" && id) return <ClaimPage key={id} claimId={id} />;
  return <Queue />;
}

export function App() {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);

  return (
    <>
      <header>
        <a className="brand" href="#/">
          UnderCover
        </a>
        <span className="tagline">Travel insurance claims</span>
        <nav>
          <a href="#/">Queue</a>
        </nav>
      </header>
      <main>
        <Page hash={hash} />
      </main>
    </>
  );
}
