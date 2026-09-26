# DATA_MODEL.md — Miraya Media House

This document serves as the **Verified Source of Truth** for the MongoDB data layer in the AutoFlow system.

**Last Verified**: 2026-06-06
**Database**: `autoflow` (MongoDB Native on Oracle VM)

---

## 1. Collection Registry

| Collection | Count | Key Fields | Primary Writer | Primary Reader |
|:---|:---|:---|:---|:---|
| `scout_leads` | **1 (EMPTY)** | `url`, `name`, `fit_score`, `status`, `scouted_at` | Scout India/US, LinkedIn Discovery | Outreach Draft Gen (R2) |
| `lead_raw` | 32,309 | `source`, `external_id`, `url`, `published_at`, `captured_at` | Inc42, HN + ProductHunt | — |
| `drafts` | 35 | `lead_ref`, `subject`, `body`, `model`, `status`, `captured_at` | Outreach Draft Gen (R2) | Weekly KPI, Daily Dashboard |
| `aurora_conversations` | 3 | `chat_id`, `user_name`, `inbound_text`, `intent`, `captured_at` | Aurora Router (R0) | Weekly KPI, Dashboard |
| `email_raw` | 34 | `from_email`, `subject`, `text`, `message_id`, `captured_at` | Inbound Email Poll | Reply Tracker (R3) |
| `creators` | 38 | `creator_id`, `name`, `niche`, `embedding`, `embedded_at` | Creator Embeddings, Creator Roster Import | Brand Match (TUC2.2b) |
| `creator_raw` | 21 | `handle`, `platform`, `niche`, `followers`, `captured_at` | Creator Roster Import | — |
| `pitch_outlines` | 25 | `pitch_id`, `brand_name`, `brief`, `pitch_markdown`, `captured_at` | Pitch Outline Gen | — |
| `linkedin_captures` | 187 | `name`, `url`, `headline`, `captured_at`, `source` | LinkedIn CSV Ingest | — |
| `obs_events` | 1 | `tuc_id`, `client_code`, `event`, `status`, `ts` | Observability Logger | Daily Dashboard |
| `node_library` | 925 | `node`, `n8n_name`, `parameters`, `crawled_at` | `mass_crawler_v4.py` | `generator.py` |
| `e2e_test` | 5 | (Internal test objects) | Test Scripts | — |

---

## 2. Core Schemas (Key Fields - Not Exhaustive)

### `scout_leads` (Money-Path Entry)
Used to store leads discovered via SerpAPI/News that are ready for draft generation.
- `_id`: ObjectID
- `url`: String (Unique index, LinkedIn Profile URL)
- `name`: String
- `headline`: String (Professional headline/snippet)
- `company_name`: String (Extracted or blank)
- `fit_score`: Number (0-10, threshold 7 for R2)
- `source`: String (`serpapi-scout`, `serpapi-scout-us`)
- `status`: String (`new` (verified))
- `drafted`: Boolean (Default: `false`)
- `scouted_at`: ISO Date String

### `aurora_conversations` (Control Plane State)
Tracks Telegram interactions between Satvik and the 12 AI employees.
- `chat_id`: Number (Founder Group: `-1003399716516`)
- `user_name`: String
- `inbound_text`: String
- `intent`: String (`positive`, `ooo`, `out_of_office` only)
- `confidence`: String
- `captured_at`: ISO Date String

### `obs_events` (Health Logs)
Unified collection for monitoring TUC execution health.
- `tuc_id`: String (e.g., `TUC-1.3c`)
- `event`: String (e.g., `start`, `node_complete`, `error`)
- `status`: String (`success`, `fail`)
- `duration_ms`: Number
- `error_msg`: String (Present if failed)
- `ts`: ISO Date String

---

## 3. Data Hygiene & Incidents

### Deprecated / Mangled Collections
These collections contain mangled data from the pre-fix observability logic (where the entire JSON payload was used as a field name). They are slated for cleanup.
- `obs.MIR.AUDIT-TEST` (1 doc)
- `obs.MIRAYA.TUC-2.3` (2 docs)

### Data Pollution Warning
- **Collection**: `creators`
- **Pollution**: Contains junk fields like `unknown_field_xyz` and `foo` from early integration tests. High-fidelity scripts should filter for `creator_id` and `embedding` only.

---

## 4. Global Standards

- **Dates**: All timestamps MUST be stored as **ISO 8601 strings** (e.g., `2026-06-06T10:30:00.000Z`).
- **Field Consistency**:
    - Discovery workflows write to `scouted_at`.
    - Engine/Log workflows write to `captured_at`.
    - Observability writes to `ts`.
- **Naming**: Snake_case is preferred for all fields.

---

## 5. Cross-References
- [WORKFLOW_CATALOG.md](WORKFLOW_CATALOG.md) — Mapping of these collections to n8n nodes.
- [CREDENTIALS.md](CREDENTIALS.md) — MongoDB access IDs.
- [OPS_RUNBOOK.md](OPS_RUNBOOK.md) — Database maintenance and cleanup commands.
