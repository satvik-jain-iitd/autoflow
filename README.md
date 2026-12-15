# AutoFlow

AutoFlow takes repetitive work off a small business with n8n workflows: 25 jobs in five pillars (Marketing, Sales, Support, Finance, Operations), built on 22 shared blocks.

The website: https://autoflow.satvik-jain.com. Its home page shows all 25 jobs on one map, and each job can be stepped through at `/how-it-works/`.

## Start here

| You want to | Read |
|---|---|
| set AutoFlow up on a laptop n8n | `autoflow_blueprint/TEAM_SETUP_GUIDE.md` |
| read the product and where it stands | `autoflow_blueprint/README.md`, then `autoflow_blueprint/STATUS.md` |
| change the website | `website/README.md`, then `docs/website/DESIGN.md` |

## What is in this repo

| Folder | What it is | Part of |
|---|---|---|
| `autoflow_blueprint/` | The product: the workflow templates of the 25 systems and the shared blocks, the Python builder that makes them, demo data and the installer | Product |
| `autoflow_core/` | The AutoFlow engine (linter, validator, crawler, scripts) and the playbooks the team works by, for example `playbooks/n8n_workflow_playbook.md`. `ARCHITECTURE.md` describes it | Product |
| `clients/` | Work for clients: `Miraya_Media_House/` and `Social_Media_Growth/` | Product |
| `industry_verticals/` | Plans and templates for one industry at a time. Today: influencer marketing | Product |
| `sandbox/` | Tests and experiments. Today: `llm_bench/`, the tests of local AI models | Product |
| `website/` | The live website: plain HTML, CSS and JavaScript, no build step | Website |
| `tests/` | Two browser tests of the website | Website |
| `docs/` | Documents: the first blueprint of the business, diagrams, the website's design rules and tools, and the archive of old files. See `docs/README.md` | Both |

Files at the top:

| File | What it is |
|---|---|
| `CLAUDE.md`, `Gemini.md`, `ERROR_LOG.md` | Working rules and the error log for the AI agents that work in this repo |
| `vercel.json` | Tells Vercel that the website is the folder `website/` |
| `.github/workflows/deploy-website.yml` | The job that puts `website/` live after every change to it on `main` |
| `.design-guard/`, `.gitleaksignore`, `.gitignore` | Settings for tools: the website's design check, the key scanner, and git |

## The numbers, and how to count them

Run these from the top of the repo.

| What | Count | Command |
|---|---|---|
| Pillars | 5 | `ls -d website/*-automation/ \| wc -l` |
| Systems (the 25 jobs) | 25 | `ls -d autoflow_blueprint/workflows/*/ \| grep -vc /core/` |
| Workflows | 149 | `find autoflow_blueprint/workflows -name '*.json' \| wc -l` |
| Shared blocks | 22 | `ls autoflow_blueprint/workflows/core/*.json \| wc -l` |

## Three house rules

1. **This repo is public.** Never put a key, a password or a client's private data into it.
2. **`main` changes only with the owner's yes.** A pull request is the easy way to show a change first.
3. **Tests before a merge.** For the website the commands are in `website/README.md`.

## Where the old front page went

Until 15 Dec 2026 this file described the system architecture, the five phases of a client project and the target customers for three pillars (its section 4). That text is kept, word for word, in `docs/archive/legacy_2026/README_2026-12-03.md`. Other old files from the top of the repo are in the same folder.
