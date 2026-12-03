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

---

## 4. Target ICPs Across Our 3 Automation Pillars

AutoFlow targets **SMB and boutique founder-led businesses (`5–150` staff)** across **5 regions** (**India Tier 1**, **India Tier 2**, **UK**, **US**, **UAE**) with active demand, healthy websites, and operational bottlenecks — while strictly filtering out national enterprise chains and low-volume solo freelancers.

### Pillar 1 — Sales, Customer Support & Lead Intake
1. **Dental, Med Spa & Aesthetic Clinics** — Cosmetic dental clinics, dermatology practices, and med spas needing instant after-hours WhatsApp/web enquiry triage, slot checks, and CRM/calendar booking.
2. **Interior Design, Architecture & Luxury Real Estate** — Design studios and boutique property brokerages handling high-ticket consultation intake, portfolio qualification, and site-visit scheduling.
3. **Law, Immigration & Business Setup Firms** — Immigration attorneys, visa/Golden Visa consultancies, and corporate formation firms automating structured client case-intake and document checklists.
4. **D2C & E-Commerce Brands (plus Boutique Fitness/Pilates)** — Shopify and WooCommerce brands automating order-status lookups, returns, and omnichannel customer support without per-resolution SaaS markups.

### Pillar 2 — Social Media, Content & Personal Branding
1. **Marketing, Creative & Performance Agencies** — Digital, branding, PR, and SEO agencies scaling multi-client social calendars, ad/content drafts, and approval-gated publishing workflows.
2. **Podcast & Video Production Studios** — B2B podcast networks and video production houses turning raw recordings, transcripts, and briefs into brand-checked LinkedIn, X, and short-form reel drafts.
3. **B2B Consultants, Founders & Advisory Firms** — Growth advisors and founder-led B2B teams building consistent executive personal branding and thought-leadership pipelines from internal notes and calls.
4. **Hospitality, Venues & Lifestyle Brands** — Boutique hotels, restaurants, and consumer experience brands maintaining high-frequency social content pipelines.

### Pillar 3 — Finance, Accounting & Back-Office Ops
1. **Chartered Accountants (CA), CPA, Tax & Audit Firms** — Practices managing GST/VAT, corporate tax, and statutory audits that automate missing client PDF/receipt chasing, extraction, and compliance prep.
2. **Virtual CFO, Payroll & Outsourced Bookkeeping Firms** — Fractional CFO and FinTech ops teams automating vendor bill capture, Xero/QuickBooks/Tally/Zoho categorization, and human-approved ledger posting.
3. **Freight Forwarding, Customs Brokers & Logistics Ops** — Import/export forwarders and customs brokers extracting data from commercial invoices, packing lists, and bills of lading with auditable human sign-off.

