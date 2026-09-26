# Production Hardening Checklist — v1.0

> Apply error workflows, fallback, failsafe, retry to existing workflows.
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
- [ ] Rate-limit handling active (Safety Control Panel pattern for high-risk nodes)
- [ ] Idempotency keys implemented on all write operations

### Resilience
- [ ] Dead-letter queue configured (MongoDB `dlq.{{client}}.{{tuc}}` collection)
- [ ] Credential expiry alerts set (monitor via Aurora `/creds` command)
- [ ] Secret rotation cadence documented in ops guide
- [ ] Timeout values set on all HTTP nodes (default: 30s)

### Observability
- [ ] Observability emitter logging to MongoDB `obs.{{client}}.{{tuc}}`:
  - `{ event: "triggered", ... }` on start
  - `{ event: "completed", duration_ms: N }` on success
  - `{ event: "failed", error: "..." }` on error
- [ ] "Save Manual Executions" enabled in workflow settings
- [ ] Manual execution run captured as evidence

### Security
- [ ] No hardcoded secrets in node parameters (all via credential store)
- [ ] No .env values referenced in n8n JSON exports
- [ ] Credential IDs masked in any shared documentation

## Audit Score

Run: `python3 autoflow_core/engine/workflow_linter.py --hardness-score {{workflow_name}}`

| Category | Max Score | Actual | Notes |
|---|---|---|---|
| Error Handler Attached | 2 | | |
| Retry Policy | 2 | | |
| DLQ Configured | 2 | | |
| Observability Logging | 2 | | |
| Credential Hygiene | 2 | | |
| **Total** | **10** | | |

**Pass threshold:** 8/10 for L2, 10/10 for L3. Below threshold: fix before go-live.

---

_Master template: `autoflow_core/templates/40_empower_phase/production_hardening_checklist_v1.md`_
_Last validated against engine v9 — 2026-05-19_
