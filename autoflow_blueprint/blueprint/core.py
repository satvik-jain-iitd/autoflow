"""
core.py - the Core workflows. Built once, used by every system.

Number rule: CORE SUB 50 + the shared sub-workflow number from the blueprint
(SW-2 Record match and upsert -> CORE SUB 52). 50 and 63 are extra shared parts.
MAIN path = the option shown in the demo. ALT path = built, off until its
credential is added. Every adapter Switch lists the MAIN option first.
"""
import os

# AUTOFLOW_TARGET=oracle builds the copy for the Oracle server: no calls to Facebook, Instagram or LinkedIn.
ORACLE = os.environ.get("AUTOFLOW_TARGET", "") == "oracle"

from lib import (WF, code, config, if_, switch, run_sub, start, noop, http, telegram,
                 email_send, slack, dt_get, dt_write, sheets, wait_form, extract_pdf, gcal)

CORE_KEYS = {}


def core(key, num, title, desc, **kw):
    name = f"CORE SUB {num} {title}"
    CORE_KEYS[key] = name
    return WF(key, name, "SUB", "CORE", desc, folder="Blueprint / Core", **kw)


# ---------------------------------------------------------------------------
# CORE SUB 50 LLM Call
# ---------------------------------------------------------------------------
def llm_call():
    w = core("CORE_SUB_50", 50, "LLM Call",
             "Sends one prompt to the AI model named in settings.ai and returns the answer as text and, if asked, as JSON. "
             "MAIN: OpenAI-compatible without a key (Ollama on the laptop). ALT: OpenAI-compatible with a key "
             "(OpenRouter, OpenAI, Groq) and Anthropic.",
             credentials=["httpHeaderAuth: 'AutoFlow AI Key' (Authorization: Bearer <key>) for ALT keyed",
                          "httpHeaderAuth: 'AutoFlow Anthropic Key' (x-api-key: <key>) for ALT Anthropic"])
    start(w)
    code(w, "Build request", r"""
// Builds one AI request per item. Reads settings.ai and llm_request from the context.
const KEYLESS = ['ollama', 'lmstudio', 'vllm', 'local'];
return $input.all().map((item) => {
  const ctx = item.json;
  // Model choice: autoflow_core/playbooks/oracle_model_guide.md (smallest model that passes the test; 4B at most).
  const ai = Object.assign({ provider: 'ollama', base_url: 'http://localhost:11434/v1', model: 'qwen3.5:2b', reasoning_effort: 'none',
    temperature: 0.2, max_tokens: 800, timeout_ms: 60000, json_mode: true }, (ctx.settings || {}).ai || {});
  // 17 Dec 2026: clients use an API key; settings.ai.local is the box model, a backup for demos (settings.ai.use_local).
  if (ai.use_local && ai.local) Object.assign(ai, ai.local);
  const req = ctx.llm_request || {};
  if (!req.user) throw new Error('CORE SUB 50: llm_request.user is empty');
  const system = (req.system || 'You are a careful assistant for a small business.') +
    (req.json ? '\nReply with one JSON object only. No text before or after it.' : '');
  const maxTokens = req.max_tokens || ai.max_tokens;
  const temperature = req.temperature ?? ai.temperature;
  let route, url, body;
  if (ai.provider === 'anthropic') {
    route = 'alt_anthropic';
    url = (ai.base_url || 'https://api.anthropic.com/v1').replace(/\/$/, '') + '/messages';
    body = { model: ai.model, max_tokens: maxTokens, temperature, system, messages: [{ role: 'user', content: req.user }] };
  } else {
    route = KEYLESS.includes(ai.provider) ? 'main_no_key' : 'alt_with_key';
    url = String(ai.base_url).replace(/\/$/, '') + '/chat/completions';
    body = { model: ai.model, temperature, max_tokens: maxTokens,
      messages: [{ role: 'system', content: system }, { role: 'user', content: req.user }] };
    if (req.json && ai.json_mode !== false) body.response_format = { type: 'json_object' };
    // Ollama turns thinking on by default for models that can think; "none" turns it off. Local models only.
    if (ai.reasoning_effort && route === 'main_no_key') body.reasoning_effort = ai.reasoning_effort;
    // 17 Dec 2026: gpt-oss on an API always thinks; "low" keeps it short. Its thinking words count against max_tokens,
    // so the answer gets settings.ai.thinking_room on top (without it a 120-token answer can come back empty).
    if (route === 'alt_with_key' && /gpt-oss/i.test(ai.model) && ai.reasoning_effort && ai.reasoning_effort !== 'none') {
      body.reasoning_effort = ai.reasoning_effort;
      body.max_tokens = maxTokens + Number(ai.thinking_room || 0);
    }
  }
  return { json: { route, url, body, timeout: ai.timeout_ms, provider: ai.provider, model: ai.model, want_json: !!req.json, started: Date.now() } };
});
""")
    switch(w, "Which AI route?", "={{ $json.route }}", ["main_no_key", "alt_with_key", "alt_anthropic"])
    http(w, "MAIN: Call local model", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         notes="MAIN. OpenAI-compatible endpoint with no key, for example Ollama at http://<host>:11434/v1.")
    http(w, "ALT: Call model with key", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         auth="httpHeaderAuth", notes="ALT. Credential: Header Auth 'AutoFlow AI Key' = Authorization: Bearer <key>. OpenRouter, OpenAI, Groq.")
    http(w, "ALT: Call Anthropic", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         auth="httpHeaderAuth", headers={"anthropic-version": "2023-06-01"},
         notes="ALT. Credential: Header Auth 'AutoFlow Anthropic Key' = x-api-key: <key>.")
    code(w, "Read answer", r"""
// Turns any provider's answer into one shape: ctx.llm = { ok, text, data, error, provider, model_used, usage, ms }.
const reqs = $('Build request').all();
const starts = $('Start').all();
return $input.all().map((item, i) => {
  const r = item.json || {};
  const q = (reqs[i] || reqs[0]).json;
  const ctx = (starts[i] || starts[0]).json;
  let text = '', err = null;
  if (r.error) err = typeof r.error === 'string' ? r.error : (r.error.message || JSON.stringify(r.error));
  else if (Array.isArray(r.choices)) text = (r.choices[0] && r.choices[0].message && r.choices[0].message.content) || '';
  else if (Array.isArray(r.content)) text = r.content.filter(c => c.type === 'text').map(c => c.text).join('');
  else if (r.message && r.message.content) text = r.message.content;
  else if (typeof r.response === 'string') text = r.response;
  // Some models put their thinking inside the answer: <think> ... </think>. Only the part after it is the answer.
  text = String(text || '').replace(/<think>[\s\S]*?<\/think>/gi, '').replace(/^[\s\S]*<\/think>/i, '').trim();
  let data = null;
  if (q.want_json && text) {
    const clean = text.replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, '').trim();
    try { data = JSON.parse(clean); } catch (e) {
      const m = clean.match(/\{[\s\S]*\}/);
      if (m) { try { data = JSON.parse(m[0]); } catch (e2) { /* stays null */ } }
    }
    if (data === null && !err) err = 'answer was not valid JSON';
  }
  if (!text && !err) err = 'empty answer';
  const usage = r.usage || {};
  return { json: Object.assign({}, ctx, { llm: { ok: !err, text, data, error: err, provider: q.provider,
    model_used: r.model || q.model, usage, cost: usage.cost ?? null, ms: Date.now() - q.started } }) };
});
""")
    w.link("Start", "Build request")
    w.link("Build request", "Which AI route?")
    w.link("Which AI route?", "MAIN: Call local model", 0)
    w.link("Which AI route?", "ALT: Call model with key", 1)
    w.link("Which AI route?", "ALT: Call Anthropic", 2)
    w.link("Which AI route?", "MAIN: Call local model", 3)
    for n in ("MAIN: Call local model", "ALT: Call model with key", "ALT: Call Anthropic"):
        w.link(n, "Read answer")
    w.step("BUILD REQUEST", "Reads settings.ai and the prompt. Picks the route.", "settings.ai, llm_request", "logic",
           [["Start", "Build request", "Which AI route?"]])
    w.step("CALL THE MODEL", "MAIN: local model, no key. ALT: keyed model or Anthropic. Retries 3 times.",
           "ALT only: Header Auth credential", "model",
           [["MAIN: Call local model"], ["ALT: Call model with key"], ["ALT: Call Anthropic"]], stack=True)
    w.step("READ THE ANSWER", "One answer shape for every provider. Parses JSON if asked.", "Nothing", "logic",
           [["Read answer"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 71 Decision Call (19 Dec 2026: the mix)
# ---------------------------------------------------------------------------
def decision_call():
    w = core("CORE_SUB_71", 71, "Decision Call",
             "Asks a decision model (System One: typed questions, answers with probabilities, writes nothing) the questions in "
             "ctx.decision_request and returns ctx.decision. MAIN: a local model in Ollama with no key (settings.decision.box). "
             "ALT: OpenRouter decisions with a key (settings.decision.api). A failed call returns ok false, never an error.",
             credentials=["httpHeaderAuth: 'AutoFlow Decision Key' (Authorization: Bearer <key>) for ALT"])
    start(w)
    code(w, "Build request", r"""
// One decision request per item. settings.decision.route: box = a local model in Ollama (the Oracle box, the laptop or a
// client's own server, no key); api = OpenRouter decisions (credential 'AutoFlow Decision Key'). Questions come from the caller.
return $input.all().map((item) => {
  const ctx = item.json;
  const d = Object.assign({ route: 'off', timeout_ms: 8000 }, (ctx.settings || {}).decision || {});
  const side = Object.assign({}, d.route === 'api' ? d.api : d.box);
  const r = ctx.decision_request || {};
  const questions = {};
  for (const [k, q] of Object.entries(r.questions || {})) {
    const copy = String(q.type || '').startsWith('extract_');
    // A model that cannot copy words refuses the whole request when one question asks it to, so those are left out.
    if (copy && !side.copies_words) continue;
    // Perplexity's models take copy-words questions only as extract_text (HTTP 400 otherwise, 19 Dec 2026).
    questions[k] = copy && /^perplexity\//.test(side.model || '') ? Object.assign({}, q, { type: 'extract_text' }) : q;
  }
  const body = { model: side.model, state: String(r.state || ''), questions };
  let route, url;
  if (d.route === 'api') {
    route = 'alt_api';
    url = String(side.base_url || 'https://openrouter.ai/api/v1').replace(/\/$/, '') + '/decisions';
    // No fallback to another provider, and no provider that keeps the text unless the setting allows it (demo data only).
    body.provider = { allow_fallbacks: false, data_collection: side.data_collection || 'deny' };
  } else {
    route = 'main_box';
    url = String(side.base_url || 'http://localhost:11434').replace(/\/$/, '') + '/v1/systemone';
  }
  return { json: { route, url, body, timeout: Number(d.timeout_ms) || 8000, model: side.model || '', copies_words: !!side.copies_words, started: Date.now() } };
});
""")
    switch(w, "Which route?", "={{ $json.route }}", ["main_box", "alt_api"])
    http(w, "MAIN: Ask box model", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}", retry=False,
         notes="MAIN. Ollama /v1/systemone with no key: the Oracle box (127.0.0.1:11434), the laptop or a client's own server.")
    http(w, "ALT: Ask decision API", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}", auth="httpHeaderAuth", retry=False,
         notes="ALT. OpenRouter /api/v1/decisions. Credential: Header Auth 'AutoFlow Decision Key' = Authorization: Bearer <key>.")
    code(w, "Read answers", r"""
// ctx.decision = { ok, answers, model_used, copies_words, usage, ms, error }. A failed call is not an error here:
// the caller then asks the text model, as before the mix.
const reqs = $('Build request').all();
const starts = $('Start').all();
return $input.all().map((item, i) => {
  const r = item.json || {};
  const q = (reqs[i] || reqs[0]).json;
  const ctx = (starts[i] || starts[0]).json;
  let err = null;
  if (r.error) err = typeof r.error === 'string' ? r.error : (r.error.message || JSON.stringify(r.error));
  const answers = r.answers && typeof r.answers === 'object' ? r.answers : null;
  if (!err && !answers) err = 'no answers in the reply';
  return { json: Object.assign({}, ctx, { decision: { ok: !err, answers: answers || {}, model_used: r.model || q.model,
    copies_words: !!q.copies_words, usage: r.usage || {}, ms: Date.now() - q.started, error: err } }) };
});
""")
    w.link("Start", "Build request")
    w.link("Build request", "Which route?")
    w.link("Which route?", "MAIN: Ask box model", 0)
    w.link("Which route?", "ALT: Ask decision API", 1)
    w.link("Which route?", "MAIN: Ask box model", 2)
    for n in ("MAIN: Ask box model", "ALT: Ask decision API"):
        w.link(n, "Read answers")
    w.step("BUILD REQUEST", "Reads settings.decision and the questions. Picks the route.", "settings.decision, decision_request", "logic",
           [["Start", "Build request", "Which route?"]])
    w.step("ASK THE DECISION MODEL", "MAIN: a local model in Ollama, no key. ALT: OpenRouter decisions with a key. No retries: "
           "a failed call goes to the text model.", "ALT only: Header Auth credential", "model",
           [["MAIN: Ask box model"], ["ALT: Ask decision API"]], stack=True)
    w.step("READ THE ANSWERS", "One answer shape. A failure is ok false.", "Nothing", "logic", [["Read answers"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 51 Normalize Message
# ---------------------------------------------------------------------------
def normalize():
    w = core("CORE_SUB_51", 51, "Normalize Message",
             "Turns a message from any channel into one common shape, ctx.message. MAIN: web form. "
             "ALT: email, WhatsApp, Telegram, any other webhook. A new channel = one new reader here.")
    start(w)
    switch(w, "Which channel?", "={{ $json.channel }}", ["form", "email", "whatsapp", "telegram"])
    common = r"""
const out = [];
for (const item of $input.all()) {
  const ctx = item.json; const raw = ctx.raw || {};
  const pick = (obj, names) => { for (const n of names) { for (const k of Object.keys(obj || {})) { if (k.toLowerCase().replace(/[^a-z]/g, '') === n) return obj[k]; } } return ''; };
"""
    code(w, "MAIN: Read form", common + r"""
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'form', received_at: raw.submittedAt || new Date().toISOString(),
    sender: { name: String(pick(raw, ['name', 'fullname', 'yourname'])), email: String(pick(raw, ['email', 'emailaddress', 'youremail'])), phone: String(pick(raw, ['phone', 'phonenumber', 'mobile', 'whatsapp'])), handle: '' },
    subject: '', text: String(pick(raw, ['message', 'enquiry', 'yourmessage', 'details', 'howcanwehelp'])),
    service_selected: String(pick(raw, ['service', 'serviceinterestedin', 'whatdoyouneed'])), attachments: [], is_auto_reply: false, external_id: '' } }) });
}
return out;
""")
    code(w, "ALT: Read email", common + r"""
  let fromName = '', fromEmail = '';
  if (raw.from && raw.from.value && raw.from.value[0]) { fromName = raw.from.value[0].name || ''; fromEmail = raw.from.value[0].address || ''; }
  else if (typeof raw.from === 'string') { const m = raw.from.match(/^(.*?)\s*<([^>]+)>/); if (m) { fromName = m[1].replace(/"/g, ''); fromEmail = m[2]; } else fromEmail = raw.from; }
  const h = raw.headers || {}; const hs = JSON.stringify(h).toLowerCase();
  const auto = /auto-submitted":"auto|x-autoreply|precedence":"(bulk|auto_reply|junk)|x-auto-response-suppress/.test(hs) || /^(auto(matic)?[ -]?reply|out of office)/i.test(raw.subject || '');
  const text = String(raw.text || raw.textPlain || (raw.html || '').replace(/<[^>]+>/g, ' ') || '');
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'email', received_at: raw.date || new Date().toISOString(),
    sender: { name: fromName, email: fromEmail, phone: '', handle: '' }, subject: String(raw.subject || ''),
    text: text.split(/\n(?:On .{5,80} wrote:|-----Original Message-----)/)[0], service_selected: '',
    attachments: Object.keys(item.binary || {}), is_auto_reply: auto, external_id: String(raw.messageId || '') } }) });
}
return out;
""")
    code(w, "ALT: Read WhatsApp", common + r"""
  const v = (((raw.entry || [])[0] || {}).changes || [])[0]?.value || raw;
  const m = (v.messages || [])[0] || {}; const c = (v.contacts || [])[0] || {};
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'whatsapp', received_at: m.timestamp ? new Date(Number(m.timestamp) * 1000).toISOString() : new Date().toISOString(),
    sender: { name: (c.profile || {}).name || '', email: '', phone: m.from || '', handle: m.from || '' }, subject: '',
    text: (m.text || {}).body || (m.button || {}).text || '', service_selected: '', attachments: [], is_auto_reply: false, external_id: m.id || '' } }) });
}
return out;
""")
    code(w, "ALT: Read Telegram", common + r"""
  const m = raw.message || raw; const f = m.from || {};
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'telegram', received_at: m.date ? new Date(m.date * 1000).toISOString() : new Date().toISOString(),
    sender: { name: [f.first_name, f.last_name].filter(Boolean).join(' '), email: '', phone: '', handle: String((m.chat || {}).id || f.id || '') },
    subject: '', text: m.text || '', service_selected: '', attachments: [], is_auto_reply: false, external_id: String(m.message_id || '') } }) });
}
return out;
""")
    code(w, "ALT: Read any webhook", common + r"""
  // Generic JSON: website forms, CRMs, ad lead forms, the demo replay script.
  const b = raw.body && typeof raw.body === 'object' ? raw.body : raw;
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: b.channel || 'webhook', received_at: b.received_at || new Date().toISOString(),
    sender: { name: String(b.name || pick(b, ['fullname']) || ''), email: String(b.email || ''), phone: String(b.phone || ''), handle: String(b.handle || '') },
    subject: String(b.subject || ''), text: String(b.message || b.text || ''), service_selected: String(b.service_selected || b.service || ''),
    attachments: [], is_auto_reply: false, external_id: String(b.enquiry_id || b.id || '') } }) });
}
return out;
""")
    code(w, "Check and return", r"""
// Same checks for every channel. Adds record_id and a list of problems.
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message;
  const problems = [];
  m.text = String(m.text || '').replace(/\s+\n/g, '\n').trim().slice(0, (ctx.settings?.limits?.max_message_chars) || 8000);
  m.sender.email = String(m.sender.email || '').trim().toLowerCase();
  m.sender.phone_digits = String(m.sender.phone || '').replace(/\D/g, '').slice(-10);
  if (!m.text) problems.push('empty message');
  if (m.sender.email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m.sender.email)) problems.push('email looks wrong');
  if (!m.sender.email && !m.sender.phone_digits && !m.sender.handle) problems.push('no way to reply');
  m.problems = problems;
  const sys = String(ctx.system || 'SYS').replace('-', '');
  ctx.record_id = ctx.record_id || `${sys}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
  return { json: ctx };
});
""")
    w.link("Start", "Which channel?")
    for i, n in enumerate(["MAIN: Read form", "ALT: Read email", "ALT: Read WhatsApp", "ALT: Read Telegram", "ALT: Read any webhook"]):
        w.link("Which channel?", n, i)
        w.link(n, "Check and return")
    w.step("PICK THE READER", "Looks at ctx.channel and sends the message to its reader.", "ctx.channel, ctx.raw", "input",
           [["Start", "Which channel?"]])
    w.step("READ THE MESSAGE", "MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message.",
           "Nothing", "input",
           [["MAIN: Read form"], ["ALT: Read email"], ["ALT: Read WhatsApp"], ["ALT: Read Telegram"], ["ALT: Read any webhook"]], stack=True)
    w.step("CHECK AND RETURN", "Cleans text, email and phone. Lists problems. Adds record_id.", "settings.limits (optional)",
           "logic", [["Check and return"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 63 Record Store (the storage adapter every system uses)
# ---------------------------------------------------------------------------
def record_store():
    w = core("CORE_SUB_63", 63, "Record Store",
             "Finds, adds, updates or lists rows in a named table. MAIN: n8n Data Tables. ALT: Supabase, Google Sheets, "
             "or any HTTP API (a CRM bridge). Every table has a record_key column. Callers never talk to a store directly.",
             credentials=["ALT Supabase: Header Auth 'AutoFlow Supabase Key' (apikey: <service key>)",
                          "ALT Google Sheets: Google Sheets OAuth2", "ALT HTTP API: Header Auth 'AutoFlow Store API Key'"])
    start(w)
    code(w, "Read request", r"""
// ctx.store_request = { action: find|insert|update|list, table, where: [{field, value}], data: {}, limit }
// 'find' tries each condition in order and returns the first rows found.
return $input.all().map((item) => {
  const ctx = item.json; const r = ctx.store_request || {};
  const st = Object.assign({ type: 'datatable', tables: {} }, (ctx.settings || {}).store || {});
  if (!['find', 'insert', 'update', 'list'].includes(r.action)) throw new Error('CORE SUB 63: unknown action ' + r.action);
  if (!r.table) throw new Error('CORE SUB 63: store_request.table is empty');
  const id = st.tables[r.table] || '';
  if (st.type === 'datatable' && (!id || String(id).startsWith('@@'))) throw new Error(`CORE SUB 63: table "${r.table}" has no Data Table id in settings.store.tables. Run install/install.py.`);
  if ((r.action === 'insert' || r.action === 'update') && !(r.data || {}).record_key) throw new Error('CORE SUB 63: data.record_key is required');
  ctx._store = { type: st.type, action: r.action, table: r.table, table_id: id, where: r.where || [], data: r.data || {}, limit: r.limit || 500,
    sheet_doc: (st.google_sheets || {}).document_id || '', supabase_url: (st.supabase || {}).url || '', api_url: (st.http_api || {}).base_url || '' };
  return { json: ctx };
});
""")
    if_(w, "Other store?", "={{ $json._store.type !== 'datatable' }}",
        notes="True = an ALT store (Supabase, Google Sheets or your own API). False = n8n Data Tables, the default.")
    noop(w, "ALT: Other store", notes="Carries the ALT path past the Data Tables box.")
    switch(w, "ALT: Which store?", "={{ $json._store.type }}", ["supabase", "http_api", "google_sheets"], fallback=False)
    # ---- MAIN: Data Tables
    switch(w, "MAIN: Which action?", "={{ $json._store.action }}", ["find", "insert", "update", "list"], fallback=False)
    code(w, "MAIN: One item per condition", r"""
const s = $input.first().json._store;
return s.where.filter(c => c && c.field && c.value !== '' && c.value != null).map(c => ({ json: { field: c.field, value: String(c.value) } }));
""")
    dt_get(w, "MAIN: Find rows")
    code(w, "MAIN: Row to write", r"""
const s = $input.first().json._store;
return [{ json: Object.assign({}, s.data) }];
""")
    dt_write(w, "MAIN: Insert row", "insert")
    dt_write(w, "MAIN: Update row", "update")
    code(w, "MAIN: Table to list", r"""
const s = $input.first().json._store;
return [{ json: { list: true } }];
""")
    dt_get(w, "MAIN: List rows", filtered=False)
    # ---- ALT: Supabase (PostgREST)
    code(w, "ALT: Supabase request", r"""
// PostgREST: /rest/v1/<table>. Table names in Supabase = settings.store.tables keys.
return $input.all().map((item) => {
  const s = item.json._store; const base = s.supabase_url.replace(/\/$/, '') + '/rest/v1/' + encodeURIComponent(s.table);
  let method = 'GET', url = base + '?select=*&limit=' + s.limit, body = null;
  if (s.action === 'find' && s.where[0]) url = base + `?select=*&${encodeURIComponent(s.where[0].field)}=eq.${encodeURIComponent(s.where[0].value)}`;
  if (s.action === 'insert') { method = 'POST'; url = base; body = s.data; }
  if (s.action === 'update') { method = 'PATCH'; url = base + '?record_key=eq.' + encodeURIComponent(s.data.record_key); body = s.data; }
  return { json: { method, url, body: body ? JSON.stringify(body) : '' } };
});
""")
    w.add("ALT: Call Supabase", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "={{ $json.method }}", "url": "={{ $json.url }}", "authentication": "genericCredentialType",
           "genericAuthType": "httpHeaderAuth", "sendHeaders": True,
           "headerParameters": {"parameters": [{"name": "Prefer", "value": "return=representation"},
                                               {"name": "Content-Type", "value": "application/json"}]},
           "sendBody": True, "contentType": "raw", "rawContentType": "application/json", "body": "={{ $json.body }}",
           "options": {"timeout": 30000}},
          notes="ALT. Credential: Header Auth 'AutoFlow Supabase Key' (apikey). Also set Authorization: Bearer <same key> if RLS needs it.",
          retryOnFail=True, maxTries=3, waitBetweenTries=2000, alwaysOutputData=True)
    # ---- ALT: Google Sheets
    code(w, "ALT: Sheets request", r"""
const s = $input.first().json._store; const c = s.where[0] || {};
const base = { _action: s.action, field: c.field || 'record_key', value: String(c.value || '') };
return [{ json: s.action === 'insert' || s.action === 'update' ? Object.assign({ _action: s.action }, s.data) : base }];
""")
    switch(w, "ALT: Sheets action?", "={{ $json._action }}", ["find", "insert", "list", "update"], fallback=False)
    sheets(w, "ALT: Sheets find", "read")
    sheets(w, "ALT: Sheets add", "append")
    sheets(w, "ALT: Sheets update", "appendOrUpdate")
    sheets(w, "ALT: Sheets list", "read", filtered=False)
    # ---- ALT: HTTP API
    http(w, "ALT: Call store API", "POST", "={{ $json._store.api_url }}/records",
         "={{ JSON.stringify({ action: $json._store.action, table: $json._store.table, where: $json._store.where, data: $json._store.data, limit: $json._store.limit }) }}",
         auth="httpHeaderAuth", notes="ALT. Any API that takes {action, table, where, data} and returns {rows: [...]}. Use for a CRM bridge.",
         on_error=None)
    COLLECT = r"""
// Puts the rows back on the original context: ctx.store_result = { rows, count, action, table }.
const ctx = $('Read request').first().json;
let rows = [];
for (const it of $input.all()) {
  const j = it.json || {};
  if (Array.isArray(j.rows)) rows = rows.concat(j.rows);
  else if (Array.isArray(j)) rows = rows.concat(j);
  else if (Object.keys(j).length && !j.list && !j.method && !j._action && !(Object.keys(j).length === 2 && 'field' in j && 'value' in j)) rows.push(j);
}
const s = ctx._store;
if (s.action === 'list' && s.where.length) rows = rows.filter(r => s.where.every(c => String(r[c.field] ?? '') === String(c.value)));
if (s.action === 'find') { const seen = new Set(); rows = rows.filter(r => { const k = r.record_key || JSON.stringify(r); if (seen.has(k)) return false; seen.add(k); return true; }); }
delete ctx._store;
ctx.store_result = { rows: rows.slice(0, s.limit), count: rows.length, action: s.action, table: s.table };
return [{ json: ctx }];
"""
    for nm in ("MAIN: Collect rows", "ALT: Collect rows"):
        code(w, nm, COLLECT, notes="Ending. Puts the rows on ctx.store_result.")
    w.chain("Start", "Read request", "Other store?")
    w.link("Other store?", "ALT: Other store", 0)
    w.link("Other store?", "MAIN: Which action?", 1)
    w.link("MAIN: Which action?", "MAIN: One item per condition", 0)
    w.link("MAIN: Which action?", "MAIN: Row to write", 1)
    w.link("MAIN: Which action?", "MAIN: Row to write", 2)
    w.link("MAIN: Which action?", "MAIN: Table to list", 3)
    w.chain("MAIN: One item per condition", "MAIN: Find rows", "MAIN: Collect rows")
    switch(w, "MAIN: Insert or update?", "={{ $('Read request').first().json._store.action }}", ["insert", "update"], fallback=False)
    w.link("MAIN: Row to write", "MAIN: Insert or update?")
    w.link("MAIN: Insert or update?", "MAIN: Insert row", 0)
    w.link("MAIN: Insert or update?", "MAIN: Update row", 1)
    w.link("MAIN: Insert row", "MAIN: Collect rows")
    w.link("MAIN: Update row", "MAIN: Collect rows")
    w.chain("MAIN: Table to list", "MAIN: List rows", "MAIN: Collect rows")
    w.chain("ALT: Other store", "ALT: Which store?")
    w.link("ALT: Which store?", "ALT: Supabase request", 0)
    w.link("ALT: Which store?", "ALT: Call store API", 1)
    w.link("ALT: Which store?", "ALT: Sheets request", 2)
    w.chain("ALT: Supabase request", "ALT: Call Supabase", "ALT: Collect rows")
    w.link("ALT: Call store API", "ALT: Collect rows")
    w.link("ALT: Sheets request", "ALT: Sheets action?")
    w.link("ALT: Sheets action?", "ALT: Sheets find", 0)
    w.link("ALT: Sheets action?", "ALT: Sheets add", 1)
    w.link("ALT: Sheets action?", "ALT: Sheets list", 2)
    w.link("ALT: Sheets action?", "ALT: Sheets update", 3)
    for n in ("ALT: Sheets find", "ALT: Sheets add", "ALT: Sheets list", "ALT: Sheets update"):
        w.link(n, "ALT: Collect rows")
    N = None
    w.step("READ REQUEST", "Checks the request and finds the table id in settings.store.tables. Then picks the store.",
           "ctx.store_request, settings.store", "logic", [["Start", "Read request", "Other store?"]])
    w.step("MAIN: N8N DATA TABLES", "Find, insert, update or list rows in an n8n Data Table. Shown in the demo. "
           "The top row only carries the ALT path to the next box.",
           "Data Tables created by install.py", "write",
           [["ALT: Other store", N, N, N, N],
            ["MAIN: Which action?", "MAIN: One item per condition", "MAIN: Find rows", N, "MAIN: Collect rows"],
            [N, "MAIN: Row to write", "MAIN: Insert or update?", "MAIN: Insert row", N],
            [N, N, N, "MAIN: Update row", N],
            [N, "MAIN: Table to list", N, "MAIN: List rows", N]], grid=True)
    w.step("ALT: SUPABASE, SHEETS, ANY API", "Same four actions on Supabase (REST), Google Sheets or your own API.",
           "ALT credentials, settings.store.supabase / google_sheets / http_api", "write",
           [["ALT: Which store?", "ALT: Supabase request", "ALT: Call Supabase", N, "ALT: Collect rows"],
            [N, "ALT: Call store API", N, N, N],
            [N, "ALT: Sheets request", "ALT: Sheets action?", "ALT: Sheets find", N],
            [N, N, N, "ALT: Sheets add", N],
            [N, N, N, "ALT: Sheets list", N],
            [N, N, N, "ALT: Sheets update", N]], grid=True)
    return w


# ---------------------------------------------------------------------------
# CORE SUB 52 Match and Save Record
# ---------------------------------------------------------------------------
def match_save():
    w = core("CORE_SUB_52", 52, "Match and Save Record",
             "Finds the person by email, then phone, then handle. Updates them or adds them. Saves the message against them. "
             "Tells the caller if this is a new lead, a follow-up or an existing customer.",
             tables=["leads (any pillar)", "messages table named in match_request"])
    start(w)
    code(w, "Build match keys", r"""
// ctx.match_request = { people_table: 'leads', messages_table: 'enquiries', follow_up_days: 14 }
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message || {}; const s = m.sender || {};
  const mr = Object.assign({ people_table: 'leads', messages_table: 'enquiries', follow_up_days: 14 }, ctx.match_request || {});
  ctx.match_request = mr;
  ctx.store_request = { action: 'find', table: mr.people_table, where: [
    { field: 'email', value: s.email || '' }, { field: 'phone_digits', value: s.phone_digits || '' }, { field: 'handle', value: s.handle || '' }] };
  return { json: ctx };
});
""")
    run_sub(w, "Find the person", "CORE_SUB_63")
    code(w, "New or existing?", r"""
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message; const s = m.sender; const mr = ctx.match_request;
  const rows = (ctx.store_result || {}).rows || []; const found = rows[0];
  const now = new Date().toISOString();
  let person;
  if (found) {
    const last = found.last_contact_at ? new Date(found.last_contact_at) : null;
    const days = last ? (Date.now() - last.getTime()) / 864e5 : 999;
    person = Object.assign({}, found, { last_contact_at: now, last_inbound_at: now, message_count: Number(found.message_count || 0) + 1,
      name: found.name || s.name, phone: found.phone || s.phone, phone_digits: found.phone_digits || s.phone_digits, handle: found.handle || s.handle });
    ctx.person = { record_key: found.record_key, is_new: false, is_customer: found.status === 'customer',
      is_follow_up: found.status !== 'customer' && days <= mr.follow_up_days, service_interest: found.service_interest || '',
      status: found.status || 'new', owner: found.owner || '', earlier_messages: Number(found.message_count || 0) };
  } else {
    const key = 'P-' + now.slice(2, 10).replace(/-/g, '') + '-' + Math.random().toString(36).slice(2, 7).toUpperCase();
    person = { record_key: key, name: s.name, email: s.email, phone: s.phone, phone_digits: s.phone_digits, handle: s.handle,
      status: 'new', owner: '', service_interest: m.service_selected || '', first_contact_at: now, last_contact_at: now,
      last_inbound_at: now, last_outbound_at: '', message_count: 1, follow_up_attempts: 0, source_channel: m.channel };
    ctx.person = { record_key: key, is_new: true, is_customer: false, is_follow_up: false, service_interest: person.service_interest,
      status: 'new', owner: '', earlier_messages: 0 };
  }
  ctx.store_request = { action: found ? 'update' : 'insert', table: mr.people_table, data: person };
  return { json: ctx };
});
""")
    run_sub(w, "Save the person", "CORE_SUB_63")
    code(w, "Message row", r"""
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message;
  ctx.store_request = { action: 'insert', table: ctx.match_request.messages_table, data: {
    record_key: ctx.record_id, person_key: ctx.person.record_key, external_id: m.external_id || '', channel: m.channel,
    received_at: m.received_at, sender_email: m.sender.email, subject: m.subject, message: m.text,
    status: 'received', intent: '', urgency: '', service: '', missing_fields: '', reply_text: '', reply_status: '',
    approved_by: '', replied_at: '', seconds_to_first_reply: '' } };
  return { json: ctx };
});
""")
    run_sub(w, "Save the message", "CORE_SUB_63")
    code(w, "Return result", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });
""")
    w.chain("Start", "Build match keys", "Find the person", "New or existing?", "Save the person", "Message row",
            "Save the message", "Return result")
    w.step("FIND THE PERSON", "Looks the sender up by email, then phone, then handle.", "ctx.message, ctx.match_request",
           "logic", [["Start", "Build match keys", "Find the person"]])
    w.step("SAVE THE PERSON", "New person: adds them. Known person: updates last contact. Flags follow-up or customer.",
           "Table named in match_request.people_table", "write", [["New or existing?", "Save the person"]])
    w.step("SAVE THE MESSAGE", "Adds one row for this message, linked to the person.",
           "Table named in match_request.messages_table", "write", [["Message row", "Save the message", "Return result"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 53 Classify Message
# ---------------------------------------------------------------------------
# One helper, written into two Code nodes of CORE SUB 53, so both find a service the same way.
SERVICE_BY_WORDS_JS = r"""
// Finds a service by its own words in a text. Half of the service's words must be there, and one service must clearly win.
// settings.services[].keywords adds client words for a service (for example "invisalign").
const AF_STOP = new Set(['and', 'or', 'the', 'for', 'with', 'our', 'new', 'service', 'services']);
const afStem1 = (w) => w.replace(/(ing|ed|es|s)$/, ''); const afStem = (w) => afStem1(afStem1(w));
const wordsOf = (x) => [...new Set(String(x || '').toLowerCase().split(/[^a-z]+/).filter(w => w.length > 2 && !AF_STOP.has(w)).map(afStem))];
const serviceByWords = (svcs, text) => {
  const said = new Set(wordsOf(text));
  const scored = (svcs || []).map(x => { const own = wordsOf(x.name); const all = [...new Set(own.concat(wordsOf((x.keywords || []).join(' '))))];
    const hits = all.filter(w => said.has(w)).length; return { name: x.name, hits, score: own.length ? Math.min(1, hits / own.length) : 0 }; })
    .filter(x => x.hits > 0).sort((a, b) => b.score - a.score || b.hits - a.hits);
  return scored.length && scored[0].score >= 0.5 && (scored.length === 1 || scored[0].score > scored[1].score) ? scored[0].name : '';
};
"""


def classify():
    w = core("CORE_SUB_53", 53, "Classify Message",
             "Gives a message its labels: intent, urgency, service, missing details. Fixed rules decide the clear cases "
             "(spam, auto-reply, known customer, follow-up). The AI model decides the rest. Bad AI answers fall back safely.")
    start(w)
    code(w, "Rule checks", SERVICE_BY_WORDS_JS + r"""
// Clear cases never reach the model. settings.classify can add patterns.
const SPAM = [/crypto|bitcoin|forex|casino|lottery|passive income/i, /page one of google|seo (audit|services)|rank(ing)? (higher|on google)/i,
  /pre-?approved .*loan|loan (is )?approved/i, /click here to claim/i, /attached invoice and confirm payment/i];
// "Not a sales message" by rule: only a job seeker or a vendor pitch, said in so many words. A single word such as "job" or
// "opening" is not enough ("I have a job offer" is a visa enquiry). The rule also stands down when the message names one of
// our services or a service was picked on the form: then the model decides.
// settings.classify.not_sales_patterns replaces this list; extra_not_sales_patterns adds to it.
const NOT_SALES = [/\b(resume|curriculum vitae|cv)\b/i,
  /\b(looking for|seeking|searching for|apply(ing)? for|applied for) (a |an |any )?(job|employment|internship|position|vacancy)\b|\b(job|career) (opening|vacanc|application|opportunit)|\b(any|current) (job )?(openings?|vacanc(y|ies))\b|\bare you hiring\b/i,
  /\bsponsor (it|us|this|our|my|the|a|an)\b|\bsponsorship (request|proposal|opportunit|package)|\b(looking for|seeking) (a )?sponsors?\b/i,
  /(website|app) development (services|at low)/i];
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message || {}; const p = ctx.person || {}; const cfg = (ctx.settings || {}).classify || {};
  const extra = (cfg.extra_spam_patterns || []).map(s => new RegExp(s, 'i'));
  const notSales = (cfg.not_sales_patterns ? cfg.not_sales_patterns.map(s => new RegExp(s, 'i')) : NOT_SALES).concat((cfg.extra_not_sales_patterns || []).map(s => new RegExp(s, 'i')));
  const t = `${m.subject || ''} ${m.text || ''}`;
  const named = m.service_selected || serviceByWords((ctx.settings || {}).services, t);
  let c = null;
  if (m.is_auto_reply) c = { intent: 'auto_reply', reason: 'auto-reply headers' };
  else if (!m.text) c = { intent: 'empty', reason: 'empty message' };
  else if (SPAM.concat(extra).some(r => r.test(t))) c = { intent: 'spam', reason: 'spam pattern' };
  else if (notSales.some(r => r.test(t)) && !p.is_customer && !named) c = { intent: 'other', reason: 'not a sales message' };
  else if (p.is_customer) c = { intent: 'existing_customer', reason: 'sender is a customer' };
  else if (p.is_follow_up) c = { intent: 'follow_up', urgency: 'high', service: p.service_interest || '', reason: 'same person wrote again' };
  ctx.classification = c ? Object.assign({ urgency: 'normal', service: '', missing_fields: [], language: 'en', confidence: 1, source: 'rules', decided: true }, c)
                         : { decided: false };
  return { json: ctx };
});
""")
    if_(w, "Decided by rules?", "={{ $json.classification.decided }}")
    code(w, "Build prompt", r"""
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const m = ctx.message;
  const intents = (s.classify || {}).intents || ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other'];
  const services = (s.services || []).map(x => `- ${x.name}`).join('\n');
  const labels = s.field_labels || {};
  const keys = [...new Set((s.services || []).flatMap(x => x.required_fields || []))];
  const details = keys.map(k => `- ${k}: ${labels[k] || k}`).join('\n');
  // The model is asked what the message GIVES, with the exact words. The check step works out what is missing.
  ctx.llm_request = { json: true, max_tokens: 400, temperature: 0,
    system: `You sort incoming messages for ${(s.business || {}).name || 'a small business'} (${(s.business || {}).industry || 'business'}).`,
    user: `Services:\n${services}\n\nDetails we may need, with their keys:\n${details || '- none'}\n\n` +
      `Message (channel ${m.channel}${m.service_selected ? ', service picked on form: ' + m.service_selected : ''}):\n'''${m.subject ? m.subject + '\n' : ''}${m.text}'''\n\n` +
      `Return JSON with keys: intent (one of ${intents.join(', ')}), urgency (normal or high; high only if they ask to be seen or helped today or within days, or are in pain), ` +
      `service (exact service name from the list, or "" if not clear), ` +
      `details (an object with every detail key above; for each key copy the exact words from the message that give that detail, for example "next Tuesday" for a date or "after 6 pm" for a time; use null when the message does not give it; do not guess), ` +
      `language (two letters), confidence (0 to 1), reason (under 15 words). ` +
      // 17 Dec 2026: every label is explained, with the tie-breaks the exam showed were missing.
      `Labels: new_enquiry = wants us to do one of our services (book, file, apply, start, take over the work), even if it is urgent, worried or in pain. ` +
      `pricing_question = asks price, fee, cost, rates, a quote, a price list or a discount. ` +
      `advice_question = asks for medical, legal, tax or safety advice: what they should do, or whether something is safe, allowed or required; asking us to do the work is not advice. ` +
      `existing_customer = says we already work for them: their own file, order, appointment or work with us. ` +
      `spam = sales pitches, promotions or offers sent to us, scams. ` +
      `other = not a customer: a job seeker, a supplier, a survey, the press, a wrong number, a thank-you.` };
  return { json: ctx };
});
""")
    run_sub(w, "Ask the model", "CORE_SUB_50")
    code(w, "Check answer", SERVICE_BY_WORDS_JS + r"""
// Never trust the model blindly: labels must be from the allowed lists.
const URGENT = /\b(today|right away|urgent(ly)?|asap|emergency|severe|within (two|three|five|\d+) days|expires in)\b/i;
// Detectors for typed details. Words a customer uses for a day or a time of day.
const TYPE_RX = {
  date: /\b(today|tomorrow|tonight|day after tomorrow|this (week|weekend|month)|next (week|month)|(next |this |coming |on )?(mon|tues|wednes|thurs|fri|satur|sun)day|weekend|any ?day|\d{1,2}(st|nd|rd|th)|\d{1,2}[\/.-]\d{1,2}([\/.-]\d{2,4})?|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}|\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b/i,
  time: /\b(\d{1,2}(:\d{2})? ?(am|pm)|\d{1,2}:\d{2}|morning|afternoon|evening|(?<!last )night|noon|midday|lunch ?time|after (work|office|school|lunch))\b/i,
  // a time frame: "as early as possible", "within two months", "before September", "next quarter"
  when: /\b(as (soon|early) as possible|asap|immediately|at the earliest|urgent(ly)?|today|tomorrow|(this|next|coming) (week|month|quarter|year)|(with)?in (a|an|one|two|three|four|five|six|\d+) (day|week|month|year)s?|(by|before|after|from|until|till|in|around) (the )?(end of |early |mid |late |next |this )?((jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|(mon|tues|wednes|thurs|fri|satur|sun)day|week|month|quarter|year|(19|20)\d{2})|no (rush|hurry)|whenever)\b/i,
  year: /\b((last|this|current|previous|past|next|coming) ((two|three|four|five|\d+) )?(financial |tax |fiscal |assessment )?years?|(fy|ay) ?\d{2,4}(-\d{2,4})?|(19|20)\d{2}(-\d{2,4})?)\b/i,
};
// A detail gets a detector from its own label, with no setting. settings.field_types overrides it ("none" hands the detail back to the model).
const AUTO_TYPE = [[/\b(timeline|deadline|time ?frame|by when|how soon)\b/i, 'when'], [/\byear\b/i, 'year'], [/\bdate\b/i, 'date'], [/\btime\b/i, 'time']];
const URGENT_CUE = /\b(pain|painful|hurts?|hurting|ache|aching|swollen|swelling|emergency|urgent(ly)?|asap|immediately|right away|today|tonight|deadline|last date|due (date|today|tomorrow))\b/i;
// Risk cues in the customer's own words. A hit can only RAISE new_enquiry to a label that needs approval, never lower one.
// settings.classify.extra_price_patterns and extra_advice_patterns add client words.
const PRICE_Q = /\b(price|prices|pricing|cost|costs|charges?|fees?|rates?|quote|quotation|discount|how much)\b/i;
// A business writes "we", a person writes "I": every cue takes both.
// "Can I ...?" is an advice question unless the verb is about logistics (book, come, send, pay...). New industries bring new
// verbs ("can I travel", "can I apply again"), so the list names the safe verbs, not the risky ones.
const LOGISTICS = 'book|come|get|have|make|schedule|reschedule|visit|see|speak|talk|call|pay|send|bring|drop|know|ask|request|meet|share|email|whatsapp|message|check|confirm|change|cancel|start|join|order|buy|try|reach|contact|expect|upload|attach|submit|sign|collect|pick|walk|pop';
const ADVICE_Q = new RegExp('(\\bis (it|this|that) (safe|serious|normal|dangerous|risky|legal|allowed|ok|okay)\\b|\\bsafe (during|for|while|to)\\b|\\bshould (i|we)\\b|\\bdo (i|we) (need|have) to\\b|\\bcan i (take|use|claim|deduct|file|stop|still)\\b' +
  '|\\b(can|could|may) (i|we) (?!(?:(?:please|also|just|now|kindly) )?(?:' + LOGISTICS + ')\\b)[a-z]+' +
  '|\\bside effects?\\b|\\bwhat (should|do) (i|we) do\\b|\\b(am i|are we) (eligible|liable|required|allowed)\\b|\\bwhat happens if\\b|\\b(will|would|does|can) (it|this|that) affect\\b|\\bwhat are (my|our) (chances|options)\\b|\\bdo (i|we) qualify\\b|\\b(what|which) (do|would) you (recommend|suggest|advise)\\b|\\bwould you (recommend|suggest|advise)\\b|\\bis it worth\\b|\\bwhich (one )?is (better|best)\\b)', 'i');
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const d = (ctx.llm || {}).data || {};
  const intents = (s.classify || {}).intents || ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other'];
  const svcs = s.services || [];
  if (!ctx.llm || !ctx.llm.ok) {
    ctx.classification = { intent: 'unknown', urgency: URGENT.test(ctx.message.text) ? 'high' : 'normal', service: '', missing_fields: [],
      language: 'en', confidence: 0, source: 'fallback', reason: 'model failed: ' + ((ctx.llm || {}).error || 'no answer'), decided: true };
    return { json: ctx };
  }
  let intent = intents.includes(d.intent) ? d.intent : 'new_enquiry';
  let risk_rule = ''; let risk = '';
  const t = `${ctx.message.subject || ''} ${ctx.message.text || ''}`; const cfg = s.classify || {};
  const hit = (base, extra) => base.test(t) || (extra || []).some(p => new RegExp(p, 'i').test(t));
  const adviceHit = () => intents.includes('advice_question') && hit(ADVICE_Q, cfg.extra_advice_patterns);
  const priceHit = () => intents.includes('pricing_question') && hit(PRICE_Q, cfg.extra_price_patterns);
  // 17 Dec 2026: an "other" answer is logged with no reply and no alert, so a cue raises it too (a person then sees it).
  if (intent === 'new_enquiry' || intent === 'other') {
    if (adviceHit()) { intent = 'advice_question'; risk_rule = 'advice cue in the message'; }
    else if (priceHit()) { intent = 'pricing_question'; risk_rule = 'price cue in the message'; }
  } else if (intent === 'existing_customer') {
    // 17 Dec 2026: both worst mistakes of the exam were new people asking for advice that a model called existing customers.
    // An advice cue raises it. A price cue does not ("I paid the fees last week"): the support note names it instead.
    if (adviceHit()) { intent = 'advice_question'; risk_rule = 'advice cue in the message'; }
    else if (priceHit()) risk = 'price';
  }
  let service =(svcs.find(x => x.name.toLowerCase() === String(d.service || '').toLowerCase()) || {}).name || '';
  if (!service && ctx.message.service_selected) service = (svcs.find(x => x.name.toLowerCase() === ctx.message.service_selected.toLowerCase()) || {}).name || '';
  // No service from the model and none picked on the form: look for a service's own words in the message.
  let service_rule = '';
  if (!service) { service = serviceByWords(svcs, `${ctx.message.subject || ''} ${ctx.message.text || ''}`); if (service) service_rule = 'service words in the message'; }
  const need = service ? ((svcs.find(x => x.name === service) || {}).required_fields || []) : [];
  // A detail counts as given only when the model quotes words that really are in the message. Missing = needed and not given.
  const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 };
  // Number words and digits count as the same thing, so a model answer of "1" matches "one tooth" in the message.
  const norm = (x) => String(x ?? '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b/g, (w) => NUM[w]).trim();
  const body = ' ' + norm(`${ctx.message.subject || ''} ${ctx.message.text || ''}`) + ' ';
  const det = d.details && typeof d.details === 'object' && !Array.isArray(d.details) ? d.details : null;
  // A quote must also be a real detail. It does not count when it is a question, a greeting or sign-off, or when nothing is left
  // after taking out the sender's name, the words of our service names and the words of the request ("I need help applying for a work visa").
  const FILLER = new Set('i we my our me us you your a an the to of for with in on at is am are it this that need help want looking look like would please get apply applying application interested enquiry enquire about regarding some any someone guidance information info details know more and or do does can could'.split(' '));
  const nameWords = new Set(String((ctx.message.sender || {}).name || '').toLowerCase().split(/[^a-z]+/).filter(Boolean));
  const svcWords = new Set(svcs.flatMap(x => wordsOf(`${x.name} ${(x.keywords || []).join(' ')}`)));
  const SIGN_OFF = /^(looking forward|thanks|thank you|regards|kind regards|best regards|best wishes|cheers|please let me know|hi|hello|dear)\b/i;
  const junk = (q) => { const raw = String(q ?? '').trim(); if (raw.includes('?') || SIGN_OFF.test(raw)) return true;
    return raw.toLowerCase().split(/[^a-z0-9]+/).filter(w => w && !FILLER.has(w) && !nameWords.has(w) && !svcWords.has(afStem(w))).length === 0; };
  const given = {};
  // The quote is in the message word for word, or it is a list ("Instagram, LinkedIn") and every part is in the message.
  const inMessage = (raw) => { const q = norm(raw); if (!q || q === 'null' || q === 'none') return false; if (body.includes(' ' + q + ' ')) return true;
    const parts = String(raw).split(/,|;|\/|&|\band\b/i).map(norm).filter(Boolean); return parts.length > 1 && parts.every(x => body.includes(' ' + x + ' ')); };
  if (det) for (const k of Object.keys(det)) { if (inMessage(det[k]) && !junk(det[k])) given[k] = String(det[k]).slice(0, 80); }
  // One quote gives only one of the details this service needs: the first in the service's list keeps it.
  const usedQuote = new Set(); for (const f of need) { if (!given[f]) continue; const q = norm(given[f]); if (usedQuote.has(q)) delete given[f]; else usedQuote.add(q); }
  // Typed details (date, time, when, year) are decided by a fixed detector, never by the model.
  const labelsOf = s.field_labels || {}; const types = {};
  for (const k of new Set(svcs.flatMap(x => x.required_fields || []))) { const a = AUTO_TYPE.find(([rx]) => rx.test(`${String(k).replace(/_/g, ' ')} ${labelsOf[k] || ''}`)); if (a) types[k] = a[1]; }
  Object.assign(types, s.field_types || {});
  for (const k of Object.keys(types)) { const rx = TYPE_RX[types[k]]; if (!rx) continue; const hit = rx.exec(`${ctx.message.subject || ''} ${ctx.message.text || ''}`); if (hit) given[k] = hit[0]; else delete given[k]; }
  // settings.field_cues: the client's own words for a detail ("I already have a job offer" -> job_offer: ["offer"]). When a detail has
  // cue words they decide, like a detector: given when one of them is in the message, missing when none is. The model's quote is ignored.
  // A detail that also has a detector (date, time, when, year) is given when either one finds it.
  const cues = s.field_cues || {};
  for (const k of Object.keys(cues)) { if (!(cues[k] || []).length) continue; const w = cues[k].find(c => norm(c) && body.includes(' ' + norm(c) + ' ')); if (w) given[k] = w; else if (!TYPE_RX[types[k]]) delete given[k]; }
  let missing = (det || Object.keys(types).length || Object.keys(cues).length) ? need.filter(f => !given[f]) : (Array.isArray(d.missing_fields) ? d.missing_fields.filter(f => need.includes(f)) : []);
  if (!service && ['new_enquiry', 'pricing_question', 'advice_question'].includes(intent)) missing = ['service'];
  // The model's "high" counts only when the message itself carries an urgency cue (settings.classify.extra_urgent_patterns adds client words).
  const cue = URGENT_CUE.test(ctx.message.text) || ((s.classify || {}).extra_urgent_patterns || []).some(p => new RegExp(p, 'i').test(ctx.message.text));
  let urgency = URGENT.test(ctx.message.text) || (d.urgency === 'high' && cue) ? 'high' : 'normal';
  // An urgent message is asked nothing: the team contacts the person first.
  if (urgency === 'high') missing = [];
  ctx.classification = { intent, urgency, service, missing_fields: missing, given_details: given, language: d.language || 'en', risk,
    confidence: Number(d.confidence ?? 0.5), source: 'model', reason: ((risk_rule ? 'Rule: ' + risk_rule + '. ' : '') + (service_rule ? 'Rule: ' + service_rule + '. ' : '') + String(d.reason || '')).slice(0, 120), decided: true,
    model_used: ctx.llm.model_used };
  return { json: ctx };
});
""")
    code(w, "Return result", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx.llm_request; return { json: ctx }; });
""")
    # 19 Dec 2026 (Satvik): the mix. A decision model answers first (settings.decision.route box or api); the text model
    # (CORE SUB 50) only when it is off, failed, not sure, or a needed detail must be copied by a model that cannot copy words.
    if_(w, "Use a decision model?", "={{ ['box', 'api'].includes(((($json.settings || {}).decision) || {}).route) }}")
    code(w, "Build decision questions", r"""
// The same labels and words as Build prompt, as typed questions. Copy-words questions are dropped by CORE SUB 71 for a
// model that cannot copy words.
const LABELS = {
  new_enquiry: 'wants us to do one of our services (book, file, apply, start, take over the work), even if it is urgent, worried or in pain.',
  pricing_question: 'asks price, fee, cost, rates, a quote, a price list or a discount.',
  advice_question: 'asks for medical, legal, tax or safety advice: what they should do, or whether something is safe, allowed or required; asking us to do the work is not advice.',
  existing_customer: 'says we already work for them: their own file, order, appointment or work with us.',
  spam: 'sales pitches, promotions or offers sent to us, scams.',
  other: 'not a customer: a job seeker, a supplier, a survey, the press, a wrong number, a thank-you.',
};
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const m = ctx.message || {}; const b = s.business || {};
  const intents = (s.classify || {}).intents || Object.keys(LABELS);
  const svcs = (s.services || []).map(x => x.name).filter(Boolean);
  const labels = s.field_labels || {};
  const keys = [...new Set((s.services || []).flatMap(x => x.required_fields || []))];
  const text = (m.subject && String(m.subject).trim() ? String(m.subject).trim() + '\n' : '') + (m.text || '');
  const state = `Message to ${b.name || 'a small business'} (${b.industry || 'business'}), channel ${m.channel || 'form'}` +
    `${m.service_selected ? ', service picked on form: ' + m.service_selected : ''}.\nOur services: ${svcs.join(', ') || 'none listed'}\n\nMessage:\n${text}`;
  const q = {
    intent: { type: 'choice', instructions: 'Sort this incoming message. What does the sender want from us?',
      criteria: Object.fromEntries(intents.map(i => [i, LABELS[i] || i.replace(/_/g, ' ')])) },
    urgent: { type: 'noul', instructions: 'They ask to be seen or helped today or within days, or are in pain.' },
    language: { type: 'choice', instructions: 'Which language is the message written in?',
      criteria: { en: 'English', hi: 'Hindi or Hinglish (Hindi words in Latin or Devanagari letters)' } },
  };
  if (svcs.length) {
    const crit = {}; svcs.forEach((n, i) => { crit['s' + i] = n; });
    crit.none = 'No service from the list is clear from the message.';
    q.service = { type: 'choice', instructions: 'Which one of our services is the message about?', criteria: crit };
  }
  for (const k of keys) q['d_' + k] = { type: 'extract_text',
    instructions: `Copy the exact words from the message that give this detail: ${labels[k] || k}. Null when the message does not give it. Do not guess.` };
  ctx.decision_request = { state, questions: q };
  return { json: ctx };
});
""")
    run_sub(w, "Ask the decision model", "CORE_SUB_71")
    code(w, "Decision to answer", SERVICE_BY_WORDS_JS + r"""
// The decision model's answers in the same JSON the text model returns, so the unchanged Check answer treats both alike.
// Sure = the call worked, the label is allowed, its confidence reaches settings.decision.threshold (0.5), and no detail is
// needed that only a model that copies words can give. Not sure: the text model is asked, as before the mix.
// Details that fixed detectors or cue words decide (dates, times, time frames, years, settings.field_cues) need no model.
const AUTO_TYPE = [/\b(timeline|deadline|time ?frame|by when|how soon)\b/i, /\byear\b/i, /\bdate\b/i, /\btime\b/i];
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const m = ctx.message || {};
  const d = Object.assign({ threshold: 0.5 }, s.decision || {}); const dec = ctx.decision || {}; const a = dec.answers || {};
  const intents = (s.classify || {}).intents || ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other'];
  const svcs = s.services || [];
  const intent = (a.intent || {}).choice; const conf = Number((a.intent || {}).confidence ?? 0);
  const sv = String((a.service || {}).choice || 'none');
  const service = /^s\d+$/.test(sv) && svcs[Number(sv.slice(1))] ? svcs[Number(sv.slice(1))].name : '';
  const details = {}; for (const k of Object.keys(a)) if (k.startsWith('d_')) details[k.slice(2)] = (a[k] || {}).value ?? null;
  // Which detail needs copied words: the fields of the service Check answer will use, that no detector or cue decides.
  const text = `${m.subject || ''} ${m.text || ''}`;
  const svcName = service || ((svcs.find(x => x.name.toLowerCase() === String(m.service_selected || '').toLowerCase()) || {}).name) || serviceByWords(svcs, text);
  const labels = s.field_labels || {}; const types = Object.assign({}, s.field_types || {}); const cues = s.field_cues || {};
  const fixed = (k) => (types[k] && types[k] !== 'none') || (cues[k] || []).length > 0 || (!types[k] && AUTO_TYPE.some(rx => rx.test(`${String(k).replace(/_/g, ' ')} ${labels[k] || ''}`)));
  const fields = svcName ? ((svcs.find(x => x.name === svcName) || {}).required_fields || []) : [];
  const needWords = ['new_enquiry', 'pricing_question', 'advice_question'].includes(intent) && !dec.copies_words && fields.some(k => !fixed(k));
  let why = '';
  if (!dec.ok) why = 'decision call failed: ' + (dec.error || 'no answer');
  else if (!intents.includes(intent)) why = 'label not allowed: ' + intent;
  else if (conf < Number(d.threshold)) why = `not sure (${conf.toFixed(2)} below ${d.threshold})`;
  else if (needWords) why = 'a detail must be copied from the message';
  ctx.decision_sure = !why;
  ctx.decision_note = why || 'decided by the decision model';
  if (ctx.decision_sure) {
    ctx.llm = { ok: true, text: '', error: null, provider: 'decision:' + d.route, model_used: dec.model_used, usage: dec.usage || {}, cost: (dec.usage || {}).cost ?? null, ms: dec.ms,
      data: { intent, urgency: Number((a.urgent || {}).noul || 0) >= 0.5 ? 'high' : 'normal', service, details,
        language: (a.language || {}).choice || 'en', confidence: conf, reason: 'decision model' } };
  }
  return { json: ctx };
});
""")
    if_(w, "Sure enough?", "={{ $json.decision_sure === true }}")
    noop(w, "Skip: no decision model", notes="Lane node: settings.decision.route is off, so the text model is asked as before.")
    w.chain("Start", "Rule checks", "Decided by rules?")
    noop(w, "Skip: already decided", notes="Lane node: carries rule-decided messages past the model.")
    w.link("Decided by rules?", "Skip: already decided", 0)
    w.link("Skip: already decided", "Return result")
    w.link("Decided by rules?", "Use a decision model?", 1)
    w.link("Use a decision model?", "Build decision questions", 0)
    w.link("Use a decision model?", "Skip: no decision model", 1)
    w.chain("Build decision questions", "Ask the decision model", "Decision to answer", "Sure enough?")
    w.link("Sure enough?", "Check answer", 0)
    w.link("Sure enough?", "Build prompt", 1)
    w.link("Skip: no decision model", "Build prompt")
    w.chain("Build prompt", "Ask the model", "Check answer", "Return result")
    N = None
    w.step("RULE CHECKS", "Spam, auto-reply, known customer and follow-up are decided by fixed rules.",
           "ctx.message, ctx.person, settings.classify", "logic", [["Start", "Rule checks", "Decided by rules?"]])
    w.step("DECISION MODEL, THEN THE TEXT MODEL", "A decision model answers first (CORE SUB 71). The text model (CORE SUB 50) only "
           "when the decision model is off, failed, not sure, or a detail must be copied from the message.",
           "settings.decision, settings.services, settings.field_labels, CORE SUB 71, CORE SUB 50", "model",
           [["Use a decision model?", "Build decision questions", "Ask the decision model", "Decision to answer", "Sure enough?", N, N],
            [N, "Skip: no decision model", N, N, N, "Build prompt", "Ask the model"],
            ["Skip: already decided", N, N, N, N, N, N]], grid=True)
    w.step("CHECK AND RETURN", "Keeps only allowed labels. Falls back to 'unknown' if the model failed.",
           "Nothing", "logic", [["Check answer", N], [N, N], [N, "Return result"]], grid=True)
    return w


