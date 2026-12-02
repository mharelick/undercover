# Plan: the claims pilot

Builds [SPEC.md](SPEC.md) on the skeleton: a backend that holds the claims and enforces the rules, an agent that works the queue from the command line, and a dashboard for the handlers.

## How it fits together

```
dashboard  --HTTP-->  backend  <--HTTP--  agent  -->  model (OpenRouter)
                         |
                       SQLite  <-- data/ (never data/evals/)
```

- The backend owns every claim's state and every rule. The agent and the dashboard only ask it to act.
- The agent reaches claims and its instructions only through the API.
- The backend tells the dashboard when something changes, and the dashboard reads it again at once. Phase 8 replaces reading every 2 seconds.

## Design

### Claim states

| State | Meaning | Moves to |
|---|---|---|
| `waiting` | In the queue | `in_progress` when the agent starts it |
| `in_progress` | The agent is working | see below |
| `awaiting_signoff` | Approved over $1,000, not paid | `decided` when a handler signs off |
| `decided` | Finished | nothing |

A claim leaves `in_progress` in one of these ways:

| Outcome | Next state | When |
|---|---|---|
| Decline or refer | `decided` | The decision is recorded |
| Approve, over $1,000 | `awaiting_signoff` | The decision is recorded |
| Approve, $1,000 or less | `decided` | The payment is made |
| Anything unfinished | `waiting` | The claim is released, and its steps and decision are removed |

The agent releases an unfinished claim when its run ends for any reason, including an error or Ctrl+C. If the process is killed outright, the next claim the agent starts releases the stranded one. This assumes one agent runs at a time, which is true for the pilot.

### Rules the backend enforces

- An approval has a payout above $0. A decline or referral has a payout of $0.
- A payment must match the approved payout and happens once.
- A payout over the limit in `data/company.json` cannot be paid until a handler signs off. The payment operation refuses it, whoever calls it.
- Signing off records the handler and pays the approved payout. The agent has no tool for signing off.
- A refused request returns status 409 with a plain reason.

Without sign-in, anyone who can reach the backend can sign off. The spec accepts that for the pilot. The backend listens only on this computer.

### API

All paths start with `/api`. Each operation has an `operation_id`, a one-line docstring and no optional inputs.

The documents define only two of these: `health`, which the skeleton has, and the payment operation, which the tech stack describes. The plan derives the rest from the quoted requirement. All names and paths other than `health` are the plan's own.

| Operation | Method and path | Used by | Source |
|---|---|---|---|
| `health` | GET `/health` | tests | Defined. [STATUS.md](STATUS.md): "`backend/`: one route, `GET /api/health`" |
| `list_claims` | GET `/claims` | agent, dashboard | Derived. [SPEC.md](SPEC.md), What the team needs to see: "The queue, with where each claim stands" |
| `get_claim` | GET `/claims/{claim_id}` | agent, dashboard | Derived. [SPEC.md](SPEC.md), What the team needs to see: "Each claim in full, with the agent's decision and its reasons." |
| `get_policy` | GET `/policies/{policy_id}` | agent, dashboard | Derived. [SPEC.md](SPEC.md), The pilot: "read the claim, the customer's policy and claim history, and the policy wording" |
| `get_claim_history` | GET `/customers/{customer_id}/claim-history` | agent, dashboard | Derived. [SPEC.md](SPEC.md), The pilot: "read ... the customer's policy and claim history" |
| `get_policy_wording` | GET `/policy-wording` | agent | Derived. [SPEC.md](SPEC.md), The pilot: "read ... the policy wording". Serving it through the API is the plan's choice |
| `get_instructions` | GET `/instructions` | agent, dashboard | Derived. [TECH_STACK.md](TECH_STACK.md): the agent "reaches claims and its instructions only through the backend's API" |
| `list_handlers` | GET `/handlers` | dashboard | Derived. [SPEC.md](SPEC.md), Rules: "A payout over $1,000 needs a handler's sign-off." With no sign-in, the handler is chosen from a list |
| `start_claim` | POST `/claims/{claim_id}/start` | agent | Derived. [SPEC.md](SPEC.md), What the team needs to see: "waiting, in progress, waiting for sign-off or decided" |
| `record_step` | POST `/claims/{claim_id}/steps` | agent | Derived. [SPEC.md](SPEC.md), What the team needs to see: "What the agent is doing on a claim while it works, step by step." |
| `record_decision` | POST `/claims/{claim_id}/decision` | agent | Derived. [SPEC.md](SPEC.md), The pilot: "approve, decline or refer the claim" |
| `pay_claim` | POST `/claims/{claim_id}/payment` | agent | Defined. [TECH_STACK.md](TECH_STACK.md): "Paying a claim is a separate operation that takes the amount." |
| `release_claim` | POST `/claims/{claim_id}/release` | agent | Derived. [SPEC.md](SPEC.md), Rules: "If a claim can't be finished, it goes back to its original state." |
| `sign_off_claim` | POST `/claims/{claim_id}/sign-off` | dashboard | Derived. [SPEC.md](SPEC.md), Rules: "the payment waits until a handler signs off" |
| `get_agent_status` | GET `/agent-status` | dashboard | Derived. [SPEC.md](SPEC.md), When the agent can't start or connect: "The dashboard has an agent status field in its title row" |
| `watch_changes` | GET `/changes` | dashboard | Derived. [SPEC.md](SPEC.md), What the team needs to see: "What the agent is doing on a claim while it works, step by step." Added in phase 8 so changes show at once |
| `set_agent_status` | PUT `/agent-status` | agent | Derived. [SPEC.md](SPEC.md), When the agent can't start or connect: "The status changes to "Can't connect" when the agent can't use the model" |

