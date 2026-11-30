import { policy } from "./api";
import { date, money, words } from "./format";
import { Loading } from "./Loading";
import { useApi } from "./useApi";

export function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data, error } = useApi(`/policies/${policyId}`, policy);
  if (!data) return <Loading error={error} />;
  const addOns = data.add_ons.map(words).join(", ");
  return (
    <section className="panel" aria-label="Policy">
      <h3>
        Policy <span className="mono">{data.policy_id}</span>
      </h3>
      <dl>
        <dt>Plan</dt>
        <dd>{words(data.plan)}</dd>
        <dt>Add-ons</dt>
        <dd>{addOns || "None"}</dd>
        <dt>Status</dt>
        <dd>{words(data.status)}</dd>
        <dt>Bought</dt>
        <dd>
          {date(data.purchased_on)}, {data.sold_through}
        </dd>
        <dt>Trip</dt>
        <dd>
          {data.trip.destination}, {date(data.trip.departs_on)} to{" "}
          {date(data.trip.returns_on)}
        </dd>
        <dt>Trip cost</dt>
        <dd className="mono">{money(data.trip.trip_cost)}</dd>
        <dt>Travelers</dt>
        <dd>{data.travelers.join(", ")}</dd>
      </dl>
    </section>
  );
}
