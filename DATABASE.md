# DATABASE.md: DataLens (working title)

**Version:** 0.1 (Draft for approval)
**Depends on:** PRD.md v0.1 and ARCHITECTURE.md v0.1 (source of truth). This document must not contradict them.
**Purpose:** Defines the complete data model: what data exists, where it lives, who owns it, how it is protected, and how it is removed.

Items marked 🔶 **DECISION** (DB1, DB2, ...) need owner approval. Items marked **ASSUMPTION** are defaults that can be changed.

---

## 1. Read This First: The MVP Has No Relational Database

PRD Decision 10 and ARCHITECTURE.md Section 7 state that **the MVP uses no database**. Reason: all user data is temporary, belongs to one anonymous session, and is deleted after the retention period. A database would add a persistent store of user data, which the product explicitly promises not to keep.

This document therefore has two parts:

| Part | Status | Content |
|---|---|---|
| **Part A: MVP data model** | **Build this** | Entities, fields, constraints, ownership, lifecycle, and security for session data stored as files on local disk |
| **Part B: Future relational schema (PostgreSQL)** | **Do not build** | A ready design for when a defined trigger occurs (accounts, saved projects, recipes, share links) |

🔶 **DECISION DB1:** Confirm that the MVP uses **file-based session storage and no relational database**. If you want a database in the MVP anyway, the PRD's privacy promise and scope must be revisited first, because it would introduce persistent storage of user data.

---

# PART A: MVP DATA MODEL (BUILD THIS)

## 2. Storage Technology

| Concern | Choice | Reason |
|---|---|---|
| Structured metadata | JSON documents, one file per entity, inside the session folder | Simple, inspectable, deleted together with the session |
| Dataset working copy | Parquet file (ARCHITECTURE A3) | Preserves column types between steps |
| Original upload | Stored unchanged with its original bytes | Needed for reproducibility and the exported-script test; never modified (PRD FR-5.4) |
| Generated outputs | Files (PDF, XLSX, CSV, PY) | Served as downloads |
| Session lookup | In-memory registry (session credential hash to session record) | No persistence needed; rebuilt from nothing on restart because startup purges all data |
| Usage metrics | Structured log events (no table) | PRD only needs anonymous counts |

**Rules that apply to all files:**
1. Every JSON document carries a `schema_version` (integer, starts at 1).
2. Writes are **atomic**: write to a temporary file, then rename. The job process and the API read the same status files while polling, so a half-written file must never be visible.
3. Each file has **one writer**: the API writes session, dataset and proposals; the job process writes job, module results and artifacts.
4. Timestamps are UTC, ISO 8601.
5. Identifiers are random and unguessable; they are never derived from user data.

## 3. Entity Overview

```mermaid
erDiagram
    SESSION ||--o| DATASET : holds
    DATASET ||--o| PROPOSAL_SET : "analyzed into"
    PROPOSAL_SET ||--o{ FIX_PROPOSAL : contains
    DATASET ||--o| JOB : "active job for"
    JOB ||--o{ FIX_DECISION : "records"
    JOB ||--o{ MODULE_RESULT : produces
    JOB ||--o{ ARTIFACT : produces
    FIX_DECISION }o--|| FIX_PROPOSAL : "answers"
```

**Cardinality rules (from ARCHITECTURE 8.2 and 9.3):**
- One session holds at most **one dataset** at a time. Uploading again replaces it and everything derived from it.
- One dataset has at most **one active job** (the latest). Creating a new job deletes the previous job's results and artifacts.
- One job has one result per **selected** module (maximum 7 module results) and any number of artifacts produced by those modules.

## 4. Entities, Fields and Constraints

Types are logical types (string, integer, boolean, timestamp, list, object, enum), not storage-engine types.

### 4.1 SESSION (`session.json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `schema_version` | integer | yes | Starts at 1 |
| `session_ref` | string | yes | Random public identifier, **not secret**, used only for log correlation (see 8.3). Never equals the credential |
| `created_at` | timestamp | yes | |
| `last_activity_at` | timestamp | yes | Updated by user actions only, not by status polling |
| `expires_at` | timestamp | yes | See retention rule below |
| `status` | enum | yes | `active`, `expired`, `deleted` (expired and deleted sessions have no files) |

