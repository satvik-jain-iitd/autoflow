# n8n Data Tables & Evals Setup — Influencer Marketing Vertical — v1.0

> Instrument influencer marketing workflows for evaluation.
> Per-TUC metrics to capture across all 6 PBOs.

---

## What to Instrument

### PBO 1 — Lead Generation & CRM (TUCs 1.1a–1.3c)

| Metric | Collection Point | Storage |
|---|---|---|
| Lead count | Workflow start / CRM insert | `obs.{{client}}.pbo1` event: `lead_captured` |
| Score distribution | Lead scoring node output | `score_bucket` field (0-25/26-50/51-75/76-100) |
| Email sent rate | Email node completion | `email_sent` boolean in `completed` event |
| Reply rate | Incoming webhook from email provider | `obs.{{client}}.pbo1` event: `email_reply` |
| Follow-up rate | Follow-up trigger | `obs.{{client}}.pbo1` event: `followup_sent` |

### PBO 2 — Creator Discovery & Matching (TUCs 2.1a–2.3c)

| Metric | Collection Point | Storage |
|---|---|---|
| Creator match accuracy | Manual review tag | `quality_score` field (1-5) in `obs.{{client}}.pbo2` |
| Proposal generation time | Proposal node duration | `duration_ms` in `obs.{{client}}.pbo2` event: `proposal_generated` |
| Creator search results count | Discovery API response | `result_count` field |
| Match acceptance rate | Client confirmation node | `match_accepted` boolean |

### PBO 3 — Campaign Management & Approvals (TUCs 3.1a–3.3c)

| Metric | Collection Point | Storage |
|---|---|---|
| Approval cycle time | Submit timestamp → Approve timestamp | `cycle_time_ms` in `obs.{{client}}.pbo3` |
| Weekly KPI accuracy | KPI report vs actuals comparison | `kpi_accuracy_pct` field |
| Content submission count | Content upload node | `content_count` field |
| Approval rejection rate | Rejection node trigger | `rejected` boolean + `rejection_reason` |

### PBO 4 — Creator Payouts & ROI (TUCs 4.1a–4.2c)

| Metric | Collection Point | Storage |
|---|---|---|
| ROI prediction vs actual | Payout completion → ROI calc | `roi_predicted`, `roi_actual`, `roi_variance_pct` |
| Simulation count | Simulation workflow trigger | `simulation_count` |
| Payout accuracy | Actual payout vs calculated | `payout_variance` field |
| Attribution match rate | Sale/conversion match | `attribution_matched` boolean |

### PBO 5 — Content Repurposing (TUCs 5.1a–5.2c)

| Metric | Collection Point | Storage |
|---|---|---|
| Content repurposing velocity | Source received → repurposed output | `repurpose_time_ms` in `obs.{{client}}.pbo5` |
| Localization turnaround | Source received → localized output | `localization_time_ms` |
| Platform distribution count | Number of platforms published to | `platform_count` field |
| Content format conversion rate | Format changes per content piece | `format_conversions` count |

### PBO 6 — BI & Reporting (TUCs 6.1a–6.1c)

| Metric | Collection Point | Storage |
|---|---|---|
| Report generation time | Report workflow start → delivery | `duration_ms` in `obs.{{client}}.pbo6` |
| Data freshness lag | Last data refresh timestamp | `data_lag_minutes` field |
| Dashboard load time | Dashboard node response | `dashboard_load_ms` |

## Where to Store

| Data | Storage | Collection |
|---|---|---|
| Execution events | MongoDB | `evals.{{client}}.{{tuc}}` |
| Error records (DLQ) | MongoDB | `dlq.{{client}}.{{tuc}}` |
| Aggregated metrics | n8n Data Tables | `evals_influencer_{{client}}` |
| Eval configuration | JSON config file | `industry_verticals/influencer_marketing/config/evals_{{client}}.json` |

## How to Query

### Success Rate (last 7 days)
```javascript
const total = db.evals["{{client}}.{{tuc}}"]
  .find({ ts: { $gte: new Date(Date.now() - 7*24*60*60*1000) } }).count();
const failed = db.evals["{{client}}.{{tuc}}"]
  .find({ event: "failed", ts: { $gte: new Date(Date.now() - 7*24*60*60*1000) } }).count();
// Success rate: (total - failed) / total * 100
```

### Latency p50/p95 (payout workflows)
```javascript
db.evals["{{client}}.pbo4"]
  .find({ event: "completed", ts: { $gte: new Date(Date.now() - 7*24*60*60*1000) } })
  .sort({ duration_ms: 1 })
  .toArray()
// p50 = array[Math.floor(array.length * 0.5)].duration_ms
// p95 = array[Math.floor(array.length * 0.95)].duration_ms
```

### Error Category Breakdown
```javascript
db.dlq["{{client}}.{{tuc}}"]
  .aggregate([
    { $match: { ts: { $gte: new Date(Date.now() - 30*24*60*60*1000) } } },
    { $group: { _id: "$error_category", count: { $sum: 1 } } },
    { $sort: { count: -1 } }
  ])
```

### Creator Match Accuracy (PBO 2)
```javascript
db.evals["{{client}}.pbo2"]
  .aggregate([
    { $match: { event: "match_reviewed" } },
    { $group: { _id: null, avg_score: { $avg: "$quality_score" }, count: { $sum: 1 } } }
  ])
```

## How to Surface

### Aurora `/eval` Slash Command
```
/eval {{client}} {{tuc_id}}
```
Returns: Trigger count (24h), success rate, p50/p95 latency, error categories

### Weekly Digest (Aurora Auto-Send)
Every Monday 9 AM IST:
- Summary table of all 28 TUCs: triggers, errors, latency
- Week-over-week comparison
- Top 3 anomalies (e.g., payout variance spike, creator match quality dip)

### Alert Thresholds

| Metric | Warning | Critical |
|---|---|---|
| Success rate | < 95% | < 90% |
| Creator match quality | < 3.5 / 5 | < 2.5 / 5 |
| Payout variance | > 2% | > 5% |
| Latency p95 | > 2x baseline | > 5x baseline |
| Social API errors (24h) | > 5 rate-limit hits | > 20 rate-limit hits |

## LangFuse Integration (Optional)

For AI-heavy workflows (creator matching, content repurposing):
1. Deploy LangFuse container via `docker-compose.yml`
2. Add LangFuse node after each AI/LLM call in PBO 2 and PBO 5 workflows
3. Track: prompt template, response, latency, token usage, user feedback

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
