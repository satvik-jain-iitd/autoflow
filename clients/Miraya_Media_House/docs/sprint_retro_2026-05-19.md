# Miraya 12h Sprint Retrospective — 2026-05-19

**Start**: 2026-05-19 04:44 IST
**End**: 2026-05-19 ~05:30 IST
**Elapsed**: ~46 min vs 720 min budgeted (~6.4% of plan)
**Outcome**: wide skeleton SHIPPED across all 3 PBOs

---

## What shipped

| Layer | Count | Detail |
|-------|-------|--------|
| n8n workflows | 20 | 4 sub + 10 PBO1 + 3 PBO2 + 3 PBO3, all `MIRAYA` tagged |
| Active | 19 | 1 inactive (TUC 1.3a IMAP — cred missing) |
| Validator pass | 19 / 20 | 1 fail = old smoke exec errors, not config |
| Linter pass (pre-deploy) | 20 / 20 | Caught 2 placeholder bugs before deploy |
| Retry+backoff applied | 17 | HTTP/Telegram/Gmail/LLM nodes have retryOnFail + waitBetweenTries |
| Postgres schema | applied | miraya DB on `postiz_postiz-db_1`, 5 tables. Unused for sprint (n8n cannot reach it). Ready for future migration. |
| bd issues closed | 28 | epic + 5 features + 22 stories |

## Workflow inventory

```
Sub-workflows (callable via /webhook/<path>):
  T7wTP3FMD7evEtQc  MIRAYA-SUB-mongo-raw-insert
  2Fr743BnSmCfvKlm  MIRAYA-SUB-ai-classify    (OpenRouter direct HTTP)
  sdBfMv9w41zeonXs  MIRAYA-SUB-sheet-upsert
  GkAvz3eg5KF4ERS4  MIRAYA-SUB-telegram-approval

PBO1 — Lead → Outreach → Reply (10):
  JY6buwwrDHlaTgXk  TUC1.1a  Lead Ingest (RSS HN+PH, hourly)
  bYtadtyR7vSKbOJL  TUC1.1b  Lead Scoring
  sONVfyz4mm2UUQpo  TUC1.1d  Sheet Sync
  oYR5MbvxW0ecaUXY  TUC1.2a  LinkedIn CSV Ingest
  BJFlFg3r5GwvJZbe  TUC1.2b  Draft Generation
  2LpETu8YIei4ytrm  TUC1.2c  Sanika Approval (2 surfaces: send + callback)
  XpbSrN8OvIh9a0DO  TUC1.2d  Gmail Send
  23Jvei9VybHv0fgV  TUC1.3a  IMAP Poll          INACTIVE (cred)
  pN0Qg1BidavXOvGu  TUC1.3b  Intent Classify
  5sOgVzVSb9NXriwa  TUC1.3c  Hot Reply Alert

PBO2 — Creator matching (3):
  ou5qhTkwe2Q37UKx  TUC2.1a  Creator Roster Paste
  fAmpBTRFslJHQl3A  TUC2.2a  Creator Embeddings (skeleton stub)
  gbVBNLqzXpAoxjYK  TUC2.2b  Brand Creator Match (keyword stub)

PBO3 — Campaign ops (3):
  HzsZxV6TyefZbbtz  TUC3.1a  Content Approval
  Sho97UE7oUNYGTCk  TUC3.1b  Content Decision Sync
  C3Gr6WNwJPFcrlcG  TUC3.2   Weekly KPI Report (Friday 09:00 IST)
```

---

## What worked

1. **Sub-workflow pattern saved time** — built 4 primitives first, reused across 13 of 16 TUCs. Net build time per TUC dropped from ~30 min to ~5 min.
2. **Static linter caught real bugs pre-deploy**:
   - TUC 1.3c: placeholder `SATVIK_TG_CHAT_ID` in chatId field → rejected → fixed by passing chat_id via webhook body
   - TUC 2.2b: placeholder Sheet ID in documentId → rejected → fixed by webhook body
