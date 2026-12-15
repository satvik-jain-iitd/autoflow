# AutoFlow Blueprint

n8n workflow templates for the AutoFlow five-pillar framework (Marketing, Sales, Support, Finance, Operations), built by a Python builder, with demo datasets and an installer.

## Start here

1. **A teammate setting this up on a laptop n8n (Docker): read `TEAM_SETUP_GUIDE.md`.** Three commands and two credentials.
2. Claude Code on a hosted n8n: read `SETUP_FOR_CLAUDE_CODE.md` and follow it.
3. People: open `install/registry.json` to see every workflow, what it does and what it needs.
4. What is done, what is not, and every change: `STATUS.md`.

## What is in this batch

| Part | Status |
|---|---|
| Core: 14 shared SUBs + CORE MAIN 01 Error Alert | Built |
| SAL-1 Enquiry Desk: 4 intake MAINs (1 MAIN path, 3 ALT), scorecard, SUB 10 | Built |
| Demo datasets for SAL-1, 6 industries (`demo_data/sal1/`) | Built |
| Rule-based dataset generator + tests (`demo_data/generate_demo_dataset.py`) | Built |
| Installer (`install/install.py`) | Tested 9 Dec 2026 on two fresh n8n 2.34.6 instances: install, re-run, publish, check |
| Demo run and scoring (`install/demo_run.py`) | Tested: 40 of 40 enquiries ran end to end in test mode (with a stand-in for the AI model) |
| Other 24 systems | Not built in this batch |

## MAIN vs ALT

- **MAIN** = the path shown in a demo: web form intake, n8n Data Tables, Telegram alerts, email replies.
- **ALT** = built and ready, switched off until a credential is added: email, WhatsApp and webhook intake; Supabase, Google Sheets and any-API record stores; Slack, email and webhook alerts; WhatsApp, SMS, Telegram and webhook replies; keyed models and Anthropic.
- Node names start with `MAIN:` or `ALT:`. Intake workflows are in `workflows/<system>/main/` and `workflows/<system>/alt/`.

## Names

`<SCOPE> <MAIN|SUB> <number> <what it does>`. Scope is the use case id without the hyphen (SAL1) or CORE. MAIN 01-09, own SUB 10-49, Core SUB 50-99 (50 + the shared sub-workflow number). Tables: `core_*`, `sal_*`, `sal1_*`.

## Rebuild

```
python3 blueprint/build.py
```

Never edit workflow JSON by hand: edit `blueprint/*.py` and rebuild.
