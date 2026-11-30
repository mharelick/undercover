# Status

The pilot is being built from [PLAN.md](PLAN.md). Phase 1 of 6 is done.

## Built

- `backend/`: the records from `data/` in SQLite, and a read API for the queue, claims, policies, claim history, policy wording, instructions and handlers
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
