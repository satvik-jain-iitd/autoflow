# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-4.1b`
**TUC Name:** `Run Predictive ROI Simulation`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 4 — Advanced Predictive Intelligence (Upsell)`
**PBUC Traced To:** `PBUC 4.1 — Predictive ROI Modeling & Campaign Simulation`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Node |
| Trigger Configuration | Method: POST; Path: `/roi-simulate`; Response: JSON |
| Sample Payload (JSON) | `{"campaignName": "Summer Launch 2026", "brand": "Miraya Media House", "budget": 500000, "targetMarket": "IN", "contentType": "video", "creatorCount": 10, "estimatedImpressions": 2000000, "hookStyle": "problem-solution", "durationDays": 30, "targetAudience": {"ageRange": "18-35", "interests": ["fashion", "lifestyle"]}}` |

## 2. Node Sequence

```
Step 1: Webhook — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - path: /roi-simulate
    - method: POST
    - responseMode: lastNode
  Credentials: N/A (public webhook)
  Colour zone: Blue

Step 2: AI Agent — Purple (AI)
  Type: n8n AI Agent Node
  Parameters:
    - model: gpt-4o
    - prompt: "You are a predictive ROI analyst for Miraya Media House, an influencer marketing agency. Given the campaign parameters below and the attached historical data, produce a JSON prediction with: predictedROI (number), predictedRevenue (number), confidenceScore (0-1), riskFactors (array of strings), optimalBudgetAllocation (object with platform breakdown), similarCampaigns (array of past campaign IDs with performance), narrative (2-sentence summary). If the model cannot compute, return lastKnownAvg based on historical data."
    - context: {{campaign_params}} + {{historical_data}}
  Credentials: OpenAI-MIR
  Colour zone: Purple

Step 3: MongoDB Insert — Blue (Ingestion)
  Type: n8n MongoDB Node
  Parameters:
    - operation: insert
    - collection: simulation_logs
    - fields:
      - simulationId: {{uuid}}
      - campaignParams: {{webhook_payload}}
      - prediction: {{ai_response}}
      - generatedAt: {{$now}}
      - triggeredBy: {{requester_email}}
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 4: Slack Send — Green (Action)
  Type: n8n Slack Node
  Parameters:
    - operation: sendMessage
    - channel: #alerts-mir
    - text: "📈 *ROI Simulation Complete*\nCampaign: *{{campaignName}}*\nPredicted ROI: *{{predictedROI}}x*\nPredicted Revenue: *₹{{predictedRevenue}}*\nConfidence: *{{confidenceScore}}*\n\n*Risk Factors:*\n{{riskFactors_bullets}}\n\n*Summary:* {{narrative}}"
  Credentials: Slack-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook | Blue | Ingestion |
| 2 | AI Agent | Purple | AI |
| 3 | MongoDB Insert | Blue | Ingestion |
| 4 | Slack Send | Green | Action |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| campaignName | string | Yes | `Summer Launch 2026` | Client-provided campaign name |
| brand | string | Yes | `Miraya Media House` | Brand/client name |
| budget | number | Yes | `500000` | Total budget in INR |
| targetMarket | string | Yes | `IN` | ISO country code |
| contentType | string | Yes | `video` | video/image/carousel |
| creatorCount | number | Yes | `10` | Number of creators to engage |
| estimatedImpressions | number | No | `2000000` | Optional user estimate |
| hookStyle | string | No | `problem-solution` | Content hook strategy |
| durationDays | number | Yes | `30` | Campaign run duration |
| targetAudience | object | No | `{"ageRange": "18-35"}` | Optional targeting params |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Webhook | campaignParams | object | Sanitized & validated input |
| AI Agent | predictedROI | number | Multiplier (e.g., 3.2 = 3.2x ROI) |
| AI Agent | predictedRevenue | number | INR amount |
| AI Agent | confidenceScore | number | 0.0 to 1.0 |
| AI Agent | riskFactors | array[string] | e.g., ["New creator pool", "Short runway"] |
| AI Agent | optimalBudgetAllocation | object | Platform percentages |
| AI Agent | similarCampaigns | array[object] | Past campaign references |
| AI Agent | narrative | string | 2-sentence executive summary |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| simulationId | string | Yes | UUID for tracking |
| predictedROI | number | Yes | Falls back to last-known average if model fails |
| predictedRevenue | number | Yes | Estimated revenue in INR |
| confidenceScore | number | Yes | Model confidence |
| riskFactors | array[string] | Yes | May be empty array |
| narrative | string | Yes | Generated summary |
| generatedAt | string (ISO8601) | Yes | Simulation timestamp |
| fallbackUsed | boolean | Yes | True if last-known average was used |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| AI Agent model fails (timeout/API error) | Fallback to last-known average ROI from historical_campaign_data | AI Agent |
| Historical data empty (no past campaigns) | Return prediction with confidenceScore = 0, narrative: "Insufficient historical data" | AI Agent |
| MongoDB insert fails | Return prediction to webhook caller but log error; alert Slack #alerts-mir | MongoDB Insert |
| Invalid webhook payload (missing budget) | Reject with 400: "Missing required field: budget" | Webhook |
| Slack channel #alerts-mir unreachable | Still complete simulation + MongoDB log; send fallback email to {{sanika_email}} | Slack Send |

**Robustness Level:** L3 (mission-critical upsell feature)

## 5. Success Criteria (Assertions)

- [ ] ROI prediction posted to Slack #alerts-mir within 5 minutes of webhook submission
- [ ] Simulation logged to MongoDB with full input params + AI prediction
- [ ] Fallback mechanism engaged when AI model is unavailable (uses last-known average)
- [ ] Confidence score clearly communicated to inform decision-making
- [ ] Webhook response returned to caller within 10s (async processing for AI portion)

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-4.1b/`
Format: JSON array of 5 test cases covering:
- Happy path (complete campaign params, historical data available)
- AI model unavailable (simulate 503 from OpenAI)
- Zero historical data (first-time client)
- Missing budget field (validation error)
- Extreme values (₹10Cr budget, 100 creator count)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| OpenAI-MIR | Credential | GPT-4o AI Agent access |
| MongoDB-MIR | Credential | Write access to simulation_logs collection at `mongodb://localhost:27017/miraya` |
| Slack-MIR | Credential | Bot token with chat:write for #alerts-mir |
| TUC-4.1a | Data dependency | historical_campaign_data collection must exist |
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
