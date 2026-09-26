# n8n Data Tables & Evals Setup — v1.0

> Instrument workflows for evaluation. Without this, Empower phase has no teeth.
> Includes: what to instrument, where to store, how to query, how to surface.

---

## What to Instrument

For each TUC, collect:

| Metric | Collection Point | Storage |
|---|---|---|
| Trigger count | Workflow start | `obs.{{client}}.{{tuc}}` event: `triggered` |
| Success count | Workflow completion | `obs.{{client}}.{{tuc}}` event: `completed` |
| Latency (per execution) | Completion timestamp - start timestamp | `duration_ms` field in `completed` event |
| Error count | Error workflow log | `dlq.{{client}}.{{tuc}}` insert |
| Error categories | Error description → category | `error_category` field |
| AI token cost | LLM node output | `ai_tokens` + `ai_cost` in `completed` event |
| AI quality score | Optional human review | `quality_score` field (1-5) |

## Where to Store

| Data | Storage | Collection |
|---|---|---|
| Execution events | MongoDB | `obs.{{client}}.{{tuc}}` |
| Error records (DLQ) | MongoDB | `dlq.{{client}}.{{tuc}}` |
| Aggregated metrics | n8n Data Tables | `evals_{{client}}` |
| Eval configuration | JSON config file | `autoflow_core/config/evals_{{client}}.json` |

## How to Query

### Last 24 hours — Trigger Count
```javascript
db.getCollection("obs.{{client}}.{{tuc}}")
  .find({ event: "triggered", ts: { $gte: new Date(Date.now() - 24*60*60*1000) } })
  .count()
```

### Last 24 hours — Success Rate
```javascript
const total = db.obs["{{client}}.{{tuc}}"]
  .find({ ts: { $gte: new Date(Date.now() - 24*60*60*1000) } }).count();
const failed = db.obs["{{client}}.{{tuc}}"]
  .find({ event: "failed", ts: { $gte: new Date(Date.now() - 24*60*60*1000) } }).count();
// Success rate: (total - failed) / total
```

### Latency p50/p95
```javascript
db.obs["{{client}}.{{tuc}}"]
  .find({ event: "completed", ts: { $gte: new Date(Date.now() - 7*24*60*60*1000) } })
  .sort({ duration_ms: 1 })
  .toArray()
// p50 = array[Math.floor(array.length * 0.5)].duration_ms
// p95 = array[Math.floor(array.length * 0.95)].duration_ms
```

## How to Surface

### Aurora `/eval` Slash Command
```
/eval {{client}} {{tuc_id}}
```
Returns: Trigger count (24h), success rate, p50/p95 latency, error count

### Weekly Digest (Aurora Auto-Send)
Every Monday 9 AM IST:
- Summary table of all TUCs: triggers, errors, latency
- Week-over-week comparison
- Top 3 alerts / anomalies

### Alert Thresholds

| Metric | Warning | Critical |
|---|---|---|
| Success rate | < 95% | < 90% |
| Latency p95 | > 2x baseline | > 5x baseline |
| Error count (24h) | > 5 | > 20 |
| AI cost spike | > 2x average | > 5x average |

## LangFuse Integration (Optional)

For AI-heavy workflows, integrate LangFuse for prompt-level evals:
1. Deploy LangFuse container via `docker-compose.yml`
2. Add LangFuse node after each AI/LLM call
3. Track: prompt template, response, latency, token usage, user feedback

---

_Master template: `autoflow_core/templates/40_empower_phase/n8n_data_tables_evals_setup_v1.md`_
_Last validated against engine v9 — 2026-05-19_