**Credential (not stored in the file):** the session credential is the random value in the user's cookie (at least 128 bits). The server stores only its **SHA-256 hash**, which is also the **session folder name**. Anyone who can list the disk can therefore not recover a valid cookie.

**Retention rule (ARCHITECTURE 13.5, PRD privacy assumption):**
- `expires_at` is set to `now + RETENTION_MINUTES` (default 60) when (a) a dataset is created and (b) a job finishes (any final status).
- Polling, previews and downloads do **not** extend it.
- 🔶 **DECISION DB2:** PRD says "1 hour after generation" but does not say what happens when a user uploads and never generates. **ASSUMPTION:** the clock also starts at upload, so abandoned uploads are deleted after 1 hour. Confirm.

**Constraints:** `expires_at` is greater than `created_at`; `status` transitions only forward (active to expired or deleted).

### 4.2 DATASET (`dataset/dataset.json`, plus `dataset/original.*` and `dataset/working.parquet`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `schema_version` | integer | yes | |
| `dataset_id` | string | yes | Random identifier |
| `source` | enum | yes | `upload` or `sample` |
| `display_name` | string, max 255 | yes | Sanitized original file name, shown in UI and report. **Sensitive** (see Section 8) |
| `original_extension` | enum | yes | `csv`, `xlsx`, `xls`, `json` |
| `original_size_bytes` | integer | yes | Greater than 0; at most `MAX_UPLOAD_MB` |
| `status` | enum | yes | `needs_sheet_selection` or `ready` |
| `sheet_names` | list of strings | only for Excel | Present when the workbook has more than one sheet |
| `selected_sheet` | string | Excel only | Required before `status` can become `ready` for multi-sheet files |
| `row_count` | integer | when ready | Between 1 and `MAX_ROWS` |
| `column_count` | integer | when ready | Between 2 and `MAX_COLUMNS` (PRD 7.4 rejects single-column files) |
| `header_warning` | boolean | when ready | True if a header row was not confidently detected (PRD 7.4) |
| `columns` | list of COLUMN objects | when ready | See below |
| `quality_original` | object | when ready | Quality score (0-100) and four dimension scores, computed once at ingest and reused by Preview, the job's "before" score, and the report (no duplication) |
| `created_at` | timestamp | yes | |

**COLUMN object (embedded in the dataset, not a separate entity):**

| Field | Type | Notes |
|---|---|---|
| `position` | integer | 0-based order in the file |
| `name` | string, max 255 | **Sensitive** (user data). Unique within the dataset |
| `detected_type` | enum | `number`, `text`, `date`, `category`, `boolean` (matches the type badges in DESIGN 5.5) |
| `missing_count` | integer | 0 or more, at most `row_count` |
| `missing_pct` | number | 0 to 100 |
| `unique_count` | integer | 0 or more, at most `row_count` |

**Validation rules at ingest (all enforced server-side, ARCHITECTURE 13.2):**
- Extension and content signature must agree and be in the allowed list.
- Size, row and column limits enforced; limits are configuration values.
- JSON must be a list of records; deeper nesting beyond the supported flat/simple structure is rejected.
- Column names: empty names become `unnamed_1`, `unnamed_2`, ...; duplicate names get a numeric suffix. A warning is shown. This guarantees unique column names, which the cleaning steps and exported script depend on. 🔶 **DECISION DB3:** confirm this renaming behavior (it is not stated in the PRD).
- 🔶 **DECISION DB4:** `MAX_COLUMNS` is not in the PRD. **ASSUMPTION:** 300 columns, to protect memory and the 12-chart cap. Confirm or change.
- `original.*` is never modified after upload. `working.parquet` is replaced only when the sheet selection changes or a new file is uploaded.

### 4.3 PROPOSAL_SET and FIX_PROPOSAL (`cleaning/proposals.json`)

Created by the Cleaning **analyze** phase (ARCHITECTURE 4.3). Exists only if the user selected Data Cleaning. Replaced if analysis is run again.

**PROPOSAL_SET**

| Field | Type | Notes |
|---|---|---|
| `schema_version` | integer | |
| `dataset_id` | string | Must match the current dataset |
| `generated_at` | timestamp | |
| `proposals` | list of FIX_PROPOSAL | May be empty ("No issues found", DESIGN 7.3) |

