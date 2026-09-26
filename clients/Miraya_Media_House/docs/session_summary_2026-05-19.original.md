# Miraya Session Summary — 2026-05-19

## Completed Tasks

### Sprint Phase A — Foundation
- Postgres `miraya` database created on `postiz_postiz-db_1` container with the full schema (5 tables: `leads`, `drafts`, `replies`, `creators`, `campaigns`) plus indexes and updated_at triggers. Schema persisted at `clients/Miraya_Media_House/client_specific_scripts/schema.sql`.
- Built 4 reusable sub-workflows on n8n.linkright.in tagged `MIRAYA-SUB`:
  - `MIRAYA-SUB-mongo-raw-insert` (id `T7wTP3FMD7evEtQc`)
  - `MIRAYA-SUB-ai-classify` (id `2Fr743BnSmCfvKlm`)
  - `MIRAYA-SUB-sheet-upsert` (id `sdBfMv9w41zeonXs`)
  - `MIRAYA-SUB-telegram-approval` (id `GkAvz3eg5KF4ERS4`)
- Created tag scheme: `MIRAYA`, `MIRAYA-PBO1`, `MIRAYA-PBO2`, `MIRAYA-PBO3`, `MIRAYA-SUB`.
- Generator pipeline smoke verified end-to-end through linter + validator.

### Sprint Phase B — PBO1 Lead → Outreach → Reply (10 TUCs)
- TUC 1.1a Lead Ingest (RSS HN + ProductHunt, hourly schedule)
- TUC 1.1b Lead Scoring (calls the AI pool)
- TUC 1.1d Sheet Sync to Lead Tracker
- TUC 1.2a LinkedIn CSV Ingest webhook
- TUC 1.2b Draft Generation
- TUC 1.2c Sanika Telegram Approval (send card + callback handler with three branches)
- TUC 1.2d Gmail Send
- TUC 1.3a IMAP Poll (inactive until IMAP credential is wired)
- TUC 1.3b Intent Classifier
- TUC 1.3c Hot Reply Alert

### Sprint Phase C — PBO2 Creator Matching (3 TUCs)
- TUC 2.1a Creator Roster Paste webhook
- TUC 2.2a Creator Embeddings (skeleton stub)
- TUC 2.2b Brand-to-Creator Match (keyword scoring stub)

### Sprint Phase D — PBO3 Campaign Ops (3 TUCs)
- TUC 3.1a Content Approval (reuses Telegram approval sub)
- TUC 3.1b Content Decision Sync
- TUC 3.2 Weekly KPI Cron + AI Analyst Report (scheduled Friday 09:00 IST)

### Sprint Phase E — E2E Smoke + Wrap
- 20 MIRAYA workflows pass static lint (linter caught 2 placeholder bugs pre-deploy)
- 19 of 20 active (TUC 1.3a IMAP inactive due to missing credential)
- Retry+backoff applied to 17 workflows (HTTP/Telegram/Gmail/LLM nodes)

### LLM Pool Infrastructure
- `MIRAYA-CONFIG-LLM-Pool` workflow with Set node holding 53 keys across 8 vendors, plus per-vendor max_tokens/temperature/timeout/RPM/cooldown variables and global `safety_threshold_pct` (default 50%). Editable directly in the n8n UI.
- `MIRAYA-SUB-llm-call-pool` workflow with multi-vendor rotation, exp backoff on 429, 50% threshold capping token budgets only (not timeouts).
- Validated current working model names per vendor against each `/models` endpoint:
  - cerebras: `llama3.1-8b`
  - groq: `llama-3.1-8b-instant`
  - sambanova: `Llama-4-Maverick-17B-128E-Instruct`
  - zhipu: `glm-4.5-air`
  - openrouter: `qwen/qwen3.6-flash`
  - mistral: `open-mistral-nemo`
  - cohere: `command-r-08-2024`
  - gemini: `gemini-2.5-flash`
- Migrated `MIRAYA-SUB-ai-classify` to delegate to the pool — all downstream TUCs auto-rotate vendors transparently.
- RPM counter implemented via `$getWorkflowStaticData('global')` with per-vendor per-minute buckets, fair-share semantics, GC of buckets older than 2 minutes.
- Auto-quarantine of dead keys via the same staticData — 3 consecutive 401/403 cools a key for 30 min, 2 consecutive 429 cools for 5 min, any 200 resets the failure count.
- Adaptive vendor priority informed by key×model heatmap probe: `sambanova,openrouter,cohere,mistral,gemini,cerebras,groq,zhipu`. Sambanova alive 4/4 at 652 ms median.

