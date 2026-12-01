/** A dashboard whose connection to the backend a test can cut and restore. */
import { connect, createServer, type Socket } from "node:net";
import { createServer as createDashboard } from "vite";

const BACKEND_PORT = 8100;
const RELAY_PORT = 8101;
export const RELAYED_DASHBOARD_URL = "http://localhost:5175";

export async function startRelayedDashboard() {
  const open = new Set<Socket>();
  let down = false;

  function cut() {
    down = true;
    for (const socket of open) socket.destroy();
    open.clear();
  }

  const relay = createServer((fromDashboard) => {
    if (down) {
      fromDashboard.destroy();
      return;
    }
    const toBackend = connect(BACKEND_PORT, "127.0.0.1");
    for (const socket of [fromDashboard, toBackend]) {
      open.add(socket);
      // A cut connection reports an error, which is what the test intends.
      socket.on("error", () => socket.destroy());
    }
    fromDashboard.pipe(toBackend).pipe(fromDashboard);
  });
  await new Promise<void>((ready) => {
    relay.listen(RELAY_PORT, "127.0.0.1", ready);
  });

  process.env.BACKEND_URL = `http://127.0.0.1:${String(RELAY_PORT)}`;
  const dashboard = await createDashboard({
    configFile: "dashboard/vite.config.ts",
    root: "dashboard",
    server: { port: 5175, strictPort: true },
  });
  await dashboard.listen();

  return {
    cut,
    restore() {
      down = false;
    },
    async close() {
      cut();
      await dashboard.close();
      relay.close();
    },
  };
}
