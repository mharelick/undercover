import type { ClaimDetail } from "./api";

export function StepsPanel({
  steps,
}: Readonly<{ steps: ClaimDetail["steps"] }>) {
  return (
    <section className="panel" aria-label="Agent steps">
      <h3>Agent steps</h3>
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
    </section>
  );
}
