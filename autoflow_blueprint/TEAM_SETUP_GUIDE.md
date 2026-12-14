# AutoFlow on your own n8n: team setup guide

For a teammate who runs n8n in Docker on a laptop. Written 9 Dec 2026 for Bhavya.
Follow the steps in order. Each step says what you should see. If you see something else, go to **Troubleshooting** at the end.

Time: about 30 minutes. Nothing in this guide sends a message to a real customer.

---

## What you are installing

- **21 n8n workflows**: 15 shared building blocks (`CORE ...`) and the first system, **SAL-1 Enquiry Desk** (`SAL1 ...`).
- **5 n8n Data Tables** that hold leads, enquiries, bookings and logs.
- **Demo data**: 40 made-up enquiries for a dental clinic, plus 5 other industries.

What SAL-1 does: a person sends an enquiry. The system reads it, saves the lead, labels it (new enquiry, price question, spam and so on), writes a reply, asks a person to approve it, sends it, and alerts the team.

Two words you will see everywhere:

| Word | Meaning |
|---|---|
| **MAIN** | The path shown in a demo: web form, Data Tables, Telegram alerts, email replies. Switched on. |
| **ALT** | Built and ready, but switched off: WhatsApp, Slack, Google Sheets, Supabase and others. Leave them alone for now. |

Safety switches, all on by default:

- `dry_run: true` in every workflow. A reply is written and saved but **not sent**.
- Every demo address ends in `example.com`, which never delivers.
- The installer never deletes anything and never runs a workflow.

---

## Step 0. Check what you have

| You need | How to check |
|---|---|
| n8n running in Docker | Open `http://localhost:5678`. You see the n8n login. |
| n8n version **2.34.6 or newer** | In n8n: bottom-left menu > **Help** > **About n8n**. This guide was tested on 2.34.6 only. If yours is older, update the image first and keep the same Docker volume, so nothing is lost. |
| Python 3.8 or newer | In a terminal: `python3 --version` (Windows: `python --version`). No extra packages are needed. |
| git | `git --version` |
| Access to the private GitHub repo `satvik-jain-iitd/autoflow` | Ask Satvik to add you if the clone in Step 1 fails. |
| Ollama (optional) | Only if you want real AI replies. Without it the system still works and uses a fixed reply. See Step 5. |

Two Docker notes:

1. **Mac and Windows (Docker Desktop):** nothing to change.
2. **Linux:** the n8n container cannot see programs on your laptop by default. Add this to your `docker run` command: `--add-host=host.docker.internal:host-gateway` (in docker-compose: `extra_hosts: ["host.docker.internal:host-gateway"]`). Start Ollama with `OLLAMA_HOST=0.0.0.0`.

---

## Step 1. Get the code

```
git clone https://github.com/satvik-jain-iitd/autoflow.git
cd autoflow
git checkout feat/autoflow-blueprint-v1
cd autoflow_blueprint
```

Every command below is run from this `autoflow_blueprint` folder.

---

## Step 2. Make an n8n API key

1. In n8n: **Settings** > **n8n API** > **Create an API key**. Give it any name. Copy the key.
2. In your terminal, tell the scripts where n8n is. This lasts until you close the terminal.

Mac or Linux:

```
export N8N_URL=http://localhost:5678
export N8N_API_KEY=paste-your-key-here
```

Windows PowerShell:

```
$env:N8N_URL="http://localhost:5678"
$env:N8N_API_KEY="paste-your-key-here"
```

Never save the key inside this repo.

---

## Step 3. Install

First look at the plan. This changes nothing:

```
python3 install/install.py --dry-run
```

You should see 5 Data Tables and 21 workflows listed, ending with `21 workflows. All arrive inactive.`

Now install:

```
python3 install/install.py
```

You should see 21 lines starting with `created`, then:

```
Done: 21 workflows, 5 Data Tables. Nothing is published or switched on; ...
```

Open n8n. The 21 workflows are there, each with a description and tags (`AutoFlow`, `CORE` or `SAL-1`, `MAIN` or `SUB`).

**About folders.** If you see `Folders skipped: folders need n8n's free registered licence`, that is fine. Everything works without folders. To get them later: n8n > **Settings** > **Usage and plan** > **Unlock** (free, needs an email), then run `python3 install/install.py` again.

**Running it again is safe.** A second run updates the same 21 workflows. It never makes copies. It keeps your Config values, your credentials and any node you switched on.

---

## Step 4. Create two credentials

n8n will not publish a workflow while a switched-on node has no credential. So before the first run you need these two. The names must match **exactly**, because the installer finds them by name.

### 4a. `AutoFlow Telegram` (for team alerts and approval cards)

Make a **new** bot. Never reuse a bot from another project.

