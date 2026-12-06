# DESIGN.md: DataLens (working title)

**Version:** 0.1 (Draft for approval)
**Depends on:** PRD.md v0.1 (product source of truth)
**Purpose:** Single source of truth for visual design and UX. The coding agent must use the tokens, components and rules here instead of inventing one-off styling.

Items marked 🔶 **DECISION** need owner approval. Items marked **ASSUMPTION** are defaults that can be changed.

---

## 1. Visual Direction and Design Principles

### 1.1 Direction: "The analyst's notebook"
The product helps people understand data and learn how it was processed. The look should feel like a clean, well-kept notebook or printed report: calm, readable, trustworthy, and focused on the user's data. Not a flashy dashboard.

- Warm off-white "paper" surfaces, dark "ink" text, one accent color used sparingly.
- Data is the hero. Interface chrome stays quiet.
- Explanations ("Explain why") are a first-class visual element, not fine print.

### 1.2 Design Principles
1. **Data first, chrome second.** Tables, scores and charts get the space and contrast. Panels, borders and shadows stay minimal.
2. **Explain, don't just show.** Every result and every suggested fix has a plain-language reason next to it.
3. **User stays in control.** Nothing runs or changes data without a visible choice. Approve/skip is always explicit.
4. **One clear next step.** Each screen has exactly one primary action.
5. **Calm and honest.** No celebratory animations, fake urgency or marketing tone inside the tool. Say what happened and what to do next.
6. **Consistency over novelty.** Reuse the same component for the same job everywhere.

### 1.3 What to Avoid (explicitly)
- Purple/blue gradient backgrounds, glassmorphism, glowing effects, floating blobs.
- Decorative illustrations, stock imagery, emoji as UI icons.
- Hero sections with oversized marketing claims inside the tool screens.
- Card-in-card-in-card nesting and heavy drop shadows.
- Colored backgrounds on every section. Color must carry meaning.
- Animated counters, confetti, or bouncing elements.

---

## 2. Colors

All colors are tokens. Components reference token names, never raw values. Names below are the contract; hex values are the defaults.

### 2.1 Neutrals ("paper and ink")
| Token | Value | Use |
|---|---|---|
| `surface-page` | #F7F5F0 | Page background |
| `surface-raised` | #FFFFFF | Tables, panels, inputs, modals |
| `surface-sunken` | #EFEBE3 | Table headers, code blocks, hovered rows, empty-state areas |
| `border-subtle` | #E0DACE | Dividers, table lines |
| `border-strong` | #B9B0A0 | Input borders, focused-adjacent outlines |
| `ink-primary` | #1F1D1A | Body and headings |
| `ink-secondary` | #55504A | Descriptions, captions |
| `ink-muted` | #7A746B | Placeholders, disabled text (never for essential info) |

### 2.2 Accent (one only)
| Token | Value | Use |
|---|---|---|
| `accent` | #0F5C5A (deep teal) | Primary buttons, links, selected states, focus ring, active tab |
| `accent-hover` | #0B4745 | Hover on accent elements |
| `accent-tint` | #DCEBEA | Selected row/option background, subtle highlights |
| `on-accent` | #FFFFFF | Text on accent |

🔶 **DECISION D1:** Teal accent is my default to avoid the purple/blue SaaS look. Confirm or provide a brand color.

### 2.3 Status colors (meaning only, never decoration)
| Token | Value | Tint (backgrounds) | Use |
|---|---|---|---|
| `status-success` | #2F6B3A | #E3F0E4 | Done, approved, score improved |
| `status-warning` | #8A5A00 | #FBEFD3 | Caution, data issue found, large file warning |
| `status-error` | #A8321F | #F9E0DB | Failed, blocking errors |
| `status-info` | #2D5A8A | #E1EBF5 | Neutral notices (e.g., "using cleaned data") |

Rules:
- Status is never conveyed by color alone. Always pair with an icon and text label.
- All text/background pairs must meet contrast targets in Section 9.