**FIX_PROPOSAL** (one per proposed fix; matches the Fix card in DESIGN 5.8)

| Field | Type | Notes |
|---|---|---|
| `proposal_id` | string | Unique within the set |
| `fix_type` | enum | `missing_values`, `duplicate_rows`, `data_type`, `outliers` (PRD FR-5.1) |
| `target_column` | string, nullable | Null for `duplicate_rows` (applies to rows); otherwise must equal an existing column name. Sensitive |
| `affected_count` | integer | Rows or cells affected, greater than 0 |
| `affected_pct` | number | 0 to 100 |
| `suggested_method` | enum | Allowed values depend on `fix_type` (for example for missing values: median, mean, mode, remove rows; for outliers: cap, remove, keep) |
| `available_methods` | list of enum | Must contain `suggested_method` |
| `what_will_change` | string | Plain-language sentence |
| `reason` | string | Template-based "Explain why" text (PRD FR-11.1) |
| `examples` | list (max 3) of before/after pairs | Contains **data values**: sensitive |

**Constraint:** proposals are the single definition of a cleaning step. The same step definition is used to execute the fix and to write the exported script (ARCHITECTURE 4.4), so the proposal's `fix_type`, `target_column` and chosen method fully determine the operation.

### 4.4 JOB (`jobs/{job_id}/job.json`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `schema_version` | integer | yes | |
| `job_id` | string | yes | Random identifier |
| `dataset_id` | string | yes | Must match the current dataset |
| `status` | enum | yes | `queued`, `running`, `done`, `partial` (finished, at least one module failed), `failed` (no module succeeded), `cancelled`, `timed_out` |
| `selected_services` | list of enum | yes | Subset of `eda`, `cleaning`, `visualization`, `dashboard`. At least one (PRD FR-3.3) |
| `include_code` | boolean | yes | Default false (DESIGN D4) |
| `report_format` | enum | yes | `pdf` only in MVP |
| `cancel_requested` | boolean | yes | Set by the API, read by the job process |
| `created_at` | timestamp | yes | |
| `started_at`, `finished_at` | timestamp | no | |
| `error_code` | string | no | From the ARCHITECTURE 12.2 catalog; only for whole-job failures such as `JOB_TIMEOUT` |

Note: the "Python code", "PDF report" and "Quality score" outputs are not selectable services; they are controlled by `include_code`, the PDF being produced whenever any service is selected, and the quality score being shown with EDA and Cleaning. This mirrors PRD 3.3 and 3.9.

### 4.5 FIX_DECISION (embedded list in `job.json`)

One entry per proposal, recorded when the job is created.

| Field | Type | Notes |
|---|---|---|
| `proposal_id` | string | Must reference a proposal in the current set |
| `decision` | enum | `apply` or `skip`. Undecided items are stored as `skip` (DESIGN D6) |
| `method` | enum, nullable | Chosen method when `apply`; must be in the proposal's `available_methods` |

**Constraint:** only `apply` decisions are executed. The original data is never changed by any decision.

### 4.6 MODULE_RESULT (`jobs/{job_id}/results/{module}.json`)

One file per module that ran or was attempted. Possible `module` values: `quality`, `cleaning`, `eda`, `visualization`, `dashboard`, `report`, `codegen`.

| Field | Type | Notes |
|---|---|---|
| `schema_version` | integer | |
| `module` | enum | See list above; unique per job |
| `status` | enum | `waiting`, `running`, `done`, `failed`, `skipped` (matches DESIGN 5.13 badges) |
| `data_basis` | enum, nullable | `original` or `cleaned`: which dataset the module used (ARCHITECTURE A10); shown to the user |
| `started_at`, `finished_at` | timestamp | |
| `duration_ms` | integer | 0 or more |
| `payload` | object | Module-specific structured result for the UI (see 4.8) |
| `insights` | list of strings | Plain-language text, max 3 sentences each |
| `warnings` | list of strings | Disclosures, such as "used original data because cleaning failed" |
| `error_code` | string, nullable | Required if `status` is `failed`; from the error catalog |
| `error_message` | string, nullable | User-safe message; must never contain dataset content |

### 4.7 ARTIFACT (listed in `jobs/{job_id}/artifacts.json`, files in `jobs/{job_id}/artifacts/`)

