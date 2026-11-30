import type { Claim } from "./api";
import { date, money, words } from "./format";

export function FiledClaim({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <section className="panel" aria-label="Claim as filed">
        <h3>Claim as filed</h3>
        <dl>
          <dt>Type</dt>
          <dd>{words(claim.claim_type)}</dd>
          <dt>Incident</dt>
          <dd>
            {date(claim.incident_date)}, {claim.incident_location}
          </dd>
          <dt>Filed</dt>
          <dd>{date(claim.submitted_on)}</dd>
          <dt>Claimed</dt>
          <dd className="mono">{money(claim.amount_claimed)}</dd>
        </dl>
        <p>{claim.story}</p>
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>Category</th>
              <th className="number">Amount</th>
            </tr>
          </thead>
          <tbody>
            {claim.items.map((item) => (
              <tr key={item.description}>
                <td>{item.description}</td>
                <td>{words(item.category)}</td>
                <td className="number mono">{money(item.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="panel" aria-label="Documents">
        <h3>Documents</h3>
        {claim.documents.map((document) => (
          <article key={document.name}>
            <h4>{document.name}</h4>
            <p>{document.content}</p>
          </article>
        ))}
      </section>
    </>
  );
}
