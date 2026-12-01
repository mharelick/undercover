/** One connection on which the backend says that its data has changed. */
import { changeNotice } from "./api";

export const RETRY_MILLISECONDS = 2000;

type Listener = () => void;

const listeners = new Set<Listener>();
let source: EventSource | undefined;
let retry: number | undefined;

function tellListeners() {
  for (const listener of listeners) listener();
}

function connect() {
  source = new EventSource("/api/changes");
  source.onmessage = (event: MessageEvent<string>) => {
    changeNotice.parse(JSON.parse(event.data));
    tellListeners();
  };
  source.onerror = () => {
    source?.close();
    // Reading again now shows that the backend is not responding.
    tellListeners();
    retry = window.setTimeout(connect, RETRY_MILLISECONDS);
  };
}

function disconnect() {
  source?.close();
  source = undefined;
  window.clearTimeout(retry);
}

/** Calls the listener after each change. Returns a function that stops it. */
export function onChange(listener: Listener): () => void {
  listeners.add(listener);
  if (!source) connect();
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) disconnect();
  };
}
