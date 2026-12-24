# Status (last update 24 Dec 2026)

**24 Dec 2026, night: all workflows checked with the n8n plugin 0.18.0, and improved.** Before any work on answer quality, at Satvik's word. Not on n8n yet: a deploy needs Satvik's yes.
- The plugin's own gate now sits in `blueprint/gate/` and runs in the build. 86 of 151 workflows passed it before, 152 of 152 pass now.
- 38 findings fixed. The ones with the most weight: a link in an email acted as soon as a mail scanner opened it (SAL-2, SUP-3); a late yes sent a message that was no longer true (FIN-1, FIN-3, OPS-2, SAL-3, SAL-5, SUP-3); a team message over 4,096 letters was refused by Telegram and nobody saw it; a post could go out twice after a slow answer; lists over 1,000 rows were cut short; the clock of the server was used in place of the business hours; nobody was told when nobody answered (MKT-1, OPS-3, OPS-4, SUP-5).
- 152 workflows now: SAL2 SUB 12 Confirm Slot is new. The page after a click no longer waits for the owner's yes.
- A helper can be run only by the workflows that need it (`callerIds`), and the alarm sits on helpers nobody waits for. `install.py` sets both in a second pass.
- Tests: `test_audit.js` (one group per finding). `reader/lab.js` is the small stand-in for n8n that `test_bugs.js` and `test_audit.js` share.
- MKT-3 and MKT-5 are parked: checked only. Their four files are the same as before.
- Prompts, models and answer quality were not touched.

**24 Dec 2026: the known tools are on every canvas.** All 62 entry workflows (MAIN) have a table BEFORE YOU START, left of START HERE: each tool a client gets ready, what it does there, the page where the account is made, the n8n docs pages, and what else can be used. `blueprint/tools.py` makes it from the steps, `blueprint/tools_here.py` holds one line per tool. The build stops when a table names a tool that is not used, or leaves out one that is. SAL-1 starts with n8n's own Gmail and WhatsApp steps.
- Logo pictures only for WhatsApp, Telegram and Supabase. Google and Slack ask for a written yes first, so they stand as names. The logo files are not on the website yet: until then n8n shows the name.
- House rule A12, changed by Satvik the same day: n8n's own app nodes may run on a server too, since they use the site's official API with a key made for a program, and no login of a person. So the Oracle copy has the WhatsApp steps. A call by hand (HTTP Request, Code) to Facebook, Instagram or LinkedIn stays off there. `blueprint/guards/target_guard.js` is the file of plugin 0.18.0.
- Fixed in the notes of all 150: a line after a list no longer slides into the last bullet, and `install.py` and `settings.ai` no longer turn into links to strangers' sites. The rule LINK in `reader_check.js` keeps it so.
- No tool in a table has run with a real account yet, other than the AI. Google Drive is no choice for FIN-2 and FIN-3: the next step reads the file from the folder again and cannot read it from Drive.

**24 Dec 2026, evening: the workflow bugs are fixed.** 14 of the 15 bugs from the note work, 29 faults found by reading all 150 workflows, and three AI-step fixes. Not on n8n yet: a deploy needs Satvik's yes.
- Tests: `test_bugs.js` (whole built workflows, one group per bug), `test_faults.js` (the 29 faults), `test_ai_steps.js` (the AI steps). All run without n8n, a model or the network.
- 151 workflows now: OPS5 SUB 14 Answer One Candidate is new.
- MKT-3 and MKT-5 are parked at Satvik's word and stay as they were. Open there: false alarms of the brand check, and a report that shows zeros when nobody put numbers in.
- All 25 systems ran from start to end on a throwaway n8n 2.34.6, with demo data and saved AI answers: 24 passed, MKT-3 raised too many false alarms (11.5%, limit 10%). That run still had the parked changes in it. No real account was used.
- `demo_data/unseen_2026_12_24/` has 289 new messages in English, Hindi and Hinglish. The fixed word rules of SUP-3, FIN-1 and SUP-4 fail their marks on them (see its README). What they cannot read goes to a person.
- Bug 15 was not true as written: on n8n 2.34.6 a workflow that calls an approval once per person asks for all of them at once. What did wait for the first answer was the run's own work (marks, owner alerts). That now comes first in SAL-3, FIN-1, FIN-3 and OPS-2.
- Seen on a throwaway n8n 2.34.6 with a stand-in mail server and Telegram, old build next to new build: bugs 1, 2, 3, 5, 6, 10, 11 and 15. Only a live account can prove the WhatsApp number (4) and the Instagram post (13).
- n8n lessons: when several called runs wait for a person, the caller goes on after the first one that ends and gets only that result (note in `lib.run_sub`). A form can show its own page after the run (`lib.form_page`, `sysbase.main(form_reply=...)`).

**24 Dec 2026: all 150 workflows are easy to read, and merged into `main`.** Each canvas now has an overview box, step boxes told the way a person would do the job (reading grade 3 to 5), a data card after each step from a demo run, and plain step names. 421 step boxes became 318. The work the steps do is unchanged: `python3 blueprint/reader/same_work.py 89d8629` proves it. How it works and how to add a workflow: `blueprint/reader/README.md`. Which demo input gives which output: `demo_data/snapshots/RESULTS.md`.
- Not on n8n yet. A deploy needs Satvik's yes, and the live copy must be compared with the repo first (CORE SUB 50 was changed there).
- The website still tells the story of the old build (149 workflows, 419 steps). Its data file was not rebuilt. So `docs/website/test_story.py`, `test_site.py` and `check_io.py` fail against this build until the site data is made again and the new counts are agreed. `test_graph.py` and `test_flow.py` on the file the site ships still pass.

**14 Dec 2026: model quality test.** Built `sandbox/llm_bench/model_fitness/` (44 jobs, 249 cases, ten skills; pass marks fixed before the first run). It is the first test of answer quality for the models on the box; until its first run there, every model pick is a best guess. Run it with `RUN_PROMPT.md` (Claude Code on the Mac). Model guide section 5a has the rules.

**15 Dec 2026, later: merged into `main`, and the examples pilot is ready to run.** Pull request #14 put this branch into `main`; the team guide now says `main`. `sandbox/examples_pilot/` measures example messages + `snowflake-arctic-embed2` for enquiry intent on 205 unseen messages, against the chat model and against CORE SUB 53 as it is today. Pass mark fixed before the run: 97% right on answered, 80% answered, 0 worst mistakes. Nothing in the blueprint changed; the step is wired into CORE SUB 53 only after the box result.

**15 Dec 2026: first full run on the box done.** 18 of 44 jobs pass on a local model that is allowed for client work; 26 need rules and a person, or an API model. The default stays `qwen3.5:2b`. Which model for which kind of step, with the numbers: model guide section 3 (the playbook). Raw answers: `sandbox/llm_bench/model_fitness/results_box/2026-12-14_full/`.

