# Biweekly Cadence Notes — Miraya Media House — 2026-06-05

> Standing 30-min meeting agenda for post-implementation support cadence.

---

**Client:** Miraya Media House (MIR)
**Cadence Date:** 2026-06-05 (Friday)
**Attendees:** Satvik (consultant), Sanika (brand voice/approver), Abhijeet (creator outreach), {{CS_Manager_name}} (CS)
**Version:** v1.0

---

## Agenda (30 min)

| Time | Segment | Facilitator |
|---|---|---|
| 0:00–0:05 | Wins since last check-in | CS |
| 0:05–0:15 | Open bugs + support tickets | CS |
| 0:15–0:20 | Enhancements requested | Client |
| 0:20–0:25 | Upsell / expansion signals | CS |
| 0:25–0:30 | Action items review | Both |

## 0:00–0:05 — Wins (5 min)

- **Lead gen pipeline live** — TUC-1.1a through 1.1d running daily. 5–15 leads/day from IN (RSS) + US (HN/PH) sources.
- **First outreach sent** — Sanika approved 3 drafts via Telegram @Aurora_MIR_bot. All sent with witty-casual brand voice.
- **Creator match success** — MIR-CONV-MATCH-Search correctly matched "tech SaaS founder" brief to 2 US creators from HN discovery.

## 0:05–0:15 — Open Bugs (10 min)

Review from support tracker (bug intake tab):

| Bug ID | TUC | Symptom | Severity | Status | ETA |
|---|---|---|---|---|---|
| MIR-BUG-001 | TUC-1.1a | Inc42 RSS feed returning 0 items over weekend | P2 | Fixed | Resolved — feed URL had changed |
| MIR-BUG-002 | TUC-1.2b | Draft tone slightly formal for US leads — not matching Sanika's voice | P2 | In-progress | Jun 12 — prompt template update |
| MIR-BUG-003 | TUC-2.2a | Ollama gemma3:1b crashed mid-embedding — swapped to llama3.2:1b | P3 | Verified | Auto-restart script to be added |

_If no open bugs: confirm client has nothing to report._

### Influencer-Specific Check-in Questions
- Social API quota status: ☐ Healthy ☒ Near limit (Ollama) ☐ Exhausted
- Any creator payout issues? ☒ None (PBO 6 not yet live)
- Any new creator sources needed? ☐ No ☒ Yes (see enhancements)

## 0:15–0:20 — Enhancements (5 min)

- **Add Instagram Reel data as creator sourcing signal** — Satvik requested this. CO-MIR-001 drafted — 12h effort, ₹15K one-time. Adds Instagram API sync to TUC-2.1b + Reel engagement to embeddings (TUC-2.2a).
- **Improve US lead outreach tone** — Sanika wants the witty-casual voice more consistent. Slight prompt engineering update needed in MIR-REV-OUTREACH-Draft AI Agent node.
- **WhatsApp logging automation** — Currently manual copy-paste from WhatsApp to 18-column tracker. Abhijeet would like auto-import.

→ Decision: ☐ Include in current scope ☒ CO needed (Reel enhancement) ☐ Park for next SOW

## 0:20–0:25 — Expansion Signals (5 min)

- ☒ Usage spike — workflow executions up 40% WoW as MIR ramps outreach (from 20 to 28 active workflows projected)
- ☐ New creator type/persona requesting access
- ☒ Request beyond current TUCs — Instagram Reel data, WhatsApp auto-logging
- ☐ Competitor mention
- ☒ Manual process pain point discovered — Abhijeet manually logging creator outreach from WhatsApp to 18-column tracker
- ☐ Other: 

## 0:25–0:30 — Action Items (5 min)

| Action | Owner | Due Date |
|---|---|---|
| Draft CO-MIR-001 (Instagram Reel source) | Satvik | Jun 12 |
| Update prompt template for US lead tone (less formal, more witty) | Sanika + Satvik | Jun 12 |
| Investigate WhatsApp auto-import feasibility (n8n WhatsApp Business API) | Satvik | Jun 19 |
| Schedule next cadence: Friday Jun 19, 11:00 AM IST | CS | Today |
| Verify credential expiry dates: Google OAuth (Nov 2026), OpenAI (Sep 2026) | Satvik | Weekly |

---

## Action Tracker

Companion file: `clients/Miraya_Media_House/cs_artifacts/biweekly/action_tracker_MIR_v1.xlsx`

| AI-ID | Date Raised | Topic | Owner | Due Date | Status |
|---|---|---|---|---|---|
| MIR-AI-001 | 2026-06-05 | Instagram Reel data source (CO-MIR-001) | Satvik | 2026-06-12 | Open |
| MIR-AI-002 | 2026-06-05 | US lead tone prompt update | Sanika/Satvik | 2026-06-12 | Open |
| MIR-AI-003 | 2026-06-05 | WhatsApp auto-logging feasibility | Satvik | 2026-06-19 | Open |

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
