import type { ClaimStatus, ClaimSummary } from "./api";
import { STATUS_LABELS } from "./format";

const STATES: ClaimStatus[] = [
  "waiting",
  "in_progress",
  "awaiting_signoff",
  "decided",
];

export function StatusCounts({ claims }: Readonly<{ claims: ClaimSummary[] }>) {
  return (
    <ul className="tiles" aria-label="Claims by state">
      {STATES.map((status) => {
        const count = claims.filter((claim) => claim.status === status).length;
        return (
          <li key={status} className={`tile ${status}`}>
            <span className="tile-count mono">{count}</span>
            <span>{STATUS_LABELS[status]}</span>
          </li>
        );
      })}
    </ul>
  );
}
