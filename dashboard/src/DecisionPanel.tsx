import type { ClaimDetail } from "./api";
import { money, OUTCOME_LABELS } from "./format";
import { HandlerName } from "./HandlerName";

function paymentText({ status, decision, paid_amount }: ClaimDetail): string {
  if (paid_amount !== null) return `Paid ${money(paid_amount)}`;
  if (status === "awaiting_signoff") return "Held until a handler signs off";
  if (decision?.outcome === "approve") return "Not paid yet";
  return "No payment";
}

export function DecisionPanel({ detail }: Readonly<{ detail: ClaimDetail }>) {
  const { decision, signed_off_by } = detail;
  return (
    <section className="panel" aria-label="Decision">
      <h3>Decision</h3>
      {decision ? (
        <>
          <dl>
            <dt>Outcome</dt>
            <dd>{OUTCOME_LABELS[decision.outcome]}</dd>
            <dt>Payout</dt>
            <dd className="mono">{money(decision.payout)}</dd>
            <dt>Policy section</dt>
            <dd>{decision.policy_section}</dd>
            <dt>Payment</dt>
            <dd>{paymentText(detail)}</dd>
            {signed_off_by && (
              <>
                <dt>Signed off by</dt>
                <dd>
                  <HandlerName handlerId={signed_off_by} />
                </dd>
              </>
            )}
          </dl>
          <p>{decision.explanation}</p>
        </>
      ) : (
        <p>No decision yet</p>
      )}
    </section>
  );
}