| Field | Type | Notes |
|---|---|---|
| `artifact_id` | string | Random; this is what appears in download URLs, never a file path |
| `kind` | enum | `report_pdf`, `cleaned_csv`, `cleaned_xlsx`, `dashboard_xlsx`, `code_py` (matches PRD 7.2) |
| `produced_by` | enum | Module name |
| `download_name` | string | Sanitized file name shown to the user |
| `content_type` | string | Fixed per `kind`, never taken from user input |
| `size_bytes` | integer | Greater than 0 |
| `stored_name` | string | Internal generated file name; never exposed through the API |
| `created_at` | timestamp | |

The "Download all" zip (ARCHITECTURE A7) is **not stored**; it is built on demand from these artifacts.

### 4.8 Module payloads (what each module result contains)

Defined once here so the UI and API agree. Payloads contain **aggregates only**, never full datasets (ARCHITECTURE 5.2).

| Module | Payload contents |
|---|---|
| `quality` | Overall score, band label, four dimension scores, and a before/after pair when cleaning ran |
| `eda` | Shape, column types, missing and duplicate counts, per-column statistics, binned distributions, top-N category counts, numeric correlation matrix |
| `cleaning` | Applied fixes log (proposal id, what changed, count affected, reason), before/after comparison (rows, missing values, duplicates, score), reference to the cleaned artifacts |
| `visualization` | List of up to `MAX_CHARTS` (12) chart specifications: type, title, caption, aggregated series data |
| `dashboard` | Description of sheets produced and a small summary-sheet preview |
| `report` | List of sections included |
| `codegen` | Script name, list of included steps |

---

## 5. Keys and Relationships

There are no database keys, so integrity is enforced by identifiers and application rules:

| Relationship | Enforced how |
|---|---|
| Session contains dataset | One dataset folder per session folder; replacing a dataset deletes the old dataset folder, proposals and job first |
| Proposals belong to dataset | `dataset_id` in the proposal set must equal the current dataset; mismatch invalidates the set |
| Job belongs to dataset | `dataset_id` in the job must equal the current dataset |
| Decisions reference proposals | Every `proposal_id` in decisions must exist in the proposal set; unknown IDs reject the job request |
| Results and artifacts belong to job | They live under the job's folder; a job deletion removes the folder |
| "Foreign key" cascade | Deleting a session deletes the entire folder: all descendants go with it. There are no orphans by construction |

**Folder layout (the physical schema):**

```
{STORAGE_DIR}/
└── {sha256(session credential)}/
    ├── session.json
    ├── dataset/
    │   ├── dataset.json
    │   ├── original.{csv|xlsx|xls|json}
    │   └── working.parquet
    ├── cleaning/
    │   └── proposals.json
    └── jobs/
        └── {job_id}/
            ├── job.json
            ├── results/
            │   └── {module}.json
            ├── artifacts.json
            └── artifacts/
                └── {stored_name}
```

---

## 6. Access Patterns and "Indexes"

Files need no indexes. Every lookup is by direct key; nothing is scanned except by the cleanup sweeper, which uses the in-memory registry.

| Real query (from user journeys) | Mechanism | Cost |
|---|---|---|
| Find the caller's session | Hash the cookie value; look up in registry; open that folder | Constant |
| Show Preview (journey step 2) | Read `dataset.json` | One small file |
| Show cleaning proposals (step 4) | Read `proposals.json` | One small file |
| Poll job status (step 6) | Read `job.json` and each module's status in `results/` (at most 7 files) | Small; polling every 1.5 s is acceptable |
| Open a Results tab (step 7) | Read one `results/{module}.json` | One file |
| Download an output (step 7) | Look up `artifact_id` in `artifacts.json`, map to `stored_name`, stream the file | One lookup plus a stream |
| Find expired sessions (sweeper) | In-memory registry ordered by `expires_at`; check every minute | Proportional to sessions that are expired, not all |
| Count usage (success metrics) | Aggregate log events outside the app | No app query |

Decision rule: if a future query needs filtering or sorting across sessions, that is the signal to adopt the Part B database. Do not build ad-hoc indexes over files.

---

## 7. Ownership and Authorization

