# CS Handoff Document — Influencer Marketing Vertical — v1.0

> Consultant → CS team handoff. Includes anonymous consultant feedback section (visible to CS only).

---

**Client:** `{{Client_Name}}`
**Handoff Date:** `{{YYYY-MM-DD}}`
**Consultant:** `{{Name}}`
**CS Manager:** `{{Name}}`
**Version:** `v{{X}}`

---

## 1. Client Snapshot

| Field | Value |
|---|---|
| Company | |
| Industry | Influencer Marketing / Creator Economy |
| Team size | |
| Decision-maker | Name, title, contact |
| Daily users | Names (creator managers, campaign ops) |
| IT contact | Name, contact |
| Deployment model | ☐ Managed ☐ On-Prem |
| Go-live date | |
| Creator roster size | |
| Active social platforms | Instagram / TikTok / YouTube / LinkedIn |

## 2. Deployed TUC Inventory

| TUC ID | Name | PBO | Workflow ID (n8n) | Status | WDD Link |
|---|---|---|---|---|---|
| TUC-1.1a | LinkedIn Scrape → CRM | PBO 1 | `12345` | Live | `link to WDD` |
| TUC-1.1b | Email Follow-up Sequence | PBO 1 | `12346` | Live | |
| TUC-1.1c | Lead Qualification + Scoring | PBO 1 | `12347` | Live | |
| TUC-1.2a | Instagram DM Outreach | PBO 1 | `12348` | Live | |
| TUC-1.2b | DM Follow-up + Reminder | PBO 1 | `12349` | Live | |
| TUC-1.2c | DM Lead Capture to CRM | PBO 1 | `12350` | Live | |
| TUC-1.3a | Email Campaign Setup | PBO 1 | `12351` | Live | |
| TUC-1.3b | Email Campaign Execution | PBO 1 | `12352` | Live | |
| TUC-1.3c | Campaign Analytics | PBO 1 | `12353` | Live | |
| TUC-2.1a | Instagram Creator Discovery | PBO 2 | `12354` | Live | |
| TUC-2.1b | Creator Profile Scraping | PBO 2 | `12355` | Live | |
| TUC-2.1c | Creator Scoring + Ranking | PBO 2 | `12356` | Live | |
| TUC-2.2a | Brief Generation | PBO 2 | `12357` | Live | |
| TUC-2.2b | Outreach Email Automation | PBO 2 | `12358` | Live | |
| TUC-2.2c | Proposal Generation | PBO 2 | `12359` | Live | |
| TUC-2.3a | Onboarding Sequence | PBO 2 | `12360` | Live | |
| TUC-2.3b | Contract Generation | PBO 2 | `12361` | Live | |
| TUC-2.3c | Creator Database | PBO 2 | `12362` | Live | |
| TUC-3.1a | Campaign Brief Distribution | PBO 3 | `12363` | Live | |
| TUC-3.1b | Content Submission Portal | PBO 3 | `12364` | Live | |
| TUC-3.1c | Content Approval Workflow | PBO 3 | `12365` | Live | |
| TUC-3.2a | Weekly KPI Tracking | PBO 3 | `12366` | Live | |
| TUC-3.2b | Competitor Monitoring | PBO 3 | `12367` | Live | |
| TUC-3.2c | Trend Alerting | PBO 3 | `12368` | Live | |
| TUC-4.1a | Payout Calculation | PBO 4 | `12369` | Live | |
| TUC-4.1b | Payout Execution | PBO 4 | `12370` | Live | |
| TUC-4.1c | ROI Reporting | PBO 4 | `12371` | Live | |
| TUC-4.2a | What-If Simulation | PBO 4 | `12372` | Live | |
| TUC-4.2b | Budget Optimization | PBO 4 | `12373` | Live | |
| TUC-4.2c | Scenario Planning | PBO 4 | `12374` | Live | |
| TUC-5.1a | Content Repurposing (Long→Short) | PBO 5 | `12375` | Live | |
| TUC-5.1b | Localization Workflow | PBO 5 | `12376` | Live | |
| TUC-5.1c | Multi-Platform Distribution | PBO 5 | `12377` | Live | |
| TUC-5.2a | Trend-Based Content Ideation | PBO 5 | `12378` | Live | |
| TUC-5.2b | Content Calendar Generation | PBO 5 | `12379` | Live | |
| TUC-6.1a | Unified Dashboard | PBO 6 | `12380` | Live | |
| TUC-6.1b | Automated Report Generation | PBO 6 | `12381` | Live | |
| TUC-6.1c | Anomaly Detection | PBO 6 | `12382` | Live | |

