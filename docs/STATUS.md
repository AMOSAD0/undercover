# Status

The claims pilot is built, following `docs/PLAN.md`. One check is left: a live run of all 25 claims, which needs OpenRouter credits. So far the agent has worked CLM-1001, CLM-1002 and CLM-1003 with `openrouter/free`.

- `backend/`: the claims and records in SQLite, the rules for decisions, payments and sign-off, and the agent's instructions in `instructions.md`
- `agent/`: the UnderCover Agent, which works claims through the backend's API
- `dashboard/`: the claims queue, a page for each claim with the agent's live steps and the sign-off, and the agent's instructions
- `e2e/`: tests of the whole pilot, with their own servers and database and no model

## Commands

- `npm run dev`: start the backend and the dashboard, at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order. The backend must be running
- `uv run -m agent CLM-1001`: work one claim, or restart one that stopped partway
- `uv run -m backend.reset`: put every claim back to waiting
- `npm run check`: run every check

The default model needs OpenRouter credits. For the free route, add `MODEL_NAME=openrouter/free` to `.env`.
