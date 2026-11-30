import { claimHistory } from "./api";
import { date, money, words } from "./format";
import { Loading } from "./Loading";
import { useApi } from "./useApi";

export function HistoryPanel({ customerId }: Readonly<{ customerId: string }>) {
  const path = `/customers/${customerId}/claim-history`;
  const { data, error } = useApi(path, claimHistory);
  if (!data) return <Loading error={error} />;
  return (
    <section className="panel" aria-label="Claim history">
      <h3>Claim history</h3>
      <p>
        {data.name}, customer since {date(data.customer_since)}
      </p>
      {data.previous_claims.length === 0 ? (
        <p>No earlier claims</p>
      ) : (
        <ul>
          {data.previous_claims.map((previous) => (
            <li key={previous.claim_id}>
              <span className="mono">{previous.claim_id}</span>,{" "}
              {date(previous.filed_on)}: {previous.summary}.{" "}
              {words(previous.outcome)}, {money(previous.amount_paid)} paid.
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
