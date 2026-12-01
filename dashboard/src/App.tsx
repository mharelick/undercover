import { AgentStatusField } from "./AgentStatusField";
import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";
import { INSTRUCTIONS_ADDRESS, QUEUE_ADDRESS, useView } from "./route";

export function App() {
  const view = useView();
  return (
    <>
      <header className="title">
        <h1>UnderCover</h1>
        <AgentStatusField />
      </header>
      <nav>
        <a
          href={QUEUE_ADDRESS}
          aria-current={view.page === "queue" ? "page" : undefined}
        >
          Queue
        </a>
        <a
          href={INSTRUCTIONS_ADDRESS}
          aria-current={view.page === "instructions" ? "page" : undefined}
        >
          Instructions
        </a>
      </nav>
      <main>
        {view.page === "claim" && (
          // The key starts a fresh page for each claim.
          <ClaimPage key={view.claimId} claimId={view.claimId} />
        )}
        {view.page === "queue" && <Queue />}
        {view.page === "instructions" && <Instructions />}
      </main>
    </>
  );
}
