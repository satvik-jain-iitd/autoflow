"""
core.py - the Core workflows. Built once, used by every system.

Number rule: CORE SUB 50 + the shared sub-workflow number from the blueprint
(SW-2 Record match and upsert -> CORE SUB 52). 50 and 63 are extra shared parts.
MAIN path = the option shown in the demo. ALT path = built, off until its
credential is added. Every adapter Switch lists the MAIN option first.
"""
from lib import (V, whatsapp_send, WF, code, config, if_, switch, run_sub, start, noop, http, telegram,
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
             "(OpenRouter, OpenAI, Groq) and Anthropic. An answer that should be JSON and cannot be read is asked again once.",
             credentials=["httpHeaderAuth: 'AutoFlow AI Key' (Authorization: Bearer <key>) for ALT keyed",
                          "anthropicApi: 'AutoFlow Anthropic Key' (n8n's own Anthropic credential) for ALT Anthropic"])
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
  // Claude switch. When settings.ai.use_claude is true, the values in settings.ai.claude win. Off by default.
  if (ai.use_claude && ai.claude) Object.assign(ai, { provider: 'anthropic', base_url: 'https://api.anthropic.com/v1' }, ai.claude);
  const req = ctx.llm_request || {};
  if (!req.user) throw new Error('CORE SUB 50: llm_request.user is empty');
  const system = (req.system || 'You are a careful assistant for a small business.') +
    (req.json ? '\nReply with one JSON object only. No text before or after it.' : '') +
    (req.again ? '\nYour last answer was not valid JSON. Check the quotes, commas and brackets, and send the whole JSON object again.' : '');
  const maxTokens = req.max_tokens || ai.max_tokens;
  const temperature = req.temperature ?? ai.temperature;
  let route, url, body;
  if (ai.provider === 'anthropic') {
    route = 'alt_anthropic';
    url = (ai.base_url || 'https://api.anthropic.com/v1').replace(/\/$/, '') + '/messages';
    // Today's Claude models think before they answer and refuse a custom temperature.
    // So: no temperature, and thinking_room extra tokens on top of the answer's own limit.
    body = { model: ai.model, max_tokens: maxTokens + Number(ai.thinking_room ?? 1024), system, messages: [{ role: 'user', content: req.user }] };
    const effort = req.effort || ai.effort;
    if (effort) body.output_config = { effort };
    if (ai.thinking) body.thinking = ai.thinking;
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
  const out = { route, url, body, timeout: ai.timeout_ms, provider: ai.provider, model: ai.model, want_json: !!req.json, started: Date.now() };
  if (ai.price_per_mtok) out.price = ai.price_per_mtok;
  return { json: out };
});
""")
    switch(w, "Which AI route?", "={{ $json.route }}", ["main_no_key", "alt_with_key", "alt_anthropic"],
           labels={"main_no_key": "Our own AI", "alt_with_key": "An AI with a key", "alt_anthropic": "The Anthropic AI"}, other="Any other way")
    http(w, "MAIN: Ask our own AI", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         notes="MAIN. OpenAI-compatible endpoint with no key, for example Ollama at http://<host>:11434/v1.")
    http(w, "ALT: Ask AI with key", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         auth="httpHeaderAuth", notes="ALT. Credential: Header Auth 'AutoFlow AI Key' = Authorization: Bearer <key>. OpenRouter, OpenAI, Groq.")
    http(w, "ALT: Call Anthropic", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}",
         auth="anthropicApi", headers={"anthropic-version": "2023-06-01"},
         notes="ALT. Credential: n8n's own Anthropic credential 'AutoFlow Anthropic Key'. Used when settings.ai.use_claude is on.")
    code(w, "Read answer", r"""
// Turns any provider's answer into one shape: ctx.llm = { ok, text, data, error, provider, model_used, usage, cost, ms }.
const reqs = $('Build request').all();
const starts = $('Start').all();
return $input.all().map((item, i) => {
  const r = item.json || {};
  const q = (reqs[i] || reqs[0]).json;
  const ctx = (starts[i] || starts[0]).json;
  let text = '', err = null, noAnswer = false;
  if (r.error) err = typeof r.error === 'string' ? r.error : (r.error.message || JSON.stringify(r.error));
  else if (Array.isArray(r.choices)) text = (r.choices[0] && r.choices[0].message && r.choices[0].message.content) || '';
  else if (Array.isArray(r.content)) {
    text = r.content.filter(c => c.type === 'text').map(c => c.text).join('');
    // Claude says why it stopped. Two of its reasons mean there is no answer to use.
    if (r.stop_reason === 'refusal') { noAnswer = true;
      err = 'the model declined this request' + (r.stop_details && r.stop_details.category ? ' (' + r.stop_details.category + ')' : ''); }
    else if (r.stop_reason === 'max_tokens') { noAnswer = true;
      err = text.trim() ? 'the answer was cut off by the token limit (raise max_tokens)'
        : 'no answer: thinking used every token (raise settings.ai.thinking_room or lower settings.ai.effort)'; }
  }
  else if (r.message && r.message.content) text = r.message.content;
  else if (typeof r.response === 'string') text = r.response;
  // Some models put their thinking inside the answer: <think> ... </think>. Only the part after it is the answer.
  text = String(text || '').replace(/<think>[\s\S]*?<\/think>/gi, '').replace(/^[\s\S]*<\/think>/i, '').trim();
  let data = null, broken = false;
  if (q.want_json && text && !noAnswer) {
    const clean = text.replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, '').trim();
    try { data = JSON.parse(clean); } catch (e) {
      const m = clean.match(/\{[\s\S]*\}/);
      if (m) { try { data = JSON.parse(m[0]); } catch (e2) { /* stays null */ } }
    }
    if (data === null && !err) { err = 'answer was not valid JSON'; broken = true; }
  }
  if (!text && !err) err = 'empty answer';
  const usage = r.usage || {};
  // Cost: the provider's own number when it sends one. Else tokens times the price in settings (USD per million tokens).
  const tin = usage.input_tokens ?? usage.prompt_tokens ?? 0;
  const tout = usage.output_tokens ?? usage.completion_tokens ?? 0;
  const priced = (q.price && (tin || tout))
    ? Math.round((tin * Number(q.price.in || 0) + tout * Number(q.price.out || 0)) * 100) / 1e8 : null;
  // _broken: words came back that should be JSON and are not. "Ask once more?" looks at it; it never leaves this workflow.
  return { json: Object.assign({}, ctx, { llm: { ok: !err, text, data, error: err, provider: q.provider,
    model_used: r.model || q.model, usage, cost: usage.cost ?? priced, ms: Date.now() - q.started }, _broken: broken }) };
});
""")
    if_(w, "Ask once more?", "={{ $('Read answer').all().some(i => i.json._broken && !i.json.llm_request.again) }}",
        notes="Yes only when an answer that should be JSON could not be read, and this is not already the second ask.")
    code(w, "Write it again", r"""
// Only the questions with a broken answer. llm_request.again tells "Build request" to say what was wrong.
return $input.all().filter(i => i.json._broken).map((item) => { const { _broken, ...ctx } = item.json;
  return { json: Object.assign(ctx, { llm_request: Object.assign({}, ctx.llm_request, { again: true }) }) }; });
""")
    w.add("Ask the AI again", "n8n-nodes-base.executeWorkflow", V["execWf"],
          {"workflowId": {"__rl": True, "value": "={{ $workflow.id }}", "mode": "id"}, "mode": "once", "options": {"waitForSubWorkflow": True}},
          notes="Calls this same workflow one more time, with again = true. That call never asks again, so it cannot go round and round.",
          onError="continueRegularOutput")
    code(w, "Put the answers together", r"""
// The new answers take the place of the broken ones, in the same order. Both asks are counted in the tokens and the cost.
const add = (a, b) => { const o = Object.assign({}, a); for (const k of Object.keys(b || {})) o[k] = typeof b[k] === 'number' && typeof o[k] === 'number' ? o[k] + b[k] : b[k]; return o; };
const news = $input.all(); let n = 0;
return $('Read answer').all().map((item) => { const { _broken, ...ctx } = item.json; if (!_broken) return { json: ctx };
  const second = ((news[n++] || {}).json || {}).llm; const old = ctx.llm; if (!second) return { json: ctx };
  const cost = old.cost == null && second.cost == null ? null : Number(old.cost || 0) + Number(second.cost || 0);
  return { json: Object.assign(ctx, { llm: Object.assign({}, second, { usage: add(old.usage, second.usage), cost, ms: old.ms + second.ms, tries: 2 }) }) }; });
