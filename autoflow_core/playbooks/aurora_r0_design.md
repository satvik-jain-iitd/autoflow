# Aurora R0 — n8n Workflow Design Doc (DRAFT for Satvik review)

> **Status:** DESIGN-ONLY — not deployed.
> **Workflow name (proposed):** `MIRAYA-AURORA-R0-TelegramRouter`
> **Date drafted:** 2026-05-19
> **Builds on:** `vision.md` §16 (Aurora ka dimaag), §18 R0 (Aurora Alive), `n8n_workflow_playbook.md`
> **References these existing assets:**
> - Telegram credential ID: `T8XHKGUOBWGEgp01` (`telegram-sma-v2`)
> - Sub-workflow: `MIRAYA-SUB-llm-call-pool` (ID `vNwoFT1HqXHKKyHL`, webhook `/webhook/miraya-sub-llm-call-pool`)
> - Sub-workflow: `MIRAYA-SUB-mongo-raw-insert` (ID `T7wTP3FMD7evEtQc`, webhook `/webhook/miraya-sub-mongo-raw-insert`)
> - Sub-workflow: `MIRAYA-SUB-telegram-approval` (ID `GkAvz3eg5KF4ERS4`, webhook `/webhook/miraya-sub-telegram-approval`)
> - MongoDB credential ID: `ZId1p3cgYHjx3EM3` (`MongoDB account`, bound to `127.0.0.1:27017`)

---

## Section A — Narrative intro (Romanized Hindi)

Aurora ek **Telegram orchestrator** hai. R0 mein bas itna karna hai: koi bhi message Telegram pe aaye → Aurora samjhe (LLM se), decide kare "ye Scout ka kaam hai ya Drafter ka ya kuch aur", aur reply de "Bhai abhi Scout zinda nahi hai, R1 mein aayega — but tera message log ho gaya". Real employee logic R1-R6 mein aayega. R0 ka asli kaam = **plumbing prove karna**: Telegram in → LLM router → Mongo log → Telegram out, sab end-to-end 3 second mein chale.

Iska matlab R0 mein hum:
1. Ek single n8n workflow banayenge — `MIRAYA-AURORA-R0-TelegramRouter`
2. Triggers — Telegram Trigger node (TGcred) listening on `message` + `callback_query`
3. Pehle slash commands deterministically handle karenge (`/brief`, `/queue`, `/draft`, `/status`, `/help`)
4. Baaki sab natural language → router LLM (Cerebras llama-3.3-70b via existing pool) → 12 employee tags mein se ek pick
5. Switch node 12 cases mein branch → har case ek skeleton "Hello, [Employee] yahan — R0 mein abhi sirf zinda hoon" reply
6. Parallel mein hamesha MongoDB log call jaata hai (fire-and-forget pattern from playbook §1)
7. Reply Telegram pe wapas bhej dete hain — text + inline keyboard agar relevant ho

---

## Section B — Node-by-node spec

> **Workflow name:** `MIRAYA-AURORA-R0-TelegramRouter`
> **Tags:** `MIRAYA`, `MIRAYA-AURORA`, `R0`
> **Folder:** `Miraya / Aurora`
> **Color scheme:** Blue=trigger, Yellow=transform, Purple=AI, Orange=logic, Green=action, Grey=utility
> **typeVersion:** Telegram nodes `1.2`, Webhook `2`, Switch `3.2`, Set `3.4`, MongoDB `1.1`, Code `2`, HTTP Request `4.2`, RespondToWebhook `1.1`.

### Trigger layer

#### Node 1 — `Trigger_Telegram` (BLUE)
- **Type:** `n8n-nodes-base.telegramTrigger`
- **typeVersion:** `1.2`
- **Credential:** `T8XHKGUOBWGEgp01` (telegram-sma-v2)
- **Parameters:**
  - `updates`: `["message", "callback_query"]`
  - `additionalFields`: `{}`
- **Position:** `[0, 300]`

