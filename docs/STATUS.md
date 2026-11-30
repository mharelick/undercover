# Status

The pilot is being built from [PLAN.md](PLAN.md). Phases 1 to 5 of 6 are done.

## Built

- `backend/`: the records from `data/` in SQLite, the API, claim states, payments with the sign-off block, and the agent status
- `agent/`: decides claims with `create_agent` through the API, records each step, reports its connection status, and runs from the command line
- `dashboard/`: the agent status in the title row, the queue, each claim with its decision and steps, and the instructions
- `e2e/`: tests of a claim changing on the page and of the agent status, on their own ports and database

## Commands

```
uv sync && npm install    # install
npm run dev               # backend on 8000, dashboard on 5173
uv run -m backend.reset   # start the database over from data/
uv run -m agent           # every waiting claim, with the backend running
uv run -m agent CLM-1001  # one claim
npm run check             # every check
```
