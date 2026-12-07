# Status

The claims pilot is being built, following `docs/PLAN.md`.

- `backend/`: the claims and records in SQLite, and the rules for decisions, payments and sign-off
- `agent/`, `dashboard/` and `e2e/`: still the hello-world skeleton

## Commands

- `npm run dev`: start the backend and the dashboard, at http://localhost:5173
- `uv run -m backend.reset`: put every claim back to waiting
- `npm run check`: run every check