> **Risk:** Telegram bot = one webhook URL. If `TUC1.2c-SanikaApproval` already binds same credential, n8n fan-outs updates to both workflows. Each must filter foreign prefixes.

---

### Filter layer

#### Node 2 — `Filter_AllowList` (ORANGE)
- **Type:** `n8n-nodes-base.if`, typeVersion `2.2`
- **Purpose:** Drop messages from non-founders. Satvik/Sanika/Aman only.
- **Condition:** `{{ ["<satvik_tg_id>", "<sanika_tg_id>", "<aman_tg_id>"].includes(String($json.message?.from?.id ?? $json.callback_query?.from?.id)) }}`
- **True branch:** Node 3
- **False branch:** Node 13 (`Respond_Unauthorized`)

---

### Normalization layer

#### Node 3 — `Set_NormalizePayload` (YELLOW)
- **Type:** `n8n-nodes-base.set`, typeVersion `3.4`
- **Purpose:** Single canonical shape — `{ kind, text, chat_id, user_id, user_name, raw_update_id, ts_iso }`
- **Assignments:**
  ```
  kind          = {{ $json.callback_query ? 'callback' : ($json.message?.text?.startsWith('/') ? 'command' : 'natural') }}
  text          = {{ $json.callback_query?.data ?? $json.message?.text ?? '' }}
  chat_id       = {{ String($json.callback_query?.message?.chat?.id ?? $json.message?.chat?.id) }}
  user_id       = {{ String($json.callback_query?.from?.id ?? $json.message?.from?.id) }}
  user_name     = {{ $json.callback_query?.from?.username ?? $json.message?.from?.username ?? '' }}
  raw_update_id = {{ $json.update_id }}
  ts_iso        = {{ $now.toISO() }}
  ```
- **Keep only set:** true

---

### Kind router

#### Node 4 — `Switch_KindRouter` (ORANGE)
- **Type:** `n8n-nodes-base.switch`, typeVersion `3.2`
- **Outputs:**
  - `kind == 'command'` → Node 5
  - `kind == 'callback'` → Node 6
  - `kind == 'natural'` → Node 7

---

### Branch I — Slash commands (deterministic)

#### Node 5 — `Switch_SlashCmd`
- Cases on first token of `text`:
  - `/brief` → 5a, `/queue` → 5b, `/draft` → 5c, `/status` → 5d, `/help` → 5e
  - Default → Node 7 (`LLM_Route`)

#### Nodes 5a-5e — Set nodes producing `{reply_text, reply_markup, employee_tag}`
- `5a Build_BriefReply` → `"🟢 *Aurora alive.* 0 leads (Scout R1). 0 drafts (Drafter R2). R0 plumbing check ✅"`
- `5b Build_QueueReply` → `"📭 Queue empty. Review queue Drafter R2 ke saath."`
- `5c Build_DraftReply` → `"✍️ Drafter R0 stub. R2 mein real drafts."`
- `5d Build_StatusReply` → `"🔍 Status lookup R0 placeholder. R1 (Scout) ke baad live."`
- `5e Build_HelpReply` → Full Hinglish help text listing commands + natural language examples.

All 5a-5e → Node 10 (Merge).

---

### Branch II — Callbacks (button taps)

#### Node 6 — `Callback_Handler` (Code node)
- Parses `callback_data` as `<ACTION>:<payload>`.
- R0: just acknowledges, doesn't fire downstream.
- Output: `{reply_text: "🟢 ${action} received for \`${payload}\`. R0 just logs.", employee_tag: 'aurora_self'}`
- → Node 10.

---

### Branch III — Natural language router

#### Node 7 — `LLM_Route` (PURPLE, HTTP Request)
- **URL:** `https://n8n.linkright.in/webhook/miraya-sub-llm-call-pool`
- **Body:**
  ```json
  {
    "system_prompt": "<see below>",
    "user_input": {"message": "={{ $json.text }}", "sender": "={{ $json.user_name }}"},
    "expected_keys": ["employee_tag", "intent", "confidence"],
    "model_override": "llama3.1-8b",
    "vendor_override": "cerebras"
  }
  ```