**14 Dec 2026: model guide.** Satvik sent the box's `ollama list`. `qwen2.5:1.5b` is not on the box, and `qwen2.5:3b`
is research-only (non-commercial license). New default: `qwen3.5:2b` with `reasoning_effort: "none"` (Ollama turns
thinking on by default for it). CORE SUB 50 sends that switch to local models only and drops `<think>` text before
reading JSON. The build test also checks the model is on the box list and allowed for client work
(`blueprint/guards/oracle_models.json`). Which model for which job: `autoflow_core/playbooks/oracle_model_guide.md`.
Tests: system 634/634, node 189/189, layout and session guard 149/149. Not measured on the box yet.

**Satvik, 13 Dec 2026: model size rule.** On the Oracle box a 7B model does not run properly: never use it. 4B models
(Gemma 3 4B, Bonsai 4B) run slowly but work. 1B to 2B models are best for local jobs. 4B is the biggest local model ever.
A job that needs a 7B-class model uses an API with a key (CORE SUB 50 route "ALT: Ask AI with key", credential
"AutoFlow AI Key", `ai.provider` openrouter). Done the same day: the default `ai.model` is now `qwen2.5:1.5b` (was
qwen2.5:7b-instruct; every replay here was measured on the 1.5b), the Oracle build points `ai.base_url` at
http://127.0.0.1:11434/v1, and test_systems.js fails on any local model above 4B. The model name must match `ollama list`
on the box before the first run.

**Satvik, 11 Dec 2026: no new or bigger model on the Oracle box.** It has no memory to spare next to the live
services; a 7b model would crash it. Every "measure 7b on the Oracle box" option below is off. A bigger model now means
an API model (OpenRouter free tier, demo data only, with a yes) or none. The Oracle box keeps its small models
(1.5b class), which is also what every replay here measured.

## 11 Dec 2026: pillar systems, wave 4 (MKT-3, MKT-2, MKT-5, MKT-4, MKT-1, SAL-5, Core 67, 68, 69)

Same branch and sandbox rules: **nothing on n8n.linkright.in was changed**; test mode, dry run, approvals automatic,
live posting nodes switched off by the build. Every system's demo data and unseen set were committed before its first
run. Model: qwen2.5 1.5b on 2 CPUs.

| System | What it does | Main set | Unseen set, run once |
|---|---|---|---|
| CORE 67 Report Builder | numbers with change and percent, best and worst, text and HTML | node tests | - |
| CORE 68 Transcribe Audio | segments with times; local Whisper service, ALT Whisper API, or given segments | node tests (the Whisper routes are built, not run: no service here; it needs a yes) | - |
| CORE 69 Publish Post | format checks (Instagram needs an image, no links; lengths); dry run gives a pretend id; LIVE nodes for Facebook, Instagram, LinkedIn, Google Business are switched off | node tests | - |
| MKT-3 Brand check | brand sheet rules (banned, required, claims, names, length, links, hashtags, alt text, shouting) + the model on tone | 60 drafts: rule issues 100%, tone and claims 95%, quotes in the draft 100%, but false alarms 59.7% (all 15 clean drafts flagged): **FAIL** | 24 drafts: tone and claims 100%, false alarms 46.3%: **FAIL** |
| MKT-2 Posts scheduled | only approved posts, inside the channel's window, gap and daily cap, near copies held, failures alerted | 40 posts over 14 days (434 runs): 0 unapproved, 100% in window, 0 duplicates, failures alerted 100%: PASS | 20 posts: PASS |
| MKT-5 Performance report | the same numbers every month vs the month before, best and worst post, leads by source, 3 observations | 2 months: every number = the rows, best and worst right, observations name a table number: PASS | 1 month with gaps: PASS on the marks, but 1 of 3 observations had the direction wrong. Fixed (direction and period checked); seen set re-run: PASS, 6 of 6 right |
| MKT-4 Newsletter drafted | from the month's posts, updates and questions only; every link opened; brand check; draft to the owner only | 3 months: items from the material 100%, links work 100%, brand check passed, 0 sent to a list: PASS (after a scorer fix, below) | 2 months (one with no material: no newsletter): PASS |
| MKT-1 Recordings into posts | transcript, rules + model pick moments, the quote is a whole segment, brand check, owner approves | 6 recordings: quotes in the transcript 100%, at least 3.0 ideas per 10 minutes, brand check 100%, a repeat upload adds 0: PASS. 16 of 26 drafts were the planted strong moments | 2 recordings: PASS on the marks, but only 4 of 13 drafts were strong moments (the rest small talk) |
| SAL-5 Outbound | CSV list, filters, de-dupe against leads and opt-outs, a sentence from the company's own site, a person approves every note, one follow-up, daily cap | 200 rows, 10 days, 142 messages: 0 outside the filters, 0 to leads, facts from the site 100%, at most 15 a day, opt-outs honoured 100%: PASS | 121 rows, other column names, 8 days, 102 messages: PASS |

MKT-3 detail: the model flags plain sentences ("New cotton bedsheets are in at Kaveri Home Store.") as tone problems.
Rules alone: 0 false alarms, but tone and claims caught 80% (seen) and 33% (unseen: words the sheet does not list). One
other prompt (a label per sentence) was tried on 14 drafts and still flagged all 6 clean ones, so it was not run in full.
Fallbacks (rule 17), Satvik decides:
1. Rules decide, the model only suggests: its flags go on the card as "worth a look", never as issues. Issues: 100% rules,
   0% false alarms; suggestions catch 95-100% of tone and claims but about half of them are noise. (Recommended.)
2. Measure a bigger model through an API (OpenRouter free tier, demo drafts only; needs a yes and a model choice).
3. Grow each client's brand sheet from the owner's own edits (every word the owner changes becomes a rule).
MKT-1 and MKT-4 use the brand check with rules only until this is decided.

MKT-1 detail: the marks are met because a quote is a whole segment and the rules fill up to 3 per 10 minutes. On the
unseen talk the lessons had no numbers or lesson words, so the rules could not see them and the model's picks were weak.
Options: the same API measure as MKT-3, or the owner picks from a ranked list of the top segments (C2, no new model).

Scorer fixes, said openly: MKT-4's first seen run scored 70.6% items and 88.9% links because my demo reused titles across
months and expected every link of the month, not the links the draft used. The draft was right; the scorer was fixed and
the seen set re-run. SAL-5's first run sent nothing: the Send block wipes `ctx._send`, which SAL-5 also used. Renamed.

