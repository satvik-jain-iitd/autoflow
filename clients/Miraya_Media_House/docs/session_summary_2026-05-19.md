# Miraya Session Summary — 2026-05-19

## Completed Tasks

### Sprint Phase A — Foundation
- Postgres `miraya` DB created on `postiz_postiz-db_1` container, full schema (5 tables: `leads`, `drafts`, `replies`, `creators`, `campaigns`) + indexes + updated_at triggers. Schema at `clients/Miraya_Media_House/client_specific_scripts/schema.sql`.
- Built 4 reusable sub-workflows on n8n.linkright.in tagged `MIRAYA-SUB`:
  - `MIRAYA-SUB-mongo-raw-insert` (id `T7wTP3FMD7evEtQc`)
  - `MIRAYA-SUB-ai-classify` (id `2Fr743BnSmCfvKlm`)
  - `MIRAYA-SUB-sheet-upsert` (id `sdBfMv9w41zeonXs`)
  - `MIRAYA-SUB-telegram-approval` (id `GkAvz3eg5KF4ERS4`)
- Tag scheme: `MIRAYA`, `MIRAYA-PBO1`, `MIRAYA-PBO2`, `MIRAYA-PBO3`, `MIRAYA-SUB`.
- Generator pipeline smoke verified e2e → linter + validator.

### Sprint Phase B — PBO1 Lead → Outreach → Reply (10 TUCs)
- TUC 1.1a Lead Ingest (RSS HN + ProductHunt, hourly)
- TUC 1.1b Lead Scoring (calls AI pool)
- TUC 1.1d Sheet Sync → Lead Tracker
- TUC 1.2a LinkedIn CSV Ingest webhook
- TUC 1.2b Draft Generation
- TUC 1.2c Sanika Telegram Approval (card + callback, 3 branches)
- TUC 1.2d Gmail Send
- TUC 1.3a IMAP Poll (inactive, IMAP cred missing)
- TUC 1.3b Intent Classifier
- TUC 1.3c Hot Reply Alert

### Sprint Phase C — PBO2 Creator Matching (3 TUCs)
- TUC 2.1a Creator Roster Paste webhook
- TUC 2.2a Creator Embeddings (skeleton stub)
- TUC 2.2b Brand→Creator Match (keyword scoring stub)

### Sprint Phase D — PBO3 Campaign Ops (3 TUCs)
- TUC 3.1a Content Approval (reuses Telegram approval sub)
- TUC 3.1b Content Decision Sync
- TUC 3.2 Weekly KPI Cron + AI Analyst Report (Fri 09:00 IST)

### Sprint Phase E — E2E Smoke + Wrap
- 20 MIRAYA workflows pass static lint (linter caught 2 placeholder bugs pre-deploy)
- 19/20 active (TUC 1.3a IMAP inactive — cred missing)
- Retry+backoff on 17 workflows (HTTP/Telegram/Gmail/LLM nodes)

### LLM Pool Infrastructure
- `MIRAYA-CONFIG-LLM-Pool` workflow: Set node holding 53 keys across 8 vendors, per-vendor max_tokens/temperature/timeout/RPM/cooldown + global `safety_threshold_pct` (default 50%). Editable in n8n UI.
- `MIRAYA-SUB-llm-call-pool` workflow: multi-vendor rotation, exp backoff on 429, 50% threshold caps token budgets only (not timeouts).
- Validated current model names per vendor via each `/models` endpoint:
  - cerebras: `llama3.1-8b`
  - groq: `llama-3.1-8b-instant`
  - sambanova: `Llama-4-Maverick-17B-128E-Instruct`
  - zhipu: `glm-4.5-air`
  - openrouter: `qwen/qwen3.6-flash`
  - mistral: `open-mistral-nemo`
  - cohere: `command-r-08-2024`
  - gemini: `gemini-2.5-flash`