### 2.4 Quality score colors
The score (0-100) uses a three-band scale with text labels, not a rainbow gradient.
| Band | Range | Token | Label |
|---|---|---|---|
| Good | 80-100 | `status-success` | "Good" |
| Needs attention | 50-79 | `status-warning` | "Needs attention" |
| Poor | 0-49 | `status-error` | "Poor" |

🔶 **DECISION D2:** Confirm band thresholds (80 / 50). **ASSUMPTION:** as shown.

### 2.5 Chart palette
- Categorical series: use a fixed ordered set of 6 colors, distinguishable under color-blindness, starting with `accent`. Define once in a shared chart palette token list and reuse in the web charts, the PDF and the Excel dashboard so all outputs look consistent.
- Single-series charts use `accent`.
- Correlation heatmap uses a diverging scale (two hues with a neutral midpoint), with values printed in cells so color is not the only carrier of meaning.
- Charts never use more than 6 colors; group the rest as "Other".

---

## 2A. Dark Mode
**Out of scope for MVP.** ASSUMPTION: light theme only. Tokens are named by role so a dark theme can be added later without changing components.

---

## 3. Typography

### 3.1 Typefaces
| Role | Family | Fallback | Use |
|---|---|---|---|
| Headings and score numerals | Source Serif 4 | Georgia, serif | Page titles, section titles, score number |
| Interface and body | IBM Plex Sans | system sans-serif | Everything else |
| Data and code | IBM Plex Mono | system monospace | Code blocks, column names, cell values in previews |

Rules:
- Use exactly these three families. No additional fonts.
- Column names and values from the user's data are shown in the mono family so users can distinguish "their data" from "our interface text".
- Numbers in tables use tabular (fixed-width) figures and are right-aligned.

🔶 **DECISION D3:** Fonts are free and open-source. Confirm, or replace with a brand font.

### 3.2 Type Scale
| Token | Size / line height | Weight | Use |
|---|---|---|---|
| `display` | 40 / 48 px | Serif, 600 | Landing headline only |
| `h1` | 30 / 38 px | Serif, 600 | Page titles |
| `h2` | 22 / 30 px | Serif, 600 | Section titles |
| `h3` | 17 / 24 px | Sans, 600 | Sub-section, card titles |
| `body` | 15 / 24 px | Sans, 400 | Default text |
| `body-strong` | 15 / 24 px | Sans, 600 | Emphasis, labels |
| `small` | 13 / 20 px | Sans, 400 | Captions, helper text, table metadata |
| `mono` | 13 / 20 px | Mono, 400 | Data values, code |
| `score` | 56 / 60 px | Serif, 600 | Quality score number |

Rules:
- Minimum text size is 13 px. Nothing smaller.
- Maximum line length for reading text (explanations, insights): about 70 characters.
- Sentence case for all headings, buttons and labels. No all-caps except tiny status badges, if needed.
- Do not use italics for long passages. Use bold sparingly for emphasis.

---

## 4. Spacing and Layout System

### 4.1 Spacing scale (base unit 4 px)
| Token | Value |
|---|---|
| `space-1` | 4 px |
| `space-2` | 8 px |
| `space-3` | 12 px |
| `space-4` | 16 px |
| `space-5` | 24 px |
| `space-6` | 32 px |
| `space-7` | 48 px |
| `space-8` | 64 px |

Rules:
- Only these values are used for padding, margins and gaps.
- Related items: `space-2` to `space-3`. Groups within a section: `space-4` to `space-5`. Between sections: `space-6` to `space-7`.

### 4.2 Layout grid
- Desktop: 12-column grid, 24 px gutters, content max width 1120 px, centered.
- Reading-focused screens (Upload, Select Services, Cleaning Review, Privacy): single column, max width 760 px, centered.
- Results screen: full 1120 px width to give tables and charts room.
- Page side padding: 24 px (desktop), 16 px (mobile).