**Owner:** the anonymous session. Every entity belongs to exactly one session, and no entity is addressable outside its session folder.

| Resource | Owner | Authorization check |
|---|---|---|
| Session | Caller's cookie | Cookie hash must match a registry entry that is `active` and not past `expires_at` |
| Dataset, proposals | The session | Resolved only inside the caller's folder |
| Job, results, artifacts | The session | `job_id` and `artifact_id` are looked up in the caller's folder metadata; they are never used as paths |
| Downloads | The session | Same as artifacts; response is an attachment with a sanitized name |
| Sample dataset | Public, read-only bundled file | Copied into the caller's session as a normal dataset; the bundled file is never writable |

**Row-level security:** not applicable in the MVP because there is no shared store to filter. The equivalent guarantee is **structural isolation**: one folder per session, no cross-session index, and no code path that accepts a path from the client. This must be proven by tests:
- A second session cannot read, download or poll any resource of the first session, even with valid-looking IDs.
- Path traversal strings in IDs are rejected.
- An expired session returns `SESSION_EXPIRED` and no data.

Roles: only the anonymous visitor role exists (PRD Section 6). Operators have infrastructure access only; policy is not to browse session folders.

---

## 8. Sensitive-Data Handling

### 8.1 Classification

| Class | Examples | Sensitivity |
|---|---|---|
| **A: User dataset content** | `original.*`, `working.parquet`, cleaned outputs, preview rows, fix-proposal examples, column names, `display_name` | High: may contain personal or business data |
| **B: Derived content** | Statistics, distributions, correlations, charts, reports, dashboards, scores | High: aggregates can still reveal sensitive facts. Treated like Class A |
| **C: Session credential** | Cookie value | High: grants access to Class A and B |
| **D: Operational data** | `session_ref`, timestamps, statuses, error codes, durations, size and row buckets, file extension | Low |

### 8.2 Handling rules

| Rule | Detail |
|---|---|
| Storage location | Class A, B only inside the session folder on the server's local disk; nowhere else |
| Browser storage | No Class A or B data in `localStorage`, `sessionStorage`, cookies or IndexedDB. Only user selections (services, decisions, toggle) may be mirrored to `sessionStorage` (ARCHITECTURE 3.2) |
| Logs | Class A, B, C **never** logged: no values, column names, file names, row contents, cookie values, or IP addresses. Only Class D |
| API exposure | Only the preview (10 rows), summaries and aggregates are returned. The full dataset is never returned to the browser |
| Credential | Stored only as a hash (also the folder name). Never logged. Cookie is HttpOnly, Secure, SameSite Lax |
| Encryption in transit | HTTPS only |
| Encryption at rest | 🔶 **DECISION DB5:** **ASSUMPTION:** rely on the hosting platform's disk encryption. The app does not implement its own encryption in MVP. Confirm the chosen host provides it |
| Output safety | Spreadsheet formula injection, script injection and PDF markup injection protections per ARCHITECTURE 13.3 apply to every output that embeds user text |
| Third parties | No dataset content is sent to any third party. No third-party scripts or fonts load in the browser |
| Deletion | Entire session folder removed at expiry, on "Start over" (`DELETE /api/v1/session`), or on server start. This is a standard file deletion, not cryptographic erasure; at-rest platform encryption covers residual risk |
| Disk snapshots | 🔶 **DECISION DB6:** The hosting volume must **not** be included in automatic snapshots or backups, otherwise deleted user data could persist. Confirm with the provider |

### 8.3 Usage events (the only persistent record)

Logged as structured events; this is the full list of fields allowed.

| Event | Allowed fields |
|---|---|
| `upload_succeeded`, `upload_failed` | `session_ref`, `request_id`, extension, size bucket, row bucket, `error_code` (failed only) |
| `generation_started` | `session_ref`, services selected (names and count), `include_code`, number of applied fixes |
| `module_finished` | `session_ref`, module, status, `duration_ms`, `error_code` |
| `generation_finished` | `session_ref`, job status, `duration_ms` |
| `download` | `session_ref`, artifact `kind` |
| `session_expired`, `session_deleted` | `session_ref`, reason |

`session_ref` exists so the PRD success metrics can be computed (for example "70% of upload sessions reach a download") without ever logging the secret credential. It is random, carries no meaning, and cannot be used to access data.