- **Options:** `timeout: 8000`, retry `maxTries: 2`, `waitBetweenTries: 1500`

**12 employee tags:** `aurora_self`, `scout_in`, `scout_us`, `scorer`, `intel`, `drafter_in`, `drafter_us`, `sequencer`, `replier`, `signal`, `creator_matcher`, `analyst`.

**System prompt:**
```
You are Aurora — the routing brain of Miraya AI. Miraya has 12 AI employees:
- aurora_self: meta/self queries ("kaise ho?", "kaun ho tum?")
- scout_in: Indian D2C/SaaS leads harvest
- scout_us: US/Global AI/SaaS leads harvest
- scorer: lead grading (GREEN/YELLOW/RED, hot/warm/skip)
- intel: deep research on a hot lead
- drafter_in: Sanika-voice Indian brand pitches
- drafter_us: casual US AI/SaaS founder DMs
- sequencer: follow-up scheduling
- replier: reply classification + draft response
- signal: real-time Twitter/LinkedIn watch
- creator_matcher: match creators to a brand
- analyst: weekly metrics + retro

Classify the user's message to EXACTLY ONE tag. If ambiguous, default to aurora_self.
Return ONLY: {"employee_tag":"<one_of_above>","intent":"<short_phrase>","confidence":<0-1>}
```

#### Node 8 — `Set_RouterResult` (YELLOW)
Flatten pool response — pull `parsed.*` to top level, carry forward chat_id/text/user/ts from Node 3.

#### Node 9 — `Switch_EmployeeTag` (ORANGE, 12-way)
- **Mode:** expression
- **Output expression:** `={{ ['aurora_self','scout_in','scout_us','scorer','intel','drafter_in','drafter_us','sequencer','replier','signal','creator_matcher','analyst'].indexOf($json.employee_tag) }}`
- Fallback (indexOf=-1) → output 0 (aurora_self)

12 outputs → 12 `Reply_<Employee>` Set nodes (skeleton messages):

| Tag | Skeleton reply |
|-----|----------------|
| aurora_self | "👋 Aurora yahaan — routing brain. `/help` dekh." |
| scout_in | "🇮🇳 Scout-IN — soya hoon. R1 mein zinda." |
| scout_us | "🌍 Scout-US — R1 wait." |
| scorer | "📊 Scorer — R1 mein GREEN/YELLOW/RED rating." |
| intel | "🔬 Intel — R2 mein LinkedIn deep-dive." |
| drafter_in | "✍️ Drafter-IN (Sanika voice) — R2." |
| drafter_us | "✍️ Drafter-US (casual) — R2." |
| sequencer | "📅 Sequencer — R3 follow-ups." |
| replier | "💬 Replier — R3 reply classification." |
| signal | "🚨 Signal — R4 Twitter watch." |
| creator_matcher | "🎬 Creator Matcher — R5. 10-creator roster embeddings ready (TUC 2.2)." |
| analyst | "📈 Analyst — R6 weekly retro." |

All 12 `Reply_*` nodes → fan out in PARALLEL to **BOTH** Node 11 AND Node 12 (playbook §1 parallel pattern).

---

### Action layer

#### Node 11 — `Send_TelegramReply` (GREEN)
- **Type:** `n8n-nodes-base.telegram`, typeVersion `1.2`
- **Operation:** sendMessage
- **Credential:** `T8XHKGUOBWGEgp01`
- **chatId:** `={{ $json.chat_id }}`
- **text:** `={{ $json.reply_text }}`
- **parse_mode:** Markdown
- **reply_markup:** `={{ $json.reply_markup || undefined }}`
- **retryOnFail:** true, maxTries 3, wait 3000ms

