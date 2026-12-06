# PRD: Data Understanding Web App (working title: DataLens)

**Version:** 0.1 (Draft for approval)
**Status:** Source of truth for the coding agent. Items marked 🔶 **DECISION** need owner approval before build. Items marked **ASSUMPTION** are defaults and can be changed.

---

## 1. Problem, Value Proposition and Target Users

### 1.1 Problem
People who receive a raw dataset (CSV, Excel, JSON) often do not know what is in it, how clean it is, or how to analyze it. Existing tools either dump everything at once (profiling libraries), require coding skills, or require paid BI software. Users cannot easily choose only what they need, and they rarely learn how the results were produced.

### 1.2 Value Proposition
Upload a dataset, **choose only the services you need** (EDA, data cleaning, visualization, Excel dashboard), and receive a downloadable output with **plain-language explanations and the code used**, so users understand their data and learn how it was processed.

### 1.3 Target Users
🔶 **DECISION 1:** Confirm the primary user. **ASSUMPTION:** the primary user is a **beginner to intermediate data learner or junior analyst** who works with CSV/Excel files and is not an expert in Python. Secondary: small-business users with Excel data.

| User type | Need |
|---|---|
| Student / learner | Understand the data, see how cleaning is done, get code to learn from |
| Junior analyst | Save time on first-pass EDA and cleaning |
| Small-business user | Get a clean file and an Excel dashboard without coding |

---

## 2. Core User Journeys and User Stories

### 2.1 Primary Journey (Happy Path)
1. User opens the site and uploads a file.
2. System validates the file and shows a preview and column summary.
3. User selects the services they want (checkboxes).
4. If Data Cleaning is selected, user reviews suggested fixes and approves or skips each one.
5. User clicks **Generate**.
6. System runs only the selected modules and shows a progress state.
7. User views results on screen and downloads the outputs (report, cleaned data, Excel dashboard, code).

### 2.2 User Stories

**Upload and preview**
- As a user, I can upload a CSV, XLSX, XLS or JSON file so that I can analyze my data.
- As a user, I can see the first rows, row count, column count, and each column's type and missing count so that I know the file loaded correctly.
- As a user with an Excel file containing several sheets, I can choose which sheet to analyze.

**Option selection**
- As a user, I can tick only the services I need so that I am not given outputs I did not ask for.
- As a user, I can see a one-line description of each option before selecting it.

**EDA**
- As a user, I can get a summary of my data (shape, types, missing values, duplicates, basic statistics, distributions, correlations) so that I understand its structure.

**Data cleaning**
- As a user, I can see a list of suggested fixes (missing values, duplicates, wrong data types, outliers) and approve or skip each one so that I stay in control.
- As a user, I can read a short plain-language reason for each suggested fix so that I learn why it is recommended.
- As a user, I can download the cleaned dataset.

**Data quality score**
- As a user, I can see a 0-100 quality score for my data, and after cleaning I can see the new score so that I see the improvement.

**Visualization**
- As a user, I can get automatically generated charts suitable for my columns so that I can see patterns without choosing chart types myself.

**Excel dashboard**
- As a user, I can download an Excel file containing summary tables and charts of my data.

**Report and code**
- As a user, I can download a report (PDF) covering only the selected services.
- As a user, I can download the Python code that reproduces the steps I selected.

---

## 3. Features and Functional Requirements

Priority key: **P0** = MVP must-have, **P1** = MVP if time allows / next release, **P2** = later.

### 3.1 File Upload (P0)
- FR-1.1: Accept `.csv`, `.xlsx`, `.xls`, `.json`.
- FR-1.2: Reject unsupported formats with a clear message.
- FR-1.3: Enforce a maximum file size. **ASSUMPTION:** 25 MB and a maximum of 500,000 rows in MVP. 🔶 **DECISION 2:** Confirm limits.
- FR-1.4: For Excel files with multiple sheets, require the user to pick one sheet.
- FR-1.5: For JSON, support only flat or simply nested tabular structures (a list of records). Unsupported structures produce a clear error.
- FR-1.6: Detect CSV delimiter and encoding automatically where possible.

### 3.2 Data Preview and Column Summary (P0)
- FR-2.1: Show the first 10 rows, total rows, and total columns.
- FR-2.2: For each column show: detected type, missing count and percentage, unique value count.

