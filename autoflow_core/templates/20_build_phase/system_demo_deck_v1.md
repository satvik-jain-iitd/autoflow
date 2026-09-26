# System Demo Deck — Outline — v1.0

> Build-signoff presentation. Auto-generatable: Claude reads BRW + SIT result + ops guide → drafts deck.
> Master template file: `autoflow_core/templates/20_build_phase/system_demo_deck_v1.pptx`

---

## Slide Outline

### Slide 1: Cover
- Client logo
- Title: `{{Client_Name}} — Automation Demo`
- Date
- Consultant name

### Slide 2: Recap — Business Goals
- PBOs identified during discovery
- Brief: "You said you wanted to achieve X, Y, Z"

### Slide 3: What We Built — TUC Overview
- Table: TUC ID, TUC Name, Status
- Visual: colour-coded workflow inventory

### Slides 4–8: Live Demo (one per TUC)
- **TUC Title**
- Screenshot of n8n canvas (colour-coded)
- Plain-language walkthrough (3-5 bullet points)
- "What happens when..." section
- Screen recording placeholder or GIF

### Slide 9: SIT Results Summary
- Test scenario description
- Pass/fail table per TUC
- Performance metrics (latency, throughput)
- Screenshot of execution logs (success)

### Slide 10: Open Issues & Workarounds
| Issue | Impact | Mitigation | Timeline |
|---|---|---|---|
| {{Issue}} | {{Impact}} | {{Workaround}} | {{Date}} |

### Slide 11: Next Steps — Educate Phase
- Training session date
- Ops guide delivery
- UAT schedule
- Go-live target date

### Slide 12: Sign-Off
- "I approve the built workflows and authorize proceeding to Educate phase."
- Client name + date field
- Consultant name + date field

---

## Auto-Generation Recipe

**Inputs:** BRW (signed), SIT result, ops guide draft
**Claude prompt:** "Generate a system demo deck for client {{X}} using BRW TUC list and SIT results. Use PM language (CLAUDE.md hard rule #2). Output as pptx with the outline above."

**Estimated save:** 4 hours per client vs building from scratch.

---

_Master template outline: `autoflow_core/templates/20_build_phase/system_demo_deck_v1.pptx`_
_Last validated against engine v9 — 2026-05-19_