#### Node 12 — `Log_MongoConversation` (GREY, HTTP fire-and-forget)
- **URL:** `https://n8n.linkright.in/webhook/miraya-sub-mongo-raw-insert`
- **Body:** Full conversation doc per Section C schema
- **Options:** `timeout: 5000`, NO retry
- **continueOnFail:** true (Mongo blip never blocks reply)

#### Node 13 — `Respond_Unauthorized`
- Telegram sendMessage: `"⛔ Aurora is private to Miraya founders. Aapka chat_id log ho gaya."`
- Also fans out to Node 12 with `employee_tag = 'unauthorized'`

**Total nodes: 28**

---

## Section C — Data schema (MongoDB)

### Collection: `aurora_conversations`

| Field | Type | Notes |
|-------|------|-------|
| `_id` | ObjectId | auto |
| `captured_at` | ISO string | injected by sub |
| `source` | string | `MIRAYA-AURORA-R0-TelegramRouter` |
| `raw_update_id` | int | Telegram update_id — idempotency key |
| `chat_id` | string | always string (avoid int truncation) |
| `user_id` | string | sender |
| `user_name` | string | Telegram username |
| `kind` | enum | command/callback/natural/unauthorized |
| `inbound_text` | string | raw user input |
| `employee_tag` | enum | one of 12 + aurora_self + unauthorized |
| `intent` | string | from router (null for cmd/callback) |
| `confidence` | number | router confidence |
| `router_vendor` | string | cerebras/gemini/grok |
| `router_model` | string | model used |
| `reply_text` | string | Aurora's reply |
| `ts_iso` | ISO | normalize timestamp |

**Indexes (run once):**
```js
db.aurora_conversations.createIndex({ raw_update_id: 1 }, { unique: true })
db.aurora_conversations.createIndex({ user_id: 1, captured_at: -1 })
db.aurora_conversations.createIndex({ employee_tag: 1, captured_at: -1 })
```

### Collection (OPTIONAL): `aurora_routing_decisions`
See Open Decision 5 — separate routing-quality data for future smaller-model training.

---

## Section D — 5 Decisions (LOCKED 2026-05-19)

| # | Decision | Locked answer |
|---|----------|---------------|
| D1 | Trigger | **Telegram Trigger node (native)** |
| D2 | Router LLM | **Cerebras llama3.1-8b** via LLM Pool sub |
| D3 | Employee handlers | **12 inline Set nodes** in one workflow |
| D4 | Unauthorized users | **Hard-block + Mongo log** |
| D5 | Memory | **Stateless in R0** (defer mem0 to R1+) |

---

## Section D-orig — 5 Decisions (proposal text kept for context)

### D1 — Trigger: Telegram Trigger node OR custom Webhook?
**Recommendation:** **Telegram Trigger node** (auto webhook reg, token in cred, cleaner shape).
**Risk:** TUC1.2c already on same cred — both fire on callback_query. Mitigation: prefix filters.

### D2 — Router LLM: Cerebras llama-3.3-70b OR llama3.1-8b OR local Ollama qwen2.5?
**Recommendation:** **Cerebras llama3.1-8b** (proven working). 70b needs probe first. Qwen2.5 local = 5-15s on ARM, fails 3s R0 SLA.

### D3 — Employee handlers: 12 inline Set nodes OR 12 sub-workflows?
**Recommendation:** **12 inline Set nodes** in R0 (R0 = 5-line skeletons). Refactor to sub-workflows in R1 when handlers grow.

### D4 — Unauthorized users: hard-block OR forward-to-Satvik-DM?
**Recommendation:** **Hard-block + Mongo log** in R0. Add DM forward in R1 if real strangers appear.

### D5 — Memory: load last N messages on every routing call OR stateless?
**Recommendation:** **Stateless in R0** (Telegram reply-to threading covers basic context). mem0 deferred to R0.F0.2.

---

## Section E — Manual UI checklist (BEFORE building)