### Folder Organization on n8n
- Created the folder hierarchy under `Miraya/`:
  - Config (1 workflow)
  - Sub-workflows (5 workflows)
  - PBO1-LeadGen (11 workflows)
  - PBO2-CreatorMatch (3 workflows)
  - PBO3-CampaignOps (3 workflows)
- 23 MIRAYA workflows placed correctly.
- Deleted 30 test workflows named "My workflow X".
- Discovered the n8n internal `/rest/projects/{id}/folders` API endpoints (folder ops not exposed in public API).

### Code Quality + Audits
- Quality sweep epic `miraya-gsv`: 14 issues filed, 13 closed (.gitignore fix, LinkedIn credential leak, SSH key parameterization, infinite recursion bug, crawler regex filter, `integrity_checker.py` rename to `safety_governor.py`, deploy_benchmark consolidation 8→1 file, etc.)
- Workflow linter shipped (`autoflow_core/engine/workflow_linter.py`) and battle-tested on all 28 active LinkRight workflows after fixing 2 false-positive classes (respondToWebhook scoping, node-root webhookId).
- Workflow validator shipped (`autoflow_core/engine/workflow_validator.py`) with error classification (credential / transient / config / unknown).
- LinkedIn ban risk eliminated: 6 auto-scrapers quarantined to `autoflow_core/engine/archive/`. Replacement is the DevTools snippet at `clients/Miraya_Media_House/linkedin_snippet/linkedin_capture.js`.
- Audit subagent confirmed 23/23 MIRAYA workflows route through the LLM pool (zero bypass remaining after legacy migration).
- Legacy `S8mQanGs1z1y6RDN` (`[MIRAYA] Lead Generation / TUC 1: Indian Lead Firehose`) migrated to pool — replaced `lmChatOllama` + langchain agent with HTTP call to `/webhook/miraya-sub-ai-classify`. Renamed to `MIRAYA-PBO1-TUC1.1-LegacyInc42`.
- Smoke test confirmed: real LLM round-trip (sambanova Llama-4-Maverick) returned parsed JSON with `is_relevant: true` and rationale for a Mamaearth funding mock.

### Playbook + Self-Improvement Protocol
- Created `autoflow_core/playbooks/n8n_workflow_playbook.md` — living document for n8n workflow patterns.
- Sections include: DO patterns, DON'T patterns, API endpoints quick-reference, vendor-specific quirks table, debugging recipes, change log.
- Established self-improvement protocol (section 0.1): 8 trigger conditions force a playbook update before continuing. Hard floor is ≥1 change-log entry per n8n session.
- Added Hard Rule 0a to `CLAUDE.md`: read and update playbook before any non-trivial n8n work.
- Documented 18+ learnings today.

### Documentation Artifacts
- Sprint retro at `clients/Miraya_Media_House/sprint_retro_2026-05-19.md`.
- Templates plan (28-artifact consulting-lifecycle suite, ~117 hours total effort) at `clients/Miraya_Media_House/process_templates_plan.md`. Out of scope for the 12h sprint.
- 23 MIRAYA workflow JSON exports archived in `clients/Miraya_Media_House/deployed_workflows/`.

### Git Commits Today (4)
1. Initial Miraya/AutoFlow snapshot + quality sweep
2. Layer 2 validator + linter hardening, audit-tested on 28 active workflows
3. Update CLAUDE.md: current engine file inventory + status snapshot
4. 12h sprint: 20 MIRAYA workflows + LLM pool + playbook + folder organization
5. Pool upgrades: RPM counter, auto-quarantine, adaptive priority + audit exports

---

## Pending Tasks

### High Priority — Sprint Wrap-up
- Populate placeholder environment variables that several workflows depend on:
  - `MIRAYA_LEAD_TRACKER_SHEET_ID`
  - `MIRAYA_CREATOR_ROSTER_SHEET_ID`
  - `MIRAYA_CAMPAIGN_SHEET_ID`
  - `MIRAYA_SANIKA_TG_CHAT_ID`
  - `MIRAYA_SATVIK_TG_CHAT_ID`
  - IMAP credential for Gmail inbox polling
