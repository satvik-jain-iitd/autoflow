# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.3a`
**TUC Name:** `Ingest Incoming Replies`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.3 — Engagement Tracking & Follow-ups`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Schedule (IMAP Read) |
| Trigger Node | n8n Email Trigger (IMAP) |
| Trigger Configuration | Poll inbox every 15 min; filter: `is_unread = true AND in_folder = 'INBOX' AND from != {{miraya_media_house.com}}` |
| Sample Payload (JSON) | `{"subject": "Re: Quick question about your marketing stack", "from": "jane@brandx.com", "to": "outreach@mirayamediahouse.com", "text": "Hi, happy to chat! Let me know your availability.", "date": "2026-05-19T14:30:00Z"}` |

## 2. Node Sequence

```
Step 1: IMAP Read — Blue (Ingestion)
  Type: n8n Email Trigger (IMAP)
  Parameters:
    - credentials: Gmail-MIR
    - folder: INBOX
    - format: full
    - onlyUnread: true
    - connectionType: IMAP
    - port: 993 (SSL)
  Credentials: Gmail-MIR
  Colour zone: Blue

Step 2: MongoDB Insert — Blue (Ingestion)
  Type: n8n MongoDB Node
  Parameters:
    - operation: insert
    - collection: raw_incoming_replies
    - fields: full email object (headers, body, attachments metadata)
  Credentials: MongoDB-MIR
  Colour zone: Blue
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | IMAP Read | Blue | Ingestion |
| 2 | MongoDB Insert | Blue | Ingestion |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| subject | string | Yes | "Re: Quick question..." | Email subject line |
| from | string | Yes | "jane@brandx.com" | Sender email |
| to | string | Yes | "outreach@mirayamediahouse.com" | MIR outreach inbox |
| text | string | No | "Hi, happy to chat!" | Plain text body |
| html | string | No | "<p>Hi...</p>" | HTML body |
| date | string | Yes | "2026-05-19T14:30:00Z" | Email date |
| messageId | string | Yes | `<abc123@mail.gmail.com>` | Unique email ID |
| references | string | No | `<original@mail.gmail.com>` | Thread reference |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| IMAP | rawEmail | object | Full email object |
| IMAP | attachments | array[object] | Attachment metadata only |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| _id | ObjectId | Yes | MongoDB auto-generated |
| message_id | string | Yes | Unique email message ID |
| thread_id | string | No | Thread reference |
| from_email | string | Yes | Sender address |
| from_name | string | No | Sender display name |
| to_email | string | Yes | Recipient address |
| subject | string | Yes | Email subject |
| body_text | string | No | Plain text body |
| body_html | string | No | HTML body |
| received_at | string | Yes | IMAP fetch timestamp |
| email_date | string | Yes | Original email date |
| has_attachments | boolean | Yes | False if none |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| IMAP connection failure | Retry 3x exp backoff, then skip cycle | IMAP Read |
| IMAP auth failure | Stop + notify Slack #alerts-mir immediately | IMAP Read |
| Email already ingested (dup messageId) | Skip insert, log warning | MongoDB Insert |
| MongoDB write failure | Log error, email stays unread | MongoDB Insert |
| Network timeout during IMAP | Abort poll, retry next cycle | IMAP Read |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] New replies ingested within 15 min of receipt
- [ ] Each unique email stored once (deduped by message_id)
- [ ] Emails from internal domain (mirayamediahouse.com) excluded
- [ ] Full email body (plain text + HTML) preserved
- [ ] Thread references captured for conversation tracking
- [ ] Email marked as read after successful MongoDB insert

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3a/`
Format: JSON array of 5 test cases covering:
- Happy path (new reply, clean ingest)
- Reply with attachments
- Duplicate message_id (already ingested)
- Internal domain sender (should skip)
- Multi-part thread with references

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Gmail-MIR | Credential | Gmail IMAP credentials (app password) for Sanika's outreach inbox |
| MongoDB-MIR | Credential | MongoDB write access to `mongodb://localhost:27017/miraya` |
| {{mirayamediahouse.com}} | Config | Internal domain to filter out |
| TUC-1.2d | Workflow | Must be deployed — sends emails that generate replies |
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
