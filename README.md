# AutoFlow Engine — AI Automation Platform & Client Delivery System

Welcome to **AutoFlow** — an end-to-end, self-hosted **n8n automation builder & AI employee generation platform**.

AutoFlow is the core engineering system designed to programmatically crawl, index, design, validate, and deploy cutting-edge n8n workflows across various industry verticals.

---

## 1. System Architecture

```text
AutoFlow/
├── autoflow_core/              <-- [THE ENGINE] Core Python generator, node crawler, validator & infra
│   ├── engine/                 (Core Python logic: generator, validator, parser)
│   ├── crawler/                (Bareeki UI node crawler)
│   ├── infra/                  (Docker, Nginx configs, Oracle VM setup: 80.225.198.184)
│   ├── cron_jobs/              (Self-improving research scripts)
│   ├── playbooks/              (Execution and incident playbooks)
│   └── secrets/                (Global credentials & openrouter_models.txt)
│
├── industry_verticals/         <-- [BLUEPRINTS] Reusable 2026-era industry automation blueprints
│   ├── influencer_marketing/   (Methodology definitions, blueprint templates, shared scripts)
│   └── INDUSTRY_VERTICALS_MASTERPLAN.md
│
├── clients/                    <-- [CLIENT DELIVERABLES] Active client implementations
│   ├── Miraya_Media_House/     (Influencer marketing agency client implementation)
│   │   ├── client_mapping/     (Gap analysis & requirement mapping vs blueprint)
│   │   ├── deployed_workflows/ (Production n8n JSON workflows: Scouts, Drafters, Trackers)
│   │   ├── client_specific_scripts/
│   │   └── build_artifacts/
│   └── Social_Media_Growth/
│
├── sandbox/                    <-- [STAGING] Transient lead processing cache & scratch scripts
└── docs/                       <-- Core AutoFlow architecture plans & technical specs
    ├── autoflow_plan.md
    └── diagrams/
```

---

## 2. Core Implementation Methodology (5 Phases)

AutoFlow strictly operates across 5 phases for every client deployment:
1. **Discover**: Categorize the client into an industry blueprint. Perform a "Gap Analysis" comparing their current needs to the 2026 Best-In-Class standard.
2. **Plan**: Draft a Business Requirement Document (BRD). Gather every specific ID and credential needed without placeholders.
3. **Build**: Programmatically generate valid n8n JSON using technical keys verified via the node library.
4. **Educate**: Guide the client through UAT with training materials and visual maps.
5. **Empower**: Provide post-go-live hypercare and hand over to the client success team.

---

## 3. Infrastructure & Compute

- **Oracle Cloud ARM VM**: `80.225.198.184`
- **Local Ollama Models**: `gemma3:1b`, `llama3.2:1b`, `qwen2.5:1.5b` for zero-latency, zero-cost high-volume extraction.
- **Hosted Model Pool**: OpenRouter fallback pool (Mistral, Gemini Flash, Llama 3.3).
