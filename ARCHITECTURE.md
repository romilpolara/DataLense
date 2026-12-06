# ARCHITECTURE.md: DataLens (working title)

**Version:** 0.1 (Draft for approval)
**Depends on:** PRD.md v0.1 and DESIGN.md v0.1 (both are source of truth; this document must not contradict them)
**Purpose:** Defines exactly how the product is built, so the coding agent makes no structural decisions on its own.

Items marked 🔶 **DECISION** (numbered A1, A2, ...) need owner approval. Items marked **ASSUMPTION** are defaults that can be changed. "MVP" means PRD Section 10.1 only. "Future" items are listed separately and must not be built now.

---

## 1. Architecture Summary

**One web application, one deployable unit, no database.**

- A **React single-page frontend** and a **Python (FastAPI) backend** live in one repository and ship as **one container**. The backend also serves the built frontend files, so there is one origin, one process to deploy, and no cross-origin configuration.
- User data is **temporary**: stored on local disk per anonymous session and deleted after the retention period (PRD: 1 hour). No accounts, no persistent database, no external services, no AI services.
- Heavy work (file parsing, analysis, report generation) runs as **background jobs in isolated child processes** started by the backend. The frontend polls job status. No message queue, no cache server.
- Each product service (EDA, cleaning, quality score, visualization, Excel dashboard, PDF report, code export) is an **independent module** with one shared contract (PRD Maintainability requirement).

```
Browser (React SPA)
   │  HTTPS, same origin, JSON + file upload/download
   ▼
FastAPI application (single container)
   ├─ API layer          validates requests, enforces session ownership
   ├─ Services           session, ingest, job orchestration
   ├─ Modules            quality, eda, cleaning, visualization, dashboard, report, codegen
   ├─ Job runner         one child process per job, with timeout and memory limit
   └─ Session storage    temporary files on local disk, auto-deleted
```

---

## 2. Recommended Tech Stack and Reasoning

### 2.1 Resolving PRD Decision 11 (Streamlit vs React)

🔶 **DECISION A1:** **Use React + FastAPI, not Streamlit.**

Reasoning:
- DESIGN.md defines a custom, accessible UI: stepper, selectable service cards, fix cards with Apply/Skip, tabs, sticky bars, design tokens, WCAG 2.1 AA. Streamlit cannot reliably deliver this level of layout control, focus management or keyboard behavior.
- The flow has real state (session, job progress, partial module failures) that fits an API plus a client better than Streamlit's rerun model.
- The backend stays 100% Python, which is where all the data work happens, so there is no compromise on the data side.
- Cost: two languages instead of one. Accepted, because the frontend is thin (rendering and forms only; no data logic).

### 2.2 Stack

| Layer | Choice | Why |
|---|---|---|
| Backend language | Python 3.12 | Best ecosystem for data work |
| Web framework | FastAPI (with Uvicorn) | Typed request/response models, automatic OpenAPI schema, simple file upload, async where needed |
| Data processing | pandas, NumPy | Standard, well understood |
| Excel reading | openpyxl (.xlsx), xlrd (.xls only) | Only readers needed; xlrd is restricted to legacy .xls |
| Encoding detection | charset-normalizer | pandas does not detect encoding (PRD FR-1.6). CSV delimiter detection uses the Python standard library |
| Working-copy storage format | Parquet via pyarrow | Preserves column types between steps, faster than re-parsing the upload, and avoids unsafe pickle files |
| Excel dashboard | XlsxWriter | Writes native Excel charts and live formulas (PRD Decision 4) |
| PDF report | ReportLab | Pure Python, no system libraries to install, predictable output |
| Static chart images (PDF only) | Matplotlib | Needed to embed charts in PDF; palette comes from the shared chart palette |
| Frontend | React 18 + TypeScript + Vite | Mainstream, fast build, strong typing |
| Routing | React Router | Step-based flow, browser back support (DESIGN 6.1) |
| Server state | TanStack Query | Handles loading, error, retry and polling states consistently |
| Accessible primitives | Radix UI (Tabs, Dialog, Tooltip, Toggle, RadioGroup) | DESIGN requires focus trapping, arrow-key tabs, correct ARIA; building these by hand is risky |
| Styling | Plain CSS with CSS variables from one tokens file (no CSS framework) | DESIGN.md tokens map directly; fewest dependencies |
| Web charts | Apache ECharts | One library covers histograms, bars, lines and the diverging heatmap with tooltips (DESIGN 5.10) |
| Fonts | Self-hosted Source Serif 4, IBM Plex Sans, IBM Plex Mono | No third-party font requests (privacy) |
| Backend tests | pytest, httpx test client | Standard |
| Frontend tests | Vitest, Testing Library, axe, Playwright (E2E) | See Section 14 |
| Lint/format | Ruff + a type checker (backend); ESLint + Prettier + `tsc` (frontend) | Catch errors before review |

