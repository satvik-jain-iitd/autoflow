# Training Deck — Miraya Media House (MIR) — v1.0

> Show the Miraya team how the automation works, in their language.
> Auto-generatable: Claude reads WDD list + ops guide + colour canvas screenshots → drafts deck.
> Master template file: `autoflow_core/templates/30_educate_phase/training_deck_v1.pptx`
> **Romanized Hindi optional notation** — check with Satvik whether team prefers Hinglish walkthroughs.

---

## Slide Outline

### Slide 1: Cover
- Miraya Media House logo
- **Miraya Media House — Automation Training**
- Date: June 2026

### Slide 2: "What This Saves You" — Business Framing
- **Before:** Manual lead scraping → copy-paste to 18-column Excel tracker → manual scoring → individual emails → WhatsApp approval chains → manual scheduling
  - Time: **20+ hours/week** (Sanika on manual outreach + tracking)
- **After:** RSS auto-ingest → AI scoring → Telegram approval → auto-schedule via Postiz
  - Time: **30 minutes/week** (spot-check + approve)
- Time saved per month: **~80 hours** across the team
- Key metric: **3x more creator matches per week**, 60% faster lead response
- Money saved: **₹1.2L/month** in ops time recovered

### Slides 3–6: Per-PBUC Walkthrough (one slide per PBUC cluster)

**Slide 3 — PBO-1: Lead Acquisition & Outreach** (TUC-1.1a through 1.3c)

**Layout:**
- Left: n8n canvas screenshot (Blue→Yellow→Green→Orange colour sequence)
- Right: Plain-language steps:
  1. **MIR-REV-LEADGEN-RSS** — Har subah 8 baje, automation RSS feeds (TechCrunch, Techmeme, YourStory, Inc42) aur Product Hunt (MIR-REV-LEADGEN-PH) se naye leads khinchta hai...
  2. **MIR-REV-LEADGEN-Score** — ...fir AI engine har lead ko 0-100 score karta hai (relevance × authority × intent)...
  3. **MIR-REV-OUTREACH-Draft** — ...high-score leads ko 18-column tracker mein daal deta hai aur Sanika ke brand voice mein personalized email draft bana deta hai...
  4. **MIR-REV-OUTREACH-Review** (via Telegram @Aurora_MIR_bot) → **MIR-REV-OUTREACH-Send** — ...aap Telegram par review karte hain aur Send button dabate hain — baaki automation sambhal leta hai.
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Telegram par aane wale lead cards ko roz check karein (Aurora bot se)
  - Agar lead galat category mein aaye toh `#alerts-mir` Slack channel mein report karein
  - Scoring threshold **50/100** hai — niche wale leads skip ho jaate hain
  - US leads (HN/PH) get casual-witty outreach; India leads get Hindi-English hybrid

**Slide 4 — PBO-2: Creator Matching & Proposals** (TUC-2.1a through 2.2b)

**Layout:**
- Left: n8n canvas screenshot + Google Slides deck screenshot
- Right: Plain-language steps:
  1. "Creator ki profile aate hi (manual paste via LinkedIn DevTools snippet ya Google Sheet se), system uski niche aur style ka embedding banata hai — **MIR-CONV-MATCH-Embed**..."
  2. "...jab brand brief aata hai, system semantic search karta hai **MIR-CONV-MATCH-Search** — jaise 'tech founder for Gen Z SaaS'..."
  3. "...top-3 matching creators select hote hain aur Telegram par Sanika ko bheje jaate hain for review..."
  4. "...aap match ko approve kar sakte hain ya naya search command de sakte hain."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Creator roster Google Sheet mein maintain hoti hai — naye creators add karte hi automation pick karega
  - LinkedIn DevTools snippet ka use karein creator data capture ke liye (auto-scraping banned hai)
  - Matching accuracy improve karni hai toh creator bio zyada descriptive likhein
  - US creators ko HN/Product Hunt se discover karte hain; India creators via Sheet + LinkedIn

**Slide 5 — PBO-3: Campaign Approval Workflow** (TUC-3.1a, 3.1b)

