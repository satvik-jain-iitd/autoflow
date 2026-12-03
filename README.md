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

AutoFlow's outbound pipeline (`5,658` unique businesses sourced -> **`4,346` qualified SMB/boutique leads**, **`2,393` Tier A HOT**, `1,312` Anti-ICP filtered out) targets founder-led and mid-market service/commerce businesses across **5 regions**: **India Tier 1** (`1,589`), **India Tier 2** (`1,247`), **US** (`1,069`), **UK** (`901`), and **UAE** (`852`).

### Qualification & Anti-ICP Rules
- **Qualified ICP:** Live healthy website (`HTTP 200`), SMB/boutique footprint (`5–150` staff), active demand or ad/tracking pixels, and identifiable workflow stack (WhatsApp, booking tools, web forms, Shopify/WooCommerce, or finance/tax portals).
- **Strict Anti-ICP (`Tier D`):** National/enterprise chains, broken/parked websites, or low-volume solo freelancers.

### Pillar 1 — Sales, Customer Support & Lead Intake (`1,915` Qualified · `1,044` Tier A HOT)
*Regions:* India T1 (`551`), India T2 (`369`), US (`350`), UAE (`342`), UK (`303`) · *Top Stack Signals:* Paid Ads (`1,327`), WhatsApp (`1,240`), Web Forms (`1,158`), Calendly/Booking (`714`)

| Target ICP Vertical | Qualified Leads | Core Decision Maker | Primary Bottleneck Automated (n8n) |
|---|---:|---|---|
| **Dental, Med Spa & Aesthetic Clinics** | `909` | Clinic Founder, Lead Dentist, Practice Manager | After-hours WhatsApp/web enquiry triage, live slot checks, CRM/calendar booking |
| **Interior Design, Architecture & Real Estate** | `458` (`391` + `67`) | Principal Architect, Studio Founder, Managing Broker | High-ticket project qualification, floor-plan intake, site-visit scheduling |
| **Law, Immigration & Business Setup Firms** | `325` | Managing Partner, Immigration Counsel, Setup Director | Structured visa/case intake, eligibility triage, client document checklists |
| **D2C, E-Commerce & Boutique Fitness** | `158` (`147` + `11`) | Brand Founder, Head of CX, Studio Owner | Order-status lookups, returns/support triage, trial class booking |

*(Plus `65` general local service businesses awaiting sub-segment refinement.)*

### Pillar 2 — Social Media, AI Content & Personal Branding (`1,463` Qualified · `792` Tier A HOT)
*Regions:* India T1 (`444`), India T2 (`306`), US (`306`), UK (`228`), UAE (`179`) · *Top Stack Signals:* Paid Ads (`1,072`), Web Forms (`838`), WhatsApp (`835`), WordPress (`715`), Shopify/Woo (`699`)

| Target ICP Vertical | Qualified Leads | Core Decision Maker | Primary Bottleneck Automated (n8n) |
|---|---:|---|---|
| **Marketing, Creative, AI & Digital Agencies** | `1,148` (`1,060` + `88`) | Agency Founder, Creative Director, Head of Content | Multi-client content repurposing, brand-checked drafts, approval-gated publishing |
| **Podcast & Video Production Studios** | `268` | Studio Founder, Executive Producer | Turning raw shoots, transcripts, and Drive clips into LinkedIn/X/reel packages |
| **B2B Consultants & Advisory Firms** | `31` | Managing Partner, Principal Consultant | Executive personal branding pipelines from founder notes, calls, and memos |
| **Hospitality, Venues & Lifestyle Brands** | `12` | Brand Director, Hospitality Founder | Consistent multi-channel social calendars and campaign asset workflows |

*(Plus `4` general content/advisory leads.)*

### Pillar 3 — Finance, Accounting & Back-Office Ops (`968` Qualified · `557` Tier A HOT)
*Regions:* India T1 (`264`), India T2 (`196`), UK (`189`), US (`166`), UAE (`153`) · *Top Stack Signals:* Finance/Tax Portals (`820`), Web Forms (`562`), Paid Ads (`524`), WhatsApp (`506`)

| Target ICP Vertical | Qualified Leads | Core Decision Maker | Primary Bottleneck Automated (n8n) |
|---|---:|---|---|
| **CA, CPA, Accounting & Tax Firms** | `482` (`477` + `5`) | Managing Partner, Senior CA, CPA Principal | Chasing missing client PDFs/GST/VAT receipts, extraction, statutory prep |
| **Virtual CFO, Payroll & Bookkeeping Firms** | `276` | Fractional CFO, Controller, Operations Director | Vendor bill capture, Xero/QuickBooks/Tally/Zoho coding, approval-gated posting |
| **Freight Forwarding, Customs & Logistics Ops** | `210` | Operations Director, Customs Head, MD | Commercial invoice, packing list, and bill-of-lading extraction with audit trail |