### 4.3 Shape, borders, elevation
- Corner radius: 6 px for inputs, buttons, badges; 8 px for panels and modals. No pill-shaped buttons.
- Separation by 1 px `border-subtle` lines first, background change second. Shadows only on overlays (modals, dropdowns): one soft shadow level.
- No gradients anywhere in the interface.

### 4.4 Iconography
- One outline icon set, 20 px default, 16 px inline with small text, 1.5 px stroke.
- Icons always accompany text for status and actions, except universally understood ones (close, expand) which still need accessible labels.

---

## 5. Reusable Components

Every component below has states: default, hover, focus, active, disabled, and (where relevant) loading, error. States are defined once here and reused.

### 5.1 Buttons
| Type | Look | Use |
|---|---|---|
| Primary | `accent` fill, `on-accent` text | One per screen: Upload, Continue, Generate |
| Secondary | `surface-raised`, `border-strong` outline, `ink-primary` text | Back, Skip all, alternative actions |
| Tertiary / link | Text only in `accent`, underline on hover | Inline actions, "How is this calculated?" |
| Destructive | `status-error` text/outline only (never filled in MVP) | Remove file, Start over |

Rules:
- Height 40 px (default), 32 px (compact, inside tables/lists).
- Minimum click target 40 px on desktop, 44 px on touch.
- Loading state: label stays, spinner replaces the left icon, button disabled, width does not change.
- Disabled primary shows reason nearby in helper text (for example, "Select at least one option").

### 5.2 Form controls
- **Text/select inputs:** 40 px height, `surface-raised`, 1 px `border-strong`. Label always visible above the field (no placeholder-as-label). Helper text below in `small`.
- **Checkbox and radio:** 20 px control, label to the right, whole row clickable.
- **Toggle:** used only for on/off settings (for example, "Include Python code"), with visible On/Off text.
- **File drop zone:** see 5.4.
- **Validation:** inline message below the field with error icon and text. Error text uses `status-error`; border changes to `status-error`. Messages state the problem and the fix.

### 5.3 Service option card (selection screen)
A selectable row-card for EDA, Data Cleaning, Visualization, Excel Dashboard.
- Contains: checkbox, service name (`h3`), one-line description, and a small "You'll get:" list of outputs (for example, "PDF report section, on-screen summary").
- Selected: `accent-tint` background and `accent` border (2 px). Unselected: `surface-raised`, `border-subtle`.
- If a service depends on another (PRD FR-3.5), show an `status-info` note inside the card: "Will use cleaned data because Data Cleaning is selected."
- Cards are stacked in one column (not a decorative grid) so descriptions stay readable.

### 5.4 File drop zone
- Large dashed-border area (`border-strong`), `surface-sunken` on drag-over with `accent` border.
- Contents: "Drag a file here or choose a file", accepted formats and size limit (for example, ".csv, .xlsx, .xls, .json, up to 25 MB").
- States: idle, drag-over, uploading (progress bar with percentage and Cancel), uploaded (file name, size, Replace link), error (inline message below the zone).
- Keyboard accessible: the zone is also a button that opens the file picker.

### 5.5 Data table (preview, results, cleaning log)
- Header row on `surface-sunken`, 13 px semibold, sticky on vertical scroll.
- Row height 40 px (default), 32 px (compact). Row dividers only (no vertical lines unless needed for wide tables).
- Numeric columns right-aligned; text left-aligned; data values in mono.
- Missing values shown as a visible muted marker (for example, "empty") rather than a blank cell.
- Horizontal scroll inside the table container; the page itself never scrolls sideways.
- Column header can show a small type badge (number, text, date, category).
- Preview shows the first 10 rows (per PRD). Long text truncates with an ellipsis and full value in a tooltip.

### 5.6 Column summary list
One row per column: name (mono), type badge, missing percentage with a thin inline bar, unique count. Rows with more than a defined missing share get a `status-warning` icon with a text label (not color alone).