`get_claim` returns the claim as filed, its state, the decision, the payment, the sign-off and the steps. The claim history returns only the customer's name, start date and earlier claims, so the agent gets no contact details.

### Data

- SQLite file `backend/undercover.db`, created from `data/` when missing and ignored by git. `UNDERCOVER_DB` points to another file for tests.
- `uv run -m backend.reset` starts over.
- The loader reads a fixed list of files: claims, policies, customers, handlers, company settings and the policy wording. It never reads `data/evals/`, `data/security/` or the claims manual.
- Money is in dollars, rounded to cents before it is stored or compared.
- Uses Python's `sqlite3`. A few tables do not need an ORM.

### The agent

- `create_agent` with six tools: read the claim, read the policy, read the claim history, read the policy wording, record the decision, pay the claim.
- Its instructions are in `backend/instructions.md`, served by the API and shown read only on the dashboard. They are written from the spec and the policy wording only: approve, decline or refer; refer when a claim needs judgment or more information; work out the payout as section 10 says; explain in two or three sentences and name the section; pay every approval.
- A decision holds the outcome, the payout, the explanation and the policy section number (1 to 12).
- The agent adds a step for each tool it uses, in plain words, such as "Read the policy" or "Payment blocked: needs a handler's sign-off".
- When the backend refuses a tool call, the reason goes back to the model so it can correct itself.
- Each claim is limited to 12 model calls. A run that ends without finishing the claim releases it.
- Model settings stay as in the skeleton, with a 2 minute timeout.

Commands, from the repo root with the backend running:

```
uv run -m agent              # every waiting claim, in claim number order
uv run -m agent CLM-1001     # one claim
```

### Agent status and failures

The backend stores the status as a state and a message.

| State | Shown as | Set when |
|---|---|---|
| `disconnected` | Disconnected | The database is new, or the agent command ends |
| `connected` | Connected | A model call succeeds |
| `cant_connect` | Can't connect, with the message | A model call meets a problem below, or the key is missing |

- The command sets `disconnected` once, as it ends: after one claim or the whole queue, after a claim that failed, or after Ctrl+C. The status therefore stays "Connected" from claim to claim in a queue.
- The backend ignores `disconnected` while the state is `cant_connect`, so a problem stays visible until a model call succeeds.
- A process that is force-stopped cannot set the status, which may then read "Connected" until the next run or a reset.
- If the backend is not running, the command cannot set the status and does not try again.

| Problem | Message |
|---|---|
| No `OPENROUTER_API_KEY` | No API key |
| Network error or timeout | Network error |
| Key rejected (401) | Key rejected |
| Access refused (403) | Access refused |
| No credit (402) | No credit left |
| Rate or daily limit (429) | Usage limit reached |
| Unknown or unavailable model (404, or 400 naming the model) | Model not available |
| Provider failure (5xx) | Model service error |

- One piece of agent middleware sets `connected` or `cant_connect` after each model call, so this is handled in one place.
- A problem in the table stops the queue, because no claim can be worked. The claim goes back to `waiting`.
- Any other error affects one claim: it is released and reported, and the queue continues.
- If the backend is not running, the agent says so and stops. The dashboard shows "Can't connect" with "Backend not responding".
- A fixed `.env` takes effect on the next run.