1. In Telegram, open a chat with **@BotFather**.
2. Send `/newbot`. Give it a name, then a username that ends in `bot`.
3. BotFather replies with a token. Copy it.
4. In n8n: **Credentials** > **Create credential** > search **Telegram API** > paste the token into **Access Token** > **Save**.
5. Rename the credential (click its name at the top) to:

```
AutoFlow Telegram
```

### 4b. `AutoFlow SMTP` (the mailbox replies are sent from)

Use a test mailbox you own. While `dry_run` is true, no email is sent.

1. In n8n: **Credentials** > **Create credential** > search **SMTP**.
2. Fill in your mailbox. For a Gmail test mailbox: **Host** `smtp.gmail.com`, **Port** `465`, **SSL/TLS** on, **User** = the full address, **Password** = a Google *app password* (Google account > Security > 2-Step Verification > App passwords). Your normal Gmail password will not work.
3. **Save**, then rename the credential to:

```
AutoFlow SMTP
```

A third credential, `AutoFlow Test Key`, is made for you in the next step.

---

## Step 5. Publish the demo path

```
python3 install/install.py --make-test-key --publish
```

You should see:

```
credential 'AutoFlow Test Key' created ...
credentials attached by name: AutoFlow SMTP, AutoFlow Telegram, AutoFlow Test Key
published 17 of 17 demo-path workflows.
```

What was published: the 15 `CORE` workflows, `SAL1 SUB 10 Process Enquiry` and `SAL1 MAIN 01 Form Enquiry`. The other four SAL-1 workflows (email, WhatsApp, webhook intake and the daily scorecard) stay off.

The test key value is saved on your laptop in `~/.autoflow/`, outside the repo.

### Optional: a real AI model

The default settings expect **Ollama** on your laptop with the model `qwen3.5:2b` (about 2.7 GB), the same model the Oracle box uses:

```
ollama pull qwen3.5:2b
```

Which model for which job, and which models a license forbids for client work: `autoflow_core/playbooks/oracle_model_guide.md`.

Model size rule: a local model is 4B or smaller (1B to 2B is best). A 7B model does not run properly on the Oracle box. If a job needs a bigger model, use an API model with a key (see `ai._alt_examples`), not a bigger local one. The build fails on a local model above 4B.

If you skip this, every reply uses a fixed template and the result says `fallback`. That is enough to test the plumbing.

The model is a default, not a decision. To use another one, change `ai.model` (and `ai.base_url`, `ai.provider`) in the Config node, as shown in Step 7. Ready-made examples for OpenRouter, OpenAI, Groq and Anthropic are under `ai._alt_examples` in the same node.

---

## Step 6. First test: 40 demo enquiries (test mode)

```
python3 install/demo_run.py --limit 5
```

You should see five lines like this, then a score table:

```
  1  E-0001  spam               log_only               logged     1s
  2  E-0002  new_enquiry        reply_auto             dry_run    4s
```

If that works, run all 40 from a clean start (`--clear` empties the five AutoFlow tables; it only works on a local n8n):

```
python3 install/demo_run.py --clear
```

How to read the result:

| You see | Meaning |
|---|---|
| `dry_run` | A reply was written and saved. Nothing was sent. This is correct. |
| `logged` | Spam or not a sales message. No reply, by design. |
| `sent_to_support` | An existing customer wrote in. The team is alerted instead of an auto-reply. |
| `fallback` | The AI model did not answer, so the fixed template was used. Check Ollama. |
| Score table | Compares each answer with `expected.json`. Pass marks: intent 90%, urgency 90%, missing details 85%, action 95%, and zero replies that skipped a needed approval. |

With no AI model the score will **fail**. That is expected: the labels come from the model. The test still proves that every step runs.

Where to look in n8n:

- **Data Tables** tab: `sal1_enquiries` (one row per enquiry, with the reply text), `sal_leads`, `core_run_log`.
- **Executions** tab: every run, step by step.

In test mode, approvals are automatic and team alerts are skipped until you set a chat id. So this test needs no Telegram chat.

---

## Step 7. Second test: the real form, with approval

This is the path a client sees. It needs your Telegram chat id.

**7a. Get your chat id.** Send any message to your new bot in Telegram. Then open this address in a browser, with your bot token in place of `<token>`:

```
https://api.telegram.org/bot<token>/getUpdates
```

