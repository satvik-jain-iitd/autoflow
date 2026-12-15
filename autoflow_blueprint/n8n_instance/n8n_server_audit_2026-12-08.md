# n8n server audit (n8n.linkright.in, 8 Dec 2026)

**In one line:** the server was in better shape than expected. 175 of 181 workflows already sat in a folder; descriptions and tags were missing. **Status at the end of 8 Dec:** tags are on 180 of 181, descriptions on all 181, 5 of 16 moves done. Section 9 has the detail, including one side effect on a GoServe PROD workflow.

| Fact | Number |
|---|---|
| n8n version | 2.34.6 |
| Workflows before today | 181 (136 active, 45 inactive, 0 archived). The numbers below are about these. |
| Workflows now | 202 (the 21 new AutoFlow workflows, all inactive) |
| In a folder | 175 |
| Loose (no folder) | 6 |
| With a description, as found | 1. Now 181 (section 9) |
| With tags, as found | 0 (23 tags existed, used by nothing). Now 180 |
| Open to the n8n connector (MCP access on) | 11 |
| Credentials | 69 |
| Data Tables | 26 before today, 31 now |

Full list, one row per workflow: `workflows_audit.csv` (id, name, folder, move, active, tags, description and its text, nodes, notes on the canvas, default-named nodes).

Sections 1 to 6 describe the server as it was found. Sections 7 to 9 say what was changed.

## 1. Folders as found

| Folder | Workflows | Active | Open to connector |
|---|---|---|---|
| GoServe (directly inside) | 12 | 7 | 0 |
| GoServe / Dev | 18 | 18 | 0 |
| GoServe / Prod | 27 | 22 | 0 |
| job-search | 36 | 20 | 0 |
| Referrals / Candidate Related | 10 | 9 | 0 |
| Referrals / Job Related / Amex | 7 | 5 | 0 |
| Referrals / Job Related / Navii | 5 | 4 | 0 |
| Referrals / Ingestion Related | 4 | 2 | 0 |
| Referrals / Analytics | 4 | 3 | 0 |
| Instagram | 10 | 10 | 0 |
| Miraya / AI Video | 10 | 10 | 10 |
| Miraya / Personal Brand | 8 | 8 | 0 |
| Miraya / Leads | 2 | 2 | 0 |
| Miraya / Image prompts, Creators, Reply, Shared | 1 each | 2 of 4 | 1 (Image prompts) |
| Productivity / Lead Management | 8 | 0 | 0 |
| Productivity / Email management | 2 | 1 | 0 |
| Productivity (directly inside) | 2 | 2 | 0 |
| LinkedIn | 5 | 5 | 0 |
| Kuiklo | 1 | 1 | 0 |
| No folder | 6 | 5 | 0 |

Empty folder: `Dwelo`.

## 2. Workflows to move (the one table)

This is the list as found. Since then 5 of the 12 GoServe DEV workflows (the inactive ones) were moved; the 4 INSTA and the 7 live GoServe DEV ones are waiting (section 9). The connector has no "move" tool.

| Workflow | Is now | Should be | What to do |
|---|---|---|---|
| INSTA-3 Poster Recreator | no folder | Instagram | Move. Same project as the 10 workflows already there. |
| INSTA-4 Media Server | no folder | Instagram | Move |
| INSTA-5 Background Library Builder | no folder | Instagram | Move |
| INSTA SUB 01 Ollama Vision | no folder | Instagram | Move |
| TEMP_DRIVE_LIST (active) | no folder | your call | The name says temporary but it is active. Keep and move to Instagram, or switch off. I will not touch it without your word. |
| My workflow (inactive) | no folder | your call | Looks like an empty scratch workflow from 1 Dec. Reported, not deleted. |
| 12 GoServe DEV workflows (GS MAIN 30 to 34, 92, 93 and GS SUB 30, 32, 33, 93, 94, the ones without "PROD") | GoServe | GoServe / Dev | Their PROD twins are in Prod and the other DEV workflows are in Dev. Likely an oversight. Confirm, then move. |

Click path for a move: Workflows list, the three dots on the workflow card, Move, pick the folder.

## 3. Descriptions

179 workflows have none. A description is one to three plain sentences: when it runs, what it does, what it writes.

Tested today on one live workflow (`MIR | AV | ERR 00 Alert`): adding a description and tags through the connector did **not** create a new version and did **not** touch the published version. The workflow stayed active on the same version. So descriptions and tags are safe to add to live workflows.

To write an honest description I have to read the workflow. That needs connector access (section 6).

## 4. Tags (labels)

Proposed: every workflow gets a project tag and a role tag. GoServe also gets DEV or PROD.