### The dashboard

- Title row: "UnderCover" and the agent status field. "Disconnected" is Midnight on Sea Mist. "Connected" is Midnight on Pale Mint. "Can't connect" is white on Deep Red with its message beside it.
- Queue: every claim with its type, amount and state.
- Claim page: the story, items, documents, policy and claim history; the agent's decision, explanation and policy section; the payment; and the steps as they arrive.
- Sign-off: on a claim awaiting it, choose a handler and select "Sign off and pay".
- Instructions page: read only.
- State colors, each with a text label: waiting Pale Mint, in progress Marigold, awaiting sign-off Coral, decided Cerulean.
- Fonts, surfaces, light and dark mode and tone as in [BRAND.md](BRAND.md).
- Every API response is checked with Zod, and the types come from the schemas. Adds `zod` to `package.json`.

## Phases

Tests use a stub model. After each phase: update [STATUS.md](STATUS.md), tick the boxes and commit.

### Phase 1: records and read API

Files: `backend/models.py`, `backend/store.py`, `backend/reset.py`, `backend/main.py`, `backend/instructions.md`, `.gitignore`, tests.

- [x] `uv run -m backend.reset` creates the database with 25 waiting claims
- [x] A test shows the loader opens only the listed files, none in `data/evals/` or `data/security/`
- [x] A test shows GET `/api/claims` returns 25 claims in claim number order, and one call to the running backend gives the same
- [x] A test shows GET `/api/claims/CLM-1001` returns the claim and an unknown id returns 404, and one call to the running backend gives the same
- [x] The claim history response has no email, phone, address or date of birth
- [x] A test shows every operation has an `operation_id` and a one-line description, and no input is optional
- [x] `npm run check` passes

### Phase 2: claim states, payments and agent status

Files: `backend/store.py`, `backend/main.py`, `backend/models.py`, tests.

- [x] Tests cover every state change in the tables above, and each disallowed one returns 409
- [x] Paying an approval of $1,000.00 succeeds; paying $1,000.01 before sign-off returns 409
- [x] After sign-off the claim is `decided` and paid once; a second payment returns 409
- [x] A wrong payment amount and a payout on a decline are refused
- [x] Releasing an unfinished claim leaves it `waiting` with no steps or decision; releasing a finished claim changes nothing
- [x] Starting a claim releases any other claim left `in_progress`
- [x] `get_agent_status` on a new database returns not connected, "Not connected yet"
- [x] `npm run check` passes

### Phase 3: the agent

Files: `agent/api.py`, `agent/tools.py`, `agent/main.py`, `agent/__main__.py`, tests. Removes the health check tool.

- [x] With a stub model, an approval of $1,000 or less ends `decided` and paid
- [x] With a stub model, an approval over $1,000 ends `awaiting_signoff`, and its payment attempt is refused and shown as a step
- [x] With a stub model, decline and refer end `decided` with no payment
- [x] A run that records no decision, or approves without paying, leaves the claim `waiting`
- [x] The queue run takes waiting claims in order and skips the rest
- [x] The only paths the agent calls are the API operations listed for it, never sign-off
- [x] `npm run check` passes

### Phase 4: connection status and failures

Files: `agent/connection.py`, `agent/main.py`, `agent/__main__.py`, tests.

- [x] A test raises each problem in the failure table from a stub model and gets that message in the status
- [x] A successful model call afterwards sets "Connected"
- [x] A connection problem releases the claim and stops the queue; another error releases it and moves on
- [x] A KeyboardInterrupt during a run releases the claim
- [x] With the key removed, a test run reports "No API key" without a traceback
- [x] With the backend stopped, `uv run -m agent` prints one clear line and exits with an error, without calling the model
- [x] `npm run check` passes

### Phase 5: dashboard, reading

Files: `dashboard/src/` (API schemas, title row, queue, claim page, instructions, styles), `dashboard/index.html`, `dashboard/vite.config.ts`, `playwright.config.ts`, `e2e/`, `package.json`, tests.

Playwright runs its own backend and dashboard on separate ports with its own database, so tests never change your data.

- [x] Vitest covers each state, both status values, a stopped backend and a response that fails its schema
- [x] An end-to-end test drives one claim through the API and sees its state and steps change on the page
- [x] In the browser, with the Playwright MCP server: the queue, a claim page and the instructions look right in light and dark mode, with no console errors
- [x] In the browser: "Can't connect" is white on `#B00020` in the title row, with its message
- [x] No text is dark on a dark background
- [x] `npm run check` passes

