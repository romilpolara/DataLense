# IMPLEMENTATION_PLAN.md: DataLens (working title)

**Version:** 0.1 (Draft for approval)
**Based on:** PRD.md, DESIGN.md, ARCHITECTURE.md, DATABASE.md, API.md, AGENTS.md (all v0.1)
**Scope:** MVP only (PRD Section 10.1). Nothing from PRD 10.2 or 12, ARCHITECTURE 2.3 and 16.2, DATABASE Part B, or API "Future" sections is planned here.

---

## 1. How to Use This Plan

### 1.1 Rules
1. Phases are **ordered by dependency**. Do not start a phase until its prerequisites meet their completion criteria.
2. Every task is sized for **one branch and one reviewable change** (AGENTS 12). Each task is independently verifiable by the tests listed for its phase.
3. Every task follows AGENTS.md: inspect existing code first, reuse patterns, no unrelated changes, tests included, task summary at the end.
4. **Vertical slices:** from Phase 4 onward, each feature is finished backend-first, then frontend, and demonstrated end to end before the next feature starts.
5. **Helpers are built when first used**, not in advance (AGENTS 3.1: no dead code). Security helpers (filename sanitizing, spreadsheet-safe text, script-literal escaping, PDF text escaping) are added in the phase that first needs them, each with its hostile-input tests, and live once in `core/security.py`.
6. **No dependency is added before the phase that needs it.** Each phase lists the dependencies it introduces; all are from ARCHITECTURE 2.2. Anything not on that list needs owner approval first.
7. Phase sizes: **S** (a few small tasks), **M** (a focused set), **L** (large; split across several branches).
8. Effort in calendar time is intentionally not estimated; it depends on team size and experience.

### 1.2 Definitions used in every phase
- **Tests required** always means: tests are written with the task and pass in CI, along with lint and type checks.
- **Release-blocker tests** (AGENTS 11.2) are added at the phase where their subject first exists and must never be skipped afterward.
- **API changes** refer to API.md Section 4; **database changes** refer to DATABASE.md Part A (session files). There is no relational database in the MVP.

### 1.3 Milestones

| Milestone | After phase | What can be demonstrated |
|---|---|---|
| **M0: Skeleton runs** | 0 | Container builds and serves a placeholder page and a health check |
| **M1: Upload to preview** | 6 | Upload a file or use the sample, see preview, column summary and quality score |
| **M2: First insights** | 9 | Select EDA and see results and quality score on screen |
| **M3: Cleaning** | 11 | Review and approve fixes, download the cleaned dataset |
| **M4: All outputs** | 15 | Visualization, Excel dashboard, PDF report and Python code all generated |
| **M5: Release candidate** | 17 | Every PRD acceptance criterion verified |
| **M6: Live** | 18 | Deployed, monitored, pilot users onboarded |

### 1.4 Phase overview and dependencies

| Phase | Title | Size | Needs |
|---|---|---|---|
| 0 | Repository, tooling and CI skeleton | S | none |
| 1 | Backend core infrastructure | M | 0 |
| 2 | Sessions and storage | M | 1 |
| 3 | Module framework, isolated runner and Quality module | M | 1 |
| 4 | Ingest and dataset API | L | 2, 3 |
| 5 | Frontend foundation | L | 0, 2 (API schema) |
| 6 | Landing, Upload, Preview and static pages | M | 4, 5 |
| 7 | Jobs engine and job API | L | 2, 3, 4 |
| 8 | EDA module | M | 3, 7 |
| 9 | Select Services, Processing and Results | L | 6, 7, 8 |
| 10 | Cleaning backend | L | 7, 8 |
| 11 | Cleaning frontend | M | 9, 10 |
| 12 | Visualization | M | 10, 9 |
| 13 | Excel dashboard | M | 10, 9 |
| 14 | PDF report | M | 8, 10, 12 |
| 15 | Python code export | M | 10 (and 4) |
| 16 | Experience completion and polish | M | 9, 11 to 15 |
| 17 | Hardening and verification | L | all |
| 18 | Deployment and launch | M | 17 |

Phases 3 and 5 can run in parallel with other work once their prerequisites are met. Phases 12, 13 and 15 are independent of each other after Phase 10 and may be reordered or parallelized; Phase 14 should follow 12 because the report embeds charts.

---

## 2. Open Items to Resolve Before the Phase That Needs Them

All 🔶 decisions in the project documents proceed on their stated **ASSUMPTION** unless the owner says otherwise (AGENTS 1.2). The items below are **gaps or conflicts found while planning**; they need an answer before the stated phase finishes.

| # | Item | Needed before | Default if unanswered |
|---|---|---|---|
| O1 | **Quality score formulas.** PRD/DB approve four dimensions with equal weights but do not define how validity and outlier share are measured or how each dimension maps to 0-100 | End of Phase 3 | Completeness = share of non-missing cells; uniqueness = share of non-duplicate rows; validity = share of cells matching their column's detected type; outliers = share of numeric values within the standard interquartile range fences. Owner reviews the written formula |
| O2 | **Parse options are not stored.** DATABASE 4.2 has no field for the detected encoding and delimiter, but the exported script must read the original file the same way (PRD FR-10.3). Needs a `parse_options` field in `dataset.json` | Task P4.6 | Add `parse_options` (encoding, delimiter, sheet, header) to `dataset.json` and update DATABASE.md after approval |
| O3 | **What the exported script contains** for EDA, Visualization and Dashboard. PRD says "the selected steps"; ARCHITECTURE 4.4 only defines cleaning step definitions | Phase 15 | Script = load file exactly as ingest did, apply approved cleaning steps (reproduction-tested), and for other selected services include short commented, template-based sections that compute the same summaries or charts. Only the cleaned-data reproduction is a release blocker |
| O4 | **CodeBlock component** exists in DESIGN 5.15 but no screen in DESIGN Section 11 shows code on screen | Phase 16 | Do not build it (no screen uses it); code is download-only |
| O5 | **Test-only dependency** to read text out of generated PDFs (to prove "only selected sections") | Phase 14 | Approve one small PDF text-reading library as a development dependency |
| O6 | **PDF fonts.** Built-in PDF fonts do not cover non-Latin characters in user data | Phase 14 | Bundle the self-hosted IBM Plex font files for the PDF; missing glyphs shown as a visible placeholder, not an error |
| O7 | **Constants not set in the docs:** number of top categories shown, histogram bin rule, correlation shown only up to a column cap | Phase 8 | 10 top categories (rest grouped as "Other"); bin rule documented in code; correlation limited to the first 30 numeric columns with a visible note |
| O8 | **Hosting provider** (ARCHITECTURE A5) and confirmation of disk encryption (DB5) and no volume snapshots (DB6) | Phase 18 start | Managed container platform, one instance; owner chooses |
| O9 | **Zip download** (A7, DESIGN D7) | Task P7.5 | Include |

