# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.3b`
**TUC Name:** `Classify Reply Intent`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.3 — Engagement Tracking & Follow-ups`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (MongoDB new insert in `raw_incoming_replies`) |
| Trigger Node | n8n MongoDB Trigger |
| Trigger Configuration | Watch collection: `raw_incoming_replies` on INSERT; poll interval: 10s |
| Sample Payload (JSON) | `{"operationType": "insert", "fullDocument": { "_id": "507f1f77bcf86cd799439044", "from_email": "jane@brandx.com", "subject": "Re: Quick question...", "body_text": "Hi, happy to chat! Let me know your availability.", "thread_id": "<original@mail.gmail.com>" }}` |

## 2. Node Sequence

```
Step 1: MongoDB Trigger — Blue (Ingestion)
  Type: n8n MongoDB Trigger
  Parameters:
    - collection: raw_incoming_replies
    - watchMode: insert only
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 2: AI Agent — Yellow (Transform)
  Type: n8n AI Agent Node
  Parameters:
    - model: {{llm_model}} (e.g., gpt-4o-mini, fallback: llama3.2:1b on Ollama)
    - promptTemplate: |
        "Classify the intent of this email reply.
         Subject: {subject}
         Body: {body_text}
         From: {from_email}

         Categories: Positive, Needs more info, Not interested, OOO (Out of Office), Spam

         Return JSON: { intent: string, confidence: number (0-1), reasoning: string, suggested_action: string }"
    - categories: ["Positive", "Needs more info", "Not interested", "OOO", "Spam"]
  Credentials: OpenAI-MIR
  Colour zone: Yellow

Step 3: Postgres Insert — Green (Output)
  Type: n8n Postgres Node
  Parameters:
    - operation: insert
    - table: classified_replies
    - columns: reply_id, from_email, subject, intent, confidence, reasoning, suggested_action, classified_at
  Credentials: Postgres-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | MongoDB Trigger | Blue | Ingestion |
| 2 | AI Agent | Yellow | Transform |
| 3 | Postgres Insert | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| _id | ObjectId | Yes | `507f1f77bcf86cd799439044` | MongoDB doc ID |
| from_email | string | Yes | "jane@brandx.com" | Sender |
| subject | string | Yes | "Re: Quick question..." | Subject line |
| body_text | string | No | "Hi, happy to chat!" | May be empty |
| thread_id | string | No | `<original@mail.gmail.com>` | Thread ref |
| received_at | string | Yes | "2026-05-19T14:35:00Z" | Ingest timestamp |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| AI Agent | intent | string | One of 5 categories |
| AI Agent | confidence | number | 0.0 - 1.0 |
| AI Agent | reasoning | string | Why this classification |
| AI Agent | suggested_action | string | e.g., "schedule_meeting", "archive", "flag_hot" |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| id | serial | Yes | Postgres auto-increment |
| reply_id | string | Yes | MongoDB _id |
| from_email | string | Yes | Sender |
| subject | string | Yes | Email subject |
| intent | varchar | Yes | Classified category |
| confidence | numeric | Yes | 0.0 - 1.0 |
| reasoning | text | Yes | LLM explanation |
| suggested_action | varchar | Yes | Recommended next step |
| classified_at | timestamp | Yes | ISO8601 |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| LLM returns unrecognized category | Default to "Needs more info" + log warning | AI Agent |
| LLM low confidence (< 0.5) | Still classify but flag for manual review | AI Agent |
| Body text very short (< 10 chars) | Classify based on subject line alone | AI Agent |
| MongoDB trigger misses event | Tolerate — next poll catches | MongoDB Trigger |
| Postgres duplicate reply_id | Skip insert, log warning | Postgres |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Intent tagged within 30s of MongoDB insert
- [ ] Classification returns one of: Positive, Needs more info, Not interested, OOO, Spam
- [ ] Confidence score between 0.0 and 1.0
- [ ] Suggested action populated for every category
- [ ] All 5 categories correctly triggered in synthetic test
- [ ] Edge cases (short text, ambiguous tone) handled gracefully

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3b/`
Format: JSON array of 7 test cases covering:
- Happy path — Positive intent
- Needs more info (conditional interest)
- Not interested (polite decline)
- OOO (out of office auto-reply)
- Spam / promotional
- Very short body (1 word reply)
- Ambiguous tone (needs confident classification)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| MongoDB-MIR | Credential | MongoDB watch access to `mongodb://localhost:27017/miraya` |
| Postgres-MIR | Credential | Postgres write access at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| OpenAI-MIR | Credential | LLM API key. Fallback: Ollama (llama3.2:1b) |
| TUC-1.3a | Workflow | Must be deployed — populates `raw_incoming_replies` |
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