- Migrated `MIRAYA-SUB-ai-classify` → delegate to pool. Downstream TUCs auto-rotate vendors transparently.
- RPM counter via `$getWorkflowStaticData('global')`: per-vendor per-min buckets, fair-share, GC buckets >2 min old.
- Auto-quarantine dead keys via same staticData: 3 consecutive 401/403 → cool 30 min, 2 consecutive 429 → cool 5 min, any 200 resets fail count.
- Adaptive vendor priority from key×model heatmap probe: `sambanova,openrouter,cohere,mistral,gemini,cerebras,groq,zhipu`. Sambanova alive 4/4 @ 652 ms median.

### Folder Organization on n8n
- Folder hierarchy under `Miraya/`:
  - Config (1 workflow)
  - Sub-workflows (5 workflows)
  - PBO1-LeadGen (11 workflows)
  - PBO2-CreatorMatch (3 workflows)
  - PBO3-CampaignOps (3 workflows)
- 23 MIRAYA workflows placed correctly.
- Deleted 30 test workflows named "My workflow X".
- Discovered n8n internal `/rest/projects/{id}/folders` endpoints (folder ops not in public API).

### Code Quality + Audits
- Quality sweep epic `miraya-gsv`: 14 issues filed, 13 closed (.gitignore fix, LinkedIn cred leak, SSH key parameterization, infinite recursion bug, crawler regex filter, `integrity_checker.py` → `safety_governor.py`, deploy_benchmark consolidation 8→1, etc.)
- Workflow linter shipped (`autoflow_core/engine/workflow_linter.py`), battle-tested on all 28 active LinkRight workflows after fixing 2 false-positive classes (respondToWebhook scoping, node-root webhookId).
- Workflow validator shipped (`autoflow_core/engine/workflow_validator.py`) with error classification (credential / transient / config / unknown).
- LinkedIn ban risk eliminated: 6 auto-scrapers quarantined → `autoflow_core/engine/archive/`. Replacement = DevTools snippet at `clients/Miraya_Media_House/linkedin_snippet/linkedin_capture.js`.
- Audit subagent confirmed 23/23 MIRAYA workflows route through LLM pool (zero bypass after legacy migration).
- Legacy `S8mQanGs1z1y6RDN` (`[MIRAYA] Lead Generation / TUC 1: Indian Lead Firehose`) migrated to pool → replaced `lmChatOllama` + langchain agent with HTTP call to `/webhook/miraya-sub-ai-classify`. Renamed → `MIRAYA-PBO1-TUC1.1-LegacyInc42`.
- Smoke test confirmed: real LLM round-trip (sambanova Llama-4-Maverick) returned parsed JSON `is_relevant: true` + rationale for Mamaearth funding mock.

### Playbook + Self-Improvement Protocol
- Created `autoflow_core/playbooks/n8n_workflow_playbook.md` — living doc for n8n workflow patterns.
- Sections: DO patterns, DON'T patterns, API endpoints quick-ref, vendor-specific quirks table, debugging recipes, change log.
- Self-improvement protocol (§0.1): 8 trigger conditions force playbook update before continuing. Hard floor ≥1 change-log entry per n8n session.
- Added Hard Rule 0a → `CLAUDE.md`: read + update playbook before any non-trivial n8n work.
- 18+ learnings documented today.

### Documentation Artifacts
- Sprint retro → `clients/Miraya_Media_House/sprint_retro_2026-05-19.md`.
- Templates plan (28-artifact consulting-lifecycle suite, ~117h effort) → `clients/Miraya_Media_House/process_templates_plan.md`. Out of scope for 12h sprint.
- 23 MIRAYA workflow JSON exports archived → `clients/Miraya_Media_House/deployed_workflows/`.

### Git Commits Today (4)
1. Initial Miraya/AutoFlow snapshot + quality sweep
2. Layer 2 validator + linter hardening, audit-tested on 28 active workflows
3. Update CLAUDE.md: current engine file inventory + status snapshot
4. 12h sprint: 20 MIRAYA workflows + LLM pool + playbook + folder org
5. Pool upgrades: RPM counter, auto-quarantine, adaptive priority + audit exports

---

## Pending Tasks