### 5.7 Quality score block
- Large score numeral (`score`) with "/ 100" in `small`, the band label, and one-sentence summary.
- Below: breakdown by dimension (completeness, uniqueness, validity, outliers) as labeled horizontal bars with numeric values.
- Before/after variant: two scores side by side with an arrow and the change (for example, "+14"). Improvement is shown with `status-success` text plus the "+" sign; decrease with the minus sign and `status-warning`.
- Always includes a "How is this calculated?" tertiary link that opens the explanation panel.

### 5.8 Fix card (cleaning review)
The most important component for the product's learning value.
- Header: issue title (for example, "Missing values in Age") and an affected count (for example, "37 cells, 12%").
- Body: "What will change" (one sentence), "Suggested method" (selectable if more than one, for example, median / mean / remove rows), "Why we suggest this" (plain-language reason, `body` size, visually distinct with a left accent bar).
- Footer: two-option segmented control **Apply** / **Skip**. Default state is **undecided**; the user must choose or use "Apply all suggested" / "Skip all".
- Decided state: Apply = `status-success` indicator + text; Skip = `ink-muted` indicator + text. Both reversible until Generate.
- Optional expandable "Preview change" showing 3 example before/after values.

### 5.9 Explain-why callout
Reusable inline block for any explanation (cleaning, score deductions, chart captions, insights): 3 px `accent` left border, `surface-sunken` background, small "Why" label, `body` text, max 2-3 sentences.

### 5.10 Charts
- Each chart sits in a bordered panel with title (`h3`), one-line caption (`small`, `ink-secondary`), and the chart.
- Axes labeled with units; no 3D, no gradients, no decorative shadows.
- Direct labels where possible; legends only for multi-series.
- Hover tooltips show exact values; the chart's underlying key numbers are also available as a text summary for accessibility.
- Same chart styling and palette in web, PDF and Excel outputs.

### 5.11 Tabs (results)
- Horizontal tabs, text labels, `accent` underline (3 px) on the active tab. One tab per selected service only (unselected services have no tab).
- Tabs show a status icon when a module failed.
- Keyboard: arrow keys move between tabs.

### 5.12 Progress stepper (flow progress)
- Horizontal on desktop, compact "Step 2 of 5: Select services" on mobile.
- Steps: Upload, Preview, Select services, Review fixes (only shown if cleaning selected), Results.
- Completed steps are clickable to go back (with a warning if it would discard decisions).

### 5.13 Status badge
Small label with icon and text: Waiting, Running, Done, Failed, Skipped, Applied. Not clickable.

### 5.14 Download item
A row with file name, type icon, size, and a Download button (secondary). Primary download of the screen (for example, "Download all") is the single primary button.

### 5.15 Code block
- `surface-sunken` background, mono font, line numbers optional, horizontal scroll, "Copy" button top right with a "Copied" confirmation (text change, not animation).

### 5.16 Alerts / inline notices
- Full-width block with icon, bold title, one or two lines of text, and an optional action link.
- Types: info, success, warning, error. Use the status color tint for background and the status color for the icon and border-left (3 px).

### 5.17 Modal / dialog
- Used only for confirmations (for example, Start over, leaving with unsaved decisions) and the "How is this calculated?" panel (may be a side panel).
- Focus is trapped while open; Esc closes; initial focus on the least destructive action; max width 480 px.

### 5.18 Toast
- Used sparingly for confirmations of non-critical actions (for example, "Code copied"). Auto-dismiss after 4 seconds, with announced text for screen readers. Errors never use toasts; they use inline notices.

### 5.19 Tooltip
- For supplementary hints only; essential information is never hidden in tooltips. Appears on hover and keyboard focus.

---

## 6. Navigation and Forms

### 6.1 Navigation model
- **Linear flow, not a menu-heavy app.** The main path is Upload → Preview → Select services → (Review fixes) → Results.
- **Top bar (all screens):** product name (links to Home), plus links: "Sample data", "How scoring works", "Privacy". No login, no user avatar (PRD: no accounts).
- **Flow progress stepper** below the top bar on flow screens (Section 5.12).
- **Back** is a secondary button on the left of the action row; the primary action is on the right.
- Browser back button must work and return to the previous step without losing choices made in the session.
- Footer: privacy note and data-deletion statement on every page.

