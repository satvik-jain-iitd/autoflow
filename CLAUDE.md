# CLAUDE.md — Miraya / AutoFlow Agent

> **Project SSOT**: `autoflow_plan.md` (full BAOS blueprint) + `Gemini.md` (agent operating rules).
> This file = Claude Code-specific layer on top of those two documents.

---

## Project Overview

**Miraya** is a business automation agency (influencer marketing vertical, India-first) that sells AI-generated n8n workflows to clients. The internal system is called **AutoFlow Agent** — it takes a plain-language TUC (Technical Use Case) and outputs a deployed, tested n8n workflow, zero UI.

**First client = Miraya itself** (dog-fooding at `clients/Miraya_Media_House/`).

---

## Infrastructure

| Component | Detail |
|-----------|--------|
| n8n orchestrator | `https://n8n.linkright.in` (self-hosted) |
| Oracle VM | `80.225.198.184` — 24 GB RAM, 4 OCPUs (ARM64) |
| PostgreSQL | Docker container `postiz_postiz-db_1` — structured CRM, financials, lead scores |
| MongoDB | Native v8.0.20 on VM, port `27017` — raw JSON, AI drafts, n8n node library, vectors |
| Telegram bot | **Aurora** — control plane for founders + consultants |
| Local LLMs | Ollama on VM: `gemma3:1b`, `llama3.2:1b`, `qwen2.5:1.5b` (May 2026 list; the Oct 2026 bench saw `qwen2.5:3b` and others, so check `ollama list` before naming a model). **Model size rule** (Satvik, 13 Dec 2026): a 7B model does not run properly on the VM, never use it. 4B (Gemma 3 4B, Bonsai 4B) runs slowly but works; 1B to 2B is best. 4B is the biggest local model ever. A job that needs 7B-class goes through an API with a key (OpenRouter). **No new model on the VM** (11 Dec 2026: not enough memory). **Before choosing a model, read `autoflow_core/playbooks/oracle_model_guide.md`** (box list of 14 Dec 2026, license per model, which model for which job: smallest that passes). AutoFlow default: `qwen3.5:2b` with thinking off; the build fails on a model above 4B, not on the box, or not allowed for client work |
| Social scheduler | Postiz (Docker on VM) |

**Secrets**: always in `~/Desktop/Secrets/autoflow/.env`. NEVER commit. Already gitignored.

---

## Folder Structure (top level checked against `main` on 2026-12-15; the lines under `autoflow_core/` and `clients/` are from the reorg of 2026-05-19)

```
Miraya/                                   (the repo `autoflow`)
├── README.md                             (front page: what each folder is, where to start)
├── AGENTS.md, CLAUDE.md, Gemini.md      (root operating docs)
├── website/                              (the live website; start with website/README.md)
├── autoflow_blueprint/                   (the product: 25 systems + Core, builder, demo data, installer; start with its README.md)
├── sandbox/                              (tests and experiments: llm_bench/)
├── tests/                                (two browser tests of the website)
├── docs/
│   ├── README.md                         (what each thing in docs/ is)
│   ├── autoflow_plan.md                  (BAOS blueprint SSOT)
│   ├── diagrams/
│   ├── website/                          (design rules, the tools that build and check the site, research/)
│   └── archive/legacy_2026/              (old files kept for history: the README of 3 Dec 2026, plan.md, slack.md, plugins/)
├── autoflow_core/
│   ├── ARCHITECTURE.md
│   ├── engine/                           (libs — reusable, imported by scripts)
│   │   ├── workflow_linter.py            (pre-deploy lint, importable)
│   │   ├── workflow_validator.py         (post-deploy validator)
│   │   ├── safety_governor.py            (rate-limit quotas)
│   │   ├── generator.py                  (TUC → n8n JSON via Mongo node library)
│   │   └── archive/                      (DO NOT RUN — banned LinkedIn scrapers)
│   ├── crawler/                          (node library extraction)
│   │   ├── mass_crawler_v4.py            (HTTP+BS4, flags: --missing, <name>, <start> <end>)
│   │   ├── mass_crawler_v3.py            (DEPRECATED — agent-browser, do not use)
│   │   ├── find_missing_nodes.py         (master list vs Mongo diff)
│   │   └── full_node_list_raw.txt        (325 known n8n nodes)
│   ├── scripts/                          (one-shot operational scripts)
│   │   ├── sprint_sub_workflows.py       (4 reusable subs)
│   │   ├── sprint_pbo1_workflows.py      (10 lead-gen/outreach/reply TUCs)
│   │   ├── sprint_pbo2_pbo3_workflows.py (creator match + campaign ops)
│   │   ├── sprint_llm_pool.py            (CONFIG + pool sub-workflow)
│   │   ├── sprint_organize_folders.py    (n8n folder hierarchy via /rest)
│   │   ├── sprint_e2e_test.py            (webhook chain validator)
│   │   ├── deploy_benchmark_v9.py        (canonical deploy harness, lint+validate)
│   │   ├── production_sit.py             (SIT runner)
│   │   └── resource_provisioner.py
│   ├── playbooks/
│   │   └── n8n_workflow_playbook.md      (living do/don't doc — read+update before n8n work)
│   ├── infra/                            (Docker + Nginx)
│   ├── cron_jobs/
│   └── secrets/                          (gitignored — .env, llm_key_pool.json)
├── industry_verticals/
│   └── influencer_marketing/             (vertical blueprint)
└── clients/
    └── Miraya_Media_House/
        ├── client_data/, client_mapping/, client_specific_scripts/
        ├── deployed_workflows/           (link to ~/Documents/Miraya/automations/deployed_workflows; client data stays in Miraya)
        ├── linkedin_snippet/             (DevTools snippet — manual capture path)
        └── docs/
            ├── session_summary_*.md
            ├── sprint_retro_*.md
            └── process_templates_plan.md
```