### 3.3 Option Selection (P0)
- FR-3.1: Present these options as checkboxes: **EDA, Data Cleaning, Visualization, Excel Dashboard**.
- FR-3.2: Include an **Include Python code** toggle and an **Output format** selection for the report (PDF).
- FR-3.3: At least one option must be selected to enable **Generate**.
- FR-3.4: The system runs only the selected modules.
- FR-3.5: Where one option depends on another (for example, Excel Dashboard uses cleaned data if cleaning was selected), the system uses the dependency automatically and tells the user. It must not silently run extra user-facing modules.

### 3.4 EDA Module (P0)
- FR-4.1: Output dataset shape, column types, missing values, duplicate row count, summary statistics for numeric and categorical columns.
- FR-4.2: Output distribution information per column and a correlation summary for numeric columns.
- FR-4.3: Output short plain-language insights (for example, "Column X has 12% missing values").

### 3.5 Data Cleaning Module (P0)
- FR-5.1: Detect and propose fixes for: missing values, duplicate rows, incorrect data types, and outliers.
- FR-5.2: Each proposed fix shows: what will change, how many rows/cells are affected, a suggested method, and a plain-language reason ("Explain why").
- FR-5.3: The user can approve or skip each fix individually.
- FR-5.4: Only approved fixes are applied. The original uploaded data is never modified.
- FR-5.5: Output a cleaned dataset (CSV and XLSX download) and a log of applied fixes.
- FR-5.6: Show a before and after comparison (row count, missing values, duplicates, quality score).

### 3.6 Data Quality Score (P0)
- FR-6.1: Calculate a 0-100 score from these dimensions: completeness, uniqueness, validity (type consistency), and outlier share.
- FR-6.2: Show the score and a short breakdown by dimension.
- FR-6.3: If cleaning is run, show the score before and after.
- FR-6.4: The scoring formula must be documented in the app (a short "How is this calculated?" description). 🔶 **DECISION 3:** Approve the dimensions and equal weighting as the starting formula. **ASSUMPTION:** equal weights.

### 3.7 Visualization Module (P0)
- FR-7.1: Automatically generate charts based on column types (for example, histograms for numeric, bar charts for categorical, correlation heatmap for numeric pairs, line chart where a date column exists).
- FR-7.2: Cap the number of auto-generated charts to keep results readable. **ASSUMPTION:** maximum 12 charts in MVP.
- FR-7.3: Each chart has a title and a one-line plain-language caption.

### 3.8 Excel Dashboard Export (P0)
- FR-8.1: Generate an `.xlsx` file with: a summary sheet, a data sheet (cleaned data if available, otherwise original), and a charts sheet.
- FR-8.2: 🔶 **DECISION 4:** Should the dashboard use live Excel formulas for summary figures (editable by user) or static values? **ASSUMPTION:** live formulas for simple summaries (counts, sums, averages), static charts.

### 3.9 Report Export (P0)
- FR-9.1: Generate a PDF report that includes only the sections for selected options.
- FR-9.2: The report includes dataset name, generation date, and the quality score if calculated.
- FR-9.3: Other report formats (for example, HTML) are P1.

### 3.10 Code Export (P0)
- FR-10.1: When enabled, provide a downloadable Python script that reproduces the selected steps on the user's file.
- FR-10.2: The script contains only the steps the user selected and approved, with comments explaining each step.
- FR-10.3: The script must run on the original uploaded file without modification other than the file path.

### 3.11 Explain Why (P0)
- FR-11.1: Every cleaning action and quality-score deduction has a plain-language reason displayed in the UI and included in the report.
- 🔶 **DECISION 5:** **ASSUMPTION:** explanations are template-based (rule-driven text), not generated by an AI model, to keep cost and complexity low.

### 3.12 Features Not in MVP (see Section 10.2)
Feature engineering, visual table joiner, reusable cleaning recipes, sensitive-data detector, dataset comparison, time series tools, ML suggestions, natural-language questions, accounts and saved projects.

🔶 **DECISION 6:** Feature engineering was in the original idea. **ASSUMPTION:** it is deferred to P1 (after MVP) because it needs more user input and design. Confirm or move it into MVP.

🔶 **DECISION 7:** The visual table joiner is the most distinctive feature. **ASSUMPTION:** it is the first post-MVP release (P1), not in MVP. Confirm.

---

