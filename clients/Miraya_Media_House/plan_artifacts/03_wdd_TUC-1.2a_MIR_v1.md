# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.2a`
**TUC Name:** `Scrape Deep Lead Context`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.2 — Personalized Outreach at Scale`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Trigger |
| Trigger Configuration | Endpoint: `POST /webhook/lead-hot`; Auth: {{webhook_secret}} |
| Sample Payload (JSON) | `{"lead_id": "507f1f77bcf86cd799439011", "company_name": "Brand X", "linkedin_url": "https://linkedin.com/company/brand-x", "score": 85, "contact_name": "Jane Doe", "contact_title": "Head of Marketing"}` |

## 2. Node Sequence

```
Step 1: Webhook Trigger — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - httpMethod: POST
    - path: lead-hot
    - responseMode: lastNode
    - options: rawBody
  Credentials: {{webhook_credential_id}}
  Colour zone: Blue

Step 2: IF (Hot Lead Check) — Orange (Decision)
  Type: n8n IF Node
  Parameters:
    - condition: score >= 70 (configurable threshold)
    - falseBranch: stop + log "Below hot threshold"
  Credentials: N/A
  Colour zone: Orange

Step 3: Agent Browser — Purple (Complex Action)
  Type: n8n HTTP Request Node (DevTools Snippet execution)
  Parameters:
    - method: POST
    - url: {{browser_automation_service_url}}
    - body: { action: "scrape_linkedin", url: "{{linkedin_url}}", depth: "profile+posts" }
    - note: Uses manual DevTools capture pattern — NOT automated LinkedIn crawling. CLAUDE.md hard rule #0.
  Credentials: {{browser_automation_credential_id}}
  Colour zone: Purple

Step 4: MongoDB Insert — Green (Output)
  Type: n8n MongoDB Node
  Parameters:
    - operation: insert
    - collection: lead_context
    - fields: full scraped data
  Credentials: MongoDB-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook Trigger | Blue | Ingestion |
| 2 | IF (Hot Check) | Orange | Decision |
| 3 | Agent Browser | Purple | Complex Action |
| 4 | MongoDB Insert | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| lead_id | string | Yes | `507f1f77bcf86cd799439011` | MongoDB ref |
| company_name | string | Yes | "Brand X" | From scoring |
| linkedin_url | string | Yes | "https://linkedin.com/company/brand-x" | Company/person LinkedIn |
| score | number | Yes | 85 | From AI scoring |
| contact_name | string | No | "Jane Doe" | Optional target person |
| contact_title | string | No | "Head of Marketing" | Optional job title |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Agent Browser | linkedinProfile | object | Scraped profile data |
| Agent Browser | recentPosts | array[object] | Last N LinkedIn posts |
| Agent Browser | aboutText | string | Company/about section |
| Agent Browser | scrapedAt | string | ISO8601 |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| _id | ObjectId | Yes | MongoDB auto-generated |
| lead_id | string | Yes | Link to original lead |
| linkedin_data | object | Yes | Full scraped JSON |
| recent_posts | array | No | May be empty if no posts |
| pain_points | array[string] | No | Inferred from content |
| interests | array[string] | No | Inferred from content |
| scraped_at | string | Yes | ISO8601 |
| scrape_method | string | Yes | "devtools_manual_capture" |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| LinkedIn profile not found (404) | Log warning, store partial data | Agent Browser |
| Browser automation timeout (>5min) | Cancel, log timeout, do NOT retry | Agent Browser |
| Score < threshold (70) | Skip entire workflow, log reason | IF (Hot Check) |
| LinkedIn rate limiting | Respect robots.txt — manual capture only (DevTools snippet) | Agent Browser |
| Scraped data empty | Store empty object with error flag | MongoDB Insert |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Context scraped within 5 min of webhook trigger
- [ ] LinkedIn profile data stored in `lead_context` collection
- [ ] All available fields (profile, posts, about) captured
- [ ] Leads below hot threshold skipped with audit log
- [ ] scrape_method records "devtools_manual_capture"
- [ ] NO automated LinkedIn scraping — CLAUDE.md hard rule #0 enforced

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2a/`
Format: JSON array of 5 test cases covering:
- Happy path (valid LinkedIn URL, full scrape)
- Below hot threshold (should skip)
- LinkedIn URL not found
- Empty scrape result
- Timeout scenario (>5 min)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{webhook_credential_id}} | Credential | Webhook endpoint secret |
| MongoDB-MIR | Credential | MongoDB write access to `mongodb://localhost:27017/miraya` |
| {{browser_automation_credential_id}} | Credential | Browser automation service (DevTools capture only) |
| TUC-1.1c | Workflow | Must be deployed — provides score threshold |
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
