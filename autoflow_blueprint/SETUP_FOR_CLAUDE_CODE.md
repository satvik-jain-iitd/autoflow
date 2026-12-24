# Setup instructions for Claude Code

Read this whole file before doing anything. Follow the steps in order. Stop and ask Satvik before any step marked **ASK FIRST**.

## What this repo is

The AutoFlow blueprint: n8n workflow templates built from a Python builder, with demo datasets and an installer.

- `workflows/` holds the JSON. `install/registry.json` lists every workflow, its install order, the credentials it needs and the tables it uses.
- Every system has a **MAIN path** (shown in a demo) and **ALT paths** (built, switched off until their credential exists). Intake workflows sit in `workflows/<system>/main/` or `workflows/<system>/alt/`. Inside a workflow, every node whose name starts with `MAIN:` is the demo path, and every node starting with `ALT:` is an alternative.
- Nothing is activated by the installer. Nothing is deleted.

## Target order

1. **Render + Supabase (try first).** n8n runs on Render; its database is Supabase Postgres.
2. If step 1 fails, use the laptop Docker n8n (`~/Desktop/n8n-local`), then the Oracle box.

Secrets live in `~/Desktop/Secrets/` (folder 0700, files 0600). Read keys from there. Never print a key, never commit one, never put one in a workflow node.

## Step 1. Check the n8n instance (Render + Supabase)

1. Find the Render service for n8n. Its URL is `N8N_URL`. Read the n8n API key from `~/Desktop/Secrets/` (file name contains `n8n` and `render`; if none, **ASK FIRST**, then create one in n8n Settings > n8n API and save it to the Secrets folder with a timestamp).
2. Check these Render environment variables. If any is missing, **ASK FIRST** before changing env (it restarts the service):
   - `DB_TYPE=postgresdb`, `DB_POSTGRESDB_HOST`, `DB_POSTGRESDB_PORT` (Supabase pooler: 6543 transaction or 5432 session; n8n needs **session** mode or the direct host), `DB_POSTGRESDB_DATABASE=postgres`, `DB_POSTGRESDB_USER`, `DB_POSTGRESDB_PASSWORD`, `DB_POSTGRESDB_SSL_ENABLED=true`, `DB_POSTGRESDB_SSL_REJECT_UNAUTHORIZED=false`.
   - `N8N_ENCRYPTION_KEY` (must never change after first start; keep a copy in Secrets).
   - `WEBHOOK_URL=https://<render-url>/` and `N8N_EDITOR_BASE_URL=https://<render-url>/` (forms, test webhooks and approval links use them).
   - `GENERIC_TIMEZONE` and `TZ` = the client's time zone (default `Asia/Kolkata`).
   - `EXECUTIONS_DATA_PRUNE=true`, `EXECUTIONS_DATA_MAX_AGE=168`.
   - `N8N_RUNNERS_ENABLED=true`.
3. Render free instances sleep. Approval waits and schedules need an always-on plan. Tell Satvik if the plan is free.
4. Check: `curl -s -H "X-N8N-API-KEY: $N8N_API_KEY" $N8N_URL/api/v1/workflows?limit=1` returns 200.
5. Check the n8n version. The installer was tested on 2.34.6 only (Data Tables, publish model). If older, **ASK FIRST** before upgrading.

## Step 2. Build and test locally

```
python3 blueprint/build.py                       # rebuilds workflows/ and install/registry.json
python3 -m unittest discover -s demo_data -p "test_*.py"
python3 install/install.py --dry-run             # shows what would be created
```

The builder runs the canvas checker on every workflow. Some branchy workflows report link-crossing warnings; the JSON is still valid. Fixing layout = change the `w.step(...)` rows in `blueprint/*.py`, never the checker.

## Step 3. Install

```
export N8N_URL=...  N8N_API_KEY=...   # from Step 1, for this one shell only
python3 install/install.py --only SAL-1
```

This creates the Data Tables, imports Core and SAL-1 in order, swaps every `@@WF:<key>@@` and `@@TABLE:<name>@@` token for real ids, attaches credentials by name, and writes `install/state_<host>.json` (not committed). Run it again to update; it never makes copies and it keeps the Config values, credentials and switched-on nodes that are already on the instance. Careful: n8n re-publishes a published workflow when it is saved.

If `POST /data-tables` fails (older n8n, or the API shape differs), create the tables by hand from `install/datatables.json` (all columns type string), put their ids into `install/state_<host>.json` under `tables`, and run again.

## Step 4. Every placeholder and what to do with it