🔶 **DECISION A2:** ECharts as the single web charting library. **ASSUMPTION:** as stated.
🔶 **DECISION A3:** Parquet (pyarrow) for working copies. **ASSUMPTION:** as stated; the alternative is re-parsing the original file for every step, which is slower and less reliable for types.

### 2.3 Explicitly NOT used (MVP)
Database, Redis, Celery or any queue, microservices, Kubernetes, object storage, message brokers, GraphQL, server-side rendering framework, CSS framework, state-management library beyond TanStack Query and React context, third-party analytics, error-tracking SaaS, AI/LLM APIs.

---

## 3. Frontend Architecture

### 3.1 Responsibilities
- Renders the 9 screens from PRD Section 5 following DESIGN.md.
- Holds **no dataset content** except what the API returns for display (10-row preview, summaries, chart data). Nothing from a dataset is written to browser storage.
- Contains **no data logic** (no cleaning, scoring or aggregation in the browser).

### 3.2 Structure principles
1. **Pages** map one-to-one to screens (Landing, Upload, Preview, Select Services, Cleaning Review, Processing, Results, Error/Not Found, Privacy and Scoring).
2. **Shared components** mirror DESIGN.md Section 5 exactly (Button, FormField, ServiceOptionCard, FileDropZone, DataTable, ColumnSummaryList, QualityScoreBlock, FixCard, ExplainWhyCallout, ChartPanel, Tabs, ProgressStepper, StatusBadge, DownloadItem, CodeBlock, Notice, Modal, Toast, Tooltip). One implementation per component; no variants outside the design doc.
3. **Design tokens** (colors, type scale, spacing, radius, motion) live in a single tokens file as CSS variables. Components use tokens only.
4. **Server is the source of truth for flow state.** On load or refresh the app asks the server for session and dataset status and routes to the correct step. This makes browser back, refresh and session expiry behave correctly.
5. **User selections** (chosen services, approve/skip decisions, code toggle) are kept in React state and mirrored to `sessionStorage` so refresh does not lose them. These contain no dataset content.
6. **Copy for errors and states** lives in one frontend file keyed by backend error code (see Section 12), so wording is consistent with DESIGN.md Section 7.
7. **API types** are generated from the backend's OpenAPI schema so the two sides cannot drift. They are never hand-written twice.

### 3.3 Polling and progress
- After Generate, the frontend polls the job status endpoint every 1.5 seconds, showing per-module status (Waiting, Running, Done, Failed) per DESIGN 7.2. Polling stops when the job is finished, failed, cancelled or the session has expired.
- Results are fetched per module when the user opens a tab, not all at once.

### 3.4 Accessibility and responsiveness
- Implemented as specified in DESIGN.md Sections 9 and 10 (semantic landmarks, live regions for status, keyboard support, reduced motion, desktop-first with 360 px minimum).

---

## 4. Backend Architecture

### 4.1 Layers (strict dependency direction: top may call down, never up)

| Layer | Responsibility | Must not |
|---|---|---|
| **API** | Routes, request validation, session lookup, response shaping, error mapping | Contain business logic or touch pandas directly |
| **Services** | Session lifecycle, file ingest, job orchestration, artifact management | Know module internals beyond the module contract |
| **Modules** | Quality score, EDA, cleaning, visualization, dashboard export, report export, code export | Know about HTTP, sessions or each other (except through the orchestrator) |
| **Core** | Configuration, error types, logging, security helpers, constants | Import from higher layers |
| **Storage** | Reading and writing session files on disk | Contain business rules |

### 4.2 The module contract (PRD Maintainability)

Every module implements the same contract:
- **Input:** a reference to the session's working dataset, the user's options, and (where relevant) outputs of earlier modules passed in by the orchestrator.
- **Output:** a standard result containing: status (done, failed, skipped), structured data for the UI, a list of produced artifacts (files), plain-language insights/explanations, warnings, and a user-safe error if failed.
- Modules are **registered** in one registry. Adding a future module (for example, the visual table joiner) means adding a module and registering it; existing modules do not change.
- A failure inside one module is caught at the orchestrator boundary and recorded as that module's failure. Other modules still run (PRD Reliability).

### 4.3 Modules and what each owns