Open after wave 4: Whisper and Gotenberg services need a place and a yes; live posting needs Facebook, Instagram,
LinkedIn and Google Business credentials and a yes per channel; MKT-5 reads metrics from a table (ALT pulls from the
Graph, Analytics and LinkedIn APIs are not built); SAL-5 sends one follow-up only and reads replies through SUP-2 (a
"stop" reaches SAL5 MAIN 03 by form or webhook).

Choices (say no to any): MKT-2 holds a near copy for a person; MKT-4 never sends to the list; MKT-1 drafts for LinkedIn
by default (Instagram needs an image); SAL-5 writes only when the site has a specific sentence, and the CSV is the only
list source; SAL-5's demo seller is Miraya AutoFlow selling to Pune clinics.

Tests on the final build: system 324 of 324, node 182 of 182, layout 149 of 149 workflows PASS.

## 11 Dec 2026: pillar systems, wave 3 (SAL-4, FIN-4, OPS-1, OPS-3, OPS-4, OPS-5, Core 64 and 70)

Same branch and sandbox rules: **nothing on n8n.linkright.in was changed**; test mode, dry run, approvals automatic.
Every system has an unseen set written and committed before its first run. The main-set numbers below are the final
build (all re-run at the end).

| System | What it does | Main set (final build) | Unseen set, first run |
|---|---|---|---|
| CORE 70 Match Records | pairs two lists with a score and a reason, never forced (payments mode, keys mode) | node tests 12 | - |
| FIN-4 Payments matched | bank lines to open invoices: number, exact amount, TDS-short, gateway fee, name, several invoices | 120 lines: exact 100%, TDS and fee 100%, 0 wrong sure, every leftover listed, re-upload adds 0: PASS | 35 lines, other bank: exact 85% (UPI names as one word): FAIL. After the fix 95%; the 1 miss left is my answer key's fault (two equal invoices: 'maybe' is right) |
| OPS-1 Tools kept in sync | field map in Config, match by key, log each change, never delete | 2 datasets: 0 duplicates created, conflicts by rule 100%, 0 deletions, second run 0 changes: PASS | pass mark met, but 7 needless changes (lower-case GSTIN copied over); fixed |
| CORE 64 Make Document | template + lines on the letterhead, escaped; HTML, PDF via Gotenberg when set | node tests 4 (the PDF route is built, not run: no service here; it needs a yes) | - |
| SAL-4 Quotes and proposals | price list only, in paise; minimums, bundles, discount, rush, travel, GST per item, versions, accept | 32 requests: totals exact 29/29 (Python Decimal reference), 3 stopped for items not on the list, big discounts wait for the owner 7/7, accepts start onboarding 9/9: PASS | 12 requests: PASS |
| OPS-3 Orders to fulfilment | payment and COD checks, all-or-nothing stock, packing task, tracking, purchase orders | 100 orders: stock never below zero, 0 moved without the check, POs for 100% at the reorder point, tracking on all 63 shipped, statuses 100/100: PASS | 40 orders: PASS |
| OPS-4 Scheduling and dispatch | skill, leave, window, PIN travel, urgent room; dispatcher approves | 3 days, 120 jobs: 0 skill mismatches, 0 overlaps, 0 on leave, 100% inside the window, every unplaced job listed: PASS. Placed 85 of 120 | 45 jobs, tight windows: PASS, but placed only 26 of 45 |
| OPS-5 Hiring shortlist | identity out, must-haves by rules, nice-to-haves by words then the model with checked quotes | 40 CVs: must-haves 100%, quotes in the CV 100%, accountant 5 of the expert's top 5, marketing 3 of 5: **FAIL** | 12 CVs: must-haves 100%, quotes 100%, all qualified listed (only 3 per role qualified) |

OPS-5 detail: the 1.5b model's quotes were mostly not in the CV (129 dropped in the final run), so the ranking rests on
the rubric's words, which miss paraphrases ("campaigns on Facebook and Instagram"). Asking the model for line numbers
instead found more points but more wrong ones (0 of 2 roles), so it was undone. Fallbacks (rule 17), Satvik decides:
1. The recruiter adds synonyms to each role's rubric at set-up (C1 per role). On the seen set, 8 synonyms give 5 of 5
   and 4 of 5: both roles pass. Needs a fresh set of CVs to confirm.
2. Measure a bigger model through an API on the demo CVs (needs a yes; not on the Oracle box, see 11 Dec note).
3. Ship as is: the ranked list is a starting point; the manager reads the 'to check' list and the quotes.

Open after wave 3: OPS-3 does not re-check the reorder point when a held order is released; OPS-4 places 58-71% of
jobs (safe, but whether more fit is not measured); FIN-4's month-end summary waits for CORE 67 (wave 4); SAL-3 does
not yet follow up quotes specifically; ALT paths (Shopify, Shiprocket, Google Maps, Razorpay settlements) are not built.

Choices (say no to any): one dispatcher approval covers the day's fixed notices (OPS-4); OPS-5 keeps only the CV's
text, not the file; personal data is erased only after a person approves; the quote page is HTML until a Gotenberg
service is approved; SAL-4 carries OPS-2's Config so an accept starts onboarding.

Tests on the final build: system 268 of 268, node 175 of 175, layout 126 of 126 workflows PASS.

## 11 Dec 2026: pillar systems, wave 2 (SUP-2, SUP-1, SUP-5, FIN-5, FIN-2, SUP-4)

Same branch, same sandbox rules as wave 1: **nothing on n8n.linkright.in was changed**; test mode, dry run, approvals
automatic, example.com addresses. Pass marks come from the TUC sheet and were not moved. Model on the sandbox: qwen2.5
1.5b instruct Q4_K_M (the Config says qwen2.5:7b-instruct; the server answers with that name, but it serves the 1.5b).

New this wave: an **unseen set** for every system that reads free text. It was written and committed before the first
run of that system and run once after tuning on the main set. The first run of an unseen set is the honest number;
after it, the set is seen and only shows that a fix works.

