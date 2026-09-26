# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-2.3a`
**TUC Name:** `Generate Client Proposal Deck`
**Client:** `{{client_name}}`
**PBO Traced To:** `PBO 2 — Streamline Creator Matching (Conversion)`
**PBUC Traced To:** `PBUC 2.3 — Automated Pitch Deck Generation`
**Version:** `v1`
**Date:** `{{YYYY-MM-DD}}`

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Trigger |
| Trigger Configuration | Endpoint: `POST /webhook/generate-proposal`; Auth: {{webhook_secret}} |
| Sample Payload (JSON) | `{"brand_name": "Glow Cosmetics", "brand_brief": "Clean beauty brand targeting Gen Z...", "matches": [{"creator_name": "Alice Johnson", "handle": "@alicecreates", "niche": "Beauty & Lifestyle", "platform": "Instagram", "followers": 45000, "similarity_score": 0.92, "stats": {"instagram": {"followers": 45000, "reach": 120000, "engagement_rate": 4.2}}}, {...}], "budget_range": {"min": 5000, "max": 15000}, "campaign_goal": "brand_awareness", "timeline": "Q3 2026"}` |

## 2. Node Sequence

```
Step 1: Webhook Trigger — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - httpMethod: POST
    - path: generate-proposal
    - responseMode: lastNode
  Credentials: {{webhook_credential_id}}
  Colour zone: Blue

Step 2: AI Agent — Yellow (Transform)
  Type: n8n AI Agent Node
  Parameters:
    - model: {{llm_model}} (e.g., gpt-4o)
    - promptTemplate: |
        "Generate a professional client proposal 1-pager for {{brand_name}}.
         Brand brief: {{brand_brief}}
         Campaign goal: {{campaign_goal}}
         Timeline: {{timeline}}
         Budget: {{budget_range}}

         Top creator matches:
         {{#each matches}}
         - {{creator_name}} ({{handle}}) — {{niche}} on {{platform}}, {{followers}} followers, similarity {{similarity_score}}
         {{/each}}

         Include: executive summary, recommended creators with rationale, proposed budget allocation, expected outcomes, timeline.

         Return JSON with structured slide content."
    - constraints: Follow agency brand voice ({{agency_voice_guidelines}})
  Credentials: {{llm_credential_id}}
  Colour zone: Yellow

Step 3: Google Slides API — Green (Output)
  Type: n8n Google Slides Node (or HTTP + Slides API)
  Parameters:
    - operation: create
    - title: "Proposal — {{brand_name}} — {{date}}"
    - templateId: {{proposal_template_id}}
    - slides: replace template placeholders with AI-generated content
  Credentials: {{google_slides_credential_id}}
  Colour zone: Green

Step 4: Slack Notify — Green (Output)
  Type: n8n Slack Node
  Parameters:
    - channel: {{slack_channel_id}}
    - text: "✅ *Proposal generated for {{brand_name}}* — {{slides_url}}"
    - attachments: [ { title: "View Deck", url: {{slides_url}} } ]
  Credentials: {{slack_credential_id}}
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook Trigger | Blue | Ingestion |
| 2 | AI Agent | Yellow | Transform |
| 3 | Google Slides API | Green | Output |
| 4 | Slack Notify | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| brand_name | string | Yes | "Glow Cosmetics" | Brand display name |
| brand_brief | string | Yes | "Clean beauty brand..." | Full brief |
| matches | array[object] | Yes | 5 creator match objects | From TUC-2.2b |
| budget_range | object | Yes | `{min: 5000, max: 15000}` | Budget range |
| campaign_goal | string | Yes | "brand_awareness" | Primary goal |
| timeline | string | Yes | "Q3 2026" | Campaign timeline |
| additional_notes | string | No | "Prefer video content" | Optional extras |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| AI Agent | slideContent | object | Per-slide content structure |
| AI Agent | executiveSummary | string | 2-3 sentence summary |
| AI Agent | budgetAllocation | array[object] | Per-creator budget breakdown |
| Google Slides | slidesUrl | string | Editable link |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| slides_url | string | Yes | Google Slides shareable link |
| brand_name | string | Yes | From request |
| generated_at | string | Yes | ISO8601 |
| creator_count | number | Yes | Number of creators in proposal |
| total_budget | number | Yes | Sum of allocation |
| ai_model | string | Yes | Model used for generation |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Google Slides API rate limit | Retry 3x exp backoff | Google Slides |
| Slides template not found | Create from blank, log warning | Google Slides |
| AI Agent output doesn't fit template | Re-prompt with stricter schema (max 2 retries) | AI Agent |
| Webhook missing required fields | Return 400 with validation error | Webhook |
| Slack channel not found | Log warning, deck still generated | Slack |
| Embedding brand brief fails | Return 502, do not proceed | Inline Embedding |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Proposal deck generated within 10 min of webhook trigger
- [ ] Google Slides deck contains: executive summary, creator recommendations, budget allocation, expected outcomes, timeline
- [ ] Creator matches from TUC-2.2b accurately reflected in deck
- [ ] Brand voice guidelines followed in copy
- [ ] Budget allocation sums to within campaign budget range
- [ ] Slack notification sent with link to deck
- [ ] Deck title follows naming convention: "Proposal — {Brand Name} — {Date}"

## 6. Synthetic Data Set

Location: `{{path_to_synthetic_data}}/TUC-2.3a/`
Format: JSON array of 4 test cases covering:
- Happy path (5 creators, full proposal generated)
- Minimal creator matches (2 creators only)
- Budget constraint edge case ($0 minimum)
- Brand brief with very specific requirements

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{webhook_credential_id}} | Credential | Webhook endpoint secret |
| {{llm_credential_id}} | Credential | LLM API key |
| {{google_slides_credential_id}} | Credential | Google Slides API OAuth2 |
| {{slack_credential_id}} | Credential | Slack bot token |
| {{proposal_template_id}} | Config | Google Slides template deck ID |
| {{slack_channel_id}} | Config | Channel for proposal notifications |
| TUC-2.2b | Workflow | Must be deployed — provides creator matches |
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
