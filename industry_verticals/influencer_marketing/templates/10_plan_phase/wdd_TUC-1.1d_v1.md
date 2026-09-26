# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.1d`
**TUC Name:** `Deduplicate & Sync to Tracker`
**Client:** `{{client_name}}`
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.1 — Automated Lead Generation & Scoring`
**Version:** `v1`
**Date:** `{{YYYY-MM-DD}}`

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (Postgres insert) |
| Trigger Node | n8n Postgres Trigger |
| Trigger Configuration | Watch table: `scored_leads` on INSERT; poll interval: 10s |
| Sample Payload (JSON) | `{"operationType": "insert", "row": { "id": 42, "lead_id": "507f1f77bcf86cd799439011", "score": 78, "category": "funding" }}` |

## 2. Node Sequence

```
Step 1: Postgres Trigger — Blue (Ingestion)
  Type: n8n Postgres Trigger
  Parameters:
    - table: scored_leads
    - event: insert
    - pollInterval: 10s
  Credentials: {{postgres_credential_id}}
  Colour zone: Blue

Step 2: Filter — Orange (Decision/Branch)
  Type: n8n IF Node
  Parameters:
    - condition: lead_id NOT IN (SELECT lead_id FROM google_sheets_skip_list)
    - else: log to skipped_duplicates collection
  Credentials: {{mongo_credential_id}} (for skip list lookup)
  Colour zone: Orange

Step 3: Google Sheets Append — Green (Output)
  Type: n8n Google Sheets Node
  Parameters:
    - operation: append
    - spreadsheetId: {{client_sheet_id}}
    - sheetName: Leads Tracker
    - columns: lead_id, company_name, score, category, link, scored_at
  Credentials: {{google_sheets_credential_id}}
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Postgres Trigger | Blue | Ingestion |
| 2 | Filter | Orange | Decision |
| 3 | Google Sheets Append | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| id | integer | Yes | 42 | Postgres row ID |
| lead_id | string | Yes | `507f1f77bcf86cd799439011` | MongoDB ref |
| score | number | Yes | 78 | 0-100 |
| category | string | Yes | "funding" | Lead type |
| reasoning | text | Yes | "Brand X raised $10M..." | LLM reasoning |
| scored_at | timestamp | Yes | "2026-05-19T08:05:00Z" | Scoring time |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Filter (IF) | isDuplicate | boolean | True if lead_id in skip list |
| Filter (true branch) | skipReason | string | "Duplicate lead" |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| lead_id | string | Yes | MongoDB document ref |
| company_name | string | Yes | Extracted from lead title |
| score | number | Yes | 0-100 |
| category | string | Yes | Lead category |
| link | string | Yes | Article URL |
| scored_at | string | Yes | ISO8601 |
| synced_at | string | Yes | Sheet insert timestamp |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Skip list lookup fails | Default to NOT duplicate (allow through) | Filter |
| Google Sheets append rate limit | Retry 3x exp backoff | Google Sheets |
| Google Sheets OAuth expired | Stop + notify Slack | Google Sheets |
| Duplicate detected | Log to `skipped_duplicates` collection, do NOT append | Filter |
| Postgres trigger misses row | Tolerate — next poll catches | Postgres Trigger |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Google Sheet updated within 60s of new scored lead in Postgres
- [ ] No duplicate `lead_id` values in the target sheet
- [ ] Duplicate leads logged to `skipped_duplicates` with reason
- [ ] Sheet row matches Postgres row field-for-field
- [ ] Skip list checked before every append

## 6. Synthetic Data Set

Location: `{{path_to_synthetic_data}}/TUC-1.1d/`
Format: JSON array of 5 test cases covering:
- Happy path (new lead, no skip match)
- Duplicate lead (lead_id in skip list)
- Skip list empty (first run)
- Google Sheets quota exceeded (rate limit)
- Missing fields in Postgres row

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{postgres_credential_id}} | Credential | Postgres read access to `scored_leads` |
| {{google_sheets_credential_id}} | Credential | OAuth2 with write access |
| {{client_sheet_id}} | Config | Google Sheets ID for client tracker |
| {{mongo_credential_id}} | Credential | For skip list read |
| TUC-1.1c | Workflow | Must be deployed — populates `scored_leads` |
| Sub-workflow ErrorLogger_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `{{client_name}}`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