| Kind | Tags |
|---|---|
| Project | 🏭 AutoFlow, 🍔 GoServe, Miraya, Referrals, Job Search, Instagram, LinkedIn, Lead Engine, Productivity, Kuiklo |
| Role | MAIN, SUB, ERROR, TOOL |
| Environment (GoServe only) | DEV, PROD |

The proposed tags for each workflow are in `workflows_audit.csv`. 13 workflows have a name that does not say MAIN or SUB (for example "Inbox Triage", "Warning - Reset Jobs"); their role is marked "?" until I can read them.

Old tags: 23 exist and 22 are used by nothing. Two pairs are near-copies ("Miraya" and "MIRAYA", "Lead Generation" and "Lead-Gen"). Reported only. I reuse "Miraya", "🍔 GoServe" and "🏭 AutoFlow" and delete nothing.

## 5. Node and step labels

Not checked yet for 170 workflows (no access). The one workflow I could read is already in good shape: one sticky note per step with What and Needs, plain node names, notes on nodes.

A warning before any renaming: most of these workflows are built by scripts in their own project folders (GoServe, job-search, Miraya AV, Lead Engine). If a node is renamed on the server and not in the script, the next deploy from the script puts the old name back, and a renamed node can break a line of code that calls it by name. My plan: count first, show you the number per project, and rename only where you say yes.

## 6. Access: why only 11 workflows

n8n decides per workflow whether the connector may open it. The switch is called "MCP access". It is on for the 10 Miraya AI Video workflows and the Image prompts workflow, and off for the other 170. The connector's own words: "Enable MCP access from the workflow card in the workflows list, or from the workflow settings."

I did not go around this switch. **Decision, 8 Dec:** the owner switches MCP access on for the projects he wants worked on (way 1). Later the same day the owner shared the public API key instead and approved tags, descriptions and the moves on the old workflows; section 9 says what that allowed and what it did not.

The three ways that were on the table:

1. You switch MCP access on for the projects you want me to work on. Cleanest. I do not know if n8n has a bulk switch; per workflow it is the card menu.
2. You tell me to work through your Chrome, signed in as you. Then I can do all 181, including the moves.
3. Leave the old workflows alone and only build AutoFlow.

## 7. What changed on the server on 8 Dec

| Change | Detail |
|---|---|
| 5 Data Tables created (empty) | core_run_log, core_decision_log, sal_leads, sal1_enquiries, sal_bookings |
| 9 folders created | AutoFlow and everything under it (section 8) |
| 21 workflows created, all inactive | 15 Core, 6 SAL-1. Each has a description and tags and is open to the connector. Dry run is on in every Config. |
| 16 tags created | CORE, SAL-1, MAIN, SUB, ALT, ERROR, TOOL, DEV, PROD, Instagram, Job Search, Kuiklo, Lead Engine, LinkedIn, Productivity, Referrals |
| Tags on 180 old workflows | Project + role, and DEV or PROD on GoServe. After each one the workflow was read back: same version, same active state. "My workflow" (empty) got none. |
| Descriptions on 55 old workflows | 44 inactive ones through the public API, 11 live Miraya ones through the connector. Each read back: same version, nodes, links, settings and stored state. |
| Descriptions on 121 more live workflows | Through the public API, after the owner accepted that n8n publishes the same version again. 120 read back unchanged and still live. 1 was changed by n8n itself (section 9). |
| 5 inactive GoServe DEV workflows moved to GoServe / Dev | GS MAIN 31, 33, 92, 93 and GS SUB 33. The API accepted the move; the folder view was not looked at afterwards. |

