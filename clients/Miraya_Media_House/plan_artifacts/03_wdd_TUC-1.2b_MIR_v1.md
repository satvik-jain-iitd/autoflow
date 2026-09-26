# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.2b`
**TUC Name:** `Generate Personalized Draft`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.2 — Personalized Outreach at Scale`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (MongoDB new insert in `lead_context`) |
| Trigger Node | n8n MongoDB Trigger |
| Trigger Configuration | Watch collection: `lead_context` on INSERT; poll interval: 15s |
| Sample Payload (JSON) | `{"operationType": "insert", "fullDocument": { "_id": "507f1f77bcf86cd799439022", "lead_id": "507f1f77bcf86cd799439011", "linkedin_data": { "about": "..." }, "scraped_at": "..." }}` |

## 2. Node Sequence

```
Step 1: MongoDB Trigger — Blue (Ingestion)
  Type: n8n MongoDB Trigger
  Parameters:
    - collection: lead_context
    - watchMode: insert only
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 2: AI Agent — Yellow (Transform)
  Type: n8n AI Agent Node
  Parameters:
    - model: {{llm_model}} (e.g., gpt-4o)
    - promptTemplate: |
        "You are an outreach specialist for Miraya Media House, an influencer marketing agency.
         Draft a personalized email to {contact_name} at {company_name}.
         Use the following context to personalize:
         - LinkedIn about: {about_text}
         - Recent posts: {recent_posts}
         - Pain points: {pain_points}
         Tone: Sanika's brand voice — witty, casual, confident, first-person. Use 'we' not 'I'. Short paragraphs. Emoji-friendly.
         Return JSON: { subject: string, body: string, personalization_notes: string }"
    - constraints: NEVER auto-send — output goes to review queue. Sanika MUST review before any auto-send. CLAUDE.md hard rule #3.
  Credentials: OpenAI-MIR
  Colour zone: Yellow

Step 3: MongoDB Insert Draft — Green (Output)
  Type: n8n MongoDB Node
  Parameters:
    - operation: insert
    - collection: outreach_drafts
    - fields: full draft + metadata
  Credentials: MongoDB-MIR
  Colour zone: Green

Step 4: Postgres Update — Green (Output)
  Type: n8n Postgres Node
  Parameters:
    - operation: update
    - table: scored_leads
    - condition: lead_id = {{lead_id}}
    - set: outreach_status = 'draft_ready', draft_ref = {{draft_id}}
  Credentials: Postgres-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | MongoDB Trigger | Blue | Ingestion |
| 2 | AI Agent | Yellow | Transform |
| 3 | MongoDB Insert | Green | Output |
| 4 | Postgres Update | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| lead_id | string | Yes | `507f1f77bcf86cd799439011` | Reference to original lead |
| linkedin_data | object | Yes | `{ about: "...", posts: [...] }` | From TUC-1.2a |
| contact_name | string | No | "Jane Doe" | May be null |
| contact_title | string | No | "Head of Marketing" | May be null |
| scraped_at | string | Yes | "2026-05-19T10:00:00Z" | Scrape timestamp |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| AI Agent | subject | string | Email subject line |
| AI Agent | body | string | Email body (Markdown) |
| AI Agent | personalization_notes | string | Which signals were used |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| _id | ObjectId | Yes | MongoDB auto-generated |
| lead_id | string | Yes | Link to original lead |
| subject | string | Yes | Draft subject line |
| body | string | Yes | Draft email body |
| personalization_notes | string | Yes | LLM explanation |
| status | string | Yes | "pending_review" (never auto-send) |
| draft_version | number | Yes | Starts at 1, increments on edits |
| created_at | string | Yes | ISO8601 |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| LLM timeout or failure | Retry 2x, then log error + skip lead | AI Agent |
| LLM returns empty body | Re-prompt with stricter instruction (max 1 retry) | AI Agent |
| MongoDB trigger misses event | Tolerate — next poll catches | MongoDB Trigger |
| Postgres update fails (lead not found) | Log warning, draft still saved to MongoDB | Postgres |
| Context data too sparse | LLM still generates with available data, notes "low confidence" | AI Agent |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Draft generated within 2 min of context insert
- [ ] Draft stored in `outreach_drafts` collection with status `pending_review`
- [ ] NEVER auto-sent — human-in-loop enforced at workflow level. Sanika MUST review.
- [ ] Postgres `scored_leads` updated with `outreach_status = 'draft_ready'`
- [ ] Personalization references at least one LinkedIn signal
- [ ] Draft contains valid subject + body fields
- [ ] Draft uses Sanika's brand voice: witty, casual, confident

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2b/`
Format: JSON array of 5 test cases covering:
- Happy path (full context, well-formed draft)
- Missing contact_name (generic greeting)
- Very sparse context (minimal LinkedIn data)
- LLM returns invalid structure
- Context with extensive post history

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| MongoDB-MIR | Credential | MongoDB read/write access to `mongodb://localhost:27017/miraya` |
| Postgres-MIR | Credential | Postgres write access at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| OpenAI-MIR | Credential | LLM API key. Fallback: Ollama (qwen2.5:1.5b) |
| TUC-1.2a | Workflow | Must be deployed — populates `lead_context` |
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