---

# PHASES

---

## Phase 0: Repository, Tooling and CI Skeleton

**Goal:** A fresh clone can be installed, run, tested, linted and built with documented commands, and CI enforces the same checks. No product behavior yet.

**Prerequisites:** None.

**Dependencies introduced:** Backend: FastAPI, Uvicorn, pytest, httpx, Ruff, a type checker. Frontend: React, TypeScript, Vite, React Router, ESLint, Prettier, Vitest, Testing Library. (Installed only as needed for the skeleton.)

**Tasks**
- **P0.1** Create the repository layout exactly as in ARCHITECTURE Section 6 (folders only with minimal placeholder files), `.gitignore` (environment files, caches, build output, data), and `.env.example` listing every variable in API Section 11 with defaults and no secrets.
- **P0.2** Backend project setup: Python version pinned, dependency manifest and lockfile, formatter, linter and type-checker configuration, test runner configuration, minimal application that exposes `GET /api/v1/health`.
- **P0.3** Frontend project setup: strict TypeScript, lint and format configuration, test runner, a placeholder page.
- **P0.4** Container build: multi-stage image (build frontend, install backend, copy built frontend), non-root user, single service in the local compose file; the backend serves the built frontend and the health endpoint.
- **P0.5** CI pipeline: lint, type check, backend tests, frontend tests, frontend build, dependency vulnerability scan, image build.
- **P0.6** `README.md`: purpose, prerequisites, install, run (development and container), test, lint, build, layout overview, pointer to the six project documents.

**Files or modules likely affected:** repository root files, `backend/pyproject` and `backend/app/main.py`, `frontend/package` and `frontend/src`, `Dockerfile`, compose file, `.github/workflows/`, `.env.example`, `README.md`.

**Database / API changes:** API: `GET /health` only (minimal). Database: none.

**Tests required:** Backend smoke test (health returns 200); frontend smoke test (placeholder renders); CI run on a clean checkout; container starts and answers health and serves the page.

**Completion criteria:** Following only the README on a clean machine yields a running app; CI is green and blocks merges on failure; folder layout matches ARCHITECTURE 6; no secrets in the repository. **→ Milestone M0.**

---

## Phase 1: Backend Core Infrastructure

**Goal:** Every request passes through the cross-cutting rules of ARCHITECTURE 13 and API Sections 2, 3.3, 5, 6 and 8, so all later endpoints inherit them.

**Prerequisites:** Phase 0.

**Dependencies introduced:** None beyond Phase 0.

**Tasks**
- **P1.1** Configuration: read and validate every variable in API Section 11 at startup; refuse to start on invalid values; typed access; production versus development behavior.
- **P1.2** Error system: typed application errors, the full error code catalog (API 6.2), one central handler producing the envelope, handling for unknown paths (404) and wrong methods (405), mapping of request validation failures to `VALIDATION_FAILED` without echoing input; strict request schemas (unknown fields rejected).
- **P1.3** Request middleware: server-generated `X-Request-ID` (client value ignored), `Cache-Control: no-store`, `X-Content-Type-Options`, strict Content-Security-Policy, no framing, referrer policy; no CORS; interactive docs and raw schema disabled in production.
- **P1.4** Structured logging: JSON output with only the allowed fields; route templates instead of raw paths; scrubbing so exception messages cannot carry dataset content; the usage-event helper with the event names and fields from DATABASE 8.3.
- **P1.5** Origin check on POST, PUT, DELETE (required in production, relaxable in development), plus content-type and JSON body size checks (`JSON_BODY_MAX_KB`).
- **P1.6** Rate limiter: five buckets (poll, upload, job_create, download, default), trusted-proxy client IP handling, `429` with `Retry-After`, health exempt, IPs kept only in memory.

**Files or modules likely affected:** `backend/app/core/` (config, errors, logging), `backend/app/main.py`, `backend/app/api/dependencies.py`, `backend/app/api/schemas/` (error envelope).

**Database / API changes:** None new. All responses now follow the envelope and headers.

**Tests required:** Config validation (valid, missing, invalid values); every catalog code maps to its documented status; envelope shape; 404/405 envelopes; validation failure never echoes input; headers present on success and error responses; no CORS headers; origin check accept/reject; body-size rejection; each rate bucket returns 429 with `Retry-After` and health is exempt; **sentinel test**: strings planted in request bodies, file names and headers never appear in logs or error bodies (release blocker).

**Completion criteria:** Any new route automatically has request ID, headers, error envelope, origin check and rate limiting; logs contain only allowed fields; all tests pass.

---

## Phase 2: Sessions and Storage

**Goal:** Anonymous sessions exist with strict isolation, temporary storage and automatic deletion (DATABASE 4.1, 5, 7; API 3).

**Prerequisites:** Phase 1.

**Dependencies introduced:** None.

**Tasks**
- **P2.1** Storage layer (`session_store`): session folder named by the SHA-256 hash of the credential; path resolution only through known names (never client input); atomic JSON write (temporary file then rename); typed read with `schema_version` check (unknown version means expired); delete whole folder.
- **P2.2** Session registry: create a session with a random credential of at least 128 bits, `session_ref`, `created_at`, `last_activity_at`, `expires_at`; lookup by hashed credential; states `none`, `active`, `expired`.
- **P2.3** Cookie and dependencies: set cookie with HttpOnly, Secure (production), SameSite Lax, path `/api`, no max-age; "optional session" and "required session" dependencies returning `401 SESSION_REQUIRED` or `410 SESSION_EXPIRED`; client can never supply a credential for creation.
- **P2.4** Retention rules as callable functions: set `expires_at` to now plus `RETENTION_MINUTES` on dataset creation and job completion; polling, previews and downloads never extend it (the hooks are called by later phases).
- **P2.5** Cleanup: sweeper every minute removing expired sessions; startup purge of the entire storage root; global disk cap check with oldest-expired-first cleanup and a "storage full" condition mapping to `503 SERVER_BUSY`.
- **P2.6** Endpoints: `GET /session` (state, server time, expiry, dataset and job pointers, non-secret limits) and `DELETE /session` (idempotent, clears cookie; job-cancel hook added in Phase 7).