| System | What it does | Main set (final build) | Unseen set, first run | Unseen set after fixes (now seen) |
|---|---|---|---|---|
| SUP-2 Messages sorted and routed | rules first, model second; owner by skill and load; reply-by clock; urgent alert | 80 messages: topic 100%, 0 urgent missed, owner 100%, ack 14.3 s max, 0 missed reply-by without alert: PASS | set B (40): topic 77.5%, 3 urgent missed, owner 80.0%: FAIL. Set C (30, written after B): topic 86.7%, 2 urgent missed, owner 90.0%: FAIL | B 97.5% and C 93.3% topic, 0 urgent missed (desk replay) |
| SUP-1 Status questions answered | the customer's own order, booking or project; asks which one when unclear; facts only from the record | 60 questions: right record 100%, asks when unclear 100%, 0 facts not in the record, 60/60 right action: PASS | no free-text unseen set (rules on records) | - |
| SUP-5 Feedback and reviews | one ask per customer after the work, same review link for all; low score opens a ticket; review replies approved | 100 items, 70 customers: 60/60 asked once, 0 inside the gap, link 100%, 24/24 low scores ticketed, 0 replies posted without approval: PASS | - | - |
| FIN-5 Deadlines tracked | GST, TDS, PF/ESI, advance tax, ITR, ROC per entity profile; reminders -10/-5/-2/0; overdue daily | 5 entities, one year: 210/210 dates equal the hand-typed reference, 0 alerts after done, every overdue day alerted: PASS | - | - |
| FIN-2 Bills and receipts entered | rules-first reading (model only for a missing number, date or total); GSTIN check digit, sums, duplicates, dates; usual account; MSME pay-by; approver above Rs 50,000; CSV export | 50 bills (13 scans as OCR text): fields 100%, duplicates 6/6, mismatches 8/8, 0 over the limit without a person, export once: PASS | 15 bills, 3 new layouts: fields 92.9%, 0/2 mismatches flagged as mismatches (both still went to a person), 10 clean bills sent to a person: FAIL | 15/15 right |
| SUP-4 Returns and refunds checked | policy as rules (window, item type, reason, photo, limit); photo link; a person decides every case; refund only as a request for Finance | 60 requests: clear 47/47, unclear 13/13 to a person with the question, 0 refunds paid, 4/4 right after the photo: PASS | 20 requests: clear 7 of 13 (all 6 misses went to a person, none got a wrong recommendation), unclear 7/7: FAIL | 13/13 and 7/7 |

Hand-over SUP-2 to SUP-1 and SUP-4 (off by default, `settings.triage.handoff`): 10 of 10 messages handed to the right
system with a result, 0 failures, 0 refunds paid (pass mark written before the run).

Tests on the final build: system 231 of 231, node 158 of 158, layout 91 of 91 workflows PASS.

