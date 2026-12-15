"""
sal5.py - SAL-5 Outbound to a clean list (TUC sheet v1, wave 4).

Expert method: an outbound seller starts from a list that fits the ideal customer (trade, city, size), removes anyone
who is already a lead or has said no, reads each company's own website to find one true, specific fact, and writes a short
note that opens with that fact and one reason to talk. A few a day, from a real inbox, each read by a person before it
goes, one polite follow-up, and a "stop" is honoured at once and for good. No scraping of LinkedIn, no bought lists.
  SAL5 MAIN 01 Upload List      CSV upload (form) or the test webhook -> SAL5 SUB 10 Import List
  SAL5 MAIN 02 Daily Outreach   weekdays 10:05 (or the test webhook) -> SAL5 SUB 11 -> SAL5 SUB 12 per prospect
  SAL5 MAIN 03 Opt Out          a "stop" (form, webhook from the inbox flow, or test) -> SAL5 SUB 13
Every message names a sentence taken from the company's own website. No fact found = no message.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger, switch
from sysbase import settings_for, main, TZ_JS

SYSTEM = "SAL-5"
FOLDER = "Blueprint / SAL-5 Outbound"
TABLES = {"prospects": "sal_prospects", "optouts": "sal_optouts", "leads": "sal_leads"}
N = None

OUTBOUND = {
    "icp": {"industries": ["dental clinic", "physiotherapy clinic", "eye clinic", "skin clinic"], "cities": ["pune", "pimpri-chinchwad"],
            "min_employees": 3, "max_employees": 50},
    "daily_cap": 15, "follow_up_days": 4, "max_touches": 2,
    "free_mail": ["gmail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com", "rediffmail.com", "icloud.com", "live.com"],
    "reasons": {"dental clinic": "Clinics that are growing often lose new-patient enquiries that arrive after hours or on busy mornings.",
                "physiotherapy clinic": "Busy physio clinics often lose bookings when the phone rings during sessions.",
                "eye clinic": "Eye clinics often get the same questions about tests and timings many times a day.",
                "skin clinic": "Skin clinics often get enquiries on Instagram and WhatsApp late at night that wait till morning.",
                "default": "Growing practices often lose enquiries that arrive when the front desk is busy."},
    "offer": "We set up a small enquiry desk that answers within a minute and books the visit, and your team approves every reply.",
    "subject": "A question for {company}",
    "signature": "Satvik Jain, Miraya AutoFlow, Pune",
    "stop_line": "If you would rather not hear from us, reply stop and we will not write again.",
    "boilerplate": ["cookie", "privacy", "rights reserved", "copyright", "log in", "login", "sign in", "subscribe", "terms", "javascript", "loading",
                    "click here", "book now", "call now", "whatsapp us"],
    "_doc": "icp: who fits (trade, city, staff). daily_cap: most messages sent a day, first notes and follow-ups together. "
            "follow_up_days and max_touches: one follow-up after 4 days, then stop. free_mail: these domains never match a "
            "company. reasons: one line per trade. boilerplate: website lines that are never used as a fact.",
}

ROWS_JS = r"""
// Any column names in, one shape out. The key is the website's domain, else a company email's domain, else the email.
const pick = (r, names) => { for (const n of names) for (const k of Object.keys(r)) if (k.toLowerCase().replace(/[^a-z]/g, '') === n) { const v = String(r[k] ?? '').trim(); if (v) return v; } return ''; };
const hostOf = (u) => String(u || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').split(/[\/?#]/)[0];
const cleanRows = (rows, O) => rows.map((r, i) => { const email = pick(r, ['email', 'emailaddress', 'contactemail']).toLowerCase();
  const site = pick(r, ['website', 'site', 'url', 'web']); const host = hostOf(site); const ed = email.includes('@') ? email.split('@')[1] : '';
  const domain = host || ((O.free_mail || []).includes(ed) ? '' : ed);
  const emp = pick(r, ['employees', 'staff', 'size', 'teamsize', 'headcount']);
  return { row: i + 1, company: pick(r, ['company', 'companyname', 'name', 'business']), website: host ? 'https://' + host : '', domain, email,
    first_name: pick(r, ['firstname', 'contactname', 'contact', 'person']).split(/\s+/)[0] || '', city: pick(r, ['city', 'town', 'location']).toLowerCase(),
    industry: pick(r, ['industry', 'trade', 'category', 'type']).toLowerCase(), employees: emp === '' ? null : Number(String(emp).replace(/[^0-9.]/g, '')),
    key: domain || email }; });
"""

SORT_JS = r"""
// The seller's checks, in order: an email to write to, the ideal-customer filters, the list itself, existing prospects,
// existing leads (same email, or same company domain unless it is free mail), and every opt-out.
const sortRows = (rows, leads, prospects, optouts, O) => {
  const I = O.icp || {}; const ind = (I.industries || []).map(x => x.toLowerCase()), cities = (I.cities || []).map(x => x.toLowerCase());
  const free = new Set(O.free_mail || []); const leadEmails = new Set(), leadDomains = new Set();
  for (const l of leads) { const e = String(l.email || '').toLowerCase().trim(); if (!e) continue; leadEmails.add(e); const d = e.split('@')[1]; if (d && !free.has(d)) leadDomains.add(d); }
  const have = new Set(prospects.map(p => p.record_key)); const opt = new Set(optouts.flatMap(o => [String(o.email || '').toLowerCase(), String(o.domain || '').toLowerCase(), String(o.record_key || '').toLowerCase()]).filter(Boolean));
  const seen = new Set(); const out = [];
  for (const r of rows) { let why = '';
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(r.email)) why = 'no valid email';
    else if (!ind.includes(r.industry)) why = `outside the filters: trade "${r.industry || '-'}"`;
    else if (!cities.includes(r.city)) why = `outside the filters: city "${r.city || '-'}"`;
    else if (r.employees == null || !isFinite(r.employees)) why = 'outside the filters: staff not known';
    else if (r.employees < Number(I.min_employees || 0) || r.employees > Number(I.max_employees || 1e9)) why = `outside the filters: ${r.employees} staff`;
    if (!why && seen.has(r.key)) why = 'twice in this list';
    else if (!why && have.has(r.key)) why = 'already in the prospect list';
    else if (!why && (leadEmails.has(r.email) || (r.domain && leadDomains.has(r.domain)))) why = 'already a lead';
    else if (!why && (opt.has(r.email) || (r.domain && opt.has(r.domain)))) why = 'opted out before';
    if (!['twice in this list', 'already in the prospect list'].includes(why) && r.key) seen.add(r.key);
    out.push(Object.assign({}, r, { why })); }
  return out; };
