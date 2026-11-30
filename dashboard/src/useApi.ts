import { useEffect, useState } from "react";
import type { z } from "zod";
import { request } from "./api";

export const REFRESH_MILLISECONDS = 2000;

interface Result<Data> {
  path: string;
  data?: Data;
  error?: string;
}

/** Reads a path now and every 2 seconds. The schema must not change. */
export function useApi<Schema extends z.ZodType>(path: string, schema: Schema) {
  const [result, setResult] = useState<Result<z.output<Schema>>>({ path });

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;

    async function refresh() {
      try {
        const data = await request(path, schema);
        if (!stopped) setResult({ path, data });
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        if (!stopped) {
          setResult((last) => ({ ...last, path, error: message }));
        }
      }
      if (!stopped) {
        timer = window.setTimeout(() => void refresh(), REFRESH_MILLISECONDS);
      }
    }

    void refresh();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [path, schema]);

  return result.path === path ? result : { path };
}