- [ ] **E1.** Test cred `T8XHKGUOBWGEgp01` returns @miraya_aurora_bot info (not 401)
- [ ] **E2.** BotFather `/setcommands` registered: brief, queue, draft, status, help
- [ ] **E3.** Founder chat IDs collected (Satvik, Sanika, Aman send `/start`, capture chat.id)
- [ ] **E4.** Confirm TUC1.2c callback prefixes (`SEND:`, `EDIT:`, `REJECT:`) don't collide with Aurora's (`AURORA:*`)
- [ ] **E5.** `MIRAYA-SUB-llm-call-pool` active + returns 200 on test:
  ```bash
  curl -sX POST https://n8n.linkright.in/webhook/miraya-sub-llm-call-pool \
    -H 'Content-Type: application/json' \
    -d '{"system_prompt":"Return {\"ok\":true}","user_input":{"x":1},"expected_keys":["ok"],"vendor_override":"cerebras","model_override":"llama3.1-8b"}'
  ```
- [ ] **E6.** `MIRAYA-CONFIG-LLM-Pool` has Cerebras keys populated
- [ ] **E7.** `MIRAYA-SUB-mongo-raw-insert` active + writes to 127.0.0.1:27017
- [ ] **E8.** Create `aurora_conversations` indexes (Section C)
- [ ] **E9.** Folder `Miraya / Aurora` exists in n8n
- [ ] **E10.** n8n self-reach confirmed (curl localhost webhook from VM)

---

## Section F — Risk list

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|------------|--------|------------|
| F1 | Bot token leak in execution data | LOW | HIGH | Token in cred layer; don't print Send_TelegramReply output |
| F2 | Aurora vs TUC1.2c callback_query collision | HIGH | MED | Distinct prefixes; each filters foreign |
| F3 | Cerebras rate-limited mid-conv | MED | MED | Pool handles 429+key rotation; fallback to aurora_self |
| F4 | Mongo down blocks reply | LOW | LOW | continueOnFail + parallel branch |
| F5 | Bot token rotation | LOW | HIGH | Single cred ID = single update point |
| F6 | Router hallucinates non-enum tag | MED | LOW | Switch -1 → output 0 fallback |
| F7 | Telegram supergroup chat_id sign | LOW | LOW | R0 = DMs only |
| F8 | Pool retry × Aurora retry = >8s | MED | MED | maxTries=2 only at Aurora level |
| F9 | HTTPS for Telegram webhook | n/a | n/a | Cloudflare already |
| F10 | Webhook registration failure | LOW | HIGH | Telegram Trigger handles internally; if custom Webhook chosen, MUST add webhookId UUID (playbook §1.1) |
| F11 | Telegram retries same update_id | LOW | LOW | unique index on raw_update_id |
| F12 | callback_data >64 bytes | LOW | MED | R0 no inline buttons; R1+ pack short IDs |

---

## Section G — Build plan (after decisions locked)

1. Run Section E checklist. Block on red.
2. Create `aurora_conversations` indexes (E8).
3. Author `autoflow_core/scripts/sprint_aurora_r0.py` (mirror `sprint_pbo1_workflows.py` pattern).
4. Lint via `workflow_linter.py`.
5. Deploy via `deploy_benchmark_v9.py`.
6. Activate.
7. Smoke test: `/help`, `/brief`, then natural-language `"Kitne leads aaye?"` from each founder TG.
8. Log learnings to `n8n_workflow_playbook.md` §6.

---

## Critical Files for Implementation

- `autoflow_core/playbooks/n8n_workflow_playbook.md`
- `clients/Miraya_Media_House/deployed_workflows/MIRAYA-SUB-telegram-approval.json`
- `clients/Miraya_Media_House/deployed_workflows/MIRAYA-SUB-llm-call-pool.json`
- `clients/Miraya_Media_House/deployed_workflows/MIRAYA-SUB-mongo-raw-insert.json`
- `autoflow_core/scripts/sprint_pbo1_workflows.py`
