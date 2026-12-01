import { useEffect, useState } from "react";
import type { z } from "zod";
import { request } from "./api";
import { onChange, RETRY_MILLISECONDS } from "./changes";

interface Result<Data> {
  path: string;
  data?: Data;
  error?: string;
}

/** Reads a path now and after each change. The schema must not change. */
export function useApi<Schema extends z.ZodType>(path: string, schema: Schema) {
  const [result, setResult] = useState<Result<z.output<Schema>>>({ path });

  useEffect(() => {
    let stopped = false;
    let retry: number | undefined;
    let asked = 0;
    let answered = 0;

    // An older answer that arrives late is dropped.
    function isNews(question: number) {
      if (stopped || question < answered) return false;
      answered = question;
      window.clearTimeout(retry);
      return true;
    }

    async function refresh() {
      const question = ++asked;
      try {
        const data = await request(path, schema);
        if (isNews(question)) setResult({ path, data });
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        if (isNews(question)) {
          setResult((last) => ({ ...last, path, error: message }));
          retry = window.setTimeout(() => void refresh(), RETRY_MILLISECONDS);
        }
      }
    }

    void refresh();
    const stopWatching = onChange(() => void refresh());
    return () => {
      stopped = true;
      window.clearTimeout(retry);
      stopWatching();
    };
  }, [path, schema]);

  return result.path === path ? result : { path };
}