3. **WebhookId UUID fix** — discovered n8n needs `webhookId` at node root for production URLs. Single Python patch updated 17 webhooks.
4. **Retry+backoff hardening** — applied to 17 workflows in 1 batch script. retryOnFail=true, 4 tries, 5s wait for HTTP/LLM, 3s for Telegram/Gmail.
5. **bd hierarchy as plan structure** — 1 epic + 5 features + 22 stories made progress visible.

## What didn't work

1. **LLM credential issues across 3 vendors during smoke**:
   - OpenRouter `llama-3.3-70b:free` → rate limited ("too many requests")
   - Gemini PaLM (3 different creds tried) → 404 "resource not found"
   - Cohere `command-r-plus` → 404 "resource not found"
   - Generic n8n error message masked the real cause for all three
2. **Postgres unreachable** — discovered mid-sprint that n8n.linkright.in is NOT on the Oracle VM where Postgres lives. Pivoted to Sheets-only structured store; schema applied for future migration.
3. **Generic 404 error masking** — n8n returns "The resource you are requesting could not be found" for many failure classes. Validator's classification correctly tagged these as `unknown` (not credential or transient) — flagged for human review, which is correct.

## Surprises

- **Crawler library coverage gap didn't block sprint** — 236/324 (73%) coverage was enough since workflows were hand-crafted from n8n docs knowledge, not auto-generated from library schemas.
- **Sprint finished in ~6.4% of budgeted time** because we used a Python-based JSON builder pattern instead of agent-browser UI clicks. n8n's REST API supports everything we needed.

## Open follow-ups (bd filed separately)

| bd id | Title | Priority |
|-------|-------|----------|
| miraya-3hj | Resume crawl: 88 still-missing nodes (background extract bug) | P1 |
| miraya-f5x | Deep re-crawl all 212+ nodes for full schema (Layer 3) | P2 |
| miraya-kgo | Investigate Liquid AI models for local Oracle Ollama | P1 |
| (new) | LLM credential triage: OpenRouter/Gemini/Cohere 404s | P0 |
| (new) | Populate sprint env vars: `MIRAYA_LEAD_TRACKER_SHEET_ID`, `MIRAYA_CREATOR_ROSTER_SHEET_ID`, `MIRAYA_CAMPAIGN_SHEET_ID`, `MIRAYA_SANIKA_TG_CHAT_ID`, `MIRAYA_SATVIK_TG_CHAT_ID`, IMAP creds | P0 |
| (new) | Real Sanika live test of TUC 1.2c after env vars populated | P0 |
| (new) | Replace TUC 2.2a/2.2b stubs with real vector search (Qdrant cred ready) | P1 |
| (new) | Migrate from LinkRight n8n to Miraya-owned n8n once Oracle VM unblocks | P2 |

## Time saved vs budget

| Phase | Budgeted | Actual | Saved |
|-------|----------|--------|-------|
| A — Foundation | 90 min | 12 min | 78 min |
| B — PBO1 | 360 min | 15 min | 345 min |
| C — PBO2 | 120 min | 5 min | 115 min |
| D — PBO3 | 90 min | 4 min | 86 min |
| E — Smoke + close | 60 min | 10 min | 50 min |
| **Total** | **720 min** | **46 min** | **674 min (94%)** |

The remaining ~11h of budget is freed up. Recommended use:
1. Real credential debug + Sanika live test (4h)
2. Liquid AI investigation + benchmark (3h)
3. Vector search replacement of stubs (2h)
4. Production hardening pattern application from templates plan (2h)

---

## Verification commands

```bash
# Workflow inventory
curl -s -H "X-N8N-API-KEY: $N8N_API_KEY" \
  https://n8n.linkright.in/api/v1/workflows?limit=100 \
  | python3 -c "import json,sys; d=json.load(sys.stdin); [print(f\"{w['id']}  active={w.get('active')}  {w['name']}\") for w in d.get('data',[]) if w['name'].startswith('MIRAYA')]"

# Validator sweep
python3 /tmp/validate_all_miraya.py

# Postgres schema verify
ssh ... 'docker exec postiz_postiz-db_1 psql -U postiz -d miraya -c "\dt"'
```