## 4. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Performance | Preview shown within 5 seconds for files up to the size limit. Generation for a 25 MB file completes within 60 seconds in normal conditions. Progress is visible during processing. |
| Scalability | MVP supports a small number of concurrent users. **ASSUMPTION:** 20 concurrent users. No distributed processing needed. |
| Reliability | A failure in one module must not prevent other selected modules from returning results; the failed module shows an error. |
| Security | HTTPS only. File type and size validated server-side. Uploaded files are never executed. Generated filenames are sanitized. |
| Privacy | Uploaded data is deleted automatically after the session ends or after a fixed retention period. **ASSUMPTION:** 1 hour after generation. Data is never used for any other purpose. A privacy notice is shown before upload. |
| Accessibility | Keyboard navigable, readable contrast, labels on all inputs. Target WCAG 2.1 AA for core screens. |
| Browser support | Latest two versions of Chrome, Edge, Firefox, Safari on desktop. Mobile is view-friendly but not optimized in MVP. |
| Usability | A first-time user can complete upload to download without instructions. |
| Maintainability | Each service (EDA, cleaning, visualization, dashboard, report, code export) is an independent module with the same input (a dataset plus options) and a consistent output structure, so new modules can be added without changing existing ones. |
| Observability | Basic error logging and a count of successful and failed generations. No logging of dataset contents. |
| Language | English only in MVP. |

---

## 5. Pages and Screens

1. **Home / Landing**: product explanation, upload entry point, privacy note, link to sample dataset.
2. **Upload**: drag-and-drop or file picker, accepted formats and size limit shown, sheet selector for Excel.
3. **Data Preview**: preview table, column summary, quality score preview (optional).
4. **Select Services**: checkboxes with descriptions, code toggle, Generate button.
5. **Cleaning Review** (only if Data Cleaning selected): list of suggested fixes with reasons, approve/skip per fix, summary of selected fixes.
6. **Processing**: progress indicator showing which module is running.
7. **Results**: tabs for each selected module (EDA, Cleaning, Visualizations, Dashboard preview, Quality score), with download buttons for each output.
8. **Error / Not Found**: generic error page and 404.
9. **Privacy and How Scoring Works**: static informational page.

🔶 **DECISION 8:** Should the sample dataset be included in MVP? **ASSUMPTION:** yes, one small sample file so users can try the site without uploading.

---

## 6. Roles and Permissions

**ASSUMPTION:** MVP has **no accounts or login.**

| Role | Access |
|---|---|
| Anonymous visitor | Can upload a file, select services, view results, and download outputs for their own current session only. |
| Developer / operator | Access to servers and logs (infrastructure level, not a product role). Cannot view user datasets through the product. |

Users can only access results generated in their own session. Results are not shareable by link in MVP.

🔶 **DECISION 9:** Confirm no login in MVP. Login and saved projects would add significant scope.

---

## 7. Data Requirements

### 7.1 Inputs
- User-uploaded files: CSV, XLSX, XLS, JSON (tabular).
- User choices: selected services, approved or skipped fixes, report format, code toggle.

### 7.2 Outputs (generated per session)
| Output | Format |
|---|---|
| EDA report | PDF (and on-screen) |
| Cleaned dataset | CSV and XLSX |
| Cleaning log | Included in report |
| Charts | On-screen and in report/dashboard |
| Excel dashboard | XLSX |
| Python code | `.py` file |

### 7.3 Data Handling
- Original files are stored temporarily and only for processing.
- Temporary files and outputs are deleted after the retention period.
- No user data is stored permanently in MVP. Therefore **no persistent database is required in MVP.** 🔶 **DECISION 10:** Confirm this; a database only becomes necessary with accounts, saved projects or recipes.
- Only anonymous usage counts (uploads, generations, errors) are stored. No dataset content in logs.

### 7.4 Data Quality Rules for Input
- File must have a header row. **ASSUMPTION:** the first row is the header. If not detected, show a warning.
- Empty files and files with a single column or no rows are rejected with a clear message.

---

## 8. Integrations

- **No third-party service integrations in MVP.** All processing runs within the application.
- **Libraries (internal dependencies):** data processing, charting, Excel generation, and PDF generation libraries. **ASSUMPTION:** Python-based backend with a web frontend. The coding agent may choose specific libraries but must keep the module structure in Section 4 (Maintainability). 🔶 **DECISION 11:** Confirm the Python backend; confirm whether to use Streamlit for speed or a React frontend with an API backend.
- **Not included:** AI/LLM APIs, cloud storage connectors (Google Drive, S3), authentication providers, payment.

---

## 9. Loading, Empty and Error States

### 9.1 Loading States
| Situation | Behavior |
|---|---|
| File uploading | Progress bar with percentage and a cancel option |
| Preview generating | Spinner with text "Reading your file…" |
| Generating results | Step list showing each selected module with status (waiting, running, done, failed) |
| Downloads preparing | Button shows loading state until the file is ready |

