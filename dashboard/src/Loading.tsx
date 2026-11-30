/** What to show until the first response arrives. */
export function Loading({ error }: Readonly<{ error?: string }>) {
  return <p className="panel">{error ?? "Loading"}</p>;
}