### 6.2 Action row pattern
Bottom of every flow screen: Back (secondary) on the left, primary action on the right. On mobile, the action row is stacked with the primary action on top. The action row is fixed to the bottom of the viewport only on the Cleaning Review screen (long list).

### 6.3 Form rules
1. One column of fields; groups separated by `space-5`.
2. Labels above fields, always visible.
3. Required means required: avoid optional fields where possible. Mark optional fields with "(optional)" text.
4. Validate on submit and on blur; do not show errors while the user is still typing.
5. On error, move focus to the first invalid field or to the error summary; the message text is read by assistive tech.
6. Defaults must be safe and sensible: "Include Python code" default is off; report format default is PDF. 🔶 **DECISION D4:** Confirm code toggle default (off).
7. Never clear the user's choices on error.

### 6.4 Excel sheet selector
- Appears only after an Excel file with multiple sheets is uploaded: a radio list of sheet names with row counts. Required before continuing.

### 6.5 Select services form
- Four service option cards, then an "Output settings" group: Include Python code (toggle), report format (PDF, fixed single option in MVP, shown as read-only text rather than a dropdown with one choice).
- A summary line above the Generate button: "You selected: EDA, Visualization. You will get: PDF report, charts." Generate is disabled until at least one service is selected, with helper text.

---

## 7. Loading, Empty and Error States

These implement PRD Section 9. All states use the shared components and tone below.

### 7.1 Tone and writing rules
- Plain language, no jargon, no blame, no exclamation marks.
- Structure of every error: what happened, why (if known), what to do next.
- Example pattern: "We couldn't read this file. It may be damaged or in an unsupported format. Try saving it as CSV and uploading again."

### 7.2 Loading states
| Situation | Pattern |
|---|---|
| File uploading | Drop zone shows progress bar with percentage and Cancel. |
| Reading file / generating preview | Inline spinner with "Reading your file…" in the preview area, with table skeleton (grey rows) beneath. |
| Generating results | Processing screen with a vertical list of selected modules, each with a status badge (Waiting / Running / Done / Failed). Overall text: "Working on your selected options." No fake percentage unless real progress is known. |
| Preparing a download | Download button enters its loading state until the file is ready. |
| Slow operations (over 10 seconds) | Add reassurance line: "Larger files can take up to a minute." |

Rules:
- Use skeletons for tables and charts (shape of the content), spinners only for short, unknown waits and buttons.
- Never block the whole page with a spinner; show the page structure and load into it.
- User may cancel uploads. Cancelling processing returns to Select services with choices preserved.

### 7.3 Empty states
Centered within the component area, `surface-sunken` background, one line of text, one action. No illustrations.
| Situation | Content |
|---|---|
| No file uploaded | "Upload a file to get started." with Upload button and "Try a sample dataset" link. |
| No services selected | Generate disabled; helper text "Select at least one option." |
| No issues found in cleaning | Success notice: "No issues found. Your data looks clean." Skip Cleaning Review and continue to results. |
| No suitable columns for charts | "We couldn't create charts because the data has no numeric or category columns." |
| No date column | Note under charts: "Time-based charts were skipped because no date column was found." (info notice) |

### 7.4 Error states
| Error | Placement and pattern |
|---|---|
| Unsupported file type | Inline error under the drop zone, listing supported formats. |
| File too large | Inline error under the drop zone with the limit and the file's size. |
| Corrupt/unreadable file | Inline error under the drop zone with next step. |
| Empty file / no rows | Inline error with explanation that the file has no data. |
| Unsupported JSON structure | Inline error explaining a list of records is expected, plus a small example description (text only). |
| A module fails | The tab for that module shows an error notice with a Retry button; other tabs unaffected. Failed status badge in the processing list. |
| Processing timeout | Error notice with Retry and "Try a smaller file". |
| Download fails | Inline error beside the download item with Retry. |
| Session expired / files deleted | Full-page notice: "Your data was removed for privacy." with an Upload again button. |
| Unexpected server error | Error page: plain message, Retry button, "Back to home" link. Error logged without data contents. |
| 404 | Short message and "Go to home" button. |

