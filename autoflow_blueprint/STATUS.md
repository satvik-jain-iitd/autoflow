# Status (last update 9 Dec 2026)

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
