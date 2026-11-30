import { claimList } from "./api";
import { money, words } from "./format";
import { Loading } from "./Loading";
import { StatusChip } from "./StatusChip";
import { useApi } from "./useApi";

export function Queue({
  onOpen,
}: Readonly<{ onOpen: (claimId: string) => void }>) {
  const { data, error } = useApi("/claims", claimList);
  if (!data) return <Loading error={error} />;
  return (
    <section className="panel">
      <h2>Claims queue</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Claim</th>
              <th>Type</th>
              <th>Summary</th>
              <th className="number">Claimed</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {data.map((claim) => (
              <tr key={claim.claim_id}>
                <td>
                  <button
                    type="button"
                    className="link mono"
                    onClick={() => {
                      onOpen(claim.claim_id);
                    }}
                  >
                    {claim.claim_id}
                  </button>
                </td>
                <td>{words(claim.claim_type)}</td>
                <td>{claim.summary}</td>
                <td className="number mono">{money(claim.amount_claimed)}</td>
                <td>
                  <StatusChip status={claim.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
