import react from "@vitejs/plugin-react";
import type { ProxyOptions } from "vite";
import { defineConfig } from "vitest/config";

const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

// If the backend dies partway through a response, end the browser's side too,
// so the dashboard notices that its change notices have stopped.
const api: ProxyOptions = {
  target: backendUrl,
  configure: (proxy) => {
    proxy.on("proxyRes", (fromBackend, _request, toBrowser) => {
      fromBackend.on("close", () => {
        if (!fromBackend.complete) toBrowser.destroy();
      });
    });
  },
};

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": api } },
  test: {
    environment: "jsdom",
    coverage: {
      include: ["src/**"],
      exclude: ["src/main.tsx"],
      thresholds: { statements: 80 },
    },
  },
});