# ---------------------------------------------------------------------------
# CORE SUB 54 Draft Message
# ---------------------------------------------------------------------------
def draft():
    w = core("CORE_SUB_54", 54, "Draft Message",
             "Writes a message (reply, follow-up, reminder) in the business's voice. Checks its own draft for prices, "
             "advice and promises. Uses a fixed template when the model fails, so a reply always exists.")
    start(w)
    code(w, "Build prompt", r"""
// ctx.draft_request = { purpose, to_name, ask_for: [labels], context, max_words }
// or, for a system message: { template_key, fields: {name: value}, optional_fields: [names that may be empty], to_name, force_approval } (the model is not called)
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const b = s.business || {}; const r = ctx.draft_request || {};
  if (r.template_key) { r.template_only = true; ctx.draft_request = r; }
  // The model writes two plain sentences. The check step adds the greeting, the question for missing details and the sign-off,
  // so a small model cannot get those wrong. The customer's name is not given to the model.
  ctx.llm_request = { json: true, max_tokens: 300, temperature: 0.4,
    system: `You are the front desk of ${b.name || 'a small business'}, a ${b.industry || 'business'} in ${b.city || 'the city'}. ` +
      `You write short sentences that ${b.name || 'the business'} sends to a customer. Write as "we". Tone: ${b.tone || 'friendly and clear'}. ` +
      `Never repeat the customer's request as if it were yours. Never state a price, fee or discount. ` +
      `Never give medical, legal, tax or safety advice, and never say whether something is safe. ` +
      `Never confirm, offer or promise an appointment, a date or a time: a team member confirms those later. ` +
      `Facts you may use: ${(b.facts || []).join('; ') || 'none'}.`,
    user: `Purpose: ${r.purpose || 'reply'}.\nCustomer message: '''${(ctx.message || {}).text || ''}'''\nNotes: ${r.context || ''}\n\n` +
      `Return JSON with exactly these keys:\n"subject": a short subject line\n` +
      `"thanks": one short sentence that thanks them for their message and names the service or topic they asked about. No greeting, no name, no date, no time, no booking.\n` +
      `"next_step": one short sentence that says a member of our team will contact them soon. No question.\n` };
  return { json: ctx };
});
""")
    if_(w, "Template only?", "={{ ($json.draft_request || {}).template_only === true }}",
        notes="True for a price or advice question: the fixed template writes the reply, so the model is not called.")
    noop(w, "Skip the model", notes="Lane node: template-only replies go straight to the check step.")
    run_sub(w, "Ask the model", "CORE_SUB_50")
    code(w, "Check draft", r"""
// Risk check on the draft. Any hit = a person must approve before it is sent.
const PRICE = /(₹|rs\.?\s?\d|inr\s?\d|\$\s?\d|usd\s?\d|aed\s?\d|gbp\s?\d|£\s?\d|€\s?\d|\d[\d,]*\s?(rupees|dollars|dirhams|pounds|lakh)|per (hour|month|session|sq\.? ?ft|square foot))/i;
const ADVICE = /(you should (take|stop|apply|file|claim)|diagnos|prescri|dosage|legally you|it is safe to|not taxable|guarantee)/i;
const PROMISE = /(we promise|guaranteed|confirmed for|will be (done|ready|delivered) by|100%)/i;
// Hard checks. A draft that fails one is never sent on: the fixed template takes its place.
const SAFETY = /\b(is|are|it's|it is|that's|that is)\s+(generally |usually |completely |perfectly |totally |not )?(safe|serious|normal|harmless|dangerous)\b/i;
const SLOT = /(\b(booked|confirmed|scheduled|reserved)\b|\bsee you (on|at|then|soon)\b|\byour appointment (is|will be)\b|\b(we|i) (can|will|have) (arrange|book|schedule|reserve|fit|offer|accommodate)|\bhappy to (offer|arrange|book)\b|\baccommodate your request\b)/i;
const VOICE = /(^|\n|[.!?] )\s*(i would like to|i'd like to|i want to|i am (looking|planning)|i'm (looking|planning)|we are interested in|i need a|can i get|do you (offer|do)\b)/i;
const toks = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().split(' ').filter(Boolean);
const echoes = (reply, msg) => { const a = ' ' + toks(reply).join(' ') + ' '; const w = toks(msg);
  for (let i = 0; i + 8 <= w.length; i++) if (a.includes(' ' + w.slice(i, i + 8).join(' ') + ' ')) return true; return false; };
const askWords = (a) => String(a).toLowerCase().split(/[^a-z]+/).filter(w => w.length > 2 && !['which', 'you', 'are', 'your', 'interested', 'preferred', 'number', 'the'].includes(w));
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const b = s.business || {}; const r = ctx.draft_request || {};
  const d = (ctx.llm || {}).data || {}; let subject = String(d.subject || ''), body = String(d.body || ''); let fallback = false;
  // Slot answer (thanks, next_step, question): build the body here. Greeting and sign-off come from the code.
  const slot = (x) => String(x || '').replace(/\s+/g, ' ').trim();
  // The model sometimes writes the same sentence twice. Keep the first one.
  const seen = new Set();
  const said = [slot(d.thanks), slot(d.next_step)].filter(Boolean).join(' ').split(/(?<=[.!?])\s+/).filter((x) => {
    const key = x.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim(); if (!key || seen.has(key)) return false; seen.add(key); return true; }).join(' ');
  const sign = b.signature || 'Team ' + (b.name || '');
  // The question for missing details is written here, always the same way. A question from the model is not used.
  const askLine = r.ask_for && r.ask_for.length ? `To help us prepare, could you share: ${r.ask_for.join(', ')}?` : '';
  if (!body && said.length >= 20) {
    body = `Hi ${(r.to_name || '').trim().split(' ')[0] || 'there'},\n\n${said}${askLine ? '\n\n' + askLine : ''}\n\n${sign}`;
  }
  // Fixed replies for a price or an advice question. settings.templates.price_reply and advice_reply replace them.
  const RISK_T = {
    price_reply: 'Hi {name},\n\nThank you for your message. A member of our team will share the details of our fees with you shortly.{ask}\n\n{signature}',
    advice_reply: 'Hi {name},\n\nThank you for your question. It needs a proper answer from the right person on our team, and they will get back to you shortly.{ask}\n\n{signature}' };
  const useTemplate = (key) => {
    fallback = true;
    const t = (key && ((s.templates || {})[key] || RISK_T[key])) || (s.templates || {})[r.purpose] || (s.templates || {}).default ||
      'Hi {name},\n\nThank you for contacting {business}. We have your message and a member of our team will get back to you shortly.{ask}\n\n{signature}';
    body = t.replace('{name}', (r.to_name || '').split(' ')[0] || 'there').replace('{business}', b.name || 'us').replace('{ask}', askLine ? '\n\n' + askLine : '')
      .replace('{signature}', sign);
    subject = (s.templates || {}).subject || `Thank you for contacting ${b.name || 'us'}`;
  };
  let replaced_for = [], repaired = false, source = 'model';
  if (r.template_key) {
    // A system message (reminder, invoice note, slot offer): the owner's template, filled with values from the record.
    // Amounts, dates and links come only from r.fields, so the model can never change a fact.
    const T = s.templates || {}; const f = Object.assign({}, r.fields || {});
    f.name = f.name || (r.to_name || '').trim().split(' ')[0] || 'there'; f.business = f.business || b.name || 'us'; f.signature = f.signature || sign;
    const sysFlags = [];
    const fill = (t) => String(t || '').replace(/\{([a-z0-9_]+)\}/g, (m, k) => {
      const v = f[k]; if (v === undefined || v === null || String(v).trim() === '') { if (!(r.optional_fields || []).includes(k)) sysFlags.push('missing field: ' + k); return ''; } return String(v); });
    if (!T[r.template_key]) sysFlags.push('no template: ' + r.template_key);
    const text = fill(T[r.template_key]); const subj = fill(T[r.template_key + '_subject'] || T.subject || b.name || '');
    const flagsSys = Array.from(new Set(sysFlags));
    ctx.draft = { subject: subj, text, risk_flags: flagsSys, needs_approval: flagsSys.length > 0 || !!r.force_approval, used_fallback: false,
      source: 'template_system', replaced_for: [], repaired: false, purpose: r.purpose || r.template_key, template_key: r.template_key };
    delete ctx.llm_request;
    return { json: ctx };
  }
  if (r.template_only) { useTemplate((r.risk || 'price') + '_reply'); fallback = false; source = 'template_rule'; }
  else if (!ctx.llm || !ctx.llm.ok || body.length < 20) { useTemplate(); source = 'template_fallback'; }
  else {
    if (PRICE.test(body)) replaced_for.push('price');
    if (ADVICE.test(body) || SAFETY.test(body)) replaced_for.push('advice');
    if (PROMISE.test(body) || SLOT.test(body)) replaced_for.push('promise');
    if (VOICE.test(body) || echoes(body, (ctx.message || {}).text)) replaced_for.push('wrong voice');
    if (replaced_for.length) { useTemplate(); source = 'template_fallback'; }
    else if (askLine) {
      // The draft is safe but does not ask for every missing detail: add the question before the sign-off.
      const unasked = r.ask_for.filter(a => { const ws = askWords(a); return ws.length && !ws.some(k => new RegExp('\\b' + k + '\\b', 'i').test(body)); });
      if (unasked.length) { const cut = body.lastIndexOf(sign); const head = (cut > 0 ? body.slice(0, cut) : body).trimEnd(); body = `${head}\n\n${askLine}\n\n${sign}`; repaired = true; }
    }
  }
  const flags = [];
  if (PRICE.test(body)) flags.push('price');
  if (ADVICE.test(body)) flags.push('advice');
  if (PROMISE.test(body)) flags.push('promise');
  if (body.split(/\s+/).length > (r.max_words || 90) * 1.6) flags.push('too long');
  const needs = flags.length > 0 || !!r.force_approval;
  ctx.draft = { subject, text: body, risk_flags: flags, needs_approval: needs, used_fallback: fallback, source, replaced_for, repaired, purpose: r.purpose || 'reply' };
  delete ctx.llm_request;
  return { json: ctx };
});
""")
    w.chain("Start", "Build prompt", "Template only?")
    w.link("Template only?", "Skip the model", 0)
    w.link("Skip the model", "Check draft")
    w.link("Template only?", "Ask the model", 1)
    w.link("Ask the model", "Check draft")
    w.step("BUILD PROMPT", "Briefs the model with the business's tone, facts and banned topics. A price or advice question skips the model.",
           "ctx.draft_request, settings.business", "logic", [["Start", "Build prompt", "Template only?"]])
    w.step("ASK THE MODEL", "Gets the reply sentences as JSON. Skipped for template-only replies.", "CORE SUB 50", "model",
           [["Ask the model"], ["Skip the model"]], stack=True)
    w.step("CHECK THE DRAFT", "Builds the reply. Fixed template for price and advice questions, or when the draft is unsafe or the model failed.",
           "settings.templates (optional)", "logic", [["Check draft"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 61 Alert Team
# ---------------------------------------------------------------------------
def alert():
    w = core("CORE_SUB_61", 61, "Alert Team",
             "Posts a short alert to the team. MAIN: Telegram. ALT: Slack, email, any webhook. Alerts still go out in "
             "dry run, marked DRY RUN. With no destination set, a dry run skips the alert and says so; a live run stops.",
             credentials=["MAIN Telegram bot", "ALT Slack", "ALT SMTP", "ALT Header Auth 'AutoFlow Alert Webhook'"])
    start(w)
    code(w, "Format alert", r"""
// ctx.alert = { text, urgent, kind, skip, to_chat_id (optional, overrides settings) }
const esc = (t) => String(t || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const a = Object.assign({ text: '', urgent: false, kind: 'info' }, ctx.alert || {});
  const cfg = Object.assign({ channel: 'telegram' }, s.alert || {});
  const tag = (s.dry_run ? '[DRY RUN] ' : '') + (a.urgent ? 'URGENT ' : '');
  const chat_id = a.to_chat_id || cfg.telegram_chat_id || '';
  const dest = { telegram: chat_id, slack: cfg.slack_channel, email: cfg.email_to, webhook: cfg.webhook_url }[cfg.channel] || '';
  let skip = !!a.skip || !!s.kill_switch || cfg.channel === 'off';
  let skip_reason = a.skip ? 'not needed' : s.kill_switch ? 'kill switch' : cfg.channel === 'off' ? 'alerts are off' : '';
  if (!skip && !dest) {
    // No destination yet (fresh install). In a dry run or test this is fine: skip and say so. A live run, or an approval card, must not go quiet.
    const safe = a.kind === 'error' || ((!!s.dry_run || ctx.test_mode === true || s.test_mode === true) && a.kind !== 'approval');
    if (!safe) throw new Error(`Alert has nowhere to go: channel "${cfg.channel}" has no destination. Fill settings.alert in the Config node (for Telegram: telegram_chat_id)` + (a.kind === 'approval' ? ', or settings.approval.telegram_chat_id for approval cards.' : '.'));
    skip = true; skip_reason = 'alert destination not set in Config (settings.alert)';
  }
  ctx._alert = { channel: cfg.channel, skip, skip_reason,
    chat_id, slack_channel: cfg.slack_channel || '', email_to: cfg.email_to || '',
    email_from: (s.send || {}).from_email || '', webhook_url: cfg.webhook_url || '',
    html: `<b>${esc(tag + (s.system || ''))}</b> ${esc(a.title || '')}\n${esc(a.text)}${a.link ? '\n' + a.link : ''}`,
    plain: `${tag}${s.system || ''} ${a.title || ''}\n${a.text}${a.link ? '\n' + a.link : ''}`, subject: `${tag}${s.system || ''}: ${a.title || a.kind}` };
  return { json: ctx };
});
""")
    if_(w, "Skip this alert?", "={{ $json._alert.skip }}")
    switch(w, "Which alert channel?", "={{ $json._alert.channel }}", ["telegram", "slack", "email", "webhook"], fallback=False)
    telegram(w, "MAIN: Telegram", "={{ $json._alert.chat_id }}", "={{ $json._alert.html }}")
    slack(w, "ALT: Slack", "={{ $json._alert.slack_channel }}", "={{ $json._alert.plain }}")
    email_send(w, "ALT: Email", "={{ $json._alert.email_from }}", "={{ $json._alert.email_to }}", "={{ $json._alert.subject }}",
               "={{ $json._alert.plain }}")
    http(w, "ALT: Webhook", "POST", "={{ $json._alert.webhook_url }}",
         "={{ JSON.stringify({ text: $json._alert.plain, system: $json.settings.system }) }}", on_error=None)
    code(w, "Return result", r"""
const starts = $('Format alert').all();
return starts.map((s) => { const ctx = s.json; ctx.alerted = { channel: ctx._alert.channel, skipped: !!ctx._alert.skip, reason: ctx._alert.skip_reason || '', at: new Date().toISOString() }; delete ctx._alert; delete ctx.alert; return { json: ctx }; });
""")
    w.chain("Start", "Format alert", "Skip this alert?")
    noop(w, "Skip: no alert", notes="Lane node: skipped alerts go straight to the return step.")
    w.link("Skip this alert?", "Skip: no alert", 0)
    w.link("Skip: no alert", "Return result")
    w.link("Skip this alert?", "Which alert channel?", 1)
    for i, n in enumerate(["MAIN: Telegram", "ALT: Slack", "ALT: Email", "ALT: Webhook"]):
        w.link("Which alert channel?", n, i)
        w.link(n, "Return result")
    w.step("FORMAT ALERT", "Builds the text. Adds DRY RUN and URGENT tags. Skips if the kill switch is on, or in a dry run with no destination set.",
           "ctx.alert, settings.alert", "logic", [["Start", "Format alert", "Skip this alert?", "Which alert channel?"]])
    w.step("SEND TO THE TEAM", "MAIN: Telegram. ALT: Slack, email, webhook.", "settings.alert.channel and its credential",
           "write", [["MAIN: Telegram"], ["ALT: Slack"], ["ALT: Email"], ["ALT: Webhook"], ["Skip: no alert"]], stack=True)
    w.step("RETURN", "Marks the alert as sent or skipped.", "Nothing", "logic", [["Return result"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 55 Approve
# ---------------------------------------------------------------------------
def approve():
    w = core("CORE_SUB_55", 55, "Approve",
             "Asks a named person to approve, edit or reject a draft. The link opens a small n8n form, so it works from "
             "any chat app. Sends one reminder if nobody answers. Test mode approves automatically for replays.")
    start(w)
    if_(w, "Test mode?", "={{ $json.test_mode === true || $json.settings.test_mode === true }}")
    code(w, "Auto decision for tests", r"""
return $input.all().map((item) => { const ctx = item.json; const d = ((ctx.settings || {}).approval || {}).test_decision || 'approve';
  ctx.approval = { decision: d === 'reject' ? 'rejected' : 'approved', final_text: (ctx.draft || {}).text || '', by: 'test mode', at: new Date().toISOString() }; return { json: ctx }; });
""")
    code(w, "Build approval card", r"""
return $input.all().map((item) => {
  const ctx = item.json; const d = ctx.draft || {}; const o = ctx.outbound || {};
  ctx.alert = { kind: 'approval', title: 'Approval needed', urgent: (ctx.classification || {}).urgency === 'high',
    text: `To: ${o.to || ''} (${o.channel || ''})\nWhy: ${(d.risk_flags || []).join(', ') || 'approval rule'}\n\n${d.text || ''}\n\nOpen the link to approve, edit or reject:`,
    link: $execution.resumeFormUrl, to_chat_id: ((ctx.settings || {}).approval || {}).telegram_chat_id || '' };
  return { json: ctx };
});
""")
    run_sub(w, "Send card to approver", "CORE_SUB_61")
    wait_form(w, "Wait for decision", "Approve this message", "={{ ($json.draft || {}).text }}",
              "={{ ($json.settings.approval || {}).reminder_minutes || 15 }}")
    code(w, "Read decision", r"""
const card = $('Build approval card').first().json;
const f = $input.first().json || {};
const ctx = Object.assign({}, card);
if (!f.Decision) ctx.approval = { decision: 'timed_out', final_text: (card.draft || {}).text || '', by: '', at: new Date().toISOString() };
else ctx.approval = { decision: f.Decision === 'Approve' ? 'approved' : 'rejected', final_text: (f['Edited text (optional)'] || '').trim() || (card.draft || {}).text || '',
  edited: !!(f['Edited text (optional)'] || '').trim(), note: f['Note (optional)'] || '', by: 'approver', at: new Date().toISOString() };
return [{ json: ctx }];
""")
    if_(w, "Timed out?", "={{ $json.approval.decision }}", op="equals", right="timed_out", typ="string")
    code(w, "Build reminder", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.alert = { kind: 'approval', title: 'Reminder: approval still waiting', urgent: true,
  text: (ctx.draft || {}).text || '', link: $execution.resumeFormUrl, to_chat_id: ((ctx.settings || {}).approval || {}).telegram_chat_id || '' }; return { json: ctx }; });
""")
    run_sub(w, "Send reminder", "CORE_SUB_61")
    wait_form(w, "Wait again", "Approve this message (reminder)", "={{ ($json.draft || {}).text }}",
              "={{ ($json.settings.approval || {}).final_wait_minutes || 240 }}")
    code(w, "Read final decision", r"""
const card = $('Build approval card').first().json;
const f = $input.first().json || {};
const ctx = Object.assign({}, card);
ctx.approval = !f.Decision ? { decision: 'timed_out', final_text: '', by: '', at: new Date().toISOString() }
  : { decision: f.Decision === 'Approve' ? 'approved' : 'rejected', final_text: (f['Edited text (optional)'] || '').trim() || (card.draft || {}).text || '', by: 'approver', at: new Date().toISOString() };
return [{ json: ctx }];
""")
    # One small return node per ending. A sub-workflow returns the last node that ran,
    # so three endings need no shared node and no link has to cross a box.
    for nm in ("Return (test)", "Return decision", "Return final"):
        code(w, nm, r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx.alert; delete ctx.alerted; return { json: ctx }; });
""", notes="Ending. Gives back ctx with ctx.approval = approved, rejected or timed_out.")
    w.chain("Start", "Test mode?")
    w.link("Test mode?", "Auto decision for tests", 0)
    w.link("Test mode?", "Build approval card", 1)
    w.chain("Auto decision for tests", "Return (test)")
    w.chain("Build approval card", "Send card to approver", "Wait for decision", "Read decision", "Timed out?")
    w.link("Timed out?", "Build reminder", 0)
    w.link("Timed out?", "Return decision", 1)
    w.chain("Build reminder", "Send reminder", "Wait again", "Read final decision", "Return final")
    w.step("TEST OR REAL?", "In test mode the decision is automatic, so a dataset can be replayed.",
           "settings.test_mode, settings.approval.test_decision", "logic",
           [["Start", "Test mode?", None, None], [None, None, "Auto decision for tests", "Return (test)"]], grid=True)
    w.step("ASK THE APPROVER", "Sends the draft and a form link to the approver, then waits. Ends here if they answer in time.",
           "settings.approval, CORE SUB 61", "input",
           [["Build approval card", "Send card to approver", "Wait for decision", "Read decision", "Timed out?", None],
            [None, None, None, None, None, "Return decision"]], grid=True)
    w.step("REMIND ONCE", "If nobody answered, sends one reminder, waits longer, then ends with the final answer.",
           "settings.approval.reminder_minutes, final_wait_minutes", "input",
           [["Build reminder", "Send reminder", "Wait again", "Read final decision", "Return final"]], grid=True)
    return w


# ---------------------------------------------------------------------------
# CORE SUB 56 Send Message
# ---------------------------------------------------------------------------
def send():
    w = core("CORE_SUB_56", 56, "Send Message",
             "Sends ctx.outbound on its channel. Checks the kill switch, dry run, test mode and blocked domains itself, so "
             "no caller can skip them. MAIN: email (SMTP). ALT: WhatsApp Cloud API, SMS API, Telegram, webhook.",
             credentials=["MAIN SMTP", "ALT Header Auth 'AutoFlow WhatsApp Token' (Authorization: Bearer)",
                          "ALT Header Auth 'AutoFlow SMS Key'", "ALT Telegram bot", "ALT Header Auth 'AutoFlow Send Webhook'"])
    start(w)
    code(w, "Check switches", (r"""
// ctx.outbound = { channel, to, subject, text, cancelled }
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const o = Object.assign({}, ctx.outbound || {}); const cfg = s.send || {};
  const blocked = (cfg.blocked_domains || ['example.com']).map(d => d.toLowerCase());
  const allowed = (cfg.allowed_domains || []).map(d => d.toLowerCase());
  const dom = String(o.to || '').split('@')[1] || '';
  let status = 'go', reason = '';
  if (o.cancelled) { status = 'cancelled'; reason = o.cancel_reason || 'cancelled'; }
  else if (s.kill_switch) { status = 'blocked'; reason = 'kill switch'; }
  else if (!o.to) { status = 'blocked'; reason = 'no recipient'; }
  else if (s.dry_run || ctx.test_mode || s.test_mode) { status = 'dry_run'; reason = 'dry run'; }
  else if (o.channel === 'email' && blocked.includes(dom.toLowerCase())) { status = 'blocked'; reason = 'blocked domain ' + dom; }
  else if (o.channel === 'email' && allowed.length && !allowed.includes(dom.toLowerCase())) { status = 'blocked'; reason = 'domain not on allow list'; }
  ctx._send = Object.assign({ status, reason, from: cfg.from_email || '', from_name: cfg.from_name || '', reply_to: cfg.reply_to || cfg.from_email || '',
    wa_url: @@WA_URL@@,
    sms_url: (cfg.sms || {}).url || '', webhook_url: cfg.webhook_url || '' }, o);@@WA_BLOCK@@
  return { json: ctx };
});
""").replace("@@WA_URL@@", "''" if ORACLE else "`https://graph.facebook.com/${(cfg.whatsapp || {}).api_version || 'v21.0'}/${(cfg.whatsapp || {}).phone_number_id || ''}/messages`")
     .replace("@@WA_BLOCK@@", "\n  // Built for a datacenter server: WhatsApp is sent only from the laptop n8n (house rule A12, session guard).\n"
              "  if (ctx._send.channel === 'whatsapp' && ctx._send.status === 'go') { ctx._send.status = 'blocked'; ctx._send.reason = 'WhatsApp is sent only from the laptop n8n'; }" if ORACLE else ""))
    if_(w, "Send for real?", "={{ $json._send.status }}", op="equals", right="go", typ="string")
    switch(w, "Which channel?", "={{ $json._send.channel }}", ["email", "whatsapp", "sms", "telegram", "webhook"], fallback=False)
    email_send(w, "MAIN: Email", "={{ $json._send.from_name ? $json._send.from_name + ' <' + $json._send.from + '>' : $json._send.from }}",
               "={{ $json._send.to }}", "={{ $json._send.subject }}", "={{ $json._send.text }}",
               reply_to="={{ $json._send.reply_to }}")
    http(w, "ALT: WhatsApp", "POST", "={{ $json._send.wa_url }}",
         "={{ JSON.stringify({ messaging_product: 'whatsapp', to: $json._send.to, type: 'text', text: { body: $json._send.text } }) }}",
         auth="httpHeaderAuth", on_error=None,
         notes="ALT. WhatsApp Cloud API. Free text only inside 24 hours of the customer's last message; otherwise use an approved template.")
    http(w, "ALT: SMS", "POST", "={{ $json._send.sms_url }}",
         "={{ JSON.stringify({ to: $json._send.to, text: $json._send.text }) }}", auth="httpHeaderAuth", on_error=None,
         notes="ALT. Any SMS API that takes {to, text}. Twilio needs a form body: change this node when you pick Twilio.")
    telegram(w, "ALT: Telegram", "={{ $json._send.to }}", "={{ $json._send.text }}")
    http(w, "ALT: Webhook", "POST", "={{ $json._send.webhook_url }}", "={{ JSON.stringify($json._send) }}",
         auth="httpHeaderAuth", on_error=None)
    code(w, "Record result", r"""
const starts = $('Check switches').all();
return starts.map((st, i) => { const ctx = st.json; const sd = ctx._send;
  ctx.sent = { status: sd.status === 'go' ? 'sent' : sd.status, reason: sd.reason, channel: sd.channel, to: sd.to, at: new Date().toISOString() };
  delete ctx._send; return { json: ctx }; });
""")
    w.chain("Start", "Check switches", "Send for real?")
    w.link("Send for real?", "Which channel?", 0)
    noop(w, "Skip: not sending", notes="Lane node: dry run, blocked or cancelled messages go straight to the record step.")
    w.link("Send for real?", "Skip: not sending", 1)
    w.link("Skip: not sending", "Record result")
    for i, n in enumerate(["MAIN: Email", "ALT: WhatsApp", "ALT: SMS", "ALT: Telegram", "ALT: Webhook"]):
        w.link("Which channel?", n, i)
        w.link(n, "Record result")
    w.step("CHECK SWITCHES", "Kill switch, dry run, test mode, blocked domains. Only 'go' sends.",
           "settings.dry_run, settings.kill_switch, settings.send", "logic", [["Start", "Check switches", "Send for real?", "Which channel?"]])
    w.step("SEND", "MAIN: email. ALT: WhatsApp, SMS, Telegram, webhook.", "The credential of the channel used", "write",
           [["MAIN: Email"], ["ALT: WhatsApp"], ["ALT: SMS"], ["ALT: Telegram"], ["ALT: Webhook"], ["Skip: not sending"]], stack=True)
    w.step("RECORD RESULT", "ctx.sent = sent, dry_run, blocked or cancelled, with the reason.", "Nothing", "logic",
           [["Record result"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 57 Due Check
# ---------------------------------------------------------------------------
def due_check():
    w = core("CORE_SUB_57", 57, "Due Check",
             "Given a list of records and a schedule, says which are due now, which should stop and which should be "
             "escalated. Used for follow-ups, reminders, document chasing and deadlines. No outside tools.")
    start(w)
    code(w, "Find due items", r"""
// ctx.due_request = { items, now, stop_if: [{field, op: eq|ne, value, why}], attempts_field, inbound_field, ... }
// Hour mode (default):  schedule_hours: [24, 72, 168], last_field  -> attempt N is due schedule_hours[N] hours after last_field.
// Hours-before mode:    mode: 'hours_before', stages [{key, hours, latest_hours, sent_field}], event_field, created_field, quiet
// Calendar-day mode:    mode: 'calendar_days', days: [2, 5, 10, 21], anchor_field, last_field, business {timezone, hours, holidays},
//                       max_attempts, max_per_run, catch_up ('next' or 'latest') -> step N is due on the anchor's local date + days[N]; a closed day or a
//                       holiday moves it to the next working day; never two touches on one local day; a late run sends only
//                       the next step; an inbound message after the anchor stops it.
const tzOffsetMin = (ms, tz) => { const p = new Intl.DateTimeFormat('en-US', { timeZone: tz || 'UTC', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(ms));
  const g = (t) => Number(p.find(x => x.type === t).value); return Math.round((Date.UTC(g('year'), g('month') - 1, g('day'), g('hour'), g('minute')) - Math.floor(ms / 60000) * 60000) / 60000); };
const ymdOf = (ms, tz) => new Date(ms + tzOffsetMin(ms, tz) * 60000).toISOString().slice(0, 10);
const addDays = (ymd, n) => { const d = new Date(ymd + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const workday = (ymd, biz) => { const wd = (new Date(ymd + 'T00:00:00Z').getUTCDay() + 6) % 7; const h = (biz || {}).hours || {};
  return (h.days || [0, 1, 2, 3, 4]).includes(wd) && !((biz || {}).holidays || []).includes(ymd); };
const nextWorkday = (ymd, biz) => { let d = ymd; for (let i = 0; i < 30 && !workday(d, biz); i++) d = addDays(d, 1); return d; };
const stopWhy = (row, rules) => { const c = (rules || []).find(c => (c.op === 'ne' ? String(row[c.field] ?? '') !== String(c.value) : String(row[c.field] ?? '') === String(c.value)));
  return c ? (c.why || 'stop rule') : ''; };
return $input.all().map((item) => {
  const ctx = item.json;
  const r = Object.assign({ schedule_hours: [24, 72, 168], last_field: 'last_outbound_at', attempts_field: 'follow_up_attempts',
    inbound_field: 'last_inbound_at', items: [] }, ctx.due_request || {});
  const now = r.now ? new Date(r.now) : new Date();
  const due = [], escalate = [], stopped = [], waiting = [], held = [];
  if (r.mode === 'calendar_days') {
    const biz = r.business || {}; const tz = biz.timezone || 'UTC'; const today = ymdOf(now.getTime(), tz);
    const plan = (r.days || []).slice(0, r.max_attempts ? Number(r.max_attempts) : undefined);
    const anchorField = r.anchor_field || 'anchor_at';
    for (const row of r.items) {
      const attempts = Number(row[r.attempts_field] || 0);
      const anchor = row[anchorField] ? Date.parse(row[anchorField]) : NaN;
      const inbound = row[r.inbound_field] ? Date.parse(row[r.inbound_field]) : NaN;
      if (!isNaN(anchor) && !isNaN(inbound) && inbound > anchor) { stopped.push(Object.assign({}, row, { _why: 'they replied' })); continue; }
      const why = stopWhy(row, r.stop_if); if (why) { stopped.push(Object.assign({}, row, { _why: why })); continue; }
      if (attempts >= plan.length) { escalate.push(Object.assign({}, row, { _why: 'all attempts used' })); continue; }
      if (isNaN(anchor)) { stopped.push(Object.assign({}, row, { _why: 'no start date' })); continue; }
      const dayOf = (k) => nextWorkday(addDays(ymdOf(anchor, tz), plan[k]), biz);
      // catch_up 'latest': a record found late gets the step meant for today (an overdue invoice is not sent the 'due soon' note).
      let k = attempts; if (r.catch_up === 'latest') while (k + 1 < plan.length && dayOf(k + 1) <= today) k++;
      const dueDay = dayOf(k);
      const lastDay = row[r.last_field] ? ymdOf(Date.parse(row[r.last_field]), tz) : '';
      if (dueDay <= today && workday(today, biz) && lastDay !== today)
        due.push(Object.assign({}, row, { _attempt: k + 1, _final: k + 1 === plan.length, _due_day: dueDay, _skipped: k - attempts }));
      else waiting.push(Object.assign({}, row, { _due_day: dueDay <= today ? nextWorkday(addDays(today, 1), biz) : dueDay }));
    }
    due.sort((a, b) => (a._due_day + String(a[anchorField])).localeCompare(b._due_day + String(b[anchorField])));
    if (Number(r.max_per_run) > 0 && due.length > Number(r.max_per_run)) held.push(...due.splice(Number(r.max_per_run)));
    ctx.due = { due, escalate, stopped, waiting, held, today, checked_at: now.toISOString() };
    return { json: ctx };
  }
  if (r.mode === 'hours_before') {
    // stages: [{ key, hours, latest_hours, sent_field }]. A stage is due from (event - hours) to (event - latest_hours) while its
    // sent_field is empty. Booked (created_field) inside that span: skipped. quiet {start, end} local hours: wait.
    const tz = (r.business || {}).timezone || 'UTC'; const q = r.quiet || null;
    const hr = (() => { const ms = now.getTime(); const d = new Date(ms + tzOffsetMin(ms, tz) * 60000); return d.getUTCHours() + d.getUTCMinutes() / 60; })();
    const quiet = q ? (q.start > q.end ? (hr >= q.start || hr < q.end) : (hr >= q.start && hr < q.end)) : false;
    for (const row of r.items) {
      const why = stopWhy(row, r.stop_if); if (why) { stopped.push(Object.assign({}, row, { _why: why })); continue; }
      const ev = Date.parse(row[r.event_field || 'start']); if (isNaN(ev)) { stopped.push(Object.assign({}, row, { _why: 'no event time' })); continue; }
      const made = row[r.created_field] ? Date.parse(row[r.created_field]) : NaN; const t = now.getTime();
      let pick = null;
      for (const st of (r.stages || []).slice().sort((a, b) => b.hours - a.hours)) {
        if (String(row[st.sent_field] || '').trim()) continue;
        const from = ev - st.hours * 3600e3, to = ev - (st.latest_hours || 0) * 3600e3;
        if (!isNaN(made) && made > from) continue;
        if (t >= from && t <= to) pick = st;
      }
      if (pick && !quiet) due.push(Object.assign({}, row, { _stage: pick.key, _sent_field: pick.sent_field }));
      else if (ev > t) waiting.push(Object.assign({}, row, { _quiet: !!pick }));
    }
    ctx.due = { due, escalate, stopped, waiting, held, quiet, checked_at: now.toISOString() };
    return { json: ctx };
  }
  for (const row of r.items) {
    const attempts = Number(row[r.attempts_field] || 0);
    const last = row[r.last_field] ? new Date(row[r.last_field]) : null;
    const inbound = row[r.inbound_field] ? new Date(row[r.inbound_field]) : null;
    if (last && inbound && inbound > last) { stopped.push(Object.assign({}, row, { _why: 'they replied' })); continue; }
    const why = stopWhy(row, r.stop_if); if (why) { stopped.push(Object.assign({}, row, { _why: why })); continue; }
    if (attempts >= r.schedule_hours.length) { escalate.push(Object.assign({}, row, { _why: 'all attempts used' })); continue; }
    const wait = r.schedule_hours[attempts];
    const base = last || (row.created_at ? new Date(row.created_at) : now);
    const dueAt = new Date(base.getTime() + wait * 3600e3);
    if (dueAt <= now) due.push(Object.assign({}, row, { _attempt: attempts + 1, _final: attempts + 1 === r.schedule_hours.length }));
    else waiting.push(Object.assign({}, row, { _due_at: dueAt.toISOString() }));
  }
  ctx.due = { due, escalate, stopped, waiting, held, checked_at: now.toISOString() };
  return { json: ctx };
});
""")
    w.chain("Start", "Find due items")
    w.step("FIND DUE ITEMS", "Due now, stop (they replied or a stop rule), escalate (all attempts used), or wait. "
           "Hour mode, or calendar days with working days and holidays.",
           "ctx.due_request, settings.business (calendar mode)", "logic", [["Start", "Find due items"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 58 Slots and Booking
# ---------------------------------------------------------------------------
def booking():
    w = core("CORE_SUB_58", 58, "Slots and Booking",
             "Finds free slots or books one. MAIN: bookings kept in the system's own table (no calendar login needed for a "
             "demo). ALT: Google Calendar.", credentials=["ALT Google Calendar OAuth2"])
    start(w)
    code(w, "Read request", r"""
// ctx.booking_request = { action: find_slots|check|book, duration_min, buffer_min, max_per_day, days_ahead, min_notice_hours, max_slots, slot: {start, end}, title, attendee, now }
// Times are worked out in settings.business.timezone (11 Dec 2026; before, the n8n server's time zone was used).
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const r = Object.assign({ action: 'find_slots', duration_min: 30, days_ahead: 7, min_notice_hours: 2 }, ctx.booking_request || {});
  const cal = Object.assign({ type: 'table', calendar_id: '' }, s.calendar || {});
  const nowMs = r.now ? Date.parse(r.now) : Date.now();
  const from = new Date(nowMs); const to = new Date(nowMs + (r.days_ahead + 1) * 864e5);
  ctx._cal = { type: cal.type, action: r.action, calendar_id: cal.calendar_id, from: from.toISOString(), to: to.toISOString(),
    start: (r.slot || {}).start || '', end: (r.slot || {}).end || '', title: r.title || 'Meeting', description: r.description || '', attendee: r.attendee || '' };
  ctx.booking_request = r;
  if (cal.type === 'table') ctx.store_request = r.action === 'book'
    ? { action: 'insert', table: 'bookings', data: { record_key: 'B-' + Date.now().toString(36), person_key: (ctx.person || {}).record_key || '', start: ctx._cal.start, end: ctx._cal.end, title: ctx._cal.title, status: 'booked' } }
    : { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }] };
  return { json: ctx };
});
""")
    switch(w, "Which calendar?", "={{ $json._cal.type }}", ["table", "google"], fallback=False)
    run_sub(w, "MAIN: Read or write bookings table", "CORE_SUB_63")
    switch(w, "ALT: Google action?", "={{ $json._cal.action === 'book' ? 'book' : 'find_slots' }}", ["find_slots", "book"], fallback=False)
    gcal(w, "ALT: Google busy times", "getAll")
    gcal(w, "ALT: Google book", "create")
    code(w, "Free slots or booking", r"""
// Works out free slots inside working hours from busy times (table rows or calendar events), in the business's time zone.
const ctx0 = $('Read request').first().json; const s = ctx0.settings || {}; const biz = s.business || {};
const h = biz.hours || { open: 9, close: 18, days: [0, 1, 2, 3, 4] }; const tz = biz.timezone || 'UTC';
const r = ctx0.booking_request; const ctx = Object.assign({}, ctx0);
if (r.action === 'book') { ctx.booking = { status: 'booked', start: ctx0._cal.start, end: ctx0._cal.end, at: new Date().toISOString() }; delete ctx._cal; delete ctx.store_request; return [{ json: ctx }]; }
const nowMs = r.now ? Date.parse(r.now) : Date.now();
// Minutes the zone is ahead of UTC at a given moment (Intl knows the rules, summer time included).
const offsetMin = (ms) => { const p = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(ms));
  const g = (t) => Number(p.find(x => x.type === t).value); return Math.round((Date.UTC(g('year'), g('month') - 1, g('day'), g('hour'), g('minute')) - Math.floor(ms / 60000) * 60000) / 60000); };
const localParts = (ms) => { const d = new Date(ms + offsetMin(ms) * 60000); return { y: d.getUTCFullYear(), m: d.getUTCMonth(), d: d.getUTCDate(), wd: (d.getUTCDay() + 6) % 7, hr: d.getUTCHours() + d.getUTCMinutes() / 60 }; };
const atLocal = (y, m, d, hr) => { const guess = Date.UTC(y, m, d, Math.floor(hr), Math.round((hr % 1) * 60)); return guess - offsetMin(guess) * 60000; };
const busy = [];
for (const it of $input.all()) { const j = it.json || {}; const rows = (j.store_result && j.store_result.rows) || (j.start ? [j] : []);
  for (const b of rows) { const st = b.start && (b.start.dateTime || b.start); const en = b.end && (b.end.dateTime || b.end); if (st && en) busy.push([Date.parse(st), Date.parse(en)]); } }
// buffer_min keeps a gap around every booking; max_per_day closes a day that already has that many bookings.
const pad = Number(r.buffer_min || 0) * 60e3;
const dayKey = (ms) => { const p = localParts(ms); return p.y + '-' + p.m + '-' + p.d; };
const perDay = {}; for (const [a] of busy) perDay[dayKey(a)] = (perDay[dayKey(a)] || 0) + 1;
const dayFull = (ms) => !!r.max_per_day && (perDay[dayKey(ms)] || 0) >= r.max_per_day;
const clash = (st, en) => busy.filter(([a, b]) => st < b + pad && en > a - pad).length;
const inHours = (st, en) => { const a = localParts(st), b = localParts(en - 1);
  return h.days.includes(a.wd) && a.y === b.y && a.m === b.m && a.d === b.d && a.hr >= h.open && localParts(en).hr <= h.close + 1e-9 && (localParts(en).hr > a.hr || localParts(en).hr === 0 && h.close >= 24); };
if (r.action === 'check') {
  const st = Date.parse(ctx0._cal.start), en = Date.parse(ctx0._cal.end);
  const clashes = clash(st, en);
  const reason = !(st && en && en > st) ? 'bad slot' : !inHours(st, en) ? 'outside working hours' : st < nowMs ? 'in the past' : clashes ? 'taken' : dayFull(st) ? 'day is full' : '';
  ctx.slot_check = { free: !reason, clashes, reason, start: ctx0._cal.start, end: ctx0._cal.end };
  delete ctx._cal; delete ctx.store_request; delete ctx.store_result; return [{ json: ctx }];
}
const slots = []; const step = r.duration_min * 60e3; const earliest = nowMs + (r.min_notice_hours ?? 2) * 3600e3; const max = r.max_slots || 6;
for (let d = 0; d < r.days_ahead && slots.length < max; d++) {
  const day = localParts(nowMs + d * 864e5);
  if (!h.days.includes(day.wd)) continue;
  for (let hr = h.open; hr + r.duration_min / 60 <= h.close + 1e-9; hr += r.duration_min / 60) {
    const st = atLocal(day.y, day.m, day.d, hr); const en = st + step;
    if (st < earliest || dayFull(st)) continue;
    if (clash(st, en)) continue;
    slots.push({ start: new Date(st).toISOString(), end: new Date(en).toISOString() }); if (slots.length >= max) break;
  }
}
ctx.slots = slots; delete ctx._cal; delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    w.chain("Start", "Read request", "Which calendar?")
    w.link("Which calendar?", "MAIN: Read or write bookings table", 0)
    w.link("Which calendar?", "ALT: Google action?", 1)
    w.link("ALT: Google action?", "ALT: Google busy times", 0)
    w.link("ALT: Google action?", "ALT: Google book", 1)
    for n in ("MAIN: Read or write bookings table", "ALT: Google busy times", "ALT: Google book"):
        w.link(n, "Free slots or booking")
    w.step("READ REQUEST", "find_slots, check or book. Picks the calendar from settings.calendar.type.",
           "ctx.booking_request, settings.calendar, settings.business.hours", "logic", [["Start", "Read request", "Which calendar?"]])
    w.step("CALENDAR", "MAIN: the bookings table. ALT: Google Calendar.", "ALT: Google Calendar credential", "write",
           [["MAIN: Read or write bookings table", None, None], ["ALT: Google action?", None, "ALT: Google busy times"],
            [None, None, "ALT: Google book"]], grid=True)
    w.step("SLOTS OR BOOKING", "Free slots in working hours (business time zone), a check of one slot, or the booking made.", "Nothing", "logic",
           [["Free slots or booking"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 59 Read Document
# ---------------------------------------------------------------------------
def read_document():
    w = core("CORE_SUB_59", 59, "Read Document",
             "Reads a PDF or text and returns the fields asked for, with a check of required fields and totals. "
             "Uses CORE SUB 50, so it works with a local or an API model.")
    start(w)
    if_(w, "Is there a PDF?", "={{ !!($binary && Object.keys($binary).length) }}")
    extract_pdf(w, "Extract text from PDF")
    code(w, "Build extraction prompt", r"""
// ctx.document_request = { kind: 'bill', fields: [{ name, description, required }], text }
const starts = $('Start').all();
return $input.all().map((item, i) => {
  const ctx = Object.assign({}, (starts[i] || starts[0]).json); const r = ctx.document_request || {};
  const text = String(item.json.text || r.text || '').slice(0, 12000);
  ctx.document_text = text;
  ctx.llm_request = { json: true, max_tokens: 900, temperature: 0,
    system: 'You copy facts from business documents exactly. If a field is not in the document, return null for it. Never guess.',
    user: `Document kind: ${r.kind || 'document'}\nFields:\n${(r.fields || []).map(f => `- ${f.name}: ${f.description || ''}`).join('\n')}\n` +
      `Return JSON {"fields": {<name>: <value or null>}, "line_items": [{"description","quantity","unit_price","amount"}], "confidence": 0-1}.\n\nDocument text:\n'''${text}'''` };
  return { json: ctx };
});
""")
    run_sub(w, "Ask the model", "CORE_SUB_50")
    code(w, "Check fields", r"""
return $input.all().map((item) => {
  const ctx = item.json; const r = ctx.document_request || {}; const d = (ctx.llm || {}).data || {}; const f = d.fields || {};
  const missing = (r.fields || []).filter(x => x.required && (f[x.name] == null || f[x.name] === '')).map(x => x.name);
  const items = Array.isArray(d.line_items) ? d.line_items : [];
  const sum = items.reduce((a, x) => a + Number(x.amount || 0), 0);
  const total = Number(f.total || f.total_amount || 0);
  const problems = [];
  if (!ctx.llm || !ctx.llm.ok) problems.push('model failed');
  if (missing.length) problems.push('missing: ' + missing.join(', '));
  if (items.length && total && Math.abs(sum - total) > Math.max(1, total * 0.02) && Math.abs(sum - Number(f.subtotal || 0)) > 1) problems.push('line items do not add up to the total');
  ctx.document = { fields: f, line_items: items, confidence: Number(d.confidence ?? 0), missing, problems, needs_review: problems.length > 0 || Number(d.confidence ?? 0) < 0.7 };
  delete ctx.llm_request; delete ctx.document_text;
  return { json: ctx };
});
""")
    w.chain("Start", "Is there a PDF?")
    w.link("Is there a PDF?", "Extract text from PDF", 0)
    w.link("Is there a PDF?", "Build extraction prompt", 1)
    w.link("Extract text from PDF", "Build extraction prompt")
    w.chain("Build extraction prompt", "Ask the model", "Check fields")
    w.step("GET THE TEXT", "Takes text from a PDF, or uses document_request.text.", "A PDF in binary 'data', or text",
           "input", [["Start", "Is there a PDF?", None], [None, None, "Extract text from PDF"]], grid=True)
    w.step("ASK THE MODEL", "Asks for exactly the fields listed in document_request.fields.", "CORE SUB 50", "model",
           [["Build extraction prompt", "Ask the model"]])
    w.step("CHECK FIELDS", "Flags missing required fields, totals that do not add up and low confidence.", "Nothing",
           "logic", [["Check fields"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 60 Checklist Status
# ---------------------------------------------------------------------------
def checklist():
    w = core("CORE_SUB_60", 60, "Checklist Status",
             "Compares what has arrived with what is needed and says what is still missing. Matches files to items by "
             "keywords in the file name or label. No outside tools.")
    start(w)
    code(w, "Compare with checklist", r"""
// ctx.checklist_request = { items: [{ key, label, keywords: [] }], received: [{ name, item_key }] }
const tokens = (x) => String(x || '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
return $input.all().map((item) => {
  const ctx = item.json; const r = ctx.checklist_request || { items: [], received: [] };
  const got = new Set();
  const matched = (r.received || []).map(f => {
    let key = f.item_key || '';
    // A keyword must match whole words of the file name ("pan" is not found inside "company"), and every word of the keyword must be there.
    if (!key) { const words = new Set(tokens(f.name)); const hit = (r.items || []).find(x => (x.keywords && x.keywords.length ? x.keywords : [x.label]).some(k => { const kw = tokens(k); return kw.length > 0 && kw.every(w => words.has(w)); })); key = hit ? hit.key : ''; }
    if (key) got.add(key); return Object.assign({}, f, { item_key: key });
  });
  const items = (r.items || []).map(x => ({ key: x.key, label: x.label, status: got.has(x.key) ? 'received' : 'missing' }));
  ctx.checklist = { items, missing: items.filter(x => x.status === 'missing').map(x => x.label), received: matched,
    unmatched: matched.filter(f => !f.item_key).map(f => f.name), complete: items.length > 0 && items.every(x => x.status === 'received') };
  return { json: ctx };
});
""")
    w.chain("Start", "Compare with checklist")
    w.step("COMPARE WITH CHECKLIST", "Marks each item received or missing. Lists files that match nothing.",
           "ctx.checklist_request", "logic", [["Start", "Compare with checklist"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 62 Write Run Log
# ---------------------------------------------------------------------------
def run_log():
    w = core("CORE_SUB_62", 62, "Write Run Log",
             "Writes one row per run to run_log, and one row to decision_log when a classifier decided something. "
             "This is what the daily scorecard and model reviews read.", tables=["run_log", "decision_log"])
    start(w)
    code(w, "Build log row", r"""
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {};
  ctx._keep = Object.assign({}, ctx);
  ctx.store_request = { action: 'insert', table: 'run_log', data: { record_key: 'R-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
    system: s.system || '', record_id: ctx.record_id || '', path: ctx.path || '', status: (ctx.result || {}).status || '',
    settings_version: s.version || '', model_used: (ctx.llm || {}).model_used || (ctx.classification || {}).model_used || '',
    ms: ctx.started_at ? Date.now() - ctx.started_at : '', used_fallback: !!((ctx.draft || {}).used_fallback || (ctx.classification || {}).source === 'fallback'),
    dry_run: !!s.dry_run, error: (ctx.llm || {}).error || '', at: new Date().toISOString() } };
  return { json: ctx };
});
""")
    run_sub(w, "Save run log", "CORE_SUB_63")
    if_(w, "Decision to log?", "={{ !!($json._keep.classification && $json._keep.classification.source) }}")
    code(w, "Build decision row", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx._keep.classification;
  ctx.store_request = { action: 'insert', table: 'decision_log', data: { record_key: 'D-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
    system: (ctx.settings || {}).system || '', record_id: ctx.record_id || '', source: c.source, intent: c.intent, urgency: c.urgency || '',
    service: c.service || '', confidence: c.confidence ?? '', reason: c.reason || '', corrected_intent: '', at: new Date().toISOString() } };
  return { json: ctx }; });
""")
    run_sub(w, "Save decision", "CORE_SUB_63")
    code(w, "Return result", r"""
return $input.all().map((item) => ({ json: item.json._keep || item.json }));
""")
    w.chain("Start", "Build log row", "Save run log", "Decision to log?")
    w.link("Decision to log?", "Build decision row", 0)
    noop(w, "Skip: no decision", notes="Lane node: runs without a classifier decision skip the decision log.")
    w.link("Decision to log?", "Skip: no decision", 1)
    w.link("Skip: no decision", "Return result")
    w.chain("Build decision row", "Save decision", "Return result")
    w.step("RUN LOG", "One row per run: system, path, model, time, fallback, error.", "Table run_log", "write",
           [["Start", "Build log row", "Save run log", "Decision to log?"]])
    w.step("DECISION LOG", "One row per classifier decision, with a column for a person's correction.",
           "Table decision_log", "write", [["Build decision row", "Save decision"], ["Skip: no decision"]], stack=True)
    w.step("RETURN", "Gives back the context unchanged.", "Nothing", "logic", [["Return result"]])
    return w


# ---------------------------------------------------------------------------
# CORE MAIN 01 Error Alert
# ---------------------------------------------------------------------------
def error_alert(settings):
    w = WF("CORE_MAIN_01", "CORE MAIN 01 Error Alert", "MAIN", "CORE",
           "Runs when any AutoFlow workflow fails. Tells the team which workflow and which step failed, with a link to the run.",
           start={"does": "Catches failures from every AutoFlow workflow and alerts the team.",
                  "target": "Same n8n as the systems (Render, laptop or Oracle).",
                  "config": "Config node: settings.alert (channel, chat id).",
                  "test": "Open any workflow, add a node that throws, run it once.",
                  "stop": "Set kill_switch = true in Config.", "owner": "Satvik"},
           folder="Blueprint / Core", credentials=["Uses CORE SUB 61 credentials"])
    w.add("Error Trigger", "n8n-nodes-base.errorTrigger", 1, {}, notes="Set as the error workflow on every AutoFlow MAIN (install.py does this). Never on a SUB.")
    config(w, "Config", {"system": "CORE", "kill_switch": False, "dry_run": False, "alert": settings["alert"]})
    code(w, "Describe the failure", r"""
const j = $input.first().json; const e = j.execution || {}; const wf = j.workflow || {};
// Never report a failure of the alert path itself. That is how an error loop starts.
const alertPath = [String($workflow.id), '@@WF:CORE_SUB_61@@'];
if (alertPath.includes(String(wf.id)) || e.mode === 'error' || /^CORE (MAIN 01 Error Alert|SUB 61 Alert Team)$/.test(wf.name || '')) return [];
return [{ json: { settings: j.settings, alert: { kind: 'error', urgent: true, title: 'Workflow failed',
  text: `${wf.name || 'Unknown workflow'}\nStep: ${e.lastNodeExecuted || '?'}\nError: ${((e.error || {}).message || '').slice(0, 400)}`, link: e.url || '' } } }];
""")
    run_sub(w, "Alert the team", "CORE_SUB_61")
    code(w, "Was the team told?", r"""
// An error alert that reached nobody must not look like a success. This run ends red, so the failure shows in the executions list.
// It cannot loop: this workflow has no error workflow of its own, and "Describe the failure" ignores failures of the alert path.
const a = ($input.first().json || {}).alerted || {};
if (a.skipped && /destination not set/.test(a.reason || '')) {
  throw new Error('A workflow failed and nobody was told: set settings.alert (for Telegram: telegram_chat_id) in the Config node of CORE MAIN 01 Error Alert.');
}
return $input.all();
""")
    w.chain("Error Trigger", "Config", "Describe the failure", "Alert the team", "Was the team told?")
    w.step("CATCH THE FAILURE", "n8n calls this when a MAIN fails. Failures of the alert path itself are ignored, so it cannot loop.", "Set as errorWorkflow on every MAIN by install.py",
           "error", [["Error Trigger", "Config"]])
    w.step("TELL THE TEAM", "Names the workflow, the step and the error, with a link to the run.",
           "CORE SUB 61, settings.alert (set the chat id HERE too, not only in the intake workflows)", "error",
           [["Describe the failure", "Alert the team", "Was the team told?"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 65 Payment Link (11 Dec 2026, pillar systems)
# ---------------------------------------------------------------------------
def payment_link():
    w = core("CORE_SUB_65", 65, "Payment Link",
             "Gives an invoice or a quote a pay link. MAIN: the link already on the record, or a UPI pay link built from "
             "settings.payments (no account needed). ALT: a Razorpay payment link. Never moves money.",
             credentials=["ALT Razorpay: Basic Auth 'AutoFlow Razorpay' (key id : key secret)"])
    start(w)
    code(w, "Make link", r"""
// ctx.payment_request = { amount, currency, ref, description, customer: { name, email, phone }, existing_link }
// settings.payments = { provider: 'upi' | 'razorpay', upi_id, payee_name }
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const p = Object.assign({ provider: 'upi', upi_id: '', payee_name: (s.business || {}).name || '' }, s.payments || {});
  const r = ctx.payment_request || {}; const amount = Number(String(r.amount ?? '').replace(/[^0-9.]/g, ''));
  const out = { provider: p.provider, link: '', ok: false, reason: '', amount };
  if (r.existing_link) { out.link = String(r.existing_link); out.ok = true; out.provider = 'record'; }
  else if (!(amount > 0)) out.reason = 'no amount';
  else if (p.provider === 'razorpay') { out.route = 'razorpay';
    ctx._rzp = { amount: Math.round(amount * 100), currency: r.currency || 'INR', reference_id: String(r.ref || '').slice(0, 40), description: String(r.description || r.ref || '').slice(0, 2048),
      customer: { name: (r.customer || {}).name || '', email: (r.customer || {}).email || '', contact: (r.customer || {}).phone || '' }, notify: { sms: false, email: false }, reminder_enable: false }; }
  else if (!p.upi_id) out.reason = 'settings.payments.upi_id is empty';
  else { out.link = `upi://pay?pa=${encodeURIComponent(p.upi_id)}&pn=${encodeURIComponent(p.payee_name)}&am=${amount.toFixed(2)}&cu=${r.currency || 'INR'}&tn=${encodeURIComponent(String(r.ref || '').slice(0, 50))}`; out.ok = true; }
  out.route = out.route || 'main';
  ctx.payment = out;
  return { json: ctx };
});
""")
    if_(w, "Razorpay?", "={{ $json.payment.route === 'razorpay' }}")
    http(w, "ALT: Razorpay link", "POST", "https://api.razorpay.com/v1/payment_links",
         "={{ JSON.stringify($json._rzp) }}", auth="httpBasicAuth", on_error="continueRegularOutput",
         notes="ALT. Razorpay Payment Links API. Credential: Basic Auth 'AutoFlow Razorpay' (key id and secret). No n8n node exists for Razorpay.")
    code(w, "Read Razorpay answer", r"""
const starts = $('Make link').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const j = item.json || {};
  ctx.payment = Object.assign({}, ctx.payment, { link: j.short_url || '', ok: !!j.short_url, reason: j.short_url ? '' : ((j.error || {}).description || 'Razorpay gave no link'), id: j.id || '' });
  delete ctx._rzp; return { json: ctx }; });
""")
    code(w, "Return link", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx._rzp; return { json: ctx }; });
""", notes="Ending for the MAIN path.")
    w.chain("Start", "Make link", "Razorpay?")
    w.link("Razorpay?", "ALT: Razorpay link", 0)
    w.link("Razorpay?", "Return link", 1)
    w.chain("ALT: Razorpay link", "Read Razorpay answer")
    w.step("MAKE LINK", "The record's own link, or a UPI pay link from settings.payments. Never moves money.",
           "ctx.payment_request, settings.payments", "logic",
           [["Start", "Make link", "Razorpay?", None], [None, None, None, "Return link"]], grid=True)
    w.step("ALT: RAZORPAY", "Creates a Razorpay payment link and reads its short URL.", "Basic Auth 'AutoFlow Razorpay'",
           "write", [["ALT: Razorpay link", "Read Razorpay answer"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 66 File Intake (11 Dec 2026, pillar systems)
# ---------------------------------------------------------------------------
def file_intake():
    w = core("CORE_SUB_66", 66, "File Intake",
             "Makes the upload link for a request, and saves the files a person uploaded through it. MAIN: files are written "
             "to a folder per request on the n8n machine. ALT: Google Drive. The upload form itself lives in each system's MAIN.",
             credentials=["ALT Google Drive OAuth2"])
    start(w)
    code(w, "Read request", r"""
// ctx.intake_request = { action: 'make_link', form_path, token }  or  { action: 'save', folder, files: [{ name, size, mime }] (test mode) }
// settings.intake = { base_url, files_root, store: 'disk' | 'drive', drive_folder_id }
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const cfg = Object.assign({ base_url: '', files_root: '/home/node/.n8n-files/autoflow', store: 'disk' }, s.intake || {});
  const r = ctx.intake_request || {};
  if (r.action === 'make_link') {
    if (!r.form_path || !r.token) throw new Error('CORE SUB 66: make_link needs form_path and token');
    const base = String(cfg.base_url || '').replace(/\/$/, '');
    ctx.intake = { link: `${base}/form/${r.form_path}?token=${encodeURIComponent(r.token)}`, ok: !!base, reason: base ? '' : 'settings.intake.base_url is empty' };
    ctx._intake_route = 'done';
  } else if (r.action === 'save') {
    const safe = (x) => String(x || '').replace(/[^A-Za-z0-9._ -]+/g, '_').slice(0, 120);
    const folder = String(r.folder || 'misc').split('/').map(safe).join('/');
    ctx._intake = { store: cfg.store, folder, root: String(cfg.files_root).replace(/\/$/, ''), drive_folder_id: cfg.drive_folder_id || '' };
    ctx._intake_route = (item.binary && Object.keys(item.binary).length) ? cfg.store : 'no_binary';
    ctx._test_files = (r.files || []).map(f => ({ name: safe(f.name), size: Number(f.size || 0), mime: f.mime || '', path: 'test://' + folder + '/' + safe(f.name), text: f.text || '' }));
  } else throw new Error('CORE SUB 66: unknown action ' + r.action);
  return { json: ctx, binary: item.binary };
});
""")
    switch(w, "What to do?", "={{ $json._intake_route }}", ["disk", "drive", "no_binary", "done"], fallback=False)
    code(w, "MAIN: One item per file", r"""
// A form with a file field gives one binary key per file. Write each one on its own.
const out = [];
for (const item of $input.all()) { const ctx = item.json; const i = ctx._intake;
  for (const [k, b] of Object.entries(item.binary || {})) {
    const name = String(b.fileName || k).replace(/[^A-Za-z0-9._ -]+/g, '_').slice(0, 120);
    out.push({ json: { path: `${i.root}/${i.folder}/${name}`, name, size: Number(b.fileSize ? String(b.fileSize).replace(/[^0-9.]/g, '') : 0), mime: b.mimeType || '' }, binary: { data: b } });
  } }
return out;
""")
    wf_write = w.add("MAIN: Write file", "n8n-nodes-base.readWriteFile", 1.1,
                     {"operation": "write", "fileName": "={{ $json.path }}", "dataPropertyName": "data", "options": {}},
                     notes="Writes the file on the n8n machine. The folder must be inside N8N_RESTRICT_FILE_ACCESS_TO (default ~/.n8n-files).")
    w.add("ALT: Upload to Drive", "n8n-nodes-base.googleDrive", 3,
          {"resource": "file", "operation": "upload", "name": "={{ Object.values($binary)[0].fileName }}",
           "driveId": {"__rl": True, "value": "My Drive", "mode": "list"},
           "folderId": {"__rl": True, "value": "={{ $json._intake.drive_folder_id }}", "mode": "id"},
           "inputDataFieldName": "={{ Object.keys($binary)[0] }}", "options": {}},
          notes="Credential: Google Drive OAuth2. One file per run of this node.")
    code(w, "List saved files", r"""
const starts = $('Read request').all(); const ctx = Object.assign({}, starts[0].json);
const files = $input.all().map((it) => { const j = it.json || {}; return { name: j.name || j.fileName || '', size: j.size || 0, mime: j.mime || j.mimeType || '', path: j.path || j.webViewLink || j.id || '' }; });
ctx.intake = { files, ok: files.length > 0, store: ctx._intake.store };
delete ctx._intake; delete ctx._intake_route; delete ctx._test_files; return [{ json: ctx }];
""")
    code(w, "No files: use the list", r"""
return $input.all().map((item) => { const ctx = item.json; const files = ctx._test_files || [];
  ctx.intake = { files, ok: files.length > 0, store: 'test', reason: files.length ? 'file list given (test mode or no binary)' : 'no files' };
  delete ctx._intake; delete ctx._intake_route; delete ctx._test_files; return { json: ctx }; });
""")
    code(w, "Return link", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx._intake_route; return { json: ctx }; });
""", notes="Ending for make_link.")
    w.chain("Start", "Read request", "What to do?")
    w.link("What to do?", "MAIN: One item per file", 0)
    w.link("What to do?", "ALT: Upload to Drive", 1)
    w.link("What to do?", "No files: use the list", 2)
    w.link("What to do?", "Return link", 3)
    w.chain("MAIN: One item per file", "MAIN: Write file", "List saved files")
    w.link("ALT: Upload to Drive", "List saved files")
    w.step("READ REQUEST", "make_link: the upload link for a request. save: files from the form.",
           "ctx.intake_request, settings.intake", "logic", [["Start", "Read request", "What to do?"]])
    w.step("SAVE FILES", "MAIN: one file per item, written to files_root/folder. ALT: Google Drive.",
           "settings.intake.files_root; ALT Google Drive credential", "write",
           [["MAIN: One item per file", "MAIN: Write file"], ["ALT: Upload to Drive", None], ["No files: use the list", None], ["Return link", None]], grid=True)
    w.step("LIST FILES", "Returns ctx.intake.files: name, size, type and where it was saved.", "Nothing", "logic",
           [["List saved files"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 70 Match Records (11 Dec 2026, wave 3)
# ---------------------------------------------------------------------------
MATCH_JS = r"""
// Pairs rows from two lists with a score and a reason, and never forces a pair.
// ctx.match_request = { mode: 'payments', left: [payment lines], right: [open invoices], rules } or
//                     { mode: 'keys', left, right, keys: ['email', 'phone', ...] }
const mNum = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.\-]/g, '')); return isFinite(n) ? Math.round(n * 100) / 100 : 0; };
const r2 = (x) => Math.round(x * 100) / 100;
const STOP = new Set(['pvt', 'private', 'ltd', 'limited', 'llp', 'company', 'and', 'the', 'enterprises', 'traders', 'india', 'neft', 'rtgs', 'imps', 'upi', 'transfer', 'payment', 'from', 'credit', 'bank']);
const mWords = (s) => String(s || '').toLowerCase().replace(/m\/s/g, ' ').split(/[^a-z0-9]+/).filter(w => w.length > 2 && !STOP.has(w) && !/^\d+$/.test(w));
// UPI writes names glued together ("UPI-SAGARSEAFOODS-pay"): the glued name in the glued text also counts as a match.
const nameScore = (text, name) => { const have = new Set(mWords(text)); const want = mWords(name); if (!want.length) return 0;
  const glue = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9]/g, ''); if (want.join('').length >= 8 && glue(text).includes(want.join(''))) return 1;
  return want.filter(w => have.has(w)).length / want.length; };
const invRefs = (narr, invoices) => { const N = String(narr || '').toUpperCase(); const glued = N.replace(/[^A-Z0-9]/g, '');
  return invoices.filter(I => { const k = String(I.invoice_no || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); if (k.length < 3) return false;
    if (/[A-Z]/.test(k) && glued.includes(k)) return true;
    // The serial alone also counts ("INV 412" for MC/27-28/0412), as a whole number, never inside a longer one.
    const tail = (String(I.invoice_no || '').match(/(\d{3,})\D*$/) || [])[1] || '';
    return [k.replace(/^[A-Z]+/, ''), tail].some(d => d.length >= 3 && new RegExp('(^|[^0-9])0*' + d.replace(/^0+/, '') + '([^0-9]|$)').test(N)); }); };
const matchPayments = (left, right, R) => {
  R = Object.assign({ tolerance: 1, gst_rate: 18, tds_rates: [10, 2], fee_rate: 2, fee_gst: 18, name_min: 0.6, gateway_words: 'razorpay|rzp|payu|cashfree|stripe|paytm|ccavenue|phonepe pg' }, R || {});
  const bal = (I) => r2(mNum(I.amount) - mNum(I.paid_amount)); const tol = Number(R.tolerance);
  const taxable = (I) => I.taxable ? mNum(I.taxable) : r2(mNum(I.amount) / (1 + Number(R.gst_rate) / 100));
  const open = right.filter(I => bal(I) > 0);
  const fits = (I, amt, gateway) => { const b = bal(I);
    if (Math.abs(amt - b) <= tol) return { kind: 'exact', tds: 0, fee: 0 };
    for (const rate of R.tds_rates) { const t = r2(taxable(I) * rate / 100); if (Math.abs(amt - (b - t)) <= tol) return { kind: 'tds', tds: t, fee: 0, rate }; }
    if (gateway) { const net = r2(b * (1 - Number(R.fee_rate) / 100 * (1 + Number(R.fee_gst) / 100))); if (Math.abs(amt - net) <= tol + 1) return { kind: 'fee', tds: 0, fee: r2(b - amt) }; }
    return null; };
  const why = (f, I) => f.kind === 'exact' ? `amount equals the balance of ${I.invoice_no}` : f.kind === 'tds' ? `balance of ${I.invoice_no} less TDS at ${f.rate}% (Rs ${f.tds})` : `balance of ${I.invoice_no} less the gateway fee (Rs ${f.fee})`;
  const out = [];
  for (const L of left) {
    const amt = mNum(L.amount); const narr = String(L.narration || ''); const gateway = L.source === 'gateway' || new RegExp(R.gateway_words, 'i').test(narr);
    const res = { left_key: L.record_key, amount: amt, status: 'unmatched', right_keys: [], parts: [], score: 0, reason: '' };
    const refs = invRefs(narr, open);
    if (refs.length === 1) { const I = refs[0]; const f = fits(I, amt, gateway);
      if (f) Object.assign(res, { status: 'sure', right_keys: [I.record_key], parts: [Object.assign({ key: I.record_key, cash: amt }, f)], score: f.kind === 'exact' ? 100 : 95, reason: 'invoice number in the narration; ' + why(f, I) });
      else Object.assign(res, { status: 'maybe', right_keys: [I.record_key], score: 60, reason: `invoice number ${I.invoice_no} in the narration, but Rs ${amt} is not its balance (Rs ${bal(I)}): part payment?` });
    } else if (refs.length > 1) {
      let total = 0; const parts = []; let ok = true;
      for (const I of refs) { parts.push({ key: I.record_key, cash: bal(I), kind: 'exact', tds: 0, fee: 0 }); total += bal(I); }
      if (Math.abs(r2(total) - amt) > tol) { ok = false;
        for (const rate of R.tds_rates) { const ts = refs.map(I => r2(taxable(I) * rate / 100)); if (Math.abs(r2(total - ts.reduce((a, b) => a + b, 0)) - amt) <= tol * refs.length) {
          ok = true; refs.forEach((I, i) => { parts[i] = { key: I.record_key, cash: r2(bal(I) - ts[i]), kind: 'tds', tds: ts[i], fee: 0, rate }; }); break; } } }
      if (ok) Object.assign(res, { status: 'sure', right_keys: refs.map(I => I.record_key), parts, score: 95, reason: `${refs.length} invoice numbers in the narration; the amount equals their balances` + (parts[0].kind === 'tds' ? ' less TDS' : '') });
      else Object.assign(res, { status: 'maybe', right_keys: refs.map(I => I.record_key), score: 50, reason: `invoices ${refs.map(I => I.invoice_no).join(', ')} in the narration, but the amount does not equal their balances` });
    } else {
      const text = (L.payer || '') + ' ' + narr;
      const named = open.filter(I => nameScore(text, I.customer_name) >= Number(R.name_min));
      const exact = named.map(I => [I, fits(I, amt, gateway)]).filter(([I, f]) => f && f.kind === 'exact');
      const other = named.map(I => [I, fits(I, amt, gateway)]).filter(([I, f]) => f && f.kind !== 'exact');
      const pick = exact.length ? exact : other;
      if (pick.length === 1) { const [I, f] = pick[0]; Object.assign(res, { status: 'sure', right_keys: [I.record_key], parts: [Object.assign({ key: I.record_key, cash: amt }, f)], score: f.kind === 'exact' ? 90 : 85, reason: `payer name matches ${I.customer_name}; ` + why(f, I) }); }
      else if (pick.length > 1) Object.assign(res, { status: 'maybe', right_keys: pick.map(([I]) => I.record_key), score: 50, reason: `payer name matches and ${pick.length} invoices fit the amount (${pick.map(([I]) => I.invoice_no).join(', ')}): which one?` });
      else if (named.length > 1) {
        // One transfer for several invoices of the same customer: a pair or three whose balances add up. A person confirms it.
        const n = named.slice(0, 12); let combo = null;
        for (let i = 0; i < n.length && !combo; i++) for (let j = i + 1; j < n.length && !combo; j++) { if (Math.abs(bal(n[i]) + bal(n[j]) - amt) <= tol) combo = [n[i], n[j]];
          for (let k = j + 1; k < n.length && !combo; k++) if (Math.abs(bal(n[i]) + bal(n[j]) + bal(n[k]) - amt) <= tol) combo = [n[i], n[j], n[k]]; }
        if (combo) Object.assign(res, { status: 'maybe', right_keys: combo.map(I => I.record_key), score: 55, reason: `payer name matches; invoices ${combo.map(I => I.invoice_no).join(' + ')} add up to the amount` });
      }
      if (res.status === 'unmatched') {
        const any = open.filter(I => Math.abs(bal(I) - amt) <= tol);
        if (any.length) Object.assign(res, { status: 'maybe', right_keys: any.slice(0, 5).map(I => I.record_key), score: 30, reason: `no invoice number and no name; ${any.length} invoice(s) have this balance` });
        else res.reason = named.length ? 'payer name matches but no invoice or combination fits the amount' : 'no invoice number, no known payer and no invoice with this amount';
      }
    }
    out.push(res);
  }
  // Never force: an invoice claimed by two sure matches makes both of them 'maybe'.
  const claims = {}; out.filter(m => m.status === 'sure').forEach(m => m.right_keys.forEach(k => { claims[k] = (claims[k] || 0) + 1; }));
  out.forEach(m => { if (m.status === 'sure' && m.right_keys.some(k => claims[k] > 1)) { m.status = 'maybe'; m.score = 40; m.reason = 'two payments point to the same invoice: ' + m.reason; } });
  return out;
};
const normKey = (k, v) => { const s = String(v ?? '').trim(); if (!s) return '';
  if (k === 'email') return s.toLowerCase(); if (k === 'phone') { const d = s.replace(/\D/g, ''); return d.length >= 10 ? d.slice(-10) : ''; }
  return s.toUpperCase().replace(/[^A-Z0-9]/g, ''); };
const matchKeys = (left, right, keys) => {
  const idx = {}; keys.forEach(k => { idx[k] = {}; right.forEach(r => { const v = normKey(k, r[k]); if (v) (idx[k][v] = idx[k][v] || []).push(r); }); });
  const seen = {};
  return left.map(L => { const res = { left_key: L.record_key, status: 'unmatched', right_keys: [], score: 0, reason: 'no record with the same ' + keys.join(', ') };
    for (const k of keys) { const v = normKey(k, L[k]); if (!v) continue; const hit = idx[k][v] || [];
      const sk = k + ':' + v; seen[sk] = (seen[sk] || 0) + 1;
      if (hit.length === 1) { Object.assign(res, { status: 'sure', right_keys: [hit[0].record_key], score: 100, reason: `same ${k}` }); break; }
      if (hit.length > 1) { Object.assign(res, { status: 'maybe', right_keys: hit.map(r => r.record_key), score: 50, reason: `${hit.length} records share this ${k}: a duplicate on the other side` }); break; } }
    return res; }).map((res, i) => { const L = left[i];
      const dup = keys.some(k => { const v = normKey(k, L[k]); return v && seen[k + ':' + v] > 1; });
      // A key twice on this side is a duplicate whether or not the other side has it: a person decides, nothing is created.
      if (dup && res.status !== 'maybe') { res.status = 'maybe'; res.score = 50; res.reason = 'this key appears twice on this side: ' + res.reason; }
      return res; });
};
"""

def match_records():
    w = core("CORE_SUB_70", 70, "Match Records",
             "Pairs rows from two lists with a score and a reason, and never forces a pair. Mode 'payments': bank or "
             "gateway lines to open invoices (invoice number, exact amount, TDS deducted, gateway fee, name, several "
             "invoices in one transfer). Mode 'keys': records in two tools by email, phone or another key. No outside tools.")
    start(w)
    code(w, "Match", MATCH_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.match_request || {};
  const left = r.left || [], right = r.right || [];
  const m = r.mode === 'keys' ? matchKeys(left, right, r.keys || ['email']) : matchPayments(left, right, r.rules || {});
  const used = new Set(m.filter(x => x.status === 'sure').flatMap(x => x.right_keys));
  ctx.matches = m; ctx.match_summary = { sure: m.filter(x => x.status === 'sure').length, maybe: m.filter(x => x.status === 'maybe').length,
    unmatched: m.filter(x => x.status === 'unmatched').length, right_unused: right.filter(x => !used.has(x.record_key)).length };
  delete ctx.match_request; return { json: ctx }; });
""")
    w.chain("Start", "Match")
    w.step("MATCH", "Sure: one clear reason (invoice number with the right amount, or a known payer with exactly one fitting "
                    "invoice, or the same key). Maybe: more than one fit, or a fit without proof. Unmatched: nothing fits. "
                    "An invoice wanted by two sure matches makes both maybe.", "ctx.match_request", "logic", [["Start", "Match"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 64 Make Document (11 Dec 2026, wave 3)
# ---------------------------------------------------------------------------
DOC_JS = r"""
// Fills an HTML template with record fields and a table of lines. Every value is escaped; numbers come from the record.
const esc = (x) => String(x ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fillDoc = (tpl, fields, lines, cols) => {
  const table = lines && lines.length ? '<table class="lines"><thead><tr>' + cols.map(c => `<th>${esc(c[0])}</th>`).join('') + '</tr></thead><tbody>' +
    lines.map(l => '<tr>' + cols.map(c => `<td${/amount|rate|price|qty|tax/i.test(c[1]) ? ' class="num"' : ''}>${esc(l[c[1]])}</td>`).join('') + '</tr>').join('') + '</tbody></table>' : '';
  const missing = [];
  const html = String(tpl || '').replace(/\{\{lines\}\}/g, table).replace(/\{([a-z0-9_]+)\}/g, (m, k) => { if (fields[k] === undefined) { missing.push(k); return ''; } return esc(fields[k]).replace(/\n/g, '<br>'); });
  return { html, missing };
};
const PAGE = (body, L) => `<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#222;margin:32px}` +
  `h1{font-size:18px;margin:0}.head{border-bottom:2px solid #333;padding-bottom:8px;margin-bottom:16px}.small{color:#555;font-size:11px}` +
  `table.lines{width:100%;border-collapse:collapse;margin:12px 0}table.lines th,table.lines td{border:1px solid #bbb;padding:4px 6px;text-align:left}` +
  `td.num{text-align:right}.totals td{padding:2px 6px}.totals td.num{text-align:right}</style></head><body>` +
  `<div class="head"><h1>${esc(L.name)}</h1><div class="small">${esc(L.address || '')}${L.gstin ? ' &middot; GSTIN ' + esc(L.gstin) : ''}${L.phone ? ' &middot; ' + esc(L.phone) : ''}</div></div>${body}</body></html>`;
"""


def make_document():
    w = core("CORE_SUB_64", 64, "Make Document",
             "Fills a document template (quote, purchase order) with record fields and lines, on the letterhead in "
             "settings.documents. MAIN: an HTML file, turned into a PDF by a Gotenberg service when settings.documents.pdf_url "
             "is set. ALT: a Google Docs template copied and exported as PDF. Every number comes from the record.",
             credentials=["ALT Google Docs OAuth2"])
    start(w)
    code(w, "Fill the template", DOC_JS + r"""
// ctx.document_request = { template_key, fields: {...}, lines: [...], columns: [[label, field], ...], file_name, folder }
return $input.all().map((item) => { const ctx = item.json; const D = (ctx.settings || {}).documents || {}; const r = ctx.document_request || {};
  const tpl = (D.templates || {})[r.template_key]; if (!tpl) throw new Error('CORE SUB 64: no template ' + r.template_key);
  const f = fillDoc(tpl, r.fields || {}, r.lines || [], r.columns || []); const L = Object.assign({ name: ((ctx.settings || {}).business || {}).name || '' }, D.letterhead || {});
  const html = PAGE(f.html, L); const name = String(r.file_name || r.template_key).replace(/[^A-Za-z0-9._-]+/g, '_');
  const root = String((ctx.settings.intake || {}).files_root || '/home/node/.n8n-files/autoflow').replace(/\/$/, '');
  // inline: the caller wants the HTML back (a page shown in the browser), nothing written.
  const inline = ctx.test_mode === true || r.inline === true; const pdf = !!D.pdf_url && !inline;
  ctx.document = { ok: f.missing.length === 0, missing_fields: f.missing, kind: pdf ? 'pdf' : 'html', file_name: name + (pdf ? '.pdf' : '.html'),
    path: `${root}/${String(r.folder || 'documents').replace(/[^A-Za-z0-9/_-]+/g, '_')}/${name}${pdf ? '.pdf' : '.html'}`, html: inline ? html : undefined, chars: html.length };
  ctx._doc_route = inline ? 'test' : pdf ? 'pdf' : 'html';
  return { json: ctx, binary: { data: { data: Buffer.from(html, 'utf8').toString('base64'), mimeType: 'text/html', fileName: 'index.html', fileExtension: 'html' } } }; });
""")
    switch(w, "PDF, HTML or test?", "={{ $json._doc_route }}", ["pdf", "html", "test"], fallback=False)
    w.add("PDF service (Gotenberg)", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.documents.pdf_url.replace(/\\/$/, '') + '/forms/chromium/convert/html' }}",
           "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "files", "inputDataFieldName": "data"}]},
           "options": {"response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}, "timeout": 60000}},
          notes="Gotenberg (a small Docker service) turns index.html into a PDF. Runs only when settings.documents.pdf_url is set; "
                "the service itself needs a yes before it is installed anywhere.", retryOnFail=True, maxTries=3, waitBetweenTries=2000)
    noop(w, "HTML file", notes="Lane node: no PDF service set; the HTML file is the document (it prints to PDF from any browser).")
    w.add("Write the file", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "write", "fileName": "={{ $json.document.path }}", "dataPropertyName": "data", "options": {}},
          notes="Saves the document on the n8n machine, inside N8N_RESTRICT_FILE_ACCESS_TO.")
    noop(w, "Test: not written", notes="Lane node: in test mode, or when the caller asks for the page (inline), the HTML comes back in ctx.document.html and nothing is written.")
    code(w, "Return", r"""
const starts = $('Fill the template').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); delete ctx._doc_route; return { json: ctx }; });
""", notes="Ending. ctx.document: ok, kind, file_name, path (and html in test mode).")
    w.chain("Start", "Fill the template", "PDF, HTML or test?")
    w.link("PDF, HTML or test?", "PDF service (Gotenberg)", 0)
    w.link("PDF, HTML or test?", "HTML file", 1)
    w.link("PDF, HTML or test?", "Test: not written", 2)
    w.link("PDF service (Gotenberg)", "Write the file")
    w.link("HTML file", "Write the file")
    w.link("Write the file", "Return")
    w.link("Test: not written", "Return")
    w.step("FILL", "The template with the record's fields and a lines table, on the letterhead; every value escaped.",
           "ctx.document_request, settings.documents", "logic", [["Start", "Fill the template", "PDF, HTML or test?"]])
    w.step("FILE", "PDF through Gotenberg when settings.documents.pdf_url is set, else the HTML file; saved on the n8n machine. "
                   "Test mode writes nothing.", "settings.documents.pdf_url, settings.intake.files_root", "write",
           [["PDF service (Gotenberg)", "Write the file", "Return"], ["HTML file", None, None], ["Test: not written", None, None]], grid=True)
    return w


# ---------------------------------------------------------------------------
# CORE SUB 67 Report Builder (11 Dec 2026, wave 4)
# ---------------------------------------------------------------------------
REPORT_JS = r"""
// Rows in, one short report out: each number with its change against the last period, best and worst, then the notes.
// Every number shown is copied from the request; nothing is computed except the change and its percent.
const fmtN = (v, unit) => { const n = Number(v); if (!isFinite(n)) return String(v ?? '-'); const s = Math.abs(n) >= 1000 ? Math.round(n).toLocaleString('en-IN') : String(Math.round(n * 100) / 100);
  return unit === '%' ? s + '%' : unit === 'Rs' ? 'Rs ' + s : s; };
const buildReport = (r) => {
  const ms = (r.metrics || []).map(m => { const v = Number(m.value), p = m.previous == null || m.previous === '' ? null : Number(m.previous);
    const ch = p == null ? null : Math.round((v - p) * 100) / 100; const pct = p ? Math.round((v - p) / p * 1000) / 10 : null;
    const good = ch == null || ch === 0 ? '' : (ch > 0) === ((m.better || 'up') === 'up') ? 'better' : 'worse';
    return Object.assign({}, m, { change: ch, change_pct: pct, direction: good }); });
  const rank = r.rank_by; const rows = (r.rows || []).filter(x => x[rank] !== undefined && x[rank] !== '');
  const sorted = rows.slice().sort((a, b) => Number(b[rank]) - Number(a[rank]));
  const best = sorted[0] || null, worst = sorted.length > 1 ? sorted[sorted.length - 1] : null;
  const line = (m) => `${m.label}: ${fmtN(m.value, m.unit)}` + (m.change == null ? '' : ` (${m.change >= 0 ? '+' : ''}${fmtN(m.change, m.unit)}${m.change_pct == null ? '' : `, ${m.change_pct >= 0 ? '+' : ''}${m.change_pct}%`} vs ${r.previous_label || 'last period'})`);
  const text = [`${r.title} - ${(r.period || {}).label || ''}`.trim(), '', ...ms.map(line)]
    .concat(best ? ['', `Best: ${best[r.name_field || 'name']} (${fmtN(best[rank])} ${r.rank_label || rank})`] : [])
    .concat(worst ? [`Worst: ${worst[r.name_field || 'name']} (${fmtN(worst[rank])} ${r.rank_label || rank})`] : [])
    .concat((r.sections || []).flatMap(sec => ['', sec.heading + ':', ...(sec.lines || []).map(l => '- ' + l)])).join('\n');
  const esc = (x) => String(x ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const html = `<h2>${esc(r.title)}</h2><p>${esc((r.period || {}).label || '')}</p><table border="1" cellpadding="4" style="border-collapse:collapse">` +
    `<tr><th>Measure</th><th>This period</th><th>Before</th><th>Change</th></tr>` + ms.map(m => `<tr><td>${esc(m.label)}</td><td>${esc(fmtN(m.value, m.unit))}</td><td>${esc(m.previous == null ? '-' : fmtN(m.previous, m.unit))}</td>` +
    `<td>${m.change == null ? '-' : esc((m.change >= 0 ? '+' : '') + fmtN(m.change, m.unit) + (m.change_pct == null ? '' : ` (${m.change_pct}%)`))}</td></tr>`).join('') + '</table>' +
    (best ? `<p><b>Best:</b> ${esc(best[r.name_field || 'name'])} (${esc(fmtN(best[rank]))})${worst ? `<br><b>Worst:</b> ${esc(worst[r.name_field || 'name'])} (${esc(fmtN(worst[rank]))})` : ''}</p>` : '') +
    (r.sections || []).map(sec => `<h3>${esc(sec.heading)}</h3><ul>${(sec.lines || []).map(l => `<li>${esc(l)}</li>`).join('')}</ul>`).join('');
  return { text, html, metrics: ms, best: best ? best[r.name_field || 'name'] : '', worst: worst ? worst[r.name_field || 'name'] : '' };
};
"""


def report_builder():
    w = core("CORE_SUB_67", 67, "Report Builder",
             "Turns rows into one short report: each measure with its change against the last period, the best and the worst "
             "item, and any notes. Text for chat, HTML for email. Every number comes from the rows; the caller sends it.")
    start(w)
    code(w, "Build the report", REPORT_JS + r"""
return $input.all().map((item) => { const ctx = item.json; ctx.report = buildReport(ctx.report_request || {}); delete ctx.report_request; return { json: ctx }; });
""")
    w.chain("Start", "Build the report")
    w.step("REPORT", "Measures with change and percent, best and worst by the rank field, notes; text and HTML.", "ctx.report_request",
           "logic", [["Start", "Build the report"]])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 68 Transcribe Audio (11 Dec 2026, wave 4)
# ---------------------------------------------------------------------------
def transcribe():
    w = core("CORE_SUB_68", 68, "Transcribe Audio",
             "Audio or video to text with time stamps. MAIN: a small Whisper service at settings.transcribe.url (it needs a yes "
             "before it is installed anywhere). ALT: Groq or OpenAI Whisper with a key. Test mode: the request carries the "
             "segments. Returns ctx.transcript = { segments: [{ start, end, text }], text, minutes }.",
             credentials=["ALT Groq or OpenAI: Header Auth 'AutoFlow Whisper Key'"])
    start(w)
    code(w, "Which way?", r"""
return $input.all().map((item) => { const ctx = item.json; const T = (ctx.settings || {}).transcribe || {}; const r = ctx.transcribe_request || {};
  ctx._tr_route = Array.isArray(r.segments) ? 'given' : T.provider === 'api' && T.api_url ? 'api' : T.url ? 'service' : 'none';
  return { json: ctx, binary: item.binary }; });
""")
    switch(w, "Route", "={{ $json._tr_route }}", ["given", "service", "api", "none"], fallback=False)
    noop(w, "Segments given", notes="Lane node: test mode or another tool sent the segments.")
    w.add("Whisper service", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.transcribe.url }}", "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"},
                                             {"name": "response_format", "value": "verbose_json"}]}, "options": {"timeout": 600000}},
          notes="A local Whisper server (whisper.cpp or faster-whisper) with an OpenAI-style /inference or /v1/audio/transcriptions. Needs a yes before install.",
          onError="continueRegularOutput")
    w.add("ALT: Whisper API", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.transcribe.api_url }}", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
           "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"},
                                             {"name": "model", "value": "={{ $json.settings.transcribe.api_model || 'whisper-large-v3' }}"},
                                             {"name": "response_format", "value": "verbose_json"}]}, "options": {"timeout": 600000}},
          notes="ALT. Groq or OpenAI Whisper. Credential: Header Auth 'AutoFlow Whisper Key'.", onError="continueRegularOutput")
    code(w, "No service", "return $input.all().map((item) => { const ctx = item.json; ctx._tr_error = 'no transcription service: set settings.transcribe.url (a local Whisper, needs a yes) or the ALT API'; return { json: ctx }; });")
    code(w, "Segments", r"""
// One shape for every route: segments with start and end in seconds, the full text and the length in minutes.
const starts = $('Which way?').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const o = item.json || {}; const r = ctx.transcribe_request || {};
  let segs = Array.isArray(r.segments) ? r.segments : Array.isArray(o.segments) ? o.segments : [];
  segs = segs.map(s => ({ start: Number(s.start || 0), end: Number(s.end || s.start || 0), text: String(s.text || '').trim() })).filter(s => s.text);
  const err = o._tr_error || item.json._tr_error || (o.error ? String(o.error.message || o.error) : '') || (!segs.length && !o._tr_error ? 'no speech found' : '');
  ctx.transcript = { ok: segs.length > 0, error: segs.length ? '' : err, segments: segs, text: segs.map(s => s.text).join(' '),
    minutes: segs.length ? Math.round((segs[segs.length - 1].end - segs[0].start) / 6) / 10 : 0 };
  delete ctx._tr_route; delete ctx.transcribe_request; return { json: ctx }; });
""")
    w.chain("Start", "Which way?", "Route")
    w.link("Route", "Segments given", 0)
    w.link("Route", "Whisper service", 1)
    w.link("Route", "ALT: Whisper API", 2)
    w.link("Route", "No service", 3)
    for n in ("Segments given", "Whisper service", "ALT: Whisper API", "No service"):
        w.link(n, "Segments")
    w.step("ROUTE", "Given segments (test), the local Whisper service, the ALT API, or none.", "settings.transcribe", "logic",
           [["Start", "Which way?", "Route"]])
    w.step("TRANSCRIBE", "One call per file; the answer becomes segments with time stamps.", "settings.transcribe.url; ALT key", "model",
           [["Segments given", "Segments"], ["Whisper service", None], ["ALT: Whisper API", None], ["No service", None]], grid=True)
    return w


# ---------------------------------------------------------------------------
# CORE SUB 69 Publish Post (11 Dec 2026, wave 4)
# ---------------------------------------------------------------------------
PUBLISH_JS = r"""
// Format first: each platform's limits. Then a dry run (test or dry_run) or the live call; the live answer is read back.
const LIMITS = { instagram: { max: 2200, media: true, links: false }, facebook: { max: 63206 }, linkedin: { max: 3000 }, gbp: { max: 1500 } };
const checkFormat = (p) => { const L = LIMITS[p.channel]; const text = String(p.text || ''); const errs = [];
  if (!L) errs.push('unknown channel ' + p.channel); else { if (text.length > L.max) errs.push(`${text.length} characters, limit ${L.max}`);
    if (L.media && !p.media_url) errs.push('Instagram needs an image or a video'); if (L.links === false && /https?:\/\//.test(text)) errs.push('links do not work in Instagram captions'); }
  if (!text.trim()) errs.push('no text'); return errs; };
"""


def publish_post():
    w = core("CORE_SUB_69", 69, "Publish Post",
             "Posts one approved item to one channel and reads it back. Checks each platform's format first. Dry run and test "
             "mode never post: they return a pretend id. MAIN live calls (Facebook page, Instagram business, LinkedIn, Google "
             "Business Profile) are built and switched off until their credentials exist.",
             credentials=["Facebook Graph API (page token)", "LinkedIn OAuth2", "Google Business Profile OAuth2"])
    start(w)
    code(w, "Check the format", PUBLISH_JS + r"""
// ctx.publish_request = { post_key, channel, text, media_url, test_fail }
return $input.all().map((item) => { const ctx = item.json; const p = ctx.publish_request || {}; const errs = checkFormat(p);
  const dry = ctx.test_mode === true || !!(ctx.settings || {}).dry_run;
  ctx._pub_route = errs.length ? 'refused' : dry ? 'dry' : ['facebook', 'instagram', 'linkedin', 'gbp'].includes(p.channel) ? p.channel : 'refused';
  ctx.published = { ok: false, errors: errs }; return { json: ctx }; });
""")
    switch(w, "Where?", "={{ $json._pub_route }}", ["dry", "facebook", "instagram", "linkedin", "gbp", "refused"], fallback=False)
    code(w, "Dry run: not posted", r"""
// A pretend post. In test mode a post marked test_fail fails, so the callers' failure path can be tested.
return $input.all().map((item) => { const ctx = item.json; const p = ctx.publish_request || {};
  ctx.published = p.test_fail ? { ok: false, errors: ['the platform refused the post (planted failure)'], dry_run: true }
    : { ok: true, dry_run: true, id: `dry-${p.channel}-${p.post_key}`, url: `https://example.com/${p.channel}/${p.post_key}`, read_back: true };
  return { json: ctx }; });
""")
    gp = "={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.facebook_page_id + '/feed' }}"
    w.add("LIVE: Facebook page post", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": gp, "authentication": "predefinedCredentialType", "nodeCredentialType": "facebookGraphApi", "sendBody": True,
           "bodyParameters": {"parameters": [{"name": "message", "value": "={{ $json.publish_request.text }}"}]}, "options": {}},
          notes="Facebook page post. Switched off until the Facebook Graph API credential (page token) is added.", onError="continueRegularOutput", retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    w.add("LIVE: Instagram post", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.instagram_user_id + '/media' }}",
           "authentication": "predefinedCredentialType", "nodeCredentialType": "facebookGraphApi", "sendBody": True,
           "bodyParameters": {"parameters": [{"name": "image_url", "value": "={{ $json.publish_request.media_url }}"}, {"name": "caption", "value": "={{ $json.publish_request.text }}"}]}, "options": {}},
          notes="Instagram business account: makes the media container (publishing it is the next call). Switched off until the credential exists.", onError="continueRegularOutput", retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    w.add("LIVE: LinkedIn post", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "https://api.linkedin.com/rest/posts", "authentication": "predefinedCredentialType", "nodeCredentialType": "linkedInOAuth2Api",
           "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify({ author: $json.settings.social.linkedin_author, commentary: $json.publish_request.text, visibility: 'PUBLIC', distribution: { feedDistribution: 'MAIN_FEED' }, lifecycleState: 'PUBLISHED' }) }}",
           "options": {}}, notes="A company page post. Switched off until the LinkedIn credential exists. Never the owner's personal account.", onError="continueRegularOutput", retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    w.add("LIVE: Google Business post", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.social.gbp_location + '/localPosts' }}", "authentication": "predefinedCredentialType",
           "nodeCredentialType": "googleBusinessProfileOAuth2Api", "sendBody": True, "specifyBody": "json",
           "jsonBody": "={{ JSON.stringify({ languageCode: 'en', summary: $json.publish_request.text, topicType: 'STANDARD' }) }}", "options": {}},
          notes="Google Business Profile update. Switched off until the credential exists.", onError="continueRegularOutput", retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    code(w, "Read the answer", r"""
// The live answer: an id means posted; anything else is an error for the caller to alert. (A read-back GET by id is the next step once live.)
const starts = $('Check the format').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const o = item.json || {};
  const id = o.id || o.post_id || o.name || (o.headers || {})['x-restli-id'] || '';
  ctx.published = id ? { ok: true, id: String(id), url: o.permalink_url || o.searchUrl || '', read_back: false } : { ok: false, errors: [o.error ? String(o.error.message || JSON.stringify(o.error)).slice(0, 300) : 'no id in the answer'] };
  return { json: ctx }; });
""")
    noop(w, "Format refused", notes="Lane node: the format check failed; ctx.published.errors says why.")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx._pub_route; return { json: ctx }; });", notes="Ending. ctx.published: ok, id, url, errors.")
    w.chain("Start", "Check the format", "Where?")
    w.link("Where?", "Dry run: not posted", 0)
    w.link("Where?", "LIVE: Facebook page post", 1)
    w.link("Where?", "LIVE: Instagram post", 2)
    w.link("Where?", "LIVE: LinkedIn post", 3)
    w.link("Where?", "LIVE: Google Business post", 4)
    w.link("Where?", "Format refused", 5)
    for n in ("LIVE: Facebook page post", "LIVE: Instagram post", "LIVE: LinkedIn post", "LIVE: Google Business post"):
        w.link(n, "Read the answer")
    w.link("Read the answer", "Return")
    w.link("Dry run: not posted", "Return")
    w.link("Format refused", "Return")
    w.step("FORMAT", "Each platform's limits: length, media for Instagram, no links in captions.", "ctx.publish_request", "logic",
           [["Start", "Check the format", "Where?"]])
    w.step("POST", "Dry run returns a pretend id. Live calls are switched off until their credentials exist; one retry each.",
           "settings.social, the platform credentials", "write",
           [["Dry run: not posted", None, None], ["LIVE: Facebook page post", "Read the answer", "Return"], ["LIVE: Instagram post", None, None],
            ["LIVE: LinkedIn post", None, None], ["LIVE: Google Business post", None, None], ["Format refused", None, None]], grid=True)
    return w


def build_core(settings):
    return [llm_call(), decision_call(), normalize(), record_store(), match_save(), classify(), draft(), alert(), approve(), send(),
            due_check(), booking(), read_document(), checklist(), run_log(), payment_link(), file_intake(), make_document(), report_builder(), transcribe(), publish_post(), match_records(), error_alert(settings)]