- Sanika live test of TUC 1.2c approval flow (depends on real chat IDs being populated).
- TUC 1.3a IMAP activation once the IMAP credential is created in n8n.

### LLM Credential Triage
- Rotate or replace the cerebras keys — all 4 currently return 401 in heatmap probe.
- Rotate the groq keys — all 4 currently return 401 too.
- Top up zhipu balance (rate-limited / insufficient balance error 1113).
- Audit gemini keys — 4 of 6 return BAD-MODEL or BAD-CONFIG, possibly billing setup issues.

### Quality + Robustness
- Real vector search for TUC 2.2a/2.2b — currently keyword-scoring stub. Use Qdrant or Chroma credential already wired in n8n.
- Liquid AI on Oracle Ollama as cred-independent fallback in the LLM pool (bd `miraya-kgo`).
- Real implementation of TUC 1.2c Edit branch — needs a second LLM round-trip with the edit hint as input.
- Replace TUC 3.2 mocked metrics with real Postgres aggregation queries.

### Crawler Work
- Resume the missing-nodes crawler (bd `miraya-3hj`) — currently 236/324 nodes (73% coverage). Crawler keeps silently failing on some nodes after a while (extract_node_exhaustive returns None without raising).
- Layer 3 deep re-crawl for full schema depth (bd `miraya-f5x`) — current crawler captures only 1 field per action; real n8n nodes have 10-30 fields. Needs crawler enhancement to click Show Advanced toggle and capture defaults + types + required flags + allowed values.

### Templates Plan Execution (28 artifacts, ~117 hours total)
- Sprint 1 — Plan-phase foundation (BRW xlsx, WDD md, PDQ, atomicity rules, implementation guidelines).
- Sprint 2 — Build-phase rigor (unit test template, SIT template, system demo deck).
- Sprint 3 — Educate + hardening (training deck, ops guide, UAT template).
- Sprint 4 — Go-Live + Empower (go-live checklist, support tracker, evals setup).
- Sprint 5 — Change management + CS docs (change order, SOW, biweekly cadence, QBR, scorecard, expansion playbook).
- Sprint 6 — Engine-drafter scripts (the 8 auto-generators).

### Migration + Infra
- Migrate from LinkRight n8n to a Miraya-owned n8n once the Oracle PAYG VM unblocks (bd `miraya-6a2` still in progress).
- Postgres miraya database is applied to Oracle but unused — n8n cannot reach Oracle directly until co-located. Sheets is currently the structured store.

### Production Hardening (Phase 2)
- MongoDB-backed RPM counter for cross-workflow rate-limit enforcement (current implementation is per-workflow via staticData).
- Cost-aware routing — cheaper models first for trivial classifies, premium only when confidence is low.
- Error workflows + dead-letter queues attached to all active workflows (per playbook §1.5 production hardening pattern).
- LangFuse A/B prompt eval integration for TUC 3.2 report quality.

### Open bd Issues
- `miraya-3hj` — Resume crawl: 88 missing nodes
- `miraya-f5x` — Deep re-crawl all 212 nodes for full schema (Layer 3)
- `miraya-kgo` — Investigate Liquid AI models for local Oracle Ollama
- `miraya-fgt` — Closed (legacy migrated)
- `miraya-hta` — R0 PIVOT to LinkRight n8n (sprint executed this)
- `miraya-0he` — R0 Aurora Alive epic (still paused, waiting Oracle)
- `miraya-6a2` — Oracle PAYG procurement (waiting Oracle sales)

### Future Research
- Adaptive vendor priority that auto-reorders based on real recent success rate and latency (currently manual reorder after heatmap probe).
- Auto-quarantine of dead keys is per-workflow now — promote to MongoDB so multiple workflows share the quarantine state.
- Bulk credential rotation script that pulls from a secret-manager source of truth (Vaultwarden or 1Password) and re-seeds the CONFIG Set node.
- Vendor model catalog auto-refresh — daily cron that probes each vendor's `/models` endpoint, updates CONFIG model names if any vendor has deprecated the current pick.