Size buckets: under 1 MB, 1 to 5 MB, 5 to 25 MB. Row buckets: under 1,000; 1,000 to 10,000; 10,000 to 100,000; above 100,000.

---

## 9. Migration and Seed Strategy (MVP)

### 9.1 Migration
- **No data migrations are needed.** Startup purges all session data (ARCHITECTURE 7), so no stored document from an older application version can ever be read by a newer one.
- `schema_version` is still included in every document so that a future change that keeps data across restarts can detect version mismatches. If the reader encounters an unknown version, it treats the session as expired and deletes it rather than guessing.
- Changing a document format means: bump `schema_version`, update the reader/writer, update the tests, and update this document. No other migration steps.

### 9.2 Seed data
- **No database seed.** The only seed is the **bundled sample dataset** (`assets/sample_dataset.csv`, PRD Decision 8).
- Requirements for the sample dataset:
  - Small (a few hundred to about 1,000 rows, under 100 KB).
  - **Synthetic**: contains no real personal data.
  - Contains deliberate examples of every fix type: missing values, duplicate rows, wrong data types, and outliers, so each cleaning proposal can be demonstrated.
  - Includes numeric, category and date columns so every chart type and the time-based chart can be shown.
  - Delivers a quality score clearly below 100 before cleaning and clearly higher after.
- The sample is copied into the caller's session as a dataset with `source` set to `sample`; it is processed exactly like an upload.
- Test fixtures (corrupt files, empty files, multi-sheet workbooks, hostile column names) live in `backend/tests/fixtures` and are not shipped to production.

---

## 10. Backup and Recovery (MVP)

| Topic | Decision |
|---|---|
| User data backups | **None, by design.** Data is temporary and the PRD promises deletion. Backing it up would break that promise |
| Recovery of user data | Not possible and not offered. After expiry, restart or deploy, the user sees the "data removed for privacy" state and uploads again (DESIGN 7.4) |
| What must be recoverable | Application code (version control), container images (registry), and configuration (environment variables documented in `.env.example`). All recreate the service from scratch |
| Disaster scenario | Host failure: redeploy the image; service returns with an empty store. No data restore step exists |
| Disk-full scenario | Global storage cap triggers oldest-expired-first cleanup, then plain "busy, try again" responses (ARCHITECTURE 13.4, 13.5) |
| Platform snapshots | Must be disabled for the data volume (DB6) |

---

# PART B: FUTURE RELATIONAL SCHEMA (DO NOT BUILD IN MVP)

This design exists so that the later move to a database is a planned extension, not a rewrite. It is introduced **only** when a trigger from ARCHITECTURE Section 16.2 occurs: accounts, saved projects or history, reusable cleaning recipes, or share-by-link reports. It must be re-reviewed against the PRD at that time.

## 11. Technology

| Concern | Choice | Reason |
|---|---|---|
| Database | **PostgreSQL** (managed service) | Relational integrity, constraints, row-level security, mature backup tooling |
| File storage | Managed **object storage** (private buckets) | Datasets and outputs are files, not rows; the database stores only keys and metadata |
| Migrations | A versioned migration tool (for example Alembic) | Reviewed, ordered, repeatable schema changes |
| Identity | Managed authentication provider | Avoid storing passwords; the database stores only an external subject identifier |

## 12. Tables (Future)

Naming: lowercase, snake_case, plural table names. Primary keys are UUIDs. All timestamps are `timestamptz` in UTC.

### 12.1 `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `auth_subject` | text | NOT NULL, UNIQUE (identifier from the auth provider) |
| `created_at` | timestamptz | NOT NULL, default now |
| `deleted_at` | timestamptz | NULL; set on account deletion request |

No names, emails or passwords are stored here unless a later feature requires them.

### 12.2 `projects` (a saved dataset and its history)
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `user_id` | uuid | NOT NULL, FK to `users(id)` ON DELETE CASCADE |
| `name` | text | NOT NULL, length 1 to 255 |
| `dataset_key` | text | NOT NULL (object storage key of the original file) |
| `original_extension` | text | NOT NULL, CHECK in (`csv`,`xlsx`,`xls`,`json`) |
| `original_size_bytes` | bigint | NOT NULL, CHECK greater than 0 |
| `row_count` | integer | NOT NULL, CHECK greater than 0 |
| `column_count` | integer | NOT NULL, CHECK greater than 1 |
| `created_at`, `updated_at` | timestamptz | NOT NULL |

