# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-2.1a`
**TUC Name:** `Ingest Creator from LinkedIn Outreach`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 2 — Streamline Creator Matching (Conversion)`
**PBUC Traced To:** `PBUC 2.1 — Creator Roster Database Management`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Trigger |
| Trigger Configuration | Endpoint: `POST /webhook/creator-submit`; Auth: {{webhook_secret}}; CORS: enabled (Google Form integration) |
| Sample Payload (JSON) | `{"creator_name": "Alice Johnson", "creator_handle": "@alicecreates", "platform": "Instagram", "niche": "Beauty & Lifestyle", "followers": 45000, "linkedin_url": "https://linkedin.com/in/alicejohnson", "email": "alice@example.com", "submitted_by": "abhijeet@mirayamediahouse.com", "notes": "Good engagement rate, posts weekly"}` |

## 2. Node Sequence

```
Step 1: Webhook Trigger — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - httpMethod: POST
    - path: creator-submit
    - responseMode: lastNode
  Credentials: {{webhook_credential_id}}
  Colour zone: Blue

Step 2: Google Sheets Append — Green (Output)
  Type: n8n Google Sheets Node
  Parameters:
    - operation: append
    - spreadsheetId: {{MIR_sheet_id}}
    - sheetName: Creator Roster
    - columns: creator_name, handle, platform, niche, followers, linkedin_url, email, submitted_by, notes, submitted_at
  Credentials: GoogleSheets-MIR
  Colour zone: Green

Step 3: MongoDB Enrichment — Yellow (Transform)
  Type: n8n MongoDB Node
  Parameters:
    - operation: updateOne (upsert: true)
    - collection: creator_roster
    - filter: { handle: {{creator_handle}} }
    - update: { $set: { full_submission_data, enrichment_status: "pending", submitted_at: {{$now}} } }
  Credentials: MongoDB-MIR
  Colour zone: Yellow
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook Trigger | Blue | Ingestion |
| 2 | Google Sheets Append | Green | Output |
| 3 | MongoDB Enrichment | Yellow | Transform |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| creator_name | string | Yes | "Alice Johnson" | Full name |
| creator_handle | string | Yes | "@alicecreates" | Social media handle |
| platform | string | Yes | "Instagram" | Primary platform |
| niche | string | Yes | "Beauty & Lifestyle" | Content niche |
| followers | number | Yes | 45000 | Approximate follower count |
| linkedin_url | string | No | "https://linkedin.com/in/alicejohnson" | Optional |
| email | string | No | "alice@example.com" | Optional |
| submitted_by | string | Yes | "abhijeet@mirayamediahouse.com" | Abhijeet (intern) submits |
| notes | string | No | "Good engagement rate" | Intern notes |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Google Sheets | rowNumber | number | Appended row position |
| MongoDB | upsertedId | ObjectId | Upsert confirmation |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| _id | ObjectId | Yes | MongoDB auto-generated |
| creator_name | string | Yes | From webhook |
| creator_handle | string | Yes | Unique identifier |
| platform | string | Yes | Primary platform |
| niche | string | Yes | Content niche |
| followers | number | Yes | Follower count |
| linkedin_url | string | No | Optional |
| email | string | No | Optional |
| submitted_by | string | Yes | "abhijeet@mirayamediahouse.com" |
| submission_source | string | Yes | "linkedin_outreach" |
| enrichment_status | string | Yes | "pending" initially |
| submitted_at | string | Yes | ISO8601 |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Missing required field (creator_name, handle) | Reject with 400, return error message | Webhook |
| Duplicate handle (already in roster) | Upsert in MongoDB, update existing row in Sheets | MongoDB |
| Google Sheets quota exceeded | Retry 2x exp backoff, then queue for next cycle | Google Sheets |
| Webhook auth failure | Return 401, log attempt | Webhook |
| MongoDB write failure | Row already in Sheets — partial success, log warning | MongoDB |

**Robustness Level:** L1

## 5. Success Criteria (Assertions)

- [ ] Creator added to roster within 5 min of webhook POST
- [ ] Google Sheet updated with all provided fields
- [ ] MongoDB document upserted with `enrichment_status: "pending"`
- [ ] Duplicate handles update existing record (no dupe rows)
- [ ] Missing required fields return validation error
- [ ] Abhijeet receives confirmation response

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.1a/`
Format: JSON array of 5 test cases covering:
- Happy path (complete creator submission)
- Missing optional fields (no email, no LinkedIn)
- Duplicate handle (existing creator)
- Missing required field (no creator_name)
- Invalid platform value

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{webhook_credential_id}} | Credential | Webhook endpoint secret |
| GoogleSheets-MIR | Credential | OAuth2 with write access to MIR 18-column tracker |
| MongoDB-MIR | Credential | MongoDB write access at `mongodb://localhost:27017/miraya` |
| {{MIR_sheet_id}} | Config | Google Sheets ID for MIR creator roster |
| LinkedIn DevTools snippet | External | Abhijeet manually captures and submits via webhook |
| Sub-workflow ErrorLogger_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `Miraya Media House`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
