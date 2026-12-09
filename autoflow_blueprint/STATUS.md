# Status at hand-over (8 Dec 2026, 13:15 IST)

## Done and checked

| Part | Check |
|---|---|
| 15 Core workflows (CORE SUB 50-63, CORE MAIN 01) | Built by the builder; every connection points at a real node |
| SAL-1 Enquiry Desk: MAIN 01 Form (demo), ALT MAIN 02 Email, MAIN 04 WhatsApp, MAIN 05 Webhook, MAIN 03 Scorecard, SUB 10 | Same |
| MAIN vs ALT split | Node names start with MAIN: or ALT:; intake files in workflows/sal1/main and workflows/sal1/alt |
| Installer | Dry run lists 21 workflows in a valid order; not yet run against a live n8n |
| Setup guide for Claude Code (Render + Supabase first) | SETUP_FOR_CLAUDE_CODE.md, every placeholder listed |
| Rule-based dataset generator | 20 tests pass; datasets for 6 industries in demo_data/sal1 |
| AI dataset generator for any industry | Compiles; not yet run against a model |
| Client Onboarding Kit v2 | 12 Docs and 5 Sheets in Google Drive: AutoFlow / Client Onboarding Kit. Source in onboarding/kit_v2 |

## Not done

| Part | Note |
|---|---|
| The other 24 systems | Not built. Use the same builder: one spec file per system, Core SUBs reused |
| Canvas layout | Done 8 Dec: all 21 workflows pass the strict checker (install/registry.json, field layout_check) |
| Live test on n8n | No n8n was reachable from the build sandbox. Data Table node filter fields and the Wait form are the first things to check on import |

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