""")
    noop(w, "Skip: no need", notes="Lane node: every answer could be read, or this is already the second ask.")
    code(w, "Hand back the answer", "return $input.all().map((item) => { const { _broken, ...ctx } = item.json; return { json: ctx }; });",
         notes="Ending. ctx.llm: ok, text, data, error, usage, cost, and tries: 2 when it was asked twice.")
    w.link("Start", "Build request")
    w.link("Build request", "Which AI route?")
    w.link("Which AI route?", "MAIN: Ask our own AI", 0)
    w.link("Which AI route?", "ALT: Ask AI with key", 1)
    w.link("Which AI route?", "ALT: Call Anthropic", 2)
    w.link("Which AI route?", "MAIN: Ask our own AI", 3)
    for n in ("MAIN: Ask our own AI", "ALT: Ask AI with key", "ALT: Call Anthropic"):
        w.link(n, "Read answer")
    w.link("Read answer", "Ask once more?")
    w.link("Ask once more?", "Write it again", 0)
    w.link("Ask once more?", "Skip: no need", 1)
    w.chain("Write it again", "Ask the AI again", "Put the answers together", "Hand back the answer")
    w.link("Skip: no need", "Hand back the answer")
    w.here = {"from": "Any workflow that needs the AI hands over one question at a time.",
              "job": "We send the question to the AI and bring back its answer.",
              "back": "The answer goes back as plain text and, when asked, as sorted facts.",
              "example": "The labels question for Arjun's message, with a stand-in for the AI's answer."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("GET THE QUESTION READY",
           ["We read which AI service the business has chosen in its settings.",
            "When we need sorted facts, we also tell the AI to answer with those facts only.",
            "Then we pick one of three ways to reach that AI."],
           "settings.ai (provider, base_url, model, json_mode, use_local, local, use_claude, claude), ctx.llm_request {system, user, json, max_tokens, temperature}. Throws if llm_request.user is empty.",
           "logic",
           [["Start", "Build request", "Which AI route?"]],
           like="You pick which AI to ask and write the question in its form.",
           comes_in=["A question for the AI. It starts: \"{in.llm_request.system|sentence}\"",
                     "It is about the message from {in.message.sender.name}."],
           card=["The AI to ask: {out.model}, at {out.provider}.",
                 "Way to reach it: {out.route|say:main_no_key=an AI on our own computer, with no key;alt_with_key=an AI service that needs a key;alt_anthropic=the Anthropic AI service, with a key}."])
    w.step("ASK THE AI",
           ["Only one of the three rows runs, the one that was picked in the step before.",
            "The top row asks an AI that runs on our own computer, without a private key.",
            "The other two rows ask an outside AI service that needs a private key.",
            "If the AI does not answer, we try again two more times before giving up."],
           "MAIN: no credential. ALT: Header Auth 'AutoFlow AI Key', or the Anthropic credential 'AutoFlow Anthropic Key'. 3 tries, 3 seconds apart. A failed call goes on as an error item, it does not stop the run.",
           "model",
           [["MAIN: Ask our own AI"], ["ALT: Ask AI with key"], ["ALT: Call Anthropic"]],
           stack=True,
           like="You send the question and wait for the answer to come back.",
           card=['The raw answer starts: "{out.choices.0.message.content|clip:70}"'])
    w.step("READ THE ANSWER",
           ["Each AI service answers in its own form, so we turn it into one form.",
            "We cut away any thinking text and keep only the answer.",
            "If we asked for sorted facts, we check that they can be read.",
            "A bad or empty answer is marked as failed, so the caller can use a back-up."],
           "Sets ctx.llm = {ok, text, data, error, provider, model_used, usage, cost, ms}. Nothing to set.",
           "logic",
           [["Read answer"]],
           like="You read the answer and copy the facts onto the note.",
           card=["Did the AI answer well? {out.llm.ok|yesno}.",
                 "Facts read from the answer: kind {out.llm.data.intent|words}, service {out.llm.data.service}."])
    N = None
    w.step("ASK ONE MORE TIME IF NEEDED",
           ["Now and then the AI writes its facts with a mistake, so we cannot read them.",
            "Then we ask the same question once more, and say what was wrong.",
            "If the second answer cannot be read either, we stop and mark it as failed."],
           "Runs only when llm_request.json is on and the answer was not valid JSON. One extra ask at most (llm_request.again). Adds ctx.llm.tries = 2.",
           "logic",
           [["Ask once more?", "Write it again", "Ask the AI again", "Put the answers together"], [N, "Skip: no need", N, N, "Hand back the answer"]], grid=True,
           like="You say: I cannot read this, please write it again.",
           card=["The AI's answer could be read, so there is no second ask.",
                 "The facts go back on the note for the message from {out.message.sender.name}."])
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
    code(w, "Write the questions", r"""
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
    switch(w, "Which AI do we ask?", "={{ $json.route }}", ["main_box", "alt_api"],
           labels={"main_box": "Our own AI", "alt_api": "An AI with a key"}, other="Any other way")
    http(w, "MAIN: Ask our own AI", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}", retry=False,
         notes="MAIN. Ollama /v1/systemone with no key: the Oracle box (127.0.0.1:11434), the laptop or a client's own server.")
    http(w, "ALT: Ask with key", "POST", "={{ $json.url }}", "={{ JSON.stringify($json.body) }}", auth="httpHeaderAuth", retry=False,
         notes="ALT. OpenRouter /api/v1/decisions. Credential: Header Auth 'AutoFlow Decision Key' = Authorization: Bearer <key>.")
    code(w, "Read the answers", r"""
// ctx.decision = { ok, answers, model_used, copies_words, usage, ms, error }. A failed call is not an error here:
// the caller then asks the text model, as before the mix.
const reqs = $('Write the questions').all();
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
    w.link("Start", "Write the questions")
    w.link("Write the questions", "Which AI do we ask?")
    w.link("Which AI do we ask?", "MAIN: Ask our own AI", 0)
    w.link("Which AI do we ask?", "ALT: Ask with key", 1)
    w.link("Which AI do we ask?", "MAIN: Ask our own AI", 2)
    for n in ("MAIN: Ask our own AI", "ALT: Ask with key"):
        w.link(n, "Read the answers")
    w.here = {"from": "A workflow has a message that must be sorted.", "job": "We ask a small, fast AI a few questions with fixed answers.",
              "back": "The answers go back, each with how sure the AI is.", "example": "The form of Aditya Iyer about a new office."}
    w.example = {"case": "sal1_small_ai", "call": 0}
    N = None
    w.step("WRITE THE QUESTIONS", ["Each question has a short list of answers to pick from.", "Some small AIs cannot copy words from a text.", "For those, we leave out the questions that ask for exact words."],
           "settings.decision (route box | api, model, copies_words, timeout_ms), ctx.decision_request {state, questions}. This helper is off until settings.decision.route is set.", "logic", [["Start", "Write the questions", "Which AI do we ask?"]],
           like="You write a short form with boxes to tick.", comes_in=["Questions with fixed answers, about the message from {in.message.sender.name}."], card=["The AI to ask: {out.model}.", "Can it copy exact words? {out.copies_words|yesno}."])
    w.step("ASK AND READ THE ANSWERS", ["The top row asks an AI on our own computer.", "The bottom row asks one outside, which needs a key.", "We ask only once, and do not try again.", "If it does not answer, we say so, and the bigger AI is asked."],
           "MAIN: Ollama /v1/systemone, no key. ALT: OpenRouter /decisions, Header Auth 'AutoFlow Decision Key'. Sets ctx.decision {ok, answers, model_used, ms, error}.", "model",
           [["MAIN: Ask our own AI", "Read the answers"], ["ALT: Ask with key", N]], grid=True,
           like="You hand over the form and read the ticks.", card=["Did it answer? {out.decision.ok|yesno}.", "It says this is a {out.decision.answers.intent.choice|words}. How sure, from 0 to 1: {out.decision.answers.intent.confidence}."])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 51 Normalize Message
# ---------------------------------------------------------------------------
def normalize():
    w = core("CORE_SUB_51", 51, "Normalize Message",
             "Turns a message from any channel into one common shape, ctx.message. MAIN: web form. "
             "ALT: email, WhatsApp, Telegram, any other webhook. A new channel = one new reader here.")
    start(w)
    switch(w, "Which channel?", "={{ $json.channel }}", ["form", "email", "whatsapp", "telegram"],
           labels={"form": "From the web form", "email": "From email", "whatsapp": "From WhatsApp", "telegram": "From Telegram"}, other="From any other place")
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
    subject: String(pick(raw, ['subject'])), text: String(pick(raw, ['message', 'enquiry', 'yourmessage', 'details', 'howcanwehelp'])),
    service_selected: String(pick(raw, ['service', 'serviceinterestedin', 'whatdoyouneed'])), attachments: [], is_auto_reply: false, external_id: '' } }) });
}
return out;
""")
    code(w, "ALT: Read email", common + r"""
  let fromName = '', fromEmail = '';
  if (raw.from && raw.from.value && raw.from.value[0]) { fromName = raw.from.value[0].name || ''; fromEmail = raw.from.value[0].address || ''; }
  else if (typeof raw.from === 'string') { const m = raw.from.match(/^(.*?)\s*<([^>]+)>/); if (m) { fromName = m[1].replace(/"/g, ''); fromEmail = m[2]; } else fromEmail = raw.from; }
  const h = raw.headers || {}; const hs = JSON.stringify(h).toLowerCase();
  const auto = /auto-submitted[^,]{0,30}auto-(replied|generated|notified)|x-autoreply|precedence[^,]{0,20}(bulk|auto_reply|junk)|x-auto-response-suppress/.test(hs) || /^(auto(matic)?[ -]?reply|out of office)/i.test(raw.subject || '');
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
  // A voice message, a picture or a file has no text for us. not_text says what it was, so that a person can open it.
  const what = { audio: 'a voice message', image: 'a picture', video: 'a video', document: 'a file', location: 'a place on the map', contacts: 'a contact card' }[m.type] || '';
  const tapped = (m.interactive || {}).button_reply || (m.interactive || {}).list_reply || {};
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'whatsapp', received_at: m.timestamp ? new Date(Number(m.timestamp) * 1000).toISOString() : new Date().toISOString(),
    sender: { name: (c.profile || {}).name || '', email: '', phone: m.from || '', handle: m.from || '' }, subject: '',
    text: (m.text || {}).body || (m.button || {}).text || tapped.title || (m[m.type] || {}).caption || '', service_selected: '', attachments: [], is_auto_reply: false, external_id: m.id || '',
    ...(what ? { not_text: what } : {}) } }) });
}
return out;
""")
    code(w, "ALT: Read Telegram", common + r"""
  const m = raw.message || raw; const f = m.from || {};
  const what = m.voice || m.audio ? 'a voice message' : m.photo ? 'a picture' : m.video ? 'a video' : m.document ? 'a file' : '';
  out.push({ json: Object.assign({}, ctx, { message: {
    channel: 'telegram', received_at: m.date ? new Date(m.date * 1000).toISOString() : new Date().toISOString(),
    sender: { name: [f.first_name, f.last_name].filter(Boolean).join(' '), email: '', phone: '', handle: String((m.chat || {}).id || f.id || '') },
    subject: '', text: m.text || m.caption || '', service_selected: '', attachments: [], is_auto_reply: false, external_id: String(m.message_id || ''),
    ...(what ? { not_text: what } : {}) } }) });
}
return out;
""")
    code(w, "ALT: Read other messages", common + r"""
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
  // An out-of-office note or a failed-delivery note is written by a machine, whatever channel brings it here.
  if (/^\s*(re: *)?(auto(matic)?[ -]?(reply|response)|out of (the )?office|undeliver(able|ed)|delivery (status notification|failure)|mail delivery (failed|subsystem)|returned mail)/i.test(m.subject || '')
    || /^(mailer-daemon|postmaster)@/.test(m.sender.email)) m.is_auto_reply = true;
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
    for i, n in enumerate(["MAIN: Read form", "ALT: Read email", "ALT: Read WhatsApp", "ALT: Read Telegram", "ALT: Read other messages"]):
        w.link("Which channel?", n, i)
        w.link(n, "Check and return")
    w.here = {"from": "The enquiry desk hands over one raw message from any channel.",
              "job": "We put the message into one clean shape, so each later step can read it.",
              "back": "The same note goes back with the tidy message and a number for it.",
              "example": "Arjun's email about a new home, just as it came from the inbox."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("READ THE MESSAGE",
           ["A message can come from the web form, email, WhatsApp or Telegram.",
            "Each place has its own reader, and only that one row runs.",
            "The reader finds the sender's name, email or phone, and the text.",
            "The email reader also cuts off old replies quoted under the message.",
            "For a voice message or a picture, we note what it was.",
            "It marks an auto-reply, so we never answer a machine."],
           "ctx.channel (form, email, whatsapp, telegram; anything else = any webhook), ctx.raw (what the trigger received). Each reader writes ctx.message {channel, received_at, sender {name, email, phone, handle}, subject, text, service_selected, attachments, is_auto_reply, external_id, not_text (WhatsApp and Telegram: what came when it was not text)}. A new channel = one new reader here.",
           "input",
           [["Start", "Which channel?", "MAIN: Read form"], [None, None, "ALT: Read email"], [None, None, "ALT: Read WhatsApp"], [None, None, "ALT: Read Telegram"], [None, None, "ALT: Read other messages"]],
           grid=True,
           like="You copy the name, the address and the text onto one form.",
           comes_in=["A raw message that came by {in.channel}, from {in.raw.from.value.0.name}.",
                     "Its subject line is \"{in.raw.subject}\"."],
           card=["It took the row for {out.message.channel}.",
                 "Sender: {out.message.sender.name}, {out.message.sender.email}.",
                 "The text starts: \"{out.message.text|line:2|clip:70}\"",
                 "Is it an auto-reply? {out.message.is_auto_reply|yesno}."])
    w.step("CHECK AND NUMBER IT",
           ["We trim the text and write the email in small letters.",
            "We keep the last ten digits of the phone number.",
            "We list any problem, such as an empty message or no way to reply.",
            "Last, the message gets its own number, used in every list."],
           "settings.limits.max_message_chars (optional, default 8000). Sets message.problems, message.sender.phone_digits, ctx.record_id.",
           "logic",
           [["Check and return"]],
           like="You check that the message can be answered and give it a number.",
           card=['Problems found: {out.message.problems|list}.', 'The number of this message is {out.record_id}.'])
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
  if (!['datatable', 'supabase', 'http_api', 'google_sheets'].includes(st.type)) throw new Error(`CORE SUB 63: settings.store.type is "${st.type}"; use datatable, supabase, google_sheets or http_api.`);
  const id = st.tables[r.table] || '';
  if (st.type === 'datatable' && (!id || String(id).startsWith('@@'))) throw new Error(`CORE SUB 63: table "${r.table}" has no Data Table id in settings.store.tables. Run install/install.py.`);
  if ((r.action === 'insert' || r.action === 'update') && !(r.data || {}).record_key) throw new Error('CORE SUB 63: data.record_key is required');
  // No limit asked for means every row. A cut list keeps the oldest rows and drops the newest, so nobody would see it.
  ctx._store = { type: st.type, action: r.action, table: r.table, table_id: id, where: (r.where || []).filter(c => c && c.field && c.value !== '' && c.value != null), data: r.data || {}, limit: r.limit || 0,
    sheet_doc: (st.google_sheets || {}).document_id || '', supabase_url: (st.supabase || {}).url || '', api_url: (st.http_api || {}).base_url || '' };
  return { json: ctx };
});
""")
    if_(w, "Other store?", "={{ $json._store.type !== 'datatable' }}",
        notes="True = an ALT store (Supabase, Google Sheets or your own API). False = n8n Data Tables, the default.")
    noop(w, "ALT: Use another store", notes="Carries the ALT path past the Data Tables box.")
    switch(w, "ALT: Which store?", "={{ $json._store.type }}", ["supabase", "http_api", "google_sheets"], fallback=False,
           labels={"supabase": "In Supabase", "http_api": "In another tool", "google_sheets": "In Google Sheets"})
    # ---- MAIN: Data Tables
    switch(w, "MAIN: Which action?", "={{ $json._store.action }}", ["find", "insert", "update", "list"], fallback=False,
           labels={"find": "Find rows", "insert": "Add a row", "update": "Update a row", "list": "List the rows"})
    code(w, "MAIN: Take each condition", r"""
const s = $input.first().json._store;
// Nothing to look for (no email and no phone, say) must still give an answer, "no rows". Without one the caller would stop with no word.
if (!s.where.length) return [{ json: { field: 'record_key', value: '(nothing to look for)' } }];
return s.where.map(c => ({ json: { field: c.field, value: String(c.value) } }));
""")
    dt_get(w, "MAIN: Find rows")
    code(w, "MAIN: Build the row", r"""
const s = $input.first().json._store;
return [{ json: Object.assign({}, s.data) }];
""")
    dt_write(w, "MAIN: Add the row", "insert")
    dt_write(w, "MAIN: Update row", "update")
    w.by_name["MAIN: Update row"]["alwaysOutputData"] = True
    code(w, "MAIN: Pick the list", r"""
const s = $input.first().json._store;
return [{ json: { list: true } }];
""")
    dt_get(w, "MAIN: List rows", filtered=False)
    # ---- ALT: Supabase (PostgREST)
    code(w, "ALT: Build Supabase request", r"""
// PostgREST: /rest/v1/<table>. Table names in Supabase = settings.store.tables keys.
return $input.all().map((item) => {
  const s = item.json._store; const base = s.supabase_url.replace(/\/$/, '') + '/rest/v1/' + encodeURIComponent(s.table);
  // Supabase hands out 1,000 rows at a time. The next step asks again until a page is not full; order keeps the pages apart.
  let method = 'GET', url = base + '?select=*&order=record_key&limit=1000', body = null;
  // 'find' takes a row that fits any one of the conditions, as the main way does.
  if (s.action === 'find') { const any = s.where.length ? s.where : [{ field: 'record_key', value: '(nothing to look for)' }];
    url += '&or=' + encodeURIComponent('(' + any.map(c => `${c.field}.eq."${String(c.value).replace(/(["\\\\])/g, '\\\\$1')}"`).join(',') + ')'); }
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
           "sendBody": "={{ $json.method !== 'GET' }}", "contentType": "raw", "rawContentType": "application/json", "body": "={{ $json.body }}",
           "options": {"timeout": 30000, "pagination": {"pagination": {
               "paginationMode": "updateAParameterInEachRequest",
               "parameters": {"parameters": [{"type": "qs", "name": "offset", "value": "={{ $pageCount * 1000 }}"}]},
               "paginationCompleteWhen": "other",
               "completeExpression": "={{ $json.method !== 'GET' || !Array.isArray($response.body) || $response.body.length < 1000 }}",
               "limitPagesFetched": True, "maxRequests": 200}}}},
          notes="ALT. Credential: Header Auth 'AutoFlow Supabase Key' (apikey). Also set Authorization: Bearer <same key> if RLS needs it.",
          retryOnFail=True, maxTries=3, waitBetweenTries=2000, alwaysOutputData=True)
    # ---- ALT: Google Sheets
    code(w, "ALT: Build Sheets request", r"""
// One item per condition: the sheet is searched once for each, and the rows are put together at the end.
const s = $input.first().json._store;
if (s.action === 'insert' || s.action === 'update') return [{ json: Object.assign({ _action: s.action }, s.data) }];
if (s.action === 'list') return [{ json: { _action: 'list' } }];
return (s.where.length ? s.where : [{ field: 'record_key', value: '(nothing to look for)' }]).map(c => ({ json: { _action: 'find', field: c.field, value: String(c.value) } }));
""")
    switch(w, "ALT: Sheets action?", "={{ $json._action }}", ["find", "insert", "list", "update"], fallback=False,
           labels={"find": "Find rows", "insert": "Add a row", "list": "List the rows", "update": "Update a row"})
    sheets(w, "ALT: Find in Sheets", "read")
    sheets(w, "ALT: Add to Sheets", "append")
    sheets(w, "ALT: Update in Sheets", "appendOrUpdate")
    sheets(w, "ALT: List Sheets", "read", filtered=False)
    # ---- ALT: HTTP API
    http(w, "ALT: Ask other tool", "POST", "={{ $json._store.api_url }}/records",
         "={{ JSON.stringify({ action: $json._store.action, table: $json._store.table, where: $json._store.where, data: $json._store.data, limit: $json._store.limit }) }}",
         auth="httpHeaderAuth", notes="ALT. Any API that takes {action, table, where, data} and returns {rows: [...]}. Use for a CRM bridge.",
         on_error=None)
    COLLECT = r"""
// Puts the rows back on the original context: ctx.store_result = { rows, count, action, table }.
const ctx = $('Read request').first().json;
// A step that is switched off hands on the request itself. That is not a row, and "no rows" would be a wrong answer.
if (ctx._store.type !== 'datatable' && $input.all().some((it) => { const j = it.json || {}; return j._store || j._action || (j.method && j.url && 'body' in j); }))
  throw new Error(`CORE SUB 63: the step that reads and writes in ${ctx._store.type} is switched off. Add its credential and switch it on, or set settings.store.type back to datatable.`);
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
// A change to a row that is not there must be seen. Before, the rest of the work stopped with no word.
if (s.action === 'update' && s.type === 'datatable' && !rows.length) throw new Error(`CORE SUB 63: the list "${s.table}" has no row "${s.data.record_key}", so nothing was changed.`);
delete ctx._store;
ctx.store_result = { rows: s.limit ? rows.slice(0, s.limit) : rows, count: rows.length, action: s.action, table: s.table };
return [{ json: ctx }];
"""
    for nm in ("MAIN: Collect rows", "ALT: Collect rows"):
        code(w, nm, COLLECT, notes="Ending. Puts the rows on ctx.store_result.")
    w.chain("Start", "Read request", "Other store?")
    w.link("Other store?", "ALT: Use another store", 0)
    w.link("Other store?", "MAIN: Which action?", 1)
    w.link("MAIN: Which action?", "MAIN: Take each condition", 0)
    w.link("MAIN: Which action?", "MAIN: Build the row", 1)
    w.link("MAIN: Which action?", "MAIN: Build the row", 2)
    w.link("MAIN: Which action?", "MAIN: Pick the list", 3)
    w.chain("MAIN: Take each condition", "MAIN: Find rows", "MAIN: Collect rows")
    switch(w, "MAIN: Add or update?", "={{ $('Read request').first().json._store.action }}", ["insert", "update"], fallback=False,
           labels={"insert": "Add a row", "update": "Update a row"})
    w.link("MAIN: Build the row", "MAIN: Add or update?")
    w.link("MAIN: Add or update?", "MAIN: Add the row", 0)
    w.link("MAIN: Add or update?", "MAIN: Update row", 1)
    w.link("MAIN: Add the row", "MAIN: Collect rows")
    w.link("MAIN: Update row", "MAIN: Collect rows")
    w.chain("MAIN: Pick the list", "MAIN: List rows", "MAIN: Collect rows")
    w.chain("ALT: Use another store", "ALT: Which store?")
    w.link("ALT: Which store?", "ALT: Build Supabase request", 0)
    w.link("ALT: Which store?", "ALT: Ask other tool", 1)
    w.link("ALT: Which store?", "ALT: Build Sheets request", 2)
    w.chain("ALT: Build Supabase request", "ALT: Call Supabase", "ALT: Collect rows")
    w.link("ALT: Ask other tool", "ALT: Collect rows")
    w.link("ALT: Build Sheets request", "ALT: Sheets action?")
    w.link("ALT: Sheets action?", "ALT: Find in Sheets", 0)
    w.link("ALT: Sheets action?", "ALT: Add to Sheets", 1)
    w.link("ALT: Sheets action?", "ALT: List Sheets", 2)
    w.link("ALT: Sheets action?", "ALT: Update in Sheets", 3)
    for n in ("ALT: Find in Sheets", "ALT: Add to Sheets", "ALT: List Sheets", "ALT: Update in Sheets"):
        w.link(n, "ALT: Collect rows")
    N = None
    w.here = {"from": "Any workflow that needs something from a list hands over one small request.",
              "job": "We find, add, update or list rows in whichever list the request names.",
              "back": "The note goes back together with the rows that were found or written.",
              "example": "The request to add Arjun as a new lead to the leads list."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 1}
    w.step("READ THE REQUEST",
           ["Every request names one list and one of four possible jobs.",
            "The four jobs are to find, add, update, or list rows.",
            "We check the request carefully, so a bad one fails here with a clear message.",
            "After that, we work out where this business keeps its lists."],
           "ctx.store_request {action: find | insert | update | list, table, where: [{field, value}], data, limit}. settings.store {type: datatable | supabase | google_sheets | http_api, tables: {name: id}}. insert and update need data.record_key.",
           "logic",
           [["Start", "Read request", "Other store?"]],
           like="You read the request slip, which names a list and the job to do.",
           comes_in=["A request to {in.store_request.action|say:find=find rows;insert=add a row;update=update a row;list=list rows}, in the {in.store_request.table} list.",
                     "The row is for {in.store_request.data.name}."],
           card=["The lists are kept in {out._store.type|say:datatable=n8n's own tables;supabase=Supabase;google_sheets=Google Sheets;http_api=another tool}.",
                 "Job to do: {out._store.action|say:find=find;insert=add;update=update;list=list}."])
    w.step("USE N8N'S OWN TABLES",
           ["Each of the four jobs has its own row here, and only one row runs.",
            "Finding looks for the rows that match, one condition at a time.",
            "Add writes a new row, and update changes the row with the same key.",
            "If that row is not there, the run stops with a clear error.",
            "List gives back every row of the list that was named.",
            "The top row only carries a request past this box to the next one."],
           "n8n Data Tables created by install.py (ids in settings.store.tables). Every table has a record_key column. This is the way shown in the demo.",
           "write",
           [["ALT: Use another store", N, N, N, N],
            ["MAIN: Which action?", "MAIN: Take each condition", "MAIN: Find rows", N, "MAIN: Collect rows"],
            [N, "MAIN: Build the row", "MAIN: Add or update?", "MAIN: Add the row", N],
            [N, N, N, "MAIN: Update row", N],
            [N, "MAIN: Pick the list", N, "MAIN: List rows", N]],
           grid=True,
           like="You open the right drawer and do the one job on the slip.",
           card=["A row is added to {rows_added.0.table}: {rows_added.0.row.name}, {rows_added.0.row.email}.",
                 "Rows handed back: {out.store_result.count}."])
    w.step("USE ANOTHER STORE INSTEAD",
           ["Some clients keep their lists in Supabase, in Google Sheets, or in another tool.",
            "This box can do the same four jobs in any of those places.",
            "It is already built, but someone must set it up and test it first.",
            "If its step is still switched off, the run stops with an error."],
           "ALT credentials: Header Auth 'AutoFlow Supabase Key', Google Sheets OAuth2, Header Auth 'AutoFlow Store API Key'. settings.store.supabase.url, google_sheets.document_id, http_api.base_url.",
           "write",
           [["ALT: Which store?", "ALT: Build Supabase request", "ALT: Call Supabase", N, "ALT: Collect rows"],
            [N, "ALT: Ask other tool", N, N, N],
            [N, "ALT: Build Sheets request", "ALT: Sheets action?", "ALT: Find in Sheets", N],
            [N, N, N, "ALT: Add to Sheets", N],
            [N, N, N, "ALT: List Sheets", N],
            [N, N, N, "ALT: Update in Sheets", N]],
           grid=True,
           like="You do the very same job inside the client's own filing system.",
           card_skipped="The demo keeps its lists in n8n's own tables.")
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
    code(w, "Sort new or known", r"""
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
    code(w, "Build the message row", r"""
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
    w.chain("Start", "Build match keys", "Find the person", "Sort new or known", "Save the person", "Build the message row",
            "Save the message", "Return result")
    w.here = {"from": "The enquiry desk hands over one tidy message with the sender's details.",
              "job": "We find the sender in the people list, or add them, and save the message.",
              "back": "The note goes back and says if the person is new or known.",
              "example": "Arjun writes for the first time, so a new row is made."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("FIND THE PERSON",
           ["We search by email address first, then by phone number, then by chat name.",
            "The first match wins, and one person is never listed twice."],
           "ctx.message.sender, ctx.match_request {people_table, messages_table, follow_up_days}. Calls CORE SUB 63 (find).",
           "logic",
           [["Start", "Build match keys", "Find the person"]],
           like="You look in the people list to see if this person wrote before.",
           comes_in=['A tidy message from {in.message.sender.name}, {in.message.sender.email}.'],
           card=["We searched the {out.store_request.table} list for {out.store_request.where.0.value}.",
                 "Rows found: {out.store_result.count}."])
    w.step("SAVE THE PERSON",
           ["A new person gets a new row with their name and contact details.",
            "A known person keeps the row, and we update the last contact date.",
            "We note if this is a customer, or someone who wrote again soon."],
           "Table ctx.match_request.people_table (SAL-1: sal_leads). Sets ctx.person {record_key, is_new, is_customer, is_follow_up, service_interest, status, owner, earlier_messages}. Calls CORE SUB 63 (insert or update).",
           "write",
           [["Sort new or known", "Save the person"]],
           like="You add a new person, or update the row of a person you know.",
           card=["Is {out.message.sender.name|first} new to us? {out.person.is_new|yesno}.",
                 "Already a customer? {out.person.is_customer|yesno}. Wrote again soon? {out.person.is_follow_up|yesno}.",
                 "A row is written for {out.store_result.rows.0.name}, with the status {out.store_result.rows.0.status}."])
    w.step("SAVE THE MESSAGE",
           ["The message gets its own row, linked to the person's row.",
            "The row starts with the status received, and later steps fill in the rest."],
           "Table ctx.match_request.messages_table (SAL-1: sal1_enquiries), key = ctx.record_id. Calls CORE SUB 63 (insert). Removes store_request and store_result.",
           "write",
           [["Build the message row", "Save the message", "Return result"]],
           like="You file the message under the person's name, so nothing gets lost.",
           card=["A row is added for the message, with the status {rows_added.0.row.status}.",
                 "It is linked to the person's row, {rows_added.0.row.person_key}."])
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
    code(w, "Check the fixed rules", SERVICE_BY_WORDS_JS + r"""
// Clear cases never reach the model. settings.classify can add patterns.
const SPAM = [/crypto|bitcoin|forex|casino|lottery|passive income/i, /page one of google|seo (audit|services)|rank(ing)? (higher|on google)/i,
  /pre-?approved .*loan|your loan (is |has been )?approved/i, /click here to claim/i, /attached invoice and confirm payment/i];
// A person who asks for something ("we need SEO services") is not sending spam, even if the words are the same. The AI looks at it then.
const ASKS = /\b(we|i) (also |really |urgently )?(need|want|require|am looking for|are looking for|would like)\b|\band (need|want) (to|a|an|some|help)\b|(?<!\byou )\b(looking for|in need of)\b|\bchahi(ye|e)\b|\bchaht[aie]\b|\b(can|could|do|will) you (please )?(help|do|offer|provide|give|share|send|also)\b/i;
const OFFERS = /\b(want|like|love|happy|wish) to (offer|propose|introduce|present|share|discuss|help you)\b|\b(we|i) (can |will )?(offer|provide|guarantee|boost|help (you|your)|get you|rank (you|your))|\b(our|my) (team|agency|company|experts?|services|packages?)\b|\byour (website|site|business|ranking|page|google)|\bclick here\b|\blowest price|\bwe are (an? )?[a-z ]{0,30}(agency|company)\b/i;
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
  else if (SPAM.concat(extra).some(r => r.test(t)) && !(ASKS.test(t) && !OFFERS.test(t))) c = { intent: 'spam', reason: 'spam pattern' };
  else if (notSales.some(r => r.test(t)) && !p.is_customer && !named) c = { intent: 'other', reason: 'not a sales message' };
  else if (p.is_customer) c = { intent: 'existing_customer', reason: 'sender is a customer' };
  else if (p.is_follow_up) c = { intent: 'follow_up', urgency: 'high', service: p.service_interest || '', reason: 'same person wrote again' };
  ctx.classification = c ? Object.assign({ urgency: 'normal', service: '', missing_fields: [], language: 'en', confidence: 1, source: 'rules', decided: true }, c)
                         : { decided: false };
  return { json: ctx };
});
""")
    if_(w, "Decided by rules?", "={{ $json.classification.decided }}")
    code(w, "Write the AI question", r"""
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
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    code(w, "Check answer", SERVICE_BY_WORDS_JS + r"""
// Never trust the model blindly: labels must be from the allowed lists.
const URGENT = /\b(today|right away|urgent(ly)?|asap|emergency|severe|within (two|three|five|\d+) days|expires in)\b/i;
// Detectors for typed details. Words a customer uses for a day, a time of day, a time frame or a year.
// 24 Dec 2026: relative days ("in two weeks"), events ("before the wedding"), Hinglish and Hindi. Before, the AI read these
// right and this step threw them away, so the customer was asked again (27 times in 301 enquiries). test_ai_steps.js holds the
// words that must count, and the ones that must not ("pain for two weeks", "after 5 days").
const D = {
  num: '(?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|a few|few|a couple of|couple of|\\d{1,3})',
  numHi: '(?:ek|do|teen|char|chaar|paanch|panch|chhe|cheh|saat|aath|das|kuch|\\d{1,3})',
  mon: '(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)',
  day: '(?:mon|tues|wednes|thurs|fri|satur|sun)day',
  dayHi: '(?:som|mangal|budh|guru|shukra|shani|ravi|it)(?:v|w)aa?r',
  fest: '(?:diwali|deepavali|dussehra|navratri|holi|eid|christmas|xmas|new year|pongal|onam|rakhi|raksha bandhan|ganesh chaturthi)',
  event: '(?:deadline|announcement|launch|event|wedding|shaadi|opening|inauguration|exams?|season|meeting|trip|journey|travel|function|festival|audit|hearing|interview|party|birthday|conference|expo|exhibition|admission|due date)',
  // not a day to come: "kal se dard hai" (since yesterday), "aaj tak" (until now), "kal ki meeting" (one that is there already)
  from: '(?! (?:(?:raat |subah |shaam |sham )?se|tak koi|tak nahi|ki|ka|jo|mila|hua|ke (?!liye|baad|pehle|andar)[a-z]+)\\b)',
};
const RELATIVE = [
  `(?:with)?in (?:about |around |roughly |under |the )?(?:next |coming )?${D.num}(?: ?(?:to|or|-) ?${D.num})? (?:day|week|month)s?\\b(?! ago)`,
  `(?:by|before|till|until|around|at|towards) (?:the )?(?:(?:very )?(?:end|start|beginning|middle) of |early |mid |late )(?:the |this |next )?(?:day|week|month|quarter|year|${D.mon})`,
  `(?:by|before|till|until) (?:the |this |next )?(?:week|month|quarter|year)[ -]?end`,
  `(?:before|by|around|till|until|on) ${D.fest}`,
  `(?:aaj|kal|parso|parson)\\b${D.from}`,
  `(?:is|iss|agle|agla|agli) (?:hafte|hafta|week|mahine|mahina|month)(?: ke)?(?: (?:end|aakhir|akhir|shuru))?(?: (?:tak|mein|me|main))?`,
  `(?:is|iss) (?:hafte|mahine) ke (?:end|aakhir) tak`,
  `${D.numHi} (?:din|dino|dinon|hafte|hafton|mahine|mahino|mahinon) (?:mein|me|main|ke andar|ke bheetar|tak)`,
];
const HINDI_DAY = '(?:आज|कल|परसों)(?! (?:रात |सुबह |शाम )?से)|(?:इस|अगले) (?:हफ्ते|हफ़्ते|सप्ताह|महीने)|(?:सोम|मंगल|बुध|गुरु|शुक्र|शनि|रवि)वार';
const words = (list, hindi) => new RegExp(`\\b(?:${list.join('|')})(?![a-z0-9])${hindi ? '|' + hindi : ''}`, 'i');
const TYPE_RX = {
  date: words([...RELATIVE, 'today', 'tomorrow', 'tomm?orr?ow', 'tmrw', 'tmr', 'tmrow', '2mrw', 'tonight', 'day after tomorrow', 'this (?:week|weekend|month)', 'next (?:week|month)',
    `(?:next |this |coming |on )?${D.day}`, `(?:agle |is )?${D.dayHi}`, 'weekend', 'any ?day', '\\d{1,2}(?:st|nd|rd|th)', '\\d{1,2}[\\/.-]\\d{1,2}(?:[\\/.-]\\d{2,4})?',
    '(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.? \\d{1,2}', '\\d{1,2} (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*'], HINDI_DAY),
  time: words(['\\d{1,2}(?::\\d{2})? ?(?:am|pm)', '\\d{1,2}:\\d{2}', '\\d{1,2}(?::\\d{2})? baje', 'morning', 'afternoon', 'evening', '(?<!last )night', 'noon', 'midday', 'lunch ?time', 'after (?:work|office|school|lunch)',
    // "after 5", "before 6 is best": a clock time only when no thing is counted after the number ("after 5 days", "around 11 people").
    `(?:after|before|around|post|by) (?:1[0-2]|[1-9])(?:ish)?(?=$|[.,;!?)](?!\\d)| (?:works?|is|would|will|if|please|on|or|and|suits?|onwards?|ideally|only|baje|today|tomorrow|any|o'?clock|in the (?:morning|evening|afternoon)|${D.day})\\b)`,
    '(?:subah|shaam|sham|dopahar)(?! se\\b)', '(?<!kal )raat(?! se\\b)'], '(?:सुबह|शाम|दोपहर)(?! से)'),
  // a time frame: "as early as possible", "within two months", "before September", "before the wedding", "next quarter"
  when: words([...RELATIVE, 'as (?:soon|early) as possible', 'asap', 'immediately', 'at the earliest', 'urgent(?:ly)?', 'today', 'tomorrow', 'jald[i]? se jald[i]?', 'jitni jaldi', 'turant',
    `(?:over |during |in )?(?:the )?(?:next|coming) ${D.num} (?:day|week|month|year)s?`, '(?:this|next|coming) (?:week|month|quarter|year)',
    '(?:with)?in (?:a|an|one|two|three|four|five|six|\\d+) (?:day|week|month|year)s?',
    '(?:by|before|after|from|until|till|in|around) (?:the )?(?:end of |early |mid |late |next |this )?(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|(?:mon|tues|wednes|thurs|fri|satur|sun)day|week|month|quarter|year|(?:19|20)\\d{2})',
    `(?:before|by|ahead of|in time for|till|until) (?:the |our |my |his |her |their |this |next |an? )(?:[a-z]+ ){0,3}?${D.event}`,
    `(?:\\d{1,2}(?:st|nd|rd|th)? )?${D.mon} (?:se|tak|mein|ke baad|ke pehle|se pehle)`,
    '(?:timelines?|deadline|dates?|timings?) (?:is |are |hai )?(?:quite |very |fully |pretty )?flexible', 'flexible (?:timeline|deadline|(?:on|with|about) (?:the |our )?(?:timelines?|dates?|deadline|timing))',
    'no (?:fixed |hard |strict )(?:date|timeline|deadline)', 'no (?:rush|hurry)', 'whenever'], HINDI_DAY),
  year: words(['(?:last|this|current|previous|past|next|coming) (?:(?:two|three|four|five|\\d+) )?(?:financial |tax |fiscal |assessment )?years?', '(?:fy|ay) ?\\d{2,4}(?:-\\d{2,4})?', '(?:19|20)\\d{2}(?:-\\d{2,4})?',
    '(?:is|iss|pichle|pichhle|pichla|agle|gaye) (?:(?:do|teen|\\d) )?(?:financial )?(?:saal|sal)'], '(?:इस|पिछले|अगले) साल'),
};
// A detail gets a detector from its own label, with no setting. settings.field_types overrides it ("none" hands the detail back to the model).
const AUTO_TYPE = [[/\b(timeline|deadline|time ?frame|by when|how soon)\b/i, 'when'], [/\byear\b/i, 'year'], [/\bdate\b/i, 'date'], [/\btime\b/i, 'time']];
const URGENT_CUE = /\b(pain|painful|hurts?|hurting|ache|aching|swollen|swelling|emergency|urgent(ly)?|asap|immediately|right away|today|tonight|deadline|last date|due (date|today|tomorrow))\b/i;
// Risk cues in the customer's own words. A hit can only RAISE new_enquiry to a label that needs approval, never lower one.
// settings.classify.extra_price_patterns and extra_advice_patterns add client words.
const PRICE_Q = /\b(price|prices|pricing|cost|costs|charges?|fees?|rates?|retainers?|quote|quotation|discount|how much)\b/i;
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
    if_(w, "Use the small AI?", "={{ ['box', 'api'].includes(((($json.settings || {}).decision) || {}).route) }}")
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
    run_sub(w, "Ask the small AI", "CORE_SUB_71")
    code(w, "Read its answer", SERVICE_BY_WORDS_JS + r"""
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
    noop(w, "Skip: no small AI", notes="Lane node: settings.decision.route is off, so the text model is asked as before.")
    w.chain("Start", "Check the fixed rules", "Decided by rules?")
    noop(w, "Skip: already decided", notes="Lane node: carries rule-decided messages past the model.")
    w.link("Decided by rules?", "Skip: already decided", 0)
    w.link("Skip: already decided", "Return result")
    w.link("Decided by rules?", "Use the small AI?", 1)
    w.link("Use the small AI?", "Build decision questions", 0)
    w.link("Use the small AI?", "Skip: no small AI", 1)
    w.chain("Build decision questions", "Ask the small AI", "Read its answer", "Sure enough?")
    w.link("Sure enough?", "Check answer", 0)
    w.link("Sure enough?", "Write the AI question", 1)
    w.link("Skip: no small AI", "Write the AI question")
    w.chain("Write the AI question", "Ask the AI", "Check answer", "Return result")
    N = None
    w.here = {"from": "The enquiry desk hands over one saved message and what we know of the sender.",
              "job": "We give the message its labels: its kind, how urgent, which service, what is missing.",
              "back": "The note goes back with the labels, ready for the next choice.",
              "example": "Arjun's message, which the fixed rules leave for the AI to read."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("CHECK THE FIXED RULES",
           ["Fixed rules catch spam, auto-replies and empty messages.",
            "They also catch a job seeker or a seller who is not a customer.",
            "A person we already serve is marked as a known customer.",
            "A person who wrote again soon is marked as urgent.",
            "Every other message goes on to the AI."],
           "ctx.message, ctx.person, settings.classify (extra_spam_patterns, not_sales_patterns, extra_not_sales_patterns), settings.services. Sets ctx.classification.decided.",
           "logic",
           [["Start", "Check the fixed rules", "Decided by rules?"]],
           like="You first check for the easy cases that need no thinking.",
           comes_in=["A saved message from {in.message.sender.name}.",
                     "Is the sender new? {in.person.is_new|yesno}. A customer? {in.person.is_customer|yesno}."],
           card=["Did a fixed rule decide? {out.classification.decided|yesno}.",
                 "{out.classification.decided|say:true=The labels are set, and the AI is not asked;false=No fixed rule fits, so the AI will read the message}."])
    w.step("ASK THE AI FOR LABELS",
           ["We tell the AI the services, the details we need and the message.",
            "The AI gives the kind of message, the service and how urgent it is.",
            "For each detail, it must copy the exact words the sender used.",
            "A small, fast AI can answer first, when that setting is on.",
            "The bottom row only carries messages that the rules already decided."],
           "settings.decision (route off | box | api, threshold), CORE SUB 71 (decision model), CORE SUB 50 (text model), settings.services, settings.field_labels, settings.classify.intents.",
           "model",
           [["Use the small AI?", "Build decision questions", "Ask the small AI", "Read its answer", "Sure enough?", N, N],
            [N, "Skip: no small AI", N, N, N, "Write the AI question", "Ask the AI"],
            ["Skip: already decided", N, N, N, N, N, N]],
           grid=True,
           like="You ask a helper to read the message and fill in a short form.",
           card=["The AI's answer: kind {out.llm.data.intent|words}, service {out.llm.data.service}, urgent {out.llm.data.urgency|say:high=yes;*=no}.",
                 "Words it copied for the details: {out.llm.data.details|given|list}."])
    w.step("CHECK THE LABELS",
           ["We keep only labels from our own list.",
            "A detail counts only if its words are really in the message.",
            "Dates and times are found by fixed rules, not by the AI.",
            "A price or advice question is marked, so a person must approve the reply.",
            "An urgent message is asked nothing more, and the team calls first.",
            "If the AI failed, the kind is unknown and a safe reply is used."],
           "settings.classify (intents, extra_price_patterns, extra_advice_patterns, extra_urgent_patterns), settings.services[].required_fields, settings.field_types, settings.field_cues. Sets ctx.classification {intent, urgency, service, missing_fields, given_details, risk, source, reason}.",
           "logic",
           [["Check answer", N], [N, N], [N, "Return result"]],
           grid=True,
           like="You check the helper's form before you trust it.",
           card=["Kind: {out.classification.intent|words}. Urgent: {out.classification.urgency|say:high=yes;*=no}. Service: {out.classification.service}.",
                 "Details given: {out.classification.given_details|values|list}.",
                 "Still missing: {out.classification.missing_fields|list}.",
                 "Who decided? {out.classification.source|say:model=The AI, and then our checks;rules=The fixed rules;fallback=Nobody, because the AI failed}."])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 54 Draft Message
# ---------------------------------------------------------------------------
def draft():
    w = core("CORE_SUB_54", 54, "Draft Message",
             "Writes a message (reply, follow-up, reminder) in the business's voice. Checks its own draft for prices, "
             "advice and promises. Uses a fixed template when the model fails, so a reply always exists.")
    start(w)
    code(w, "Write the AI brief", r"""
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
    if_(w, "Fixed reply only?", "={{ ($json.draft_request || {}).template_only === true }}",
        notes="True for a price or advice question: the fixed template writes the reply, so the model is not called.")
    noop(w, "Skip the AI", notes="Lane node: template-only replies go straight to the check step.")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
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
    w.chain("Start", "Write the AI brief", "Fixed reply only?")
    w.link("Fixed reply only?", "Skip the AI", 0)
    w.link("Skip the AI", "Check draft")
    w.link("Fixed reply only?", "Ask the AI", 1)
    w.link("Ask the AI", "Check draft")
    w.here = {"from": "A workflow hands over one message and says what kind of reply it needs.",
              "job": "We write a short, safe reply in the voice of the business.",
              "back": "The note goes back with the reply and a mark if a person must approve.",
              "example": "The reply to Arjun, with a thank-you and a question about the start date."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("BRIEF THE AI",
           ["We tell the AI who the business is and how it speaks.",
            "We ban prices, advice and promised dates in the reply.",
            "The AI is asked for two short sentences and a subject line.",
            "A price or advice question skips the AI and gets a fixed reply."],
           "ctx.draft_request {purpose, to_name, ask_for, context, template_only | template_key + fields}, settings.business (name, industry, city, tone, facts).",
           "logic",
           [["Start", "Write the AI brief", "Fixed reply only?"]],
           like="You tell a new helper what to write and what never to say.",
           comes_in=["A request for a reply to {in.draft_request.to_name}.",
                     "The reply must ask for: {in.draft_request.ask_for|list}."],
           card=["The brief for the AI starts: \"{out.llm_request.system|sentence}\"",
                 "Is a fixed reply enough here? {out.draft_request.template_only|yesno}."])
    w.step("ASK THE AI",
           ["The top row sends the brief to the AI and asks for the two sentences.",
            "The bottom row is the short way, used when a fixed reply is enough."],
           "CORE SUB 50 (settings.ai). Skipped for template-only replies.",
           "model",
           [["Ask the AI"], ["Skip the AI"]],
           stack=True,
           like="You hand over the brief and wait for the two sentences.",
           card=["The thank-you line from the AI: \"{out.llm.data.thanks}\"",
                 "Its next-step line: \"{out.llm.data.next_step}\""])
    w.step("BUILD AND CHECK THE REPLY",
           ["We add the greeting, the question for missing details and the sign-off.",
            "We check the reply for prices, advice and promises.",
            "A reply that fails a check is thrown away, and a fixed reply is used.",
            "A fixed reply is also used when the AI did not answer.",
            "So a reply always exists, even on a bad day."],
           "settings.templates (default, price_reply, advice_reply, subject; all optional), settings.business.signature. Sets ctx.draft {subject, text, risk_flags, needs_approval, used_fallback, source, replaced_for}.",
           "logic",
           [["Check draft"]],
           like="You add the greeting and the sign-off, then check every word.",
           card=["The reply opens: \"{out.draft.text|line:1}\"",
                 "It asks: \"{out.draft.text|line:3}\"",
                 "It signs off: \"{out.draft.text|line:4}\"",
                 "Written by {out.draft.source|say:model=the AI, and then checked;template_rule=a fixed reply, by rule;template_fallback=a fixed reply, as a back-up;template_system=a fixed reply for system messages}. Risky words found: {out.draft.risk_flags|list}."])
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
    code(w, "Write the alert", r"""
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
    head: `<b>${esc(tag + (s.system || ''))}</b> ${esc(a.title || '')}`,
    plain: `${tag}${s.system || ''} ${a.title || ''}\n${a.text}${a.link ? '\n' + a.link : ''}`, subject: `${tag}${s.system || ''}: ${a.title || a.kind}` };
  return { json: ctx };
});
""")
    if_(w, "Skip this alert?", "={{ $json._alert.skip }}")
    switch(w, "Which alert channel?", "={{ $json._alert.channel }}", ["telegram", "slack", "email", "webhook"], fallback=False,
           labels={"telegram": "By Telegram", "slack": "By Slack", "email": "By email", "webhook": "By web link"})
    code(w, "Make parts that fit", r"""