**Run convention**: all scripts assume CWD = project root. Examples:
- `python3 autoflow_core/scripts/deploy_benchmark_v9.py`
- `python3 autoflow_core/crawler/find_missing_nodes.py`
- `python3 autoflow_core/engine/workflow_linter.py <path.json>`

Scripts auto-insert `autoflow_core/engine/` into `sys.path` so engine imports work from any sibling subdir.

---

## Methodology (PBO → PBUC → TUC)

Every automation traces to a business goal. Never build from a vague "add row to sheet" requirement.

1. **PBO** — Why (Accelerate Revenue, Reduce Ops Cost, etc.)
2. **PBUC** — What (Get qualified leads, automate creator matching, etc.)
3. **TUC** — How (specific n8n workflow spec, with data schema + success criteria)

Client email sign-off on TUC + data schema = mandatory gate before Build phase.

---

## Hard Rules (Non-Negotiable)

0a. **READ + UPDATE `autoflow_core/playbooks/n8n_workflow_playbook.md`** before any non-trivial n8n work. Every time you discover a new pattern (works or fails), append to the relevant section with a dated change-log entry. This doc is the single source of truth for repeatable n8n recipes — kept living so the next session inherits everything learned.

0. **NO direct LinkedIn login from this machine. EVER.** Satvik's main account got banned in 2026-05 from `linkedin_diagnostic.py` + friends (all quarantined to `autoflow_core/engine/archive/`). Only approved capture path: `clients/Miraya_Media_House/linkedin_snippet/profile_scraper.js` (DevTools snippet, manual trigger, normal human session). Do not revive archived scrapers.
1. **Romanized Hindi** for all plans, docs, notes. Tool names + code = English.
2. **PM language** — Satvik is a PM, not a dev. No unexplained jargon.
3. **Human-in-loop forever** — Sanika reviews every outreach draft. Auto-send = forbidden.
4. **No dummy values** — Never placeholder Sheet IDs, webhook URLs, or creds. Stop and ask.
5. **Safety Control Panel pattern** for LinkedIn/high-risk platforms — dynamic quotas in n8n, never hardcoded.
6. **Rate-limit resilience** — every workflow must handle HTTP 429 with retry/wait logic.
7. **Guided setup** — never ask for a technical ID without providing step-by-step extraction guide.
8. **Stop-and-log mandate** — any error (400, timeout, UI mismatch) → stop, log root cause + fix in session notes BEFORE proceeding.
9. **Model selection** — never assume. Local (Oracle) models: follow `autoflow_core/playbooks/oracle_model_guide.md`, needle before sword. A model is named for a job only after it passed that job in the quality test (`sandbox/llm_bench/model_fitness/`, guide section 5a). Show Pros/Cons from `autoflow_core/secrets/openrouter_models.txt`. Free-tier `:free` models for benchmarks.
10. **Secrets** — `~/Desktop/Secrets/autoflow/.env` only. NEVER in code, commits, or logs.