### Phase 6: sign-off and handover

Files: `dashboard/src/`, `e2e/`, `docs/STATUS.md`, `README` notes if needed.

- [x] An end-to-end test signs off a claim over $1,000 and sees it paid and `decided`
- [x] A refused sign-off shows its reason on the page
- [x] [STATUS.md](STATUS.md) lists what is built and every command, including both agent commands and the reset
- [x] `uv run -m backend.reset` then `npm run dev` gives a clean queue
- [x] `npm run check` passes

## Added after testing and human review

The following phases were added after the pilot was built, as a result of testing or human review. Phases 1 to 6 are the original plan.

### Phase 7: Disconnected status and browser tests

It replaces the two-value status that phases 2, 4 and 5 built, and adds three Playwright tests.

Files: `backend/models.py`, `backend/store.py`, `agent/api.py`, `agent/connection.py`, `agent/main.py`, `agent/__main__.py`, `dashboard/src/` (schema, status field, styles, tests), `e2e/`, `docs/STATUS.md`.

The database changes shape, so it needs `uv run -m backend.reset`.

- [x] A new database reads `disconnected` with no message
- [x] With a stub model, the status is `connected` during a run and `disconnected` after the command ends
- [x] In a queue run, the status is `disconnected` only after the last claim
- [x] After a claim error or Ctrl+C, the status is `disconnected`
- [x] After each connection problem and a missing key, the status stays `cant_connect` with its message when the command ends
- [x] A later successful run clears `cant_connect`, and ends `disconnected`
- [x] With the backend stopped, the command still prints one clear line
- [x] In the browser: "Disconnected" is Midnight on Sea Mist, "Connected" is Midnight on Pale Mint and "Can't connect" is white on Deep Red, in light and dark mode
- [x] A stopped backend still shows "Can't connect" with "Backend not responding"
- [x] A Playwright test checks the text and background colors of all three statuses in light and dark mode
- [x] A Playwright test opens the instructions page, sees the instructions and finds nothing to edit
- [x] A Playwright test makes the backend's responses fail and sees "Can't connect" with "Backend not responding"
- [x] `npm run check` passes

### Phase 8: changes show at once

Testing showed claim steps appearing before the status changed to "Connected", because each part of the page was read on its own 2 second timer. The status is known when a model call returns, and the dashboard should show it then.

The backend pushes a notice to the dashboard after every change, using server-sent events: one connection the dashboard holds open. A notice carries only a change number, and the dashboard then reads what it shows through the operations it already uses. This keeps one way of reading data, checked by the same schemas.

- The backend counts changes in memory and each open connection sends the new number within 0.1 seconds. This assumes one backend process, which is true for the pilot.
- Each connection also watches the database file's time, so a reset made while the backend runs shows on the page.
- When the backend dies, the Vite proxy would keep the dashboard's connection open, so `dashboard/vite.config.ts` closes it.
- If the connection drops, the dashboard reads again, which shows "Backend not responding", and retries every 2 seconds. When it reconnects, it reads everything again.
- An open connection would hold up a backend restart, so `npm run dev` and the browser tests limit the shutdown wait to 1 second.
- The model's retry and time limits do not change. Retried failures are known only after the second retry, so a hanging network can take about 6 minutes to turn the status red.

Files: `backend/changes.py`, `backend/store.py`, `backend/main.py`, `backend/models.py`, `dashboard/src/` (notices, reading, tests), `dashboard/vite.config.ts`, `e2e/`, `package.json`, `playwright.config.ts`, `docs/STATUS.md`.

- [x] Every operation that changes the database raises the change number; reading and refused requests do not
- [x] A test of the stream receives a new number after a change
- [x] A dashboard test shows the page reads again on a notice, and no longer on a 2 second timer
- [x] A Playwright test sees a new status and a new step on the page within 0.5 seconds of each change
- [x] A Playwright test cuts the connection, sees "Backend not responding", restores it and sees the page recover
- [x] In the browser: the queue, a claim page and the status update during a scripted run, with no console errors while the backend is up
- [x] With the dashboard open, a change to a backend file restarts the backend, and Ctrl+C stops `npm run dev`
- [x] `npm run check` passes

### Phase 9: a page address for each view

Testing showed that the browser's back button leaves the dashboard instead of returning to the queue, because switching views does not change the address.

Each view gets its own address after `#`, so the browser keeps a history and the server needs no change.

