# Risks

Ways the pilot could let down the people who use it, which we know about and have chosen not to fix yet. When a risk is solved, the coding agent ticks its box, as it does in [PLAN.md](PLAN.md), and adds a line saying how it was solved. A box is ticked only after the [regression check](PLAN.md#regression-check) succeeds.

## Information may be out of date when the backend stops

- [ ] Solved

**What happens:** if the backend stops while a page is open, the page keeps showing the last information it received. The agent status turns to "Can't connect", "Backend not responding", but nothing on the page itself says the information is old.

**Risk to the user:** a handler could read a claim's state, decision or payment and act on it outside the dashboard, when it has since changed or been reset.

**What limits it**

- The red alert shows in the title row about a second after the backend stops.
- Nothing can be signed off while the backend is stopped, and once it is running it refuses a sign-off on a claim that no longer needs one.
- The page reads again by itself when the backend returns.
- After a reload, the page shows "Backend not responding" in place of the information.

**Decision:** accepted for the pilot on December 1, 2026. The spec does not ask for more, and the pilot runs on one computer with no real payments.

**Possible fix:** keep the information and show a line above the page: "Showing the last information received. It may be out of date."

## A payout can be larger than the amount claimed

- [ ] Solved

**What happens:** the backend accepts an approval whose payout is more than the customer claimed.

**Risk to the user:** if the agent makes this mistake, the claim is overpaid. A payout of $1,000 or less is paid without a handler seeing it first.

**What limits it**

- A payout over $1,000 waits for a handler's sign-off, and the claim page shows both the amount claimed and the payout.
- The agent's instructions tell it to work out the payout as the policy wording describes.
- The pilot makes no real payments.

**Decision:** accepted for the pilot on December 1, 2026, to keep the rules to what the spec asks for.

**Possible fix:** the backend refuses a payout larger than the amount claimed.

## An interrupted agent can leave a wrong status or a stuck claim

- [ ] Solved

**What happens:** if the agent is force-stopped, for example by closing its terminal, or the backend stops during a run, the agent cannot tidy up. The agent status can stay "Connected", and the claim can stay "In progress" with some of its steps.

**Risk to the user:** the dashboard suggests that work is going on when none is.

**What limits it**

- Starting any other waiting claim returns the stuck claim to the queue.
- The status is corrected when a later agent command ends.
- `uv run -m backend.reset` clears both, but deletes every result.
- If no claim is waiting, only a reset clears a stuck claim.

**Decision:** accepted for the pilot on December 1, 2026.

**Possible fix:** each agent command first returns any claim left in progress to the queue.

## The pilot has not been tested on Windows

- [ ] Solved

**What happens:** the pilot was built and tested only on a Mac, although [PROCESS.md](PROCESS.md) says everything must work on Windows.

**Risk to the user:** someone on Windows could find that installing, running or testing the pilot fails.

**What limits it**

- The commands in [STATUS.md](STATUS.md) are written to work on both systems.

**Decision:** accepted for the pilot on December 1, 2026. Say that it was tested on a Mac when sharing it.

**Possible fix:** run the regression check on a Windows computer.
