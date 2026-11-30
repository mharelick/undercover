import { useState } from "react";
import { handlerList, signOff } from "./api";
import { useApi } from "./useApi";

interface SignOffProps {
  claimId: string;
  awaiting: boolean;
}

/** The sign-off form. A refusal stays on the page after the form has gone. */
export function SignOff({ claimId, awaiting }: Readonly<SignOffProps>) {
  const { data: handlers, error } = useApi("/handlers", handlerList);
  const [handlerId, setHandlerId] = useState("");
  const [sending, setSending] = useState(false);
  const [refused, setRefused] = useState("");

  async function send() {
    setSending(true);
    setRefused("");
    try {
      await signOff(claimId, handlerId);
    } catch (failure) {
      setRefused(failure instanceof Error ? failure.message : String(failure));
    }
    setSending(false);
  }

  if (!awaiting && !refused) return null;
  return (
    <section className="panel" aria-label="Sign-off">
      <h3>Sign-off</h3>
      {awaiting && (
        <div className="sign-off">
          <label>
            Handler{" "}
            <select
              value={handlerId}
              onChange={(event) => {
                setHandlerId(event.target.value);
              }}
            >
              <option value="">Choose a handler</option>
              {handlers?.map((handler) => (
                <option key={handler.handler_id} value={handler.handler_id}>
                  {handler.name}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="primary"
            disabled={!handlerId || sending}
            onClick={() => void send()}
          >
            Sign off and pay
          </button>
        </div>
      )}
      {(refused || error) && (
        <p role="alert" className="chip disconnected">
          {refused || error}
        </p>
      )}
    </section>
  );
}