---

## n8n API Quick Reference

```
Base: https://n8n.linkright.in/api/v1
POST /workflows          → create workflow
PUT  /workflows/{id}     → update workflow
POST /workflows/{id}/activate → activate
GET  /executions         → fetch execution logs
```

Credential IDs are stored in n8n's native credential store — reference by ID only.

---

## Workflow Design Standards

- **Naming**: `[ClientCode]-[PBO]–[PBUC]–[ShortDesc]` (e.g., `MIR-REV-LEADGEN-LinkedInScrape`)
- **Node naming**: `Category_Action – Detail` (e.g., `Trigger_FacebookLeadAd`, `Filter_IsVIP`)
- **Canvas color zones**: Blue=Trigger, Yellow=Transform, Purple=AI, Orange=Logic, Green=Action, Red=Error, Grey=Utility, Teal=Sub-workflow
- **Layout**: main flow left→right, branches go down, error branches down-right
- Sub-workflows extracted whenever same sequence appears 2+ places

---

## Claude Code Tool Assignments

| Task | Tool |
|------|------|
| Planning, architecture | OpenCode / free-tier (NOT Claude Code) |
| Coding Python engine | Claude Code (primary) |
| n8n JSON generation | Claude Code |
| PR review | Gemini CLI + Codex (parallel) |
| Task tracking | `bd` only |
| Web research / scraping | `agent-browser` |
| macOS GUI automation | Peekaboo (Screen Recording + Accessibility perms required) |

---

## Current Status (2026-05-19)

- **Node library**: 239→325 in progress. mass_crawler_v4.py (HTTP+BS4, no browser) running `--missing` batch. Crawler rewrite replaced broken agent-browser v3. Use `python3 autoflow_core/crawler/mass_crawler_v4.py --missing`
- **Aurora R0**: ACTIVE (`xWdEteMKAMxbR7Lv`). Group chat `-1003399716516` (Miraya founders group). Bot = telegram-sma-v2. Re-deploy: `python3 autoflow_core/scripts/sprint_aurora_r0.py --activate`
- **TUC 2.2a/2.2b**: vector search pipeline live. 10 seed creators embedded (Ollama nomic-embed-text 768-dim). Seed more: `python3 autoflow_core/scripts/seed_creator_embeddings.py`
- **Deploy benchmark v9**: wired to pre-deploy linter + post-deploy validator. Old v1-v8 deleted (1049 lines of dup gone)
- **LinkedIn**: all 6 auto-scrapers quarantined to `engine/archive/` after main account ban. Replacement = DevTools snippet at `clients/Miraya_Media_House/linkedin_snippet/linkedin_capture.js` (manual, zero ban risk, auto-CSV download)
- **Quality sweep (`bd miraya-gsv`)**: 14 issues filed, 13 closed
- **vision.md**: still doesn't exist. SSOT name decision deferred per `bd miraya-3wq`
- **Linter+validator audit**: all 28 active LinkRight workflows on `n8n.linkright.in` pass clean

---

## Session Checklist

Before any coding session:
1. `bd ready` — check unblocked issues
2. Check which `deploy_benchmark_vX.py` is latest (currently v9)
3. Confirm Oracle VM is reachable: `ssh -i ~/.ssh/oracle_new opc@80.225.198.184` (Satvik's Mac has no `oracle-vm` alias; checked 14 Dec 2026) or `ping 80.225.198.184`

Before ending session:
1. `bd close <ids>` for completed work
2. `bd sync` then `git push` (remote: GitHub `autoflow`, private)
3. Log any failed attempts in session notes for context continuity

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **linkright-research** (7486 symbols, 8925 relationships, 163 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> If any GitNexus tool warns the index is stale, run `npx gitnexus analyze` in terminal first.

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `gitnexus_impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `gitnexus_detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `gitnexus_query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `gitnexus_context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `gitnexus_impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `gitnexus_rename` which understands the call graph.
- NEVER commit changes without running `gitnexus_detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/linkright-research/context` | Codebase overview, check index freshness |
| `gitnexus://repo/linkright-research/clusters` | All functional areas |
| `gitnexus://repo/linkright-research/processes` | All execution flows |
| `gitnexus://repo/linkright-research/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