| Module | Owns |
|---|---|
| **Ingest** (service, not user-selectable) | Validate, parse, normalize types, enforce limits, write the working copy and original reference |
| **Quality** | Score and four-dimension breakdown; reused by Preview, Cleaning (before/after), Report |
| **EDA** | Shape, types, missing, duplicates, statistics, distributions, correlations, plain-language insights |
| **Cleaning** | Two phases: **analyze** (detect issues, build fix proposals with reasons) and **apply** (execute only approved fixes, output cleaned data and change log) |
| **Visualization** | Chart specifications (type, title, caption, aggregated data), capped at 12 |
| **Dashboard export** | XLSX with summary sheet (live formulas), data sheet, charts sheet |
| **Report export** | PDF containing only selected sections |
| **Code export** | Python script reproducing selected and approved steps |

### 4.4 Single source of truth for cleaning and code export

PRD requires the exported script to reproduce the cleaned dataset exactly (FR-10.3, acceptance criteria). To guarantee this:
- Each cleaning fix is defined as a **step definition** (type, target column, method, parameters, plain-language reason).
- The **same step definitions** drive both (a) executing the fix on the data and (b) generating the corresponding commented script text. There are no separate hand-maintained code paths.
- An automated test runs the exported script on the original file and compares the result to the cleaned dataset (Section 14).

### 4.5 Which data each module uses
🔶 **DECISION A10:** PRD FR-3.5 only states that the Excel dashboard uses cleaned data when cleaning is selected. **ASSUMPTION:**
- **EDA** describes the **original** data (so it shows the issues that exist).
- **Visualization** and **Excel dashboard** use **cleaned** data when Data Cleaning is selected and approved fixes exist, otherwise original data. The UI tells the user which one was used (DESIGN 5.3 info note).
- **Quality score** is computed on original (before) and, if cleaning ran, cleaned (after).
- **Report** includes each selected section as produced above.

### 4.6 Execution order inside a job
Fixed order: quality (before) → cleaning apply → quality (after) → EDA → visualization → dashboard → report → code export. Modules that were not selected are skipped. Modules that depend on a failed module are marked failed with a clear reason or fall back to original data where PRD allows (the fallback is always disclosed to the user).

---

## 5. Data Flow

### 5.1 End-to-end flow

1. **Upload.** Browser sends the file in a multipart request. The backend creates an anonymous session if none exists, streams the file to a temporary location while counting bytes, and rejects it immediately if it exceeds the size limit.
2. **Validate and parse.** Ingest checks extension and **actual file content** (not only the name), parses CSV (detects encoding and delimiter), XLSX/XLS (lists sheets), or JSON (list of records only). It enforces row limits and rejects empty or single-column files (PRD 7.4).
3. **Sheet selection** (Excel with several sheets only): the client picks a sheet; ingest parses that sheet.
4. **Working copy.** The parsed, type-normalized data is saved as a Parquet working copy; the original upload is kept untouched for the code export test and for reproducibility. The original is never modified (PRD FR-5.4).
5. **Preview.** API returns the first 10 rows, shape, per-column summary, and the preview quality score.
6. **Selection.** User chooses services and settings (client-side until submitted).
7. **Cleaning proposals** (only if Data Cleaning selected): the API runs the Cleaning **analyze** phase and returns fix proposals with reasons. User sets Apply/Skip per fix on the Review screen.
8. **Generate.** The client submits selected services, decisions, and the code toggle. The backend creates a job and returns a job ID immediately.
9. **Job execution.** A child process runs the modules in the fixed order, writes artifacts to the session folder, and updates a job status file after each module.
10. **Progress.** The client polls job status until finished.
11. **Results and downloads.** The client fetches module results for the Results tabs and downloads artifacts through the download endpoints.
12. **Expiry or delete.** The session folder is deleted when the retention period ends, or immediately if the user chooses Start over.

### 5.2 Data minimization rules
- The API sends **aggregated or capped data** to the browser: 10 preview rows, binned histogram counts, top-N category counts, correlation matrices. It never sends the full dataset to the browser.
- Charts and reports are built from aggregates on the server.

### 5.3 What is stored where

| Data | Location | Lifetime |
|---|---|---|
| Original upload | Session folder on local disk | Until retention ends or user deletes |
| Working copy (Parquet) | Session folder | Same |
| Fix proposals, user decisions, job status, module results | Small JSON files in the session folder | Same |
| Generated artifacts (PDF, XLSX, CSV, py) | Session folder | Same |
| Session metadata (expiry time) | In-memory registry plus a small file in the session folder | Same |
| Usage counts | Structured log events | Per hosting platform log retention |
| Dataset content in logs | **Never** | n/a |

---

## 6. Folder Structure

Single repository (monorepo). The tree below is the required layout.