UNIQUE (`id`, `user_id`) to support owner-consistent child tables (see below).

### 12.3 `runs` (one generation, replaces the session's single "job")
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | NOT NULL |
| `user_id` | uuid | NOT NULL (owner, copied for row-level security; see note) |
| `status` | text | NOT NULL, CHECK in (`queued`,`running`,`done`,`partial`,`failed`,`cancelled`,`timed_out`) |
| `selected_services` | jsonb | NOT NULL, validated list of allowed service names |
| `decisions` | jsonb | NOT NULL, list of (proposal id, decision, method) |
| `include_code` | boolean | NOT NULL, default false |
| `quality_before`, `quality_after` | smallint | NULL, CHECK between 0 and 100 |
| `created_at`, `finished_at` | timestamptz | created NOT NULL |

FK (`project_id`, `user_id`) references `projects(id, user_id)` ON DELETE CASCADE. This **composite foreign key** guarantees the run's owner always equals the project's owner, so row-level security can test `user_id` directly without joins.

### 12.4 `artifacts`
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `run_id` | uuid | NOT NULL |
| `user_id` | uuid | NOT NULL |
| `kind` | text | NOT NULL, CHECK in (`report_pdf`,`cleaned_csv`,`cleaned_xlsx`,`dashboard_xlsx`,`code_py`) |
| `object_key` | text | NOT NULL |
| `size_bytes` | bigint | NOT NULL, CHECK greater than 0 |
| `created_at` | timestamptz | NOT NULL |

Composite FK (`run_id`, `user_id`) references `runs(id, user_id)` ON DELETE CASCADE (requires UNIQUE (`id`, `user_id`) on `runs`).

Module-level results (EDA payloads, charts) remain files in object storage under the run, not rows: they are large, read-whole and never queried by field.

### 12.5 `recipes` (reusable cleaning steps, Release 3)
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `user_id` | uuid | NOT NULL, FK to `users(id)` ON DELETE CASCADE |
| `name` | text | NOT NULL, length 1 to 120 |
| `steps` | jsonb | NOT NULL; the same step definitions used for cleaning and code export (ARCHITECTURE 4.4), with a `schema_version` inside |
| `created_at`, `updated_at` | timestamptz | NOT NULL |

UNIQUE (`user_id`, `name`).

### 12.6 `share_links` (share-by-link reports)
| Column | Type | Constraints |
|---|---|---|
| `id` | uuid | PK |
| `run_id` | uuid | NOT NULL |
| `user_id` | uuid | NOT NULL (creator and owner) |
| `token_hash` | text | NOT NULL, UNIQUE (SHA-256 of the link token; the token itself is never stored) |
| `expires_at` | timestamptz | NOT NULL, must be in the future at creation |
| `revoked_at` | timestamptz | NULL |
| `created_at` | timestamptz | NOT NULL |

Composite FK (`run_id`, `user_id`) references `runs(id, user_id)` ON DELETE CASCADE.