| Placeholder | Where | What to do |
|---|---|---|
| `@@WF:<key>@@` | Execute Workflow nodes, `settings.errorWorkflow` | Done by install.py. If you import by hand, replace with the id of the named workflow. |
| `@@TABLE:<name>@@` | Config node `settings.store.tables` | Done by install.py. |
| `settings.business.*` | Config node in every MAIN | Fill from the client's BRW (Google Drive: AutoFlow / Client Onboarding Templates). Demo values are BrightSmile Dental. |
| `settings.services`, `field_labels`, `owners` | Config node | From BRW section 3. Or copy `demo_data/sal1/<industry>/settings.json`. |
| `settings.ai` | Config node | MAIN: Ollama. On Render there is no local Ollama, so set `provider: openrouter`, `base_url: https://openrouter.ai/api/v1`, and a model, then create credential **Header Auth "AutoFlow AI Key"**: name `Authorization`, value `Bearer <key from Secrets openrouter file>`. Attach it to node `ALT: Ask AI with key` in CORE SUB 50. |
| `settings.alert.telegram_chat_id` | Config node | Create a **new** Telegram bot for the client (never Aurora's bot). Credential **Telegram "AutoFlow Telegram"**. Get the group chat id by sending a message and reading `getUpdates`. **ASK FIRST** before creating a bot. |
| `settings.approval.telegram_chat_id` | Config node | The approver's chat id. Same bot. |
| `settings.send.from_email`, `from_name` | Config node | The demo mailbox. Credential **SMTP "AutoFlow SMTP"** on node `MAIN: Send by email` in CORE SUB 56 and `ALT: Send by email` in CORE SUB 61. |
| `settings.send.whatsapp.phone_number_id` | Config node | ALT only. From Meta Business > WhatsApp > API setup. Two credentials: **WhatsApp API "AutoFlow WhatsApp"** (access token and business account id) for `CORE SUB 56`, then switch on "ALT: Send by WhatsApp"; and **WhatsApp OAuth "AutoFlow WhatsApp App"** (client id and secret of the Meta app) for the start step of `SAL1 MAIN 04`. n8n's own WhatsApp steps answer Meta's check and test its signature, so no extra branch is needed. One Meta app can feed one such start step. |
| `settings.store.type` | Config node | `datatable` (MAIN). For Supabase tables set `supabase` and `store.supabase.url`, create the same tables in Supabase with a `record_key` text primary key, and credential **Header Auth "AutoFlow Supabase Key"** = `apikey: <service role key>`. |
| `settings.store.google_sheets.document_id` | Config node | ALT only. One sheet per table, header row = the columns in `install/datatables.json`. |
| Header Auth **"AutoFlow Test Key"** | every `Test link` node | `python3 install/install.py --make-test-key` creates it (header `X-AutoFlow-Test`, random value saved in `~/.autoflow/`, outside the repo). `install/demo_run.py` reads it from there. |
| Gmail OAuth2 **"AutoFlow Gmail"** | `SAL1 MAIN 02` | ALT only. Sign in with Google for the enquiry inbox. A self-hosted n8n needs its own Google OAuth client first. |
| IMAP **"AutoFlow Enquiry Inbox"** | `SAL1 MAIN 02` | ALT only, for any other mail app: switch on "ALT: New email" and switch off "New Gmail message". The demo mailbox's IMAP with an app password. |

Credentials cannot be read back through the API. Create each one in the n8n UI with the exact name shown above and run `install.py` again: it attaches credentials by name (the list is at the top of `install/install.py`). n8n refuses to publish a workflow while a switched-on node has no credential, so **"AutoFlow Telegram"**, **"AutoFlow SMTP"** and **"AutoFlow Test Key"** must exist before Step 5. ALT nodes that need a credential arrive switched off.

## Step 5. Publish the demo path (ASK FIRST on a server)

n8n runs a nested sub-workflow only when it is published, so nothing can be tested before this step.

```
python3 install/install.py --make-test-key --publish
```

This publishes Core, `SAL1 SUB 10` and `SAL1 MAIN 01 Form Enquiry` (17 workflows) and nothing else. `dry_run` stays true. ALT MAINs and the daily scorecard stay off until their credentials exist and a test passes.

## Step 6. Test with the demo dataset (dry run, nothing leaves)

```
python3 install/demo_run.py --limit 5        # then without --limit for all 40
```

It loads the dataset's known people into the lead table, sends each enquiry to the test webhook, saves the answers to `install/results_<host>.json` and scores them.

Pass marks: intent 90%, urgency 90%, missing details 85%, action 95%, and zero replies that skipped a needed approval. Do not lower them. With no AI model reachable every reply uses the fixed template and the score fails; that only proves the plumbing.

Leave `dry_run: true` until Satvik has read a dry run.

## Step 7. Write down what you did

Add a line to `docs/CHANGELOG.md` for every change, and any lesson to `tasks/lessons.md`.
