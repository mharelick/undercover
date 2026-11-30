import { agentStatus } from "./api";
import { useApi } from "./useApi";

export function AgentStatusField() {
  const { data, error } = useApi("/agent-status", agentStatus);
  if (!data && !error) return null;
  const connected = !error && data?.connected;
  const reason = error ?? data?.message;
  return (
    <div className="agent">
      <span>Agent status</span>
      <p
        role="status"
        className={connected ? "chip connected" : "chip disconnected"}
      >
        <strong>{connected ? "Connected" : "Can't connect"}</strong>
        {!connected && <span> {reason}</span>}
      </p>
    </div>
  );
}