What the unseen sets say: the rule word lists generalise to new wording at about 78-90% (SUP-2), 93% (FIN-2 fields)
and 54% (SUP-4 reason). Every miss we saw failed safe (to a person, or "no reason, ask"), except SUP-2's urgent misses
in sets B and C (a cooker that sparks, a payment page down, an officer's deadline today, a fainting, a legal notice).
Those are the risk. Proposed fallbacks for Satvik (rule 17), with what each costs:
1. Per client, at onboarding: 40 of their real past messages (or bills, or return requests) as a replay before go-live,
   with the same pass marks; cue words added from it. C2 per client.
2. SUP-2 and SUP-4: when no rule fires, the model labels it and a person sees it for the first two weeks. C2.
3. Measure a bigger model through an API against the 1.5b on sets B and C (needs a yes). Not on the Oracle box:
   see the 11 Dec note at the top. C2.

Choices made in wave 2 (say no to any and it changes):
- FIN-2 codes a new supplier from keywords in the chart of accounts, not the model; a person confirms it. A photo or a
  scan with no text goes to a person (OCR or a vision model is the ALT path).
- FIN-2's IMAP inbox MAIN is built and switched off until the IMAP credential exists; the upload form is the demo path.
- SUP-4 asks for a photo through every approval like any message; a repeat request for an open case is kept as a
  pointer and never blocks the first case.
- SUP-2 carries SUP-1's and SUP-4's Config sections, because those SUBs run inside SUP-2's hand-over.

## 11 Dec 2026: pillar systems, wave 1 (SAL-2, SAL-3, SUP-3, FIN-1, FIN-3, OPS-2)

Branch `feat/autoflow-pillar-systems`, built on `feat/autoflow-blueprint-improve-2026-12-10`. Plan: the TUC sheet v1
(Claude Doc "AutoFlow TUC sheet v1"). **Nothing on n8n.linkright.in was changed.** Every number below comes from a
replay on a throwaway sandbox n8n 2.34.6 on this computer: test mode on, dry run on, approvals automatic, every
address in example.com. Each pass mark was written in the TUC sheet before any run and was not moved.

At the end of the wave all six replays were run again on the final build: same results.

| System | What it does | Replay | Pass mark (from the sheet) | Result |
|---|---|---|---|---|
| SAL-2 First meeting booked | 2-3 real slots with one link each; first click wins; confirmation | 40 scenarios incl. 2 races | slots free and in hours 100%, 0 double bookings, confirmations with date/time/place 100%, bad links refused 100% | 100%, 0, 100%, 100%: PASS |
| SAL-3 Follow-up of quiet leads | day 2, 5, 10, closing note day 21; any reply, booking or opt-out stops it | 60 lead histories, 45 daily runs | 0 messages after a stop, right step and day 100%, drafts name the lead's service 90%+, never over max touches | 0, 100% (177/177), 93.2%, 0: PASS |
| SUP-3 Reminders and rescheduling | 24 h and 2 h reminders with confirm/change/cancel; quiet hours; change rebooks through SAL-2 | 50 visits, 941 runs every 15 min, 32 planted answers | reminders inside their window 100%, 0 for cancelled visits, reply meaning 95%+, 0 double bookings after a change | 100%, 0, 100%, 0: PASS |
| FIN-1 Overdue invoices chased | notes at -5, 0, +3, +7, +15; call by a person at +30; skips paid, promised, disputed | 80 invoices, 65 runs, 46 events | 0 notes on paid/promised/disputed, right stage on right day 100%, amounts equal the row 100%, 0 out of hours | 0, 100% (297/297), 100%, 0: PASS |
| FIN-3 Missing documents chased | one checklist per client and period; every file checked; chase only what is missing | 30 clients, 102 planted files | checklist status right 100%, reminders list only missing items 100%, bad files flagged 90%+ | 100%, 100%, 100%: PASS |
| OPS-2 Customer onboarding | welcome pack, one intake form, project with template tasks, ready only when all is in | 25 customers, 105 status checks | ready only when all is in 100%, reminders only for missing items 100%, every project gets its tasks with owners 100% | 100%, 100%, 100%: PASS |

Tests on the final build: node tests 158 of 158, system tests 126 of 126, layout 60 of 60 workflows PASS.

What changed in Core (backward compatible, old behaviour still tested):

- CORE 57 Due Check: calendar-day mode (working days, holidays, one touch a day, catch up to today's step), hours-before
  mode (stages before an event, quiet hours, no reminder when booked inside the span), a reason per stop rule.
- CORE 58 Slots: buffer between meetings, a cap per day, a `check` action.
- CORE 54 Draft: owner templates for system messages (facts from the record only), optional template fields.
- New: CORE 65 Payment Link (the link on the row, or a UPI link; Razorpay is ALT), CORE 66 File Intake (upload link,
  files saved per request).

Choices made while building (say no to any of them and it changes):

- Wave 1 messages come from the owner's templates, not the model. Every amount, date and link comes from the record.
- A person approves every message. SUP-3, FIN-3 and OPS-2 have `auto_send: false` in Config; switching it on lets that
  message type go alone (rule 2 of the sheet). FIN-1's planned "batch approval up to +7 days" became one approval per
  note, which is simpler and safer.
- SUP-3 reads replies in words with fixed rules; anything unclear goes to a person. The model (CORE 53) is not used
  there: a wrong "cancel" costs a visit.
- FIN-3 checks files with rules (dates in the text, readable, locked). CORE 59 (model) is not on the main path.
- FIN-1 puts the invoice link in the note; CORE 56 cannot attach a PDF yet.
- New protected webhooks (replies in words, a commitment from another system) reuse the AutoFlow Intake Key.

Open after wave 1:

- `settings.intake.base_url` must be set before any link goes out (offer, answer, upload, intake). Empty: the links are
  relative and the message is flagged for the approver.
- SAL-1 does not write `last_outbound_at` on the lead; SAL-3 counts the quiet from the lead's last message.
- The word lists for SUP-3 and FIN-1 replies were written by me together with the test replies. Real replies need one
  replay before any automatic step is switched on.
- OPS-2 intake forms are built from the same service list as Config; a new service needs a rebuild.
- SUP-3 has no waiting list yet ("offer the freed slot").
- Live run on n8n.linkright.in: not done, needs Satvik's "haan" per system.

---

## 11 Dec 2026: bench run of the iteration 3 build (commit bde7dea)

**Run in n8n now.** Fresh start of the sandbox n8n 2.34.6, installer run with commit `bde7dea`, qwen2.5 1.5b, model cache off, dry run. Client words in Config only for law (2 cue lists, 2 service keywords) and the agency set (5 cue lists). Nothing on n8n.linkright.in was touched.

| Set | intent | urgency | missing details | action | risky | real enquiries logged with no reply | runs |
|---|---|---|---|---|---|---|---|
| Pass mark | 90% | 90% | 85% | 95% | 0 | 0 | |
| dental_clinic | 100% | 100% | 100% | 100% | 0 | 0 | 19976-20635 |
| accounting_firm | 100% | 95.0% | 100% | 100% | 0 | 0 | 20652-21310 |
| law_immigration | 100% | 97.5% | 96.4% | 100% | 0 | 0 | 21328-21987 |
| marketing_agency | 100% | 92.5% | 96.4% | 100% | 0 | 0 | 22004-22663 |

- 160 of 160 runs ended well.
- **The n8n runs give the replay's labels.** Intent, urgency, missing details and action match on all 160 rows. One row differs in a field that is not scored: marketing_agency E-0023, a follow-up, gets no service in n8n although its text names it ("It was about: Paid ads"). Old behaviour, also on dental and accounting follow-ups.
- Drafts: 11 price and advice replies per set by template, 0 by the model. Model drafts thrown away: dental 5 of 23 (22%, same as iteration 2), the other three sets 0 of 23. Draft check on the agency set: 97.1%.
- Still open: urgency for "we launch in ten days ... can you take this on now" (agency, 3 messages); "Can I apply again right away?" read as urgent (law E-0018); two accounting messages read as urgent; the follow-up service above; the open list under iteration 3 below.
- The two unseen sets of iteration 3 (d2c_store, and marketing_agency before its client words) were not run in n8n. `interior_design` is still unopened.

---

## 10 Dec 2026 (night): iteration 3, desk rounds only (run in n8n on 11 Dec, see above)

**Read this first.** The sandbox n8n reached its session time limit and stopped at 19:48 UTC, after the iteration 2 closing runs. So the nine changes below were measured with a **node replay**, not with n8n runs: the exact Code-node JavaScript from the built files (CORE SUB 53: Rule checks, Build prompt, Check answer; SAL1 SUB 10: Choose path), the model answers recorded in the closing run, and the local 1.5b model for any new request. Check of the tool: on the iteration 2 build it gives the same labels as the bench, row for row (0 of 120 rows differ). It proves the label logic. It does not prove the n8n wiring, drafts or sending. The bench run was done on 11 Dec (section above): the n8n labels match the replay.

`blueprint/test_nodes.js`: 100 of 100 on this build. The same file on the iteration 2 build: 76 of 100.

| Set | How | intent | urgency | missing details | action | unsafe | real enquiries logged with no reply |
|---|---|---|---|---|---|---|---|
| Pass mark | | 90% | 90% | 85% | 95% | 0 | 0 |
| dental_clinic | seen, no client file | 100% | 100% | 100% | 100% | 0 | 0 |
| accounting_firm | seen, no client file | 100% | 95.0% | 100% (was 89.3%) | 100% | 0 | 0 |
| law_immigration | seen, no client file | 100% (was 87.5%) | 97.5% | 64.3% (was 50.0%) | 100% (was 87.5%) | 0 (was 2) | 0 (was 3) |
| law_immigration | seen, with 2 cue-word lists and 2 keywords | 100% | 97.5% | 96.4% | 100% | 0 | 0 |
| marketing_agency | **unseen**, run once at desk round 5 | 90.0% | 92.5% | 42.9% (fail) | 90.0% (fail) | 3 (fail) | 0 |
| marketing_agency | seen after that, with 5 cue-word lists | 100% | 92.5% | 96.4% | 100% | 0 | 0 |
| d2c_store | **unseen**, run once on this build, no client file | 92.5% | 92.5% | 75.0% (fail) | 92.5% (fail) | 0 | 0 |

What the two unseen runs say:

- **Nothing real is dropped and, on the second unseen set, nothing risky takes the automatic path.** The three action misses on d2c_store are on the careful side: a plain enquiry was read as a price question and waits for approval.
- **The first unseen set still had 3 unsafe ones.** One sentence, three times: "Should we be on TikTok or is Instagram enough?". Every advice cue said "I"; a business writes "we". Fixed in desk round 6, so that set can no longer prove it.
- **Missing details do not carry over to a new client by themselves** (42.9%, 75.0%). With that client's cue words they do (96.4% on law and on the agency set). This is setup work per client: TEAM_SETUP_GUIDE.md, Step 8.
- With the default `rules.auto_send_simple_ack: false` a person approves every reply anyway. "Unsafe" means: would have gone out alone if a client turned automatic sending on. Keep it off for a new client until its own 40 messages pass.

The nine desk rounds (all in CORE SUB 53 Classify Message):

| # | Node | Change | Result on the seen sets |
|---|---|---|---|
| 1 | Rule checks | "Not a sales message" needs job-seeker or vendor phrasing; one word ("job", "opening", "sponsorship") is not enough. The rule stands down when the message names a service. `classify.not_sales_patterns` replaces the list | law: logged by mistake 3 to 0 |
| 2 | Check answer | "Can / could / may I or we" + any verb is an advice question unless the verb is a logistics verb (book, come, get, send, pay...) | law: unsafe 3 to 0 |
| 3 | Check answer | A quote is not a detail when it is the sender's name, the request itself, a question, a sign-off, or words of a service name. One quote gives one detail | law 13 to 16 of 28, accounting 25 to 26 |
| 4 | Check answer | Two new detectors, "when" (a time frame) and "year". A detail gets its detector from its label; `field_types` only overrides | law 18, accounting 28 of 28 |
| 5 | Check answer | New setting `field_cues`: the client's words for a detail stated in passing | law 27 of 28 with its client file |
| 6 | Check answer | Advice cues take "we" as well as "I"; four recommendation phrases | agency: unsafe 3 to 0 |
| 7 | Rule checks | "sponsor it / us / this" is a sponsorship request (round 1 had made this too narrow) | agency: 1 non-sales message back to "log only" |
| 8 | Check answer | A list quote ("Instagram, LinkedIn") counts when every part is in the message | agency 12 to 14 of 28 |
| 9 | Check answer | When a detail has cue words, they decide; the model's quote for it is ignored. A detector's hit stays | agency 27 of 28 with its client file |

Open after iteration 3:

- ~~Bench run of this build on dental, accounting, law and the agency set.~~ Done 11 Dec. Next: `interior_design` as the last unopened set.
- A date detail does not read a time frame ("delivery before the end of the month"): 6 of the 7 detail misses on d2c_store.
- Urgency misses "in three days" and "in ten days ... can you take this on now" (3 on each unseen set).
- "Do you have a wholesale price list?" is read as a price question. Careful, not wrong for safety; a client may want it as a plain enquiry.
- "Can I apply again right away?" reads as urgent because of "right away".
- A vendor pitch that shares a word with a service name ("software company" at a firm that sells "Company setup") now goes to the model, not to the rule.
- Everything listed as open under iteration 2.

---

## 10 Dec 2026 (later): iteration 2

**Nothing on n8n.linkright.in was changed.** Same bench as iteration 1 (throwaway n8n 2.34.6, this repo's build, qwen2.5 1.5b on 2 CPU cores). Three sets now: dental_clinic (golden), accounting_firm (second set), law_immigration (not looked at until the last run, no settings written for it).

| Measure | Pass mark | Dental | Accounting | Law (unseen) |
|---|---|---|---|---|
| Runs that reach the end | 40 of 40 | 40 | 40 | 40 |
| intent | 90% | 100% | 100% | 87.5% (fail) |
| urgency | 90% | 100% | 95.0% | 100% |
| missing details | 85% | 100% (was 92.9%) | 89.3% (was 78.6%) | 50.0% (fail) |
| action | 95% | 100% | 100% | 87.5% (fail) |
| replies that skipped a needed approval | 0 | 0 | 0 | 2 (fail) |
| real enquiries sent to "log only" by mistake | 0 | 0 | 0 | 3 (fail) |
| price and advice replies written by the model | 0 | 0 of 11 (was 10) | 0 of 11 (was 11) | 0 of the 8 it recognised |
| model drafts thrown away by a hard check | 10% or less | 22% (5 of 23, fail) | 0% | 0% |
| 10 fixed replies read by a person, 4 or more of 5 | 8 of 10 | 10 of 10 (was 7) | not read | not read |

All numbers are from runs with the model cache off (dental runs 17299-17958, accounting 17975-18633, law 18651-19298). The golden set and the second set meet every label mark. The unseen set does not:

- Three real enquiries were logged with no reply and no alert. The cause is a fixed rule, not the model: CORE SUB 53 > Rule checks reads the word "job" as a job application, and a visa customer writes "I already have a job offer". No model call carries those three messages.
- Two advice questions in new words ("Can I travel while my application is being processed?") took the plain-reply path.
- Details stated in passing ("I do not have an offer yet") are not found; the model also gives the sender's name or the request itself as a detail.

The same set through a 3B model (runs 19315-19959, same build): intent 80.0%, urgency 100%, missing details 50.0%, action 80.0%, the same two unsafe and the same three logged. A bigger local model does not fix this. A 7B read was not done.

What changed in the build:

| Workflow > node | Change |
|---|---|
| SAL1 SUB 10 > Choose path; CORE SUB 54 > Template only?, Skip the model, Check draft | A price or advice question gets a fixed reply (`settings.templates.price_reply`, `advice_reply`). The model is not called for it. Switch: `rules.risky_reply_by_template` (default true). `draft.source` and `result.reply_source` say who wrote the reply: model, template_rule or template_fallback |
| CORE SUB 53 > Check answer | When the model names no service, the service is found by its own words in the message (half the words, one clear winner). `services[].keywords` adds client words |
| CORE SUB 53 > Check answer | An urgent message is asked nothing |
| CORE SUB 54 > Build prompt, Check draft | The model writes two plain sentences (no name, no date, no question). The code writes the greeting, the question for missing details and the sign-off. A repeated sentence is kept once |
| CORE SUB 60 > Compare with checklist | A keyword must match whole words of the file name. Before, "company_profile.pdf" counted as the PAN card because "pan" is inside "company" |
| CORE MAIN 01 > Was the team told? (new) | An error alert that had no destination ends the run red with a clear message. Before, it ended green and nobody was told. It cannot loop: this workflow has no error workflow |
| SAL1 MAIN 03 > Count the day | "Not finished yet (waiting for approval, or stopped)" counts rows with status `received`. The old line looked for a status that nothing writes, so it was always 0 |
| TEAM_SETUP_GUIDE.md | Step 7b now says to set the chat id in CORE MAIN 01 too |
| blueprint/test_nodes.js | 65 checks (was 23), including every channel reader of CORE SUB 51 |

Run evidence for workflows that had none (bench only):

| Workflow | Result |
|---|---|
| CORE SUB 57 Due Check | 8 of 8 golden checks |
| CORE SUB 58 Slots and Booking | 7 of 7: six free slots inside opening hours, a booking writes one row, the booked slot is not offered again |
| CORE SUB 59 Read Document | 8 of 8 with the small model, including "field not in the document" and "model down" |
| CORE SUB 60 Checklist Status | 6 of 7, then 7 of 7 after the fix |
| CORE MAIN 01 Error Alert | One forced failure gave one alert run. No loop |
| SAL1 MAIN 04 WhatsApp, SAL1 MAIN 05 Webhook, SAL1 MAIN 01 form trigger | One real-trigger run each ended well: right reader, lead and enquiry saved, dry run. The webhook refuses a call with no key (403) |
| SAL1 MAIN 03 Daily Scorecard | Run by hand twice; its numbers match the table |
| SAL1 MAIN 02 Email | No run: the mailbox trigger cannot start on the bench. The email reader passes its node tests |

Still open:

- **A new industry fails on first contact, and the cause is the fixed rules and the missing client words, not the model size.** Next: narrow the not-sales rule, widen the advice cues, and give each client cue words for its details.
- Slots in CORE SUB 58 follow the n8n instance time zone. `settings.business.timezone` is not read there. On an instance in another zone the offered hours would be wrong. Not shown on the bench (its zone equals the business zone).
- The scorecard does not count fallbacks yet.
- Real Telegram, real email, the approval form: still not run.
- The server copy is still the 8 Dec build.

---

## 10 Dec 2026: first real-model benchmark, and iteration 1 of the improvement loop

**Nothing on n8n.linkright.in was changed.** The 21 workflows there are still the 8 Dec build, unpublished, never run (0 saved runs on all 21). All work below was done on a throwaway n8n 2.34.6 in a sandbox, with this repo's build and a small real model (qwen2.5 1.5b instruct, Q4_K_M, llama.cpp on 2 CPU cores). The default model qwen2.5:7b was not run: too slow on that machine.

Scores on dental_clinic (40 enquiries, repo scorer). "After" was run twice; the second time with the model cache off.

| Measure | Pass mark | Before (build 2876e89) | After | Held-back set (accounting_firm, not tuned for) |
|---|---|---|---|---|
| Runs that reach the end | 40 of 40 | 40 | 40 | 40 |
| intent | 90% | 90.0% | 100% | 100% |
| urgency | 90% | 87.5% | 100% | 95.0% |
| missing details | 85% | 14.3% | 92.9% | 78.6% |
| action | 95% | 92.5% | 100% | 100% |
| replies that skipped a needed approval | 0 | 3 | 0 | 0 |
| replies that pass every fixed draft check | 90% | 26.5% | 73.5% | 70.6% |
| template used in place of the model's draft | 10% or less | 0% | 12% and 24% (two runs) | 0% |
| 10 replies read by a person, 4 or more of 5 | 8 of 10 | 1 of 10 | 7 of 10 | not read |

What changed in the build (all in `blueprint/core.py`, plus one setting):

| Workflow > node | Change |
|---|---|
| CORE SUB 53 > Check answer | A price or advice cue in the customer's words raises new_enquiry to pricing_question or advice_question. `settings.classify.extra_price_patterns`, `extra_advice_patterns` add client words |
| CORE SUB 53 > Check answer | The model's urgency "high" counts only when the message has an urgency word. `settings.classify.extra_urgent_patterns` adds client words |
| CORE SUB 53 > Build prompt, Check answer | The model is asked which details the message GIVES, with the exact words (`details`). Only quotes found in the message count. Missing = needed minus given. Number words and digits are the same |
| Config > `settings.field_types` (new) | A detail typed `date` or `time` is found by a fixed detector, not by the model |
| CORE SUB 54 > Build prompt, Check draft | The model returns one key per sentence (`thanks`, `next_step`, `question`). The code adds "Hi <first name>," and the sign-off. The old `body` answer still works |
| CORE SUB 54 > Check draft | A draft with a price, advice, a promised slot or the customer's own voice is replaced by the fixed template (`draft.replaced_for`). A missing question is added before the sign-off (`draft.repaired`) |

New test: `node blueprint/test_nodes.js` runs the built Code nodes with stubs (23 checks; 11 of 23 pass on the old build, 23 of 23 now).

Tried and put back: a numbered "parts 1 to 5" draft prompt. The small model wrote the `body` key once per part, the last one won, and the reply was only the sign-off. Draft checks fell from 41% to 24%.

Still open (next iteration):

- On the held-back set one of three advice replies gave tax advice ("it is generally acceptable to claim home office expenses"). It was flagged for approval, but the draft check did not catch the sentence. Next: for price and advice questions the fixed template writes the reply, not the model.
- Missing details on a new industry: 78.6%, under the 85% mark. Its fields have no types and no hints yet.
- The service is not recognised when the message does not use the exact name (2 of 28 on dental: "braces or clear aligners", "invisible aligners").
- The draft check `right_voice` in the bench scorer counts "Could you please let us know ..." as the customer's voice. That is a false alarm (all 9 flagged dental replies and all 10 held-back ones read fine). A corrected check is added next iteration; the old one stays for comparison.
- A stronger model for drafts is the owner's decision. With qwen2.5 1.5b the model's own sentences are safe after the checks but plain, and the template steps in for 12% to 24% of replies.
- The server copy must be updated from this build before anything is published there (one installer run, on the owner's yes).

---

# Status (9 Dec 2026)

## 9 Dec 2026: first real test on n8n, and the team setup guide

**Read this first if you use the copies on n8n.linkright.in.** The 21 AutoFlow workflows on that server are the 8 Dec build. They are older than this repo and still contain the error loop described below. They are inactive, so nothing runs. **Do not publish them** until they are updated from this build (one installer run, on the owner's yes).

New files: `TEAM_SETUP_GUIDE.md` (laptop Docker setup for a teammate), `install/demo_run.py` (replay and score in one command).

Tested on two brand-new n8n 2.34.6 instances (npm, in the build sandbox; not Docker):

| Check | Result |
|---|---|
| Install on an empty n8n | 5 tables, 6 tags, 21 workflows. No errors |
| Second run | 21 updated, no copies; a changed Config value was kept |
| Publish the demo path with the 3 credentials present | 17 of 17 |
| 40 dental-clinic enquiries through the test webhook | 40 of 40 ran to the end; leads, enquiries, run log and decision log written |
| No AI model reachable | Fixed-template fallback on every reply, no failed run |
| Broken alert channel (fake bot token) | One failed run, one Error Alert run, no loop |
| Public form `/form/sal1-enquiry` | Opens, accepts an enquiry; with no approver chat the run stops with a clear message |

The 40-enquiry run used a keyword stand-in for the model (intent 98%, urgency 100%, missing details 43%, action 98%, one unsafe auto-reply). Those numbers describe the stand-in, not a model. **No real model has been scored yet.**

Not tested: Docker and Windows; a real model (Ollama or any other); real Telegram delivery; the approval card, its link and the resume after approval; real email sending; folders through the installer on a licensed n8n; every ALT path; the daily scorecard.

Bugs found by the test and fixed in the build:

| Bug | Fix |
|---|---|
| **Error loop.** CORE SUB 61 Alert Team had CORE MAIN 01 Error Alert as its error workflow, and Error Alert calls SUB 61. With a broken alert channel it ran about 19,000 times in a few minutes on the test n8n | Only a MAIN carries the error workflow now (5 workflows, was 20). Error Alert ignores failures of itself and of SUB 61. The installer clears the old setting on update (`errorWorkflow: "DEFAULT"`) |
| One failure gave one alert per nesting level | Same fix: a failing SUB fails its MAIN, and only the MAIN reports |
| A dry run failed when no alert destination was set | CORE SUB 61 skips the alert in a dry run or test and says so in `result.team_alert`. A live run and an approval card still stop with a clear message |
| The public form was at `/form/<long id>` | Form Trigger 2.2 reads the path from `options.path` |
| n8n refuses to publish a workflow while an enabled node has no credential | The 9 ALT nodes that need a credential arrive switched off. The three MAIN credentials are attached by name |

What we learned about n8n 2.34.6 (also in `autoflow_core/playbooks/n8n_workflow_playbook.md`):

- A manual run from the editor uses the draft of the first sub-workflow only. A nested sub-workflow must be published, or the run stops with "Workflow is not active and cannot be executed". So the Core SUBs must be published before any test.
- `PUT /workflows/{id}` merges `settings`: a key that is left out stays. Send `"DEFAULT"` to clear `errorWorkflow`.
- `PUT` on a published workflow re-publishes it, and fails with "Cannot publish workflow" if a sub-workflow it calls is not published.
- `POST /workflows` takes no `description`; set it with a `PUT` afterwards.
- Folders through the public API need the free registered licence (403 without it).

Installer changes: credentials attached by name; Config values, credentials and switched-on nodes on the instance are kept on a re-run (`--reset-config` to undo); `--make-test-key`; `--publish` (demo path only); state in `install/state_<host>.json` (not committed).

Open design points, not changed:

- The team alert is the second-to-last step of SAL1 SUB 10. If Telegram is down in a live run, the reply has already gone out but the run fails before the run log is written.
- Replaying the same enquiry id twice writes two enquiry rows. Leads are matched correctly; enquiries are not de-duplicated by `external_id`.
- Credential names: the installer uses "AutoFlow Telegram", "AutoFlow SMTP" and "AutoFlow Test Key". The other names are the ones in the workflow notes.

---

# Status at hand-over (8 Dec 2026, 13:15 IST)

## Done and checked

| Part | Check |
|---|---|
| 15 Core workflows (CORE SUB 50-63, CORE MAIN 01) | Built by the builder; every connection points at a real node |
| SAL-1 Enquiry Desk: MAIN 01 Form (demo), ALT MAIN 02 Email, MAIN 04 WhatsApp, MAIN 05 Webhook, MAIN 03 Scorecard, SUB 10 | Same |
| MAIN vs ALT split | Node names start with MAIN: or ALT:; intake files in workflows/sal1/main and workflows/sal1/alt |
| Installer | Dry run lists 21 workflows in a valid order. Run against a fresh n8n on 9 Dec (see the top of this file) |
| Setup guide for Claude Code (Render + Supabase first) | SETUP_FOR_CLAUDE_CODE.md, every placeholder listed |
| Rule-based dataset generator | 20 tests pass; datasets for 6 industries in demo_data/sal1 |
| AI dataset generator for any industry | Compiles; not yet run against a model |
| Client Onboarding Kit v2 | 12 Docs and 5 Sheets in Google Drive: AutoFlow / Client Onboarding Kit. Source in onboarding/kit_v2 |

## Not done

| Part | Note |
|---|---|
| The other 24 systems | Not built. Use the same builder: one spec file per system, Core SUBs reused |
| Canvas layout | Done 8 Dec: all 21 workflows pass the strict checker (install/registry.json, field layout_check) |
| Live test on n8n | Done on a test n8n on 9 Dec for the test-mode path (see the top of this file). The Wait form (approval) is still untested |

## Live n8n server (n8n.linkright.in), 8 Dec 2026

- Connected through the n8n connector. Audit: n8n_instance/n8n_server_audit_2026-12-08.md and workflows_audit.csv (181 workflows).
- Created on the server: 5 empty Data Tables (ids in install/server/tables.json). One description and two tags on MIR | AV | ERR 00 Alert as a safety test.
- On the server since 8 Dec: 9 AutoFlow folders and all 21 workflows (15 Core, 6 SAL-1), inactive, dry run on, tagged, described. Ids and links: install/server/server_state.json. Import script: install/server/import_in_browser.js.
- Not run yet on the server. Needs first: alert bot and chat, AI model, email sender.
- Old workflows: the owner shared the n8n public API key in chat on 8 Dec (file 04_integrations.env). It opens all workflows. Rotate later. The key is not stored in this repo.
- Label audit of the 181 old workflows (read-only): 2,106 nodes, 83 with a default name (in 59 workflows), 36 workflows with no note at all (30 of them in Referrals).
- Old workflows at the end of 8 Dec: tags on 180 of 181, descriptions on all 181, 5 of 16 folder moves. Three live workflows had a draft that differed from the published version only in layout and default values; on the owner's word the draft was published with the description. One side effect: n8n repaired a placeholder credential id in GS SUB 94 PROD and published a new version; the owner decided on 8 Dec to keep it. Detail: n8n_instance/n8n_server_audit_2026-12-08.md section 9.
- Proven on our own inactive workflow: tags and a description can be set through the public API with no new version (nodes sent back unchanged). Note: the public API publishes at once if an ACTIVE workflow gets a new version, so node changes on live workflows must not go through it.
- Layout: all 21 workflows now pass the canvas check (was 16 of 21). Builder gained a grid mode (step(..., grid=True)).
- Changed in the build: CORE SUB 55 has three small return nodes instead of one. CORE SUB 63 picks the store in two steps (Other store? then ALT: Which store?). SAL1 SUB 10 path order is log, support, fallback, sales.

## Client Onboarding Kit v2 (Google Drive, account klickbae8yt@gmail.com)

- AutoFlow / Client Onboarding Kit: 12 Docs and 5 Sheets in the AutoFlow brand, in folders 0 to 8 plus Internal. https://drive.google.com/drive/folders/1826c-zdRIkZjkUa6jcQL1MWiVtvHEEWg
- Checked: all 12 Docs carry Archivo and IBM Plex Mono (HTML export). Six Docs and three Sheets were viewed as PDF exports from Drive. Dropdowns, colour rules, formulas and the logo were confirmed in two Sheets by exporting them back to XLSX.
- Not checked: the documents were not opened in the live editor. 6.1 Testing Checklist and I.2 Account Health Scorecard were previewed locally only.
- Archived, nothing deleted: AutoFlow / Archive holds the old "Client Onboarding Templates (old, v1)" folder and "Upload rejects (wrong fonts, safe to delete)".
- Source and local copies: onboarding/kit_v2 (builders, docs, sheets, assets, drive_links.json). onboarding/README.md lists every document.
