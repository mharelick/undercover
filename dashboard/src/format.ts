import type { AgentState, ClaimStatus, Decision } from "./api";

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

const longDate = new Intl.DateTimeFormat("en-US", {
  dateStyle: "long",
  timeZone: "UTC",
});

export const STATUS_LABELS: Record<ClaimStatus, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  awaiting_signoff: "Waiting for sign-off",
  decided: "Decided",
};

export const AGENT_STATE_LABELS: Record<AgentState, string> = {
  disconnected: "Disconnected",
  connected: "Connected",
  cant_connect: "Can't connect",
};

export const OUTCOME_LABELS: Record<Decision["outcome"], string> = {
  approve: "Approve",
  decline: "Decline",
  refer: "Refer",
};

export function money(amount: number): string {
  return dollars.format(amount);
}

export function date(isoDate: string): string {
  return longDate.format(new Date(isoDate));
}

/** Turns a name such as trip_delay into Trip delay. */
export function words(name: string): string {
  const spaced = name.replaceAll("_", " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}
