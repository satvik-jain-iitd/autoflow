# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.1c`
**TUC Name:** `Execute AI Lead Scoring`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.1 — Automated Lead Generation & Scoring`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (MongoDB new insert) |
| Trigger Node | n8n MongoDB Trigger |
| Trigger Configuration | Watch collection: `rss_lead_data` (or `producthunt_lead_data`); Match all inserts |
| Sample Payload (JSON) | `{"operationType": "insert", "fullDocument": { "_id": "{{$objectId}}", "title": "Brand X raises $10M", "link": "...", "feedSource": "...", "summary": "..." }}` |

## 2. Node Sequence

```
Step 1: MongoDB Trigger — Blue (Ingestion)
  Type: n8n MongoDB Trigger
  Parameters:
    - collection: rss_lead_data
    - watchMode: insert only
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 2: AI Agent — Yellow (Transform/Score)
  Type: n8n AI Agent Node (or n8n HTTP + LLM)
  Parameters:
    - model: {{llm_model}} (e.g., gpt-4o-mini, fallback: gemma3:1b on Ollama)
    - promptTemplate: "Score this lead from 0-100 based on: funding signals, hiring signals, brand relevance to influencer marketing. Return JSON: { score: number, reasoning: string, category: string }"
    - inputFields: title, summary, feedSource
  Credentials: OpenAI-MIR
  Colour zone: Yellow

Step 3: Postgres Insert — Green (Output)
  Type: n8n Postgres Node
  Parameters:
    - operation: insert
    - table: scored_leads
    - columns: lead_id, score, reasoning, category, raw_document_ref, scored_at
  Credentials: Postgres-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | MongoDB Trigger | Blue | Ingestion |
| 2 | AI Agent | Yellow | Transform/Score |
| 3 | Postgres Insert | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| _id | ObjectId | Yes | `507f1f77bcf86cd799439011` | MongoDB document ID |
| title | string | Yes | "Brand X raises $10M" | Lead headline |
| summary | string | No | "Brand X is expanding marketing..." | May be empty |
| feedSource | string | Yes | "https://techcrunch.com/rss" | Origin feed |
| link | string | Yes | "https://..." | Full article URL |
| publishedDate | string | Yes | "2026-05-18T12:00:00Z" | Article date |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| AI Agent | score | number | 0-100 confidence score |
| AI Agent | reasoning | string | LLM explanation |
| AI Agent | category | string | e.g., "funding", "hiring", "product_launch" |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| id | serial | Yes | Postgres auto-increment |
| lead_id | string | Yes | MongoDB _id as string |
| score | number | Yes | 0-100 |
| reasoning | text | Yes | LLM-generated reasoning |
| category | varchar | Yes | Lead category tag |
| raw_document_ref | jsonb | Yes | Full original document |
| scored_at | timestamp | Yes | ISO8601 |
| skipped | boolean | Yes | True if below threshold |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| LLM API timeout | Retry 1x, then skip + log | AI Agent |
| LLM returns malformed JSON | Re-prompt with stricter schema (max 2 retries) | AI Agent |
| Score below threshold (< 70) | Skip (do NOT insert to Postgres), log to skip collection | AI Agent |
| MongoDB trigger misses event | Tolerate — next poll catches | MongoDB Trigger |
| Postgres insert conflict (dup lead_id) | Skip row, log warning | Postgres |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Lead scored and stored within 30s of MongoDB insert
- [ ] Score is an integer 0-100 with valid reasoning field
- [ ] Leads below threshold (70) are skipped (not written to Postgres)
- [ ] Skipped leads logged to `skipped_leads` collection with reason
- [ ] Postgres `scored_leads` table contains all non-skipped leads
- [ ] `raw_document_ref` accurately references original MongoDB doc

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.1c/`
Format: JSON array of 6 test cases covering:
- Happy path (valid lead, score > threshold)
- Below-threshold lead (should skip)
- Lead with missing summary field
- LLM returns invalid JSON
- Duplicate lead_id (should skip)
- Very long article text (>4000 tokens)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| MongoDB-MIR | Credential | MongoDB watch + read access to `mongodb://localhost:27017/miraya` |
| Postgres-MIR | Credential | Postgres write access to `scored_leads` at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| OpenAI-MIR | Credential | LLM API key (OpenAI). Fallback: Ollama local (gemma3:1b) |
| TUC-1.1a / TUC-1.1b | Workflow | Must be deployed — these populate MongoDB |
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