Not done to any old workflow: nothing renamed, deactivated, archived or deleted, and no workflow was run. 121 live workflows were published again on the version they already had (the owner's yes, 8 Dec). One exception to "no node changed" is in section 9.

How it was done: the connector made the tables and the Miraya descriptions. The AutoFlow folders and workflows went in through the owner's Chrome session (script `install/server/import_in_browser.js`, it only adds). Tags and the inactive descriptions went through the public API with the key the owner shared in chat.

## 8. AutoFlow on this server

```
AutoFlow
├── Core                     CORE MAIN 01 + CORE SUB 50 to 63 (15 workflows)
├── Marketing                (empty)
├── Sales
│   └── SAL1 Enquiry Desk    SAL1 MAIN 01 Form (demo), SAL1 MAIN 03 Scorecard, SAL1 SUB 10
│       └── ALT intake       SAL1 MAIN 02 Email, MAIN 04 WhatsApp, MAIN 05 Webhook
├── Support                  (empty)
├── Finance                  (empty)
└── Operations               (empty)
```

A folder for each further system is made when that system is built, so there are no empty folders with guessed names.

Checked after the import: 21 of 21 found, each in the right folder, 0 active, 0 without a description, tags on all. One workflow (SAL1 SUB 10) was opened in the editor: boxes, notes, node icons and links all draw correctly. Ids, folders and links: `install/server/server_state.json`.

Not checked yet: nothing has been run. Before a first dry run three things are yours to decide (your rules): which Telegram bot and chat gets AutoFlow alerts, which AI model the demo uses, and the sender for email replies.

## 9. After the API key (8 Dec, later)

The owner shared the n8n public API key. It opens every workflow, so the full check could be done.

**Label check of the 181 old workflows (read only)**

| What | Number |
|---|---|
| Nodes | 2,106 |
| Nodes still carrying a default name ("If", "Loop Over Items", "When Executed by Another Workflow") | 83, in 59 workflows (41 of them live) |
| Workflows with no note on the canvas at all | 36. 30 are in Referrals (Amex and Navii). The others: Inbox Triage, Kuiklo bot, the two GoServe website forms, three Tools, TEMP_DRIVE_LIST, My workflow. |
| One wrong note found | RD-M2 Radar Digest: its "RUN CAPTURE" note is a copy of RD-M1's. It really runs digest.py. |

Per workflow: `workflows_audit.csv` (tags, description, notes, default names). Who calls which sub-workflow: `who_calls_what.json`.

**Descriptions on the live workflows**

Read in the n8n 2.34.6 source, not guessed: when a workflow is live, any update through the public API ends by publishing the current draft again, even a description-only update. The owner was told and said yes on 8 Dec: descriptions only, change nothing else.

| Result | Number |
|---|---|
| Description written, workflow read back: still live, same version, same published version, same nodes, links, settings, trigger count | 120 |
| Description written, but n8n changed one thing by itself | 1: `GS SUB 94 Health and cost numbers PROD` |
| Held back at first because the draft differed from the published version, then done on the owner's word (below) | 3: `MIR | Leads | 1 Google X-ray AI plan vlatest`, `CREATOR-1 Search Form`, `SUB — Amex Candidate Embeddings` |
| Empty workflow, got a one-line description | 1: `My workflow` |

No failed runs on the server between the start of this run and the check after it. GoServe PROD ticks kept running through it.

**The three workflows whose draft was published with the description**

Before writing, the draft and the published version of each were compared node by node. The only differences were where nodes sit on the canvas, and settings that the published version states and the draft leaves out. Each left-out setting was checked against the n8n 2.34.6 source and is that node's default (for example Code mode "run once for all items", webhook "respond immediately", data table "any condition", sort column "createdAt"). So the published behaviour is the same; only the version id that is live changed.

| Workflow | Published before | Published now (was the draft) |
|---|---|---|
| MIR \| Leads \| 1 Google X-ray AI plan vlatest | 35efb55a | e3245d2d |
| CREATOR-1 Search Form | 804efa04 | 4773b312 |
| SUB — Amex Candidate Embeddings | 38bd3c76 | f27cc1a2 |

All three read back live, same nodes, links, settings and trigger count. The old versions are in each workflow's history.

**The one side effect: GS SUB 94 Health and cost numbers PROD**

Its node "Read n8n errors" pointed at a credential id that does not exist: the placeholder text `REPLACE_N8N_API_CRED_ID`, with the name "GoServe n8n API". The DEV twin has the real id. When the workflow was saved, n8n itself looked the credential up by name and put in the real id, the same one DEV uses. Because a node changed, n8n made a new version and published it.

- Before: that node failed quietly (it is set to carry on after an error), so the PROD scorecard had no failed-runs number.
- Now: the node can read the failed runs, like DEV.
- Called by: GS MAIN 90 Daily scorecard PROD (22:15 India time) and GS MAIN 93 PROD (inactive). It reads only.
- Old version `943f2273` is in the workflow's history. Publishing it again puts the live behaviour back exactly as it was. The draft cannot keep the placeholder: n8n repairs it on every save.

**Decided by the owner, 8 Dec:** GS SUB 94 PROD stays as it is now, with the repaired credential. No rollback.

**Still open** (the owner will say what comes next)

| Item | Needs |
|---|---|
| Moves: 4 INSTA to Instagram, 7 live GoServe DEV to GoServe / Dev | Not done: the owner said descriptions only. Through the public API a move also publishes again. |
| TEMP_DRIVE_LIST, My workflow | Owner's decision: keep, switch off, delete |
| Notes for the 36 workflows that have none, and the 83 default node names | A change to the workflow itself, so a new version. Project by project, only on the owner's yes. |
| The API key | Shared in chat. Rotate later. It is not stored in the repo or in any document. |
