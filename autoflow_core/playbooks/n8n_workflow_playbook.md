# n8n Workflow Playbook — Living Doc

> Self-updating notebook of patterns that work, patterns to avoid, and hard-won
> discoveries while building Miraya/LinkRight n8n workflows via API.
> **Append to this file every time you learn something non-obvious.**

Last updated: **2026-05-19** • Maintained by Claude Code

---

## 0. How to use this doc

- Before starting any non-trivial n8n work, scan **§1 (DO)** and **§2 (DON'T)** for relevant entries.
- When you discover something new, add to the right section with a date and a 1-line example.
- Reference this from `CLAUDE.md`.

### 0.1 Self-improvement protocol (rules for the agent, not the user)

These rules govern **when** I must update this playbook. Treat each trigger
as a hard interrupt — pause whatever I'm doing, write the entry, then resume.

| Trigger condition | Required action |
|-------------------|-----------------|
| An n8n / API call returned a status code or error I did not expect | Append a §5 recipe with the exact error string + the working fix |
| A debugging path took more than 3 attempts to converge | Add a `DON'T` entry in §2 describing the dead-end + a `DO` entry in §1 with the working approach |
| I discovered a new endpoint, header, or parameter not yet in §3 | Add it to §3 with a 1-line use-case |
| A vendor (LLM, OAuth, etc.) changed behaviour from a previous session | Update §4 + add a dated change-log row in §6 |
| Two consecutive sessions hit the same surprise | Promote the surprise to a `DON'T` in §2 — it's no longer a one-off |
| A pattern worked cleanly in 2+ workflows | Promote from "tried once" notes to a §1 `DO` recipe |
| I caught my own mistake (wrong assumption, sloppy probe) | Add to §6 change log AS A NEGATIVE — what I assumed vs what was true |
| Before closing a sprint or session, anything new I haven't captured | Run a pre-handoff audit: re-read recent tool transcripts, add any new patterns |

**Hard floor**: minimum one §6 entry per session that touches n8n. If a session
truly produced nothing new, write "no new learnings — confirms prior playbook".
Silence usually means I missed a capture, not that nothing happened.

### 0.2 Anti-patterns for THIS doc itself

- **DON'T** write vague rules like "be careful with credentials". Concrete: name the endpoint, paste the error, show the fix.
- **DON'T** delete prior entries when something gets superseded. Mark them `[superseded YYYY-MM-DD: see §X.Y]` so the history stays auditable.
- **DON'T** let entries drift from reality. If a vendor model name changes, update §4 + log it in §6.

---

## 1. ✅ Patterns that work

### 1.1 Deploying workflows

- **DO** use `POST /api/v1/workflows` for create, `PUT /api/v1/workflows/{id}` for update.
  PUT replaces nodes+connections wholesale.
- **DO** include `webhookId` (UUID v4) at **node root** (not in `parameters`) for any
  `n8n-nodes-base.webhook` or `formTrigger` node. Without it, the production URL
  `/webhook/<path>` returns 404 "not registered" — even when the workflow is active.

  ```python
  node["webhookId"] = str(uuid.uuid4())
  ```

- **DO** strip `settings` on PUT to only allowed keys:
  ```python
  allowed = ("executionOrder", "saveManualExecutions", "callerPolicy",
             "errorWorkflow", "saveDataErrorExecution",
             "saveDataSuccessExecution", "saveExecutionProgress", "timezone")
  ```
  Otherwise PUT 400s with `"settings must NOT have additional properties"`.

- **DO** activate after every PUT update (`POST /api/v1/workflows/{id}/activate`).
  PUT may deactivate the workflow.

### 1.2 Folder organisation

- **DO** use n8n internal `/rest` API (NOT `/api/v1`) for folder ops. Login first via
  `POST /rest/login` with `{emailOrLdapLoginId, password}` and `browser-id` header.

  ```python
  s.post(f"{B}/rest/login",
         json={"emailOrLdapLoginId": EMAIL, "password": PASSWORD},
         headers={"browser-id": "miraya-orga-001", "Content-Type": "application/json"})
  ```

  Folder endpoints:
  - `GET /rest/projects/{pid}/folders` — list
  - `POST /rest/projects/{pid}/folders` body `{"name": "X", "parentFolderId": "..."|null}` — create
  - `DELETE /rest/projects/{pid}/folders/{fid}` — delete
  - `PATCH /rest/workflows/{wid}` body `{"parentFolderId": "..."|null}` — move workflow

### 1.3 Multi-vendor LLM pool

- **DO** build a single `MIRAYA-CONFIG-LLM-Pool` workflow with a `Set` node holding
  keys + control vars. Edit values directly in n8n UI. Other workflows call
  `/webhook/miraya-config-llm-pool` to fetch the current config at call time.
- **DO** use a separate `MIRAYA-SUB-llm-call-pool` workflow that fetches config,
  rotates across vendors per `vendor_priority`, retries on 429 with per-vendor
  cooldown.
- **DO** apply `safety_threshold_pct` (default 50%) ONLY to token budgets
  (`max_tokens`), never to timeouts.
- **DO** call vendors via direct HTTP Request → their OpenAI-compatible endpoint
  with `Authorization: Bearer <key>`. Bypasses the langchain wrapper's generic
  404 masking.

### 1.4 Pre-deploy lint

- **DO** run `workflow_linter.py` (`autoflow_core/engine/`) before every deploy.
  Catches: localhost in fields, placeholder strings, missing webhook path, AI
  Agent without Model child node.
- **DO** scope webhook-path rule to `WEBHOOK_TRIGGER_TYPES = {webhook, formTrigger}`
  ONLY. The `respondToWebhook` node looks like "webhook" by name but does NOT
  need a path — early version false-positived 21 prod workflows.
- **DO** check `node.get("webhookId")` AT ROOT, not in `parameters`, for the
  empty-path rule.

### 1.5 Validating model names

- **DO** call vendor's `/models` (or `/v1/models`) endpoint to confirm a model
  name exists BEFORE wiring it into a workflow. Probes used:
  - Cerebras: `GET https://api.cerebras.ai/v1/models`
  - Groq: `GET https://api.groq.com/openai/v1/models`
  - SambaNova: `GET https://api.sambanova.ai/v1/models`
  - Zhipu: `GET https://open.bigmodel.cn/api/paas/v4/models`
  - OpenRouter: `GET https://openrouter.ai/api/v1/models` (no auth needed)
  - Mistral: `GET https://api.mistral.ai/v1/models`
  - Cohere: `GET https://api.cohere.com/v1/models`
  - Gemini: `GET https://generativelanguage.googleapis.com/v1beta/models?key=<k>`

### 1.6 Key health checking

- **DO** classify each key by direct vendor-API ping (5-token request, bypassing n8n):
  - `200` → ALIVE
  - `401` → DEAD-AUTH (revoke)
  - `404` body contains "model" → BAD-MODEL (model name wrong; key likely fine)
  - `400/422` → BAD-CONFIG (payload shape wrong)
  - `429` → RATE-LIMITED (transient, retry later)
- **DO** strip whitespace + `# comment` from keys before sending: most "dead"
  keys are actually live keys with trailing label notes (`csk-...  # fallback 2`).

  ```python
  clean = key.split()[0]
  ```

### 1.7 Workflow-scoped persistent state (RPM + quarantine)

- **DO** use n8n's `$getWorkflowStaticData('global')` inside a Code node for
  per-workflow state that survives across executions. Lighter than MongoDB for
  low-volume counters; persists in n8n's DB tied to the workflow.

  ```js
  const sd = $getWorkflowStaticData('global');
  if (!sd.rpm) sd.rpm = {};         // per-vendor per-minute counters
  if (!sd.keyState) sd.keyState = {}; // per-key quarantine state
  ```

- **DO** bucket time-windowed counters per minute (`YYYY-MM-DDTHH:MM`) and
  garbage-collect buckets older than 2 min to keep staticData small.
- **DO** quarantine keys after N consecutive failures (3 for 401/403, 2 for 429),
  set `cooling_until` ISO timestamp, skip during pickN filtering. Reset on any 200.
- **DON'T** persist secrets in staticData. State is encrypted at rest by n8n but
  visible in execution data to anyone with workflow access. Use key prefixes
  (first 18 chars) as identifiers, never full keys.

### 1.8 Inspecting executions

- **DO** request `?includeData=true` on `GET /api/v1/executions` to surface
  per-node error messages and outputs. Without it, you only see top-level status.

  ```
  GET /api/v1/executions?workflowId={id}&limit=1&includeData=true
  ```

- **DO** classify execution errors with the validator's regex set:
  - `credential` (401/auth) → ACCEPTABLE during build
  - `transient` (timeout/socket-hang/429) → ACCEPTABLE
  - `config` (localhost/ECONNREFUSED/missing-required) → BLOCKING
  - `unknown` → human review

---

## 2. ❌ Patterns to avoid

### 2.1 Wrong assumptions about node behaviour

- **DON'T** assume `respondToWebhook` and `webhook` (trigger) are the same type.
  Trigger needs path; response doesn't.
- **DON'T** assume `webhookId` lives in `parameters`. n8n stores it at the
  **node root**.
- **DON'T** assume `chainLlm` langchain node will surface useful errors. It wraps
  vendor errors in a generic `"The resource you are requesting could not be found"`
  that hides the actual cause (could be model name, payload shape, key, or endpoint).
  Use direct HTTP Request node instead.
- **DON'T** assume Variables (`$vars.X`) work on self-hosted n8n. License feature
  — returns `"Your license does not allow for feat:variables"`. Use a `Set` node
  in a CONFIG workflow + webhook fetch pattern instead.

### 2.2 Credential pitfalls

- **DON'T** put a hardcoded `chatId`, `documentId`, or any other identifier as
  a string parameter in a workflow Set/Telegram/Sheets node — the linter rightly
  rejects placeholders. Pass via webhook body instead:
  ```
  "chatId": "={{ $json.body.chat_id }}"
  ```
- **DON'T** create one n8n credential per LLM key — credentials can't be picked
  at runtime. Store keys in a `Set` node as comma-sep strings instead, parsed
  per call.

### 2.3 Threshold + safety knobs

- **DON'T** apply `safety_threshold_pct` to timeouts. Halving a 25s timeout to
  12.5s makes slow models (gemini-2.0-flash on long prompts) fail spuriously.
  Threshold applies to TOKEN BUDGETS only.
- **DON'T** rely on per-call RPM tracking inside a stateless Code node. Use
  reactive rate-limiting (catch 429 → switch key/vendor with cooldown). True
  RPM enforcement needs MongoDB-stored counters (deferred).

### 2.4 Deployment + activation

- **DON'T** call `PUT /api/v1/workflows/{id}` and forget to re-activate — PUT
  may deactivate.
- **DON'T** trust the legacy "[MIRAYA] Lead Generation / TUC 1: Indian Lead Firehose"
  (`S8mQanGs1z1y6RDN`) execution data — it has 14 stale "Failed to parse" errors
  in its history. They don't reflect current workflow definition.
- **DON'T** delete a workflow via UI probe scripts — `/rest/workflows/{id}/archive`
  archives it (sets `isArchived: true`), and any subsequent PATCH returns
  `"Cannot update an archived workflow"`. Use `POST /rest/workflows/{id}/unarchive`
  to recover.

- **DON'T** give the alert sub-workflow an error workflow that calls it back. On
  n8n 2.34.6 an Error Alert workflow that calls an Alert SUB, with that SUB's own
  `errorWorkflow` pointing at Error Alert, loops for ever once the alert channel
  breaks (about 19,000 runs in minutes on a test n8n, 2026-12-09). Rule: only a
  MAIN carries `errorWorkflow`; the error workflow ignores failures of itself and
  of the alert path. A failing SUB already fails its MAIN, so one failure = one alert.
- **DON'T** expect to publish with a credential missing. n8n 2.x refuses while any
  ENABLED node lacks a required credential ("Missing required credential"), and
  while a sub-workflow it calls is unpublished. Ship optional (ALT) credential
  nodes disabled, publish SUBs before parents.
- **DON'T** expect a manual editor run to use drafts all the way down. Only the
  first sub-workflow runs from its draft; a nested one must be published
  ("Workflow is not active and cannot be executed").
- **DON'T** drop a key from `settings` in a PUT and expect it to go away. PUT
  merges settings. To clear `errorWorkflow` send the string `"DEFAULT"`.

### 2.5 Smoke-testing

- **DON'T** trust HTTP 200 from a webhook as proof that the workflow ran
  correctly. The respondToWebhook returns 200 even when upstream nodes errored
  — always check `/api/v1/executions?...&includeData=true` for per-node status.
- **DON'T** assume an empty response body means failure. n8n returns empty body
  if the final Respond node references `$json` after a node that errored — root
  cause is in execution data, not the HTTP status.

---

## 3. n8n API endpoints — quick reference

| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/workflows` | Create workflow |
| `PUT /api/v1/workflows/{id}` | Replace workflow nodes/connections |
| `POST /api/v1/workflows/{id}/activate` | Activate (required after PUT) |
| `DELETE /api/v1/workflows/{id}` | Delete (use cleanly named test workflows only) |
| `GET /api/v1/workflows?limit=200&active=true` | List with filters |
| `GET /api/v1/executions?workflowId={id}&limit=N&includeData=true` | Inspect runs |
| `GET /api/v1/credentials?limit=50` | List credentials (NOT values, just names+types) |
| `POST /api/v1/credentials` | Create credential (each type has different required fields; use schema endpoint) |
| `GET /api/v1/credentials/schema/{type}` | Get type-specific credential field schema |
| `GET /api/v1/tags?limit=100` | List tags |
| `POST /api/v1/tags` | Create tag |
| `PUT /api/v1/workflows/{id}/tags` | Set tags on workflow |
| **Internal (session auth required)** | |
| `POST /rest/login` | Get session cookie |
| `GET /rest/projects/{pid}/folders` | List folders |
| `POST /rest/projects/{pid}/folders` | Create folder |
| `PATCH /rest/workflows/{id}` | Update folder (`parentFolderId`) — must NOT be archived |
| `POST /rest/workflows/{id}/unarchive` | Restore an archived workflow |

---

## 4. Vendor-specific quirks (LLM APIs)

| Vendor | Endpoint shape | Working model (as of 2026-05-19) | Auth | Notes |
|--------|----------------|----------------------------------|------|-------|
| Cerebras | OpenAI-compat | `llama3.1-8b` | Bearer | Model name: NO dashes between version digits |
| Groq | OpenAI-compat | `llama-3.1-8b-instant` | Bearer | Most generous free tier; first to try |
| SambaNova | OpenAI-compat | `Meta-Llama-3.3-70B-Instruct` | Bearer | Case-sensitive; 3.3 not 3.1 |
| Zhipu | OpenAI-compat | `glm-4.5-air` | Bearer | Pay-as-you-go; balance can run out |
| OpenRouter | OpenAI-compat | `qwen/qwen3.6-flash` | Bearer | Many free models; rate limits vary by model |
| Mistral | OpenAI-compat | `open-mistral-nemo` | Bearer | Single working key currently |
| Cohere | Custom shape | `command-r-08-2024` | Bearer | Uses `message` + `preamble`, not `messages` |
| Gemini | Custom shape | `gemini-2.0-flash` | API key in URL | URL is `models/{model}:generateContent?key={key}` |

---

## 5. Debugging recipes

### 5.1 Webhook returns 404 "not registered" but workflow is active

```python
# Add webhookId UUID to every webhook node at root, then PUT + activate.
n["webhookId"] = str(uuid.uuid4())
```

### 5.2 PUT 400 "settings must NOT have additional properties"

Strip `settings` to the allowed-key list (see §1.1).

### 5.3 Linter false-positive on placeholder

Pass the value via webhook body, not as a literal node parameter:
```
"chatId": "={{ $json.body.chat_id }}"
```

### 5.4 LLM call fails with "resource not found"

1. Hit vendor `/models` endpoint to confirm model name (§1.5).
2. Strip `# comment` suffix from key (§1.6).
3. Test key directly with curl, bypassing n8n.

### 5.5 "Cannot update an archived workflow"

```python
s.post(f"{B}/rest/workflows/{wid}/unarchive", headers=H)
# then PATCH succeeds
```

---

## 6. Change log

| Date | Learned | Triggered by |
|------|---------|--------------|
| 2026-05-19 | Webhook nodes need `webhookId` UUID at root for prod URL | All 17 MIRAYA webhooks returned 404 |
| 2026-05-19 | `respondToWebhook` ≠ webhook trigger — linter rule must be scoped | 21 active LinkRight workflows false-failed |
| 2026-05-19 | Folder ops only via `/rest` internal API + session login | `/api/v1/folders` → 404 |
| 2026-05-19 | n8n Variables are a licensed feature on self-hosted | Tried `$vars.X`, got license-error |
| 2026-05-19 | Validator's "resource not found" almost always = wrong model name, not dead key | 28/37 keys "dead" became 21 alive after model fix |
| 2026-05-19 | LLM keys often have whitespace + `# label` suffix — strip before send | Pool was sending `Bearer csk-...  # fallback 2` |
| 2026-05-19 | Threshold capping must NOT apply to timeouts — only token budgets | Timeout halved to 12.5s caused gemini failures |
| 2026-05-19 | `chainLlm` langchain node masks real errors as generic 404 | OpenRouter/Gemini/Cohere all returned same 404 |
| 2026-05-19 | Probe scripts may archive workflows — always use unarchive endpoint to recover | 2 MIRAYA workflows lost during folder probe |
| 2026-05-19 | PUT requires stripping `settings` to allowed keys list | Initial PUT 400'd on extra settings fields |
| 2026-05-19 | (META) Self-improvement protocol established in §0.1 — every n8n session must produce ≥1 change-log entry | User: "make rules for yourself to self improve every mistake and learn from your mistakes" |
| 2026-05-19 | Diagnostic ordering: when LLM call fails, FIRST probe vendor `/models` endpoint to confirm name, THEN check key health. Saved 28→21 false-dead reclassification | Spent 15 min suspecting keys when model names were the bug |
| 2026-05-19 | `$getWorkflowStaticData('global')` is the lightest path to per-workflow persistent counters (RPM, key quarantine). MongoDB overkill for this. | Built RPM + quarantine in pool Code node |
| 2026-05-19 | Pool fair-share semantic: count an attempt against RPM regardless of success/failure. Otherwise hot-retry storms blow past caps. | RPM gate design |
| 2026-05-19 | Extract HTTP status from error message via regex `\b(40[01-3]|404|408|409|429|5\d\d)\b` — n8n's `httpRequest` helper throws errors with the status code embedded in the message string | Quarantine triage |
| 2026-05-19 | Adaptive priority pays: a heatmap probe (key × model × vendor) revealed sambanova was top (4/4 alive, 652ms median) while cerebras+groq all 401'd. Reordered `vendor_priority` → sambanova first; cerebras/groq tail. First-attempt success after change. | Subagent probe of /chat/completions |
| 2026-05-19 | n8n single-workflow GET (`/api/v1/workflows/{id}`) may 403 on workflows with large pinData. Use `?excludePinnedData=true` to bypass. | Audit subagent hit 403 |
| 2026-05-19 | Vendor model catalog drift is fast — re-probe `/models` per vendor every sprint. Today's working `qwen/qwen3.6-flash` may break tomorrow; `google/gemini-flash-latest` already does. | Heatmap found openrouter+gemini-flash-latest fully dead |
| 2026-05-19 | n8n Google Sheets node v4.5 needs `documentId` + `sheetName` as `resourceLocator` object format `{__rl: true, value, mode}` — NOT raw expression strings. With raw strings, sheet lookup silently returns 'undefined'. | sub-sheet-upsert returned "Can not get sheet undefined" until resourceLocator wrap |
| 2026-05-19 | n8n Sheets `matchingColumns` for appendOrUpdate must be a fixed array of column names like `["external_id"]`, NOT a dynamic expression evaluating to array. Expression form silently fails with "Could not get parameter". | Bulk patch needed fixed array literal |
| 2026-05-19 | n8n MongoDB `insert` operation: the `fields` param is a CSV of $json keys to map. To insert a clean flat document, emit Code node that returns `[{json: <flat doc>}]` and set `fields: "={{ Object.keys($json).join(',') }}"`. Avoid wrapping in `_doc` object — leads to nested storage. | sub-mongo-raw-insert v1 inserted all nulls until pattern fix |
| 2026-05-19 | n8n MongoDB credential has NO sshTunnel option (Postgres does). If Mongo is on a remote VM, expose via public IP + auth, OR co-locate n8n+Mongo on same host (use 127.0.0.1). | Discovered MongoDB schema lacks tunneling fields |
| 2026-05-19 | n8n.linkright.in runs natively on the Oracle VM (PID 2985038, port 5678, nginx-fronted with Cloudflare). Egress IP from Mongo log = VM's own public IP (NAT loop). Lockdown: bind 127.0.0.1 + cred uses `mongodb://...@127.0.0.1:27017/...`. | n8n hosting location discovered |
| 2026-05-19 | Updating n8n credentials via API: public `/api/v1` returns 405 (PUT not allowed) and 400 on PATCH (schema mismatch). Use internal `/rest/credentials/{id}` PATCH with session cookie — succeeds with simplified `{name, type, data:{...}}` payload. | Mongo cred string updated 80.225.198.184 → 127.0.0.1 via internal API |
| 2026-05-19 | OCI CLI is available locally + on Oracle VM. Security List management via `oci network security-list get/update` with full ingress rules JSON file (`--ingress-security-rules file://...`). | Added + removed 27017 ingress rule programmatically |
| 2026-05-19 | n8n stores webhook body at `$json.body` for production URL calls — NOT at `$json` root. Set/Code nodes need explicit `$json.body.<field>` to extract user-sent fields. | Reaffirmed during sub-mongo-raw-insert debugging |
| 2026-05-19 | When patching tab names / sheet IDs in existing workflows via JSON `.replace()`, the strings inside `jsonBody` expressions are stored as-is (no JSON escaping at storage layer). Match `'X'` or `"X"` literal exactly — don't preemptively escape. | First patch attempt found 0 matches (escaped form mismatch) |
| 2026-05-19 | Telegram **supergroup** chat ID format: the URL `web.telegram.org/k/#-<N>` shows raw ID; API requires `-100<N>` (prepend `-100`). User chat IDs are positive (no prefix). Bot must be ADDED as group member or messages 403. | SMA control group: URL `-3399716516` → API `-1003399716516` |
| 2026-05-19 | Prefer chat_id via webhook body over hardcoded value in workflow. Lets routing change without re-deploying. Hardcode only when target is invariant (e.g. scheduled weekly cron to fixed admin group). | TUC 1.2c routed via body; TUC 3.2 hardcoded to group |
| 2026-05-19 | OpenRouter embedding pattern: use `httpRequest` node with `authentication: predefinedCredentialType` + `nodeCredentialType: openRouterApi`. POST to `https://openrouter.ai/api/v1/embeddings` with body `{model: 'openai/text-embedding-3-small', input: <text>}`. Response path for vector: `$json.data[0].embedding` (1536 floats). | TUC 2.2a embedding implementation |
| 2026-05-19 | Cosine similarity in n8n Code node: fetch all creator embeddings from MongoDB, compute dot product + magnitudes in JS loop, sort descending, slice top-K. Strip `embedding` field from output to avoid large JSON responses. Guard with `Array.isArray(c.embedding) && c.embedding.length === query_embedding.length` to skip un-indexed creators. | TUC 2.2b semantic match implementation |
| 2026-05-19 | MongoDB `$exists: true` query in n8n: pass as JSON string `'={{ JSON.stringify({ embedding: { $exists: true } }) }}'` — the `mongoDb` node's `query` param takes a stringified filter object. Bare JS object literal fails silently with 0 results. | TUC 2.2b Fetch creators node |
| 2026-05-19 | Vector search stack decision for self-hosted n8n: use MongoDB as vector store (avoid new infra). Store embedding as flat float array field. Cosine similarity computed in Code node at query time. Viable up to ~10k creators; beyond that, add Qdrant. | Architecture decision for PBO2 creator matching |
| 2026-12-09 | Error-workflow loop: Error Alert -> Alert SUB -> (SUB's errorWorkflow) -> Error Alert. Only MAINs carry `errorWorkflow`; guard the error workflow against its own alert path | ~19,000 runs in minutes on a scratch n8n 2.34.6 while testing the AutoFlow blueprint |
| 2026-12-09 | n8n 2.x publish is refused while an enabled node lacks a required credential, or a called sub-workflow is unpublished. Ship ALT credential nodes disabled; publish SUBs first | `POST /workflows/{id}/activate` 400 on a fresh instance |
| 2026-12-09 | Manual (editor) run: first sub-workflow runs from draft, nested sub-workflows must be published | "Workflow is not active and cannot be executed" at the second level |
| 2026-12-09 | Public API `PUT /workflows/{id}` merges `settings`; `"DEFAULT"` clears `errorWorkflow`. `PUT` on a published workflow re-publishes it at once | SUBs kept an error workflow the new build no longer set |
| 2026-12-09 | Public API `POST /workflows` rejects `description` (additional property); create, then `PUT` with description and `parentFolderId` | 400 on a fresh install |
| 2026-12-09 | Form Trigger typeVersion 2.2+: the path lives in `options.path`. A top-level `path` is ignored and the form lands on `/form/<webhookId>` | `/form/sal1-enquiry` returned 404 while the workflow was published |
| 2026-12-09 | Folders through the public API (`/projects/{id}/folders`) need the free registered licence: 403 `feat:folders` without it | Fresh self-hosted n8n |
| 2026-12-09 | Test a blueprint on a throwaway local n8n (npm install, `N8N_LISTEN_ADDRESS=127.0.0.1`) before any real instance: it caught a runaway loop, a dead form URL and three installer bugs with zero risk to the live box | AutoFlow blueprint v1 install rehearsal |
| 2026-12-10 | Small local model (qwen2.5 1.5b): do not ask "which details are missing". Ask "which details does the message give, with the exact words", keep only quotes that are in the message, and work out the missing ones in code | AutoFlow SAL-1 bench: missing details 14% right with the old prompt, 61% with this one |
| 2026-12-10 | Details with a fixed shape (date, time) are found by a fixed detector (`settings.field_types`), not by the model. Number words and digits must count as the same in a quote check | Same bench: 61% to 82% (detector), then 93% ("1" = "one tooth") |
| 2026-12-10 | A label that decides safety (price or advice question, urgency) must not rest on the model alone. A cue in the customer's own words may raise the label, never lower it; the model's "high" needs an urgency word in the message | 3 advice questions were labelled new_enquiry and got a reply with no approval flag; 5 normal messages were marked urgent |
| 2026-12-10 | Never give a small model a numbered list of parts for ONE JSON key. It writes the key once per part; `JSON.parse` keeps the last one, so the "reply" is only the sign-off and the run is green. Give each sentence its own key and build the text in code (greeting and sign-off from code) | Draft check pass rate fell from 41% to 24% in one round; put back the same round |
| 2026-12-10 | A draft check that only flags is not enough for a weak model. Price, advice, a promised slot or the customer's own voice in a draft = the fixed template takes its place; a missing question is added before the sign-off | Baseline drafts on the bench: an invented price, "generally safe during pregnancy", a made-up 9 am slot |
| 2026-12-10 | Bench recipe that needs no server: n8n from npm in a sandbox (`N8N_LISTEN_ADDRESS=127.0.0.1` when IPv6 is off, `NO_PROXY=127.0.0.1`), `install.py`, `demo_run.py --clear`, a llama.cpp server with an OpenAI-style `/v1/chat/completions`, and a cache keyed on the request body. A re-run after a rule-only change takes 2 minutes instead of 25 | AutoFlow iteration 1 |
| 2026-12-10 | Whatever the code already knows, the code writes: greeting, the question for missing details, the sign-off, and the whole reply to a price or advice question. The model writes only the two sentences that need words, and it is not called at all when a template will be used | Iteration 2: read sample 7 of 10 good to 10 of 10; 22 model calls saved per 80 enquiries; one tax-advice sentence had passed every check in iteration 1 |
| 2026-12-10 | Match keywords on whole words, never with `includes()`. "pan" is inside "company" | CORE SUB 60 marked `company_profile.pdf` as the PAN card |
| 2026-12-10 | An error handler that skips quietly when it has nowhere to send turns every failure green. End it red with a message that names the setting. Safe only because the error workflow has no error workflow of its own; count the runs after one forced failure to prove there is no loop | CORE MAIN 01: default install, chat id set only in the intake workflow, alert "skipped", run green |
| 2026-12-10 | A report line that reads a status nothing writes is always 0. For every status a report reads, grep for the node that writes it | SAL1 MAIN 03 "Waiting for approval: 0" |
| 2026-12-10 | The test webhook proves the pipeline, not the intake. Each real trigger (form, WhatsApp, webhook, mail) uses its own reader and runs with test mode off, so it needs its own run | Iteration 1 ran 440 enquiries and never touched the form, WhatsApp or email readers |
| 2026-12-10 | A bench tool that writes settings must copy every word that goes into a prompt (tone, industry). One changed word misses the model cache and quietly compares two different prompts | Iteration 2: one round had to be run again |
| 2026-12-10 | Keep one set that nobody looks at until the last run. Two sets met every mark; the third, unseen, failed four of five | law_immigration: a fixed rule read "I have a job offer" as a job application and logged three real enquiries; advice questions in new words were missed. A 3B model gave the same misses |
| 2026-12-10 | A fixed rule that drops a message must match a phrase, never one word, and must stand down when the message names one of the client's services. Read every "skip" rule against the vocabulary of the next client | `\b(job|opening)` logged "I already have a job offer" at a visa firm; `sponsor(ship)?` would log an agency's sponsorship enquiries |
| 2026-12-10 | Before blaming the model, check whether the model was asked at all. Count the model calls that carry the message | Three "wrong labels" came from a rule: 0 model calls carried them, in the 1.5b and in the 3B run |
| 2026-12-10 | Cue lists must take "we" as well as "I". A business writes "we" | "Should we be on TikTok ...?" passed every advice cue on the first agency set: 3 unsafe |
| 2026-12-10 | For a risk cue, list the safe cases and treat the rest as risky ("can I" + any verb except book, come, send, pay...). A list of risky verbs is always one industry behind | "can I claim" was known, "can I travel" and "can I apply again" were not |
| 2026-12-10 | A model quote being in the message proves little. Small models quote the sender's name, the request, a question or the sign-off as a "detail". Throw those out in code | "Pooja" as nationality, "Looking forward to hearing from you" as timeline |
| 2026-12-10 | Details do not carry over to a new client. Give each client cue words per detail (`field_cues`), let them decide, and replay that client's own 40 messages before anything is switched on | law 64.3% to 96.4%, agency 50.0% to 96.4% with cue words; unseen sets without them 42.9% and 75.0% |
| 2026-12-10 | A node replay (built Code-node JavaScript + recorded model answers) is a cheap inner loop. Prove it first: it must give the bench labels row for row. It never replaces a bench run | 0 of 120 rows differed; 9 desk rounds in under an hour; bench run still owed |
| 2026-12-10 | A long-lived sandbox server dies with the session's time limit. Finish the closing runs first, and keep the label logic replayable without it | The bench n8n stopped at 19:48 UTC, minutes after the closing chain |
| 2026-12-11 | A workflow with a Respond to Webhook node refuses a second webhook that answers "with the last node" ("Unused Respond to Webhook node found"). When one trigger needs a page, make every webhook in that workflow answer through a Respond node | SAL2 MAIN 02: the link webhook shows a page, the test webhook first failed with HTTP 500 |
| 2026-12-11 | Do not return `$input.first()` as an item from a Code node. Return `{ json: $input.first().json }`. The item object carries its own `json` key and n8n stops with "reserved key json" | FIN1 SUB 10 'One alert' after a per-row Execute Workflow |
| 2026-12-11 | An Execute Workflow call in 'each' mode with zero items stops the branch silently. Before it, always give at least one item: an IF with a lane node, or one harmless request (find record_key '__none__') | Wave 1: stop updates, closed offers, escalations |
| 2026-12-11 | A webhook with Header Auth blocks publishing until a credential is attached. The installer attaches credentials by node name, so a new protected webhook needs its name added to CRED_BY_NODE (reuse an existing key, no new credential) | SUP3 MAIN 02 'Reply in words', OPS2 MAIN 01 'Commitment from a system' |
| 2026-12-11 | Do not trust `Intl` short month names for messages: some Node versions write "Sept", others "Sep". Take the month number from Intl and the name from a fixed list | FIN-1 notes said "20 Sept 2027"; a test caught it |
| 2026-12-11 | A run every 15 minutes plus an approval that can wait hours asks the approver again and again. Mark the reminder "asked <time>" before the approval step; any value in the field means handled | SUP3 SUB 13 |
| 2026-12-11 | In a JavaScript regex `[ -,]` is a range (space to comma), not "space, dash or comma". Put the dash last or escape it | FIN-3 date reader missed "01-Apr-2026" |
| 2026-12-11 | Clean keywords exactly like the text you search ("Form No. 16" vs "form no 16"), or a keyword never matches | FIN-3 file check |
| 2026-12-11 | A replay can play other systems' events through the public API: `PATCH /data-tables/{id}/rows/update` with a filter on record_key changes one row (a payment arriving, a lead replying) | replay_sal3.py, replay_fin1.py |
| 2026-12-11 | When a replay fails, check the scorer before the workflow. A promise check that ignored when the promise was made counted 18 notes sent before it as violations; the stage-and-day match was already 100% | replay_fin1.py first run |
| 2026-12-11 | Reuse a Core block by adding a mode, with tests for the old mode too: CORE 57 gained calendar days (working days, holidays, one touch a day, catch up to today) and hours before an event (quiet hours). Five systems use it | SAL-3, SUP-3, FIN-1, FIN-3, OPS-2 |
| 2026-12-11 | The installer keeps the Config values already on the instance (so a client's edits survive). A Config change in the build does not reach a test n8n until you install with `--reset-config` | SUP-2: new urgent words did nothing in n8n until the reinstall |
| 2026-12-11 | For a system that reads free text, write an unseen set and commit it before the first run; run it once after tuning. Its first run is the honest number. Once run, it is seen: only use it to show a fix works | SUP-2 B and C, FIN-2 H, SUP-4 H all failed their first run although the main sets passed |
| 2026-12-11 | Rule word lists pass the set they were tuned on and miss new wording (unseen: SUP-2 78-87%, FIN-2 93%, SUP-4 54%). Design every miss to fail safe: no rule fires -> a person, with the question named | FIN-2 and SUP-4 misses all went to a person; SUP-2 urgent misses did not, that is the open risk |
| 2026-12-11 | A desk replay (the workflow's own Code node text run with node, same order and state, no n8n) gives the same labels as the n8n run and takes seconds, so tune on the desk and prove in n8n | install/desk_sup2.js, install/desk_fin2.py |
| 2026-12-11 | Reading amounts: strip "Rs.", "INR", the rupee sign and "/-" before taking the number, or "Rs. 5,605.00" becomes 0.56 (the dot of "Rs." is read as the decimal point) | FIN-2 first desk run: 26 of 47 totals wrong |
| 2026-12-11 | Bills put the label and the value on the same line or on the next line ("Invoice Total" / "3,024.00"), and write "Inv. No. & Date: X dt. 14/03/2027". Read both; never take the buyer's own GSTIN for the supplier's | FIN-2 unseen layouts |
| 2026-12-11 | A second request about a case that is already open must not open a second live case, or it blocks the first one (the policy then says 'already open' to its own case). Keep it as a pointer with status duplicate | SUP-4: the broken-lamp case could not be re-checked after its photo |
| 2026-12-11 | When one system's SUB runs inside another's hand-over, it runs with the caller's Config: the caller carries the callee's sections, tables and templates, and keeps its own record_id and draft safe across the call | SUP-2 calling SUP1 SUB 10 and SUP4 SUB 10 |
| 2026-12-11 | The installer creates workflows in registry order and needs the id of every SUB a workflow calls: build the called systems first | SUP-1 and SUP-4 before SUP-2 |
| 2026-12-11 | Never chain a commit after tests through a pipe (`node tests \| tail -1 && git commit`): the pipe hides the test's exit code and a red test gets committed. Check the result first, or use `set -o pipefail` | OPS-3: a wrong test was committed, fixed in the next commit |
| 2026-12-11 | For money, write the expected totals with a second, independent implementation (Python Decimal, half up, in paise) and compare to the paisa. Work in whole paise in JavaScript too | SAL-4: 29 of 29 quotes exact on the first run |
| 2026-12-11 | A matcher must never force a pair: one clear reason makes it sure, more than one candidate makes it maybe, and an invoice wanted by two sure payments makes both maybe | CORE 70, FIN-4: 0 wrong sure matches in 155 lines |
| 2026-12-11 | UPI narrations write names as one word ("UPI-SAGARSEAFOODS-pay"): also compare the name with its spaces taken out | FIN-4 unseen set: 2 misses until this |
| 2026-12-11 | In a sync, compare IDs (GSTIN, PAN) in any case and phones by their last 10 digits; otherwise a sync copies a lower-case value over the right one every night | OPS-1 unseen set: 7 needless changes |
| 2026-12-11 | A plan can be safe and still weak: next to the pass mark (no overlaps, no wrong skills) report how many jobs it placed | OPS-4: 85 of 120 placed, 26 of 45 on the unseen day |
| 2026-12-11 | A small model rewrites sentences when told to copy them (OPS-5: 123 of its quotes were not in the CV). Ask it for line numbers instead and take the line itself as the quote; still check the line exists and is not already used | OPS-5 SUB 10 |
| 2026-12-11 | Correction to the row above: in OPS-5 the line numbers were worse (0 of 2 roles) and were undone. What works when a quote must be real: the program cuts the source into whole pieces (a transcript segment, a sentence of a web page), the quote is one whole piece, and the model at most chooses which piece | MKT-1 and SAL-5: 100% of quotes and facts in the source, seen and unseen |
| 2026-12-11 | Core blocks keep their own work fields with an underscore (CORE SUB 56 uses and deletes `ctx._send`). A caller's own `_send` flag was wiped by the Send block, so every SAL-5 note was saved as "no fact". Name caller flags without an underscore, or grep `ctx\._` in core.py first | SAL-5 first run: 0 of 30 sent, found by reading the SUB 12 run node by node |
| 2026-12-11 | A 1.5b model as a tone checker flags plain sentences ("New cotton bedsheets are in."): 46% to 60% of its flags were false, and a new prompt (one label per sentence) was no better on 14 drafts. Fixed rules gave 0 false flags but miss wording they do not list. Do not let a small model's flag block a draft | MKT-3: FAIL on false alarms, seen and unseen |
| 2026-12-11 | "Every observation names a number from the table" is not enough: the model wrote "clicks decreased by 1.2%" when clicks rose 1.2%, and "previous week" for a month. Also check the direction words against the sign of the change, and the period word | MKT-5 unseen run; fixed, seen set re-run 6 of 6 right |
| 2026-12-11 | A count mark ("at least 3 ideas per 10 minutes") makes the rules fill with weak lines when the model picks badly. Next to the mark, report how many picks were the planted strong moments | MKT-1: 16 of 26 strong (seen), 4 of 13 (unseen), marks met |
| 2026-12-11 | Answer keys need unique texts: demo months that reuse a title made "text from another month" fire on a correct draft. Score only what the output uses (the links of the chosen items, not every link of the month). Say so when a scorer is fixed after a run | MKT-4 first seen run: 70.6% until the scorer fix; draft unchanged |
| 2026-12-11 | Plan dates in a replay must be days the run actually visits: an opt-out planned for a Saturday never fired (4 of 6 opt-outs ran) | SAL-5 plan |
| 2026-12-13 | Model size is a build test, not a note. The default model must be the one the scores were measured on (qwen2.5 1.5b), not a bigger "nice to have" (7b sat in every Config for weeks while every replay ran 1.5b). On the Oracle box: 7B does not run properly, 4B is slow but usable, 1B to 2B is best; 7B-class work goes to an API with a key. n8n on the box runs next to Ollama, so the address is 127.0.0.1:11434, not host.docker.internal | Satvik, 13 Dec; test_systems.js MODEL SIZE (185 fails red, 0 green) |
| 2026-12-14 | Before naming a model, check three things: it is on the box (`ollama list`), its license allows paid client work (Qwen2.5 3B and TwIL are non-commercial), and it is 4B or smaller by parameters (a 1-bit 8B file is still 8B). Ollama turns thinking on by default for thinking models even on `/v1/chat/completions`; send `reasoning_effort: "none"`. Full guide: `oracle_model_guide.md` | The default `qwen2.5:1.5b` was not on the box; `qwen2.5:3b` was the box bench winner but research-only |
| 2026-12-14 | Memory and speed say nothing about quality. Before a model is named for a job, it must pass that job in the quality test (`sandbox/llm_bench/model_fitness/`: 44 jobs, 249 cases, pass marks fixed before the first run). Test the test too: a run on a real small model found two wrong checks (step names read as wrong letters; plain English passing a Hinglish check) that the self-test alone did not show. |
| 2026-12-14 | Before any load test on the box, look at when Ollama is really busy (read-only: active workflows that name Ollama, their schedules, and 72 hours of runs by hour). Found: the Instagram poster system uses Ollama every day from 19:30 IST to about 22:00 IST; nothing else used it between 22:00 and 08:00. "Night" is free only after 22:15 IST. A test tool should also yield by itself: wait while a model it did not load is in use. |
| 2026-12-15 | First quality run of every local model on the box (6 hours, 3,467 answers). Lessons: (1) one label from a short list is done better by examples + an embedding model than by a chat model (intent 14 of 14 at 0.1 s, against 13 of 15 at 9 s); (2) no local model can be left alone with sums, dates, tool choice, agent runs or sending: the best ones made 10 to 19 worst mistakes; (3) an example value in a prompt is copied by weak models ("next Tuesday"), so keep the check that a value is really in the message; (4) when a test fails every model, read the answers before believing it: 2 of 249 cases were marking right answers wrong for their shape. Which model for which step: `oracle_model_guide.md`, section 3. |
| 2026-12-15 | Examples pilot built (`sandbox/examples_pilot/`). Lessons before any run: (1) before a new step takes over a model's job, read everything that model call returns: in CORE SUB 53 the chat model gives the intent, the urgency, the service and the details in one call, so an examples step can add a label or a second opinion but cannot simply replace the call; (2) measure a new step with the workflow's own code: run its Code nodes with node on the test rows (which rows the rules decide, the exact prompt, what the answer check does to the label) instead of rebuilding that logic; (3) the price and advice word rules are English: on 235 test messages they caught 52 of 65 price questions and 20 of 30 advice questions, and the misses were mostly Hinglish; (4) lock the exam in git before writing the examples, and let the self-test fail when an example is almost the same as an exam message. |
| 2026-12-15 | Examples pilot on the box (205 unseen enquiries): with 5 examples per label the examples step was never wrong when sure (44 of 44, 0.08 s) but was sure on only 21.5%. Lesson: 5 examples per label is enough to be safe, not enough to be useful; coverage comes from more examples, not a looser line. The chat model's main mistake was calling urgent plain enquiries (tooth pain today, visa expires in 5 days, deadline in 3 days) advice questions: safe (they go to a person) but noisy. |
| 2026-12-17 | Free API test of SAL-1 sorting with cost guards (`sandbox/api_ladder/`): Groq free plan is 100 calls a day per model, so a 205-message exam takes 3 days on one account. Lessons: (1) put the cost guards in the test runner and prove each with a test that fails when the guard is off (free-model list, 1-token paid-plan check, day caps, pacing, STOP file, HTTP 429); (2) gpt-oss always thinks: send `reasoning_effort: low` and add about 400 tokens of room, or short answers come back empty; (3) send the build's own request (run CORE SUB 50 Build request) so the test measures what the workflow sends. |
| 2026-12-17 | Root causes from reading every wrong answer: (1) a cue safety net that only re-checks one label leaves holes: both worst mistakes were advice questions a model called existing_customer, and an "other" answer is logged with no reply and no alert, so the cue must cover every label that skips approval or drops a message (but a price cue must not move an existing customer who writes "I paid the fees"); (2) a classifier prompt must explain every label with tie-breaks, not only the risky ones; (3) check the answer key against the workflow's own rules before blaming the model (3 of 7 misses were "send me your price list" keyed as new_enquiry). Fixes in commit a1ade35. |
| 2026-12-17 | Decision models (small word classifiers that run in a Code node) for SAL-1 and SUP-2 did not pass with 170 or 80 training messages, nor with 905 more written by a free model: sure on about 21%. Lesson: equal numbers per label and generated wording teach the wrong mix (29 new enquiries called existing customers); train on a client's own person-checked labels, weighted to the real mix. |

---

## 7. Things to try next (research backlog)

- [ ] MongoDB-backed counter for per-vendor RPM enforcement (true rate-limit ceiling).
- [x] Liquid AI models — **DONE 2026-05-19 (extended benchmark)**. Full findings:
  - `LiquidAI/lfm2.5-1.2b-instruct` (730MB) — best accuracy (8/10 correct), clean bare JSON, 6.7s single-model / 57s when competing for RAM. Pin exclusively for best throughput.
  - `LiquidAI/lfm2.5-350m` (379MB, pulled) — **BAD**: copies template placeholders instead of filling values. Disqualified for classification.
  - `gemma3:1b` (815MB) — fastest (3.9s p50), wraps in ```json (needs stripping). Accuracy inconsistent.
  - `llama3.2:1b` — **DISQUALIFIED**: scored MamaEarth D2C 0/10 (completely wrong).
  - `LFM2-350M-Extract` / `LFM2-1.2B-Extract` (fine-tuned for structured extraction) — **NOT on Ollama**, LEAP API only. Worth integrating LEAP as a vendor in llm_pool if free tier is available.
  - **Final recommendation**: `LiquidAI/lfm2.5-1.2b-instruct` as the local fallback. gemma3:1b as backup (add JSON extraction in Code node). Use Cerebras as primary (external, fast).
- [ ] Adaptive priority: re-order `vendor_priority` based on recent success rate / latency.
- [ ] Cost-aware routing: cheaper models first for trivial classifies, premium only when low-confidence.
- [ ] Auto-quarantine of dead keys (mark in MongoDB; pool skips them with TTL).
- [ ] Bulk credential rotation script — pull from a secret-manager source of truth (Vaultwarden / 1Password) and re-seed the CONFIG Set node.
| 2026-12-19 | Decision models (System One) through OpenRouter `POST /api/v1/decisions`: only Perplexity Decider v1.3 (free routes) answers copy-words questions (`extract_text`); Flash v1.2, v1.2, Clef-flash, Jev 1.14, Kev-4B, Microsoft Decision 1.1 and Liquid d1-ultra refuse every `extract_*` with HTTP 400, and Perplexity also refuses `extract_date`/`extract_number`. The free Decider v1.3 route gave about 1 call a minute (429); the free Flash v1.3 route ran 300+ calls at one every 3.4 s. To test a decision model fairly, turn its answer into the JSON the step already asks for and run the step's own check node after it (`sandbox/decision_api`). Results: SUP-2 67/70 on free Flash v1.3 and on paid Flash v1.2; SAL-1 184/205 with 1 worst on Flash v1.2 (passes), 198/205 with 2 worst on free Flash v1.3 (fails on worst; both at confidence below 0.5) | Decision model test |
| 2026-12-19 | The mix (decision model first, text model when unsure) is built as one shared sub-workflow (CORE SUB 71) plus four nodes in each caller; the caller's own check node stays unchanged because the decision answer is turned into the same JSON the text model returns. A model that cannot copy words (Kev, Tev, Flash v1.2) must leave any detail that no fixed detector decides to the text model, or the reply would ask the customer for details they already gave: on SAL-1 that sent 158 of 205 to the text model; a copy-words model (Perplexity v1.3) sent 12. Check a threshold picked after seeing an exam on a fresh set locked by sha256 before the run (100 new enquiries: 95 right, 0 worst; the decision model's own label 96 of 96) | Mix build |
