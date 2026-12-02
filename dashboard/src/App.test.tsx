import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NOT_RESPONDING, UNEXPECTED } from "./api";
import { App } from "./App";
import { DETAIL, FakeEventSource, stubBackend } from "./fixtures";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
  FakeEventSource.opened.length = 0;
  window.location.hash = "";
});

async function openClaim(changes: Record<string, unknown> = {}) {
  stubBackend(changes);
  render(<App />);
  fireEvent.click(await screen.findByRole("link", { name: "CLM-1001" }));
}

describe("agent status", () => {
  it("says Connected", async () => {
    stubBackend();
    render(<App />);
    const status = await screen.findByRole("status");
    expect(status.textContent).toBe("Connected");
  });

  it("says Disconnected, with no reason", async () => {
    const idle = { state: "disconnected", message: "" };
    stubBackend({ "/api/agent-status": idle });
    render(<App />);
    const status = await screen.findByRole("status");
    expect(status.textContent).toBe("Disconnected");
    expect(status.className).toBe("chip disconnected");
  });

  it("says why it can't connect", async () => {
    const down = { state: "cant_connect", message: "No credit left" };
    stubBackend({ "/api/agent-status": down });
    render(<App />);
    const status = await screen.findByRole("status");
    expect(status.textContent).toBe("Can't connect No credit left");
    expect(status.className).toBe("chip cant_connect");
  });

  it("says when the backend is not responding", async () => {
    vi.stubGlobal("EventSource", FakeEventSource);
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    render(<App />);
    const status = await screen.findByRole("status");
    expect(status.textContent).toBe(`Can't connect ${NOT_RESPONDING}`);
  });

  it("changes on a notice", async () => {
    stubBackend();
    render(<App />);
    await screen.findByText("Connected");
    stubBackend({
      "/api/agent-status": {
        state: "cant_connect",
        message: "Network error",
      },
    });
    act(() => {
      FakeEventSource.notify();
    });
    expect(await screen.findByText("Network error")).toBeDefined();
  });
});

async function pass(milliseconds: number) {
  await act(() => vi.advanceTimersByTimeAsync(milliseconds));
}

describe("changes", () => {
  it("reads again on a notice and not on a timer", async () => {
    vi.useFakeTimers();
    stubBackend();
    render(<App />);
    await pass(0);
    const reads = vi.mocked(fetch).mock.calls.length;
    await pass(10_000);
    expect(fetch).toHaveBeenCalledTimes(reads);
    act(() => {
      FakeEventSource.notify();
    });
    await pass(0);
    expect(fetch).toHaveBeenCalledTimes(reads * 2);
    expect(FakeEventSource.opened).toHaveLength(1);
  });

  it("reads again and reconnects when the connection drops", async () => {
    vi.useFakeTimers();
    stubBackend();
    render(<App />);
    await pass(0);
    const first = FakeEventSource.latest();
    vi.mocked(fetch).mockRejectedValue(new Error("offline"));
    act(() => first.onerror?.());
    await pass(0);
    expect(screen.getByRole("status").textContent).toContain(NOT_RESPONDING);
    expect(first.closed).toBe(true);
    stubBackend();
    await pass(2000);
    expect(FakeEventSource.opened).toHaveLength(2);
    expect(screen.getByRole("status").textContent).toBe("Connected");
  });

  it("stops watching when the page closes", async () => {
    stubBackend();
    const page = render(<App />);
    await screen.findByText("Connected");
    page.unmount();
    expect(FakeEventSource.latest().closed).toBe(true);
  });
});

function claimSummary(claimId: string, status: string) {
  return {
    claim_id: claimId,
    claim_type: "trip_delay",
    summary: "Flight home canceled",
    amount_claimed: 1250,
    status,
  };
}

function tileFor(label: string) {
  const tiles = screen.getByRole("list", { name: "Claims by state" });
  const tile = within(tiles).getByText(label, { exact: true }).closest("li");
  if (!tile) throw new Error(`No tile for ${label}`);
  return tile;
}

describe("queue", () => {
  it("shows every state with a label", async () => {
    stubBackend();
    render(<App />);
    await screen.findByText("Claims queue");
    for (const label of [
      "Waiting",
      "In progress",
      "Waiting for sign-off",
      "Decided",
    ]) {
      expect(within(tileFor(label)).getByText(label)).toBeDefined();
    }
    expect(screen.getAllByText("$1,250.00")).toHaveLength(4);
  });

  it("counts the claims in each state", async () => {
    stubBackend({
      "/api/claims": [
        claimSummary("CLM-1001", "waiting"),
        claimSummary("CLM-1002", "waiting"),
        claimSummary("CLM-1003", "decided"),
      ],
    });
    render(<App />);
    await screen.findByText("Claims queue");
    expect(within(tileFor("Waiting")).getByText("2")).toBeDefined();
    expect(within(tileFor("In progress")).getByText("0")).toBeDefined();
    expect(
      within(tileFor("Waiting for sign-off")).getByText("0"),
    ).toBeDefined();
    expect(within(tileFor("Decided")).getByText("1")).toBeDefined();
  });

  it("rejects a response that fails its schema", async () => {
    stubBackend({ "/api/claims": [{ claim_id: 7 }] });
    render(<App />);
    expect(await screen.findByText(UNEXPECTED)).toBeDefined();
  });
});