"""

FACT_JS = r"""
// The website's own words: scripts and menus out, then the most specific sentence (a number, a year, a new branch, a
// count of patients or years) of 6 to 30 words. Boilerplate never counts. No good sentence = no fact.
const textOf = (html) => String(html || '').replace(/<script[\s\S]*?<\/script>/gi, ' ').replace(/<style[\s\S]*?<\/style>/gi, ' ').replace(/<(nav|footer)[\s\S]*?<\/\1>/gi, ' ')
  .replace(/<(br|\/p|\/h[1-6]|\/li|\/div|\/section|\/title|\/td)[^>]*>/gi, '. ').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&#39;|&rsquo;/g, "'")
  .replace(/\s+/g, ' ').trim();
const findFact = (html, O) => { const sents = textOf(html).split(/(?<=[.!?])\s+/).map(s => s.replace(/^[.\s]+/, '').trim()).filter(Boolean);
  const bad = (O.boilerplate || []).map(b => b.toLowerCase()); let best = null;
  for (const s of sents) { const w = s.split(/\s+/).length; if (w < 6 || w > 30) continue; const l = s.toLowerCase(); if (bad.some(b => l.includes(b))) continue;
    let sc = 0; if (/\d/.test(s)) sc += 2;
    if (/\b(since|founded|established|opened|launched|new|added|award|branch|branches|patients|clients|years|team of|started|now offer)\b/i.test(s)) sc += 2;
    if (/\b(we|our)\b/i.test(s)) sc += 1; if (/!$/.test(s)) sc -= 2;
    if (!best || sc > best.sc) best = { s: s.replace(/[.]+$/, ''), sc }; }
  return best && best.sc >= 3 ? best.s : ''; };