Rules:
- Blocking errors appear next to what failed; page-level errors appear in a notice at the top of the content area and receive focus.
- Error color is never the only signal (icon and text always).

---

## 8. Interactions and Animations

### 8.1 Principles
- Motion must explain a change of state, never decorate.
- Default to fast and quiet.

### 8.2 Motion tokens
| Token | Duration | Use |
|---|---|---|
| `motion-fast` | 120 ms | Hover, focus, toggle, button states |
| `motion-base` | 200 ms | Expand/collapse, tab change, notice appearance |
| `motion-slow` | 300 ms | Modal/panel open |

- Easing: standard ease-out for entering, ease-in for exiting. One easing family everywhere.
- Allowed: fade, short slide (8-12 px) for notices and panels, height transition for expand/collapse, progress bar width.
- Not allowed: bounce, parallax, looping decorative animations, number count-up for the quality score.
- **Reduced motion:** when the user's system requests reduced motion, remove slides and height animations; use instant state changes or simple fades only.

### 8.3 Interaction patterns
- **Hover:** subtle background change (`surface-sunken`) on rows and secondary buttons; `accent-hover` on accent elements. Never the only affordance for an action (must work with keyboard and touch).
- **Focus:** visible focus ring on every interactive element (see Section 10).
- **Selection:** selecting a service card toggles immediately with `motion-fast` color change.
- **Apply/Skip on fix cards:** instant state change; the summary count at the top updates ("5 applied, 2 skipped, 1 undecided").
- **Drag-and-drop upload:** drop zone highlights on drag-over; invalid file types rejected with an error after drop.
- **Copy to clipboard:** button text changes to "Copied" for 2 seconds.
- **Confirmations:** required only for destructive or data-losing actions (Start over, leaving the Review with decisions made).
- **Results update:** when generation finishes, the first available tab is selected and focus moves to the results heading; screen readers are told that results are ready.
- **Undo:** not needed in MVP; decisions on the Review screen are reversible until Generate.

---

## 9. Accessibility Requirements (target: WCAG 2.1 AA)

### 9.1 Color and contrast
- Body text on any background: contrast ratio at least 4.5:1. Large text (24 px, or 19 px bold) and UI component boundaries: at least 3:1.
- `ink-muted` is only for non-essential text, such as placeholders and disabled states.
- Verify all status text/tint pairs meet the ratio before release. If a default token fails, adjust the token, not the rule.
- Information is never conveyed by color alone (status icons and text, chart patterns or direct labels, heatmap cell values).

### 9.2 Keyboard
- Every interactive element is reachable and operable by keyboard, in a logical order matching the visual order.
- No keyboard traps; modals trap focus only while open and return focus to the trigger when closed.
- Tabs use arrow keys; segmented control (Apply/Skip) uses arrow keys; the drop zone is operable with Enter/Space.
- A "Skip to main content" link is the first focusable element on every page.

### 9.3 Focus visibility
- A 3 px `accent` focus ring with a 2 px offset (and a light outline for contrast on accent backgrounds), on all interactive elements. Never removed without replacement.

### 9.4 Screen readers and semantics
- Use proper semantic structure: one `h1` per page, headings in order, landmarks (header, nav, main, footer).
- All form fields have programmatically linked labels and helper/error text.
- Status changes (upload progress, module status, errors, results ready) are announced through polite live regions; errors are announced assertively.
- Tables use proper header associations; large preview tables include a caption stating what they show.
- Charts have a text alternative: a short description plus the key numbers available in a table or list.
- Icons that carry meaning have text labels; decorative icons are hidden from assistive tech.

