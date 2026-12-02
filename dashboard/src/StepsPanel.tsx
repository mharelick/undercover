import type { ClaimDetail } from "./api";

export function StepsPanel({
  steps,
}: Readonly<{ steps: ClaimDetail["steps"] }>) {
  return (
    <details className="panel steps">
      <summary>Agent steps ({steps.length})</summary>
      {steps.length === 0 ? (
        <p>No steps yet</p>
      ) : (
        <ol>
          {steps.map((step, index) => (
            // Steps are only ever added to the end, so the position is stable.
            <li key={index}>
              <strong>{step.label}</strong>
              {step.detail && `: ${step.detail}`}
            </li>
          ))}
        </ol>
      )}
    </details>
  );
}