"""


def sub10(base):
    w = WF("SAL5_SUB_10", "SAL5 SUB 10 Import List", "SUB", SYSTEM,
           "Reads a CSV list of companies, keeps only those that fit the filters (trade, city, staff) and have an email, and "
           "drops anyone already on the list, already a lead or opted out. Every row is saved as new or skipped with the "
           "reason. Sends nothing.", folder=FOLDER, tables=["sal_prospects", "sal_leads", "sal_optouts", "core_run_log"])
    start(w)
    code(w, "Is there a file?", r"""
return $input.all().map((item) => { const ctx = item.json; const b = item.binary || {}; const k = Object.keys(b)[0];
  ctx.file_kind = k ? 'csv' : 'none'; return { json: ctx, binary: k ? { data: b[k] } : undefined }; });
""")
    switch(w, "Which file?", "={{ $json.file_kind }}", ["csv", "none"], fallback=False)
    w.add("Read CSV", "n8n-nodes-base.extractFromFile", 1, {"operation": "csv", "binaryPropertyName": "data", "options": {"headerRow": True}},
          notes="One item per company, with the list's own column names.")
    noop(w, "Rows in the request", notes="Lane node: the test webhook sends the rows.")
    code(w, "Clean the rows", ROWS_JS + r"""
const ctx = Object.assign({}, $('Is there a file?').first().json);
const rows = ctx.file_kind === 'none' ? ((ctx.raw || {}).rows || []) : $input.all().map(x => x.json);
ctx.rows = cleanRows(rows, ctx.settings.outbound || {}); ctx.store_request = { action: 'list', table: 'leads', limit: 100000 };
return [{ json: ctx }];
""")
    run_sub(w, "Leads", "CORE_SUB_63")
    code(w, "Ask for prospects", "return $input.all().map((item) => { const ctx = item.json; ctx._leads = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Prospects", "CORE_SUB_63")
    code(w, "Ask for opt-outs", "return $input.all().map((item) => { const ctx = item.json; ctx._prospects = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'optouts', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Opt-outs", "CORE_SUB_63")
    code(w, "Sort the rows", SORT_JS + r"""