**Files or modules likely affected:** `backend/app/storage/session_store`, `backend/app/services/session_service`, `backend/app/api/routes_session`, `backend/app/api/dependencies`, `backend/app/main.py` (startup/shutdown).

**Database / API changes:** Database: `session.json`, folder layout root. API: `GET /session`, `DELETE /session`.

**Tests required:** Atomic write (interruption never leaves partial files); path traversal and malformed identifiers rejected; **session isolation scaffold** (second session cannot read the first's files) (release blocker); credential never stored or logged (only hash and `session_ref`); expiry with an injectable clock; sweeper deletes only expired; startup purge; disk-cap cleanup; cookie attributes; `GET /session` for all three states and the `limits` object; `DELETE` idempotent with and without a session; unknown schema version treated as expired.

**Completion criteria:** A session can be created internally, expires and is deleted on schedule, and two sessions cannot access each other; `GET /session` and `DELETE /session` match API 4.2 and 4.3.

---

## Phase 3: Module Framework, Isolated Runner and Quality Module

**Goal:** The shared contract for all modules, the process-isolation runner, the explanation-template mechanism, and the Quality module that other phases reuse.

**Prerequisites:** Phase 1.

**Dependencies introduced:** pandas, NumPy.

**Tasks**
- **P3.1** Shared enumerations defined once (service, module, module status, job status, fix type, artifact kind, data basis, detected type) matching DATABASE and API exactly.
- **P3.2** Module contract and registry (ARCHITECTURE 4.2): input (dataset reference, options, earlier results), standard result (status, payload, insights, warnings, artifacts, user-safe error), registration mechanism; module exceptions converted to a failed result.
- **P3.3** Isolated runner: runs a task in a child process with a time limit and memory limit, terminates it on timeout or cancel, returns either a result or a safe error with no data content, cleans up temporary files. Used by ingest (Phase 4) and jobs (Phase 7).
- **P3.4** Explanation templates: template files plus a renderer that fills computed numbers; plain-language style rules; tests that every template renders without missing placeholders.
- **P3.5** Quality module (pure computation on a table): four dimensions, equal weights (PRD Decision 3), 0-100 score, band thresholds 80/50 (DESIGN D2), per-dimension `reason` text from templates, before/after-ready output. Formula written in the module's documentation (open item O1).

**Files or modules likely affected:** `backend/app/modules/base`, `backend/app/modules/quality/`, `backend/app/services/` (runner), `backend/app/assets/explanation_templates/`, shared enums in `backend/app/core/` or `modules/base`.

**Database / API changes:** None (defines the `quality_original` structure that Phase 4 stores).

**Tests required:** Quality scores against small synthetic tables with hand-calculated expected values (perfect data, missing values, duplicates, wrong types, outliers, mixed); band boundaries; deterministic results; runner: success, exception without leaking content, timeout kills the process, memory limit enforced, cancel works, temp files cleaned; contract tests with a trivial test-double module; template rendering tests.

**Completion criteria:** Quality score is deterministic and matches the written formula approved by the owner (O1); runner reliably contains failures; registry accepts a new module without changes to existing code.

---

## Phase 4: Ingest and Dataset API

**Goal:** Users can upload CSV, XLSX, XLS or JSON files (or the sample), choose a sheet, and retrieve a validated preview with the quality score (PRD 3.1, 3.2; API 4.4 to 4.7; DATABASE 4.2).

**Prerequisites:** Phases 2 and 3. Open item **O2** must be answered before P4.6.

**Dependencies introduced:** pandas file readers' dependencies: openpyxl, xlrd (for `.xls` only), pyarrow, charset-normalizer.

**Tasks**
- **P4.1** Upload handling: single `file` part only; stream to a temporary file counting bytes, abort at `MAX_UPLOAD_MB` with `FILE_TOO_LARGE`; filename sanitizing helper in `core/security` (display only, never a path); allowed extensions; content-signature check (extension and content must agree); reject macro-enabled workbooks.
- **P4.2** CSV reader: encoding detection, delimiter detection, header detection with `header_warning`, empty and single-column rejection.
- **P4.3** Excel readers: `.xlsx` and `.xls`; sheet listing; decompression-bomb pre-check (declared size, entry count); formulas read as stored values only; parse only the selected sheet.
- **P4.4** JSON reader: list of records only; maximum depth and size; simple flattening; clear `JSON_STRUCTURE_UNSUPPORTED`.
- **P4.5** Normalization and limits: unique column names (empty to `unnamed_N`, duplicates suffixed, with a user-safe warning), type detection into `number`, `text`, `date`, `category`, `boolean`, row and column limits (`TOO_MANY_ROWS`, `TOO_MANY_COLUMNS`), per-column missing and unique counts. Normalization rules are written so they can later be re-expressed in a script (Phase 15).
- **P4.6** Persistence: `original.*` (never modified), `working.parquet`, `dataset.json` (including column summary, warnings and `quality_original` from the Quality module, and `parse_options` once O2 is approved). Parsing runs through the isolated runner with `INGEST_TIMEOUT_SECONDS`; timeout returns `504 JOB_TIMEOUT`; partial files deleted on any failure.
- **P4.7** Endpoints: `POST /dataset` (creates the session and cookie when needed; replacing an existing dataset deletes its derived data first), `PUT /dataset/sheet`, `GET /dataset/preview` (10 rows, columns, quality). The "job is active" rule is a hook that always allows until Phase 7.
- **P4.8** Sample dataset: synthetic file with every issue type (missing values, duplicates, wrong types, outliers), numeric, category and date columns, under 100 KB; `POST /dataset/sample` processes it exactly like an upload.
- **P4.9** Usage events `upload_succeeded` and `upload_failed` with extension and size/row buckets only.

**Files or modules likely affected:** `backend/app/services/ingest_service`, `backend/app/api/routes_dataset`, `backend/app/api/schemas/`, `backend/app/storage/session_store`, `backend/app/core/security` (filename sanitizing), `backend/app/assets/sample_dataset`, `backend/tests/fixtures/`.

**Database / API changes:** Database: `dataset/dataset.json`, `original.*`, `working.parquet`; session `expires_at` set on dataset creation. API: `POST /dataset`, `POST /dataset/sample`, `PUT /dataset/sheet`, `GET /dataset/preview`.

**Tests required:** Fixture matrix (valid files of each type; CSV with different encodings and delimiters; multi-sheet workbook; `.xls`; flat and nested JSON; empty file; one-column file; corrupt file; wrong extension; oversized; too many rows and columns; decompression-bomb sample; macro workbook; hostile column names and file names); every ingest error code via the API; sheet-selection flow and `SHEET_SELECTION_REQUIRED`; replacement deletes old derived data; original file byte-identical after processing; preview contains at most 10 rows and the documented fields; authorization isolation for dataset endpoints (release blocker); sentinel log scan with hostile names; ingest timeout path; baseline timing on a 25 MB file (target: preview within 5 seconds).

**Completion criteria:** All PRD 3.1 and 3.2 requirements pass; every ingest error in PRD 9.3 is produced with the right code; no partial files remain after failures; the original upload is never modified.

---

## Phase 5: Frontend Foundation

**Goal:** A typed, accessible frontend foundation that every screen builds on: tokens, generated API types, API client, shared components, shell and routing (DESIGN Sections 2 to 6, 9; ARCHITECTURE 3).

**Prerequisites:** Phase 0; backend schema from Phases 1 and 2 available.

**Dependencies introduced:** TanStack Query, Radix UI primitives (added with the first component needing them), self-hosted font files (Source Serif 4, IBM Plex Sans, IBM Plex Mono).

**Tasks**
- **P5.1** Design tokens (colors, type scale, spacing, radius, motion, focus ring) as a single tokens file; self-hosted fonts; base styles; reduced-motion handling. A CI check fails on raw color or font values outside the tokens file.
- **P5.2** API schema export from the backend and **generated** TypeScript types; CI fails if committed types differ from the backend schema; a thin API client using relative paths, parsing the error envelope, exposing the request ID.
- **P5.3** Data layer and flow state: TanStack Query setup; session bootstrap from `GET /session`; route guards that place the user on the correct step from server state; user selections mirrored to `sessionStorage` (selections only, never dataset content).
- **P5.4** Copy file: wording for every error code and state keyed by code, with exhaustive typing so a new backend code fails the build until wording exists (DESIGN 7.1).
- **P5.5** Core shared components, each with all states from DESIGN: Button, FormField, Notice, StatusBadge, Tooltip, Modal, Toast, Tabs, ProgressStepper, DataTable, ColumnSummaryList, FileDropZone, QualityScoreBlock, ExplainWhyCallout. (ServiceOptionCard, FixCard, ChartPanel and DownloadItem are built in the phases that use them.)
- **P5.6** App shell: top bar links (Sample data, How scoring works, Privacy), skip-to-content link, landmarks, footer privacy note, page width rules, 404 route placeholder.

**Files or modules likely affected:** `frontend/src/styles/tokens`, `frontend/src/api/`, `frontend/src/state/`, `frontend/src/copy/`, `frontend/src/components/`, app shell and routing, CI workflow.

**Database / API changes:** None (consumes `GET /session` and the error envelope).

**Tests required:** Component tests for each state of each component; keyboard behavior (tabs arrow keys, modal focus trap and return, segmented/radio behavior where present); automated accessibility checks on each component; contrast check of token pairs against DESIGN 9.1; copy exhaustiveness (build fails on unmapped code); API client parses envelopes and surfaces the request ID; route guard tests for `none`, `active`, `expired`; type-drift CI check.

**Completion criteria:** Components match DESIGN Section 5 in all states with no raw style values; types are generated, never hand-written; the shell passes accessibility checks.

---

## Phase 6: Landing, Upload, Preview and Static Pages

**Goal:** Complete the first vertical slice: a user can reach a verified preview. **→ Milestone M1.**

**Prerequisites:** Phases 4 and 5.

**Dependencies introduced:** Playwright (end-to-end tests).

**Tasks**
- **P6.1** Landing page per DESIGN 11.1 (headline, primary Upload and secondary sample actions, four options list, privacy note).
- **P6.2** Upload page per DESIGN 11.2: drop zone with idle, drag-over, uploading (progress and cancel), uploaded and error states; accepted formats and limits read from `limits`; Excel sheet selector; Continue.
- **P6.3** Data Preview page per DESIGN 11.3: summary line, preview table, column summary list, quality score block with "How is this calculated?" panel (quality preview shown, DESIGN D5), primary action "Choose what you need" (leads to the next phase's screen; until then it goes to a clearly empty route handled by the guard).
- **P6.4** Static "Privacy and How Scoring Works" page (DESIGN 11.9) with text matching the approved quality formula and the retention rule.
- **P6.5** Sample dataset flow, stepper wiring, Back behavior, refresh and browser-back preserve position via server state.
- **P6.6** End-to-end test harness and first journey tests.

**Files or modules likely affected:** `frontend/src/pages/` (Landing, Upload, Preview, Privacy), related components, `e2e/`.

**Database / API changes:** None new (uses `POST /dataset`, `POST /dataset/sample`, `PUT /dataset/sheet`, `GET /dataset/preview`, `GET /session`).

**Tests required:** Page tests for each state (loading skeleton, error per code, empty); end-to-end: sample to preview, upload each supported format, unsupported file, oversized file, corrupt file, multi-sheet flow, refresh on each step, browser back; accessibility scan and manual keyboard run of all four pages; error wording matches the copy file.

**Completion criteria:** A first-time user can go from landing to a correct preview without instructions (PRD usability); every upload error in PRD 9.3 displays as specified; pages pass accessibility checks.

---

## Phase 7: Jobs Engine and Job API

**Goal:** A generic, reliable job pipeline: create a job, run modules in isolation in order, report status, cancel, return results and artifacts (ARCHITECTURE 4.6, 12.3; API 4.9 to 4.15; DATABASE 4.4 to 4.7).

**Prerequisites:** Phases 2, 3 and 4. Open item **O9** answered before P7.5.

**Dependencies introduced:** None.

**Tasks**
- **P7.1** Storage extension for job documents: `job.json`, per-module result files, `artifacts.json`, artifact files; atomic updates; deleting the previous job when a new one is created.
- **P7.2** Job creation service: validate services (1 to 4 unique), `include_code`, `report_format`; decisions validation hooks (unknown proposal IDs, invalid methods, duplicates, undecided stored as skip, decisions only when cleaning selected); `PROPOSALS_REQUIRED`; `NO_DATASET`; `SHEET_SELECTION_REQUIRED`; `JOB_ACTIVE`.
- **P7.3** Concurrency manager: `MAX_CONCURRENT_JOBS` running, `MAX_QUEUED_JOBS` waiting, FIFO, `SERVER_BUSY` with `Retry-After` when full.
- **P7.4** Orchestrator: planned-module rule (quality with EDA or cleaning; selected services; report always; code when requested), fixed execution order, data-basis selection (A10), one isolated process per job, per-module failure containment, per-job timeout giving `timed_out`, crash and out-of-memory detection, cancel, final status computation (`done`, `partial`, `failed`), retention reset on finish. The planned list contains only modules that are registered in the registry; later phases register modules as they are built, and Phase 14 adds a test asserting the full documented plan.
- **P7.5** Endpoints: `POST /jobs` (202), `GET /jobs/{jobId}`, `POST /jobs/{jobId}/cancel`, `GET /jobs/{jobId}/results/{module}`, `GET /jobs/{jobId}/artifacts`, `GET /jobs/{jobId}/artifacts/{artifactId}`, `GET /jobs/{jobId}/artifacts.zip` (on-demand zip).
- **P7.6** Wire the "job active" rule into upload, sheet change and sample loading; wire job cancel into `DELETE /session`.
- **P7.7** Usage events `generation_started`, `module_finished`, `generation_finished`, `download`.

**Files or modules likely affected:** `backend/app/services/job_service`, orchestrator, `backend/app/api/routes_jobs`, `routes_downloads`, `backend/app/storage/session_store`, `backend/app/api/schemas/`, upload and session routes (small hooks).

**Database / API changes:** Database: `jobs/{job_id}/job.json`, `results/`, `artifacts.json`, artifact files. API: all job and download endpoints in API 4.9 to 4.15.

**Tests required:** Using **test-double modules** (success, failure, slow, crash, memory-heavy): correct statuses; one module failing leaves others running and gives `partial`; timeout terminates the process and keeps finished modules; cancel is idempotent; queue and busy behavior; `JOB_ACTIVE` on duplicate create and during upload or sheet change; decisions validation cases; planned-module rule table; results for unplanned module give 404, planned-but-waiting give 200 with null payload; downloads use fixed content types, attachment disposition, sanitized names; zip only after final state; **authorization isolation extended to jobs, results and artifacts** (release blocker); expiry returns 410; polling does not extend retention; log sentinel scan; API contract test of every job endpoint's fields and error codes.

**Completion criteria:** With test doubles and the Quality module the full job lifecycle works and failures are contained; all API 4.9 to 4.15 behaviors match the document; no artifact path can be derived from client input.

---

## Phase 8: EDA Module

**Goal:** The EDA service produces the structured summary and plain-language insights (PRD 3.4).

**Prerequisites:** Phases 3 and 7. Open item **O7** (constants) reviewed.

**Dependencies introduced:** None.

**Tasks**
- **P8.1** EDA computations on the original data: shape, column types, missing values, duplicate row count, numeric and categorical summary statistics, binned distributions, top categories, numeric correlation matrix; payload size caps; no raw rows in the payload.
- **P8.2** Plain-language insights from templates (for example missing share per column, strong correlations, skewed distributions), maximum three sentences each.
- **P8.3** Register the module with data basis `original`; payload shape per DATABASE 4.8.

**Files or modules likely affected:** `backend/app/modules/eda/`, `backend/app/assets/explanation_templates/`.

**Database / API changes:** None new (results flow through existing job endpoints).

**Tests required:** Unit tests with synthetic tables and hand-checked numbers; edge cases (all-missing column, constant column, single numeric column, no numeric columns, very wide table); payload bounded and free of raw dataset rows; insights wording snapshot tests; performance on the 500,000-row fixture; end-to-end API test: job with EDA returns the result for the Results tab.

**Completion criteria:** EDA results cover every item in PRD FR-4.1 to FR-4.3 and stay within payload bounds.

---

## Phase 9: Select Services, Processing and Results Screens

**Goal:** Users can choose services, generate, watch progress and read results. **→ Milestone M2** (EDA and quality on screen).

**Prerequisites:** Phases 6, 7 and 8.

**Dependencies introduced:** None.

**Tasks**
- **P9.1** ServiceOptionCard and Select Services page (DESIGN 5.3, 6.5, 11.4): descriptions and "you'll get" lists, dependency info note, code toggle (default off), read-only PDF format, summary line, Generate disabled with hint. Each later phase adds its own service card (EDA now).
- **P9.2** Generate flow: create job, handle `JOB_ACTIVE` by resuming the existing job, handle `429` and `503` with `Retry-After`, preserve selections on any error.
- **P9.3** Processing page (DESIGN 11.6): polling hook (1.5 seconds, stops on final state or `410`, three consecutive failures show a connection notice), per-module status list with StatusBadge, reassurance text after 10 seconds, Cancel.
- **P9.4** Results page shell (DESIGN 11.7): header, tabs for selected modules only, module error notice with Retry (creates a new job), DownloadItem component and downloads panel fed by the artifacts list.
- **P9.5** EDA tab and Quality tab content: insights with ExplainWhyCallout, summary tables, distributions, correlation summary, score block with breakdown and "How is this calculated?".

**Files or modules likely affected:** `frontend/src/pages/` (SelectServices, Processing, Results), components (ServiceOptionCard, DownloadItem), polling hook, copy file additions, `e2e/`.

**Database / API changes:** None (uses `POST /jobs`, `GET /jobs/{jobId}`, cancel, results, artifacts list).

**Tests required:** Page and component tests; polling hook with fake timers (interval, stop conditions, failure notice); Generate-disabled rule; double-click Generate resumes safely; end-to-end: sample, EDA, results; cancel returns to selection with choices kept; module-failure display using a forced failure; session expiry mid-processing shows the removed-data notice; accessibility (live-region announcements for status, tabs keyboard use).

**Completion criteria:** A user can complete upload, select EDA, generate and read results with no instructions; all loading, empty and error states in DESIGN 7.2 to 7.4 for these screens are implemented.

---

## Phase 10: Cleaning Backend

**Goal:** Detect issues, propose fixes with reasons, apply only approved fixes, and produce the cleaned data with before/after scores (PRD 3.5, 3.6, 3.11; DATABASE 4.3, 4.5; API 4.8).

**Prerequisites:** Phases 7 and 8.

**Dependencies introduced:** XlsxWriter (cleaned `.xlsx` output).

**Tasks**
- **P10.1** Step definitions: one definition per fix (type, target column, method, parameters, reason template) with an execution function for each fix type; designed to be rendered later as script text (ARCHITECTURE 4.4).
- **P10.2** Analyze phase: detectors for missing values, duplicate rows, incorrect data types and outliers; proposals with affected count and percentage, suggested and available methods, "what will change", reason text from templates, up to three before/after examples; sorted by affected count.
- **P10.3** Proposal store and `POST /cleaning/proposals` (replaces previous set; invalidated when the dataset or sheet changes).
- **P10.4** Apply phase: execute only approved decisions on a copy of the working data; original and working copy never modified; cleaning log (what changed, how many, reason); before/after comparison (rows, missing values, duplicates, quality score).
- **P10.5** Cleaned outputs: `cleaned_csv` and `cleaned_xlsx` artifacts; add the **spreadsheet-safe text** helper to `core/security` with hostile-value tests and use it for every user value written to CSV or XLSX.
- **P10.6** Orchestrator integration: cleaning runs before later modules; quality "after" computed; `data_basis` of later modules set to `cleaned` when applicable with a disclosed warning on fallback; decision validation completed (method must be in available methods, undecided stored as skip).
- **P10.7** Templates for each fix type and each quality deduction.

**Files or modules likely affected:** `backend/app/modules/cleaning/` (steps, analyze, apply), `backend/app/modules/quality/` (before/after use), `backend/app/core/security` (spreadsheet-safe text), `backend/app/api/routes_dataset` or a cleaning route file, storage for `cleaning/proposals.json`, templates.

**Database / API changes:** Database: `cleaning/proposals.json`; job documents now store decisions; artifacts `cleaned_csv`, `cleaned_xlsx`. API: `POST /cleaning/proposals`; `POST /jobs` decisions fully active.

**Tests required:** Each fix type and method on synthetic tables with expected output; **only approved fixes applied**; **original and working copy byte-identical before and after** (release blocker); undecided treated as skip; proposals invalidated on dataset or sheet change; no-issues case returns an empty list; before/after scores differ appropriately; **hostile cell values** (formula prefixes, quotes, newlines) neutralized in CSV and XLSX outputs (release blocker); proposals examples never exceed three; API validation of decisions; authorization isolation for proposals; performance with 500,000 rows.

**Completion criteria:** PRD FR-5.1 to FR-5.6 and FR-6.x satisfied on the backend; every proposal and quality deduction has a plain-language reason (FR-11.1); cleaned files open safely.

---

## Phase 11: Cleaning Frontend

**Goal:** Users review fixes, approve or skip each, and read the cleaning results. **→ Milestone M3.**

**Prerequisites:** Phases 9 and 10.

**Dependencies introduced:** None.

**Tasks**
- **P11.1** Add the Data Cleaning service card and the dynamic primary button label ("Review suggested fixes").
- **P11.2** FixCard component (DESIGN 5.8): issue title and count, what will change, method selection, "Why we suggest this" callout, Apply/Skip segmented control with undecided default, optional expandable before/after examples.
- **P11.3** Cleaning Review page (DESIGN 11.5): proposals grouped by issue type, sticky summary bar (applied, skipped, undecided counts) with Apply all and Skip all, sticky bottom action row, text note that undecided items are skipped, "No issues found" empty state that skips the step.
- **P11.4** Stepper shows the Review step only when cleaning is selected; leaving the Review with decisions made shows a confirmation Modal.
- **P11.5** Cleaning tab: before/after score block, applied-fixes log table with reasons, downloads for cleaned CSV and XLSX.
- **P11.6** Decisions mirrored to `sessionStorage` by proposal ID only (no data values).

**Files or modules likely affected:** `frontend/src/pages/CleaningReview`, `components/FixCard`, Select Services and Results pages, stepper, copy file, `e2e/`.

**Database / API changes:** None (uses `POST /cleaning/proposals`, `POST /jobs` with decisions).

**Tests required:** FixCard state tests (undecided, apply, skip, method change, expand); summary counts update; keyboard operation of the segmented control; confirm-on-leave behavior; end-to-end: sample, cleaning, approve some, skip some, generate, verify only approved fixes in results, download cleaned file; empty-issues path; failure display; accessibility scan and manual keyboard run; mobile layout check for fix cards.

**Completion criteria:** The Review screen matches DESIGN 11.5; the user controls every fix; results show before/after scores and the log; no proposal data values persist in browser storage.

---

## Phase 12: Visualization

**Goal:** Automatic, readable charts with captions on screen (PRD 3.7; DESIGN 5.10).

**Prerequisites:** Phases 9 and 10.

**Dependencies introduced:** Apache ECharts (frontend).

**Tasks**
- **P12.1** Backend selection rules by column type (histograms, category bars, correlation heatmap, line chart where a date column exists), cap of 12 charts, aggregated data only, titles and one-line captions from templates; data basis cleaned when cleaning ran; empty cases ("no suitable columns", "no date column" note).
- **P12.2** Register the module and payload shape (DATABASE 4.8).
- **P12.3** Shared chart palette defined once in the tokens file and mirrored in the backend asset used later by PDF and Excel, with a test that the two are identical.
- **P12.4** Frontend: ChartPanel (title, caption, chart, text alternative with key numbers), Visualizations tab grid (two columns desktop, one on mobile), heatmap with printed values, Visualization service card.

**Files or modules likely affected:** `backend/app/modules/visualization/`, `backend/app/assets/chart_palette`, `frontend/src/components/ChartPanel`, Results page tab, Select Services page, copy file.

**Database / API changes:** None new.

**Tests required:** Selection rules on synthetic tables (each column-type combination); cap enforced; payload bounded; empty-state outputs; palette equality test; component tests for ChartPanel states; accessibility: every chart has a text alternative, color is never the only carrier of meaning; end-to-end: select visualization and see charts; responsive check.

**Completion criteria:** Charts follow PRD FR-7.1 to FR-7.3 and DESIGN 5.10; no more than 12 charts; every chart is accessible.

---

## Phase 13: Excel Dashboard

**Goal:** Downloadable `.xlsx` with summary, data and charts sheets (PRD 3.8; PRD Decision 4).

**Prerequisites:** Phases 9 and 10 (palette from Phase 12 preferred).

**Dependencies introduced:** None (XlsxWriter already introduced).

**Tasks**
- **P13.1** Workbook generation: Summary sheet with **live formulas** (counts, sums, averages) referencing the Data sheet, Data sheet (cleaned data when cleaning ran, else original), Charts sheet with native Excel charts using the shared palette; every user value written through the spreadsheet-safe helper; documented behavior for very wide or long data within Excel limits.
- **P13.2** Register the module, `dashboard_xlsx` artifact, payload (sheet list and a small summary preview), data basis disclosure.
- **P13.3** Frontend: Excel Dashboard service card and Dashboard tab (description, summary preview, download button).

**Files or modules likely affected:** `backend/app/modules/dashboard/`, `frontend` Select Services and Results pages, copy file.

**Database / API changes:** Artifact kind `dashboard_xlsx` produced; no new endpoints.

**Tests required:** Structural validation by loading the workbook (three sheets, expected headers, formulas present and referencing the right ranges, chart objects present); formula results verified against pandas on synthetic data; hostile values neutralized; uses cleaned data when cleaning selected and original otherwise, with the disclosure shown; large file generation within the time budget; **manual check that the file opens without error in Microsoft Excel** recorded in the task summary.

**Completion criteria:** PRD FR-8.1 and FR-8.2 satisfied; the workbook opens without errors; summary numbers match the data.

---

## Phase 14: PDF Report

**Goal:** A PDF containing only the sections for the selected services (PRD 3.9).

**Prerequisites:** Phases 8, 10 and 12. Open items **O5** and **O6** answered.

**Dependencies introduced:** ReportLab, Matplotlib; test-only PDF text reader (if approved, O5); bundled font files (O6).

**Tasks**
- **P14.1** PDF text-escaping helper in `core/security` with hostile-input tests.
- **P14.2** Report builder: header (dataset name, generation date, quality score when computed), one section per selected service (EDA, cleaning log with reasons and before/after, visualizations as images using the shared palette, dashboard description), consistent typography, readable layout, bundled fonts.
- **P14.3** Register the module (planned for every job) and the `report_pdf` artifact; add the test asserting the **full documented planned-module list** for every selection combination.
- **P14.4** Confirm the downloads panel lists the PDF with correct metadata.

**Files or modules likely affected:** `backend/app/modules/report/`, `backend/app/core/security`, assets (fonts, palette), orchestrator tests.

**Database / API changes:** Artifact kind `report_pdf` produced; no new endpoints.

**Tests required:** For every combination of the four services, the PDF contains exactly the selected sections and no others; header content present; hostile text (markup characters, very long strings, non-Latin characters) renders safely without breaking generation; cleaning log reasons present; report generation time within budget; planned-module test across all combinations.

**Completion criteria:** PRD FR-9.1 and FR-9.2 satisfied; selected-sections-only test passes for all combinations.

---

## Phase 15: Python Code Export

**Goal:** A downloadable script that reproduces the user's selected and approved steps on the original file (PRD 3.10). Open item **O3** must be answered first; **O2** must already be implemented.

**Prerequisites:** Phases 4 (including parse options) and 10.

**Dependencies introduced:** None.

**Tasks**
- **P15.1** Script generator driven by the **same step definitions** used to execute cleaning: header comments, a file-path variable as the only thing a user must edit, reading the original file with the stored parse options (encoding, delimiter, sheet, header), reproducing ingest normalization (unique column names, type coercion), then each approved fix with an explanatory comment.
- **P15.2** Safe emission: column names and values appear only as safely escaped literals, never as code and never in comments in a way that can break out; add the script-literal escaping helper to `core/security` with hostile tests.
- **P15.3** Optional sections for other selected services per the answer to O3.
- **P15.4** Register the module (`include_code`), `code_py` artifact, payload (script name and included steps).
- **P15.5** Reproduction test harness: run each generated script in a temporary directory against the original fixture and compare its output to the cleaned dataset.

**Files or modules likely affected:** `backend/app/modules/codegen/`, `backend/app/modules/cleaning/` (step rendering), `backend/app/core/security`, `backend/tests/integration/`.

**Database / API changes:** Artifact kind `code_py` produced; no new endpoints.

**Tests required:** **Reproduction test (release blocker):** for every fixture file type and for combinations of approved and skipped fixes (including none), the script's output equals the cleaned dataset; script contains only selected and approved steps; script runs with only the file path changed (FR-10.3); **hostile column names** (quotes, newlines, comment markers, code-like text) cannot alter the script's behavior (release blocker); script generated only when requested; comments are present for each step.

**Completion criteria:** PRD FR-10.1 to FR-10.3 satisfied; reproduction tests pass across the fixture matrix.

---

## Phase 16: Experience Completion and Polish

**Goal:** Finish the cross-screen behaviors and states that the earlier phases left, and align every screen with DESIGN.

**Prerequisites:** Phases 9 and 11 to 15. Open items **O4** and **O9** resolved.

**Dependencies introduced:** None.

**Tasks**
- **P16.1** "Start over": confirmation Modal then `DELETE /session`, return to Landing.
- **P16.2** Session expiry experience: full-page "your data was removed" notice with Upload again; deletion warning shown 10 minutes before expiry using server time and `expires_at`.
- **P16.3** Error and not-found pages, a global error boundary, and unknown-error handling showing the request ID in small text.
- **P16.4** Download all (zip) button and per-item download retry states, including `ARTIFACT_NOT_READY` handling (D7/A7).
- **P16.5** Responsive pass against DESIGN Section 10 (breakpoints, stacked action rows, scroll containers for tables and code, tab strip scrolling, 360 px minimum).
- **P16.6** State audit: every data-dependent area checked against DESIGN 7.2 to 7.4 (loading, empty, error); every toast and notice follows the rules; reduced-motion verified.

**Files or modules likely affected:** `frontend/src/pages/` (Error, NotFound, Results, shell), components (Modal, Notice, Toast, DownloadItem), copy file, `e2e/`.

**Database / API changes:** None (uses `DELETE /session`, `GET /session`, zip endpoint).

**Tests required:** End-to-end: start over; session expiry mid-flow; deletion warning timing; unknown error code path; download failure and retry; zip download; component tests for new states; responsive snapshots at 360, 768 and 1280 px; accessibility scan on all nine screens.

**Completion criteria:** All nine PRD screens implemented and consistent with DESIGN; every state in PRD 9 exists and is reachable in tests.

---

## Phase 17: Hardening and Verification

**Goal:** Prove every PRD acceptance criterion and the security, privacy, performance and accessibility requirements. **→ Milestone M5.**

**Prerequisites:** Phases 0 to 16.

**Dependencies introduced:** None.

**Tasks**
- **P17.1** **Acceptance matrix:** map every item in PRD 11.1 to a named automated test or a recorded manual check; close any gap.
- **P17.2** **Security verification:** run the complete release-blocker suite; review the ARCHITECTURE 13 checklist item by item; output-safety fuzzing across CSV, XLSX, PDF and script; header and CSP verification in the running container; dependency scan with no unresolved findings; test that the application makes no outbound network calls.
- **P17.3** **Privacy and lifecycle verification:** retention, sweeper, startup purge and disk-cap behaviors; full log scan with planted sentinel strings across all flows; confirm no dataset content in browser storage.
- **P17.4** **Performance:** 25 MB / 500,000-row file: preview under 5 seconds and generation of all services under 60 seconds on the target instance size; memory per job within `JOB_MEMORY_LIMIT_MB`; load test of 20 concurrent users with the concurrency and queue limits (using the existing test tooling).
- **P17.5** **Accessibility audit:** automated scans on every screen, the manual keyboard-only walkthrough, screen-reader checks of Upload, Select Services, Cleaning Review and Results, 200% zoom, contrast verification of tokens (DESIGN 9.6).
- **P17.6** **Cross-browser end-to-end** on the latest two versions of Chrome, Edge, Firefox and Safari (desktop).
- **P17.7** **Manual output checks:** open the dashboard in Microsoft Excel and the PDF in a standard viewer; run an exported script on a clean machine.

**Files or modules likely affected:** tests across `backend/tests/`, `frontend` tests and `e2e/`, CI workflow (to add the full suite), fixes arising from findings.

**Database / API changes:** None (fixes only, each via its own task).

**Tests required:** The full suite described above, run in CI against the built container.

**Completion criteria:** Every PRD 11.1 criterion is demonstrably met; no open high-severity finding; performance targets met on the target instance size; all release-blocker tests green.

---

## Phase 18: Deployment and Launch

**Goal:** Run the product in production safely, observe it, and validate with pilot users. **→ Milestone M6.**

**Prerequisites:** Phase 17. Open item **O8** answered.

**Dependencies introduced:** None (hosting platform only; no application dependencies).

**Tasks**
- **P18.1** Finalize the container image: non-root, health check, reproducible build, image scan.
- **P18.2** Provision hosting (single instance, ARCHITECTURE 15.3): HTTPS and HSTS, production environment variables from `.env.example`, ephemeral data volume with **no snapshots** (DB6), confirm disk encryption (DB5), outbound network blocked where the host allows it, instance sized per assumption (2 vCPU, 4 GB) and validated by Phase 17.4.
- **P18.3** Delivery pipeline: merge to main runs CI, deploys (via staging if chosen) and runs end-to-end tests before production; documented rollback (redeploy the previous image) in the README.
- **P18.4** Monitoring and alerts: health-check failure alert, job-failure-rate alert; confirm usage events can be counted to compute the PRD success metrics (upload to download rate, time to first download, generation success rate, multi-service share).
- **P18.5** Final privacy notice and retention wording checked against actual behavior.
- **P18.6** Pilot with at least 10 test users (PRD 11.2); collect feedback on whether the explanations helped; triage findings.
- **P18.7** Go/no-go checklist: all decisions in the six documents confirmed or knowingly accepted, README and `.env.example` current, release-blocker tests green on the deployed build.

**Files or modules likely affected:** `Dockerfile`, CI/CD workflows, `README.md`, `.env.example`, hosting configuration (outside the repository).

**Database / API changes:** None.

**Tests required:** Post-deploy smoke test (health, upload sample, generate all services, download each output); verify HTTPS, headers and cookie flags on the live domain; verify that data is deleted after the retention period on the live system; restart test (sessions purged, user sees the removed-data notice).

**Completion criteria:** Production is live and monitored; success metrics can be measured; pilot feedback collected; rollback proven once.

---

## 3. Cross-Cutting Checks (apply to every phase)

1. No feature, endpoint, field, dependency, environment variable, error code or component outside the six documents (AGENTS 2.4, 15).
2. Tests, lint and type checks pass before a task is called done; results are reported honestly.
3. Authorization, validation and rate limits are enforced server-side for every new route.
4. No dataset content, file names, column names, cookies, IP addresses or secrets in logs, errors, tests or browser storage.
5. All user-visible text comes from the copy file or explanation templates.
6. README and `.env.example` updated whenever setup or commands change (new variables only with approval).
7. Unresolved 🔶 decisions touched by a task are listed in its summary with the assumption used.

---

## 4. Risks to Watch

| Risk | Where it shows | Mitigation in the plan |
|---|---|---|
| Large files exhaust memory or time | Phases 4, 8, 10, 13, 14 | Isolated child processes with limits (3.3, 7.4); early 25 MB baseline test (4); performance gate (17.4) |
| Exported script does not reproduce cleaned data | Phase 15 | Shared step definitions (10.1), stored parse options (O2), reproduction tests across the fixture matrix |
| User text becomes executable in outputs (formula, script, markup) | Phases 10, 13, 14, 15 | Each helper added with hostile tests when first used; fuzz in 17.2 |
| Session data leaks across sessions | Phases 2, 4, 7 | Isolation tests extended in every phase that adds resources |
| Contract drift between frontend and backend | Phases 5 onward | Generated types and a CI drift check |
| Quality score disputes | Phase 3 | Owner-approved written formula (O1), shown on the scoring page |
| Scope creep from "small" additions | All | AGENTS rules and the cross-cutting checks above |

---

## 5. Recommended First Task

**Task P0.1: Create the repository skeleton.**

**What:** Create the repository layout exactly as ARCHITECTURE Section 6 describes (top-level folders and the minimal placeholder files only), add `.gitignore`, add `.env.example` with every variable from API Section 11 (names, defaults, one-line purposes, no secrets), and add a short `README.md` stating the project purpose and pointing to the six project documents.

**Why first:**
- Every other task depends on the agreed folder layout, and getting it wrong early causes the most expensive rework.
- It adds no dependencies and no behavior, so it is small, safe and fully verifiable.
- It sets the secret-safety rules (ignored environment files, an example file with no secrets) before any code exists.

**Done when:** the folder tree matches ARCHITECTURE 6; `.env.example` contains all variables from API 11 and nothing secret; the environment files are git-ignored; a reviewer can compare the tree to the document and find no differences.

**Next after that:** P0.2 (backend setup with the health endpoint), then P0.3 (frontend setup), then P0.4 to P0.6, completing Milestone M0.