```
datalens/
├── README.md                    Setup and run instructions
├── PRD.md
├── DESIGN.md
├── ARCHITECTURE.md
├── .env.example                 All environment variables with safe defaults (no secrets)
├── Dockerfile                   Builds frontend, then runs backend serving it
├── docker-compose.yml           Local run convenience (single service)
├── .github/workflows/           CI pipeline definitions
│
├── backend/
│   ├── pyproject.toml           Dependencies pinned via lockfile
│   ├── app/
│   │   ├── main.py              App assembly, static file serving, startup cleanup
│   │   ├── api/
│   │   │   ├── routes_session.py
│   │   │   ├── routes_dataset.py
│   │   │   ├── routes_jobs.py
│   │   │   ├── routes_downloads.py
│   │   │   ├── schemas/         Request/response models (source of OpenAPI)
│   │   │   └── dependencies.py  Session lookup and ownership checks
│   │   ├── core/
│   │   │   ├── config.py        Reads environment variables
│   │   │   ├── errors.py        Error codes and exception types
│   │   │   ├── logging.py       Structured logging, no data contents
│   │   │   └── security.py      Filename sanitizing, content checks, spreadsheet-safe text
│   │   ├── services/
│   │   │   ├── session_service.py   Create, expire, delete sessions; cleanup sweeper
│   │   │   ├── ingest_service.py    Validate and parse files, write working copy
│   │   │   └── job_service.py       Create jobs, run child process, track status, cancel
│   │   ├── modules/
│   │   │   ├── base.py          Module contract and registry
│   │   │   ├── quality/
│   │   │   ├── eda/
│   │   │   ├── cleaning/        Includes step definitions
│   │   │   ├── visualization/
│   │   │   ├── dashboard/
│   │   │   ├── report/
│   │   │   └── codegen/         Script generation from step definitions
│   │   ├── storage/
│   │   │   └── session_store.py Reads/writes files inside a session folder
│   │   └── assets/
│   │       ├── sample_dataset.csv
│   │       ├── chart_palette    Shared palette used by PDF and Excel outputs
│   │       └── explanation_templates/  Plain-language "Explain why" templates
│   └── tests/
│       ├── fixtures/            Messy sample files, corrupt files, edge cases
│       ├── unit/
│       ├── api/
│       └── integration/         Includes exported-script reproduction test
│
├── frontend/
│   ├── package.json
│   ├── vite config
│   ├── public/fonts/            Self-hosted fonts
│   └── src/
│       ├── main entry and app shell
│       ├── pages/               One per screen
│       ├── components/          One per DESIGN.md Section 5 component
│       ├── styles/tokens        Design tokens (single source)
│       ├── api/                 Generated API types and a thin API client
│       ├── state/               Flow selections, sessionStorage mirror
│       ├── copy/                Error and state wording keyed by error code
│       └── tests/
│
└── e2e/                         Playwright end-to-end tests
```

---

## 7. Database Interaction

**MVP: there is no database.** This is deliberate and matches PRD Decision 10.

- All state is files in the session folder plus an in-memory session registry.
- Server restart **purges all session data** (startup cleanup). Users then see the "session expired / data removed" state (DESIGN 7.4). This is acceptable for MVP and improves privacy.
- Usage metrics (uploads, generations, failures, durations, file type, size bucket) are emitted as structured log events and counted from logs. There is no metrics table.

**Future (not MVP):** A relational database (PostgreSQL) is introduced only when one of these becomes a requirement: accounts, saved projects or history, reusable cleaning recipes, share-by-link reports. At that point: add an object store for files and move job state to the database. See Section 16.

---

## 8. Authentication and Authorization

### 8.1 Authentication (MVP)
**None.** There are no accounts or logins (PRD Decision 9). Users are anonymous.

### 8.2 Session model
- On first upload (or sample-dataset use) the backend creates a session with a **random, unguessable identifier (at least 128 bits)** and sends it in a cookie.
- Cookie settings: HttpOnly, Secure (in production), SameSite Lax, no persistent expiry (browser session cookie). Server-side expiry is authoritative.
- One session holds **one dataset at a time** in MVP; uploading a new file replaces the previous data and outputs in that session.

### 8.3 Authorization rules
1. Every endpoint except health, sample-dataset creation and static files requires a valid, unexpired session.
2. All resources (dataset, jobs, artifacts) are looked up **inside the caller's session folder only**. Identifiers in URLs are never used as filesystem paths directly; they are validated and mapped to known files, preventing access to other sessions or arbitrary paths.
3. A request for a session that has expired returns a standard "session expired" error (HTTP 410), which the UI maps to the full-page notice.
4. There is no admin interface and no operator access to user data through the product (PRD Roles). Operators have infrastructure access only; policy: do not browse session folders.

