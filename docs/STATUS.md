# Status

The pilot is being built from [PLAN.md](PLAN.md). Phases 1 and 2 of 6 are done.

## Built

- `backend/`: the records from `data/` in SQLite, the API, claim states, payments with the sign-off block, and the agent status
- `agent/`: the skeleton, with one tool that calls the health route
- `dashboard/`: the skeleton page that shows whether the backend is up
- `e2e/`: one test of that page

## Commands

```
uv sync && npm install    # install
npm run dev               # backend on 8000, dashboard on 5173
uv run -m backend.reset   # start the database over from data/
npm run check             # every check
```
