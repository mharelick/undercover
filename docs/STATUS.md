# Status

The pilot in [PLAN.md](PLAN.md) is built. Its tests use a stub model; the plan's live check with a real model has not been run yet.

## Built

- `backend/`: the records from `data/` in SQLite, the API, claim states, payments with the sign-off block, and the agent status
- `agent/`: decides claims with `create_agent` through the API, records each step, reports its connection status, and runs from the command line
- `dashboard/`: the agent status in the title row, the queue, each claim with its decision and steps, sign-off, and the instructions
- `e2e/`: tests of a claim changing on the page, the agent status and sign-off, on their own ports and database

## Commands

```
uv sync && npm install    # install
npm run dev               # backend on 8000, dashboard on http://localhost:5173
uv run -m agent           # every waiting claim in claim number order, with the backend running
uv run -m agent CLM-1001  # one claim
uv run -m backend.reset   # start the database over from data/
npm run check             # every check
```

`OPENROUTER_API_KEY` goes in `.env`. `MODEL_NAME` changes the model, such as `openrouter/free`.

The database is `backend/undercover.db`. The agent's instructions are in `backend/instructions.md`.

## Known limits

- Run one agent at a time. A claim left in progress by a killed agent is released when the agent next starts a claim.
- With no sign-in, anyone using the dashboard can sign off as any handler.
- The backend accepts a payout larger than the amount claimed.
- On this Mac, a local `ruff.toml`, not in git, skips one community contribution so `npm run check` passes.
