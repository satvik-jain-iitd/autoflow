# Deep Node-Level Quality Audit — Miraya Workflows (2026-06)

Lead: Sonu (Claude Code). Loop: Aman (OpenCode) + Sanika (Gemini CLI) for fixes.
Goal: har active workflow har real+edge input pe 100% correct high-quality output, best speed,
all edge cases — zero silent-empty / mock / success-but-empty.

---

## Why this audit (context)

UAT suite ne 219/219 pass diya — par wo **synthetic webhook payloads inject karta tha broken nodes ke
downstream**, isliye real production path (jo DB query karta hai) kabhi test hua hi nahi. n8n `status=success`
bolta hai bhale hi node 0 items output kare → "partially completed / bakwas output" jo Satvik ne dekha.

---

## Step 0 — DB Census (2026-06-05, read-only)

- **Postgres: NOT used by any workflow.** Sab MongoDB. (CLAUDE.md is outdated — says Postgres for CRM.)
- MongoDB `autoflow` collections:

| Collection | Count | Note |
|-----------|-------|------|
| lead_raw | 31,186 | RSS inbound leads — healthy |
| node_library | 925 | n8n node docs |
| linkedin_captures | 187 | LinkedIn snippet captures |
| creators | 38 | creator roster |
| drafts | 35 | outreach drafts |
| email_raw | 31 | inbound email |
| pitch_outlines | 23 | |
| creator_raw | 21 | |
| e2e_test | 5 | test data |
| aurora_conversations | 3 | |
| **scout_leads** | **1** | ⚠️ R2-Drafter source — basically EMPTY. R1/R1b scouts not filling it. |

**Live-data gap**: `scout_leads` (LinkedIn people we draft outreach to) me sirf 1 doc. Satvik real leads paste karega
jab R2-Drafter quality validate karni ho.

---

## Step 1 — Harness `autoflow_core/scripts/node_audit.py`

Per-node triage from real execution `runData`: items-out, executionTime(ms), error flag, output sample.
Flags silent-fail = 0 items out OR json.error OR node error, while status=success.

Infra fixes baked in:
- IPv4-forced DNS (Mac→Cloudflare IPv6 route broken → Python `requests` hung ~10s/call; curl auto-fell-back).
- Workflow-list cache `/tmp/miraya_wf_cache.json` (bulk `/workflows?limit=200` = 40s+; cache makes audits instant).

Usage: `python3 autoflow_core/scripts/node_audit.py --scan | <name> | <name> --exec <id> | --list`

### Triage scan (latest exec per workflow) — 9/36 silent-fail, 6 never-executed

| Workflow | status | silent-fail | exec | Priority |
|----------|--------|-------------|------|----------|
| AURORA-R1-ScoutIN | success | **5** | 174487 | P0 (scout fills scout_leads) |
| AURORA-R1b-ScoutUS | success | **2** | 175775 | P0 |
| AURORA-R2-Drafter | success | **2** | 176558 | P0 (money path, 0 drafts) |
| AURORA-R3-ReplyTracker | success | **1** | 176411 | P0 (drops all replies) |
| TUC1.1-LegacyInc42 | **error** | 1 | 176485 | P1 (legacy — maybe deprecate) | ✅ FIXED (was deprecated, Satvik reversed) — rebuilt sink → lead_raw, scoring now preserves lead |
| TUC1.1e-SerpApiDiscovery | success | 1 | 175982 | P2 (may be benign branch) |
| TUC1.3b-IntentClassify | success | 1 | 176248 | P2 |
| TUC1.3c-HotReplyAlert | **error** | 1 | 176261 | P1 | ✅ FIXED — chatId fallback added |
| TUC2.3-PitchOutline | success | 2 | 176339 | P2 |

**Never executed** (unknown state — must trigger to audit): R0-TelegramRouter, EVAL-IntentClassify,
EVAL-LeadScoring, SUB-ManualCapture, SUB-obs-log, SUB-scout-to-captures.

**Clean ✓ (latest exec)**: 21 workflows — BUT most were UAT synthetic-payload execs, so "clean" ≠ real-path
verified. Will re-test with real triggers during their turn.