### 8.4 Cross-site request protection
- The app is same-origin. State-changing requests require a JSON or multipart content type and an `Origin` check matching the app's own origin, in addition to SameSite cookies. No CORS is enabled in production.

---

## 9. API Architecture

### 9.1 Style
- REST over HTTPS, JSON bodies, versioned under `/api/v1`.
- Stateless handlers; all state is in the session folder.
- Long-running work uses **create job → poll status**, never long-held requests.
- OpenAPI schema generated by the backend is the contract; frontend types are generated from it.

### 9.2 Endpoints (MVP)

| Method and path | Purpose |
|---|---|
| `GET /api/v1/health` | Liveness check for hosting platform |
| `GET /api/v1/session` | Session status: has dataset, expiry time, active job (used for refresh and the 10-minute deletion warning in DESIGN 9.5) |
| `DELETE /api/v1/session` | Delete all session data now (Start over) |
| `POST /api/v1/dataset` | Upload file (multipart); returns dataset status, or the sheet list if sheet selection is required |
| `POST /api/v1/dataset/sample` | Load the bundled sample dataset into the session |
| `PUT /api/v1/dataset/sheet` | Choose the Excel sheet to analyze |
| `GET /api/v1/dataset/preview` | First 10 rows, shape, column summary, preview quality score |
| `POST /api/v1/cleaning/proposals` | Run the Cleaning analyze phase; returns fix proposals with reasons |
| `POST /api/v1/jobs` | Create a job from selected services, fix decisions and the code toggle; returns job ID |
| `GET /api/v1/jobs/{jobId}` | Job and per-module status |
| `POST /api/v1/jobs/{jobId}/cancel` | Cancel a running job |
| `GET /api/v1/jobs/{jobId}/results/{module}` | Structured result for one module (for Results tabs) |
| `GET /api/v1/jobs/{jobId}/artifacts` | List downloadable outputs with names and sizes |
| `GET /api/v1/jobs/{jobId}/artifacts/{artifactId}` | Download one output |
| `GET /api/v1/jobs/{jobId}/artifacts.zip` | Download all outputs as a zip (🔶 **DECISION A7** below) |

🔶 **DECISION A7:** The zip endpoint supports DESIGN D7 ("Download all"). It is built on demand from existing artifacts and adds almost no complexity. If D7 is rejected, remove this endpoint.

🔶 **DECISION A9:** `DELETE /api/v1/session` and `GET /api/v1/session` are small additions not named in the PRD. They support "Start over", the privacy promise and the deletion warning from DESIGN. **ASSUMPTION:** include.

### 9.3 Conventions
- Success responses: JSON with typed fields. Failures: the standard error envelope (Section 12).
- Downloads are served as attachments with sanitized file names and correct content types; they are never rendered inline.
- A job is immutable after creation. Changing selections means creating a new job; the previous job's outputs are replaced (one active job per session).
- Request size limits: upload limited to the configured maximum; JSON bodies limited to a small size (decisions and options only).

---

## 10. External Services

**MVP: none.** No third-party APIs, no analytics, no error-tracking service, no CDN-hosted fonts or scripts, no storage connectors, no email, no payments (matches PRD Section 8).

Infrastructure only (not integrations): a container hosting platform with managed HTTPS (Section 15).

**Future candidates (not MVP):** object storage (when running multiple instances), an error-tracking service (only if configured to strip data contents), an authentication provider (when accounts are added), an LLM provider (see Section 11).

---

## 11. AI Architecture

**MVP: no AI.** Per PRD Decision 5 all "Explain why" text, insights and chart captions are **template-based**: rule-driven text filled with computed numbers from `assets/explanation_templates`. This is deterministic, free, testable and requires no data to leave the server.

**Future (not MVP), if natural-language questions or AI explanations are added:**
- A single `ai` service interface behind one module boundary so the provider can be swapped.
- Send only **schema and aggregates**, never raw rows, unless the user explicitly opts in per request.
- Show the user exactly what will be sent; add a clear privacy notice update first.
- Timeouts, cost limits, and graceful fallback to template text if the provider fails.
- This requires owner approval and a PRD update before any work begins.

---

## 12. Error Handling

### 12.1 Principles
- Every error returned by the API uses **one envelope**: stable error code, short user-safe message, whether it is retryable, optional details that never contain dataset content, and a request ID.
- The frontend displays wording from its own copy file keyed by the error code (DESIGN 7.1 tone rules); the backend message is a fallback.
- Errors are **classified**: user-correctable, retryable, or internal. Internal errors show the generic message plus a retry option and are logged with the request ID.

### 12.2 Error code catalog (maps to PRD 9.3)