**Layout:**
- Left: Telegram chat screenshot showing /approve, /reject commands from @Aurora_MIR_bot
- Right: Plain-language steps:
  1. "Creator content submit karta hai — automation Sanika ko Telegram par card bhejta hai **MIR-OPS-APPROVAL-Request**..."
  2. "...aap card par 'Yes' bolte hain to content Postiz mein schedule ho jaata hai — **MIR-OPS-APPROVAL-Process**..."
  3. "...'No' bolne par creator ko revision request jaati hai..."
  4. "...saare decisions 18-column tracker mein log ho jaate hain."
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Telegram par **24 ghante mein decision** dena hota hai — nahi to request auto-expire ho jaati hai
  - Har decision MongoDB `obs.mir.tuc-3.1*` mein log hota hai
  - Postiz scheduling Docker VM par chalta hai — check karein agar schedule fail ho

**Slide 6 — PBO-4 & PBO-5: Intelligence & Scaling** (if in scope — refer to gap analysis for upsell)

**Layout:**
- Left: Screenshots of ROI dashboard + Stripe payout log concepts
- Right: Plain-language steps:
  1. "Campaign khatam hote hi automation saare metrics aggregate karta hai..."
  2. "...Stripe payouts calculated for creator commissions..."
  3. "...Postiz queue daily check karein — failed schedules ko manually resolve karein"
- **Bottom:** "Team ko kya jaanna chahiye:"
  - Attribution data Shopify webhooks se aata hai — store pe tracking ensure karein
  - Payout pipeline not yet live — planned as PBO 6 expansion

### Final Slides

**"Common Dashboards"** — 1 slide
- **Postiz dashboard:** `http://80.225.198.184:{{postiz_port}}` — content scheduling, platform analytics
- **Grafana / monitoring:** `http://80.225.198.184:{{grafana_port}}` — workflow health, error rates (Oracle VM)
- **MongoDB:** Compass connection string: `mongodb://80.225.198.184:27017` — raw data inspection
- **n8n executions:** Filter by `MIR` tag — individual workflow traces at https://n8n.linkright.in

**"How to Read a Successful Run"** — 1 slide
- Screenshot of n8n execution (all green checkmarks)
- "All green = all good — automation ran without errors"
- Key fields to check: execution time, items processed per node

**"How to Spot a Failed Run"** — 1 slide
- Screenshot of n8n execution (red X on a node)
- "Red X = workflow mein issue aaya — Slack alert bhej di gayi hogi"
- Common failures: credential expired (Google OAuth, OpenAI key), rate limited, API down
- "Fixing it: Telegram par @Aurora_MIR_bot `/status` check karein → issue identify karein → n8n mein credential update karein → re-run"
- "Critical issues ko directly Satvik ko Telegram karein"

**"Where to Look for Logs"** — 1 slide
- **MongoDB query:** `db.obs.mir.tuc-1.1a.find().sort({ts:-1}).limit(10)`
- **Aurora bot:** `/executions MIR-REV-LEADGEN-RSS` in Telegram
- **n8n:** https://n8n.linkright.in → Workflows → Executions tab → click failed execution → inspect error node
- **Slack:** `#alerts-mir` channel
- **18-column tracker:** Google Sheet for operational review

**"Escalation Tree"** — 1 slide

| Issue Type | Contact | Response Time |
|---|---|---|
| Workflow broken (red execution) | Satvik (Telegram) | < 4 hours |
| Credential expired (Google OAuth / OpenAI) | Satvik | < 1 hour |
| Telegram bot not responding | Satvik (re-verify @Aurora_MIR_bot token) | < 2 hours |
| Postiz connection issue | Satvik (Docker restart on VM) | < 4 hours |
| Feature request / new TUC | Satvik (consultant) | Next business day |
| Critical outage (all workflows down) | Satvik (phone) | < 30 min |

---

## Auto-Generation Recipe

**Inputs:** Signed WDDs (one per TUC), ops guide, colour canvas screenshots
**Claude prompt:** "Generate a training deck for influencer agency Miraya Media House using 28 WDDs. Use PM language. One slide per PBUC cluster with plain-language steps. Check with Satvik if team prefers Romanized Hindi (Hinglish). Output as pptx."

**Estimated save:** 6 hours per client vs building from scratch.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
