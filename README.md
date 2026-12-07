# DataLens (working title)
 
A web app that helps people understand their data. Upload a dataset (CSV, XLSX, XLS or JSON), choose only the services you need (EDA, data cleaning, visualization, Excel dashboard), and download the results with plain-language explanations and the Python code used.
 
**Status:** Early development. Setup, run and test instructions will be added in task P0.6.
 
---
 
## Project documents
 
All decisions live in these documents. Read them before changing anything.
 
| Document | What it covers |
|---|---|
| [PRD.md](PRD.md) | What to build: scope, features, user journeys, requirements, MVP boundary |
| [DESIGN.md](DESIGN.md) | Visual design and UX: tokens, components, states, accessibility, screen layouts |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How it is built: stack, layers, data flow, security, testing, deployment |
| [DATABASE.md](DATABASE.md) | Data model: session files, entities, retention, sensitive-data handling |
| [API.md](API.md) | Endpoints, request and response formats, errors, rate limits, environment variables |
| [AGENTS.md](AGENTS.md) | Rules the coding agent must follow |
 
The build order is in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
 
---
 
## Important design notes
 
- **No database in the MVP.** Uploaded data is stored temporarily on the server for one session and deleted automatically (default: 60 minutes).
- **No accounts or login.** Each visitor gets an anonymous session.
- **No secrets are needed.** Copy `.env.example` to `.env` for local settings. The `.env` file is never committed.
 
---
 
## Repository layout
 
- `backend/` : Python (FastAPI) backend
- `frontend/` : React and TypeScript frontend
- `e2e/` : end-to-end tests
- `.github/workflows/` : CI pipeline
 
The detailed structure is defined in ARCHITECTURE.md, Section 6.
 
 
`requirements*.in` list the direct dependencies. The `requirements*.txt` files are the pinned lockfiles: commit them, and use them for later installs (`python -m pip install -r requirements-dev.txt`).

### Frontend

```powershell
cd frontend
npm install
```

`npm install` creates `package-lock.json`. Commit it.

### Local configuration

```powershell
Copy-Item .env.example .env
```

Every variable is documented in `.env.example`. The defaults work for local development.

## Run

Start the backend (from `backend/`, virtual environment active):

```powershell
uvicorn app.main:app --reload
```

Start the frontend (from `frontend/`):

```powershell
npm run dev
```

Open http://localhost:5173. Health check: http://127.0.0.1:8000/api/v1/health

## Checks

Backend (from `backend/`):

```powershell
ruff check .
ruff format --check .
mypy
pytest
```

Frontend (from `frontend/`):

```powershell
npm run lint
npm run format:check
npm run typecheck
npm run test
npm run build
```

---

## Repository layout

- `backend/` : Python (FastAPI) backend
- `frontend/` : React and TypeScript frontend
- `e2e/` : end-to-end tests
- `.github/workflows/` : CI pipeline

The detailed structure is defined in ARCHITECTURE.md, Section 6.