**Total TUCs deployed: 28 (spanning PBO 1–6)**

## 3. Deployment Model + Infrastructure

- n8n instance: `{{url}}`
- MongoDB connection: shared via secrets vault
- PostgreSQL accessed: Yes/No
- Credentials locations: n8n native store (IDs documented below)
- Monitoring: Aurora bot at `@{{aurora_bot_username}}`
- Oracle VM details: `{{VM_IP}}` — access via consultant on request

## 4. Credential Locations

| Service | Credential Name (n8n) | Cred ID | Expiry | Notes |
|---|---|---|---|---|
| Instagram Graph API | `Instagram-{{ClientCode}}` | `abc123` | {{Date}} | 200 req/hr limit |
| TikTok Business API | `TikTok-{{ClientCode}}` | `def456` | {{Date}} | 1000 req/day limit |
| YouTube Data API | `YouTube-{{ClientCode}}` | `ghi789` | {{Date}} | 10000 req/day limit |
| LinkedIn API | `LinkedIn-{{ClientCode}}` | `jkl012` | {{Date}} | |
| Telegram Bot | `Telegram-{{ClientCode}}` | `mno345` | Never | Restricted chat IDs |
| Google Sheets | `GSheets-{{ClientCode}}` | `pqr678` | {{Date}} | |
| Email (SMTP) | `SMTP-{{ClientCode}}` | `stu901` | {{Date}} | |

## 5. Known Issues + Workarounds

| Issue | TUC Affected | Severity | Workaround | Fix Timeline |
|---|---|---|---|---|
| Instagram API rate limit hit during peak hours | TUC-2.1a, TUC-1.2a | P2 | Schedule discovery runs during off-peak; stagger DMs | Next sprint |
| TikTok handle format inconsistency (with/without @) | TUC-2.1b | P3 | Manual handle cleanup before workflow run | Backlog |
| Creator payout rounding edge case (>₹1L triggers manual review) | TUC-4.1b | P2 | Finance team approves >₹1L via Slack before execution | Next sprint |
| Email bounce rate increase with certain domains | TUC-1.1b | P2 | Add domain validation to lead scoring | Current sprint |

## 6. Ops Team Contacts

| Role | Name | Email/Phone | Notes |
|---|---|---|---|
| Decision-maker | | | Final approval authority on creator campaigns |
| Daily user (Creator Ops) | | | Ops guide holder, runs campaign workflows |
| Daily user (Finance) | | | Payout approval, reconciliation |
| IT contact | | | Credential rotation, API access management |
| Social media manager | | | Content briefs, approval workflow |

## 7. Upsell Signals (Observed During Build/Educate)

| Signal | Description | Potential TUC |
|---|---|---|
| {{Signal}} | Client asked about repurposing content for YouTube Shorts | New TUC: Shorts repurposing (PBO 5) |
| {{Signal}} | Client mentioned managing creator contracts manually | New TUC: Automated contract generation (PBO 2) |
| {{Signal}} | Client wants to track competitor creator campaigns | New TUC: Competitor creator monitoring (PBO 3) |

## 8. Expansion Opportunities (Link to Gap Analysis)

- {{Opportunity 1 — e.g., "PBO 5 (Content Repurposing) not yet deployed — client has 200+ videos"}}
- {{Opportunity 2 — e.g., "No automated contract generation — client manages 50+ creators manually"}}
- {{Opportunity 3 — e.g., "Client manually tracks influencer ROI in spreadsheets"}}

## 9. Biweekly Cadence Preferences

- Preferred day/time: `{{Day}}, {{Time}} {{Timezone}}`
- Preferred format: Video call / Phone / Email
- Attendees: `{{List of attendees — CS Manager, Creator Ops lead, Finance lead}}`

## 10. Anonymous Consultant Feedback (CS Only — NOT Shared with Client)

| Dimension | Rating (1-5) | Notes |
|---|---|---|
| Client relationship temperature | | |
| Payment behaviour | | |
| Scope-creep tendency | | |
| Technical sophistication | | |
| Advocacy potential | | |
| Overall account health | | |
| Creator roster quality | | |
| Internal automation champion | | |

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
