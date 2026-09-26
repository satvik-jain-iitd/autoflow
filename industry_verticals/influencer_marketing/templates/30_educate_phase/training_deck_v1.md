# Training Deck — Outline — v1.0

> Show the influencer agency team how the automation works, in their language.
> Auto-generatable: Claude reads WDD list + ops guide + colour canvas screenshots → drafts deck.
> Master template file: `autoflow_core/templates/30_educate_phase/training_deck_v1.pptx`
> **Romanized Hindi optional notation** (e.g., "Yeh workflow har subah 8 baje chalta hai") — insert per client preference.

---

## Slide Outline

### Slide 1: Cover
- Client / Agency logo
- `{{ClientName}} — Automation Training`
- Date: `{{Date}}`

### Slide 2: "What This Saves You" — Business Framing
- **Before:** Manual lead scraping → copy-paste to Sheets → manual scoring → individual emails → WhatsApp approval chains → manual scheduling
  - Time: `{{N}} hours/week`
- **After:** RSS auto-ingest → AI scoring → Telegram approval → auto-schedule
  - Time: `{{N}} minutes/week`
- Time saved per month: `{{N}} hours`
- Key metric: `{{metric}}` improvement (e.g., "60% faster lead response", "3x more creator matches per week")
- Money saved: `{{amount}}/month` in ops time

### Slides 3-{{N+2}}: Per-PBUC Walkthrough (one slide per PBUC cluster)

**Slide 3 — PBO-1: Lead Acquisition & Outreach** (TUC-1.1a through 1.3c)

**Layout:**
- Left: n8n canvas screenshot (Blue→Yellow→Green→Orange colour sequence)
- Right: Plain-language steps:
  1. "Har subah 8 baje, automation RSS feeds aur Product Hunt se naye leads khinchta hai..."
  2. "...fir AI engine har lead ko 0-100 score karta hai..."
  3. "...high-score leads ko tracker mein daal deta hai aur personalized email draft bana deta hai..."
  4. "...aap Telegram par review karte hain aur Send button dabate hain — baaki automation sambhal leta hai."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Telegram par aane wale lead cards ko roz check karein
  - Agar lead galat category mein aaye toh `#alerts-{{client}}` Slack channel mein report karein
  - Scoring threshold {{threshold_score}} hai — niche wale leads skip ho jaate hain

**Slide 4 — PBO-2: Creator Matching & Proposals** (TUC-2.1a through 2.3a)

**Layout:**
- Left: n8n canvas screenshot + Google Slides deck screenshot
- Right: Plain-language steps:
  1. "Creator ki profile aate hi (LinkedIn ya manual add), system uski niche aur style ka embedding banata hai..."
  2. "...jab brand brief aata hai, system semantic search karta hai — jaise 'fitness brand for Gen Z'..."
  3. "...top-3 matching creators select hote hain aur automatically ek proposal deck generate ho jaati hai..."
  4. "...aap deck ko edit kar sakte hain ya seedha client ko bhej sakte hain."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Creator roster Google Sheet mein maintain hoti hai — naye creators add karte hi automation pick karega
  - Proposal deck Google Drive mein `{{folder_name}}` folder mein save hoti hai
  - Matching accuracy improve karni hai toh creator bio zyada descriptive likhein

**Slide 5 — PBO-3: Campaign Approval Workflow** (TUC-3.1a, 3.1b)

**Layout:**
- Left: Telegram chat screenshot showing Approve/Reject/Revise buttons
- Right: Plain-language steps:
  1. "Creator content submit karta hai — automation brand manager ko Telegram par card bhejta hai..."
  2. "...aap card par Approve dabate hain to content Postiz mein schedule ho jaata hai..."
  3. "...Reject dabane par creator ko revision request jaati hai..."
  4. "...Revise dabane par specific notes ke saath wapas jaata hai."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Telegram par 24 ghante mein decision dena hota hai — nahi to request auto-expire ho jaati hai
  - Sabhi decisions log ho jaate hain — audit ke liye available

**Slide 6 — PBO-4 & PBO-6: Intelligence & Finance** (if in scope)

**Layout:**
- Left: Screenshots of ROI dashboard + Stripe payout log
- Right: Plain-language steps:
  1. "Campaign khatam hote hi automation saare metrics aggregate karta hai..."
  2. "...predictive ROI model agle campaign ki simulation dikhaata hai..."
  3. "...Shopify UTM tracking se attribution log hoti hai..."
  4. "...month-end par calculated payouts automatically Stripe ke through bhej diye jaate hain."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Attribution data Shopify webhooks se aata hai — store pe tracking ensure karein
  - Payouts har month ki 1st date ko trigger hote hain

**Slide 7 — PBO-5: Content Scaling** (if in scope)

**Layout:**
- Left: Screenshots of transcript output + Postiz queue + translated video
- Right: Plain-language steps:
  1. "Video upload karte hi automation captions aur transcription generate karta hai..."
  2. "...repurposed clips ko Postiz mein schedule kar deta hai..."
  3. "...multi-language translation HeyGen/Dubverse ke through ho jaata hai..."
  4. "...localized assets CRM mein store ho jaate hain."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Postiz queue daily check karein — failed schedules ko manually resolve karein
  - Translation quality ke liye ek baar human review recommend hai

### Final Slides

**"Common Dashboards"** — 1 slide
- **Postiz dashboard:** `{{postiz_url}}` — content scheduling, platform analytics
- **Grafana / monitoring:** `{{grafana_url}}` — workflow health, error rates
- **MongoDB:** Compass connection string: `{{mongo_compass_uri}}` — raw data inspection
- **n8n executions:** Filter by `{{client}}` tag — individual workflow traces

**"How to Read a Successful Run"** — 1 slide
- Screenshot of n8n execution (all green checkmarks)
- "All green = all good — automation ran without errors"
- Key fields to check: execution time, items processed per node

**"How to Spot a Failed Run"** — 1 slide
- Screenshot of n8n execution (red X on a node)
- "Red X = workflow mein issue aaya — Slack alert bhej di gayi hogi"
- Common failures: credential expired, rate limited, API down
- "Fixing it: Slack alert dekhein → issue identify karein → n8n mein credential update karein → re-run"

**"Where to Look for Logs"** — 1 slide
- **MongoDB query:** `db.obs.{{client}}.{{tuc_id}}.find().sort({ts:-1}).limit(10)`
- **Aurora bot:** `/executions {{workflow_name}}` in Telegram
- **n8n:** Workflow → Executions tab → click failed execution → inspect error node
- **Slack:** `#alerts-{{client}}` channel

**"Escalation Tree"** — 1 slide

| Issue Type | Contact | Response Time |
|---|---|---|
| Workflow broken (red execution) | {{support_email}} | < 4 hours |
| Credential expired | {{support_email}} | < 1 hour |
| Telegram bot not responding | {{support_email}} | < 2 hours |
| Postiz connection issue | {{support_email}} | < 4 hours |
| Feature request / new TUC | {{consultant_email}} | Next business day |
| Critical outage (all workflows down) | {{escalation_phone}} | < 30 min |

---

## Auto-Generation Recipe

**Inputs:** Signed WDDs (one per TUC), ops guide, colour canvas screenshots
**Claude prompt:** "Generate a training deck for influencer agency {{client}} using {{N}} WDDs. Use PM language. One slide per PBUC cluster with plain-language steps. If client prefers Romanized Hindi (Hinglish), use that tone. Output as pptx."

**Estimated save:** 6 hours per client vs building from scratch.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
