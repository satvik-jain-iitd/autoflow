# PBO / PBUC / TUC Master Mapping Sheet — v1.0

> Companion document for the `.xlsx` master mapping sheet.
> Format: xlsx with the columns below. Engine reads via pandas.


## Columns

| # | Column | Description | Example |
|---|---|---|---|
| 1 | PBO ID | `PBO-{N}` | `PBO-1` |
| 2 | PBO Name | Business outcome | `Increase Revenue` |
| 3 | PBUC ID | `{PBO ID}.{N}` | `PBO-1.1` |
| 4 | PBUC Name | Strategic capability | `Get more qualified leads` |
| 5 | TUC ID | `TUC-{PBUC ID}{letter}` | `TUC-1.1a` |
| 6 | TUC Description | Plain-language summary | `Scrape LinkedIn Sales Navigator → enrich → CRM → email sequence` |
| 7 | Trigger | How the workflow starts | `Webhook (Sales Nav export)` |
| 8 | Action Stack | Comma-separated node types | `HTTP, Set, IF, Email, Slack` |
| 9 | Data Schema Link | Link to WDD with field definitions | `docs/wdd_TUC-1.1a_v1.md` |
| 10 | Success Metric | Measurable pass criterion | `Email sent within 2 min of trigger` |
| 11 | Owner | Who is responsible | `Satvik` |
| 12 | Status | Current phase | `Designed` |
| 13 | Dev Hours Est | Estimated build time | `6` |
| 14 | Dev Hours Actual | Actual build time | `5` |
| 15 | Robustness Level | L1/L2/L3 | `L2` |
| 16 | Signed-off Date | When client approved | `2026-05-20` |

## Allowed Status Values

`Draft` → `Designed` → `Built` → `Deployed` → `Live` → `Deprecated`

## Usage

- **Engine reads**: `pandas.read_excel()` → validates column presence → feeds TUC generator
- **Status changes**: drive bd issue auto-creation via Aurora bot
- **Client view**: export as read-only PDF for client sign-off sessions


_Template file: `autoflow_core/templates/00_engine_standards/pbo_pbuc_tuc_mapping_sheet_v1.xlsx`_
_Last validated against engine v9 — 2026-05-19_