### 9.5 Content and interaction
- Target size at least 40 px (44 px on touch).
- Do not use time limits on user actions. The data retention period is stated plainly, and a warning appears before data is deleted if the user is still on the page. **ASSUMPTION:** warning at 10 minutes before deletion.
- Support browser zoom to 200% and text resizing without loss of content or function.
- Respect reduced-motion and, where supported, high-contrast preferences.
- Language is declared (English).

### 9.6 Testing requirement
Before MVP sign-off: keyboard-only walkthrough of the full flow, screen-reader check of Upload, Select services, Cleaning Review and Results, and an automated accessibility scan on all screens.

---

## 10. Responsive Behavior

**ASSUMPTION (aligned with PRD):** desktop-first. Mobile is readable and functional but not optimized in MVP; no feature is removed on smaller screens.

### 10.1 Breakpoints
| Name | Width | Behavior |
|---|---|---|
| Mobile | below 640 px | Single column, stacked action row, compact stepper |
| Tablet | 640-1023 px | Single column, wider content, tables scroll horizontally |
| Desktop | 1024 px and above | Full layout as specified |

### 10.2 Rules
- Layout is fluid within breakpoints; content width never exceeds the maximum widths in Section 4.2.
- Tables and code blocks scroll horizontally inside their container; the page never scrolls sideways.
- Results tabs become a horizontally scrollable tab strip on small screens.
- Charts resize to container width; on mobile, charts stack one per row with larger text for labels.
- Fix cards stack their content vertically; Apply/Skip control becomes full width.
- Action rows stack: primary action first (top), secondary below.
- Drag-and-drop text changes to "Choose a file" on touch devices; drop-zone remains tappable.
- Minimum supported viewport width: 360 px.
- Dashboard preview in the Results screen shows a simplified summary on mobile with a note that the full dashboard is in the downloaded Excel file.

---

## 11. Page-Level Layout Guidance

Screens match PRD Section 5. All pages share: top bar, content area, footer.

### 11.1 Home / Landing
- Layout: single column, max 760 px, left-aligned text (not centered marketing layout).
- Order: `display` headline stating the value ("Understand your data, and learn how it was cleaned."), 2-line explanation, primary **Upload a file** button, secondary **Try a sample dataset**, then a short 4-item list of what you can choose (EDA, cleaning, visualization, Excel dashboard), then the privacy note ("Your file is deleted automatically after 1 hour.").
- No hero image, no testimonials, no pricing.

### 11.2 Upload
- Single column, 760 px. `h1` "Upload your data". Drop zone as the dominant element. Below it: accepted formats, size limit, short privacy note.
- Excel sheet selector appears below the drop zone once a multi-sheet file is detected.
- Primary action: **Continue** (disabled until a valid file is loaded).

### 11.3 Data Preview
- Full width (up to 1120 px). Top: file name, row count, column count in a compact summary line. Then the data table (first 10 rows), then the column summary list.
- Optional quality score preview in a side panel on desktop (stacked below on mobile). 🔶 **DECISION D5:** PRD marks the preview score as optional. **ASSUMPTION:** show it here, since it motivates the cleaning option. Confirm.
- Primary action: **Choose what you need**.

### 11.4 Select Services
- Single column, 760 px. `h1` "What do you want to do with this data?". Four service option cards, then Output settings, then summary line, then action row (Back, Generate or Continue to review).
- If Data Cleaning is selected, the primary button reads **Review suggested fixes**; otherwise **Generate**.

### 11.5 Cleaning Review
- Single column, 760 px, with a sticky summary bar at the top: counts of applied/skipped/undecided, "Apply all suggested" and "Skip all" tertiary actions.
- List of fix cards ordered by impact (largest affected count first), grouped by issue type (missing values, duplicates, types, outliers) with `h2` group headings.
- Sticky bottom action row: Back, **Generate**. Generate is enabled even with undecided items; undecided items are treated as skipped, with a text note saying so. 🔶 **DECISION D6:** Confirm that undecided = skipped (safer for data integrity).
- If no issues are found, this screen is skipped (see empty states).