## 13. ER Diagram (Future)

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : owns
    USERS ||--o{ RECIPES : owns
    PROJECTS ||--o{ RUNS : has
    RUNS ||--o{ ARTIFACTS : produces
    RUNS ||--o{ SHARE_LINKS : "shared via"
```

## 14. Indexes (Future, based on real queries)

Only indexes that serve a defined screen or process. Primary keys and unique constraints already create their own indexes.

| Query | Index |
|---|---|
| "My projects" list, newest first | `projects` on (`user_id`, `updated_at` descending) |
| Runs of a project, newest first | `runs` on (`project_id`, `created_at` descending) |
| Artifacts of a run | `artifacts` on (`run_id`) |
| "My recipes" list | Covered by UNIQUE (`user_id`, `name`) |
| Open a shared link | Covered by UNIQUE (`token_hash`) |
| Cleanup of expired share links | `share_links` on (`expires_at`) |
| Row-level security checks | Covered by `user_id` leading columns above; add `user_id` index on `runs` and `artifacts` only if query plans show need |

No other indexes until measured query performance shows a need.

## 15. Row-Level Security (Future)

- **Enabled on every user-owned table:** `projects`, `runs`, `artifacts`, `recipes`, `share_links`, and `users` (a user can see only their own row).
- **Policy for all of them:** a row is visible and writable only when its `user_id` (or `id` for `users`) equals the authenticated user identifier that the application sets for the database session at the start of each request. If it is not set, no rows are returned (deny by default).
- The application connects with a **limited database role** that is subject to these policies. It must not use an owner or superuser role for request handling. Migrations use a separate privileged role.
- **Share links** are the only public-read path. Public access goes through a single narrow database function that accepts a token, looks up its hash, checks expiry and revocation, and returns only the data needed for that shared report. The public path never receives general table access.
- Tests must prove isolation: user B cannot read, update or delete user A's rows by any table, and an unset user context returns nothing.

## 16. Constraints and Sensitive Data (Future)

- All checks listed in the tables above are enforced **in the database**, not only in application code.
- Dataset files and outputs live in private object storage, encrypted at rest, accessed through short-lived signed links issued after an authorization check.
- Sensitive content (Class A and B) is never stored in database columns. The database holds keys, counts, statuses and names the user chose.
- Account deletion removes the user's rows (cascade) and their objects. Backups containing that data expire on the backup retention schedule; the retention period must be documented in the privacy notice.
- Logging rules from Section 8 continue to apply: no dataset content in logs.

## 17. Migration and Seed Strategy (Future)

- All schema changes go through reviewed, ordered, reversible-where-possible migrations stored in the repository.
- Migrations run as a separate deployment step before the new application version starts; they must be backward compatible with the previous app version for one release (add first, remove later).
- No seed data except reference values already enforced by CHECK constraints. The bundled sample dataset remains an application asset, not a database record.
- **Migration from the MVP:** none required, because the MVP stores nothing persistently. Existing anonymous sessions simply continue to work and expire; saving to a project becomes an explicit new user action.

## 18. Backup and Recovery (Future)

| Topic | Approach |
|---|---|
| Database backups | Managed automated daily backups plus point-in-time recovery |
| Retention | Short and documented (for example 7 to 30 days) so deleted user data leaves backups on a known schedule. 🔶 **DECISION DB7:** choose the retention when this part is built |
| Object storage | Versioning off for datasets (deletion must be real); lifecycle rule to expire orphaned objects |
| Recovery test | A restore into a separate environment tested at least once before launch and at least every quarter |
| Recovery targets | **ASSUMPTION:** recovery point objective 24 hours, recovery time objective 4 hours; adjust when the product has accounts and paying users |
| Account deletion vs backups | Documented behavior: data is removed immediately from live systems and ages out of backups |

---

## 19. Decisions Requiring Your Approval (Summary)

| # | Decision | Assumption |
|---|---|---|
| DB1 | Relational database in MVP | None; file-based session storage (matches PRD D10 and ARCHITECTURE) |
| DB2 | Retention clock | Starts at upload and restarts when a job finishes; 60 minutes |
| DB3 | Empty/duplicate column names | Auto-renamed, with a warning shown |
| DB4 | Maximum columns | 300 |
| DB5 | Encryption at rest | Provided by the hosting platform |
| DB6 | Disk snapshots | Disabled for the data volume |
| DB7 | Backup retention (future only) | Decide when Part B is built |

---

## 20. Rules for the Coding Agent

1. Build **Part A only**. Do not create a database, an ORM, migrations, or any Part B table in the MVP.
2. Use the folder layout and documents in Sections 4 and 5 exactly; every document includes `schema_version`; all writes are atomic.
3. Never build a file path from client-supplied values. Resolve IDs only through the caller's session metadata.
4. Never log or persist Class A, B or C data outside the session folder (Section 8).
5. Keep one active dataset and one active job per session; replacing either deletes the previous data and outputs first.
6. Compute the quality score once per dataset (`quality_original`) and reuse it; do not duplicate stored values.
7. Isolation tests (second session cannot access first session's data, path traversal rejected, expired session returns nothing) are release blockers.
8. If a requirement conflicts across PRD.md, ARCHITECTURE.md and this document, stop and ask rather than assuming.
9. Do not change a 🔶 decision's assumption without owner approval.