Find `"chat":{"id":123456789`. That number is your chat id. (For a group: add the bot to the group, send a message there, and use the group's id. It starts with a minus sign.)

**7b. Put it in the settings.** In n8n open **SAL1 MAIN 01 Form Enquiry** > double-click the **Config** node. All settings for this workflow live in this one node. Change only these values:

| Setting | Set it to |
|---|---|
| `alert` > `telegram_chat_id` | your chat id, in quotes |
| `approval` > `telegram_chat_id` | your chat id, in quotes |
| `approval` > `approver_name` | your name |
| `send` > `from_email` | the address of your SMTP mailbox |
| `ai` > `model` | only if you use a different model |

Leave `dry_run` as `true`. Click **Save**, then **Publish**. In n8n 2.x a saved change is only a draft until you publish it.

**Do the same in one more workflow.** Open **CORE MAIN 01 Error Alert** > **Config** and set `alert` > `telegram_chat_id` to the same chat id. Save and Publish. Failure alerts use this workflow's own Config, not the one in SAL1 MAIN 01. If you skip this, a failed run still shows in **Executions**, and the error alert run next to it is red with the message `A workflow failed and nobody was told`.

**7c. Send an enquiry.** Open:

```
http://localhost:5678/form/sal1-enquiry
```

Fill the form and submit. What should happen:

1. Telegram shows an **approval card** with the drafted reply and a link.
2. Open the link **on the same laptop** (it points to `localhost`, so it will not open on your phone). Approve, edit or reject.
3. Telegram shows a team alert marked `[DRY RUN]`.
4. In **Data Tables** > `sal1_enquiries` the new row has the reply text and `reply_status` = `dry_run`.

Once a chat id is set, `demo_run.py` also posts one `[DRY RUN]` alert to that chat for every enquiry it sends (40 enquiries, about 37 alerts). Use `--limit 5` if you do not want that many.

This step was **not** machine-tested, because it needs a real Telegram bot and a person. If it breaks, send Satvik the failed run from the **Executions** tab.

---

## Step 8. Before a new client: its own words, and its own 40 messages

The demo passes for a dental clinic. A new kind of business uses new words, and on first contact the labels are wrong in places (measured on four other industries, see STATUS.md). So do this for every new client, before anything is switched on for them:

1. **Keep `rules` > `auto_send_simple_ack` at `false`.** Then a person approves every reply. Do not change it until step 4 passes.
2. **Collect 30 to 40 real past messages of this client** and mark, for each one, what it is (enquiry, price question, advice question, not sales) and which details it gives.
3. **Write the client's words into Config** (SAL1 MAIN 01 > Config). All of these are optional lists; add only what the messages show:

| Setting | What to write | Example |
|---|---|---|
| `services` > `keywords` | other words customers use for a service | `"keywords": ["permit"]` for "Work visa" |
| `field_cues` | for a detail, the words that show it was given | `"job_offer": ["offer"]`, `"company": ["we are a"]` |
| `classify` > `extra_advice_patterns` | questions that need an expert | `"can we claim"` |
| `classify` > `extra_price_patterns` | this client's price words | `"retainer"` |
| `classify` > `not_sales_patterns` | replaces the built-in list of "not a sales message" phrases | for an agency that sells sponsorships |

4. **Replay the 40 messages** (`install/demo_run.py --dir <folder>`) and score them. Go on only when: no real enquiry is logged without a reply, no advice or price question takes the automatic path, and missing details are right in 85% or more.

Details with a label that says "date", "time", "timeline" or "year" need no cue words: a fixed detector reads them.

---

## Updating later

```
git pull
python3 install/install.py
```

Your Config values, credentials and switched-on nodes are kept. **Careful:** n8n re-publishes a published workflow when it is saved, so the new version is live at once.

To put the repo's default settings back: `python3 install/install.py --reset-config`.
To compare your n8n with the repo without changing anything: `python3 install/install.py --check`.

## Stopping

- One system: open its MAIN workflow > **Config** > set `kill_switch` to `true` > Save > Publish.
- Everything: unpublish `SAL1 MAIN 01 Form Enquiry` in n8n.
- The scripts never delete. To remove the blueprint, archive the workflows by hand in n8n.

---

## Rules while you test

1. `dry_run` stays `true` until Satvik has read a dry run and says yes.
2. No real customer data on a laptop. Use the demo datasets.
3. A new Telegram bot for AutoFlow. Never another project's bot.
4. Keys and passwords never go into this repo, a workflow node or a chat message.
5. Never edit workflow JSON by hand. Change `blueprint/*.py` and run `python3 blueprint/build.py`.
6. Leave nodes named `ALT: ...` switched off unless you are setting up that channel.

---

## Troubleshooting

| You see | Cause | Fix |
|---|---|---|
| `Cannot reach n8n` or `401` from `install.py` | Wrong `N8N_URL`, or the API key was not set in this terminal | Repeat Step 2 in the same terminal window. |
| `Folders skipped: ...` | n8n has no free registered licence | Safe to ignore. See Step 3. |
| `NOT published: ... Create in n8n ...` | A credential from Step 4 is missing or has a different name | Create or rename it. Names are exact, including capitals. Run Step 5 again. |
| `waiting  CORE SUB ...` then `NOT updated` | A published workflow needs a sub-workflow that is not published | Run `python3 install/install.py --publish`. |
| `demo_run.py`: `HTTP 404` | The demo path is not published | Step 5. |
| `demo_run.py`: `HTTP 403` | Wrong test key | Delete `~/.autoflow/test_key_*.txt` and the `AutoFlow Test Key` credential, then run Step 5 again. |
| `demo_run.py`: `HTTP 500` | A run failed | n8n > **Executions** > open the red run. The message names the step. |
| Every line says `fallback`; run log shows `ENOTFOUND host.docker.internal` | Docker cannot reach Ollama | Linux: see the Docker notes in Step 0. Also check `ollama list` shows the model. |
| `Workflow is not active and cannot be executed` when you press **Execute workflow** | The `CORE` sub-workflows are not published | Step 5. n8n runs nested sub-workflows only when they are published. |
| `Alert has nowhere to go: channel "telegram" has no destination` | No chat id in Config | Step 7a and 7b. |
| A red run of `CORE MAIN 01 Error Alert`: `A workflow failed and nobody was told` | No chat id in the Config node of CORE MAIN 01 | Step 7b, second part. Then open the other red run next to it to see what failed. |
| `Authorization failed - please check your credentials` at `MAIN: Telegram` | Wrong bot token | Open the `AutoFlow Telegram` credential and paste the token again. |
| The form address shows `404` | `SAL1 MAIN 01 Form Enquiry` is not published | Step 5. |

---

## What is in this folder

| Path | What it is |
|---|---|
| `TEAM_SETUP_GUIDE.md` | This file. |
| `workflows/` | The 21 workflow files that get installed. Built by the builder; do not edit by hand. |
| `install/install.py` | The installer. `--help` lists every option. |
| `install/demo_run.py` | Sends a demo dataset through SAL-1 and scores it. |
| `install/registry.json` | Every workflow: what it does, its order, the credentials and tables it uses. |
| `install/datatables.json` | The five Data Tables and their columns. |
| `install/server/` | Records of the copy on Satvik's server (`n8n.linkright.in`). Not needed on a laptop. |
| `blueprint/` | The Python builder. `python3 blueprint/build.py` rebuilds `workflows/`. |
| `demo_data/` | Demo datasets for six industries, and the generator. |
| `n8n_instance/` | Audit of the 181 older workflows on Satvik's server (lists and notes only, no workflow files). |
| `onboarding/` | The client onboarding kit (source of the Google Drive documents). |
| `STATUS.md` | What is done, what is not, and every change with its date. |
| `SETUP_FOR_CLAUDE_CODE.md` | The same setup written for an AI coding agent, for a hosted n8n. |

---

## What was tested, and what was not

Tested on 9 Dec 2026 on two brand-new n8n 2.34.6 instances. They ran from npm in a build sandbox, **not** in Docker. The n8n version and its API are the same.

| Check | Result |
|---|---|
| Install on an empty n8n | 5 tables, 6 tags, 21 workflows created. No errors. |
| Run the installer again | 21 updated, no copies. A changed Config value was kept. |
| Publish with the three credentials in place | 17 of 17 published. |
| Publish without the credentials | Refused, with a message naming what is missing. |
| 40 demo enquiries in test mode | 40 of 40 ran to the end. Leads, enquiries and logs were written. |
| No AI model reachable | Every reply used the fixed template. No run failed. |
| Alert channel broken (wrong bot token) | One failed run gave one error alert. No loop. |
| Public form | Opens and accepts an enquiry. With no approver chat set, the run stops with a clear message. |

Not tested:

- **Docker itself**, and Windows.
- **Ollama itself.** The 9 Dec run used a keyword stand-in in place of a model. From 10 Dec a real local model (qwen2.5 1.5b, run with llama.cpp) labelled and answered the demo sets; the scores are in `STATUS.md`. Since 14 Dec the default is `qwen3.5:2b` (on the Oracle box); it has not been measured on the demo sets yet.
- **Real Telegram delivery, the approval card and its link, real email sending.**
- **Folders through the installer** on an n8n that has the licence.
- **Most ALT paths**: email intake as a whole run; Slack; Google Sheets and Calendar; Supabase. WhatsApp intake, webhook intake and the daily scorecard had one dry run each on 10 Dec (sandbox, stand-in credentials).
- **The 10 Dec (night) changes to CORE SUB 53 in n8n.** They passed a node replay and 100 node tests, not yet an n8n run. See `STATUS.md`.

Found and fixed during this test (details in `STATUS.md`):

1. An error loop. The alert workflow reported its own failures to itself and ran about 19,000 times in a few minutes on the test n8n. Now only MAIN workflows report failures, and the error workflow ignores failures of the alert path.
2. The public form was at a long random address instead of `/form/sal1-enquiry`.
3. A dry run failed when no Telegram chat was set. Now it skips the alert and says so. A live run still stops.