### 9.2 Empty States
| Situation | Behavior |
|---|---|
| No file uploaded yet | Prompt to upload, with sample dataset link |
| No services selected | Generate button disabled with hint "Select at least one option" |
| No issues found during cleaning | Message "No issues found. Your data looks clean." Skip the review step |
| No suitable columns for charts | Message explaining which column types are needed |
| No date column | Time-based charts are omitted silently with a note in results |

### 9.3 Error States
| Error | Message behavior |
|---|---|
| Unsupported file type | Clear message listing supported formats |
| File too large | Message stating the limit and the file's size |
| Corrupt or unreadable file | "We could not read this file" with a suggestion to check the format |
| Empty file / no rows | Message explaining the file has no data |
| Unsupported JSON structure | Message explaining that a list of records is expected |
| A module fails | That module shows an error; other modules still show results; user can retry |
| Processing timeout | Message with option to retry or try a smaller file |
| Download fails | Retry button |
| Session expired / files deleted | Message explaining data was removed for privacy, with a button to upload again |
| Unexpected server error | Generic message with a retry option; error logged without data contents |

All error messages must be written in plain language and say what the user can do next.

---

## 10. MVP Scope

### 10.1 In Scope
- Upload (CSV, XLSX, XLS, JSON) with preview and column summary
- Service selection screen
- EDA module with plain-language insights
- Data cleaning with approve/skip, Explain Why, and cleaned data download
- Data quality score (before and after)
- Auto visualization
- Excel dashboard export
- PDF report export (selected sections only)
- Python code export
- Sample dataset
- Privacy notice and automatic file deletion

### 10.2 Out of Scope (Not in MVP)
- User accounts, login, saved projects, history
- Share-by-link reports
- Feature engineering
- Visual table joiner (first post-MVP candidate)
- Reusable cleaning recipes
- Sensitive-data detection and masking
- Dataset comparison
- Time series forecasting
- ML model suggestions
- Natural-language questions or any AI/LLM features
- Drag-and-drop web dashboard builder
- Large-file (chunked) processing beyond stated limits
- Multi-language support
- Mobile-optimized layout
- Payments or plans
- Third-party integrations

---

## 11. Success Criteria

### 11.1 Functional Acceptance (MVP is complete when)
- A user can upload each supported file type and see a correct preview.
- Selecting any combination of the four services produces outputs only for the selected services.
- Cleaning applies only the fixes the user approved, and the original data is unchanged.
- The quality score is shown, and before/after scores differ appropriately when fixes are applied.
- The downloaded Excel dashboard opens without errors in Excel.
- The downloaded PDF contains only selected sections.
- The exported Python code runs on the original file and reproduces the cleaned dataset.
- Every cleaning action shows a plain-language reason.
- Errors in Section 9 display as specified.
- Uploaded data is deleted after the retention period.

### 11.2 Product Success Metrics (first 3 months after launch)
**ASSUMPTION:** targets are placeholders to be confirmed.
- 70% or more of upload sessions reach a successful download.
- Median time from upload to first download under 3 minutes.
- Generation success rate of 95% or higher.
- At least 30% of sessions select two or more services.
- Qualitative feedback from at least 10 test users, with most saying the explanations helped them understand their data.

---

## 12. Roadmap After MVP (for reference, not for build)

1. **Release 2:** Visual table joiner, feature engineering.
2. **Release 3:** Reusable cleaning recipes, sensitive-data detector, additional report formats.
3. **Later:** Accounts and saved projects, dataset comparison, time series tools, AI-assisted features.

---

## 13. Decisions Requiring Your Approval (Summary)

| # | Decision | Assumption |
|---|---|---|
| 1 | Primary target user | Beginner/junior analyst |
| 2 | File size and row limits | 25 MB, 500,000 rows |
| 3 | Quality score dimensions and weights | Four dimensions, equal weights |
| 4 | Excel dashboard formulas | Live formulas for simple summaries |
| 5 | Explain Why method | Template-based, no AI |
| 6 | Feature engineering timing | Post-MVP |
| 7 | Visual table joiner timing | First post-MVP release |
| 8 | Sample dataset in MVP | Yes |
| 9 | Login in MVP | No |
| 10 | Persistent database in MVP | None |
| 11 | Tech approach | Python backend; Streamlit vs React to be confirmed |

---

## 14. Rules for the Coding Agent
- Build only what is in Section 10.1. Do not add features from Section 10.2 or 12.
- Do not write permanent storage of user data.
- Keep each service as an independent module with a consistent input and output structure.
- If a requirement is unclear or conflicts with another, stop and ask rather than assuming.
- Do not change a 🔶 decision's assumption without owner approval.