### 11.6 Processing
- Single column, narrow (560 px) centered block. `h1` "Working on your data". Module list with status badges. Cancel (secondary).
- Auto-advances to Results when all modules finish (or fail).

### 11.7 Results
- Full width (1120 px). Header: dataset name, generation date, and a **Download all** primary button (zip of generated outputs) plus per-item downloads in the Downloads panel. 🔶 **DECISION D7:** "Download all as a zip" is not in the PRD. Confirm or remove.
- Tabs for selected modules only:
  - **EDA:** insights list first (Explain-why callouts), then summary tables, distributions, correlation summary.
  - **Cleaning:** before/after score block, applied-fixes log table (each with its reason), cleaned data download.
  - **Visualizations:** chart panels in a two-column grid on desktop (one on mobile), max 12.
  - **Dashboard:** short description of what the Excel file contains, a simple preview of the summary sheet, and the download button.
  - **Quality score:** score block with breakdown and "How is this calculated?".
- Downloads panel: persistent area (right column on desktop, below tabs on mobile) listing every available output as a download item (report PDF, cleaned CSV and XLSX, Excel dashboard, Python code).
- Footer note: "Files will be deleted at [time]."

### 11.8 Error / Not Found
- Single column, 560 px. Plain heading, one-sentence explanation, primary action (Retry or Go to home). Error reference code shown in small text only if it exists (no dataset contents).

### 11.9 Privacy and How Scoring Works
- Single column, 760 px, long-form reading layout: `h1`, `h2` sections, short paragraphs.
- Scoring page: lists each dimension, how it is calculated in plain language, and one worked example. Content must match the actual formula (PRD FR-6.4).

---

## 12. Content and Microcopy Guidelines

- Name things by what users get: "Data cleaning", "Excel dashboard", not internal module names.
- Button labels are verbs: Upload, Continue, Review suggested fixes, Generate, Download.
- Use "your data" and "your file", not "the dataset", in user-facing text.
- Explanations (Explain why) follow the pattern: observation, then reason, then effect. Example: "Age has 12% missing values. Because the values are skewed, we suggest filling with the median, which is not distorted by extreme ages."
- Numbers: show counts and percentages together; use thousands separators; keep decimals to 1 place for percentages.
- Dates in an unambiguous format (for example, 5 Dec 2026).
- English only (per PRD).

---

## 13. Consistency Rules for the Coding Agent

1. Use only tokens defined here (colors, type, spacing, radius, motion). No raw values in components.
2. Build each component once (Section 5) and reuse it. Do not create near-duplicates.
3. Every screen has one primary action, located per Section 6.2.
4. Every data-dependent area must implement loading, empty and error states from Section 7.
5. Every status must have an icon and text, not color alone.
6. Do not add decoration, imagery, gradients, dark mode or animations beyond Section 8.
7. Meet the accessibility requirements in Section 9 before a screen is considered done.
8. If a needed pattern is not defined here, extend an existing component and flag it for review instead of inventing a new style.
9. Do not change a 🔶 decision's assumption without owner approval.

---

## 14. Decisions Requiring Your Approval (Summary)

| # | Decision | Assumption |
|---|---|---|
| D1 | Accent color | Deep teal #0F5C5A |
| D2 | Quality score band thresholds | Good 80+, Needs attention 50-79, Poor below 50 |
| D3 | Typefaces | Source Serif 4, IBM Plex Sans, IBM Plex Mono |
| D4 | "Include Python code" default | Off |
| D5 | Quality score preview on Data Preview screen | Shown |
| D6 | Undecided fixes at Generate | Treated as skipped |
| D7 | "Download all" zip (not in PRD) | Include, or remove if you prefer strict PRD scope |
| D8 | Dark mode | Not in MVP |