| Code | HTTP | Meaning |
|---|---|---|
| `UNSUPPORTED_FILE_TYPE` | 415 | Extension or detected content type not allowed |
| `FILE_TOO_LARGE` | 413 | Over the size limit |
| `FILE_UNREADABLE` | 422 | Corrupt or cannot be parsed |
| `FILE_EMPTY` | 422 | No rows, or only one column |
| `TOO_MANY_ROWS` | 422 | Over the row limit |
| `JSON_STRUCTURE_UNSUPPORTED` | 422 | Not a list of records |
| `SHEET_SELECTION_REQUIRED` | 409 | Multi-sheet Excel without a chosen sheet |
| `NO_DATASET` | 409 | Action requires an uploaded dataset |
| `NO_SERVICES_SELECTED` | 422 | Job request with nothing selected |
| `SESSION_EXPIRED` | 410 | Session or its data was deleted |
| `JOB_NOT_FOUND` | 404 | Unknown job in this session |
| `JOB_TIMEOUT` | 504 | Job exceeded the time limit |
| `MODULE_FAILED` | 200 (inside results) | A module failed; others succeeded |
| `ARTIFACT_NOT_READY` | 409 | Download requested before generation |
| `RATE_LIMITED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Unexpected failure |

### 12.3 Job and module failure behavior
- Each module runs inside its own protective boundary. On an exception the module is marked failed with a user-safe reason; the job continues with the remaining modules (PRD Reliability).
- A job has a **hard time limit** (🔶 default 120 seconds, versus the 60-second normal target in PRD). On timeout the child process is terminated, partial finished modules remain available, and `JOB_TIMEOUT` is reported with Retry (DESIGN 7.4).
- Cancelling terminates the child process and keeps the user's selections.
- Retry creates a new job; it does not resume a partial one.

### 12.4 Logging rules
- Structured JSON logs: timestamp, level, request ID, event name, module name, status, duration, file extension, size bucket.
- **Never log**: dataset values, column names, file names, row contents, or cookie values.
- Exceptions are logged with stack traces, but exception messages are scrubbed of dataset content before logging.

---

## 13. Security Boundaries and Controls

### 13.1 Trust boundaries
1. **Browser to server:** untrusted input. Everything (file bytes, file name, JSON bodies, IDs) is validated server-side.
2. **Uploaded file to parser:** the file is untrusted content. Parsing happens in the job's **child process**, with time and memory limits, never in the main web process.
3. **Server to disk:** user data touches only the session folder. Paths are never built from user input.
4. **Generated outputs to the user:** outputs embed user-controlled text (column names, values). They must be made safe (13.3).

### 13.2 Upload controls
- Allowed types: `.csv`, `.xlsx`, `.xls`, `.json`. Verified by extension **and** content signature (for example, XLSX is a zip container; XLS is an OLE container; text formats must decode).
- Size limit enforced while streaming (not after the full upload) and again at the reverse proxy. Row limit enforced after parse.
- XLSX/zip protection: check declared uncompressed size and entry count before parsing to prevent decompression bombs.
- JSON limits: maximum depth and size to prevent resource exhaustion.
- Files are stored under generated names; the original filename is used only for display, sanitized, and never as a path.
- Uploaded files are never executed, imported or opened by anything other than the listed parsers. No Excel macros are processed (`.xlsm` is rejected).
- Excel formulas in uploaded files are read as stored values only, never evaluated.

### 13.3 Output safety (important for this product)
- **Spreadsheet injection:** any user text that starts with characters that spreadsheets interpret as formulas must be neutralized when written to CSV or XLSX outputs, so a malicious cell cannot execute when the user opens the cleaned file or dashboard. The dashboard's live formulas (PRD Decision 4) are generated only by our code and reference cell ranges; user values are written strictly as data.
- **Generated Python script:** column names and values from the user's file are written into the script only as **safely escaped literals**, never as raw code, and never inside comments in a way that could break out (for example, newlines in a column name). The script generator has dedicated tests with hostile column names. The script contains only fixed, known operations.
- **PDF:** all user text passed to the PDF library is escaped for its markup syntax.
- **Frontend:** all dataset values are rendered as text (never as HTML). No raw HTML injection anywhere.

### 13.4 Web and transport security
- HTTPS only with HSTS (managed by the hosting platform). Cookies Secure in production.
- Security headers: strict Content-Security-Policy allowing only same-origin scripts, styles, fonts and images (possible because fonts are self-hosted and there are no third-party scripts); no framing; no MIME sniffing; strict referrer policy.
- Downloads: attachment disposition, fixed content types.
- Rate limiting per IP address: uploads, job creation and overall request rate, using simple in-memory counters (adequate for one instance).
- Concurrency control: a global limit on simultaneous jobs (🔶 **ASSUMPTION:** 3 at a time, others queue briefly) so 20 concurrent users cannot exhaust memory. If the queue is too long, return a plain "busy, try again" message.
- Per-job resource limits: maximum memory and run time for the child process.

### 13.5 Privacy controls
- Retention: sessions expire 1 hour after the last generation (PRD assumption), and the UI warns 10 minutes before deletion (DESIGN 9.5).
- A sweeper deletes expired sessions every minute; startup purges everything.
- Disk usage cap per session and globally; oldest-expired-first cleanup if the cap is reached.
- No dataset content in logs, no third-party requests from the browser.
- Dependencies are pinned and scanned for known vulnerabilities in CI.

### 13.6 Secrets
MVP needs **no secrets** (no external services, no signing keys). Nothing secret may be committed; `.env.example` contains only non-sensitive defaults.

---

## 14. Testing Approach

### 14.1 Backend
| Test type | Scope |
|---|---|
| Unit | Each module's logic: quality score formula, each cleaning fix type, each EDA metric, explanation templates |
| Parsing | Fixture files: valid CSV with different delimiters and encodings, multi-sheet Excel, .xls, flat and nested JSON, empty file, one-column file, corrupt file, wrong extension, oversized, decompression bomb sample |
| API | Every endpoint through the test client: success paths, each error code, session ownership (a second session must not read the first session's data), expiry behavior |
| Integration | Full flow with sample data across all combinations of the four services; checks that **only selected modules produce outputs** (PRD acceptance) |
| Reproducibility | **Run the exported Python script on the original file and assert the result equals the cleaned dataset** (PRD acceptance) |
| Output validity | The XLSX opens and loads without errors and contains the three sheets; PDF contains only selected sections; no unapproved fix was applied; original file unchanged |
| Security | Hostile column names and cell values (formula prefixes, quotes, newlines, markup) in CSV, XLSX, PDF and script outputs; path traversal attempts on download endpoints |
| Reliability | Force a module to fail and confirm others still return; force a timeout and confirm cleanup |
| Performance | A 25 MB / 500,000-row file: preview under 5 seconds; full generation under 60 seconds on the target instance size |

### 14.2 Frontend
- Component tests for each shared component's states (default, loading, error, disabled).
- Page tests for key logic: Generate disabled with no service selected; undecided fixes treated as skipped (DESIGN D6); dependency note shown when relevant.
- Automated accessibility checks (axe) on every page in CI; manual keyboard and screen-reader walkthrough before sign-off (DESIGN 9.6).

### 14.3 End-to-end (Playwright)
- Happy path: upload sample, select all services, review fixes, generate, download every output.
- Error paths: unsupported file, oversized file, corrupt file, session expiry, module failure display.
- Browser matrix per PRD: latest two versions of Chrome, Edge, Firefox, Safari (desktop).

### 14.4 Quality gates in CI
Lint, type checks, unit and API tests, frontend tests, accessibility checks, dependency vulnerability scan, and build must all pass before merge. End-to-end tests run before every deployment to production.

---

## 15. Environment Configuration and Deployment

### 15.1 Environments
| Environment | Purpose |
|---|---|
| Local | Developer machine, run via the single container or separate dev servers |
| Staging (🔶 optional) | Pre-release check with the same container; recommended but can be skipped for MVP |
| Production | Live site |

### 15.2 Configuration (environment variables only)
No configuration is hard-coded. Values below have safe defaults and appear in `.env.example`.

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `development` or `production`; controls cookie Secure flag and logging format |
| `MAX_UPLOAD_MB` | 25 | Upload size limit (PRD Decision 2) |
| `MAX_ROWS` | 500000 | Row limit (PRD Decision 2) |
| `RETENTION_MINUTES` | 60 | Session data lifetime after last generation |
| `DELETION_WARNING_MINUTES` | 10 | When the UI warns about upcoming deletion |
| `JOB_TIMEOUT_SECONDS` | 120 | Hard job time limit |
| `JOB_MEMORY_LIMIT_MB` | 1536 | Per-job memory ceiling |
| `MAX_CONCURRENT_JOBS` | 3 | Global job concurrency |
| `MAX_CHARTS` | 12 | Visualization cap (PRD FR-7.2) |
| `STORAGE_DIR` | system temp path | Root for session folders |
| `MAX_STORAGE_MB` | 2048 | Global disk cap for session data |
| `ALLOWED_ORIGIN` | app's own origin | Origin check for state-changing requests |
| `RATE_LIMIT_PER_MINUTE` | 60 | Per-IP request limit |
| `LOG_LEVEL` | `info` | Logging verbosity |

Configuration is read and validated once at startup; the app refuses to start on invalid values. The frontend has **no runtime configuration** (same-origin API, relative paths).

### 15.3 Deployment approach
🔶 **DECISION A5:** Hosting provider is not specified by PRD. **ASSUMPTION:** any managed **container hosting** platform that provides HTTPS, a health check, environment variables and logs (for example a simple PaaS), running **one instance**. Owner to choose the provider.

- **Build:** one Docker image: stage 1 builds the frontend; stage 2 installs the backend and copies the built frontend into it. Image runs as a non-root user.
- **Run:** one container, one Uvicorn process group, health check on `/api/v1/health`.
- **Instance size ASSUMPTION:** 2 vCPU, 4 GB RAM, at least 5 GB ephemeral disk. Sufficient for 20 concurrent users with the concurrency limit above. Validate with the performance test.
- **Scaling rule (MVP):** run **exactly one instance**, because session files live on local disk. Scale up (bigger instance), not out. Restarts and deployments end active sessions; this is accepted and surfaced to users as "session expired".
- **Deployment trigger:** merge to main runs CI; passing builds deploy to staging (if used), then to production after E2E tests pass. Rollback is redeploying the previous image.
- **Observability:** platform logs plus the structured events from Section 12.4; basic alert on health-check failures and on elevated job failure rate. No external monitoring service is required.
- **Backups:** none, by design (no persistent data).

---

## 16. MVP vs Future Scalability

### 16.1 MVP (build now)
Everything in Sections 1 to 15: single container, no database, local temporary storage, in-process job runner with child processes, template-based explanations, anonymous sessions.

### 16.2 Future (do not build now; each has a trigger)

| Future capability | Trigger to introduce | What changes |
|---|---|---|
| Multiple app instances / autoscaling | Sustained load beyond one instance, or need for zero-downtime deploys | Move session files to object storage; move job state and queue to a managed queue and a shared store; run a separate worker process type |
| PostgreSQL | Accounts, saved projects, history, reusable recipes, share links | Add database layer and migrations; session folders become metadata plus object storage |
| Authentication | Any feature that needs identity | Use a managed auth provider; add user-scoped authorization to existing resource checks |
| Visual table joiner (first post-MVP release) | Release 2 | New module registered in the module registry; multi-dataset support in the session model; new frontend screen. Existing modules unchanged |
| Feature engineering | Release 2 | New module under the same contract |
| Reusable cleaning recipes | Release 3 | Step definitions (Section 4.4) are already serializable; add storage once a database exists |
| Sensitive-data detector | Release 3 | New module; integrates with Ingest and Report |
| Larger files (above 25 MB) | Demonstrated demand | Chunked processing, disk-backed or columnar engine, higher limits |
| AI features | Owner decision and PRD update | See Section 11 |
| Dark mode, i18n | Product decision | Tokens and copy files are already structured for this |
| Error-tracking / analytics services | When log counting becomes insufficient | Add behind a privacy review; never send dataset content |

---

## 17. Decisions Requiring Your Approval (Summary)

| # | Decision | Assumption |
|---|---|---|
| A1 | Frontend/backend approach (resolves PRD Decision 11) | React + FastAPI, one container |
| A2 | Web charting library | Apache ECharts |
| A3 | Working-copy format | Parquet (pyarrow) |
| A5 | Hosting | Managed container platform, single instance; owner picks provider |
| A7 | "Download all" zip endpoint (supports DESIGN D7) | Include |
| A9 | Session status and delete-now endpoints | Include |
| A10 | Which dataset each module uses | EDA on original; Visualization and Dashboard on cleaned if cleaning selected |
| A11 | Job limits | 120 s hard timeout, 3 concurrent jobs, 1.5 GB per job |
| A12 | Staging environment | Optional for MVP |

---

## 18. Rules for the Coding Agent

1. Build only what is in PRD Section 10.1. Do not add anything from Sections 2.3 or 16.2 of this document.
2. Do not introduce a database, queue, cache server, external service or AI call.
3. Follow the layer rules in Section 4.1. Modules must not import API or session code.
4. Every module uses the contract in Section 4.2; every cleaning fix is a step definition (Section 4.4) used for both execution and code export.
5. Apply every control in Section 13, especially output safety (13.3). Treat it as required, not optional.
6. Use the error codes in Section 12.2; never invent ad-hoc error formats.
7. Never log or persist dataset content outside the session folder.
8. Follow DESIGN.md for all UI; do not add components or styles outside it.
9. Write tests alongside each module as listed in Section 14; the exported-script reproduction test and session isolation test are release blockers.
10. If a requirement is unclear or conflicts across PRD.md, DESIGN.md and this document, stop and ask rather than assuming.
11. Do not change a 🔶 decision's assumption without owner approval.
