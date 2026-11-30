import { useState } from "react";
import { AgentStatusField } from "./AgentStatusField";
import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";

type View = { page: "queue" } | { page: "instructions" } | { claimId: string };

export function App() {
  const [view, setView] = useState<View>({ page: "queue" });
  const page = "page" in view ? view.page : null;
  return (
    <>
      <header className="title">
        <h1>UnderCover</h1>
        <AgentStatusField />
      </header>
      <nav>
        <button
          type="button"
          aria-current={page === "queue" ? "page" : undefined}
          onClick={() => {
            setView({ page: "queue" });
          }}
        >
          Queue
        </button>
        <button
          type="button"
          aria-current={page === "instructions" ? "page" : undefined}
          onClick={() => {
            setView({ page: "instructions" });
          }}
        >
          Instructions
        </button>
      </nav>
      <main>
        {"claimId" in view && <ClaimPage claimId={view.claimId} />}
        {page === "queue" && (
          <Queue
            onOpen={(claimId) => {
              setView({ claimId });
            }}
          />
        )}
        {page === "instructions" && <Instructions />}
      </main>
    </>
  );
}
