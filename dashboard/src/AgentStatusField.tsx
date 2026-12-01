import { agentStatus } from "./api";
import { AGENT_STATE_LABELS } from "./format";
import { useApi } from "./useApi";

export function AgentStatusField() {
  const { data, error } = useApi("/agent-status", agentStatus);
  const state = error ? "cant_connect" : data?.state;
  if (!state) return null;
  const reason = error ?? data?.message;
  return (
    <div className="agent">
      <span>Agent status</span>
      <p role="status" className={`chip ${state}`}>
        <strong>{AGENT_STATE_LABELS[state]}</strong>
        {state === "cant_connect" && <span> {reason}</span>}
      </p>
    </div>
  );
}