// Telegram takes 4,096 characters at most and refuses the rest. A long alert goes out in parts, cut between two lines.
const esc = (t) => String(t || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const ROOM = 3500; const out = [];
for (const item of $input.all()) { const ctx = item.json; const a = ctx._alert;
  const lines = a.plain.split('\n').slice(1).flatMap((l) => l.match(/[\s\S]{1,700}/gu) || ['']);
  const parts = [[]]; let size = 0;
  for (const l of lines) { const n = esc(l).length + 1; if (size + n > ROOM && parts[parts.length - 1].length) { parts.push([]); size = 0; } parts[parts.length - 1].push(l); size += n; }
  parts.forEach((p, i) => out.push({ json: Object.assign({}, ctx, { _alert: Object.assign({}, a, { html: `${a.head}${parts.length > 1 ? ` (part ${i + 1} of ${parts.length})` : ''}\n${esc(p.join('\n'))}` }) }) })); }
return out;
""")
    telegram(w, "MAIN: Post to Telegram", "={{ $json._alert.chat_id }}", "={{ $json._alert.html }}")
    slack(w, "ALT: Post to Slack", "={{ $json._alert.slack_channel }}", "={{ $json._alert.plain }}")
    email_send(w, "ALT: Send by email", "={{ $json._alert.email_from }}", "={{ $json._alert.email_to }}", "={{ $json._alert.subject }}",
               "={{ $json._alert.plain }}")
    http(w, "ALT: Send by web link", "POST", "={{ $json._alert.webhook_url }}",
         "={{ JSON.stringify({ text: $json._alert.plain, system: $json.settings.system }) }}", on_error=None)
    code(w, "Return result", r"""
const starts = $('Write the alert').all();
// A step that is switched off lets the alert through, with our own _alert still on it. An alert that nobody got must not look sent.
const off = $input.all().map((x) => (x.json || {})._alert).find((x) => x && !x.skip);
if (off) throw new Error(`Nobody got this alert: the step that posts by ${off.channel} is switched off in CORE SUB 61. Add its credential and switch it on, or pick another settings.alert.channel.`);
return starts.map((s) => { const ctx = s.json; ctx.alerted = { channel: ctx._alert.channel, skipped: !!ctx._alert.skip, reason: ctx._alert.skip_reason || '', at: new Date().toISOString() }; delete ctx._alert; delete ctx.alert; return { json: ctx }; });
""")
    w.chain("Start", "Write the alert", "Skip this alert?")
    noop(w, "Skip: no alert", notes="Lane node: skipped alerts go straight to the return step.")
    w.link("Skip this alert?", "Skip: no alert", 0)
    w.link("Skip: no alert", "Return result")
    w.link("Skip this alert?", "Which alert channel?", 1)
    for i, n in enumerate(["MAIN: Post to Telegram", "ALT: Post to Slack", "ALT: Send by email", "ALT: Send by web link"]):
        w.link("Which alert channel?", n if i else "Make parts that fit", i)
        w.link(n, "Return result")
    w.link("Make parts that fit", "MAIN: Post to Telegram")
    w.here = {"from": "A workflow hands over a short note that the team must see.",
              "job": "We post the note where the team reads its alerts.",
              "back": "The note goes back and says if the alert was sent or skipped.",
              "example": "The team alert about Arjun's new enquiry, sent to the team chat."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 1}
    w.step("WRITE THE ALERT",
           ["We build the alert text, with a tag for a test run or an urgent case.",
            "We look up where the team wants its alerts.",
            "The alert is skipped when it is not needed or the stop switch is on.",
            "In a real run, a missing address is an error, so alerts never go quiet."],
           "ctx.alert {text, title, urgent, kind, skip, link, to_chat_id}, settings.alert {channel: telegram | slack | email | webhook | off, telegram_chat_id, slack_channel, email_to, webhook_url}, settings.dry_run, settings.kill_switch.",
           "logic",
           [["Start", "Write the alert", "Skip this alert?"]],
           like="You write the note for the team board, with a clear headline.",
           comes_in=["An alert to send, with the headline \"{in.alert.title}\".",
                     "Is it urgent? {in.alert.urgent|yesno}."],
           card=["The alert will go by {out._alert.channel}, to the chat {out._alert.chat_id}.",
                 "It starts: \"{out._alert.plain|line:1}\"",
                 "Will it be skipped? {out._alert.skip|yesno}."])
    w.step("SEND IT TO THE TEAM",
           ["Each row sends the alert through one tool, and only one row runs.",
            "The top row uses Telegram, which is the way shown in the demo.",
            "Telegram refuses a very long text, so we send that in parts.",
            "The other rows use Slack, email, or a web link to another tool.",
            "If the step of that tool is switched off, the run stops with an error.",
            "The last row only carries an alert that was skipped earlier.",
            "At the end we mark the alert as sent or skipped, with the time."],
           "settings.alert.channel and its credential: Telegram bot (MAIN); Slack app, SMTP, Header Auth 'AutoFlow Alert Webhook' (ALT). Sets ctx.alerted {channel, skipped, reason, at} and removes ctx.alert.",
           "write",
           [["Which alert channel?", "Make parts that fit", "MAIN: Post to Telegram", None, "Return result"], [None, "ALT: Post to Slack", None, None, None], [None, "ALT: Send by email", None, None, None],
            [None, "ALT: Send by web link", None, None, None], [None, "Skip: no alert", None, None, None]],
           grid=True,
           like="You pin the note on the board that the whole team looks at.",
           card=["The alert went out by {would_send.0.by} to {would_send.0.to}.",
                 "Its second line: \"{would_send.0.text|plain|line:2}\"",
                 "It is marked as {out.alerted.skipped|say:true=skipped;false=sent}."])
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
    code(w, "Answer for a test", r"""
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
    w.link("Test mode?", "Answer for a test", 0)
    w.link("Test mode?", "Build approval card", 1)
    w.chain("Answer for a test", "Return (test)")
    w.chain("Build approval card", "Send card to approver", "Wait for decision", "Read decision", "Timed out?")
    w.link("Timed out?", "Build reminder", 0)
    w.link("Timed out?", "Return decision", 1)
    w.chain("Build reminder", "Send reminder", "Wait again", "Read final decision", "Return final")
    w.here = {"from": "A workflow hands over a reply that a person must see first.",
              "job": "We show the reply to the approver and wait for a yes or a no.",
              "back": "The note goes back with the answer: approved, rejected or no answer in time.",
              "example": "The reply to Arjun, which the studio owner approves."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("ASK THE APPROVER",
           ["The approver gets a chat message with the reply and a link.",
            "The link opens a small form with approve, reject and an edit box.",
            "The workflow sleeps until the form is sent or the wait runs out.",
            "An answer in time ends the job in this box."],
           "settings.approval (telegram_chat_id, reminder_minutes = 15, test_decision = approve | reject), ctx.test_mode or settings.test_mode, CORE SUB 61. The Wait node resumes on the form. Sets ctx.approval {decision, final_text, edited, note, by, at}.",
           "input",
           [["Start", "Test mode?", "Build approval card", "Send card to approver", "Wait for decision", "Read decision", "Timed out?", None],
            [None, None, None, None, None, None, None, "Return decision"],
            [None, None, "Answer for a test", "Return (test)", None, None, None, None]],
           grid=True,
           like="You send the reply to the owner and wait for the answer.",
           cases=[("In a test", ["Nobody is asked, and the answer is yes unless the settings say no."])],
           comes_in=['A reply for {in.outbound.to} that needs a yes.', 'It starts: "{in.draft.text|line:2|clip:70}"'],
           card=["The approver was asked by {would_send.0.by}, in the chat {would_send.0.to}.",
                 "The card they saw starts: \"{would_send.0.text|plain|line:1}\"",
                 "The answer: {out.approval.decision}. Did the approver change the text? {out.approval.edited|yesno}."])
    w.step("REMIND ONCE",
           ["If nobody answered, one reminder goes out, marked urgent.",
            "We wait a second time, much longer than the first.",
            "If there is still no answer, the reply is not sent."],
           "settings.approval.reminder_minutes (15), final_wait_minutes (240). Ends with decision timed_out when nobody answers.",
           "input",
           [["Build reminder", "Send reminder", "Wait again", "Read final decision", "Return final"]],
           grid=True,
           like="You nudge the owner once if no answer has come.",
           card_skipped="The owner answered in time, so no reminder was needed.")
    return w


# ---------------------------------------------------------------------------
# CORE SUB 56 Send Message
# ---------------------------------------------------------------------------
def send():
    w = core("CORE_SUB_56", 56, "Send Message",
             "Sends ctx.outbound on its channel. Checks the kill switch, dry run, test mode and blocked domains itself, so "
             "no caller can skip them. MAIN: email (SMTP). ALT: WhatsApp Cloud API, SMS API, Telegram, webhook.",
             tools=[("Gmail", "sends the reply by email."),
                    ("WhatsApp", "sends the reply to people who wrote there.")],
             credentials=["MAIN SMTP", "ALT WhatsApp 'AutoFlow WhatsApp' (access token, business account id)",
                          "ALT Header Auth 'AutoFlow SMS Key'", "ALT Telegram bot", "ALT Header Auth 'AutoFlow Send Webhook'"])
    start(w)
    code(w, "Check switches", r"""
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
  else if (!['email', 'whatsapp', 'sms', 'telegram', 'webhook'].includes(o.channel)) { status = 'blocked'; reason = `we have no way to send by "${o.channel || 'nothing'}"`; }
  else if (s.dry_run || ctx.test_mode || s.test_mode) { status = 'dry_run'; reason = 'dry run'; }
  else if (o.channel === 'email' && blocked.includes(dom.toLowerCase())) { status = 'blocked'; reason = 'blocked domain ' + dom; }
  else if (o.channel === 'email' && allowed.length && !allowed.includes(dom.toLowerCase())) { status = 'blocked'; reason = 'domain not on allow list'; }
  ctx._send = Object.assign({ status, reason, from: cfg.from_email || '', from_name: cfg.from_name || '', reply_to: cfg.reply_to || cfg.from_email || '',
    wa_from: (cfg.whatsapp || {}).phone_number_id || '',
    sms_url: (cfg.sms || {}).url || '', webhook_url: cfg.webhook_url || '' }, o);
  // Telegram reads < > & as code. A customer's text can hold them, so they are written in the safe way.
  ctx._send.html = String(o.text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return { json: ctx };
});
""")
    if_(w, "Send for real?", "={{ $json._send.status }}", op="equals", right="go", typ="string")
    switch(w, "Which channel?", "={{ $json._send.channel }}", ["email", "whatsapp", "sms", "telegram", "webhook"], fallback=False,
           labels={"email": "By email", "whatsapp": "By WhatsApp", "sms": "By text message", "telegram": "By Telegram", "webhook": "By web link"})
    email_send(w, "MAIN: Send by email", "={{ $json._send.from_name ? $json._send.from_name + ' <' + $json._send.from + '>' : $json._send.from }}",
               "={{ $json._send.to }}", "={{ $json._send.subject }}", "={{ $json._send.text }}",
               reply_to="={{ $json._send.reply_to }}")
    whatsapp_send(w, "ALT: Send by WhatsApp", "={{ $json._send.wa_from }}", "={{ $json._send.to }}", "={{ $json._send.text }}",
                  notes="ALT. Credential: WhatsApp (access token and business account id). Free text only inside 24 hours of the customer's last message; otherwise use an approved template.")
    http(w, "ALT: Send by text", "POST", "={{ $json._send.sms_url }}",
         "={{ JSON.stringify({ to: $json._send.to, text: $json._send.text }) }}", auth="httpHeaderAuth", on_error=None,
         notes="ALT. Any SMS API that takes {to, text}. Twilio needs a form body: change this node when you pick Twilio.")
    telegram(w, "ALT: Send by Telegram", "={{ $json._send.to }}", "={{ $json._send.html }}")
    http(w, "ALT: Send by web link", "POST", "={{ $json._send.webhook_url }}", "={{ JSON.stringify($json._send) }}",
         auth="httpHeaderAuth", on_error=None)
    code(w, "Record result", r"""
const starts = $('Check switches').all();
// A step that is switched off lets the message through unsent, with our own _send still on it. Never note that as sent.
const off = (sd) => sd.status === 'go' && $input.all().some((x) => ((x.json || {})._send || {}).status === 'go' && x.json._send.channel === sd.channel);
// With several messages at once, this step runs once for each way they went, so it must not change what it reads.
return starts.map((st, i) => { const ctx = Object.assign({}, st.json); const sd = Object.assign({}, ctx._send);
  if (off(sd)) { sd.status = 'blocked'; sd.reason = `the step that sends by ${sd.channel} is switched off`; }
  ctx.sent = { status: sd.status === 'go' ? 'sent' : sd.status, reason: sd.reason, channel: sd.channel, to: sd.to, at: new Date().toISOString() };
  delete ctx._send; return { json: ctx }; });
""")
    w.chain("Start", "Check switches", "Send for real?")
    w.link("Send for real?", "Which channel?", 0)
    noop(w, "Skip: not sending", notes="Lane node: dry run, blocked or cancelled messages go straight to the record step.")
    w.link("Send for real?", "Skip: not sending", 1)
    w.link("Skip: not sending", "Record result")
    for i, n in enumerate(["MAIN: Send by email", "ALT: Send by WhatsApp", "ALT: Send by text", "ALT: Send by Telegram", "ALT: Send by web link"]):
        w.link("Which channel?", n, i)
        w.link(n, "Record result")
    w.here = {"from": "A workflow hands over one finished reply and where it should go.",
              "job": "We check the safety switches, send the reply and note what happened.",
              "back": "The note goes back and says sent, not sent or blocked, with the reason.",
              "example": "The reply to Arjun in a test run, so nothing is really sent."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("CHECK THE SAFETY SWITCHES",
           ["A cancelled reply, a stop switch or a missing address stops the send.",
            "A way of sending that we do not have stops it too.",
            "In a test run nothing is sent, and the reply is only noted.",
            "Email to a blocked address is stopped too.",
            "Only a reply that passes every check goes on to be sent."],
           "settings.kill_switch, settings.dry_run, test_mode, settings.send (blocked_domains, default example.com; allowed_domains; from_email; from_name; reply_to). ctx.outbound {channel, to, subject, text, cancelled}.",
           "logic",
           [["Start", "Check switches", "Send for real?"]],
           like="You check the house rules one last time before you post a letter.",
           comes_in=['A reply for {in.outbound.to}, to go by {in.outbound.channel}.'],
           card=["Result of the checks: {out._send.status|say:go=all clear;dry_run=do not send;blocked=blocked;cancelled=cancelled}.",
                 "Reason: {out._send.reason|say:dry run=this is a test run}."])
    w.step("SEND IT AND NOTE IT",
           ["Each row sends on one channel, and only one row runs.",
            "The top row sends email, the way used in the demo.",
            "The other rows send by WhatsApp, text message, Telegram or web link.",
            "The last row is for a reply that must not be sent.",
            "At the end we note if it was really sent, to whom and when."],
           "MAIN: SMTP credential (a Gmail inbox needs an app password). ALT: WhatsApp 'AutoFlow WhatsApp', settings.send.whatsapp.phone_number_id; Header Auth 'AutoFlow SMS Key', 'AutoFlow Send Webhook'; Telegram bot. An ALT row needs its credential before it can send; the WhatsApp and Telegram nodes are also switched off, and a message for them is noted as blocked. Sets ctx.sent {status: sent | dry_run | blocked | cancelled, reason, channel, to, at}.",
           "write",
           [["Which channel?", None, "MAIN: Send by email", None, "Record result"], [None, None, "ALT: Send by WhatsApp", None, None], [None, None, "ALT: Send by text", None, None],
            [None, None, "ALT: Send by Telegram", None, None], [None, None, "ALT: Send by web link", None, None], [None, None, "Skip: not sending", None, None]],
           grid=True,
           like="You post the letter by the right service, and note it in the post book.",
           card=["Noted: {out.sent.status|say:sent=sent;dry_run=not sent, because this is a test run;blocked=blocked;cancelled=cancelled}.",
                 "It was for {out.sent.to}, by {out.sent.channel}."])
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
    w.here = {"from": "A follow-up or reminder workflow hands over a list of open items.",
              "job": "We say which items are due today, which must stop and which can wait.",
              "back": "The same list goes back, sorted into due, stop, hand to a person and wait.",
              "example": "Three leads of a dental clinic, checked on a Wednesday morning."}
    w.example = {"case": "core_due_check",
                 "call": 0}
    w.step("SORT WHAT IS DUE",
           ["An item is marked stop when the person has already replied.",
            "An item is marked stop when a stop rule fits, such as opted out.",
            "An item with every try used up goes to a person.",
            "An item is due when its next day has come and today is a working day.",
            "A due day on a closed day or a holiday moves to the next working day.",
            "Every other item waits for a later run."],
           "ctx.due_request {mode: hours | calendar_days | hours_before, items, days or schedule_hours or stages, stop_if, attempts_field, anchor_field, last_field, inbound_field, business {timezone, hours, holidays}, max_per_run, now}. Sets ctx.due {due, stopped, escalate, waiting, held}.",
           "logic",
           [["Start", "Find due items"]],
           like="You go down the list with a calendar and mark each line.",
           comes_in=["A list of {in.due_request.items|count} leads to check.",
                     "A follow-up is planned {in.due_request.days|list} days after the last message."],
           card=["Due today: {out.due.due|count}. The first is {out.due.due.0.name}, due since {out.due.due.0._due_day|day}.",
                 "Waiting: {out.due.waiting|count}. {out.due.waiting.0.name} is due on {out.due.waiting.0._due_day|day}.",
                 "Stopped: {out.due.stopped|count}. For a person to take over: {out.due.escalate|count}."])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 58 Slots and Booking
# ---------------------------------------------------------------------------
def booking():
    w = core("CORE_SUB_58", 58, "Slots and Booking",
             "Finds free slots or books one. MAIN: bookings kept in the system's own table (no calendar login needed for a "
             "demo). ALT: the busy times of a Google Calendar on top of that table.", credentials=["ALT Google Calendar OAuth2"])
    start(w)
    code(w, "Read request", r"""
// ctx.booking_request = { action: find_slots|check|book, duration_min, buffer_min, max_per_day, days_ahead, min_notice_hours, max_slots, slot: {start, end}, title, attendee, now }
// Times are worked out in settings.business.timezone (11 Dec 2026; before, the n8n server's time zone was used).
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const r = Object.assign({ action: 'find_slots', duration_min: 30, days_ahead: 7, min_notice_hours: 2 }, ctx.booking_request || {});
  const cal = Object.assign({ type: 'table', calendar_id: '' }, s.calendar || {});
  if (!['table', 'google'].includes(cal.type)) throw new Error(`CORE SUB 58: settings.calendar.type is "${cal.type}"; use table or google.`);
  const nowMs = r.now ? Date.parse(r.now) : Date.now();
  const from = new Date(nowMs); const to = new Date(nowMs + (r.days_ahead + 1) * 864e5);
  ctx._cal = { type: cal.type, action: r.action, calendar_id: cal.calendar_id, from: from.toISOString(), to: to.toISOString(),
    start: (r.slot || {}).start || '', end: (r.slot || {}).end || '', title: r.title || 'Meeting', description: r.description || '', attendee: r.attendee || '' };
  ctx.booking_request = r;
  // Our own list is always read and written, also next to a Google Calendar: a time booked here must not be offered twice.
  ctx.store_request = r.action === 'book'
    ? { action: 'insert', table: 'bookings', data: { record_key: 'B-' + Date.now().toString(36), person_key: (ctx.person || {}).record_key || '', start: ctx._cal.start, end: ctx._cal.end, title: ctx._cal.title, status: 'booked' } }
    : { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 };
  return { json: ctx };
});
""")
    switch(w, "Which calendar?", "={{ $json._cal.type }}", ["table", "google"], fallback=False,
           labels={"table": "Our own list", "google": "Google Calendar"})
    run_sub(w, "MAIN: Use the bookings list", "CORE_SUB_63")
    switch(w, "ALT: Google action?", "={{ $json._cal.action === 'book' ? 'book' : 'find_slots' }}", ["find_slots", "book"], fallback=False,
           labels={"find_slots": "Find free times", "book": "Book a time"})
    gcal(w, "ALT: Read Google busy times", "getAll")
    gcal(w, "ALT: Book in Google", "create")
    code(w, "Find times or book", r"""
// Works out free slots inside working hours from busy times (table rows or calendar events), in the business's time zone.
const ctx0 = $('Read request').first().json; const s = ctx0.settings || {}; const biz = s.business || {};
const h = biz.hours || { open: 9, close: 18, days: [0, 1, 2, 3, 4] }; const tz = biz.timezone || 'UTC';
const r = ctx0.booking_request; const ctx = Object.assign({}, ctx0);
// A step that is switched off hands on the request itself. Then we do not know the calendar, and free times would be a guess.
if (ctx0._cal.type === 'google' && $input.all().some((it) => (it.json || {})._cal)) throw new Error('CORE SUB 58: the Google Calendar step is switched off. Add its credential and switch it on, or set settings.calendar.type back to table.');
if (r.action === 'book') { ctx.booking = { status: 'booked', start: ctx0._cal.start, end: ctx0._cal.end, at: new Date().toISOString() }; delete ctx._cal; delete ctx.store_request; return [{ json: ctx }]; }
const nowMs = r.now ? Date.parse(r.now) : Date.now();
// Minutes the zone is ahead of UTC at a given moment (Intl knows the rules, summer time included).
const offsetMin = (ms) => { const p = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(ms));
  const g = (t) => Number(p.find(x => x.type === t).value); return Math.round((Date.UTC(g('year'), g('month') - 1, g('day'), g('hour'), g('minute')) - Math.floor(ms / 60000) * 60000) / 60000); };
const closedDay = (p) => (biz.holidays || []).includes(`${p.y}-${String(p.m + 1).padStart(2, '0')}-${String(p.d).padStart(2, '0')}`);
const localParts = (ms) => { const d = new Date(ms + offsetMin(ms) * 60000); return { y: d.getUTCFullYear(), m: d.getUTCMonth(), d: d.getUTCDate(), wd: (d.getUTCDay() + 6) % 7, hr: d.getUTCHours() + d.getUTCMinutes() / 60 }; };
const atLocal = (y, m, d, hr) => { const guess = Date.UTC(y, m, d, Math.floor(hr), Math.round((hr % 1) * 60)); return guess - offsetMin(guess) * 60000; };
const busy = []; const google = ctx0._cal.type === 'google' ? $input.all().map((it) => it.json || {}).filter((j) => j.start && j.status !== 'cancelled' && j.transparency !== 'transparent') : [];
// An event for the whole day has a date and no time: it takes the day from midnight to midnight, on the clock of the business.
const day0 = (d) => { const [y, m, dd] = String(d).split('-').map(Number); return atLocal(y, m - 1, dd, 0); };
for (const b of ($('MAIN: Use the bookings list').first().json.store_result || {}).rows || []) if (b.start && b.end) busy.push([Date.parse(b.start), Date.parse(b.end)]);
for (const b of google) { const at = (x) => x && (x.dateTime ? Date.parse(x.dateTime) : x.date ? day0(x.date) : NaN); if (at(b.start) && at(b.end)) busy.push([at(b.start), at(b.end)]); }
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
  const reason = !(st && en && en > st) ? 'bad slot' : closedDay(localParts(st)) ? 'holiday' : !inHours(st, en) ? 'outside working hours' : st < nowMs ? 'in the past' : clashes ? 'taken' : dayFull(st) ? 'day is full' : '';
  ctx.slot_check = { free: !reason, clashes, reason, start: ctx0._cal.start, end: ctx0._cal.end };
  delete ctx._cal; delete ctx.store_request; delete ctx.store_result; return [{ json: ctx }];
}
const slots = []; const step = r.duration_min * 60e3; const earliest = nowMs + (r.min_notice_hours ?? 2) * 3600e3; const max = r.max_slots || 6;
for (let d = 0; d < r.days_ahead && slots.length < max; d++) {
  const day = localParts(nowMs + d * 864e5);
  if (!h.days.includes(day.wd) || closedDay(day)) continue;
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
    w.chain("Start", "Read request", "MAIN: Use the bookings list", "Which calendar?")
    w.link("Which calendar?", "Find times or book", 0)
    w.link("Which calendar?", "ALT: Google action?", 1)
    w.link("ALT: Google action?", "ALT: Read Google busy times", 0)
    w.link("ALT: Google action?", "ALT: Book in Google", 1)
    for n in ("ALT: Read Google busy times", "ALT: Book in Google"):
        w.link(n, "Find times or book")
    w.here = {"from": "A booking workflow asks for free times, or asks to book one.",
              "job": "We look at the calendar and find free times inside the working hours.",
              "back": "The note goes back with the free times, a yes or no, or the finished booking.",
              "example": "A clinic asks for three free times for a half-hour visit."}
    w.example = {"case": "core_slots",
                 "call": 0}
    w.step("READ THE REQUEST",
           ["There are three possible jobs: find free times, check one time, or book it.",
            "We work out which days to look at, starting from the present moment.",
            "The settings tell us if the business uses a Google Calendar too."],
           "ctx.booking_request {action: find_slots | check | book, duration_min, buffer_min, max_per_day, days_ahead, min_notice_hours, max_slots, slot, now}. settings.calendar.type (table | google), settings.business.hours and timezone.",
           "logic",
           [["Start", "Read request"]],
           like="You read what is asked: find free times, check one time, or book a visit.",
           comes_in=["A request to {in.booking_request.action|say:find_slots=find free times;check=check one time;book=book a time}.",
                     "The visit takes {in.booking_request.duration_min} minutes, and {in.booking_request.max_slots} times are wanted."],
           card=["We will look from {out._cal.from|when} to {out._cal.to|when}.",
                 "Calendar used: {out._cal.type|say:table=our own list;google=Google Calendar}."])
    w.step("LOOK AT THE CALENDAR",
           ["We always read our own bookings list first.",
            "To book, a new row is written to that list.",
            "If the business uses Google Calendar, we read its busy times as well.",
            "If the Google step is still switched off, the run stops with an error."],
           "MAIN: table bookings through CORE SUB 63. ALT: settings.calendar.type google, with a Google Calendar credential (the nodes stay off until it is added). An event marked as free is left out; a whole-day event closes that day.",
           "write",
           [["MAIN: Use the bookings list", "Which calendar?", None, None], [None, None, "ALT: Google action?", "ALT: Read Google busy times"],
            [None, None, None, "ALT: Book in Google"]],
           grid=True,
           like="You open the diary and see which times are taken.",
           card=["Bookings already in the list: {out.store_result.count}.",
                 "One time is taken: {out.store_result.rows.0.start|when}, for {out.store_result.rows.0.name}."])
    w.step("FIND FREE TIMES OR BOOK",
           ["We walk through each working day in steps the length of one visit.",
            "A time is skipped when it is too soon or already taken.",
            "A gap is kept around each booking, and a full day is closed.",
            "All times follow the clock of the business, not of the server."],
           "Sets ctx.slots [{start, end}], or ctx.slot_check {free, reason}, or ctx.booking {status}. settings.business.hours {open, close, days} and timezone.",
           "logic",
           [["Find times or book"]],
           like="You offer the first free times that fit the working day.",
           card=["Free times found: {out.slots|count}.",
                 "The first is {out.slots.0.start|when}.",
                 "Then {out.slots.1.start|when} and {out.slots.2.start|when}."])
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
    extract_pdf(w, "Take text from PDF")
    code(w, "Write the AI question", r"""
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
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    code(w, "Check the facts", r"""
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
    w.link("Is there a PDF?", "Take text from PDF", 0)
    w.link("Is there a PDF?", "Write the AI question", 1)
    w.link("Take text from PDF", "Write the AI question")
    w.chain("Write the AI question", "Ask the AI", "Check the facts")
    w.here = {"from": "A workflow hands over a paper, as a file or as plain text.",
              "job": "We ask the AI to copy out the facts we name, then we check them.",
              "back": "The note goes back with the facts and a mark if a person must look.",
              "example": "A supplier's bill, from which we need the number, date and total."}
    w.example = {"case": "core_read_document",
                 "call": 0}
    w.step("GET THE TEXT",
           ["If a file came with the request, we take the written text out of the file.",
            "If plain text came instead, we use that text exactly as it is."],
           "A PDF in binary 'data' (document_request.binary_field), or document_request.text. Extract from File node (PDF).",
           "input",
           [["Start", "Is there a PDF?", None], [None, None, "Take text from PDF"]],
           grid=True,
           like="You take the paper out of its envelope so it can be read.",
           comes_in=["A paper of the kind \"{in.document_request.kind}\".",
                     "Facts wanted from it: {in.document_request.fields|count}."],
           card=["Plain text came, so no file had to be opened.",
                 "The text starts: \"{out.document_request.text|line:1}\""])
    w.step("ASK THE AI TO COPY FACTS",
           ["We list the facts that we need, and explain what each one means.",
            "The AI must copy every fact from the paper, in the form that we ask for.",
            "A fact that is missing from the paper must stay empty, never guessed."],
           "CORE SUB 50 (settings.ai). ctx.document_request {kind, fields: [{name, description, required}], text}. The text is cut at 12,000 characters.",
           "model",
           [["Write the AI question", "Ask the AI"]],
           like="You ask a helper to copy the named facts, and never to guess.",
           card=["The AI copied: bill number {out.llm.data.fields.bill_no}, date {out.llm.data.fields.bill_date|day}, total Rs {out.llm.data.fields.total}.",
                 "How sure the AI says it is: {out.llm.data.confidence} out of 1."])
    w.step("CHECK THE FACTS",
           ["We list every needed fact that is still empty.",
            "We check that the separate lines add up to the total amount.",
            "A paper with any problem is marked, so that a person will look at it.",
            "A paper that the AI was not sure about is marked the same way."],
           "Sets ctx.document {fields, line_items, confidence, missing, problems, needs_review}. needs_review when a problem is found or confidence is under 0.7.",
           "logic",
           [["Check the facts"]],
           like="You check that nothing is missing and the sums add up.",
           card=["Facts missing: {out.document.missing|list}. Problems: {out.document.problems|list}.",
                 "Must a person look at it? {out.document.needs_review|yesno}."])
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
    w.here = {"from": "A workflow hands over a list of needed papers and the files that came.",
              "job": "We tick off what has come and name what is still missing.",
              "back": "The note goes back with each paper marked as received or missing.",
              "example": "A client's four June papers, of which three have come."}
    w.example = {"case": "core_checklist",
                 "call": 0}
    w.step("TICK OFF THE LIST",
           ["A file that already names its paper is ticked off at once.",
            "For other files we look for the paper's words in the file name.",
            "Every word must be there as a whole word.",
            "Files that fit no paper are listed apart.",
            "The list is complete only when every paper has come."],
           "ctx.checklist_request {items: [{key, label, keywords}], received: [{name, item_key}]}. Sets ctx.checklist {items, missing, received, unmatched, complete}.",
           "logic",
           [["Start", "Compare with checklist"]],
           like="You hold the list in one hand and tick off each paper.",
           comes_in=["A list of {in.checklist_request.items|count} papers, and {in.checklist_request.received|count} files that came."],
           card=["Still missing: {out.checklist.missing|list}.",
                 "Files that fit no paper: {out.checklist.unmatched|count}.",
                 "Is the list complete? {out.checklist.complete|yesno}."])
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
    w.here = {"from": "A workflow hands over its finished note at the end of a run.",
              "job": "We write one line about this run into the log book.",
              "back": "The note goes back to the workflow that sent it, just as it came.",
              "example": "The log line for the run that handled Arjun's enquiry about interiors."}
    w.example = {"case": "sal1_arjun_email",
                 "call": 0}
    w.step("WRITE IN THE LOG BOOK",
           ["Every run gets one row: which system, which path it took, and how it ended.",
            "The row also says which AI was used and how long it took.",
            "When labels were given, that choice gets its own row in a second log.",
            "That row says who decided, the AI or the fixed rules, and the reason.",
            "Later, a person can write the correct label next to a wrong one."],
           "Tables run_log (core_run_log) and decision_log (core_decision_log) through CORE SUB 63. The second row only when ctx.classification.source is set; corrected_intent is for a person's correction. Returns ctx._keep, the context as it came.",
           "write",
           [["Start", "Build log row", "Save run log", "Decision to log?", "Build decision row", "Save decision", None, "Return result"],
            [None, None, None, None, "Skip: no decision", None, None, None]],
           grid=True,
           like="You write one line into the day book for each job done.",
           comes_in=['The finished note of one run, for the message from {in.message.sender.name}.'],
           card=["A row is added to the run log: system {rows_added.0.row.system}, path {rows_added.0.row.path|say:sales_reply=a new enquiry;support_handoff=a customer we know;log_only=not a sales message;fallback=the AI did not answer}.",
                 "Test run? {rows_added.0.row.dry_run|yesno}. Back-up used? {rows_added.0.row.used_fallback|yesno}.",
                 "A row is added to the choice log: kind {rows_added.1.row.intent|words}, chosen by {rows_added.1.row.source|say:model=the AI;rules=the fixed rules;fallback=nobody}.",
                 "The reason noted: \"{rows_added.1.row.reason}\""])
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
                  "test": "Let a published workflow fail when it starts by itself (its link or its clock). A run by hand in the editor does not call this one.",
                  "stop": "Set kill_switch = true in Config.", "owner": "Satvik"},
           folder="Blueprint / Core", credentials=["Uses CORE SUB 61 credentials"])
    w.add("When a workflow fails", "n8n-nodes-base.errorTrigger", 1, {}, notes="Set as the error workflow on every AutoFlow MAIN, and on each SUB that nobody waits for (install.py does this). Never on CORE SUB 61.")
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
    code(w, "Check the team knows", r"""
// An error alert that reached nobody must not look like a success. This run ends red, so the failure shows in the executions list.
// It cannot loop: this workflow has no error workflow of its own, and "Describe the failure" ignores failures of the alert path.
const a = ($input.first().json || {}).alerted || {};
if (a.skipped && /destination not set/.test(a.reason || '')) {
  throw new Error('A workflow failed and nobody was told: set settings.alert (for Telegram: telegram_chat_id) in the Config node of CORE MAIN 01 Error Alert.');
}
return $input.all();
""")
    w.chain("When a workflow fails", "Config", "Describe the failure", "Alert the team", "Check the team knows")
    w.start.update({"job": "When any workflow fails, we tell the team at once which one and where.",
                    "person": ["Notice that a workflow has stopped because of an error.",
                     "Write down its name, the step that failed and the error message.",
                     "Send that message to the team, together with a link to the failed run.",
                     "Check that the alert really reached a person on the team."],
                    "example": "A pretend failure: the email workflow could not reach the inbox.",
                    "people": "A person on the team must read the alert and repair the cause."})
    w.example = {"case": "core_error_alert",
                 "call": 0}
    w.step("CATCH THE FAILURE",
           ["n8n calls this workflow by itself when another workflow fails.",
            "It hands over the name of that workflow and the failed step.",
            "The settings say where the team's alerts should go."],
           "Error Trigger: set as errorWorkflow by install.py on every AutoFlow MAIN and on each SUB that nobody waits for, never on CORE SUB 61. n8n does not call it for a run by hand. Config: settings.alert (channel, telegram_chat_id). Set the chat id HERE too, not only in the intake workflows.",
           "error",
           [["When a workflow fails", "Config"]],
           like="You are the night guard who hears every alarm in the building.",
           comes_in=["A failure report for the workflow {in.workflow.name}.",
                     "The step that failed: {in.execution.lastNodeExecuted}.",
                     "The error: \"{in.execution.error.message}\""],
           card=["The report goes on as it is, with the alert settings added.",
                 "Alerts go out by {out.settings.alert_by}."])
    w.step("TELL THE TEAM",
           ["We write the workflow's name, the failed step and the error text.",
            "We add a link that opens the failed run in n8n.",
            "A failure of the alert steps is not reported, so alerts never loop.",
            "If the alert reached nobody, this run ends in red."],
           "CORE SUB 61, settings.alert. Ignores failures of CORE MAIN 01 and CORE SUB 61. Throws when the alert was skipped because no destination is set.",
           "error",
           [["Describe the failure", "Alert the team", "Check the team knows"]],
           like="You write a short alarm note and send it to the team.",
           card=["The alert starts: \"{would_send.0.text|plain|line:1}\"",
                 "It names the workflow: \"{would_send.0.text|plain|line:2}\"",
                 "It names the step: \"{would_send.0.text|plain|line:3}\"",
                 "It went out by {out.alerted.channel}, to the chat {would_send.0.to}."])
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
    code(w, "Make the pay link", r"""
// ctx.payment_request = { amount, currency, ref, description, customer: { name, email, phone }, existing_link }
// settings.payments = { provider: 'upi' | 'razorpay', upi_id, payee_name }
return $input.all().map((item) => {
  const ctx = item.json; const s = ctx.settings || {}; const p = Object.assign({ provider: 'upi', upi_id: '', payee_name: (s.business || {}).name || '' }, s.payments || {});
  const r = ctx.payment_request || {}; const amount = Number(String(r.amount ?? '').replace(/[^0-9.]/g, ''));
  const out = { provider: p.provider, link: '', ok: false, reason: '', amount };
  const trial = !!s.dry_run || ctx.test_mode === true || s.test_mode === true;
  // A link from before is used again only when it still asks for the right amount. A UPI link carries its amount, and a new one costs
  // nothing. A link made up in a trial run is never used again.
  const old = String(r.existing_link || ''); const oldFits = old && !old.startsWith('https://example.com/') && !(old.startsWith('upi:') && amount > 0 && !old.includes('&am=' + amount.toFixed(2) + '&'));
  if (oldFits) { out.link = old; out.ok = true; out.provider = 'record'; }
  else if (!(amount > 0)) out.reason = 'no amount';
  else if (p.provider === 'razorpay' && trial) { out.link = `https://example.com/pay/${encodeURIComponent(String(r.ref || ''))}`; out.ok = true; out.trial = true; }
  else if (p.provider === 'razorpay') { out.route = 'razorpay';
    // Razorpay takes each reference_id once, so the time is added. notes.invoice_no is how FIN-4 finds the invoice when the money comes in.
    ctx._rzp = { amount: Math.round(amount * 100), currency: r.currency || 'INR', reference_id: String(r.ref || '').slice(0, 30) + '-' + Date.now().toString(36), notes: { invoice_no: String(r.ref || '') }, description: String(r.description || r.ref || '').slice(0, 2048),
      customer: { name: (r.customer || {}).name || '', email: (r.customer || {}).email || '', contact: (r.customer || {}).phone || '' }, notify: { sms: false, email: false }, reminder_enable: false }; }
  else if (!p.upi_id) out.reason = 'settings.payments.upi_id is empty';
  else { out.link = `upi://pay?pa=${encodeURIComponent(p.upi_id)}&pn=${encodeURIComponent(p.payee_name)}&am=${amount.toFixed(2)}&cu=${r.currency || 'INR'}&tn=${encodeURIComponent(String(r.ref || '').slice(0, 50))}`; out.ok = true; }
  out.route = out.route || 'main';
  ctx.payment = out;
  return { json: ctx };
});
""")
    if_(w, "Do we use Razorpay?", "={{ $json.payment.route === 'razorpay' }}")
    http(w, "ALT: Ask Razorpay", "POST", "https://api.razorpay.com/v1/payment_links",
         "={{ JSON.stringify($json._rzp) }}", auth="httpBasicAuth", on_error="continueRegularOutput",
         notes="ALT. Razorpay Payment Links API. Credential: Basic Auth 'AutoFlow Razorpay' (key id and secret). No n8n node exists for Razorpay.")
    code(w, "Read the answer", r"""
const starts = $('Make the pay link').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const j = item.json || {};
  ctx.payment = Object.assign({}, ctx.payment, { link: j.short_url || '', ok: !!j.short_url, reason: j.short_url ? '' : j._rzp ? 'the Razorpay step is switched off' : ((j.error || {}).description || 'Razorpay gave no link'), id: j.id || '' });
  delete ctx._rzp; return { json: ctx }; });
""")
    code(w, "Return (link)", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx._rzp; return { json: ctx }; });
""", notes="Ending for the MAIN path.")
    w.chain("Start", "Make the pay link", "Do we use Razorpay?")
    w.link("Do we use Razorpay?", "ALT: Ask Razorpay", 0)
    w.link("Do we use Razorpay?", "Return (link)", 1)
    w.chain("ALT: Ask Razorpay", "Read the answer")
    w.here = {"from": "A workflow has a bill or a quote that someone must pay.", "job": "We give it a link, so the person can pay with one tap.",
              "back": "The note goes back with the link, or with the reason why there is none.", "example": "A late bill of a customer of the demo shop."}
    w.example = {"case": "fin1_chase", "call": 0}
    N = None
    w.step("MAKE THE PAY LINK", ["If the bill has a link for the same amount already, we use that one.", "If not, we make a UPI link with the name, the amount and the bill number.", "If the business uses Razorpay, the top row asks Razorpay for a link.", "In a test run we ask nobody, and the link is made up.", "With no amount there is no link, and we say why.", "We only make a link here, and no money moves."],
           "ctx.payment_request, settings.payments (provider, upi_id, payee_name). ALT Razorpay: Basic Auth 'AutoFlow Razorpay'. Sets ctx.payment.", "logic",
           [["Start", "Make the pay link", "Do we use Razorpay?", "ALT: Ask Razorpay", "Read the answer"], [N, N, N, "Return (link)", N]], grid=True,
           like="You write on the bill how the person can pay.", comes_in=["A bill with the number {in.payment_request.ref}, over Rs {in.payment_request.amount}."],
           card=["Did we get a link? {out.payment.ok|yesno}. The amount in it: Rs {out.payment.amount}.", "The link starts with \"{out.payment.link|clip:40}\""])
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
    code(w, "Read the request", r"""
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
    if (!['disk', 'drive'].includes(cfg.store)) throw new Error(`CORE SUB 66: settings.intake.store is "${cfg.store}"; use disk or drive.`);
    ctx._intake = { store: cfg.store, folder, root: String(cfg.files_root).replace(/\/$/, ''), drive_folder_id: cfg.drive_folder_id || '' };
    ctx._intake_route = (item.binary && Object.keys(item.binary).length) ? cfg.store : 'no_binary';
    ctx._test_files = (r.files || []).map(f => ({ name: safe(f.name), size: Number(f.size || 0), mime: f.mime || '', path: 'test://' + folder + '/' + safe(f.name), text: f.text || '' }));
  } else throw new Error('CORE SUB 66: unknown action ' + r.action);
  return { json: ctx, binary: item.binary };
});
""")
    switch(w, "What to do?", "={{ $json._intake_route }}", ["disk", "drive", "no_binary", "done"], fallback=False,
           labels={"disk": "On our own computer", "drive": "In Google Drive", "no_binary": "No real files", "done": "The link is ready"})
    TAKE = r"""
// A form with a file field gives one binary key per file. Save each one on its own.
// Two people can send a "bill.pdf". The stamp before the name keeps the first one from being written over.
const out = []; const stamp = Date.now().toString(36);
for (const item of $input.all()) { const ctx = item.json; const i = ctx._intake;
  for (const [k, b] of Object.entries(item.binary || {})) {
    const name = String(b.fileName || k).replace(/[^A-Za-z0-9._ -]+/g, '_').slice(0, 120);
    out.push({ json: { path: i.store === 'drive' ? '' : `${i.root}/${i.folder}/${stamp}-${out.length + 1}-${name}`, drive_folder_id: i.drive_folder_id, name, size: Number(b.fileSize ? String(b.fileSize).replace(/[^0-9.]/g, '') : 0), mime: b.mimeType || '' }, binary: { data: b } });
  } }
return out;
"""
    code(w, "MAIN: Take each file", TAKE)
    code(w, "ALT: Take each file", TAKE)
    wf_write = w.add("MAIN: Save the file", "n8n-nodes-base.readWriteFile", 1.1,
                     {"operation": "write", "fileName": "={{ $json.path }}", "dataPropertyName": "data", "options": {}},
                     notes="Writes the file on the n8n machine. The folder must be inside N8N_RESTRICT_FILE_ACCESS_TO (default ~/.n8n-files).")
    w.add("ALT: Save to Drive", "n8n-nodes-base.googleDrive", 3,
          {"resource": "file", "operation": "upload", "name": "={{ $json.name }}",
           "driveId": {"__rl": True, "value": "My Drive", "mode": "list"},
           "folderId": {"__rl": True, "value": "={{ $json.drive_folder_id }}", "mode": "id"},
           "inputDataFieldName": "data", "options": {}},
          notes="Credential: Google Drive OAuth2. Saves every file, one after the other.")
    code(w, "List the saved files", r"""
const starts = $('Read the request').all(); const ctx = Object.assign({}, starts[0].json);
// A Drive step that is switched off hands on what it got, without the id that Drive gives. Then nothing was saved.
if (ctx._intake.store === 'drive' && $input.all().some((it) => !(it.json || {}).id)) throw new Error('CORE SUB 66: the file was not saved, because the Google Drive step is switched off. Add its credential and switch it on, or set settings.intake.store back to disk.');
const files = $input.all().map((it) => { const j = it.json || {}; return { name: j.name || j.fileName || '', size: j.size || 0, mime: j.mime || j.mimeType || '', path: j.path || j.webViewLink || j.id || '' }; });
ctx.intake = { files, ok: files.length > 0, store: ctx._intake.store };
delete ctx._intake; delete ctx._intake_route; delete ctx._test_files; return [{ json: ctx }];
""")
    code(w, "Skip: use the list", r"""
return $input.all().map((item) => { const ctx = item.json; const files = ctx._test_files || [];
  ctx.intake = { files, ok: files.length > 0, store: 'test', reason: files.length ? 'file list given (test mode or no binary)' : 'no files' };
  delete ctx._intake; delete ctx._intake_route; delete ctx._test_files; return { json: ctx }; });
""")
    code(w, "Return (link)", r"""
return $input.all().map((item) => { const ctx = item.json; delete ctx._intake_route; return { json: ctx }; });
""", notes="Ending for make_link.")
    w.chain("Start", "Read the request", "What to do?")
    w.link("What to do?", "MAIN: Take each file", 0)
    w.link("What to do?", "ALT: Take each file", 1)
    w.link("ALT: Take each file", "ALT: Save to Drive")
    w.link("What to do?", "Skip: use the list", 2)
    w.link("What to do?", "Return (link)", 3)
    w.chain("MAIN: Take each file", "MAIN: Save the file", "List the saved files")
    w.link("ALT: Save to Drive", "List the saved files")
    w.here = {"from": "A workflow needs a link to ask for files, or it has files to save.", "job": "We make the link, or we put the files in a folder.",
              "back": "The note goes back with the link, or with the list of saved files.", "example": "Someone uploads a bill from Deccan Cotton Mills."}
    w.example = {"case": "fin2_upload", "call": 0}
    N = None
    w.step("SEE WHAT IS NEEDED", ["There are two jobs: make a link, or save files.", "The link opens a form, and only works for one request.", "For files, we pick a folder and take odd signs out of the names."],
           "ctx.intake_request {action make_link | save, form_path, token, folder}, settings.intake (base_url, files_root, store).", "logic", [["Start", "Read the request", "What to do?"]],
           like="You ask: do you want to give me files, or get them?", comes_in=["A job for the folder \"{in.intake_request.folder}\"."], card=["The job: {out._intake_route|say:disk=save the files on our own computer;drive=save the files in Google Drive;done=the link is ready;*=there is no real file, so only make a list}."])
    w.step("SAVE THE FILES", ["Only one of the rows runs.", "The top row saves each file on our own computer.", "The next one puts each file in Google Drive, if the business wants that.", "Two files with one name are both kept.", "The other two rows are for a test, and for a link that is ready."],
           "settings.intake.files_root (inside N8N_RESTRICT_FILE_ACCESS_TO); ALT Google Drive OAuth2, settings.intake.drive_folder_id. Sets ctx.intake.", "write",
           [["MAIN: Take each file", "MAIN: Save the file", N, "List the saved files"], ["ALT: Take each file", "ALT: Save to Drive", N, N], ["Skip: use the list", N, N, N], ["Return (link)", N, N, N]], grid=True,
           like="You put each file in the right folder.", card=["Files saved: {out.intake.files|count}. The first one: {out.intake.files.0.name}."])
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
    code(w, "Match the lists", MATCH_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.match_request || {};
  const left = r.left || [], right = r.right || [];
  const m = r.mode === 'keys' ? matchKeys(left, right, r.keys || ['email']) : matchPayments(left, right, r.rules || {});
  const used = new Set(m.filter(x => x.status === 'sure').flatMap(x => x.right_keys));
  ctx.matches = m; ctx.match_summary = { sure: m.filter(x => x.status === 'sure').length, maybe: m.filter(x => x.status === 'maybe').length,
    unmatched: m.filter(x => x.status === 'unmatched').length, right_unused: right.filter(x => !used.has(x.record_key)).length };
  delete ctx.match_request; return { json: ctx }; });
""")
    w.chain("Start", "Match the lists")
    w.here = {"from": "A workflow has two lists that belong together.", "job": "We find which line of one list belongs to which line of the other.",
              "back": "The note goes back with the pairs, and how sure we are of each.", "example": "Money that came in at the bank, next to the open bills."}
    w.example = {"case": "fin4_statement", "call": 0}
    w.step("MATCH THE TWO LISTS", ["For money, we look at the bill number, the amount and the name.", "For people, we look at the email, the phone or the tax number.", "A pair is sure only if there is one clear reason.", "If two lines fit, we call it maybe, and a person decides.", "We never force a pair."],
           "ctx.match_request {mode payments | keys, left, right, rules, keys}. Sets ctx.matches and ctx.match_summary. Also counts TDS and the gateway fee.", "logic", [["Start", "Match the lists"]],
           like="You lay two lists next to each other and draw lines.", comes_in=["Lines in the first list: {in.match_request.left|count}. In the second: {in.match_request.right|count}."],
           card=["Sure: {out.match_summary.sure}. Maybe: {out.match_summary.maybe}. No match: {out.match_summary.unmatched}.", "Why the first one fits: \"{out.matches.0.reason}\""])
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
    code(w, "Fill in the paper", DOC_JS + r"""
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
    switch(w, "Which kind of file?", "={{ $json._doc_route }}", ["pdf", "html", "test"], fallback=False,
           labels={"pdf": "Make a PDF", "html": "Keep the page", "test": "Do not save it"})
    w.add("Make a PDF", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.documents.pdf_url.replace(/\\/$/, '') + '/forms/chromium/convert/html' }}",
           "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "files", "inputDataFieldName": "data"}]},
           "options": {"response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}, "timeout": 60000}},
          notes="Gotenberg (a small Docker service) turns index.html into a PDF. Runs only when settings.documents.pdf_url is set; "
                "the service itself needs a yes before it is installed anywhere.", retryOnFail=True, maxTries=3, waitBetweenTries=2000)
    noop(w, "Skip: keep the page", notes="Lane node: no PDF service set; the HTML file is the document (it prints to PDF from any browser).")
    w.add("Save the file", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "write", "fileName": "={{ $json.document.path }}", "dataPropertyName": "data", "options": {}},
          notes="Saves the document on the n8n machine, inside N8N_RESTRICT_FILE_ACCESS_TO.")
    noop(w, "Skip: do not save", notes="Lane node: in test mode, or when the caller asks for the page (inline), the HTML comes back in ctx.document.html and nothing is written.")
    code(w, "Return", r"""
const starts = $('Fill in the paper').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); delete ctx._doc_route; return { json: ctx }; });
""", notes="Ending. ctx.document: ok, kind, file_name, path (and html in test mode).")
    w.chain("Start", "Fill in the paper", "Which kind of file?")
    w.link("Which kind of file?", "Make a PDF", 0)
    w.link("Which kind of file?", "Skip: keep the page", 1)
    w.link("Which kind of file?", "Skip: do not save", 2)
    w.link("Make a PDF", "Save the file")
    w.link("Skip: keep the page", "Save the file")
    w.link("Save the file", "Return")
    w.link("Skip: do not save", "Return")
    w.here = {"from": "A workflow needs a paper, such as a quote or an order to a supplier.", "job": "We fill in the paper and save it as a file.",
              "back": "The note goes back with the name of the file and where it is.", "example": "A quote for a customer of the demo shop."}
    w.example = {"case": "sal4_quote", "call": 0}
    N = None
    w.step("FILL IN THE PAPER", ["We take the fixed paper of the business, with its name on top.", "We put in the names, the lines and the amounts.", "Each number comes from the list, and we add up nothing here.", "If a field has no value, we note which one is missing."],
           "ctx.document_request {template_key, fields, lines, columns, file_name, folder, inline}, settings.documents (templates, letterhead). Sets ctx.document.", "logic", [["Start", "Fill in the paper", "Which kind of file?"]],
           like="You take an empty form and fill in each line.", comes_in=["A paper to fill in. Lines with things to buy: {in.document_request.lines|count}."],
           card=["Fields with no value: {out.document.missing_fields|count}.", "The file will be called {out.document.file_name}."])
    w.step("SAVE THE FILE", ["The top row makes a PDF, if the business has a tool for it.", "The next row keeps a web page, which prints well from any browser.", "In a test, or for a page on the screen, no file is saved."],
           "settings.documents.pdf_url (Gotenberg), settings.intake.files_root inside N8N_RESTRICT_FILE_ACCESS_TO. 3 tries for the PDF.", "write",
           [["Make a PDF", "Save the file", "Return"], ["Skip: keep the page", N, N], ["Skip: do not save", N, N]], grid=True,
           like="You put the paper in the right folder.", card=["The file: {out.document.file_name}. It is {out.document.kind|say:pdf=a PDF;*=a web page}.", "Is it complete? {out.document.ok|yesno}."])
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
    w.here = {"from": "A workflow has the numbers for a report.", "job": "We put them in one short report that is easy to read.",
              "back": "The note goes back with the report, as plain text and as a page.", "example": "The report of a shop for March, next to February."}
    w.example = {"case": "mkt5_report", "call": 0}
    w.step("WRITE THE REPORT", ["Each number gets its own line, next to the one from before.", "We show how much it went up or down.", "We name the best and the worst one in the list.", "We make up no numbers, and only work out the change."],
           "ctx.report_request {title, period, metrics, rows, rank_by, sections}. Sets ctx.report {text, html, metrics, best, worst}.", "logic", [["Start", "Build the report"]],
           like="You write the numbers on one clean sheet.", comes_in=["Numbers for the report: {in.report_request.metrics|count}. Posts in the list: {in.report_request.rows|count}."],
           card=["The first lines of the report say:", "\"{out.report.text|line:1}\"", "\"{out.report.text|line:3}\"", "The best one: {out.report.best}."])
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
    code(w, "Pick a way", r"""
return $input.all().map((item) => { const ctx = item.json; const T = (ctx.settings || {}).transcribe || {}; const r = ctx.transcribe_request || {};
  ctx._tr_route = Array.isArray(r.segments) ? 'given' : T.provider === 'api' && T.api_url ? 'api' : T.url ? 'service' : 'none';
  return { json: ctx, binary: item.binary }; });
""")
    switch(w, "Which way is it?", "={{ $json._tr_route }}", ["given", "service", "api", "none"], fallback=False,
           labels={"given": "We have the words", "service": "Our own tool", "api": "A tool with a key", "none": "No tool is set"})
    noop(w, "Skip: words given", notes="Lane node: test mode or another tool sent the segments.")
    w.add("MAIN: Use our own tool", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.transcribe.url }}", "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"},
                                             {"name": "response_format", "value": "verbose_json"}]}, "options": {"timeout": 600000}},
          notes="A local Whisper server (whisper.cpp or faster-whisper) with an OpenAI-style /inference or /v1/audio/transcriptions. Needs a yes before install.",
          onError="continueRegularOutput")
    w.add("ALT: Use tool with key", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ $json.settings.transcribe.api_url }}", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
           "sendBody": True, "contentType": "multipart-form-data",
           "bodyParameters": {"parameters": [{"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"},
                                             {"name": "model", "value": "={{ $json.settings.transcribe.api_model || 'whisper-large-v3' }}"},
                                             {"name": "response_format", "value": "verbose_json"}]}, "options": {"timeout": 600000}},
          notes="ALT. Groq or OpenAI Whisper. Credential: Header Auth 'AutoFlow Whisper Key'.", onError="continueRegularOutput")
    code(w, "Stop: no tool set", "return $input.all().map((item) => { const ctx = item.json; ctx._tr_error = 'no transcription service: set settings.transcribe.url (a local Whisper, needs a yes) or the ALT API'; return { json: ctx }; });")
    code(w, "Tidy the lines", r"""
// One shape for every route: segments with start and end in seconds, the full text and the length in minutes.
const starts = $('Pick a way').all();
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const o = item.json || {}; const r = ctx.transcribe_request || {};
  let segs = Array.isArray(r.segments) ? r.segments : Array.isArray(o.segments) ? o.segments : [];
  segs = segs.map(s => ({ start: Number(s.start || 0), end: Number(s.end || s.start || 0), text: String(s.text || '').trim() })).filter(s => s.text);
  const err = o._tr_error || item.json._tr_error || (o.error ? String(o.error.message || o.error) : '') || (!segs.length && !o._tr_error ? 'no speech found' : '');
  ctx.transcript = { ok: segs.length > 0, error: segs.length ? '' : err, segments: segs, text: segs.map(s => s.text).join(' '),
    minutes: segs.length ? Math.round((segs[segs.length - 1].end - segs[0].start) / 6) / 10 : 0 };
  delete ctx._tr_route; delete ctx.transcribe_request; return { json: ctx }; });
""")
    w.chain("Start", "Pick a way", "Which way is it?")
    w.link("Which way is it?", "Skip: words given", 0)
    w.link("Which way is it?", "MAIN: Use our own tool", 1)
    w.link("Which way is it?", "ALT: Use tool with key", 2)
    w.link("Which way is it?", "Stop: no tool set", 3)
    for n in ("Skip: words given", "MAIN: Use our own tool", "ALT: Use tool with key", "Stop: no tool set"):
        w.link(n, "Tidy the lines")
    w.here = {"from": "A workflow has a sound file or a video.", "job": "We write down what is said, with the time of each line.",
              "back": "The note goes back with the lines, or with the reason why there are none.", "example": "A talk by Meera about starting a home store."}
    w.example = {"case": "mkt1_talk", "call": 0}
    N = None
    w.step("CHOOSE HOW TO LISTEN", ["We look if someone wrote down the words already.", "If not, we look which tool the business has for this."],
           "ctx.transcribe_request {segments, language}, settings.transcribe.", "logic", [["Start", "Pick a way", "Which way is it?"]],
           like="You look for the best way to hear the talk.", comes_in=["A sound file with the name \"{in.rec.title}\"."], card=["The way we use: {out._tr_route|say:given=the words are here already;service=our own tool;api=a tool with a key;none=there is no tool}."])
    w.step("WRITE DOWN THE WORDS", ["Only one of the four rows runs.", "The first row is for words that someone wrote down already.", "The second row uses a tool on our own computer, and the third one outside.", "The last row is for a business with no such tool, so there are no words.", "At the end each line has a start time and an end time."],
           "settings.transcribe (url, or provider 'api' with api_url and api_model). ALT: Header Auth 'AutoFlow Whisper Key'. 10 minutes for one file. Sets ctx.transcript.", "model",
           [["Skip: words given", N, "Tidy the lines"], ["MAIN: Use our own tool", N, N], ["ALT: Use tool with key", N, N], ["Stop: no tool set", N, N]], grid=True,
           like="You play the sound and type what you hear.",
           card=["Lines written down: {out.transcript.segments|count}. Length: {out.transcript.minutes} minutes.", "The first line: \"{out.transcript.segments.0.text}\""])
    return w


