/** Sample API responses and a stand-in for fetch, for the tests. */
import { vi } from "vitest";
import type { ClaimDetail } from "./api";

export const DETAIL: ClaimDetail = {
  claim: {
    claim_id: "CLM-1001",
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    claim_type: "trip_delay",
    submitted_on: "2026-06-24",
    incident_date: "2026-06-18",
    incident_location: "Rome, Italy",
    summary: "Flight home canceled",
    story: "My flight home was canceled.",
    items: [{ description: "Hotel", category: "accommodation", amount: 245 }],
    amount_claimed: 1250,
    documents: [
      { name: "Hotel receipt", type: "receipt", content: "One night." },
    ],
  },
  status: "waiting",
  decision: null,
  paid_amount: null,
  signed_off_by: null,
  steps: [],
};

const POLICY = {
  policy_id: "POL-2001",
  plan: "premium",
  add_ons: [],
  purchased_on: "2026-04-22",
  sold_through: "Meridian Air checkout",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
  status: "active",
};

const HISTORY = {
  name: "Maya Patel",
  customer_since: "2023-04-11",
  previous_claims: [
    {
      claim_id: "CLM-0412",
      filed_on: "2024-08-19",
      summary: "Bag arrived late",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
};

const QUEUE = (
  ["waiting", "in_progress", "awaiting_signoff", "decided"] as const
).map((status, index) => ({
  claim_id: `CLM-100${String(index + 1)}`,
  claim_type: "trip_delay",
  summary: "Flight home canceled",
  amount_claimed: 1250,
  status,
}));

export const RESPONSES: Record<string, unknown> = {
  "/api/agent-status": { state: "connected", message: "" },
  "/api/claims": QUEUE,
  "/api/claims/CLM-1001": DETAIL,
  "/api/policies/POL-2001": POLICY,
  "/api/customers/CUS-3001/claim-history": HISTORY,
  "/api/handlers": [
    { handler_id: "HND-01", name: "Dana Whitfield", role: "Handler" },
  ],
  "/api/instructions": {
    text: "You are the agent.\n\n## How to decide\n\n- approve\n- refer\n",
  },
};

/** Stands in for the change notices, which a test sends or drops. */
export class FakeEventSource {
  static readonly opened: FakeEventSource[] = [];
  onmessage: ((event: MessageEvent<string>) => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;

  constructor(readonly url: string) {
    FakeEventSource.opened.push(this);
  }

  close() {
    this.closed = true;
  }

  static latest() {
    const source = FakeEventSource.opened.at(-1);
    if (!source) throw new Error("Nothing is watching for changes");
    return source;
  }

  static notify() {
    const event = new MessageEvent("message", { data: '{"change": 1}' });
    FakeEventSource.latest().onmessage?.(event);
  }
}

function answer(body: unknown): Response {
  if (body === undefined) return new Response("{}", { status: 404 });
  // A ready response is copied, so that it can be read more than once.
  return body instanceof Response ? body.clone() : Response.json(body);
}

/** Answers fetch from RESPONSES, with any paths replaced. */
export function stubBackend(changes: Record<string, unknown> = {}) {
  const responses = { ...RESPONSES, ...changes };
  vi.stubGlobal("EventSource", FakeEventSource);
  vi.stubGlobal(
    "fetch",
    vi.fn((path: string) => Promise.resolve(answer(responses[path]))),
  );
}