### High Priority — Sprint Wrap-up
- Populate placeholder env vars several workflows depend on:
  - `MIRAYA_LEAD_TRACKER_SHEET_ID`
  - `MIRAYA_CREATOR_ROSTER_SHEET_ID`
  - `MIRAYA_CAMPAIGN_SHEET_ID`
  - `MIRAYA_SANIKA_TG_CHAT_ID`
  - `MIRAYA_SATVIK_TG_CHAT_ID`
  - IMAP cred for Gmail inbox polling
- Sanika live test of TUC 1.2c approval flow (needs real chat IDs).
- TUC 1.3a IMAP activation once IMAP cred created in n8n.

### LLM Credential Triage
- Rotate/replace cerebras keys — all 4 → 401 in heatmap probe.
- Rotate groq keys — all 4 → 401.
- Top up zhipu balance (rate-limit / insufficient balance error 1113).
- Audit gemini keys — 4/6 → BAD-MODEL or BAD-CONFIG, likely billing.

### Quality + Robustness
- Real vector search for TUC 2.2a/2.2b — currently keyword stub. Use Qdrant or Chroma cred already wired in n8n.
- Liquid AI on Oracle Ollama → cred-independent fallback in LLM pool (bd `miraya-kgo`).
- Real TUC 1.2c Edit branch — needs 2nd LLM round-trip with edit hint as input.
- Replace TUC 3.2 mocked metrics with real Postgres aggregation queries.

### Crawler Work
- Resume missing-nodes crawler (bd `miraya-3hj`) — 236/324 nodes (73% coverage). Crawler silently fails on some nodes (extract_node_exhaustive returns None, no raise).
- Layer 3 deep re-crawl for full schema depth (bd `miraya-f5x`) — current crawler captures only 1 field per action; real nodes have 10-30 fields. Needs crawler enhancement → click Show Advanced toggle + capture defaults + types + required flags + allowed values.

### Templates Plan Execution (28 artifacts, ~117h total)
- Sprint 1 — Plan-phase foundation (BRW xlsx, WDD md, PDQ, atomicity rules, impl guidelines).
- Sprint 2 — Build-phase rigor (unit test template, SIT template, system demo deck).
- Sprint 3 — Educate + hardening (training deck, ops guide, UAT template).
- Sprint 4 — Go-Live + Empower (go-live checklist, support tracker, evals setup).
- Sprint 5 — Change mgmt + CS docs (change order, SOW, biweekly cadence, QBR, scorecard, expansion playbook).
- Sprint 6 — Engine-drafter scripts (the 8 auto-generators).

### Migration + Infra
- Migrate LinkRight n8n → Miraya-owned n8n once Oracle PAYG VM unblocks (bd `miraya-6a2` in progress).
- Postgres miraya DB applied to Oracle but unused — n8n can't reach Oracle directly until co-located. Sheets = current structured store.

### Production Hardening (Phase 2)
- MongoDB-backed RPM counter for cross-workflow rate-limit enforcement (current = per-workflow via staticData).
- Cost-aware routing — cheap models first for trivial classifies, premium only on low confidence.
- Error workflows + dead-letter queues on all active workflows (per playbook §1.5 production hardening).
- LangFuse A/B prompt eval integration for TUC 3.2 report quality.

### Open bd Issues
- `miraya-3hj` — Resume crawl: 88 missing nodes
- `miraya-f5x` — Deep re-crawl all 212 nodes for full schema (Layer 3)
- `miraya-kgo` — Investigate Liquid AI models for local Oracle Ollama
- `miraya-fgt` — Closed (legacy migrated)
- `miraya-hta` — R0 PIVOT to LinkRight n8n (sprint executed)
- `miraya-0he` — R0 Aurora Alive epic (paused, waiting Oracle)
- `miraya-6a2` — Oracle PAYG procurement (waiting Oracle sales)

### Future Research
- Adaptive vendor priority auto-reorder from real recent success rate + latency (currently manual after heatmap probe).
- Auto-quarantine dead keys → promote per-workflow → MongoDB so multiple workflows share quarantine state.
- Bulk cred rotation script pulling from secret-manager source of truth (Vaultwarden or 1Password) → re-seeds CONFIG Set node.
- Vendor model catalog auto-refresh — daily cron probes each vendor `/models` endpoint, updates CONFIG model names if vendor deprecated current pick.