/** Which view the page's address asks for. */
import { useSyncExternalStore } from "react";

export type View =
  | { page: "queue" }
  | { page: "instructions" }
  | { page: "claim"; claimId: string };

export const QUEUE_ADDRESS = "#/";
export const INSTRUCTIONS_ADDRESS = "#/instructions";
const CLAIM_ADDRESS = /^#\/claims\/([\w-]+)$/;

export function claimAddress(claimId: string): string {
  return `#/claims/${claimId}`;
}

/** An address that matches no view shows the queue. */
export function viewAt(address: string): View {
  if (address === INSTRUCTIONS_ADDRESS) return { page: "instructions" };
  const claimId = CLAIM_ADDRESS.exec(address)?.[1];
  return claimId ? { page: "claim", claimId } : { page: "queue" };
}

function watchAddress(changed: () => void) {
  window.addEventListener("hashchange", changed);
  return () => {
    window.removeEventListener("hashchange", changed);
  };
}

export function useView(): View {
  const address = useSyncExternalStore(
    watchAddress,
    () => window.location.hash,
  );
  return viewAt(address);
}