> ⚠️ Caveat: harness flags silent-fail conservatively. Some 0-item outputs are benign (IF-node unused branch,
> terminal respond). Manual judgement separates real bugs from normal empties — that's the node-level pass.

---

## Per-Workflow Deep Audit

### THE CRITICAL CHAIN — money path is dry at the SOURCE

Dependency: `R1/R1b Scout → scout_leads (Mongo) → R2 Drafter → R3 ReplyTracker`.
scout_leads me sirf **1 garbage doc** hai (`{_id:...}`, zero fields). Pipeline source pe hi tooti hai —
neeche fix kiye bina R2/R3 fix bekaar.

#### R2-Drafter (miraya-86o.1) — node-level

| Node | Expected | Actual | Root cause | Time |
|------|----------|--------|-----------|------|
| Trigger_Schedule | fire every 30m, IST | fires, tz=America/New_York | wrong tz in settings | 0ms |
| Query_UndraftedLeads | leads array from scout_leads | `{"error":"invalid syntax"}` | query expr `={{ JSON.stringify({...}) }}` mis-parsed by mongoDb v1 node | 7ms |
| Filter_RealLeads | pass real leads | 0 (nothing upstream) | downstream of empty query | — |
| (rest never run) | — | — | chain dies at filter | — |

**Compounding**: even with query fixed → scout_leads has 0 matching docs (`fit_score>=7,status:new,drafted≠true`).
So R2 fix is USELESS until scout_leads gets real data (from R1/R1b OR Satvik paste).

#### R1-ScoutIN (miraya-86o.3) — node-level — **lead source dead**

Purpose: Indian startup-news RSS (Inc42, Entrackr, YourStory) se funded-startup leads nikaalo → scout_leads.

| Node | Actual | Root cause | Time |
|------|--------|-----------|------|
| Fetch_Inc42RSS | **timeout 15000ms** | Inc42 feed slow/dead; 15s limit | 33,007ms |
| Fetch_EntrackrRSS | **403 blocked** | Entrackr ne scraper block kiya | 3,158ms |
| Fetch_YourStoryRSS | OK (raw XML) | works | 157ms |
| Parse_RSS_Items (×3) | **0 items** even for YourStory | parser raw XML string ko parse nahi kar pa raha (broken logic) | ~6ms |

Net: 0 leads produced → scout_leads stays empty. 2/3 feeds dead/blocked + parser broken.

#### R3-ReplyTracker (miraya-86o.2) — node-level

Purpose: Gmail reply aaye → classify intent → positive ho to founder ko Telegram alert.

**Bug — Filter_RepliesOnly (10 in → 0 out)**: filter `d.message_id` aur `d.is_reply` check karta hai,
PAR Gmail Trigger output me ye fields hain hi nahi (wo deta hai `id`, `threadId`, `snippet`).
`message_id` to `Normalize_Email` banata hai — jo filter ke BAAD chalta hai. Aur `is_reply` kahin set hi
nahi hota. Root cause: **field mismatch + node ordering** + reply-detection logic missing.
Fix: filter ko raw Gmail fields pe chalao (id + "Re:" subject / In-Reply-To header se reply detect), YA
Normalize ke baad move karo aur is_reply Normalize me set karo.

---

### Remaining workflows
(filled in as each goes through the A→B→C protocol)

### CONFIRMED BUGS (from plan-mode investigation, pre-harness)