describe("claim page", () => {
  it("closes the steps box by default and shows the step count", async () => {
    const detail = {
      ...DETAIL,
      steps: [{ label: "Read the claim", detail: "" }],
    };
    await openClaim({ "/api/claims/CLM-1001": detail });
    const summary = await screen.findByText("Agent steps (1)");
    expect(summary.closest("details")?.open).toBe(false);
  });

  it("shows the claim, policy and history", async () => {
    await openClaim();
    expect(await screen.findByText("No decision yet")).toBeDefined();
    expect(screen.getByText("No steps yet")).toBeDefined();
    expect(screen.getByText("My flight home was canceled.")).toBeDefined();
    expect(
      await screen.findByText("Meridian Air checkout", { exact: false }),
    ).toBeDefined();
    expect(
      await screen.findByText("Bag arrived late", { exact: false }),
    ).toBeDefined();
  });

  it.each([
    ["decided", "approve", 370, 370, "Paid $370.00"],
    [
      "awaiting_signoff",
      "approve",
      1250,
      null,
      "Held until a handler signs off",
    ],
    ["in_progress", "approve", 370, null, "Not paid yet"],
    ["decided", "refer", 0, null, "No payment"],
  ])(
    "shows the payment on a %s claim with outcome %s",
    async (status, outcome, payout, paid, text) => {
      const decision = {
        outcome,
        payout,
        explanation: "The wording covers this.",
        policy_section: 3,
      };
      const detail = {
        ...DETAIL,
        status,
        decision,
        paid_amount: paid,
        steps: [{ label: "Read the claim", detail: "" }],
      };
      await openClaim({ "/api/claims/CLM-1001": detail });
      expect(await screen.findByText(text)).toBeDefined();
      expect(screen.getByText("The wording covers this.")).toBeDefined();
      expect(screen.getByText("Read the claim")).toBeDefined();
    },
  );
});

describe("instructions", () => {
  it("shows them read only", async () => {
    stubBackend();
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Instructions" }));
    expect(await screen.findByText("How to decide")).toBeDefined();
    expect(screen.getByText("refer")).toBeDefined();
    expect(screen.queryByRole("textbox")).toBeNull();
    fireEvent.click(screen.getByRole("link", { name: "Queue" }));
    expect(await screen.findByText("Claims queue")).toBeDefined();
  });
});

describe("sign-off", () => {
  const awaiting = {
    ...DETAIL,
    status: "awaiting_signoff",
    decision: {
      outcome: "approve",
      payout: 1250,
      explanation: "The wording covers this.",
      policy_section: 3,
    },
  };
  const path = "/api/claims/CLM-1001/sign-off";

  async function chooseAndSign() {
    const button = await screen.findByRole("button", {
      name: "Sign off and pay",
    });
    expect(button.hasAttribute("disabled")).toBe(true);
    await screen.findByRole("option", { name: "Dana Whitfield" });
    fireEvent.change(screen.getByRole("combobox"), {
      target: { value: "HND-01" },
    });
    fireEvent.click(button);
  }

  it("sends the chosen handler", async () => {
    await openClaim({ "/api/claims/CLM-1001": awaiting, [path]: awaiting });
    await chooseAndSign();
    expect(fetch).toHaveBeenCalledWith(
      path,
      expect.objectContaining({ body: '{"handler_id":"HND-01"}' }),
    );
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("shows why a sign-off was refused", async () => {
    await openClaim({ "/api/claims/CLM-1001": awaiting });
    const answer = vi.mocked(fetch).getMockImplementation();
    vi.mocked(fetch).mockImplementation((input, init) =>
      input === path
        ? Promise.resolve(
            Response.json({ detail: "Not waiting" }, { status: 409 }),
          )
        : (answer?.(input, init) ?? Promise.reject(new Error("no stub"))),
    );
    await chooseAndSign();
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("Not waiting");
  });

  it("names the handler who signed off", async () => {
    const signed = {
      ...awaiting,
      status: "decided",
      paid_amount: 1250,
      signed_off_by: "HND-01",
    };
    await openClaim({ "/api/claims/CLM-1001": signed });
    expect(await screen.findByText("Dana Whitfield")).toBeDefined();
    expect(screen.queryByRole("combobox")).toBeNull();
  });
});

describe("addresses", () => {
  it.each([
    ["", "Claims queue"],
    ["#/", "Claims queue"],
    ["#/instructions", "Agent instructions"],
    ["#/claims/CLM-1001", "Claim as filed"],
    ["#/nothing", "Claims queue"],
    ["#/claims/", "Claims queue"],
  ])("opens the view for %s", async (address, heading) => {
    window.location.hash = address;
    stubBackend();
    render(<App />);
    expect(await screen.findByText(heading)).toBeDefined();
  });

  it("follows the address as it changes", async () => {
    stubBackend();
    render(<App />);
    await screen.findByText("Claims queue");
    act(() => {
      window.location.hash = "#/claims/CLM-1001";
    });
    expect(await screen.findByText("Claim as filed")).toBeDefined();
    const link = screen.getByRole("link", { name: "Queue" });
    expect(link.getAttribute("href")).toBe("#/");
  });

  it("shows why an unknown claim cannot be opened", async () => {
    window.location.hash = "#/claims/CLM-9999";
    stubBackend({
      "/api/claims/CLM-9999": new Response('{"detail":"No claim CLM-9999"}', {
        status: 404,
      }),
    });
    render(<App />);
    expect(await screen.findByText("No claim CLM-9999")).toBeDefined();
  });
});
