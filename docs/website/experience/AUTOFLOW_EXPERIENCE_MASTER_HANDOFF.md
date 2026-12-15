# AutoFlow `/experience/` — Master Research, Architecture & Implementation Handoff

**Last updated:** 2026-12-14  
**Workspace:** `C:\Users\B. Bhavya Sahithi\orca\workspaces\autoflow-experience\autoflow-experience`  
**Branch:** `feature/experience-page` (uncommitted working tree; do not commit/push/merge without explicit user instruction)  
**Purpose:** Central knowledge entry point for future sessions so work continues immediately from verified research, node-level workflow data, and the completed `/experience/` redesign without repeating completed audits or re-analyzing the 149 workflows.

---

## Table of Contents

1. [Source-Document Index](#1-source-document-index)
2. [Reference Website Research & Design Decisions](#2-reference-website-research--design-decisions)
3. [AutoFlow Blueprint Architecture (149 Workflows)](#3-autoflow-blueprint-architecture-149-workflows)
4. [Shared CORE Layer & Cross-Pillar Connections](#4-shared-core-layer--cross-pillar-connections)
5. [Five Pillars & 25 Systems Coverage Index](#5-five-pillars--25-systems-coverage-index)
6. [Redesigned `/experience/` Implementation Architecture](#6-redesigned-experience-implementation-architecture)
7. [Site-Wide Integration & Modified Files](#7-site-wide-integration--modified-files)
8. [Verification & Test Results](#8-verification--test-results)
9. [Verified Facts vs. Known Limitations & Analysis Gaps](#9-verified-facts-vs-known-limitations--analysis-gaps)
10. [Exact Starting Point for Next Session](#10-exact-starting-point-for-next-session)

---

## 1. Source-Document Index

Read these existing files instead of repeating research:

| Document / Artifact | Path | Role & Contents |
|---|---|---|
| **Original Research & Design Spec** | [experience-research-and-workflow-reference.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/experience-research-and-workflow-reference.md) | Live audit of `designed-to-scale.vercel.app` (Section 1), architecture summary (Section 2), business-level specs for all 25 systems (Section 3) and 22 CORE workflows (Section 4), cross-pillar flow diagram (Section 5), UX plan (Sections 6–7), and PR/branch/ALT-copy risks (Section 8). **Preserved untouched.** |
| **Complete 149-Workflow Node Inventory** | [WORKFLOW_NODE_INVENTORY.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/WORKFLOW_NODE_INVENTORY.md) | Deterministic node-by-node & connection-by-connection catalog of all **149 workflows** (`1,667` nodes, `1,609` edges) with exact `n8n-nodes-base.*` types, `typeVersion`, phases, raw JSON parameter summaries (`IF`/`Switch` expressions, trigger paths, schedules, HTTP URLs, JS line counts), and decision branches. |
| **Website Design System** | [DESIGN.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/DESIGN.md) | AutoFlow palette, Archivo typography, spacing scale, copy rules, breakpoints, and the authorized `/experience/` interactive explorer exception (line 76). |
| **Graph Data Catalog (Frontend)** | [workflows-data.js](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/experience/workflows-data.js) | `622,250`-byte static JS bundle exposing `window.AUTOFLOW_WORKFLOW_GRAPH` generated from `registry.json` and all 149 JSON files. **Do not regenerate unless `autoflow_blueprint/` changes.** |
| **Explorer HTML / CSS / JS** | [index.html](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/experience/index.html), [experience.css](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/experience/experience.css), [experience.js](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/experience/experience.js) | Complete redesigned 3-pane interactive SVG workflow explorer + compact SEO directory below. |
| **Blueprint Source of Truth** | [registry.json](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/install/registry.json), [settings.py](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/blueprint/settings.py), [sysbase.py](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/blueprint/sysbase.py) | Master registry of 149 workflows, default settings, 41 Data Table schemas, and shared `MAIN` skeleton generator. |
| **Test Suite** | [experience_page.mjs](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/tests/experience_page.mjs), [csp_no_console_errors.mjs](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/tests/csp_no_console_errors.mjs), [posthog_no_storage.mjs](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/tests/posthog_no_storage.mjs) | Playwright E2E functional/responsive checks, strict CSP check, and cookieless PostHog check. |

---

## 2. Reference Website Research & Design Decisions

Source: [experience-research-and-workflow-reference.md § Section 1 & Section 6](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/experience-research-and-workflow-reference.md#L9-L97).

### What Was Studied on `https://designed-to-scale.vercel.app/`
- **Three-pane interactive workspace** on desktop (`>= 1200px` wide):
  1. **Left `.sidebar`**: Collapsible accordion tree of modules/lessons. Collapses into a slide-out drawer with backdrop and close button on tablet/mobile (`< 960px`).
  2. **Centre `.stage` + `.timeline`**: Interactive SVG diagram canvas with HUD/tools (zoom, fit, fullscreen), inline legend, and bottom numbered timeline scrubber (`Previous` / `Next` / `Replay` / `Pause`).
  3. **Right `.rail` / inspector**: Live contextual guide updating per selected step/node, showing plain-English explanation, changes/rules, and callouts.
- **Interaction & responsiveness mechanics**:
  - Progressive step-by-step highlighting instead of dumping raw diagrams unguided.
  - Keyboard stepping (`ArrowLeft` / `ArrowRight`) and `Escape` to close drawers or exit fullscreen.
  - Automatic hiding of keyboard `<kbd>` hints on touch devices (`hover: none`) and narrow mobile widths (`<= 640px`).

### What AutoFlow Adopted vs. Avoided
- **Adopted**:
  - Three-pane spatial layout (Pillar/System/Core sidebar + SVG node-graph canvas + contextual node inspector) paired with a bottom numbered step timeline.
  - Real `n8n` node graphs (`nodes` + directional `edges` + group lanes) with branch switching so conditional `If` / `Switch` forks trace one real execution path at a time instead of looking like parallel threads.
  - `MAIN → SUB` drill-down with parent breadcrumb stack and `Return to parent` navigation.
  - Pan, zoom, fit-to-canvas, fullscreen canvas, and mobile/tablet slide-out sidebar drawer.
- **Avoided (per [DESIGN.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/DESIGN.md))**:
  - Did **not** copy `designed-to-scale`'s visual skin (`#f4ebe0` parchment, JetBrains Mono, tactile offset shadows, dark mode, or multi-language switcher).
  - Kept strictly inside AutoFlow's design tokens: warm paper `#f1f0ea`, wells `#e8e7df` / `#dce4df`, cards `#f8f7f3`, ink `#101b22`, accent `#176b8a`, human-approval signal `#a4491e`, Archivo typography, hairline borders, sticky `.site-header`, and `.site-footer`.
  - Placed the explorer immediately at the top of `/experience/` (no tall banner hero pushing it below the fold) with the SEO directory compactly below it.

---

## 3. AutoFlow Blueprint Architecture (149 Workflows)

Verified across [registry.json](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/install/registry.json), [settings.py](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/blueprint/settings.py), [sysbase.py](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/blueprint/sysbase.py), and all 149 JSONs under `autoflow_blueprint/workflows/`:

### Aggregate Metrics (Verified from `AUTOFLOW_WORKFLOW_GRAPH` & `registry.json`)
- **Total workflows:** `149` (`127` pillar system workflows across `25` systems + `22` shared `CORE` workflows)
- **Total nodes:** `1,667` across all 149 workflows (`0` empty `note` fields; `0` coordinate collisions; largest single workflow is `SAL2_SUB_11` with `37` nodes and `37` edges)
- **Total edges:** `1,609` (`0` cyclic graphs — all 149 workflows are DAGs)
- **Decision nodes (`if` / `switch`):** `154`
- **Subworkflow calls (`executeWorkflow`):** `414` (`0` broken targets)
- **Human-approval gate nodes (`wait` / `CORE_SUB_55` calls):** `27` (`25` `CORE_SUB_55` call nodes + `2` `wait` nodes inside `CORE_SUB_55`)
- **Disabled optional `ALT` nodes (`disabled: true`):** `15` (pre-built external adapters switched off until credentials are supplied)
- **Canonical Data Tables in `settings.py` (`DATATABLES`):** `41` tables (using `@@TABLE:<name>@@` placeholders resolved by the installer; `workflows-data.js` additionally lists `45` distinct table strings including generic placeholders on `CORE_SUB_52`/`CORE_SUB_62`)
- **Credential references:** `27` unique credential strings across workflows (e.g., `AutoFlow Test Key`, `MAIN SMTP`, `MAIN Telegram bot`, `ALT` OAuth2/Header Auth stubs)

### Universal `MAIN` vs. `SUB` Architecture (`sysbase.py`)
1. **Every `MAIN` workflow** follows the same deterministic safety skeleton (implemented in [sysbase.py](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/autoflow_blueprint/blueprint/sysbase.py#L60-L90)):
   - **Triggers (`TRIGGERS`):** One or more production triggers (`formTrigger`, `webhook`, `scheduleTrigger`, `emailReadImap`) plus a protected `Test webhook` (`Header Auth 'AutoFlow Test Key'`).
   - **Config (`n8n-nodes-base.set`):** Central settings JSON (`kill_switch`, `dry_run`, `test_mode`, `business`, `rules`, `ai`, `store.tables`, `templates`, `approval`, `send`).
   - **Kill Switch Gate (`n8n-nodes-base.if`):** Evaluates `={{ $json.settings.kill_switch }}`. `Yes (True)` → `Stopped by kill switch` (`noOp`); `No (False)` → `Build context`.
   - **Build Context (`n8n-nodes-base.code`):** Produces standardized `ctx = { system, channel, raw, settings, test_mode, now, started_at }`. In test mode, `raw.now` overrides the clock so multi-day schedules replay instantaneously.
   - **Hand Over (`n8n-nodes-base.executeWorkflow`):** Invokes the system's primary `SUB` workflow (plus optional `Answer a link?` → `Show page` / `Return result` `respondToWebhook` nodes on click-link entrypoints).
2. **Every `SUB` workflow** starts with `Start` (`executeWorkflowTrigger`), reads/writes tables exclusively through `CORE_SUB_63` (`Record Store`), drafts messages through `CORE_SUB_54` (`Draft Message`), requests human sign-off via `CORE_SUB_55` (`Approve`), sends via `CORE_SUB_56` (`Send Message`), alerts via `CORE_SUB_61` (`Alert Team`), and logs runs via `CORE_SUB_62` (`Write Run Log`).
3. **Important Execution Truths**:
   - **No static same-port parallel fan-outs:** Batch jobs read due items and loop per item via `executeWorkflow` rather than splitting one port into parallel branches.
   - **Rules before AI:** Deterministic rules, regexes, keyword lists, and integer/fixed math run first; AI (`CORE_SUB_50`, default Ollama `qwen3.5:2b` with `reasoning_effort: "none"`, `<= 4B`) is used only for ambiguous triage/extraction and is explicitly blocked from inventing prices, advice, or dates (`settings.py` `never_state`).
   - **Safety boundaries:** `dry_run: True` by default, `blocked_domains: ["example.com"]`, `CORE_SUB_55` human approval `Wait` forms, and zero automatic money movement.

---

## 4. Shared CORE Layer & Cross-Pillar Connections

Full descriptions live in [experience-research-and-workflow-reference.md § Sections 4 & 5](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/experience-research-and-workflow-reference.md#L1408-L1665), and exact node-by-node graphs live in [WORKFLOW_NODE_INVENTORY.md § Shared CORE Layer](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/WORKFLOW_NODE_INVENTORY.md).

### The 22 CORE Workflows by Responsibility
- **Channel Intake & Safe Send:** `CORE_SUB_51` (Normalize Message), `CORE_SUB_56` (Send Message — internal kill_switch/dry_run/domain checks), `CORE_SUB_61` (Alert Team — Telegram MAIN; Slack/Email/Webhook ALT)
- **Human Gate & Global Error Handling:** `CORE_SUB_55` (Approve — `Wait for decision` / `Wait again` n8n Wait forms), `CORE_MAIN_01` (Error Alert — `errorTrigger` attached to every `MAIN` workflow)
- **Rules & AI Adapters:** `CORE_SUB_50` (LLM Call — Ollama MAIN; OpenRouter/OpenAI/Groq/Anthropic ALT), `CORE_SUB_53` (Classify Message), `CORE_SUB_54` (Draft Message — template + guardrails), `CORE_SUB_59` (Read Document — PDF extraction + >2% math mismatch flagging)
- **Storage, Matching & Telemetry:** `CORE_SUB_63` (Record Store — Data Tables MAIN; Supabase/Sheets/HTTP API ALT), `CORE_SUB_52` (Match & Save Record), `CORE_SUB_70` (Match Records — deterministic payment & sync-key matching), `CORE_SUB_62` (Write Run Log — `core_run_log` & `core_decision_log`)
- **Domain Utilities:** `CORE_SUB_57` (Due Check), `CORE_SUB_58` (Slots & Booking), `CORE_SUB_60` (Checklist Status), `CORE_SUB_64` (Make Document — HTML/Gotenberg PDF), `CORE_SUB_65` (Payment Link — stored/UPI/ALT Razorpay), `CORE_SUB_66` (File Intake), `CORE_SUB_67` (Report Builder), `CORE_SUB_68` (Transcribe Audio), `CORE_SUB_69` (Publish Post — FB/IG/LinkedIn/GBP built disabled until credentialed)

### Verified Cross-Pillar Handoffs
- **Direct subworkflow calls across systems:** `SUP2_SUB_10` → `SUP1_SUB_10` / `SUP4_SUB_10`; `SUP3_SUB_11` → `SAL2_SUB_10`; `SAL4_SUB_11` → `OPS2_SUB_10`; `OPS2_SUB_15` → `SAL2_SUB_10`; `MKT1_SUB_11` & `MKT4_SUB_10` → `MKT3_SUB_10`.
- **Shared Data Table bridges:** `sal_leads` (`SAL-1`, `SAL-3`, `SAL-4`, `SAL-5`, `SUP-2`), `sal_bookings` (`SAL-2`, `SAL-3`, `SUP-1`, `SUP-3`, `SUP-5`), `fin_invoices` (`SAL-4`, `FIN-1`, `FIN-4`), `ops_orders` / `ops_projects` / `ops_tasks` (`OPS-2`, `OPS-3`, `SUP-1`, `SUP-5`), `sup_tickets` (`SUP-2`, `SUP-5`, `MKT-4`), `fin_refund_requests` (`SUP-4` → Finance), `mkt_posts` (`MKT-1` → `MKT-2` → `MKT-4`).

---

## 5. Five Pillars & 25 Systems Coverage Index

Locked pillar order: **1. Marketing → 2. Sales → 3. Customer Support → 4. Finance & Documents → 5. Operations**.  
Business-level specs are in [experience-research-and-workflow-reference.md § Section 3](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/experience-research-and-workflow-reference.md#L167-L1407); complete per-workflow node/edge/condition breakdowns are in [WORKFLOW_NODE_INVENTORY.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/WORKFLOW_NODE_INVENTORY.md).

| Pillar | System ID | Title | MAIN Workflows | SUB Workflows |
|---|---|---|---|---|
| 1. Marketing | `MKT-1` | Recordings into posts | `MKT1_MAIN_01` | `MKT1_SUB_10`, `MKT1_SUB_11` |
| 1. Marketing | `MKT-2` | Posts scheduled | `MKT2_MAIN_01` | `MKT2_SUB_10` |
| 1. Marketing | `MKT-3` | Brand check on every draft | `MKT3_MAIN_01` | `MKT3_SUB_10` |
| 1. Marketing | `MKT-4` | Newsletter drafted | `MKT4_MAIN_01..02` | `MKT4_SUB_10..11` |
| 1. Marketing | `MKT-5` | One performance report | `MKT5_MAIN_01` | `MKT5_SUB_10` |
| 2. Sales | `SAL-1` | Enquiry desk | `SAL1_MAIN_01..05` | `SAL1_SUB_10` |
| 2. Sales | `SAL-2` | First meeting booked | `SAL2_MAIN_01..02` | `SAL2_SUB_10..11` |
| 2. Sales | `SAL-3` | Follow-up of quiet leads | `SAL3_MAIN_01` | `SAL3_SUB_10..11` |
| 2. Sales | `SAL-4` | Quotes and proposals | `SAL4_MAIN_01..03` | `SAL4_SUB_10..12` |
| 2. Sales | `SAL-5` | Outbound to a clean list | `SAL5_MAIN_01..03` | `SAL5_SUB_10..13` |
| 3. Support | `SUP-1` | Status questions answered | `SUP1_MAIN_01` | `SUP1_SUB_10` |
| 3. Support | `SUP-2` | Messages sorted and routed | `SUP2_MAIN_01..03` | `SUP2_SUB_10..12` |
| 3. Support | `SUP-3` | Reminders and rescheduling | `SUP3_MAIN_01..03` | `SUP3_SUB_10..13` |
| 3. Support | `SUP-4` | Returns and refunds checked | `SUP4_MAIN_01..02` | `SUP4_SUB_10..11` |
| 3. Support | `SUP-5` | Feedback and reviews | `SUP5_MAIN_01..03` | `SUP5_SUB_10..13` |
| 4. Finance | `FIN-1` | Overdue invoices chased | `FIN1_MAIN_01..02` | `FIN1_SUB_10..12` |
| 4. Finance | `FIN-2` | Bills and receipts entered | `FIN2_MAIN_01..03` | `FIN2_SUB_10..12` |
| 4. Finance | `FIN-3` | Missing documents chased | `FIN3_MAIN_01..03` | `FIN3_SUB_10..14` |
| 4. Finance | `FIN-4` | Payments matched | `FIN4_MAIN_01..03` | `FIN4_SUB_10..11` |
| 4. Finance | `FIN-5` | Deadlines tracked | `FIN5_MAIN_01..03` | `FIN5_SUB_10..12` |
| 5. Operations | `OPS-1` | Tools kept in sync | `OPS1_MAIN_01..02` | `OPS1_SUB_10..11` |
| 5. Operations | `OPS-2` | Customer onboarding | `OPS2_MAIN_01..04` | `OPS2_SUB_10..15` |
| 5. Operations | `OPS-3` | Orders to fulfilment | `OPS3_MAIN_01..03` | `OPS3_SUB_10..12` |
| 5. Operations | `OPS-4` | Scheduling and dispatch | `OPS4_MAIN_01..02` | `OPS4_SUB_10..11` |
| 5. Operations | `OPS-5` | Hiring shortlist | `OPS5_MAIN_01..04` | `OPS5_SUB_10..13` |

---

## 6. Redesigned `/experience/` Implementation Architecture

### Data Schema (`window.AUTOFLOW_WORKFLOW_GRAPH`)
Defined in [workflows-data.js](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/experience/workflows-data.js):
- `pillars[]`: `{ id, num, name, shortName, outcome, defaultSystem, pillarPage, systems[] }`
- `systems{}`: `{ id, pillar, title, outcome, primaryMain, mains[], subs[] }`
- `coreWorkflows[]`: 22 ordered `CORE_*` keys
- `workflows{}` (149 entries): `{ key, name, kind, system, demoRole, description, tables[], calls[], credentials[], nodes[], edges[] }`
  - Each node: `{ id, type, typeLabel, role, col, row, disabled, group, note, target, branches }`
  - Each edge: `{ from, to, port, label }`

### Interactive Behaviour (`website/experience/experience.js`)
- **Graph Index & Branch-Aware Path Tracing (`buildGraphIndex`, `defaultBranchIndex`, `computeActivePath`)**:
  - Computes `incoming`, `outgoing` (sorted by `port`), and `roots` from `wf.nodes`/`wf.edges`.
  - Smart non-destructive branch defaults: `Kill switch on?` / `Skip...` / `Test mode?` default to the continuing `No (False)` path, and `Switch` routers prefer active `MAIN` routes over `disabled: true` `ALT` stubs.
  - `computeActivePath` walks strictly through `wf.edges` following `state.entryNodeId` and `state.branchChoices` — **timeline steps (`#timeline-steps`) are always generated from the traced graph path**, never hardcoded.
- **SVG Rendering (`renderSvgGraph`, `fitGraphToViewport`, `ensureNodeVisible`)**:
  - Positions nodes on a collision-free grid (`NODE_W = 198`, `NODE_H = 76`, `COL_STEP = 262`, `ROW_STEP = 118`), renders dashed `group` phase boxes, curved Bezier edges with directional `<marker>` arrowheads and branch labels, and clickable/focusable `<g class="svg-node">` elements (`Enter`/`Space` support).
  - `minScale: 0.1` ensures even 35-column workflows fit cleanly in `#canvas-viewport`; `ensureNodeVisible` pans automatically when stepping off-screen while zoomed in.
  - Supports pointer-drag panning, mouse-wheel zoom, `+` / `-` / `Fit`, and `.is-fullscreen` canvas mode (`Esc` exits).
- **Node-Specific Right Inspector (`renderInspector`, `buildWhyText`)**:
  - Never uses generic boilerplate: renders `node.note`, phase/predecessor/successor reasoning (`buildWhyText`), exact `n8n: <type>` & `typeLabel`, disabled ALT notice, safety/approval callout (`isSafetyNode`), input/output summaries, clickable `#insp-incoming` / `#insp-outgoing` connection pills, clickable branch buttons (`#insp-branches-list`), subworkflow drill-down card (`#insp-open-sub`), and workflow metadata (`tables`, clickable `calls`, `credentials`).
- **`MAIN → SUB → Return-to-Parent` Stack (`drillIntoSubworkflow`, `returnToParent`, `unwindStackTo`)**:
  - Pushes `{ workflowKey, selectedNodeId, entryNodeId, branchChoices, systemId }` onto `state.callStack`, updates `#stack-bar` / `#return-parent` / `#stack-trail`, and restores the exact parent branch state and caller node on return.
- **Responsive Drawer, URL Sync & Accessibility**:
  - Under `<= 60rem` (`960px`), `#exp-sidebar` converts to a fixed off-canvas drawer toggled by `#sidebar-toggle` / `#sidebar-close` / `#sidebar-backdrop`.
  - Reads `#<SYSTEM_ID>`, `#<WORKFLOW_KEY>`, `?system=`, and `?workflow=` on initial load; syncs `history.replaceState` on navigation.
  - Hides `#step-play` (`Replay`) under `prefers-reduced-motion: reduce`; `ArrowLeft`/`ArrowRight` step along `#timeline-steps`.

---

## 7. Site-Wide Integration & Modified Files

Pre-existing integration edits preserved on `feature/experience-page`:
- [DESIGN.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/DESIGN.md) — Authorized interactive explorer exception under `## Pictures`.
- [posthog.js](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/assets/analytics/posthog.js) — Sets `page_type: "experience_page"` when `<meta name="page-type" content="experience">`.
- [index.html](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/index.html), [404.html](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/404.html), [README.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/README.md), [llms.txt](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/llms.txt), [sitemap.xml](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/sitemap.xml) — Navigation, footer, drawer, and sitemap/LLM index links to `/experience/`.
- [csp_no_console_errors.mjs](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/tests/csp_no_console_errors.mjs) & [posthog_no_storage.mjs](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/tests/posthog_no_storage.mjs) — Added `/experience/` and Windows `USERPROFILE` path support.

---

## 8. Verification & Test Results

Executed after the final edit to `website/experience/*` (all exited `0`):
- **`node tests/experience_page.mjs`**: `PASS: All redesigned /experience/ checks passed (SVG graphs, 5 pillars, 25 systems, 22 CORE workflows, node inspector, branches, MAIN->SUB->return, zoom/fullscreen, mobile drawer, reduced-motion, CSP, 8 widths 320-1920px).`
- **`node tests/csp_no_console_errors.mjs`**: `PASS` on `/`, `/customer-support-automation/`, `/finance-document-automation/`, `/social-media-automation/`, `/pilot/`, and `/experience/` under the exact CSP header from [website/_headers](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/website/_headers).
- **`node tests/posthog_no_storage.mjs`**: `PASS` on `/`, `/customer-support-automation/`, `/finance-document-automation/`, `/social-media-automation/`, and `/experience/` (`0` cookies, `0` `localStorage` keys).

---

## 9. Verified Facts vs. Known Limitations & Analysis Gaps

### Verified Facts
- All `149` workflow JSONs in `autoflow_blueprint/workflows/`, all `149` entries in `registry.json`, and all `149` graphs in `website/experience/workflows-data.js` match 1-to-1 with zero missing targets or cycles.
- Every node's `type`, `typeLabel`, `role`, `group`, `note`, `target`, `branches`, and `edges` are verified and rendered on `/experience/`.

### Known Limitations & Unresolved Gaps (Do Not Claim Otherwise)
1. **Inline `jsCode` & raw n8n parameter payloads inside the frontend UI**: `workflows-data.js` does not include raw `parameters.jsCode` bodies or `IF`/`Switch` expression operands (only branch labels and blueprint `note` summaries). Consequently, the browser inspector explicitly stays within exported graph metadata and marks runtime payload schemas as unexported rather than inventing them. Raw parameter summaries are now documented in [WORKFLOW_NODE_INVENTORY.md](file:///C:/Users/B.%20Bhavya%20Sahithi/orca/workspaces/autoflow-experience/autoflow-experience/docs/website/experience/WORKFLOW_NODE_INVENTORY.md), while full line-by-line JS bodies inside `code` nodes remain in the individual JSONs under `autoflow_blueprint/workflows/`.
2. **No generator script saved for `workflows-data.js`**: `website/experience/workflows-data.js` exists and is valid, but the ad-hoc script that originally generated it from `autoflow_blueprint/` is not committed in the repo. If `autoflow_blueprint/` changes later, a reproducible generator script should be written.
3. **Human visual / aesthetic inspection pending**: Automated Playwright checks verified zero horizontal overflow (`320px–1920px`), visibility, and DOM/SVG interactions, but a human visual screenshot review of dense 30+ node workflows (e.g., `SAL2_SUB_11` with 37 nodes) at `100%` vs `Fit` scale and on real mobile touchscreens has not yet been performed.
4. **Automated `axe-core` audit not yet run**: Section 7 of `experience-research-and-workflow-reference.md` planned an `axe-core` scan; `tests/experience_page.mjs` checked keyboard/ARIA attributes, but `axe-core` itself was not executed.
5. **Cross-page navigation consistency & `main` branch sync (noted in `experience-research-and-workflow-reference.md` Section 8)**:
   - Verify whether `/social-media-automation/`, `/sales-automation/`, `/customer-support-automation/`, `/finance-document-automation/`, `/operations-automation/`, `/pilot/`, and `/brief/` also need `/experience/` links in their footers/drawers (currently `website/index.html` and `website/404.html` were updated).
   - Verify diff between `feature/experience-page:website/` and `main:website/` before opening a PR so no unintended blueprint files enter deployment.

---

## 10. Exact Starting Point for Next Session

1. **Read only this handoff first** (no need to re-audit `designed-to-scale.vercel.app` or re-scan all 149 workflows).
2. **Visual Polish & Screenshot Check**: Start a local static server on `website/`, capture desktop (`1440x900`), tablet (`768x1024`), and mobile (`375x812`) screenshots of `/experience/` (especially `MKT-1`, `SAL-1`, `SAL2_SUB_11`, and `CORE_SUB_55`), and check readability of `Fit` zoom on wide 30+ node workflows.
3. **Optional `axe-core` + Link Polish**: Run an `axe-core` accessibility check on `/experience/`, decide whether to add `/experience/` footer/drawer links to the 5 pillar pages + `/pilot/` + `/brief/`, and verify `git diff main -- website/` before any commit/PR.