# ---------------------------------------------------------------------------
# CORE SUB 69 Publish Post (11 Dec 2026, wave 4)
# ---------------------------------------------------------------------------
PUBLISH_JS = r"""
// Format first: each platform's limits. Then a dry run (test or dry_run) or the live call; the live answer is read back.
const LIMITS = { instagram: { max: 2200, media: true, links: false }, facebook: { max: 63206 }, linkedin: { max: 3000, no_picture: 'we cannot put a picture on LinkedIn yet: post this one by hand, or take the picture off' }, gbp: { max: 1500 } };
const checkFormat = (p) => { const L = LIMITS[p.channel]; const text = String(p.text || ''); const errs = [];
  if (!L) errs.push('unknown channel ' + p.channel); else { if (L.no_picture && p.media_url) errs.push(L.no_picture); if (text.length > L.max) errs.push(`${text.length} characters, limit ${L.max}`);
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
  // This is the last step before the whole world sees it, so it looks at the stop switch itself.
  if ((ctx.settings || {}).kill_switch) errs.push('the stop switch is on');
  ctx._pub_route = errs.length ? 'refused' : dry ? 'dry' : ['facebook', 'instagram', 'linkedin', 'gbp'].includes(p.channel) ? p.channel : 'refused';
  ctx.published = { ok: false, errors: errs }; return { json: ctx }; });
""")
    switch(w, "Where does it go?", "={{ $json._pub_route }}", ["dry", "facebook", "instagram", "linkedin", "gbp", "refused"], fallback=False,
           labels={"dry": "Only a test", "facebook": "To Facebook", "instagram": "To Instagram", "linkedin": "To LinkedIn", "gbp": "To Google", "refused": "It breaks a rule"})
    code(w, "Skip: test run", r"""
// A pretend post. In test mode a post marked test_fail fails, so the callers' failure path can be tested.
return $input.all().map((item) => { const ctx = item.json; const p = ctx.publish_request || {};
  ctx.published = p.test_fail ? { ok: false, errors: ['the platform refused the post (planted failure)'], dry_run: true }
    : { ok: true, dry_run: true, id: `dry-${p.channel}-${p.post_key}`, url: `https://example.com/${p.channel}/${p.post_key}`, read_back: true };
  return { json: ctx }; });
""")
    gp = "={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.facebook_page_id + ($json.publish_request.media_url ? '/photos' : '/feed') }}"
    ONCE = "Asked once only: a second try after a slow answer could post it twice. "
    w.add("Post on Facebook", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": gp, "authentication": "predefinedCredentialType", "nodeCredentialType": "facebookGraphApi", "sendBody": True,
           "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.publish_request.media_url ? { message: $json.publish_request.text, url: $json.publish_request.media_url } : { message: $json.publish_request.text }) }}",
           "options": {"timeout": 60000}},
          disabled=True, notes="Facebook page post, with its picture when there is one. " + ONCE + "Switched off until the Facebook Graph API credential (page token) is added.", onError="continueRegularOutput")
    w.add("Prepare for Instagram", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.instagram_user_id + '/media' }}",
           "authentication": "predefinedCredentialType", "nodeCredentialType": "facebookGraphApi", "sendBody": True,
           "bodyParameters": {"parameters": [{"name": "image_url", "value": "={{ $json.publish_request.media_url }}"}, {"name": "caption", "value": "={{ $json.publish_request.text }}"}]}, "options": {"timeout": 60000}},
          disabled=True, notes="Instagram business account, call 1 of 2: makes the media container. Nobody sees it yet. Switched off until the credential exists.", onError="continueRegularOutput", retryOnFail=True, maxTries=2, waitBetweenTries=5000)
    if_(w, "Is it ready to show?", "={{ $json.id }}", op="notEmpty", typ="string", notes="The first call gave an id for the prepared post. Without one there is nothing to show, and the error goes on.")
    w.add("Show it on Instagram", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ 'https://graph.facebook.com/v21.0/' + $('Check the format').first().json.settings.social.instagram_user_id + '/media_publish' }}",
           "authentication": "predefinedCredentialType", "nodeCredentialType": "facebookGraphApi", "sendBody": True,
           "bodyParameters": {"parameters": [{"name": "creation_id", "value": "={{ $json.id }}"}]}, "options": {"timeout": 60000}},
          disabled=True, notes="Instagram business account, call 2 of 2: publishes the prepared post. Its answer is the id of the real post. Tried 3 times, since a picture may need a few seconds. "
                               "Switched off until the credential exists.", onError="continueRegularOutput", retryOnFail=True, maxTries=3, waitBetweenTries=5000)
    noop(w, "Skip: nothing to show", notes="Lane node: Instagram did not prepare the post. The error goes on to the next step.")
    w.add("Post on LinkedIn", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "https://api.linkedin.com/rest/posts", "authentication": "predefinedCredentialType", "nodeCredentialType": "linkedInOAuth2Api",
           "sendHeaders": True, "headerParameters": {"parameters": [{"name": "LinkedIn-Version", "value": "={{ $json.settings.social.linkedin_version || '202604' }}"},
                                                                    {"name": "X-Restli-Protocol-Version", "value": "2.0.0"}]},
           "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify({ author: $json.settings.social.linkedin_author, commentary: $json.publish_request.text, visibility: 'PUBLIC', distribution: { feedDistribution: 'MAIN_FEED' }, lifecycleState: 'PUBLISHED' }) }}",
           "options": {"timeout": 60000, "response": {"response": {"fullResponse": True}}}},
          disabled=True, notes="A company page post. LinkedIn gives the number of the post in a header (x-restli-id), so the whole answer is read. " + ONCE +
                               "Switched off until the LinkedIn credential exists. Never the owner's personal account.", onError="continueRegularOutput")
    w.add("Post on Google", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "POST", "url": "={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.social.gbp_location + '/localPosts' }}", "authentication": "predefinedCredentialType",
           "nodeCredentialType": "googleBusinessProfileOAuth2Api", "sendBody": True, "specifyBody": "json",
           "jsonBody": "={{ JSON.stringify(Object.assign({ languageCode: 'en', summary: $json.publish_request.text, topicType: 'STANDARD' }, $json.publish_request.media_url ? { media: [{ mediaFormat: 'PHOTO', sourceUrl: $json.publish_request.media_url }] } : {})) }}",
           "options": {"timeout": 60000}},
          disabled=True, notes="Google Business Profile update, with its picture when there is one. " + ONCE + "Switched off until the credential exists.", onError="continueRegularOutput")
    code(w, "Read the answer", r"""
// The live answer: an id means posted; anything else is an error for the caller to alert. (A read-back GET by id is the next step once live.)
// On Instagram only the second call (media_publish) counts. The id of the first call is a prepared post that nobody can see. A switched-off
// step hands on what it got, so with the second call off that first id would come through here: it never counts.
const starts = $('Check the format').all();
const prepared = $('Prepare for Instagram').isExecuted ? $('Prepare for Instagram').all().map((x) => String((x.json || {}).id || '')).filter(Boolean) : [];
return $input.all().map((item, i) => { const ctx = Object.assign({}, (starts[i] || starts[0]).json); const o = item.json || {};
  const id = String(o.post_id || o.id || o.name || (o.headers || {})['x-restli-id'] || ''); const hidden = !!id && prepared.includes(id);
  ctx.published = id && !hidden ? { ok: true, dry_run: false, id, url: o.permalink_url || o.searchUrl || '', read_back: false }
    : { ok: false, dry_run: false, errors: [hidden ? 'the post is prepared but not shown: switch on the step "Show it on Instagram"' : o._pub_route ? 'the step that posts there is switched off in CORE SUB 69' : o.error ? String(o.error.message || JSON.stringify(o.error)).slice(0, 300) : 'no id in the answer'] };
  return { json: ctx }; });
""")
    noop(w, "Stop: bad format", notes="Lane node: the format check failed; ctx.published.errors says why.")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx._pub_route; return { json: ctx }; });", notes="Ending. ctx.published: ok, id, url, errors.")
    w.chain("Start", "Check the format", "Where does it go?")
    w.link("Where does it go?", "Skip: test run", 0)
    w.link("Where does it go?", "Post on Facebook", 1)
    w.link("Where does it go?", "Prepare for Instagram", 2)
    w.link("Where does it go?", "Post on LinkedIn", 3)
    w.link("Where does it go?", "Post on Google", 4)
    w.link("Where does it go?", "Stop: bad format", 5)
    w.link("Prepare for Instagram", "Is it ready to show?")
    w.link("Is it ready to show?", "Show it on Instagram", 0)
    w.link("Is it ready to show?", "Skip: nothing to show", 1)
    for n in ("Post on Facebook", "Show it on Instagram", "Skip: nothing to show", "Post on LinkedIn", "Post on Google"):
        w.link(n, "Read the answer")
    w.link("Read the answer", "Return")
    w.link("Skip: test run", "Return")
    w.link("Stop: bad format", "Return")
    w.here = {"from": "The posting desk gives us one post that has a yes.", "job": "We put it up in one place, such as LinkedIn.",
              "back": "The note goes back: it went out, or it failed and why.", "example": "A post about cushion covers for LinkedIn."}
    w.example = {"case": "mkt2_post", "call": 0}
    N = None
    w.step("CHECK THE POST FIRST", ["Each place has its own rules, such as how long a text may be.", "Instagram needs a picture, and no link in the text.", "A post that breaks a rule does not go out.", "Nothing goes out while the stop switch is on."],
           "ctx.publish_request {post_key, channel, text, media_url}, settings.dry_run, settings.kill_switch.", "logic", [["Start", "Check the format", "Where does it go?"]],
           like="You look if the text fits on the board.", comes_in=["A post for {in.publish_request.channel}: \"{in.publish_request.text}\""], card=["Rules it breaks: {out.published.errors|count}."])
    w.step("PUT IT UP", ["Only one of the rows runs, one for each place.", "In a test run nothing goes out, and we give back a made-up link.", "The rows for real places are switched off until their logins are there.", "On Instagram we first prepare the post, and then show it.", "Each place is asked once, so one post never goes out twice.", "If a place gives us a number for the post that people see, it went out."],
           "settings.social, Facebook Graph (page token), LinkedIn OAuth2, Google Business Profile OAuth2. One try, 60 seconds; only Instagram's two calls are tried again (they make no second post). Instagram: /media, then /media_publish. LinkedIn: settings.social.linkedin_version.", "write",
           [["Skip: test run", N, N, N, N], ["Stop: bad format", N, N, N, N], ["Post on Facebook", N, N, N, N], ["Post on LinkedIn", N, N, "Read the answer", "Return"], ["Post on Google", N, N, N, N],
            ["Prepare for Instagram", "Is it ready to show?", "Show it on Instagram", N, N], [N, N, "Skip: nothing to show", N, N]], grid=True,
           like="You pin the post on the right board.", card=["Did it go out? {out.published.dry_run|say:true=No, this is a test run;*=Yes}.", "What we tell the posting desk: {out.published.ok|say:true=it worked;*=it failed}."])
    return w


def build_core(settings):
    return [llm_call(), decision_call(), normalize(), record_store(), match_save(), classify(), draft(), alert(), approve(), send(),
            due_check(), booking(), read_document(), checklist(), run_log(), payment_link(), file_intake(), make_document(), report_builder(), transcribe(), publish_post(), match_records(), error_alert(settings)]
