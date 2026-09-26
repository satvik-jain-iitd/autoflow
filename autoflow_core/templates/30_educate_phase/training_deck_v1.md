# Training Deck — Outline — v1.0

> Show the client team how the automation works, in their PM language.
> Auto-generatable: Claude reads WDD list + ops guide + colour canvas screenshots → drafts deck.
> Master template file: `autoflow_core/templates/30_educate_phase/training_deck_v1.pptx`

---

## Slide Outline

### Slide 1: Cover
- Client logo
- `{{Client_Name}} — Automation Training`
- Date

### Slide 2: "What This Saves You"
- Before: manual process (hours/week)
- After: automated (minutes/week)
- Time saved per month
- Key metric: {{metric}} improvement (e.g., "50% faster lead response")

### Slides 3–{{N+2}}: Per-TUC Walkthrough (one slide per TUC)

For each TUC:

**Slide Title:** `{{TUC_ID}}: {{TUC_Name}}`

**Layout:**
- Left: Colour-coded n8n canvas screenshot (blue→yellow→orange→green sequence)
- Right: Plain-language steps (3-5 bullet points):
  1. "When {{trigger_happens}}..."
  2. "...the system {{step_2}}..."
  3. "...then {{step_3}}..."
  4. "...and finally {{step_4}}."

**Bottom:** "Here's what the team needs to know:"
- {{operation_knowledge_1}}
- {{operation_knowledge_2}}

### Final Slides

**"Common Dashboards"** — 1 slide
- Postiz dashboard location
- Grafana / monitoring URL
- CRM reports

**"How to Read a Successful Run"** — 1 slide
- Screenshot of n8n execution (green checkmarks)
- "All green = all good"

**"How to Spot a Failed Run"** — 1 slide
- Screenshot of n8n execution (red X)
- "Red = check Slack alert or contact support"

**"Where to Look for Logs"** — 1 slide
- MongoDB query example: `db.obs.{{client}}.{{tuc}}.find().sort({ts:-1}).limit(10)`
- Aurora bot: `/executions {{workflow_name}}`

**"Who to Escalate To"** — 1 slide

| Issue Type | Contact | Response Time |
|---|---|---|
| Workflow broken | {{support_email}} | < 4 hours |
| Credential expired | {{support_email}} | < 1 hour |
| Feature request | {{consultant_email}} | Next business day |

---

## Auto-Generation Recipe

**Inputs:** Signed WDDs (one per TUC), ops guide, colour canvas screenshots
**Claude prompt:** "Generate a training deck for {{client}} using {{N}} WDDs. Use PM language (CLAUDE.md hard rule #2). One slide per TUC with plain-language steps. Output as pptx."

**Estimated save:** 6 hours per client vs building from scratch.

---

_Master template outline: `autoflow_core/templates/30_educate_phase/training_deck_v1.pptx`_
_Last validated against engine v9 — 2026-05-19_
