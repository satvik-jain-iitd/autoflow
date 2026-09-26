# N8n Automation Agency — Industry Verticals Master Plan

> **TAM → SAM → SOM:** Total Addressable Market → Serviceable Addressable Market → Serviceable Obtainable Market
> **Prepared for:** Autoflow (Automation Agency)
> **Date:** 2026-05-19
> **Agency:** Autoflow
> **Framework:** PBO (Primary Business Outcome) → PBUC (Primary Business Use Case) → TUC (Technical Use Case)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Methodology](#2-methodology)
3. [Industry × Sub-Vertical × Use Case Matrix](#3-industry--sub-vertical--use-case-matrix)
4. [Cross-Cutting Automation Patterns](#4-cross-cutting-automation-patterns)
5. [Per-Vertical Deep Dives & Value Propositions](#5-per-vertical-deep-dives--value-propositions)
6. [Priority Matrix: Which Verticals to Target First](#6-priority-matrix-which-verticals-to-target-first)
7. [Campaign Progression Path (Build & Expand)](#7-campaign-progression-path)
8. [Next Steps: From Master Plan to Blueprints](#8-next-steps)

---

## 1. Executive Summary

This document maps the full addressable market for an n8n-powered automation agency. Every business in every industry has repetitive workflows — the opportunity is to identify which have the highest willingness to pay, the clearest ROI story, and the lowest implementation friction.

### TAM (Total Addressable Market)

Any business with recurring digital workflows across 2+ SaaS tools. Conservative estimate: all companies with 5+ employees using cloud software.

### SAM (Serviceable Addressable Market)

Businesses whose workflows are:
- High-volume and repetitive (manual data entry, CRM updates, email follow-ups)
- Cross-tool (data lives across 3+ apps that don't natively integrate)
- Rule-based enough for deterministic n8n logic (no AGI required)

### SOM (Serviceable Obtainable Market)

The subset of SAM where:
- The pain of manual work exceeds the cost of automation ($500-2000/mo retainer)
- Decision-maker can approve spend without IT committee
- We have a proven blueprint (low implementation cost on our side)
- We have existing proof points/credibility

### Core Thesis

**Most automation agencies sell tool-specific integrations (Zapier, Make). We sell outcome-specific blueprints.** A client doesn't want "an n8n workflow" — they want "leads that never fall through the cracks" or "invoices that chase themselves." Each vertical blueprint below is designed to map PBOs (what the client cares about) to PBUCs (what we build) to TUCs (how we build it).

---

## 2. Methodology

### Industry Selection Criteria

Each industry in this master plan is included only if it passes ALL three gates:

| Gate | Question | Pass/Fail |
|------|----------|-----------|
| **G1: Pain Density** | Does this industry have 5+ repetitive cross-tool workflows that employees dread? | Must pass |
| **G2: Willingness to Pay** | Is the ROI of automation measurable AND significant enough to justify $500-2000/mo? | Must pass |
| **G3: n8n Fit** | Can 80%+ of the workflows be built with HTTP Request + Code + AI nodes (no proprietary API dependency)? | Must pass |

### Framework Layers

```
Layer 1: INDUSTRY          — Broad vertical (e.g., Real Estate, Healthcare)
Layer 2: SUB-VERTICAL      — Specific segment (e.g., Property Management, Telemedicine)
Layer 3: USE CASE          — Business function (e.g., Tenant Screening, Appointment Scheduling)
Layer 4: PBO → PBUC → TUC — Our blueprint structure (from influencer_marketing template)
```

### Document Structure Convention

Each vertical gets:
1. A row in the master matrix (this document)
2. A dedicated blueprint file at `industry_verticals/{vertical_name}/blueprint_template.md` following the PBO/PBUC/TUC framework
3. A brief value proposition summary in the Per-Vertical section below

---

## 3. Industry × Sub-Vertical × Use Case Matrix

### Legend

| Icon | Priority |
|------|----------|
| 🅿️0 | Immediate target — active pipeline or existing client |
| 🅿️1 | High priority — blueprint ready, proven demand |
| 🅿️2 | Medium priority — blueprint exists, needs validation |
| 🅿️3 | Low priority — speculative, needs research |
| 📗 | Blueprint exists (link to file) |

---

### V1. Real Estate

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Residential Real Estate** | Lead follow-up automation, CRM sync (MLS→HubSpot), Drip campaigns for buyer/seller segments, Automated property alert emails, Transaction checklist management | 🅿️1 | 📗 `real_estate/` |
| **Property Management** | Tenant screening automation, Rent collection reminders (SMS/Email), Maintenance request routing, Lease renewal workflows, Late fee escalation | 🅿️1 | 📗 `real_estate/` |
| **Commercial Real Estate** | Lease abstract data extraction, Rent roll aggregation, CAM reconciliation, Property financial reporting | 🅿️2 | — |
| **Vacation Rentals (Airbnb/VRBO)** | Automated booking sync (calendar cross-platform), Guest communication sequences, Dynamic pricing sync, Cleaning crew dispatch, Review response automation | 🅿️1 | 📗 `real_estate/` |
| **Real Estate Investment** | Deal sourcing alerts (MLS/RSS), Underwriting calculations, Portfolio tracking dashboards, 1031 exchange timeline tracking | 🅿️3 | — |

**TAM Signal:** Real estate is the largest ad category on Facebook/Meta for a reason — agents spend heavily on leads. The automation ROI story is immediate: "Every lead gets a follow-up in under 5 minutes or you lose the deal."

---

### V2. E-Commerce & Retail

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **DTC Brands** | Order fulfillment automation (Shopify→Shipstation), Abandoned cart SMS/email sequences, Inventory alerts across warehouses, Supplier PO generation, Return/refund processing | 🅿️1 | 📗 `ecommerce/` |
| **Marketplace Sellers (Amazon/Walmart)** | Repricing rule automation, Review monitoring & response, Inventory sync across marketplaces, FBA inbound creation automation, PPC bid adjustment alerts | 🅿️1 | 📗 `ecommerce/` |
| **Wholesale / B2B** | Quote-to-order automation, Bulk pricing sheet processing, EDI document generation, Shipment tracking notifications, Minimum order quantity enforcement | 🅿️2 | — |
| **Dropshipping / Print-on-Demand** | Order routing to suppliers, Fulfillment status sync, Product catalog syndication, Supplier performance tracking | 🅿️3 | — |
| **Brick & Mortar Retail** | POS→Accounting sync, Employee scheduling, Vendor payment scheduling, Loyalty program automation | 🅿️3 | — |

**TAM Signal:** E-commerce operators live in 10+ apps (Shopify, QuickBooks, Gorgias, Klaviyo, Shipstation). They feel the pain of copy-paste between them every single day.

---

### V3. Healthcare

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Telemedicine / Virtual Care** | Appointment scheduling & confirmations, Patient intake form processing, Post-visit follow-ups, Insurance eligibility verification, Prescription refill routing | 🅿️1 | 📗 `healthcare/` |
| **Private Clinics (Dental, Chiro, Derm)** | New patient onboarding sequences, Recall/reappointment automation, Insurance claim status checks, Lab order tracking, Patient feedback collection | 🅿️1 | 📗 `healthcare/` |
| **Mental Health Practices** | HIPAA-compliant booking, Therapist matching automation, Session reminder & intake prep, Progress note template generation, Insurance superbill generation | 🅿️2 | — |
| **MedTech / HealthTech** | Clinical trial data pipelines, Device monitoring alerts, Regulatory filing automation, KPI dashboard for investors | 🅿️3 | — |
| **Pharmacy** | Prescription status alerts, Inventory reorder automation, Insurance verification, Refill reminder campaigns | 🅿️2 | — |

**Important:** Healthcare requires BAA agreements with n8n hosting. Only target HIPAA-aware practices or use de-identified data pipelines.

---

### V4. SaaS & Technology

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **B2B SaaS (Seed-Series A)** | User onboarding sequences (email→in-app→human), Trial-to-paid conversion tracking, Churn risk alerts (usage drop detection), NPS survey automation, Support ticket triage | 🅿️1 | 📗 `saas/` |
| **B2B SaaS (Growth Stage)** | Lead scoring from product signals, Account-based alerting, Revenue reporting pipeline, SSO/JIT provisioning workflows, Customer health score calculations | 🅿️1 | 📗 `saas/` |
| **B2C SaaS / Apps** | Push notification triggers, In-app event→CRM sync, Referral program automation, Usage milestone celebrations, Re-engagement drip sequences | 🅿️2 | — |
| **MarTech / AdTech** | Campaign performance aggregation, Ad spend approval workflows, Creative asset versioning & approval, Cross-platform reporting unification | 🅿️2 | — |
| **HRTech / People Analytics** | Employee lifecycle automation (hire→onboard→promote→exit), Leave approval routing, Payroll data aggregation, Training enrollment automation | 🅿️3 | — |

**TAM Signal:** SaaS founders understand automation ROI innately — they build software for a living. They're also the most likely to want custom n8n over Zapier (pricing elasticity at scale).

---

### V5. Education & Training

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Online Course Creators** | Student enrollment→access provisioning, Cohort email drip sequences, Certificate generation on completion, Payment→LMS sync, Affiliate commission tracking | 🅿️1 | 📗 `education/` |
| **Corporate Training** | LMS→HRIS sync, Course assignment automation, Compliance training reminders, Completion reporting to managers, Feedback collection & analysis | 🅿️2 | — |
| **Tutoring / Test Prep** | Tutor-student matching, Session scheduling & reminders, Progress report generation, Parent communication sequences, Payment→session credit mapping | 🅿️2 | — |
| **Language Learning** | Class scheduling, Homework submission→grading pipeline, Speaking practice scheduling, Level progression automation | 🅿️3 | — |

---

### V6. Financial Services

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Accounting Firms** | Automated invoice generation & follow-up, Bank transaction categorization, Report scheduling (P&L, Balance Sheet), Tax deadline reminder sequences, Client document collection portal | 🅿️1 | 📗 `financial_services/` |
| **Financial Advisors / RIAs** | Rebalancing alerts, Client onboarding (KYC document collection), Portfolio performance report automation, AUM aggregation across custodians, Meeting prep document generation | 🅿️1 | 📗 `financial_services/` |
| **Insurance Brokers** | Policy renewal reminders, Claims status updates, Underwriting data collection, Broker-carrier commission reconciliation, Lead→quote automation | 🅿️2 | — |
| **Lending / FinTech** | Loan application→underwriting pipeline, Document collection & validation, Payment reminder sequences, Escrow tracking, Credit report retrieval automation | 🅿️2 | — |

---

### V7. Legal

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Corporate Law Firms** | Document generation from templates, Contract lifecycle status tracking, IP filing deadline management, Conflict check automation, Client intake & engagement letter generation | 🅿️2 | — |
| **Legal Process Outsourcing** | Document review workflow routing, Court date→calendar sync, Filing status tracking across courts, Invoice→matter code mapping | 🅿️3 | — |
| **Immigration Law** | Case status tracking (USCIS), Document checklist automation, Client status update sequences, Form generation (I-129, I-485), Deadline calendar management | 🅿️2 | — |

**Note:** Legal has high WTP but steep compliance/ethics requirements. Target corporate paralegal teams first — they're the ones doing the manual work and have budget.

---

### V8. Manufacturing & Supply Chain

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Light Manufacturing / CPG** | PO→production scheduling, Inventory reorder point alerts, Supplier communication automation, Quality control checklist routing, Lot/batch tracking | 🅿️2 | — |
| **Warehousing / 3PL** | Inbound shipment scheduling, Pick/pack status notifications, Carrier rate comparison automation, ASN (Advanced Ship Notice) processing, Customer delivery status updates | 🅿️2 | — |
| **Food & Beverage** | Recipe cost calculation automation, Batch production scheduling, Supplier compliance document collection, Expiry date tracking alerts, Regulatory filing pipeline | 🅿️3 | — |

---

### V9. Hospitality & Travel

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Hotels / Boutique Lodging** | Booking→PMS sync, Guest pre-arrival sequences, Post-stay review collection, Housekeeping task assignment automation, Group booking → room block management | 🅿️2 | — |
| **Restaurants (Multi-location)** | Inventory→supplier reorder, Staff scheduling across locations, Reservation→waitlist management, POS→accounting sync, Catering inquiry routing | 🅿️2 | — |
| **Event Venues** | Lead→proposal generation, Event timeline automation, Vendor coordination tracking, Post-event follow-up sequences, Contract→invoice sync | 🅿️2 | — |
| **Co-working Spaces** | Membership→access provisioning, Meeting room booking→billing, Visitor management automation, Member communication sequences, Churn prediction alerts | 🅿️3 | — |

---

### V10. Marketing & Agencies

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Digital Marketing Agencies** | Client reporting dashboards (multi-platform aggregation), Ad spend approval workflows, Creative feedback routing, New client onboarding sequences, Invoice→time tracking sync | 🅿️1 | 📗 `marketing_agencies/` |
| **SEO Agencies** | Rank tracking report automation, Backlink monitoring alerts, Content calendar→publishing pipeline, Client keyword reporting, Competitor analysis aggregation | 🅿️2 | — |
| **Social Media Agencies (← Social_Media_Growth)** | Content scheduling & cross-posting, Engagement monitoring & response, Lead generation from social comments, Influencer outreach automation, Performance report generation | 🅿️0 | 📗 `clients/Social_Media_Growth/` |
| **PR Firms** | Media monitoring alert→client report, Press release distribution workflow, Interview request→calendar scheduling, Clipping aggregation, Crisis communication templates | 🅿️2 | — |
| **Content Studios / Production** | Script→storyboard→review pipeline, Asset delivery automation, Freelancer payment processing, Project status dashboard, Client feedback→revision routing | 🅿️3 | — |

---

### V11. Recruiting & HR

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Staffing Agencies** | Resume→CRM parsing, Job board syndication (multi-posting), Interview scheduling automation, Candidate status update sequences, Background check triggers | 🅿️1 | 📗 `recruiting/` |
| **RPO (Recruitment Process Outsourcing)** | Requisition→sourcing pipeline automation, Offer letter generation, Onboarding task checklist automation, Applicant tracking→HRIS sync, Compliance document collection | 🅿️2 | — |
| **Executive Search** | Candidate sourcing alerts, Confidential profile management, Retainer billing tracking, Client update report generation, Reference check automation | 🅿️3 | — |
| **Internal HR Departments** | Employee onboarding→IT provisioning, Leave→payroll sync, Performance review cycle automation, Training enrollment→completion tracking, Exit interview→offboarding workflow | 🅿️2 | — |

---

### V12. Non-Profit & Government

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **NGOs / Foundations** | Donor acknowledgment sequences, Grant application→review routing, Volunteer scheduling & communication, Impact report generation, Payment→donor CRM sync | 🅿️3 | — |
| **Educational Institutions** | Student application→admissions pipeline, Course registration→billing sync, Alumni communication sequences, Accreditation document collection | 🅿️3 | — |
| **Local Government** | Permit→inspection scheduling, Public records request routing, License renewal reminders, Meeting agenda→minutes publication | 🅿️3 | — |

---

### V13. Media & Publishing

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **News / Blog Networks** | RSS→social cross-posting, Newsletter→subscriber sync, Editorial calendar→assignment tracking, Paywall→billing sync, Syndication licensing automation | 🅿️2 | — |
| **Podcast Production** | Guest scheduling→confirmation, Episode→transcript→shownotes pipeline, Distribution to Spotify/Apple, Ad insertion scheduling, Listener survey→segment selection | 🅿️2 | — |
| **YouTube Channels** | Video→caption→description pipeline, Comment moderation alerts, Community post scheduling, Sponsor integration tracking, Analytics→sponsor report | 🅿️3 | — |

---

### V14. Construction & Trades

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **General Contractors** | Bid→proposal generation, Subcontractor document collection, Change order→budget tracking, Project schedule→customer notifications | 🅿️3 | — |
| **Specialty Trades (Electrical, Plumbing)** | Service call→dispatch routing, Estimate→invoice automation, Permit application tracking, Truck inventory→reorder alerts | 🅿️2 | — |

---

### V15. Automotive

| Sub-Vertical | Use Cases | Priority | Blueprint |
|-------------|-----------|----------|-----------|
| **Car Dealerships** | Lead→CRM→email follow-up automation, Service appointment reminders, Inventory→listing syndication, Trade-in→valuation→offer pipeline | 🅿️2 | — |
| **Auto Parts / Accessories** | Catalog→marketplace sync, Supplier→inventory→reorder pipeline, Cross-reference database lookup automation, Shipping status notifications | 🅿️3 | — |
| **Fleet Management** | Maintenance schedule→reminders, Fuel card→report reconciliation, Driver log→compliance report, Vehicle telemetry alert routing | 🅿️3 | — |

---

## 4. Cross-Cutting Automation Patterns

These patterns repeat across multiple industries. Building a reusable blueprint for each means 80% of a new vertical's workflows are already solved.

| Pattern ID | Pattern Name | Applies To | Reusable Components |
|-----------|-------------|------------|-------------------|
| **CC-1** | Lead Capture → Enrich → Score → Route | V1 (Real Estate), V2 (E-Commerce), V4 (SaaS), V10 (Agencies), V11 (Recruiting), V15 (Auto) | Webhook/catch node, Enrichment API (Clearbit/Hunter), Score logic (Code/LLM), Telegram approval routing |
| **CC-2** | Appointment/Booking → Confirm → Remind → Follow-up | V3 (Healthcare), V5 (Education), V9 (Hospitality), V11 (Recruiting) | Calendar API → SMS/Email reminders → Post-appointment survey/follow-up |
| **CC-3** | Document Generation from Templates | V1 (Real Estate leases), V6 (Financial contracts), V7 (Legal docs), V11 (HR offer letters), V14 (Construction proposals) | Google Docs/PDF template engine → Variable injection → Send/Sign via DocuSign/Hellosign |
| **CC-4** | Invoice → Send → Follow-up → Reconcile | ALL VERTICALS | Accounting API (QuickBooks/Xero) → Email sequence → Payment confirmation → Ledger update |
| **CC-5** | Social Listening → Classify → Engage → Track | V10 (Agencies), V13 (Media) — also client Social_Media_Growth | LinkedIn/Twitter API → LLM intent classification → Human approval → Send |
| **CC-6** | Content Creation → Review → Approve → Publish | V5 (Education courses), V10 (Agencies), V13 (Media/Podcast/YouTube) | AI draft generation → Approval routing (Telegram/Slack) → CMS API → Cross-post |
| **CC-7** | Inbound Lead (any channel) → CRM → Nurture → Handoff | ALL VERTICALS | Webhook/email parser → CRM (HubSpot/Salesforce) → Lead scoring → Assign to sales |
| **CC-8** | Data Sync / ETL (App A → Transform → App B) | ALL VERTICALS | HTTP Request → Code node (transform) → HTTP Request → Error handling + logging |
| **CC-9** | Approval Workflow (Human-in-the-Loop) | ALL VERTICALS | Webhook trigger → Telegram/Slack approval card → Callback → Conditional execution |
| **CC-10** | Onboarding Sequence (New user/employee/student) | V4 (SaaS), V5 (Education), V11 (HR), V12 (Non-profit volunteers) | Trigger event → Multi-step drip → Conditional branching → Completion badge/notification |

### How to Sell Cross-Cutting Patterns

> "You mentioned you spend 6 hours a week chasing invoices. We've solved this exact problem for accounting firms, real estate agencies, and SaaS companies — the blueprint is already built. It takes us 2 days to adapt it to your stack."

This is the core moat: **vertical blueprints are repeatable, cross-cutting patterns are reusable.**

---

## 5. Per-Vertical Deep Dives & Value Propositions

### V1: Real Estate

**One-liner Value Prop:** Never lose a lead because you forgot to follow up — every inquiry gets a personalized response within 5 minutes, 24/7.

**Pain Point:** Real estate agents juggle MLS, CRM, email, calendar, and DocuSign. Leads that take >5 minutes to respond to go cold. 78% of buyers choose the agent who responds first.

**ROI Story:** 
- An agent closing 12 deals/year at $10K commission = $120K revenue
- Automation recovers even 1 additional deal/year = 8.3% revenue lift
- Cost of automation: ~$500/mo = $6K/year → **20x ROI**

**Client examples:** Keller Williams teams, Compass agents, Property management firms with 100+ units.

---

### V2: E-Commerce & Retail

**One-liner Value Prop:** Stop copy-pasting between Shopify, QuickBooks, and Gorgias — your orders, inventory, and customer support stay in sync automatically.

**Pain Point:** A DTC brand with 50+ orders/day spends 2-3 hours/day on manual data entry between sales channel, fulfillment, accounting, and support.

**ROI Story:**
- 3 hrs/day × 250 days = 750 hrs/year of manual work
- At $25/hr VA cost = $18,750/year
- Automation at $500-1000/mo = $6-12K/year → **1.5-3x direct savings** before counting faster fulfillment/reduced errors

**Client examples:** 7-figure Shopify brands, Amazon FBA sellers with 100+ SKUs, multi-channel brands.

---

### V3: Healthcare

**One-liner Value Prop:** Your staff spends 40% of their day on the phone confirming appointments — we automate that so they can focus on patients.

**Pain Point:** A 3-provider clinic gets 80+ appointment calls/day. No-shows cost $200-500/slot. Manual insurance verification takes 10 min/patient.

**ROI Story:**
- 15% no-show reduction from automated reminders × 200 appointments/month × $250 avg = $7,500/month recovered
- Insurance verification at 10 min/patient × 30 patients/day = 5 hrs/day saved
- **Combined: ~$90K/year savings for $500/mo automation (15x ROI)**

**Important:** Requires HIPAA-compliant n8n deployment. We bundle this as a premium tier.

---

### V4: SaaS & Technology

**One-liner Value Prop:** Plug the leaks in your customer journey — from trial signup to paid conversion to churn prevention, every signal triggers a timely action.

**Pain Point:** SaaS teams have data in 12+ tools (Stripe, HubSpot, Intercom, Mixpanel, Slack, Notion). They KNOW they should automate but are too busy building product.

**ROI Story:**
- 5% improvement in trial→paid conversion from automated onboarding sequences
- At 500 trials/month × $50/mo plan × 5% = +$15K MRR
- Automation at $1K/mo → **15x ROI in monthly recurring revenue**

**Client examples:** Seed-stage B2B SaaS (5-20 employees), growth-stage (20-100 employees) with dedicated ops person.

---

### V5: Education & Training

**One-liner Value Prop:** Stop manually enrolling students, sending certificates, and chasing payments — your courses run themselves.

**Pain Point:** Course creators with 500+ active students manually grant LMS access, send cohort emails, and issue certificates. Every new cohort = a week of setup work.

**ROI Story:**
- 10 hrs/week of admin work × $50/hr = $26K/year
- Delayed enrollment = students churn before first lesson
- Automation at $500/mo → **4x ROI + better retention**

---

### V6: Financial Services

**One-liner Value Prop:** Instead of chasing clients for documents and chasing payments from clients, your firm spends 100% of billable hours on actual client work.

**Pain Point:** An accounting firm with 100 clients sends 400+ invoice reminders/month manually. Tax document collection is a 30-email back-and-forth per client.

**ROI Story:**
- 20 hrs/month saved on billing follow-ups + 15 hrs/month on document collection
- At $150/hr billable rate = $63K/year recovered capacity
- Automation at $1K/mo = $12K/year → **5x ROI**

---

### V7-V15: (Brief)

Each additional vertical follows the same pattern:

| Vertical | One-Liner Pain | Typical Monthly Retainer | Estimated Deal Velocity |
|----------|---------------|------------------------|----------------------|
| **Legal** | "Your paralegals spend 60% of their time on document assembly and deadline tracking — both fully automatable." | $1,000-2,000/mo | 2-4 weeks |
| **Manufacturing** | "Every late PO or expired supplier cert costs you production time. We catch it before it stops the line." | $500-1,500/mo | 4-8 weeks |
| **Hospitality** | "Your front desk spends 2 hours/day on booking confirmations and review responses that software can handle in 2 minutes." | $500-1,000/mo | 2-4 weeks |
| **Recruiting** | "Your recruiters spend 30% of their week scheduling interviews and posting jobs — we automate both so they focus on closing." | $750-1,500/mo | 1-3 weeks |
| **Media** | "Publishing a single piece of content across 5 platforms takes 45 minutes of manual work. We make it 30 seconds." | $500-1,000/mo | 1-2 weeks |

---

## 6. Priority Matrix: Which Verticals to Target First

### Scoring Methodology

Each vertical is scored on four dimensions (1-5 scale):

| Dimension | Weight | What It Measures |
|-----------|--------|-----------------|
| **Pain Density** | 30% | How many hours/week of manual work exists in the average target business |
| **Willingness to Pay** | 30% | Is the ROI measurable? Can the buyer authorize $500-2000/mo without IT? |
| **Blueprint Readiness** | 20% | How much of our existing work (Social_Media_Growth, LinkedIn automation) transfers directly? |
| **Deal Velocity** | 20% | How quickly can we go from first conversation to signed client? |

### Priority Scorecard

| Rank | Vertical | Pain (30%) | WTP (30%) | Blueprint (20%) | Velocity (20%) | Weighted Score |
|------|----------|-----------|-----------|----------------|---------------|----------------|
| **1** | **Marketing Agencies** (V10) | 5 | 5 | 5 | 5 | **5.0** |
| **2** | **E-Commerce & Retail** (V2) | 5 | 5 | 4 | 4 | **4.6** |
| **3** | **Real Estate** (V1) | 5 | 5 | 3 | 4 | **4.4** |
| **4** | **SaaS & Technology** (V4) | 4 | 5 | 4 | 3 | **4.1** |
| **5** | **Healthcare** (V3) | 5 | 4 | 3 | 3 | **3.9** |
| **6** | **Financial Services** (V6) | 4 | 5 | 3 | 3 | **3.9** |
| **7** | **Recruiting & HR** (V11) | 4 | 4 | 3 | 4 | **3.8** |
| **8** | **Education** (V5) | 3 | 3 | 3 | 4 | **3.2** |
| **9** | **Hospitality** (V9) | 3 | 3 | 2 | 3 | **2.8** |
| **10** | **Legal** (V7) | 4 | 4 | 1 | 2 | **2.9** |
| **11** | **Media & Publishing** (V13) | 3 | 3 | 3 | 3 | **3.0** |
| **12** | **Manufacturing** (V8) | 4 | 3 | 1 | 2 | **2.7** |
| **13** | **Automotive** (V15) | 3 | 3 | 2 | 3 | **2.8** |
| **14** | **Construction** (V14) | 3 | 3 | 1 | 2 | **2.4** |
| **15** | **Non-Profit/Govt** (V12) | 3 | 1 | 2 | 1 | **1.8** |

### Phase-Based Rollout

```
PHASE 1 (Now — Q3 2026): BUILD MOAT
  Target: V1 (Real Estate), V2 (E-Commerce), V10 (Marketing Agencies)
  Goal: 3-5 clients across these, prove the blueprint model
  Why: Highest pain + WTP + our existing work directly feeds V10
  
PHASE 2 (Q3-Q4 2026): EXPAND HORIZONTALLY
  Target: V4 (SaaS), V3 (Healthcare), V6 (Financial Services)
  Goal: Expand to 10-15 total clients, build reusable cross-cutting patterns
  Why: Cross-cutting patterns from Phase 1 (CC-1/CC-4/CC-7) directly apply
  
PHASE 3 (2027): DEEPEN VERTICALS
  Target: All remaining V7-V15
  Goal: Have a blueprint and 2+ reference clients in every major vertical
  Why: At this stage, the cross-cutting library covers 80% of any new vertical
```

---

## 7. Campaign Progression Path

Each engagement follows a standard progression from narrow task automation to full-process partnership:

```
STAGE 1: TASK AUTOMATION (Month 1)
  ↓                      "We automate your most painful repetitive task"
  ↓                      Price: $500-800/mo setup + monthly
  ↓                      Example: "Invoice follow-up emails"
  ↓
STAGE 2: PROCESS AUTOMATION (Month 2-3)
  ↓                      "We connect the dots across 3-5 tools"
  ↓                      Price: $800-1,500/mo
  ↓                      Example: "Invoice → Send → Follow-up → Reconcile → Report"
  ↓
STAGE 3: DEPARTMENT AUTOMATION (Month 4+)
  ↓                      "We automate an entire department's workflow stack"
  ↓                      Price: $1,500-3,000/mo
  ↓                      Example: "Full finance ops pipeline including billing, collections, reporting"
  ↓
STAGE 4: EMBEDDED PARTNERSHIP (Ongoing)
  ↓                      "We're your fractional automation team"
  ↓                      Price: $3,000-5,000/mo retainer
  ↓                      Example: "Continuous improvement, new workflow discovery, monitoring"
```

### Cross-Sell Map: Moving Clients Across Verticals

Once a client trusts us in one area, adjacent needs open:

| Entry Vertical | Adjacent Upsell 1 | Adjacent Upsell 2 |
|---------------|-------------------|-------------------|
| Real Estate (Lead gen) | Finance ops (Commission tracking) | Marketing (Social content automation) |
| E-Commerce (Orders) | Customer support (Ticket routing) | Marketing (Abandoned cart, reviews) |
| SaaS (Onboarding) | Sales (Lead scoring) | Customer success (Churn prevention) |
| Healthcare (Scheduling) | Billing (Insurance claims) | Marketing (Patient recall campaigns) |
| Agency (Social media) | Client reporting | Finance (Invoice → payment) |

---

## 8. Next Steps: From Master Plan to Blueprints

### Immediate Actions

| Action | Owner | Timeline | Output |
|--------|-------|----------|--------|
| Create Phase 1 blueprint files (V1, V2, V10) | Planning | Week 1-2 | `industry_verticals/{real_estate,ecommerce,marketing_agencies}/blueprint_template.md` |
| Validate pain points with 3-5 prospects per vertical | Sales | Week 2-4 | Updated value propositions + pricing |
| Build 2 cross-cutting pattern templates (CC-1, CC-4) | Engineering | Week 2-3 | Reusable n8n workflow JSON exports |
| Create 1-page pitch decks per Phase 1 vertical | Marketing | Week 3-4 | PDF decks + landing pages |
| First 3 clients live on Phase 1 verticals | Sales+Eng | Month 2 | Reference case studies |

### How to Use This Document

1. **New prospect calls:** Open this doc → find their vertical → read the one-liner value prop and ROI story → adapt to their specific tool stack
2. **Deciding what to build next:** Check the Priority Matrix → highest score with no blueprint yet → that's your next blueprint project
3. **Pricing a new engagement:** Reference the retainer bands per vertical in Section 5 → adjust for scope (Stage 1 vs 4 from Section 7)
4. **Growing a client:** Use the Cross-Sell Map → pitch the adjacent vertical use case

### File Structure

```
industry_verticals/
├── INDUSTRY_VERTICALS_MASTERPLAN.md    ← THIS FILE: TAM/SAM/SOM, matrix, priorities
├── real_estate/                         ← V1 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── ecommerce/                           ← V2 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── healthcare/                          ← V3 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── saas/                                ← V4 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── education/                           ← V5 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── financial_services/                  ← V6 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── marketing_agencies/                  ← V10 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── recruiting/                          ← V11 blueprint
│   └── blueprint_template.md            ← PBO/PBUC/TUC framework (create)
├── influencer_marketing/                ← Existing (PBO/PBUC/TUC already documented)
│   ├── blueprint_template.md
│   ├── shared_scripts/
│   └── templates/
│       ├── 00_engine_standards/
│       ├── 10_plan_phase/
│       ├── 20_build_phase/
│       ├── 30_educate_phase/
│       ├── 40_empower_phase/
│       ├── 50_change_management/
│       └── 60_customer_success/
└── templates/                           ← Reusable blueprint scaffold (existing)
    └── (blueprint template patterns)
```

---

> **File:** INDUSTRY_VERTICALS_MASTERPLAN.md
> **Last updated:** 2026-05-19
> **Prepared for:** Autoflow (Automation Agency)
> **Related:** `clients/`, `autoflow_core/`, `industry_verticals/*/blueprint_template.md`
