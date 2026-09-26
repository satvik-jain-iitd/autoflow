# Production Hardening Checklist — Influencer Marketing Vertical — v1.0

> Apply error workflows, fallback, failsafe, retry to influencer marketing workflows.
> Linter auto-checks these. One-line audit script grades each workflow 0-10.

---

**Workflow:** `{{Workflow_Name}}`
**TUC ID:** `{{TUC_ID}}`
**Date:** `{{YYYY-MM-DD}}`

## Per-Workflow Hardening Checklist

### Error Handling
- [ ] Error workflow attached (reference: `error_workflow_pattern_v1.json`)
- [ ] "Continue on Fail" set on all non-critical nodes
- [ ] HTTP Request nodes configured with retry policy (3 retries, exp backoff)
- [ ] Rate-limit handling active for social API nodes (Safety Control Panel pattern)
- [ ] Idempotency keys implemented on all payout write operations

### Social API Rate-Limiting
- [ ] Instagram Graph API: max 200 requests/hour — quota monitor node active
- [ ] TikTok Business API: max 1,000 requests/day — daily counter node active
- [ ] YouTube Data API: max 10,000 requests/day — quota monitor active
- [ ] LinkedIn API: max 100 requests/day — rate limiter configured
- [ ] Rate-limit exceeded → queue execution, retry after reset window
- [ ] Social API token refresh automation configured (no manual refresh needed)

### Resilience
- [ ] Dead-letter queue configured (MongoDB `dlq.{{client}}.{{tuc}}` collection)
- [ ] Credential expiry alerts set (monitor via Aurora `/creds` command)
- [ ] Telegram bot token stored in n8n credential store (never in workflow JSON)
- [ ] MongoDB connection pool limits set (max 100 connections per client)
- [ ] Timeout values set on all HTTP nodes (default: 30s, social API: 60s)

### Payout-Specific Hardening
- [ ] Double-spend prevention: idempotency key on every payout transaction
- [ ] Payout amount validation: min/max thresholds enforced
- [ ] Payout reconciliation workflow: verify against expected amount before execution
- [ ] Manual approval gate for payments above `{{threshold}}` configured
- [ ] Payout audit log writes to immutable MongoDB collection

### Observability
- [ ] Observability emitter logging to MongoDB `obs.{{client}}.{{tuc}}`:
  - `{ event: "triggered", ... }` on start
  - `{ event: "completed", duration_ms: N }` on success
  - `{ event: "failed", error: "..." }` on error
- [ ] "Save Manual Executions" enabled in workflow settings
- [ ] Manual execution run captured as evidence
- [ ] UTM parameter validation node: strip invalid params before CRM insert

### Security
- [ ] No hardcoded secrets in node parameters (all via credential store)
- [ ] No .env values referenced in n8n JSON exports
- [ ] Credential IDs masked in any shared documentation
- [ ] Creator personal data (email, phone, payout info) not logged in execution data
- [ ] Telegram bot token validated — restrict to `{{allowed_chat_ids}}`

## Audit Score

Run: `python3 autoflow_core/engine/workflow_linter.py --hardness-score {{workflow_name}}`

| Category | Max Score | Actual | Notes |
|---|---|---|---|
| Error Handler Attached | 2 | | |
| Retry Policy | 2 | | |
| DLQ Configured | 2 | | |
| Observability Logging | 2 | | |
| Payout Safety | 2 | | |
| **Total** | **10** | | |

**Pass threshold:** 8/10 for L2, 10/10 for L3. Below threshold: fix before go-live.
**Mandatory for payout workflows (TUC 4.x):** Must score 10/10.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
