import { claimDetail } from "./api";
import { DecisionPanel } from "./DecisionPanel";
import { FiledClaim } from "./FiledClaim";
import { HistoryPanel } from "./HistoryPanel";
import { Loading } from "./Loading";
import { PolicyPanel } from "./PolicyPanel";
import { StatusChip } from "./StatusChip";
import { StepsPanel } from "./StepsPanel";
import { useApi } from "./useApi";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const { data, error } = useApi(`/claims/${claimId}`, claimDetail);
  if (!data) return <Loading error={error} />;
  const { claim } = data;
  return (
    <>
      <section className="panel">
        <h2>
          <span className="mono">{claim.claim_id}</span>{" "}
          <StatusChip status={data.status} />
        </h2>
        <p>{claim.summary}</p>
      </section>
      <div className="columns">
        <div>
          <DecisionPanel detail={data} />
          <StepsPanel steps={data.steps} />
          <PolicyPanel policyId={claim.policy_id} />
          <HistoryPanel customerId={claim.customer_id} />
        </div>
        <div>
          <FiledClaim claim={claim} />
        </div>
      </div>
    </>
  );
}
