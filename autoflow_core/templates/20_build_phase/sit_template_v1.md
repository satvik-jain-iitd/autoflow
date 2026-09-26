# SIT — System Integration Test Template — v1.0

> End-to-end test across multiple TUCs.
> Feeds `production_sit.py`. Output is the demo's evidence pack.

---

**Client:** `{{Client_Name}}`
**SIT Run Date:** `{{YYYY-MM-DD}}`
**SIT Version:** `v{{X}}`

## Scenario

`{{Scenario description — e.g., "Lead lands → enriched → drafted → reviewed → sent"}}`

### TUC Chain

| Step | TUC ID | TUC Name | Trigger | Mock Data Volume |
|---|---|---|---|---|
| 1 | TUC-1.1a | LinkedIn Scrape → CRM | Synthetic webhook POST | 10 leads |
| 2 | TUC-1.1b | Enrich → Score Lead | Synthetic CRM webhook | 10 enriched records |
| 3 | TUC-1.1c | Personalized Outreach | Synthetic score webhook | 3 scored leads |

## Environment

- n8n instance: `{{sandbox_url}}`
- Credentials: Sandbox set (suffixed `-SANDBOX`)
- MongoDB collection: `sit.{{client}}.{{run_date}}`

## Step-by-Step Expected Behaviour

### Step 1: TUC-1.1a — Lead Ingestion
- [ ] POST synthetic payload to trigger webhook
- [ ] Workflow starts within 5s
- [ ] Email sent within 2 min
- [ ] Lead record created in CRM
- [ ] Checkpoint: verify CRM has 10 new records

### Step 2: TUC-1.1b — Enrichment
- [ ] CRM webhook triggers enrichment
- [ ] All 10 leads enriched (no partial failures)
- [ ] Checkpoint: enrichment score computed for all records

### Step 3: TUC-1.1c — Outreach
- [ ] Score triggers outreach for leads with score > 70
- [ ] Personalized email sent
- [ ] Slack notification sent
- [ ] Checkpoint: verify 3 outreach emails sent

## Performance Bar

| Metric | Target | Actual |
|---|---|---|
| Total execution time (all TUCs) | < 5 min | |
| Per-TUC latency (p95) | < 30s | |
| Error rate | 0% | |

## Rollback Plan (if SIT fails)

1. Identify failing TUC(s)
2. Revert to last known-good workflow JSON from `deployed_workflows/`
3. Re-run SIT on fixed subset
4. If critical path fails → postpone demo, notify consultant

---

_Master template: `autoflow_core/templates/20_build_phase/sit_template_v1.md`_
_Last validated against engine v9 — 2026-05-19_