// New and skipped rows are saved (one row per company); a second copy in the list and a company already on the list are
// counted, not saved again.
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {};
const sorted = sortRows(ctx.rows, ctx._leads, ctx._prospects, (ctx.store_result || {}).rows || [], O);
const count = {}; for (const r of sorted) { const k = r.why ? r.why.replace(/:.*/, '') : 'new'; count[k] = (count[k] || 0) + 1; }
const save = sorted.filter(r => r.key && !['twice in this list', 'already in the prospect list'].includes(r.why));
ctx.import = { rows: sorted.length, counts: count, new_keys: sorted.filter(r => !r.why).map(r => r.key), skipped: sorted.filter(r => r.why).map(r => ({ row: r.row, key: r.key, why: r.why })) };
delete ctx._leads; delete ctx._prospects; delete ctx.store_result; delete ctx.rows;
const list = save.length ? save.map(r => ({ action: 'insert', table: 'prospects', data: { record_key: r.key, company: r.company, website: r.website, email: r.email,
  first_name: r.first_name, city: r.city, industry: r.industry, employees: r.employees == null ? '' : String(r.employees), status: r.why ? 'skipped' : 'new', skip_reason: r.why,
  touches: '0', source_file: String((ctx.raw || {}).source || 'upload'), created_at: ctx.now, updated_at: ctx.now } }))
  : [{ action: 'find', table: 'prospects', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map(s => ({ json: Object.assign({}, ctx, { store_request: s }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Sort the rows').first().json);
ctx.result = Object.assign({ status: 'imported' }, ctx.import); ctx.path = 'import'; ctx.record_id = String((ctx.raw || {}).source || 'upload');
delete ctx.store_request; delete ctx.import; return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Is there a file?", "Which file?")
    w.link("Which file?", "Read CSV", 0)
    w.link("Which file?", "Rows in the request", 1)
    w.link("Read CSV", "Clean the rows")
    w.link("Rows in the request", "Clean the rows")
    w.chain("Clean the rows", "Leads", "Ask for prospects", "Prospects", "Ask for opt-outs", "Opt-outs", "Sort the rows", "Save", "Build result", "Write run log", "Return")
    w.step("READ THE LIST", "A CSV upload, or rows from the test webhook, in one clean shape.", "Nothing", "input",
           [["Start", "Is there a file?", "Which file?", "Read CSV", "Clean the rows"], [N, N, N, "Rows in the request", N]], grid=True)
    w.step("CHECK EVERY ROW", "Email, filters, twice in the list, already on the list, already a lead, opted out.",
           "settings.outbound.icp, Tables sal_leads, sal_prospects, sal_optouts", "logic",
           [["Leads", "Ask for prospects", "Prospects", "Ask for opt-outs", "Opt-outs", "Sort the rows"]])
    w.step("SAVE", "New and skipped rows with the reason; result and run log. Nothing is sent.", "Table sal_prospects", "write",
           [["Save", "Build result", "Write run log", "Return"]])
    return w


def sub11(base):
    w = WF("SAL5_SUB_11", "SAL5 SUB 11 Daily Outreach", "SUB", SYSTEM,
           "Picks today's prospects within the daily cap (follow-ups first, then new ones), never anyone who opted out, "
           "replied or was rejected, and runs SAL5 SUB 12 for each.", folder=FOLDER, tables=["sal_prospects", "sal_optouts", "core_run_log"])
    start(w)
    code(w, "Ask for prospects", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Prospects", "CORE_SUB_63")
    code(w, "Ask for opt-outs", "return $input.all().map((item) => { const ctx = item.json; ctx._prospects = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'optouts', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Opt-outs", "CORE_SUB_63")
    code(w, "Pick today's list", TZ_JS + r"""
// The cap counts every message sent today, first notes and follow-ups. Follow-ups that are due go first.
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const tz = (ctx.settings.business || {}).timezone;
const P = ctx._prospects || []; const nowMs = Date.parse(ctx.now); const today = localOf(nowMs, tz).ymd;
const opt = new Set((((ctx.store_result || {}).rows) || []).flatMap(o => [String(o.email || '').toLowerCase(), String(o.domain || '').toLowerCase(), String(o.record_key || '').toLowerCase()]).filter(Boolean));
const blocked = (p) => opt.has(String(p.email || '').toLowerCase()) || opt.has(String(p.record_key || '').toLowerCase()) || ['opted_out', 'replied', 'bounced', 'rejected', 'skipped', 'no_fact'].includes(p.status);
const sentToday = P.filter(p => p.last_sent_at && localOf(Date.parse(p.last_sent_at), tz).ymd === today).length;
const slots = Math.max(0, Number(O.daily_cap || 0) - sentToday);
const follow = P.filter(p => p.status === 'sent' && Number(p.touches || 0) < Number(O.max_touches || 1) && p.next_touch_at && Date.parse(p.next_touch_at) <= nowMs && !blocked(p))
  .sort((a, b) => String(a.next_touch_at).localeCompare(String(b.next_touch_at)));
const fresh = P.filter(p => p.status === 'new' && !blocked(p)).sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)) || String(a.record_key).localeCompare(String(b.record_key)));
const today_list = follow.concat(fresh).slice(0, slots);
ctx.day = { date: today, cap: Number(O.daily_cap || 0), sent_before: sentToday, picked: today_list.map(p => p.record_key), follow_ups: follow.length, fresh: fresh.length };
delete ctx._prospects; delete ctx.store_result; delete ctx.store_request;
if (!today_list.length) return [{ json: Object.assign({}, ctx, { _none: true }) }];
return today_list.map(p => ({ json: Object.assign({}, ctx, { prospect: p }) }));
""")
    if_(w, "Anyone today?", "={{ !$json._none }}")
    run_sub(w, "Write and send each", "SAL5_SUB_12", each=True)
    noop(w, "Nobody today", notes="Lane node: the cap is used, or nobody is due.")
    code(w, "Build result", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {});
const done = outs.map(o => o.touch).filter(Boolean);
ctx.result = { status: 'done', day: ctx.day, touches: done, sent: done.filter(t => t.status === 'sent').length };
ctx.path = 'outreach'; ctx.record_id = (ctx.day || {}).date || '';
for (const k of ['prospect', 'touch', 'draft', 'outbound', 'approval', 'send_result', 'store_request', 'store_result', '_none', 'page_html']) delete ctx[k];
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for prospects", "Prospects", "Ask for opt-outs", "Opt-outs", "Pick today's list", "Anyone today?")
    w.link("Anyone today?", "Write and send each", 0)
    w.link("Anyone today?", "Nobody today", 1)
    w.link("Write and send each", "Build result")
    w.link("Nobody today", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.step("TODAY'S LIST", "Prospects and opt-outs; follow-ups due first, then new ones, within the daily cap.",
           "Tables sal_prospects, sal_optouts, settings.outbound.daily_cap", "logic",
           [["Start", "Ask for prospects", "Prospects", "Ask for opt-outs", "Opt-outs", "Pick today's list"]])
    w.step("ONE BY ONE", "SAL5 SUB 12 per prospect: website fact, message, a person approves, send.", "SAL5 SUB 12", "write",
           [["Anyone today?", "Write and send each", "Build result", "Write run log", "Return"], [N, "Nobody today", N, N, N]], grid=True)
    return w


def sub12(base):
    w = WF("SAL5_SUB_12", "SAL5 SUB 12 Write One Message", "SUB", SYSTEM,
           "For one prospect: reads the company's website and takes one specific sentence from it, writes a short note (or "
           "the one follow-up) that quotes it, asks a person to approve (CORE SUB 55), sends only if approved (CORE SUB 56) "
           "and saves the outcome. No fact on the site = no message.", folder=FOLDER, tables=["sal_prospects"])
    start(w)
    code(w, "Which page?", r"""
// A first note needs the website; a follow-up reuses the fact already found. Test mode reads raw.pages[domain].
return $input.all().map((item) => { const ctx = item.json; const p = ctx.prospect; const follow = p.status === 'sent';
  ctx.is_follow_up = follow; ctx._fetch = !follow && ctx.test_mode !== true && !!p.website;
  ctx.page_html = !follow && ctx.test_mode === true ? String((((ctx.raw || {}).pages) || {})[p.record_key] || '') : ''; return { json: ctx }; });
""")
    if_(w, "Fetch the site?", "={{ $json._fetch }}")
    w.add("Open the website", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "GET", "url": "={{ $json.prospect.website }}", "options": {"timeout": 15000, "redirect": {"redirect": {"maxRedirects": 5}},
                                                                             "response": {"response": {"responseFormat": "text", "outputPropertyName": "html", "neverError": True}}}},
          notes="One GET of the company's home page. No answer or an error page = no fact.", onError="continueRegularOutput")
    noop(w, "Page given or follow-up", notes="Lane node: test mode gives the page; a follow-up needs no page.")
    code(w, "Find a fact and write", FACT_JS + r"""
const base = $('Which page?').first().json; const got = $input.first().json || {}; const ctx = Object.assign({}, base); const O = ctx.settings.outbound || {}; const p = ctx.prospect;
const html = ctx._fetch ? String(got.html || got.data || '') : ctx.page_html;
const fact = ctx.is_follow_up ? String(p.fact || '') : findFact(html, O);
const hi = p.first_name ? `Hi ${p.first_name},` : `Hi ${p.company} team,`;
const reason = (O.reasons || {})[p.industry] || (O.reasons || {}).default || '';
const text = !fact ? '' : ctx.is_follow_up
  ? [hi, '', `A short follow-up on my note about this line on your website: "${fact}." If an enquiry desk that answers within a minute would help ${p.company}, I am happy to show you in 15 minutes.`, '', O.signature || '', '', O.stop_line || ''].join('\n')
  : [hi, '', `I was reading your website and saw this: "${fact}."`, '', reason, '', O.offer || '', '', 'Would a 15-minute call next week be useful?', '', O.signature || '', '', O.stop_line || ''].join('\n');
ctx.fact = fact; ctx.message = text; ctx.has_message = !!fact && !!p.email;
if (ctx.has_message) { ctx.draft = { text, needs_approval: true, risk_flags: ['outbound email', `${p.company}, ${p.industry}, ${p.city}`, ctx.is_follow_up ? 'follow-up' : 'first note'] };
  ctx.outbound = { channel: 'email', to: p.email, subject: String(O.subject || 'Hello').replace('{company}', p.company) + (ctx.is_follow_up ? ' (follow-up)' : ''), text }; }
delete ctx.page_html; return [{ json: ctx }];
""")
    if_(w, "Anything to send?", "={{ $json.has_message }}")
    run_sub(w, "Person approves", "CORE_SUB_55")
    code(w, "Send if approved", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') ctx.outbound = Object.assign({}, ctx.outbound, { cancelled: true, cancel_reason: a.decision || 'not approved' });
  else ctx.outbound.text = a.final_text || ctx.outbound.text; return { json: ctx }; });
""")
    run_sub(w, "Send", "CORE_SUB_56")
    noop(w, "No fact: skip", notes="Lane node: no specific sentence on the website, so no message.")
    noop(w, "No fact: on", notes="Lane node: carries the no-fact path past the sending steps.")
    code(w, "Save the prospect", r"""
// sent: touches + 1, the next follow-up date (or none after the last touch). Rejected or no fact: never picked again.
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const p = ctx.prospect;
// CORE SUB 56 says what happened: sent, or dry_run in tests and dry-run mode. Blocked or cancelled is not sent.
const a = ctx.approval || {}; const sent = ctx.has_message && a.decision === 'approved' && ['sent', 'dry_run'].includes((ctx.sent || {}).status); const t = Number(p.touches || 0) + (sent ? 1 : 0);
const status = !ctx.has_message ? 'no_fact' : sent ? 'sent' : a.decision === 'timed_out' ? p.status : 'rejected';
ctx.store_request = { action: 'update', table: 'prospects', data: { record_key: p.record_key, status, touches: String(t), fact: ctx.fact || p.fact || '',
  message: sent ? ctx.outbound.text.slice(0, 4000) : (p.message || ''), approved_by: sent ? (a.by || 'approver') : (p.approved_by || ''),
  last_sent_at: sent ? ctx.now : (p.last_sent_at || ''), next_touch_at: sent && t < Number(O.max_touches || 1) ? new Date(Date.parse(ctx.now) + Number(O.follow_up_days || 4) * 864e5).toISOString() : '',
  skip_reason: !ctx.has_message ? 'no specific fact on the website' : (p.skip_reason || ''), updated_at: ctx.now } };
ctx.touch = { key: p.record_key, status, follow_up: !!ctx.is_follow_up, fact: ctx.fact || '', to: sent ? ctx.outbound.to : '', text: sent ? ctx.outbound.text : '' };
return [{ json: ctx }];
""")
    run_sub(w, "Save", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });", notes="Ending. ctx.touch.")
    w.chain("Start", "Which page?", "Fetch the site?")
    w.link("Fetch the site?", "Open the website", 0)
    w.link("Fetch the site?", "Page given or follow-up", 1)
    w.link("Open the website", "Find a fact and write")
    w.link("Page given or follow-up", "Find a fact and write")
    w.chain("Find a fact and write", "Anything to send?")
    w.link("Anything to send?", "Person approves", 0)
    w.link("Anything to send?", "No fact: skip", 1)
    w.chain("Person approves", "Send if approved", "Send", "Save the prospect")
    w.link("No fact: skip", "No fact: on")
    w.link("No fact: on", "Save the prospect")
    w.chain("Save the prospect", "Save", "Return")
    w.step("WEBSITE FACT", "The home page once; the most specific sentence on it. A follow-up reuses the fact.",
           "settings.outbound.boilerplate", "input",
           [["Start", "Which page?", "Fetch the site?", "Open the website", "Find a fact and write"], [N, N, N, "Page given or follow-up", N]], grid=True)
    w.step("APPROVE AND SEND", "A person approves every message (CORE SUB 55); sent only if approved (CORE SUB 56).",
           "settings.approval, settings.outbound", "write",
           [["Anything to send?", "Person approves", "Send if approved", "Send", "Save the prospect", "Save", "Return"], [N, "No fact: skip", N, "No fact: on", N, N, N]], grid=True)
    return w


def sub13(base):
    w = WF("SAL5_SUB_13", "SAL5 SUB 13 Opt Out", "SUB", SYSTEM,
           "Records a 'stop' for an email (and its company domain unless it is free mail) and marks every matching prospect "
           "opted out, so nobody there is written to again.", folder=FOLDER, tables=["sal_optouts", "sal_prospects"])
    start(w)
    code(w, "Ask for prospects", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Prospects", "CORE_SUB_63")
    code(w, "Plan the writes", r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const r = ctx.raw || {};
const email = String(r.email || r.Email || '').trim().toLowerCase(); const d = email.includes('@') ? email.split('@')[1] : String(r.domain || '').toLowerCase();
const domain = (O.free_mail || []).includes(d) ? '' : d;
const hits = (((ctx.store_result || {}).rows) || []).filter(p => (email && String(p.email || '').toLowerCase() === email) || (domain && p.record_key === domain));
const writes = (email || domain ? [{ action: 'insert', table: 'optouts', data: { record_key: email || domain, email, domain, reason: String(r.reason || 'replied stop'), at: ctx.now } }] : [])
  .concat(hits.map(p => ({ action: 'update', table: 'prospects', data: { record_key: p.record_key, status: 'opted_out', next_touch_at: '', updated_at: ctx.now } })));
ctx.result = { status: email || domain ? 'opted out' : 'no email given', email, domain, prospects: hits.map(p => p.record_key) };
delete ctx.store_result;
const list = writes.length ? writes : [{ action: 'find', table: 'optouts', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map(s => ({ json: Object.assign({}, ctx, { store_request: s }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('Plan the writes').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for prospects", "Prospects", "Plan the writes", "Save", "Return")
    w.step("STOP MEANS STOP", "The opt-out is saved and every matching prospect is marked; nobody there is written to again.",
           "Tables sal_optouts, sal_prospects", "write", [["Start", "Ask for prospects", "Prospects", "Plan the writes", "Save", "Return"]])
    return w


def build_sal5(base):
    s = settings_for(base, SYSTEM, TABLES, {}, outbound=OUTBOUND)
    s["business"] = dict(base["business"], name="Miraya AutoFlow", industry="Automation for clinics", signature="Satvik Jain, Miraya AutoFlow")
    form = {"make": lambda w: form_trigger(w, "List upload form", "sal5-list", "Upload a prospect list", "A CSV with company, website, email, first name, city, industry and staff.",
                                           [{"fieldLabel": "List", "fieldType": "file", "requiredField": True, "acceptFileTypes": ".csv"}]),
            "channel": "form", "what": "The owner uploads a CSV list", "needs": "Nothing"}
    daily = {"make": lambda w: schedule(w, "Weekdays 10:05", "5 10 * * 1-5", notes="10:05 on working days, in the business time zone."),
             "channel": "schedule", "what": "Working days at 10:05", "needs": "Email sending set up in CORE SUB 56"}
    stop_form = {"make": lambda w: form_trigger(w, "Opt-out form", "sal5-optout", "Record an opt-out", "Someone replied stop. Enter their email.",
                                                [{"fieldLabel": "Email", "requiredField": True}, {"fieldLabel": "Reason"}]),
                 "channel": "form", "what": "Someone replied stop", "needs": "Nothing"}
    m1 = main("SAL5_MAIN_01", "SAL5 MAIN 01 Upload List", SYSTEM,
              "Imports a CSV list of companies: keeps those that fit the filters and have an email, drops anyone already on "
              "the list, already a lead or opted out, and saves every row with the reason. Sends nothing.",
              FOLDER, s, "SAL5_SUB_10", [form], "sal5-main01-test", "Body: {rows: [{company, website, email, first_name, city, industry, employees}], source, now}.")
    m2 = main("SAL5_MAIN_02", "SAL5 MAIN 02 Daily Outreach", SYSTEM,
              "On working days writes to a few prospects within the daily cap: each note quotes a sentence from the company's "
              "own website, a person approves every message before it is sent, one follow-up, and opt-outs are honoured.",
              FOLDER, s, "SAL5_SUB_11", [daily], "sal5-main02-test", "Body: {pages: {domain: html}, now}.")
    m3 = main("SAL5_MAIN_03", "SAL5 MAIN 03 Opt Out", SYSTEM,
              "Records a 'stop' and marks every prospect with that email or company domain opted out for good.",
              FOLDER, s, "SAL5_SUB_13", [stop_form], "sal5-main03-test", "Body: {email, reason, now}.")
    return [sub10(base), sub12(base), sub11(base), sub13(base), m1, m2, m3]
