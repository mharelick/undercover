import { textDocument } from "./api";
import { Loading } from "./Loading";
import { useApi } from "./useApi";

/** Shows one block of the instructions: a heading, a list or a paragraph. */
function Block({ text }: Readonly<{ text: string }>) {
  if (text.startsWith("## ")) return <h3>{text.slice(3)}</h3>;
  if (text.startsWith("- ")) {
    return (
      <ul>
        {text.split("\n").map((line) => (
          <li key={line}>{line.slice(2)}</li>
        ))}
      </ul>
    );
  }
  return <p>{text}</p>;
}

export function Instructions() {
  const { data, error } = useApi("/instructions", textDocument);
  if (!data) return <Loading error={error} />;
  return (
    <section className="panel reading">
      <h2>Agent instructions</h2>
      {data.text
        .trim()
        .split("\n\n")
        .map((block) => (
          <Block key={block} text={block} />
        ))}
    </section>
  );
}
