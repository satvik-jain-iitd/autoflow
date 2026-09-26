# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-3.1b`
**TUC Name:** `Process Approval Decision`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 3 — Optimize Campaign Execution (Ops)`
**PBUC Traced To:** `PBUC 3.1 — Content Approval Workflows`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Telegram Callback |
| Trigger Node | n8n Telegram Trigger Node (Callback query) |
| Trigger Configuration | Listen for callback_query events; Filter: callback_data matching `approve:*`, `revise:*`, `reject:*` |
| Sample Payload (JSON) | `{"callback_query": {"id": "12345", "from": {"id": {{sanika_telegram_id}}, "first_name": "Sanika"}, "message": {"message_id": 42, "chat": {"id": "-1001234567890"}}, "data": "approve:CAM-001:CR-042"}}` |

## 2. Node Sequence

```
Step 1: Telegram Trigger — Blue (Ingestion)
  Type: n8n Telegram Trigger Node
  Parameters:
    - function: updates
    - filters:
      - allowedUpdates: callback_query
  Credentials: Telegram-Aurora
  Colour zone: Blue

Step 2: IF — Orange (Logic)
  Type: n8n IF Node
  Parameters:
    - conditions:
      - callback_data startsWith "approve" → route to "Approve" branch
      - callback_data startsWith "revise" → route to "Revise" branch
      - callback_data startsWith "reject" → route to "Reject" branch
  Credentials: N/A
  Colour zone: Orange

Step 3: Postgres Update — Green (Action)
  Type: n8n Postgres Node
  Parameters:
    - operation: update
    - table: content_approvals
    - conditions:
      - campaignId: {{extracted_campaign_id}}
      - creatorId: {{extracted_creator_id}}
    - values:
      - approvalStatus: "{{decision}}" (approved/revise/rejected)
      - approvedBy: Sanika
      - decisionTimestamp: {{$now}}
  Credentials: Postgres-MIR
  Colour zone: Green

Step 4: Google Sheets Append — Green (Action)
  Type: n8n Google Sheets Node
  Parameters:
    - operation: append
    - spreadsheetId: {{MIR_sheet_id}}
    - range: Approvals!A:F
    - columns: [campaignId, creatorId, decision, managerName, timestamp, notes]
  Credentials: GoogleSheets-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Telegram Trigger | Blue | Ingestion |
| 2 | IF | Orange | Logic |
| 3 | Postgres Update | Green | Action |
| 4 | Google Sheets Append | Green | Action |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| callback_query.id | string | Yes | `12345` | Telegram callback ID |
| callback_query.from.id | number | Yes | {{sanika_telegram_id}} | Sanika's Telegram user ID |
| callback_query.from.first_name | string | No | `Sanika` | Manager display name |
| callback_query.message.message_id | number | Yes | `42` | Original approval message ID |
| callback_query.message.chat.id | string | Yes | `-1001234567890` | Group/chat ID |
| callback_query.data | string | Yes | `approve:CAM-001:CR-042` | Format: `{decision}:{campaignId}:{creatorId}` |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Telegram Trigger | callback_data | string | Raw callback payload |
| Telegram Trigger | decision | string | Extracted: approve/revise/reject |
| Telegram Trigger | campaignId | string | Extracted from callback data |
| Telegram Trigger | creatorId | string | Extracted from callback data |
| Telegram Trigger | managerName | string | "Sanika" |
| IF Node | matchedBranch | string | Routes to correct SQL branch |
| Postgres Update | updateCount | number | Rows affected (should be 1) |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| campaignId | string | Yes | Updated campaign reference |
| approvalStatus | string | Yes | approved / revise / rejected |
| approvedBy | string | Yes | "Sanika" from Telegram |
| decisionTimestamp | string (ISO8601) | Yes | When decision was recorded |
| sheetAppendStatus | string | Yes | Success/failure of log |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Malformed callback_data (wrong format) | Send Telegram error reply to Sanika: "Invalid decision format" | Telegram Trigger |
| Postgres update affects zero rows (campaign not found) | Send Telegram reply: "Campaign {{id}} not found in database" | Postgres Update |
| Google Sheets append fails | Log to error collection; Postgres update still committed (partial success) | Google Sheets Append |
| Telegram API rate limit (429) | Retry callback answer 3x exp backoff | Telegram Trigger |
| Duplicate callback (Sanika taps twice) | IF node checks existing status; skip if already processed | IF |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Approval status updated in Postgres `content_approvals` table within 10s of callback tap
- [ ] Decision logged to Google Sheets 18-column tracker with correct campaignId, decision, and manager name (Sanika)
- [ ] Telegram callback answer sent to dismiss loading spinner on button
- [ ] Duplicate taps on same button do not create duplicate records
- [ ] Invalid callback_data shows user-friendly Telegram error within 3s

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-3.1b/`
Format: JSON array of 6 test cases covering:
- Happy path — approve decision
- Happy path — revise decision
- Happy path — reject decision
- Malformed callback_data (missing delimiter)
- Campaign not found in Postgres
- Duplicate callback submission

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Telegram-Aurora | Credential | Telegram Bot API token for @Aurora_MIR_bot |
| Postgres-MIR | Credential | Write access to content_approvals table at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| GoogleSheets-MIR | Credential | Write access to MIR 18-column tracker sheet |
| {{MIR_sheet_id}} | Config | Google Sheets ID for approval audit log |
| TUC-3.1a | Workflow | Must be deployed first (generates the callback) |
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
