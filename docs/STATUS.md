# Status

The claims pilot is being built, following `docs/PLAN.md`.

- `backend/`: the claims and records in SQLite, the rules for decisions, payments and sign-off, and the agent's instructions in `instructions.md`
- `agent/`: the UnderCover Agent, which works claims through the backend's API
- `dashboard/`: the claims queue, a page for each claim with the agent's live steps and the sign-off, and the agent's instructions
- `e2e/`: one test of the queue

## Commands

- `npm run dev`: start the backend and the dashboard, at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order. The backend must be running
- `uv run -m agent CLM-1001`: work one claim, or restart one that stopped partway
- `uv run -m backend.reset`: put every claim back to waiting
- `npm run check`: run every check

The default model needs OpenRouter credits. For the free route, add `MODEL_NAME=openrouter/free` to `.env`.
