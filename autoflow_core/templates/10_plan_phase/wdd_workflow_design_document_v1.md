# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `{{TUC_ID}}`
**TUC Name:** `{{TUC_Name}}`
**Client:** `{{Client_Name}}`
**PBO Traced To:** `{{PBO_ID}} — {{PBO_Name}}`
**PBUC Traced To:** `{{PBUC_ID}} — {{PBUC_Name}}`
**Version:** `v{{X}}`
**Date:** `{{YYYY-MM-DD}}`

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook / Schedule / Sheet Change / Email / Other |
| Trigger Node | `{{n8n_node_type}}` |
| Trigger Configuration | |
| Sample Payload (JSON) | ```json {{ }} ``` |

## 2. Node Sequence

```
Step 1: {{NodeName}} — {{Category_Action – Detail}}
  Type: {{n8n_node_type}}
  Parameters:
    - {{param_key}}: {{param_value}}
  Credentials: {{cred_type}}
  Colour zone: {{Blue/Yellow/Purple/Orange/Green/Red/Grey/Teal}}

Step 2: {{NodeName}} — ...
  ...
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Trigger | Blue | Ingestion |
| 2 | Transform | Yellow | Data clean-up |
| 3 | Decision | Orange | Branch logic |
| 4 | Action | Green | Output/delivery |
| 5 | Error | Red | Failure handling |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| {{field}} | string/number/boolean/object | Yes/No | {{sample}} | |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| {{NodeName}} | {{field}} | {{type}} | {{notes}} |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| {{field}} | {{type}} | Yes/No | |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Missing required field | Skip item / Stop workflow | {{NodeName}} |
| HTTP 429 (rate limit) | Retry 3x exp backoff | {{NodeName}} |
| Auth failure | Stop + notify Slack | Error workflow |
| Generic error | Log to MongoDB + alert | Error workflow |

**Robustness Level:** L{{1/2/3}}

## 5. Success Criteria (Assertions)

- [ ] {{Criterion 1 — e.g., "Email 'To' field contains the lead's email address"}}
- [ ] {{Criterion 2 — e.g., "Slack message posted to #leads channel"}}
- [ ] {{Criterion 3 — e.g., "Execution completes under 30 seconds"}}

## 6. Synthetic Data Set

Location: `{{path_to_synthetic_data}}`
Format: JSON array of {{N}} test cases covering:
- Happy path (valid data)
- Missing optional fields
- Empty values
- Malformed data
- Auth expiry scenario

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Google Sheets OAuth2 | Credential | Must have write access to target sheet |
| SendGrid API Key | Credential | Stored in n8n credential store |
| Sub-workflow EmailWithRetry_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `{{Client_Name}}`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Master template: `autoflow_core/templates/10_plan_phase/wdd_workflow_design_document_v1.md`_
