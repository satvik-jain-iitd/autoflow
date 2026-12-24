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
from sysbase import settings_for, main, TZ_JS, look_again, apply_answer_js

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
    code(w, "Look for a file", r"""
return $input.all().map((item) => { const ctx = item.json; const b = item.binary || {}; const k = Object.keys(b)[0];
  ctx.file_kind = k ? 'csv' : 'none'; return { json: ctx, binary: k ? { data: b[k] } : undefined }; });
""")
    switch(w, "File or typed rows?", "={{ $json.file_kind }}", ["csv", "none"], fallback=False,
           labels={"csv": "A file came in", "none": "The rows are typed in"})
    w.add("Read the file", "n8n-nodes-base.extractFromFile", 1, {"operation": "csv", "binaryPropertyName": "data", "options": {"headerRow": True}},
          notes="One item per company, with the list's own column names.")
    noop(w, "Skip: rows are given", notes="Lane node: the test webhook sends the rows.")
    code(w, "Tidy the rows", ROWS_JS + r"""
const ctx = Object.assign({}, $('Look for a file').first().json);
const rows = ctx.file_kind === 'none' ? ((ctx.raw || {}).rows || []) : $input.all().map(x => x.json);
ctx.rows = cleanRows(rows, ctx.settings.outbound || {}); ctx.store_request = { action: 'list', table: 'leads', limit: 100000 };
return [{ json: ctx }];
""")
    run_sub(w, "List the leads", "CORE_SUB_63")
    code(w, "Ask for companies", "return $input.all().map((item) => { const ctx = item.json; ctx._leads = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List the companies", "CORE_SUB_63")
    code(w, "Ask who said stop", "return $input.all().map((item) => { const ctx = item.json; ctx._prospects = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'optouts', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List who said stop", "CORE_SUB_63")
    code(w, "Check each company", SORT_JS + r"""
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
    run_sub(w, "Save each company", "CORE_SUB_63", each=True)
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Check each company').first().json);
ctx.result = Object.assign({ status: 'imported' }, ctx.import); ctx.path = 'import'; ctx.record_id = String((ctx.raw || {}).source || 'upload');
delete ctx.store_request; delete ctx.import; return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Look for a file", "File or typed rows?")
    w.link("File or typed rows?", "Read the file", 0)
    w.link("File or typed rows?", "Skip: rows are given", 1)
    w.link("Read the file", "Tidy the rows")
    w.link("Skip: rows are given", "Tidy the rows")
    w.chain("Tidy the rows", "List the leads", "Ask for companies", "List the companies", "Ask who said stop", "List who said stop", "Check each company", "Save each company", "Build result", "Write run log", "Return")
    w.here = {"from": "The owner uploads a list of companies that may need our help.",
              "job": "We check each company on the list, and save who fits and who does not.",
              "person": ["Read the list, one company on each line.", "Check the trade, the city and the size of each company.",
                         "Cross out old customers and everyone who said stop.", "Save the list with a reason next to each crossed out name."],
              "back": "The result goes back: how many companies are new, and how many were skipped.",
              "example": "A list of four clinics, and only one of them fits.",
              "people": "This workflow sends nothing to anyone, and only prepares the list."}
    w.example = {"case": "sal5_import", "call": 0}
    w.step("READ THE LIST",
           ["We open the file and read one company from each line.",
            "The names on top may differ, because we know the usual ones.",
            "Each company is known by its website, or else by its email address."],
           "Extract From File (CSV, binary field data). The test webhook sends raw.rows instead.",
           "input",
           [["Start", "Look for a file", "File or typed rows?", "Read the file", "Tidy the rows"], [N, N, N, "Skip: rows are given", N]],
           grid=True,
           like="You open the list and copy the names into one neat table.",
           comes_in=["A file with a list of companies."],
           card=["We read {out.rows|count} companies.", "The first one is {out.rows.0.company}, a {out.rows.0.industry} in {out.rows.0.city|title} with {out.rows.0.employees} people."])
    w.step("CHECK EACH COMPANY",
           ["Is there a correct email address that we can write to?",
            "Is it the right trade, in the right city, and the right size?",
            "Is this company already a customer, or already on our list?",
            "Did anyone there ever ask us to stop?"],
           "settings.outbound.icp (industries, cities, min and max employees). Tables sal_leads, sal_prospects, sal_optouts.",
           "logic",
           [["List the leads", "Ask for companies", "List the companies", "Ask who said stop", "List who said stop", "Check each company"]],
           like="You go down the table and cross out the names that do not fit.",
           card=["Companies that fit: {out.import.new_keys|count}. The key is {out.import.new_keys.0}.",
                 "Crossed out: {out.import.skipped|count}. The reasons are \"{out.import.skipped.0.why}\", \"{out.import.skipped.1.why}\" and \"{out.import.skipped.2.why}\"."])
    w.step("SAVE THE LIST",
           ["Each company is saved once, marked as new or as skipped.",
            "A skipped company keeps its reason, so nobody has to check it again.",
            "At the end we write the result and one line in the log book."],
           "Tables sal_prospects and core_run_log (CORE SUB 63, 62).",
           "write",
           [["Save each company", "Build result", "Write run log", "Return"]],
           like="You put the finished table in the folder, with your notes on it.",
           card=["Rows added to the company list: {rows_added|table:sal_prospects|count}.", "The first row is {rows_added.0.row.company}, marked {rows_added.0.row.status}.", "Nothing was sent to anyone."])
    return w


def sub11(base):
    w = WF("SAL5_SUB_11", "SAL5 SUB 11 Daily Outreach", "SUB", SYSTEM,
           "Picks today's prospects within the daily cap (follow-ups first, then new ones), never anyone who opted out, "
           "replied or was rejected, and runs SAL5 SUB 12 for each.", folder=FOLDER, tables=["sal_prospects", "sal_optouts", "core_run_log"])
    start(w)
    code(w, "Ask for companies", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List the companies", "CORE_SUB_63")
    code(w, "Ask who said stop", "return $input.all().map((item) => { const ctx = item.json; ctx._prospects = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'optouts', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List who said stop", "CORE_SUB_63")
    code(w, "Ask who wrote in", "return $input.all().map((item) => { const ctx = item.json; ctx._optouts = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'leads', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List who wrote in", "CORE_SUB_63")
    code(w, "Find who answered", r"""
// SAL-1 saves everyone who writes to us in sal_leads. A message that came after our note, from the same address or the same
// company domain, is an answer: the company is marked replied and gets no second note. A person carries on from there.
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const low = (x) => String(x || '').trim().toLowerCase();
const free = new Set((O.free_mail || []).map(low)); const last = {};
for (const L of (ctx.store_result || {}).rows || []) { const at = Date.parse(L.last_inbound_at || L.last_contact_at || L.first_contact_at || ''); const em = low(L.email); if (!em || isNaN(at)) continue;
  for (const k of [em, em.split('@')[1]]) if (k && !free.has(k)) last[k] = Math.max(last[k] || 0, at); }
ctx.answered = (ctx._prospects || []).filter(p => p.status === 'sent' && p.last_sent_at && Math.max(last[low(p.email)] || 0, last[low(p.record_key)] || 0) > Date.parse(p.last_sent_at)).map(p => p.record_key);
const writes = !ctx.settings.dry_run || ctx.test_mode === true; delete ctx.store_result;  // a dry run outside test mode writes nothing
const list = writes && ctx.answered.length ? ctx.answered.map(k => ({ action: 'update', table: 'prospects', data: { record_key: k, status: 'replied', next_touch_at: '', updated_at: ctx.now } }))
  : [{ action: 'find', table: 'prospects', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Mark who answered", "CORE_SUB_63", each=True)
    code(w, "Pick today's list", TZ_JS + r"""
// The cap counts every message sent today, first notes and follow-ups. Follow-ups that are due go first.
const ctx = Object.assign({}, $('Find who answered').first().json); const O = ctx.settings.outbound || {}; const tz = (ctx.settings.business || {}).timezone;
const P = (ctx._prospects || []).map(p => ctx.answered.includes(p.record_key) ? Object.assign({}, p, { status: 'replied' }) : p); const nowMs = Date.parse(ctx.now); const today = localOf(nowMs, tz).ymd;
const opt = new Set((ctx._optouts || []).flatMap(o => [String(o.email || '').toLowerCase(), String(o.domain || '').toLowerCase(), String(o.record_key || '').toLowerCase()]).filter(Boolean));
const blocked = (p) => opt.has(String(p.email || '').toLowerCase()) || opt.has(String(p.record_key || '').toLowerCase()) || ['opted_out', 'replied', 'bounced', 'rejected', 'skipped', 'no_fact'].includes(p.status);
const sentToday = P.filter(p => p.last_sent_at && localOf(Date.parse(p.last_sent_at), tz).ymd === today).length;
const slots = Math.max(0, Number(O.daily_cap || 0) - sentToday);
const follow = P.filter(p => p.status === 'sent' && Number(p.touches || 0) < Number(O.max_touches || 1) && p.next_touch_at && Date.parse(p.next_touch_at) <= nowMs && !blocked(p))
  .sort((a, b) => String(a.next_touch_at).localeCompare(String(b.next_touch_at)));
const fresh = P.filter(p => p.status === 'new' && !blocked(p)).sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)) || String(a.record_key).localeCompare(String(b.record_key)));
const today_list = follow.concat(fresh).slice(0, slots);
ctx.day = { date: today, cap: Number(O.daily_cap || 0), sent_before: sentToday, picked: today_list.map(p => p.record_key), follow_ups: follow.length, fresh: fresh.length, answered: ctx.answered };
delete ctx._prospects; delete ctx._optouts; delete ctx.store_result; delete ctx.store_request;
if (!today_list.length) return [{ json: Object.assign({}, ctx, { _none: true }) }];
return today_list.map(p => ({ json: Object.assign({}, ctx, { prospect: p }) }));
""")
    if_(w, "Anyone today?", "={{ !$json._none }}")
    run_sub(w, "Write and send each", "SAL5_SUB_12", each=True)
    noop(w, "Skip: nobody today", notes="Lane node: the cap is used, or nobody is due.")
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
    w.chain("Start", "Ask for companies", "List the companies", "Ask who said stop", "List who said stop", "Ask who wrote in", "List who wrote in", "Find who answered", "Mark who answered", "Pick today's list", "Anyone today?")
    w.link("Anyone today?", "Write and send each", 0)
    w.link("Anyone today?", "Skip: nobody today", 1)
    w.link("Write and send each", "Build result")
    w.link("Skip: nobody today", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.here = {"from": "The morning run asks us to write to a few new companies.",
              "job": "We pick a few companies for today and write to each of them.",
              "person": ["Cross out every company that answered us or said stop.", "Pick the second notes that are due, and then some new companies.",
                         "Stop picking when the limit for one day is reached.", "Write a short note to each company on today's list."],
              "back": "The result goes back: who got a note today, and who did not.",
              "example": "One dental clinic in Pune is waiting for its first note.",
              "people": "A person reads and approves each note before it goes out."}
    w.example = {"case": "sal5_day", "call": 0}
    w.step("SEE WHO ANSWERED",
           ["We open the company list, and the list of people who said stop.",
            "Then we look for messages that came in after our note.",
            "A company that wrote back is marked as answered, and gets no second note.",
            "The owner can also mark a company by hand, with the short form."],
           "Tables sal_prospects, sal_optouts, sal_leads (written by SAL-1: email, last_inbound_at). settings.outbound.free_mail.",
           "logic",
           [["Start", "Ask for companies", "List the companies", "Ask who said stop", "List who said stop", "Ask who wrote in", "List who wrote in", "Find who answered", "Mark who answered"]],
           like="You go through the letter box before you write to anyone.",
           comes_in=["The morning run, on {in.now|when}."],
           card=["Companies that answered since our note: {out.answered|count}."])
    w.step("PICK TODAY'S COMPANIES",
           ["We leave out everyone who answered, said stop or was turned down.",
            "Second notes that are due go first, and new companies come after them.",
            "There is a limit for each day, and both kinds of note count."],
           "settings.outbound.daily_cap, max_touches. Statuses left out: opted_out, replied, bounced, rejected, skipped, no_fact.",
           "logic",
           [["Pick today's list"]],
           like="You take the list and mark the few companies you will write to today.",
           card=["Picked for today: {out.day.picked|count}. The first is {out.prospect.company}.", "The limit is {out.day.cap} notes a day, and {out.day.sent_before} went out before this run."])
    w.step("WRITE TO EACH ONE",
           ["Each company gets its own note, and nobody waits for the others.",
            "If nobody is due today, we skip this and write only the result.",
            "At the end we save one line in the log book."],
           "SAL5 SUB 12 once per company. CORE SUB 62 for the run log.",
           "write",
           [["Anyone today?", "Write and send each", "Build result", "Write run log", "Return"], [N, "Skip: nobody today", N, N, N]],
           grid=True,
           like="You sit down and write the notes, starting from the top.",
           card=["Notes written today: {out.result.touches|count}.", "It is for {out.result.touches.0.to}, and it quotes their own website.",
                 "What happened: {out.result.touches.0.status|say:sent=it was sent;dry_run=nothing, since this is a test run;rejected=a person said no;no_fact=their website had no good line;*=no answer yet}."])
    return w


def sub12(base):
    w = WF("SAL5_SUB_12", "SAL5 SUB 12 Write One Message", "SUB", SYSTEM,
           "For one prospect: reads the company's website and takes one specific sentence from it, writes a short note (or "
           "the one follow-up) that quotes it, asks a person to approve (CORE SUB 55), sends only if approved (CORE SUB 56) "
           "and saves the outcome. No fact on the site = no message.", folder=FOLDER, tables=["sal_prospects"])
    start(w)
    code(w, "Choose the page", r"""
// A first note needs the website; a follow-up reuses the fact already found. Test mode reads raw.pages[domain].
return $input.all().map((item) => { const ctx = item.json; const p = ctx.prospect; const follow = p.status === 'sent';
  ctx.is_follow_up = follow; ctx._fetch = !follow && ctx.test_mode !== true && !!p.website;
  ctx.page_html = !follow && ctx.test_mode === true ? String((((ctx.raw || {}).pages) || {})[p.record_key] || '') : ''; return { json: ctx }; });
""")
    if_(w, "Open their website?", "={{ $json._fetch }}")
    w.add("Read the website", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "GET", "url": "={{ $json.prospect.website }}", "options": {"timeout": 15000, "redirect": {"redirect": {"maxRedirects": 5}},
                                                                             "response": {"response": {"responseFormat": "text", "outputPropertyName": "html", "neverError": True}}}},
          notes="One GET of the company's home page. No answer or an error page = no fact.", onError="continueRegularOutput")
    noop(w, "Skip: page is known", notes="Lane node: test mode gives the page; a follow-up needs no page.")
    code(w, "Write the note", FACT_JS + r"""
const base = $('Choose the page').first().json; const got = $input.first().json || {}; const ctx = Object.assign({}, base); const O = ctx.settings.outbound || {}; const p = ctx.prospect;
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
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", apply_answer_js("{ action: 'find', table: 'prospects', where: [{ field: 'record_key', value: ctx.prospect.record_key }] }"))
    look_again(w, "!row ? 'the company is gone from the list' : row.status !== ctx.prospect.status ? 'the company is now ' + String(row.status).replace(/_/g, ' ') : ''")
    run_sub(w, "Send the note", "CORE_SUB_56")
    noop(w, "Skip: no fact", notes="Lane node: no specific sentence on the website, so no message.")
    noop(w, "Skip: go to save", notes="Lane node: carries the no-fact path past the sending steps.")
    code(w, "Note what happened", r"""
// sent: touches + 1, the next follow-up date (or none after the last touch). Rejected or no fact: never picked again.
// A dry run outside test mode sends nothing, so it changes nothing in the list: the company still gets its note once we are live.
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const p = ctx.prospect;
const writes = !ctx.settings.dry_run || ctx.test_mode === true; const st = (ctx.sent || {}).status || '';
const a = ctx.approval || {}; const sent = ctx.has_message && a.decision === 'approved' && (st === 'sent' || (ctx.test_mode === true && st === 'dry_run')); const t = Number(p.touches || 0) + (sent ? 1 : 0);
const status = !writes ? 'dry_run' : ctx.not_needed ? 'not needed: ' + ctx.not_needed : !ctx.has_message ? 'no_fact' : sent ? 'sent' : a.decision === 'timed_out' ? p.status : 'rejected';
ctx.store_request = { action: 'update', table: 'prospects', data: { record_key: p.record_key, status, touches: String(t), fact: ctx.fact || p.fact || '',
  message: sent ? ctx.outbound.text.slice(0, 4000) : (p.message || ''), approved_by: sent ? (a.by || 'approver') : (p.approved_by || ''),
  last_sent_at: sent ? ctx.now : (p.last_sent_at || ''), next_touch_at: sent && t < Number(O.max_touches || 1) ? new Date(Date.parse(ctx.now) + Number(O.follow_up_days || 4) * 864e5).toISOString() : '',
  skip_reason: !ctx.has_message ? 'no specific fact on the website' : (p.skip_reason || ''), updated_at: ctx.now } };
// They answered or said stop while the note waited for a yes: their row says so already, and we leave it as it is.
if (!writes || ctx.not_needed) ctx.store_request = { action: 'find', table: 'prospects', where: [{ field: 'record_key', value: '__none__' }] };
ctx.touch = { key: p.record_key, status, follow_up: !!ctx.is_follow_up, fact: ctx.fact || '', to: sent ? ctx.outbound.to : '', text: sent ? ctx.outbound.text : '' };
return [{ json: ctx }];
""")
    run_sub(w, "Save the company", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });", notes="Ending. ctx.touch.")
    w.chain("Start", "Choose the page", "Open their website?")
    w.link("Open their website?", "Read the website", 0)
    w.link("Open their website?", "Skip: page is known", 1)
    w.link("Read the website", "Write the note")
    w.link("Skip: page is known", "Write the note")
    w.chain("Write the note", "Anything to send?")
    w.link("Anything to send?", "Ask the approver", 0)
    w.link("Anything to send?", "Skip: no fact", 1)
    w.chain("Ask the approver", "Apply the answer", "Read it once more")
    w.chain("Check it still fits", "Send the note", "Note what happened")
    w.link("Skip: no fact", "Skip: go to save")
    w.link("Skip: go to save", "Note what happened")
    w.chain("Note what happened", "Save the company", "Return")
    w.here = {"from": "The daily run hands over one company at a time.",
              "job": "We write one short note that opens with a true line from their own website.",
              "person": ["Open the website of the company and read the first page.", "Find one line that says something special about them.",
                         "Write a short note that starts with that line.", "Send it after a yes, and save what happened."],
              "back": "The result goes back: sent, turned down, or no good line found.",
              "example": "A dental clinic in Pune gets its first note.",
              "people": "A person reads and approves each note before it goes out."}
    w.example = {"case": "sal5_day", "call": 0}
    w.step("READ THEIR WEBSITE, WRITE A NOTE",
           ["We open the first page of the website and look for one special line.",
            "The best line has a number in it, or some news about the company.",
            "The note opens with that line and then says how we can help.",
            "If the website has no such line, we do not write any note."],
           "settings.outbound (boilerplate, reasons, offer, stop_line). HTTP GET of the home page. A second note reuses the saved line.",
           "input",
           [["Start", "Choose the page", "Open their website?", "Read the website", "Write the note"], [N, N, N, "Skip: page is known", N]],
           grid=True,
           like="You read about the company first, so your note is really about them.",
           comes_in=["One company: {in.prospect.company}, in {in.prospect.city|title}."],
           card=["The line we found: \"{out.fact}\"", "The subject line is \"{out.outbound.subject}\"", "The note ends: \"{out.message|line:-1}\""])
    w.step("GET A YES AND SEND IT",
           ["The approver reads the whole note first, and then says yes or no.",
            "After a yes, we look at the list once more.",
            "If they answered or said stop in the meantime, nothing is sent.",
            "Otherwise the note goes to the company by email.",
            "We save the date, and we plan one more note a few days later.",
            "After a no, or without a special line, this company is never picked again.",
            "In a test run nothing is sent, and the list stays as it is."],
           "CORE SUB 55 (settings.approval), CORE SUB 56 (settings.send). Table sal_prospects: status, touches, fact, next_touch_at. follow_up_days, max_touches.",
           "write",
           [["Anything to send?", "Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send the note", "Note what happened", "Save the company", "Return"],
            [N, "Skip: no fact", N, N, N, "Skip: go to save", N, N, N]],
           grid=True,
           like="You show the note to your boss, post it, and mark it in the list.",
           card=["The answer: {out.approval.decision}.", "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}.",
                 "Notes to this company so far: {rows_updated.0.changed.touches}. The next one is due on {rows_updated.0.changed.next_touch_at|day}."])
    return w


def sub13(base):
    w = WF("SAL5_SUB_13", "SAL5 SUB 13 Opt Out", "SUB", SYSTEM,
           "Records a 'stop' for an email (and its company domain unless it is free mail) and marks every matching prospect "
           "opted out, so nobody there is written to again. For an answer that is not a stop, only marks the prospect replied, so "
           "the second note is not sent.", folder=FOLDER, tables=["sal_optouts", "sal_prospects"])
    start(w)
    code(w, "Ask for companies", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'prospects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List the companies", "CORE_SUB_63")
    code(w, "List what to save", r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.outbound || {}; const r = ctx.raw || {};
const email = String(r.email || r.Email || '').trim().toLowerCase(); const d = email.includes('@') ? email.split('@')[1] : String(r.domain || '').toLowerCase();
const domain = (O.free_mail || []).includes(d) ? '' : d;
// "They answered" only cancels the second note. Anything else, also an empty choice, is a stop: the safe side.
const answered = /answer|repl(y|ied)/i.test(String(r.kind || r['What did they say?'] || ''));
const hits = (((ctx.store_result || {}).rows) || []).filter(p => (email && String(p.email || '').toLowerCase() === email) || (domain && p.record_key === domain));
const writes = (!answered && (email || domain) ? [{ action: 'insert', table: 'optouts', data: { record_key: email || domain, email, domain, reason: String(r.reason || 'replied stop'), at: ctx.now } }] : [])
  .concat(hits.map(p => ({ action: 'update', table: 'prospects', data: { record_key: p.record_key, status: answered ? 'replied' : 'opted_out', next_touch_at: '', updated_at: ctx.now } })));
ctx.result = { status: !(email || domain) ? 'no email given' : answered ? 'answered' : 'opted out', email, domain, prospects: hits.map(p => p.record_key) };
delete ctx.store_result;
const list = writes.length ? writes : [{ action: 'find', table: 'optouts', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map(s => ({ json: Object.assign({}, ctx, { store_request: s }) }));
""")
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('List what to save').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for companies", "List the companies", "List what to save", "Save the changes", "Return")
    w.here = {"from": "Someone answers a note, for example with the word stop.",
              "job": "We write down a stop or an answer, so they get no more notes.",
              "person": ["Write the email address on the list of people who said stop.", "Add the whole company too, if the address belongs to a company.",
                         "Mark the company in the list, so nobody picks it again."],
              "back": "The result goes back: who said stop, and which companies were marked.",
              "example": "The dental clinic in Pune asks us to stop.",
              "people": "A stop is final, and a later list cannot undo it."}
    w.example = {"case": "sal5_stop", "call": 0}
    w.step("WRITE DOWN THE STOP",
           ["We save the email address on the list of people who said stop.",
            "If it is a company address, the whole company is on that list too.",
            "A free address, such as Gmail, stands for one person only.",
            "Each matching company is marked, and its next note is cancelled.",
            "If they only answered, we mark that, and a person writes back."],
           "Tables sal_optouts, sal_prospects (CORE SUB 63). settings.outbound.free_mail.",
           "write",
           [["Start", "Ask for companies", "List the companies", "List what to save", "Save the changes", "Return"]],
           like="You cross out the name with a thick pen and write stop next to it.",
           comes_in=["A stop from {in.raw.Email}."],
           card=["On the stop list now: {rows_added.0.row.email}, and the whole company {rows_added.0.row.domain}.",
                 "Companies marked in our list: {out.result.prospects|count}. The mark says {rows_updated.0.changed.status|words}."])
    return w


def build_sal5(base):
    s = settings_for(base, SYSTEM, TABLES, {}, outbound=OUTBOUND)
    s["business"] = dict(base["business"], name="Miraya AutoFlow", industry="Automation for clinics", signature="Satvik Jain, Miraya AutoFlow")
    form = {"make": lambda w: form_trigger(w, "List upload form", "sal5-list", "Upload a prospect list", "A CSV with company, website, email, first name, city, industry and staff.",
                                           [{"fieldLabel": "List", "fieldType": "file", "requiredField": True, "acceptFileTypes": ".csv"}]),
            "channel": "form", "what": "The owner uploads a CSV list", "needs": "Nothing"}
    daily = {"make": lambda w: schedule(w, "Weekdays 10:05", "5 10 * * 1-5", notes="10:05 on working days, in the business time zone."),
             "channel": "schedule", "what": "Working days at 10:05", "needs": "Email sending set up in CORE SUB 56"}
    stop_form = {"make": lambda w: form_trigger(w, "Opt-out form", "sal5-optout", "Record an answer", "Someone answered one of our notes. Enter their email, and what they said.",
                                                [{"fieldLabel": "Email", "requiredField": True},
                                                 {"fieldLabel": "What did they say?", "fieldType": "dropdown", "requiredField": True,
                                                  "fieldOptions": {"values": [{"option": "Stop, do not write again"}, {"option": "They answered, a person writes back"}]}},
                                                 {"fieldLabel": "Reason"}]),
                 "channel": "form", "what": "Someone replied to a note (stop, or an answer)", "needs": "Nothing"}
    m1 = main("SAL5_MAIN_01", "SAL5 MAIN 01 Upload List", SYSTEM,
              "Imports a CSV list of companies: keeps those that fit the filters and have an email, drops anyone already on "
              "the list, already a lead or opted out, and saves every row with the reason. Sends nothing.",
              FOLDER, s, "SAL5_SUB_10", [form], "sal5-main01-test", "Body: {rows: [{company, website, email, first_name, city, industry, employees}], source, now}.",
              reader={
                  "story": {"job": "The owner uploads a list of companies, and we keep the ones that fit.",
                            "person": ["Take the file with the list of companies.", "Read the house rules, and stop if the owner said stop.",
                                       "Pass the file to the list desk, which checks each company.", "The desk saves the good ones, and a reason for the others."],
                            "example": "A list of four clinics, and only one of them fits.",
                            "people": "This workflow sends nothing to anyone, and only prepares the list."},
                  "case": "sal5_import", "title": "TAKE THE FILE", "desk": "Run the list desk",
                  "like": "You take a printed list of companies from the owner.",
                  "what": ["The owner uploads one file in a short form.", "Each line has the company, its website, an email address and the city.",
                           "The trade and the number of people are on the line too."],
                  "needs": "Form Trigger, path sal5-list, one CSV file.",
                  "comes_in": ["The file {in.List.filename}, sent in the form."],
                  "card": ["The file goes on as it came: {out.List.filename}."],
                  "hand": {"title": "HAND OVER TO THE LIST DESK", "like": "You pass the list to the person who checks it.",
                           "what": ["We start a note that carries the file and all the settings.", "The list desk checks every company and saves the answer.",
                                    "The result returns to this workflow after the desk has finished."],
                           "card": ["Companies on the list: {out.result.rows}. Companies that fit: {out.result.new_keys|count}.", "Skipped, with a reason: {out.result.skipped|count}."]}})
    m2 = main("SAL5_MAIN_02", "SAL5 MAIN 02 Daily Outreach", SYSTEM,
              "On working days writes to a few prospects within the daily cap: each note quotes a sentence from the company's "
              "own website, a person approves every message before it is sent, one follow-up, and opt-outs are honoured.",
              FOLDER, s, "SAL5_SUB_11", [daily], "sal5-main02-test", "Body: {pages: {domain: html}, now}.",
              reader={
                  "story": {"job": "Each working morning we write to a few new companies that may need our help.",
                            "person": ["Start each working morning, at the same time.", "Read the house rules, and stop if the owner said stop.",
                                       "Ask the writing desk to pick a few companies for today.", "The desk writes each note and sends it after a yes."],
                            "example": "One dental clinic in Pune is waiting for its first note.",
                            "people": "A person reads and approves each note before it goes out."},
                  "case": "sal5_day", "title": "START EACH MORNING", "desk": "Run the writing desk",
                  "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Friday.", "It goes by the clock of the business, not of the server."],
                  "needs": "Schedule Trigger, cron 5 10 * * 1-5. Email sending must be set up in CORE SUB 56.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."],
                  "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE WRITING DESK", "like": "You ask the person who writes to new companies to begin.",
                           "what": ["We start a note that carries the time and all the settings.", "The writing desk picks the companies and writes the notes.",
                                    "The result returns to this workflow after the desk has finished."],
                           "card": ["Companies picked today: {out.result.day.picked|count}. Notes written: {out.result.touches|count}.", "The limit for one day is {out.result.day.cap} notes."]}})
    m3 = main("SAL5_MAIN_03", "SAL5 MAIN 03 Opt Out", SYSTEM,
              "Records a 'stop' and marks every prospect with that email or company domain opted out for good; or records an answer, so the "
              "second note is not sent.",
              FOLDER, s, "SAL5_SUB_13", [stop_form], "sal5-main03-test", "Body: {email, kind (stop or answered), reason, now}.",
              reader={
                  "story": {"job": "When someone answers a note or says stop, the company gets no more notes.",
                            "person": ["Take the email address of the person who said stop.", "Read the house rules, and stop if the owner said stop.",
                                       "Ask the stop desk to write it down.", "The desk marks the person, and also the whole company."],
                            "example": "The dental clinic in Pune asks us to stop.",
                            "people": "A stop is final, and a later list cannot undo it."},
                  "case": "sal5_stop", "title": "TAKE THE STOP", "desk": "Run the stop desk",
                  "like": "You take a call from someone who does not want more notes.",
                  "what": ["Someone in the team fills in a short form.", "It asks for the email address, and if they said stop or only answered."],
                  "needs": "Form Trigger, path sal5-optout.",
                  "comes_in": ["A form with the address {in.Email}."],
                  "card": ["The form goes on as it came, for {out.Email}."],
                  "hand": {"title": "HAND OVER TO THE STOP DESK", "like": "You pass the message to the person who keeps the list.",
                           "what": ["We start a note that carries the address and all the settings.", "The stop desk writes it down and marks the company.",
                                    "The result returns to this workflow after the desk has finished."],
                           "card": ["The desk's result: {out.result.status}, for {out.result.email}.", "Companies marked in our list: {out.result.prospects|count}."]}})
    return [sub10(base), sub12(base), sub11(base), sub13(base), m1, m2, m3]