| Workflow | Node | Bug | Fix status |
|----------|------|-----|-----------|
| R1-ScoutIN | whole RSS chain | dead feeds + broken parser → 0 leads | ✅ FIXED — replaced with SerpAPI pipeline (6 nodes), data-path verified (7/8 leads score≥7 live) |
| R2-Drafter | Query_UndraftedLeads | mongoDb query expr → `{"error":"invalid syntax"}` → 0 leads | ✅ FIXED — limit in options, no malformed sort |
| R2-Drafter | Trigger_Schedule | timezone America/New_York, should be IST | ✅ FIXED — Asia/Kolkata |
| R3-ReplyTracker | Filter_RepliesOnly | 10 emails in → 0 out (wrong fields: message_id/is_reply don't exist) | ✅ FIXED — id/threadId reply detection + capital-field fallbacks |
| R3-ReplyTracker | Normalize_Email | lowercase field reads (msg.subject) vs Gmail capitalized (msg.Subject) | ✅ FIXED — Subject\|\|subject, From\|\|from, To\|\|to + is_reply added |
| R1b-ScoutUS | whole RSS chain | broken parser `url: "__empty__"`, Check_Dedup 0 out, tz=America/New_York | ✅ FIXED — replaced with 6-node SerpAPI US pipeline, source='serpapi-scout-us', Asia/Kolkata |
| TUC3.2-WeeklyKPIReport | Aggregate metrics | HARDCODED mock data (`leads_scored:42`...) — fake report | ✅ FIXED — replaced with 9-node real MongoDB pipeline (scout_leads/drafts/aurora_conversations), all Code nodes tv=2+runOnceForAllItems |

### ✅ R1-ScoutIN FIXED (miraya-86o.3) — 2026-06-05

Implemented by Sanika (Gemini), arch+spec+QA by Sonu. RSS chain (Inc42/Entrackr/YourStory, all dead) →
replaced with 6-node SerpAPI pipeline:
`Trigger_Schedule(6h, Asia/Kolkata) → Build_Queries(5 D2C niches) → SerpApi_Search → Parse_Organic → Score_Lead → Mongo_Upsert(scout_leads, key=url, upsert)`
- Creds verified: serpApi Rfh9NxfD35QgSVpw, mongoDb ZId1p3cgYHjx3EM3.
- Backup of old 18-node R1: `deployed_workflows/_backups_2026-06-05/R1-ScoutIN_pre-serpapi.json`
- **QA**: live SerpAPI query (beauty/skincare niche) → 10 LinkedIn results, 7/8 score≥7 (real founders:
  Manjul Jain, Mitesh Chauhan, Robin Gupta, Shamika Haldipurkar...). ×5 niches ≈ 35 qualified leads/run.
- Full n8n E2E (Mongo write) confirms on next 6h scheduled run; upsert = TUC1.1f-proven pattern.

### ✅ R2-Drafter FIXED (miraya-86o.1) — 2026-06-05

Implemented by Sanika, QA by Sonu. Harness exec 176997 verified: Query_UndraftedLeads correct params (limit in options, no invalid syntax), Filter_RealLeads sorts by fit_score DESC, timezone=Asia/Kolkata. Junk doc correctly rejected. Pipeline waits for R1 scout_leads population.

### ✅ R3-ReplyTracker FIXED (miraya-86o.2) — 2026-06-05

Implemented by Sanika (Gemini), spec+QA by Sonu. Two bugs fixed:

**Bug 1 — Filter_RepliesOnly** (10 in → 0 out): replaced `d.message_id`/`d.is_reply` (non-existent in Gmail Trigger) with `d.id !== d.threadId` threading rule + `Re:` subject prefix check. Skip own-sent mail via `from.includes('klickbae8yt')`.

**Bug 2 — Normalize_Email**: replaced `msg.subject/from/to` (lowercase, undefined) with `msg.Subject||msg.subject` capital-first fallbacks. Added `is_reply` field to normalized output for downstream AI classifier.

- Backup: `deployed_workflows/_backups_2026-06-05/R3-ReplyTracker_pre-fix.json`
- Deployment verified: node code confirmed correct via API GET, workflow active, timezone=Asia/Kolkata
- E2E confirms on next real reply to klickbae8yt@gmail.com

### ✅ R1b-ScoutUS FIXED (miraya-86o.4) — 2026-06-05

Implemented by Sanika (Gemini), arch+spec+QA by Sonu. Same RSS-dead pattern as R1-ScoutIN → replaced with 6-node SerpAPI pipeline targeting US D2C founders:
`Trigger_Schedule(6h, Asia/Kolkata) → Build_Queries(5 US niches) → SerpApi_Search → Parse_Organic → Score_Lead → Mongo_Upsert(scout_leads, key=url, upsert)`
- US niches: beauty skincare United States, fashion apparel USA, food beverage US, health wellness United States, home decor USA
- `source: 'serpapi-scout-us'` in Parse_Organic (distinguishes US vs IN leads in scout_leads)
- Score_Lead: US geo keywords `/us|usa|united states|america/`
- Creds: serpApi Rfh9NxfD35QgSVpw, mongoDb ZId1p3cgYHjx3EM3.
- Backup: `deployed_workflows/_backups_2026-06-05/R1b-ScoutUS_pre-fix.json`
- Deployment verified: API GET confirms active=True, timezone=Asia/Kolkata, 6 nodes correct.
- Full n8n E2E (Mongo write) confirms on next 6h scheduled run.

### ✅ TUC3.2-WeeklyKPIReport FIXED (miraya-86o.5) — 2026-06-05

Implemented by Sanika (Gemini), arch+spec+QA by Sonu. Single hardcoded `Aggregate metrics` Code node (`leads_scored:42, drafts_sent:18...` — skeleton mock) → replaced with 9-node sequential real-data pipeline:

`Trigger_Schedule → Compute_WeekStart → Query_ScoutLeads(scout_leads) → Count_ScoutLeads → Query_Drafts(drafts) → Count_Drafts → Query_PositiveReplies(aurora_conversations,intent=positive) → Count_Positive → Query_OOOReplies(aurora_conversations,intent=ooo) → Aggregate_KPI → Draft report → Telegram report`

Key fixes:
- All 4 mongoDb find nodes: `typeVersion=1`, credential ZId1p3cgYHjx3EM3, query uses `$gte: week_start` date filter
- All 5 Code nodes: `typeVersion=2`, `mode=runOnceForAllItems` — critical for 0-item upstream resilience
- `replies_oop` typo in Draft report node → `replies_ooo`
- `$('Aggregate metrics')` reference in Draft+Telegram → `$('Aggregate_KPI')`
- Sanika improvement: JSON serialize/deserialize patch on kept nodes covers all nested references
- Backup: `deployed_workflows/_backups_2026-06-05/TUC3.2-WeeklyKPIReport_pre-fix.json`
- Deployment verified: API GET confirms 12 nodes, active=True, timezone=Asia/Kolkata
- E2E confirms on next Friday 09:00 IST scheduled run (real data needed in scout_leads/drafts/aurora_conversations)

### ✅ TUC1.3c-HotReplyAlert FIXED (miraya-86o.6) — 2026-06-05

**Root cause**: UAT test payload missing `chat_id` → `$json.body.chat_id || $json.body.to_chat_id` evaluated to `undefined` → Telegram API: "Bad request: chat_id is empty". Production flow is correct — TUC1.3b always sends `chat_id: '-1003399716516'` to this webhook. Error was test-payload bug, but workflow also lacked defensive fallback.

**Fix (single-line)**: `chatId` expression updated to:
`={{ $json.body.chat_id || $json.body.to_chat_id || '-1003399716516' }}`

Hardcoded fallback = Miraya Telegram group. Workflow now resilient to any caller.

- Backup: `deployed_workflows/_backups_2026-06-05/TUC1.3c-HotReplyAlert_pre-fix.json`
- QA test: POST `{from_email, subject, intent, text, chat_id}` → status=success, exec=177289, Telegram msg_id=198, SMA control group, 600ms
- All 3 nodes green: Hook(0ms,1→1), Send Alert(599ms,1→1), Respond(1ms,1→1)
- Deployment verified: active=True

### ✅ TUC1.1-LegacyInc42 FIXED (miraya-86o.7) — 2026-06-05

**Audit**: Inc42 RSS feed alive (24 items/run), `Score via pool` OK (24), `Is Relevant` filters to 7. Two bugs found:
1. `Log to IN_leads` Google Sheets node = unconfigured stub (`{"resource":"row"}` only) → "Could not get parameter".
2. **Deeper bug**: `Score via pool` (ai-classify httpRequest) RESPONSE *replaces* each item → original lead data (company/title/url/funding) destroyed before the sink. The 7 "relevant" items were identical verdicts with no lead attached.

**Decision history**: first DEPRECATED (overlaps R1-ScoutIN); Satvik then reversed → fix it. Note Inc42 leads are **startup-funding news (company-level)**, NOT LinkedIn profiles, so they belong in `lead_raw` (RSS-news collection, 31k docs) — NOT `scout_leads` (LinkedIn outreach).

**Fix** (rebuild sink, preserve lead):
- Replaced Sheets stub with `Build_LeadDoc` (Code tv2, runOnceForEachItem) → recovers original lead via paired-item `$('Inc42 RSS').item.json` + attaches relevance rationale → `Insert lead_raw` (httpRequest → SUB-mongo-raw-insert, `{collection:'lead_raw', source:'inc42-rss', doc}`).
- Hardened `Inc42 RSS`: onError=continueRegularOutput, retryOnFail, maxTries=3 (feed can 403/timeout).
- Timezone → Asia/Kolkata. Reactivated.
- Sink verified: POST representative doc → 200, inserted into lead_raw. Full E2E on next 6h run.
- Backups: `TUC1.1-LegacyInc42_pre-deprecate.json` + `TUC1.1-LegacyInc42_pre-refix.json`

### ✅ TUC1.1a-LeadIngest FIXED (surfaced in re-scan) — 2026-06-05

**Audit**: Hourly → [RSS HackerNews + RSS ProductHunt] → Normalize → Insert raw (→ SUB-mongo-raw-insert → `lead_raw`). This is the real working ingest behind lead_raw's 31k docs.

**Bug**: `RSS HackerNews` (hnrss.org) intermittently drops the connection ("connection to server closed unexpectedly", 19s) → no error-tolerance → whole hourly run errors, ingest skipped (ProductHunt included). Also tz=America/New_York.

**Fix**: both RSS nodes → onError=continueRegularOutput + retryOnFail (maxTries=3, 2s wait) so one dead feed doesn't kill the run; timezone → Asia/Kolkata. Verified config persisted; E2E on next hourly run.
- Backup: `deployed_workflows/_backups_2026-06-05/TUC1.1a-LeadIngest_pre-fix.json`

### ✅✅ SYSTEMIC: dead-cerebras LLM pin across 4 AI workflows (miraya-86o.9) — 2026-06-05

**THE big find.** Full-workflow scan for `vendor_override` revealed 4 production AI nodes hard-pinned to **cerebras** (`vendor_override:'cerebras'`, `model_override:'llama3.1-8b'`). cerebras keys are dead (404 = invalid model, 401 = invalid keys). Because `vendor_override` forces the pool to try ONLY that vendor (`vendorPrio = [body.vendor_override]`), there was NO fallback — every pinned LLM call returned `{ok:false, error:'all vendors exhausted'}`. The downstream Parse nodes ran anyway → **empty/garbage AI output silently**.

| Workflow | Node | Impact of pin |
|----------|------|---------------|
| AURORA-R2-Drafter | LLM_GenerateDraft | **outreach drafts had no real content** (money path) |
| AURORA-R3-ReplyTracker | Build_ClassifyBody | reply intent never classified |
| AURORA-R0-TelegramRouter | LLM_Route | Aurora command routing dead |
| PBO2-TUC2.3-PitchOutline | Build_LLMBody | pitches generated empty |

**Root cause**: someone hard-pinned cerebras (probably when it was the fast/free favourite), defeating the pool's whole multi-vendor-fallback design. When cerebras keys died, all 4 broke silently.

**Fix**: removed `vendor_override`+`model_override` from all 4 → they now use the pool default `vendor_priority = mistral,gemini,cohere,cerebras,groq,...` (mistral-first, **verified working** — live test `ok:true, vendor_used:mistral`).
- TUC2.3 E2E re-verified: LLM_GeneratePitch ✓ 2471ms, real pitch ("Unlock Ayurvedic Radiance with Ghazal Alagh"), all nodes green.
- R2/R3/R0 override-removal confirmed via re-scan (0 pins remain). E2E on next real trigger.
- Backups: `R2-Drafter_pre-cerebras-fix.json`, `R0-TelegramRouter_pre-cerebras-fix.json`, `R3-ReplyTracker_pre-cerebras-fix.json`, `TUC2.3-PitchOutline_pre-fix.json`
- **Lesson**: never hard-pin a single vendor when a fallback pool exists. Pin = single point of failure.

### ✅ TUC1.1e-SerpApiDiscovery FIXED (86o.9) — 2026-06-05

`Mongo_SaveLeads` used `insert` (no field control) → `E11000 dup key url:null`. Duplicate of working TUC1.1f-REBORN. Fixed: `insert` → `update + updateKey:url + upsert:true` (exact 1.1f mirror). E2E verified: POST Sugar Cosmetics → Mongo_SaveLeads ✓ out=10 (10 profiles upserted), all nodes green. Backup: `TUC1.1e-SerpApiDiscovery_pre-fix.json`.

### 86o.9 closure — re-audit of 'clean' workflows complete

Final scan: 8→4 silent-fail workflows. **Zero real bugs remain** — all 4 are benign:

| Workflow | silent-fail reason | status |
|----------|-------------------|--------|
| R1-ScoutIN (4) | exec 176560 = STALE pre-fix RSS exec; current def = SerpAPI 6-node | clears on next 6h scheduled run |
| R1b-ScoutUS (2) | exec 175775 = STALE pre-fix; current def = SerpAPI | clears on next 6h run |
| R2-Drafter (1) | Query_UndraftedLeads empty (no scored undrafted leads yet); tz now IST ✓ | benign — drafts once R1 populates scout_leads |
| R3-ReplyTracker (1) | no inbound replies yet | benign — fires on real reply |

**The real bugs hiding behind "clean"/synthetic-UAT** (all fixed this session): cerebras LLM pin (×4 wf), obs-log GET/POST 404, TUC1.1a RSS resilience, TUC1.1e upsert, TUC1.1-LegacyInc42 rebuild. Never-executed: R0 (telegram-trigger), 2 dormant SUBs, 2 inactive EVAL — all config-sound.

**Audit epic miraya-86o COMPLETE** — all 9 stories + 2 surfaced bugs (TUC1.1a, systemic cerebras) closed.

### ✅ 6 never-executed workflows audited (miraya-86o.8) — 2026-06-05

Static + caller-scan triage (never-executed → no runData, so config + reachability checked).

| Workflow | active | finding | action |
|----------|--------|---------|--------|
| **SUB-obs-log** | T | **CONFIRMED BUG** — webhook GET-default but R2-Drafter, R3-ReplyTracker, TUC2.3-PitchOutline all POST → silent 404, obs-logging dead pipeline-wide | ✅ FIXED — httpMethod=POST, POST smoke-test 200 `{ok:true, collection:obs.MIR.AUDIT-TEST}` |
| SUB-ManualCapture | T | webhook GET-default; **0 callers (dormant)** — manual lead paste path, not yet wired | latent: set POST when wired (no speculative change to dormant wf) |
| SUB-scout-to-captures | T | webhook POST ✓, mongo find scout_leads → forward to TUC1.2a; **0 callers (dormant)** | config OK — E2E when scout→capture flow invokes it |
| R0-TelegramRouter | T | telegramTrigger control plane, 33 nodes (switch routing, 2 mongoDb, 2 http) — config present | fires on next Aurora bot command; E2E needs live Telegram msg |
| EVAL-IntentClassify | F | inactive eval harness | out of production scope |
| EVAL-LeadScoring | F | inactive eval harness | out of production scope |

**Headline**: obs-log GET/POST mismatch was a real silent-failure — observability events from 3 live workflows never recorded. Now fixed. The 2 dormant SUBs + R0 have sound config; they execute on natural invocation. EVALs are inactive harness.

- Backup: `deployed_workflows/_backups_2026-06-05/SUB-obs-log_pre-fix.json`
- Note: caller scan = full /workflows sweep matching webhook path + execWorkflow id.