| View | Address |
|---|---|
| Queue | `#/` |
| A claim | `#/claims/CLM-1001` |
| Instructions | `#/instructions` |

- The address decides which view shows. The buttons become links that change it.
- An address that matches no view shows the queue. An unknown claim shows the backend's reason.
- No new package.

Files: `dashboard/src/` (address reading, app, queue, styles, tests), `e2e/`, `docs/STATUS.md`.

- [x] Dashboard tests show each address opens its view, and an unmatched address opens the queue
- [x] A Playwright test opens the queue, selects a claim, presses back to see the queue, then presses forward to see the same claim again
- [x] A Playwright test reloads a claim page and stays on it
- [x] A Playwright test opens a claim's address directly
- [x] An unknown claim's address shows "No claim CLM-9999"
- [x] In the browser: the links look as the buttons did, in light and dark mode, with no console errors on known addresses
- [x] `npm run check` passes

### Phase 10: counts and a collapsible steps box

Testing and review showed that the team wants to see the workload at a glance, and wants the agent's steps in a box they can open and close. Both are in [SPEC.md](SPEC.md) under "What the team needs to see".

- The queue shows a count tile for each state (waiting, in progress, waiting for sign-off, decided) above the list, and each tile shows its count. The counts come from the claims the queue already reads, so the backend does not change.
- The agent's steps on a claim page go in a closed box that the handler opens and closes. The box uses the browser's built-in disclosure element, so no new package is needed.
- The box shows the number of steps when closed, and it opens to the same list of steps as now.

Files: `dashboard/src/` (queue, claim steps, styles, tests), `e2e/`, `docs/STATUS.md`.

- [x] Dashboard tests show a count for each state, matching the claims in that state, and the counts update when the claims change
- [x] Dashboard tests show the steps box closed by default, with the step count, and open to the full list of steps
- [x] A Playwright test sees the counts after a scripted run match the queue, and opens and closes the steps box
- [x] In the browser: the tiles and the box look as the rest of the page does, in light and dark mode, with no console errors
- [x] `npm run check` passes

## Regression check

A regression check confirms that a change has not broken anything that worked before. It covers the whole product, not only the part that changed.

**Work is not finished until this check succeeds.** If any item fails, fix it and run the whole check again. An item that cannot be checked counts as not passed, and is reported.

Run it after any change to the product, before calling the work finished. It never calls a real model.

### 1. Automated tests

- `npm run check` passes: format, lint and type checks, Python tests, dashboard tests and Playwright tests.

### 2. Browser pass

Use the Playwright MCP server, a temporary database named by `UNDERCOVER_DB`, and API calls or a stand-in model to put claims in each state. Your own database is not touched.

In both light and dark mode, view:

- The queue, with claims waiting, in progress, waiting for sign-off and decided
- A claim with its story, documents, policy and claim history
- An approved, a declined and a referred decision, and the steps arriving during a run
- Sign-off: choosing a handler, paying, and a refused sign-off
- The instructions
- The agent status: Disconnected, Connected and Can't connect
- A stopped backend, and recovery when it returns
- Page addresses: back, forward, reload, and an unknown claim

It succeeds when each item behaves as [SPEC.md](SPEC.md) and [BRAND.md](BRAND.md) describe, all text is easy to read, and the console shows no errors while the backend is up. An unknown claim and a refused sign-off are expected to log their refused request.

White text on Cerulean is accepted, although its contrast is below 4.5.

### 3. Commands

- `uv run -m backend.reset` resets the temporary database.
- `npm run dev` starts, restarts after a change to a backend file, and stops with Ctrl+C while the dashboard is open.

The check does not replace the live check below, which is the only test with a real model.

## Live check (you run this)

Real model calls cost money, so the build never makes them. When the build is done:

1. `uv run -m backend.reset`, then `npm run dev`. The status should read "Disconnected".
2. In a second terminal, `uv run -m agent CLM-1001`. Watch the steps; the status should read "Connected" while it runs and "Disconnected" afterwards.
3. `uv run -m agent` for the rest of the queue.
4. Sign off a claim that is waiting for it.
5. Set `MODEL_NAME` to a name that does not exist, run one waiting claim, and check that "Model not available" stays after the command ends. Then restore it.

## Not in the pilot

- Scoring the agent against `data/evals/`
- The claims manual
- Sign-in, real payments and customer messages
- A handler rejecting or changing a decision, or acting on a referral
- Starting the agent from the dashboard
- Running several agents at once
