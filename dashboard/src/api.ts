/** The backend's API, with every response checked against a schema. */
import { z } from "zod";

export const NOT_RESPONDING = "Backend not responding";
export const UNEXPECTED = "The backend sent something unexpected";

const claimStatus = z.enum([
  "waiting",
  "in_progress",
  "awaiting_signoff",
  "decided",
]);

const claimSummary = z.object({
  claim_id: z.string(),
  claim_type: z.string(),
  summary: z.string(),
  amount_claimed: z.number(),
  status: claimStatus,
});

const claim = claimSummary.omit({ status: true }).extend({
  policy_id: z.string(),
  customer_id: z.string(),
  submitted_on: z.string(),
  incident_date: z.string(),
  incident_location: z.string(),
  story: z.string(),
  items: z.array(
    z.object({
      description: z.string(),
      category: z.string(),
      amount: z.number(),
    }),
  ),
  documents: z.array(
    z.object({ name: z.string(), type: z.string(), content: z.string() }),
  ),
});

const decision = z.object({
  outcome: z.enum(["approve", "decline", "refer"]),
  payout: z.number(),
  explanation: z.string(),
  policy_section: z.number(),
});

export const claimList = z.array(claimSummary);

export const claimDetail = z.object({
  claim,
  status: claimStatus,
  decision: decision.nullable(),
  paid_amount: z.number().nullable(),
  signed_off_by: z.string().nullable(),
  steps: z.array(z.object({ label: z.string(), detail: z.string() })),
});

export const policy = z.object({
  policy_id: z.string(),
  plan: z.string(),
  add_ons: z.array(z.string()),
  purchased_on: z.string(),
  sold_through: z.string(),
  trip: z.object({
    destination: z.string(),
    departs_on: z.string(),
    returns_on: z.string(),
    trip_cost: z.number(),
  }),
  travelers: z.array(z.string()),
  status: z.string(),
});

export const claimHistory = z.object({
  name: z.string(),
  customer_since: z.string(),
  previous_claims: z.array(
    z.object({
      claim_id: z.string(),
      filed_on: z.string(),
      summary: z.string(),
      outcome: z.string(),
      amount_paid: z.number(),
    }),
  ),
});

export const handlerList = z.array(
  z.object({ handler_id: z.string(), name: z.string(), role: z.string() }),
);

const refusal = z.object({ detail: z.string() });
const REFUSAL_CODES = new Set([404, 409, 422]);

export const changeNotice = z.object({ change: z.number() });

export const textDocument = z.object({ text: z.string() });

export const agentStatus = z.object({
  state: z.enum(["disconnected", "connected", "cant_connect"]),
  message: z.string(),
});

export type ClaimStatus = z.infer<typeof claimStatus>;
export type ClaimSummary = z.infer<typeof claimSummary>;
export type ClaimDetail = z.infer<typeof claimDetail>;
export type Claim = ClaimDetail["claim"];
export type Decision = z.infer<typeof decision>;
export type AgentState = z.infer<typeof agentStatus>["state"];

export async function request<Schema extends z.ZodType>(
  path: string,
  schema: Schema,
  init?: RequestInit,
): Promise<z.output<Schema>> {
  const response = await fetch(`/api${path}`, init).catch(() => null);
  if (!response) throw new Error(NOT_RESPONDING);
  const body: unknown = await response.json().catch(() => null);
  if (REFUSAL_CODES.has(response.status)) {
    const refused = refusal.safeParse(body);
    throw new Error(refused.success ? refused.data.detail : UNEXPECTED);
  }
  if (!response.ok) throw new Error(NOT_RESPONDING);
  const parsed = schema.safeParse(body);
  if (!parsed.success) throw new Error(UNEXPECTED);
  return parsed.data;
}

export async function signOff(claimId: string, handlerId: string) {
  await request(`/claims/${claimId}/sign-off`, claimDetail, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ handler_id: handlerId }),
  });
}
