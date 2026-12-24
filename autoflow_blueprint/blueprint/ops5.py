"""
ops5.py - OPS-5 Hiring shortlist (TUC sheet v1, wave 3).

Expert method: a recruiter splits the job into must-haves and nice-to-haves before reading any CV. Must-haves are
checked first (location, notice period, years in the role, a required certificate); then nice-to-haves are scored, each
with the line in the CV that proves it. Name, photo, gender, age and college carry no weight. Each candidate gets a
one-line reason, the hiring manager gets five to ten, and every applicant hears back.
The workflow reads, checks must-haves and ranks with evidence. Identity lines are removed before scoring. Nice-to-haves
are found by the rubric's words first; the model (CORE SUB 50) is asked only about points the words did not find, and
must quote the CV: a point without a quote that is really in the CV is dropped. A person makes the shortlist and every
decision; every message to a candidate is approved (CORE SUB 55). Personal data is erased after the retention period,
only after a person says yes.
  OPS5 MAIN 01 Application   application form (CV and consent) or the test webhook -> OPS5 SUB 10
  OPS5 MAIN 02 Shortlist     the hiring manager asks for a role's ranked list -> OPS5 SUB 11
  OPS5 MAIN 03 Decision      the manager names the shortlist -> OPS5 SUB 12, which runs OPS5 SUB 14 once per candidate
                             (invite or regret, each approved)
  OPS5 MAIN 04 Retention     nightly: candidates past the retention date -> a person approves erasing them -> OPS5 SUB 13
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger
from sysbase import settings_for, main

SYSTEM = "OPS-5"
FOLDER = "Blueprint / OPS-5 Hiring Shortlist"
TABLES = {"candidates": "ops_candidates"}
N = None

HIRING = {
    "retention_days": 180, "shortlist_size": 6, "hiring_manager": "Satvik",
    "roles": {
        "Accountant": {
            "must": [{"key": "location", "label": "Lives in or near Pune", "type": "location", "values": ["pune", "pimpri", "chinchwad", "hinjewadi", "wakad", "kothrud", "hadapsar"]},
                     {"key": "notice", "label": "Notice period 30 days or less", "type": "notice_max_days", "value": 30},
                     {"key": "years", "label": "2 or more years in accounts", "type": "years_min", "value": 2},
                     {"key": "tally", "label": "Knows Tally", "type": "certificate", "words": ["tally"]}],
            "nice": [{"key": "gst", "label": "Files GST returns", "weight": 3, "words": ["gstr", "gst return", "gst filing", "filed gst"]},
                     {"key": "tds", "label": "Handles TDS", "weight": 2, "words": ["tds"]},
                     {"key": "recon", "label": "Bank reconciliation", "weight": 2, "words": ["bank reconciliation", "reconciled bank", "brs"]},
                     {"key": "excel", "label": "Advanced Excel", "weight": 1, "words": ["vlookup", "pivot", "advanced excel", "xlookup"]},
                     {"key": "audit", "label": "Supported an audit", "weight": 2, "words": ["audit"]},
                     {"key": "payroll", "label": "Runs payroll", "weight": 1, "words": ["payroll", "pf and esi", "salary processing"]}]},
        "Digital marketing executive": {
            "must": [{"key": "location", "label": "Lives in or near Pune", "type": "location", "values": ["pune", "pimpri", "chinchwad", "hinjewadi", "wakad", "kothrud", "baner"]},
                     {"key": "notice", "label": "Notice period 60 days or less", "type": "notice_max_days", "value": 60},
                     {"key": "years", "label": "1 or more years in marketing", "type": "years_min", "value": 1},
                     {"key": "gads", "label": "Google Ads certificate", "type": "certificate", "words": ["google ads certified", "google ads certification", "google ads certificate"]}],
            "nice": [{"key": "meta", "label": "Runs Meta ads", "weight": 3, "words": ["meta ads", "facebook ads", "instagram ads"]},
                     {"key": "seo", "label": "SEO results", "weight": 2, "words": ["seo"]},
                     {"key": "ga4", "label": "Uses GA4 analytics", "weight": 2, "words": ["ga4", "google analytics"]},
                     {"key": "content", "label": "Writes content", "weight": 1, "words": ["content calendar", "copywriting", "blog posts", "wrote content"]},
                     {"key": "budget", "label": "Managed an ad budget", "weight": 2, "words": ["budget of", "ad spend", "managed spend", "monthly budget"]},
                     {"key": "roas", "label": "Improved ROAS or CPL", "weight": 2, "words": ["roas", "cost per lead", "cpl"]}]},
    },
    "_doc": "Per role: must-haves (location, notice_max_days, years_min, certificate) and nice-to-haves (weight and the "
            "words that prove them). retention_days: after this, personal data is erased once a person says yes.",
}

TEMPLATES = {
    "ops5_received": "Hi {name},\n\nThank you for applying for {role}. We have your application and will get back to you within two weeks, whatever the decision.\n\n{signature}",
    "ops5_received_subject": "Your application for {role}",
    "ops5_invite": "Hi {name},\n\nThank you for applying for {role}. We would like to meet you. Please reply with two times that suit you next week.\n\n{signature}",
    "ops5_invite_subject": "Next step for {role}",
    "ops5_regret": "Hi {name},\n\nThank you for applying for {role}. We have decided to go ahead with other candidates this time. We wish you the best.\n\n{signature}",
    "ops5_regret_subject": "Your application for {role}",
}

SCREEN_JS = r"""
// Identity out, must-haves by rules, nice-to-haves by the rubric's words with the line that proves each one.
const lines = (t) => String(t || '').split(/\r?\n|(?<=[.;])\s+(?=[A-Z])/).map(l => l.trim()).filter(Boolean);
const redact = (text, name) => { const out = [], removed = [];
  for (const l of String(text || '').split(/\r?\n/)) { const low = l.toLowerCase();
    if (/\b(gender|sex|date of birth|dob|age|marital status|nationality|religion|photo)\b\s*[:\-]/i.test(l) || /\b(university|college|institute|school)\b/i.test(l)) { removed.push(l.trim()); continue; }
    let x = l.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[email]').replace(/(\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b/g, '[phone]');
    for (const part of String(name || '').split(/\s+/).filter(p => p.length > 2)) x = x.replace(new RegExp('\\b' + part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'gi'), '[name]');
    out.push(x); }
  return { text: out.join('\n'), removed }; };
const W2N = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10 };
const noticeDays = (t) => { const low = t.toLowerCase(); const m = low.match(/notice(?: period)?\s*(?:of|is|:|-)?\s*(immediate(?:ly)?|serving[^\n.]*|\d+|one|two|three|four|six)\s*(days?|weeks?|months?)?/);
  if (!m) return null; if (/^immediate/.test(m[1])) return 0; if (/^serving/.test(m[1])) { const d = m[1].match(/(\d+)\s*days?/); return d ? Number(d[1]) : null; }
  const n = Number(m[1]) || W2N[m[1]] || 0; const u = m[2] || 'days'; return /month/.test(u) ? n * 30 : /week/.test(u) ? n * 7 : n; };
// A CV can name several numbers of years, one per kind of work. The one in our field counts (the last word of the label, such as
// accounts). When none names our field and they do not all point the same way, a person looks: { years, sure }.
const yearsIn = (t, nowYear, label, need) => { const low = t.toLowerCase(); const stem = (String(label || '').toLowerCase().match(/[a-z]+$/) || [''])[0].slice(0, 6);
  const all = [...low.matchAll(/(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp|in)([^\d\n.;,]{0,60})/g)].map(m => ({ n: Number(m[1]), ours: !!stem && m[2].includes(stem) }));
  if (!all.length) { const y = yearsOf(t, nowYear); return { years: y, sure: y != null }; }
  const ours = all.filter(x => x.ours); if (ours.length) return { years: Math.max(...ours.map(x => x.n)), sure: true };
  const sum = all.reduce((a, x) => a + x.n, 0); const max = Math.max(...all.map(x => x.n)), min = Math.min(...all.map(x => x.n));
  return { years: all.length === 1 ? all[0].n : max, sure: all.length === 1 || min >= need || sum < need }; };
const yearsOf = (t, nowYear) => { const low = t.toLowerCase();
  let total = 0; for (const r of low.matchAll(/\b(20\d{2}|19\d{2})\s*(?:-|to|–)\s*(20\d{2}|present|current|now|date)\b/g)) total += (/\d/.test(r[2]) ? Number(r[2]) : nowYear) - Number(r[1]);
  return total || null; };
const quoteFor = (text, words) => { for (const l of lines(text)) { const low = l.toLowerCase(); if (words.some(w => low.includes(w))) return l.slice(0, 240); } return ''; };
const screen = (cvText, name, role, nowYear) => {
  const red = redact(cvText, name); const t = red.text; const low = t.toLowerCase(); const must = [];
  for (const m of role.must) { let status = 'unknown', evidence = '';
    if (m.type === 'location') { const l = lines(t).find(x => /\b(location|address|based in|lives in|city)\b/i.test(x)) || '';
      if (l) { status = m.values.some(v => l.toLowerCase().includes(v)) ? 'pass' : 'fail'; evidence = l; } }
    else if (m.type === 'notice_max_days') { const d = noticeDays(t); if (d != null) { status = d <= m.value ? 'pass' : 'fail'; evidence = (lines(t).find(x => /notice/i.test(x)) || '').slice(0, 200); } }
    else if (m.type === 'years_min') { const y = yearsIn(t, nowYear, m.label, m.value); if (y.years != null) { status = !y.sure ? 'unknown' : y.years >= m.value ? 'pass' : 'fail'; evidence = `${y.years} years`; } }
    else if (m.type === 'certificate') { const q = quoteFor(t, m.words); status = q ? 'pass' : 'fail'; evidence = q; }
    must.push({ key: m.key, label: m.label, status, evidence }); }
  const nice = role.nice.map(n => ({ key: n.key, label: n.label, weight: n.weight, quote: quoteFor(t, n.words), by: 'words' }));
  return { text: t, removed: red.removed, must, nice };
};
const inCv = (quote, text) => { const norm = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9%]+/g, ' ').trim(); const q = norm(quote); return q.length >= 12 && norm(text).includes(q); };
"""


def sub10(base):
    w = WF("OPS5_SUB_10", "OPS5 SUB 10 Screen Candidate", "SUB", SYSTEM,
           "Reads one application: takes out name, contact, gender, age and college lines, checks the must-haves by rules "
           "(unknown goes to a person, never a knock-out), finds nice-to-haves by the rubric's words, asks the model only "
           "about the rest and keeps only points with a quote that is really in the CV, saves the candidate with a delete "
           "date, and sends the 'we received it' message after approval.", folder=FOLDER, tables=["ops_candidates", "core_run_log"])
    start(w)
    code(w, "Look for a file", r"""
// The form gives the CV as a file; only its text is used and kept (the file itself is not stored).
return $input.all().map((item) => { const ctx = item.json; const b = item.binary || {}; const k = Object.keys(b)[0]; ctx.has_cv_file = !!k;
  return { json: ctx, binary: k ? { data: b[k] } : undefined }; });
""")
    if_(w, "Is there a file?", "={{ $json.has_cv_file }}")
    w.add("Get the words", "n8n-nodes-base.extractFromFile", 1, {"operation": "pdf", "binaryPropertyName": "data", "options": {}},
          notes="PDF text. A scan gives no text: the application stops as 'no readable CV text' and the team is told.", onError="continueRegularOutput")
    code(w, "Keep the words", r"""
const base = $('Look for a file').first().json; const t = $input.first().json || {};
const ctx = Object.assign({}, base); ctx.raw = Object.assign({}, ctx.raw || {}, { cv_text: typeof t.text === 'string' ? t.text : '' }); return [{ json: ctx }];
""")
    noop(w, "Skip: no file", notes="Lane node: test mode or another tool sends cv_text.")
    code(w, "Check the must-haves", SCREEN_JS + r"""
// raw = { name, email, phone, role, consent, cv_text } (test) or the form's fields with the CV text from MAIN.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const H = ctx.settings.hiring || {};
  const a = { name: String(r.name || r.Name || ''), email: String(r.email || r.Email || '').toLowerCase().trim(), phone: String(r.phone || r.Phone || ''),
    role: String(r.role || r.Role || '').trim(), consent: /^(y|yes|true|1|on|i agree)/i.test(String(r.consent ?? r.Consent ?? '')), cv: String(r.cv_text || r.text || '') };
  // The role may be typed in small letters or with a word more ("Senior accountant"): it counts when it points to one role only.
  const words = (x) => String(x || '').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean); const typed = words(a.role); const names = Object.keys(H.roles || {});
  const has = (big, small) => small.length > 0 && small.every(x => big.includes(x));
  const near = names.filter(n => words(n).join(' ') === typed.join(' ')); const wide = near.length ? near : names.filter(n => has(typed, words(n)) || has(words(n), typed));
  if (!(H.roles || {})[a.role] && wide.length === 1) a.role = wide[0];
  const role = (H.roles || {})[a.role];
  ctx.app = a; ctx.stop = !a.consent ? 'no consent' : !role ? 'unknown role' : a.cv.replace(/\s+/g, '').length < 80 ? 'no readable CV text' : '';
  if (!ctx.stop) { ctx.scr = screen(a.cv, a.name, role, Number(String(ctx.now).slice(0, 4)));
    const open = ctx.scr.nice.filter(n => !n.quote);
    ctx.need_model = open.length > 0;
    // Measured 11 Dec: asking for line numbers instead found more points but more wrong ones (0 of 2 roles vs 1 of 2), so the model copies sentences and an unproven one is dropped.
    if (ctx.need_model) ctx.llm_request = { json: true, max_tokens: 500, temperature: 0,
      system: 'You check a CV against a list of points. You only copy sentences that are in the CV, word for word. You never guess.',
      user: `Points:\n${open.map(n => `- ${n.key}: ${n.label}`).join('\n')}\n\nCV:\n'''${ctx.scr.text.slice(0, 5000)}'''\n\n` +
        `For each point the CV clearly shows, copy the one sentence from the CV that proves it. Leave out points the CV does not show.\nReturn JSON {"points": [{"key": "...", "quote": "exact sentence"}]}` }; }
  // The row's code says nothing about the person: it stays in the list and in the log book after the data is cleaned out.
  const LET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; ctx.record_id = 'CAND-' + Array.from({ length: 7 }, () => LET[Math.floor(Math.random() * LET.length)]).join('');
  return { json: ctx }; });
""")
    if_(w, "Can we use it?", "={{ !$json.stop }}")
    if_(w, "Is anything still open?", "={{ $json.need_model }}")
    noop(w, "Skip: no AI needed", notes="Lane node: the rubric's words found every nice-to-have, or none are left to ask about.")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    code(w, "Score the points", SCREEN_JS + r"""
// A model point counts only with a quote that is really in the (redacted) CV. Must-haves: fail = knocked out; unknown = a person checks.
return $input.all().map((item) => { const ctx = item.json; const H = ctx.settings.hiring || {}; const s = ctx.scr;
  const got = ((((ctx.llm || {}).data) || {}).points) || []; let dropped = 0;
  const nq = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9%]+/g, ' ').trim();
  const used = s.nice.filter(n => n.quote).map(n => nq(n.quote));
  for (const p of got) { const n = s.nice.find(x => x.key === p.key && !x.quote); if (!n) continue;
    // The quote must really be in the CV and must not be (part of) a line that already proves another point.
    const q = nq(p.quote); const twice = used.some(u => u.includes(q) || q.includes(u));
    if (inCv(p.quote, s.text) && !twice) { n.quote = String(p.quote).slice(0, 240); n.by = 'model'; used.push(q); } else dropped++; }
  const score = s.nice.filter(n => n.quote).reduce((a, n) => a + Number(n.weight || 1), 0);
  const knock = s.must.filter(m => m.status === 'fail').map(m => m.label); const unknown = s.must.filter(m => m.status === 'unknown').map(m => m.label);
  const reason = knock.length ? 'not a fit: ' + knock.join('; ') : `${score} points: ` + (s.nice.filter(n => n.quote).map(n => n.label).join(', ') || 'no nice-to-haves shown') + (unknown.length ? ` (check: ${unknown.join('; ')})` : '');
  const a = ctx.app; const del = new Date(Date.parse(ctx.now) + Number(H.retention_days || 180) * 864e5).toISOString().slice(0, 10);
  ctx.cand = { record_key: ctx.record_id, role: a.role, name: a.name, email: a.email, phone: a.phone, consent_at: ctx.now,
    fields: JSON.stringify(s.must), knockouts: knock.join('; '), unknown: unknown.join('; '), score: String(score), reason, model_dropped: String(dropped),
    evidence: JSON.stringify(s.nice.filter(n => n.quote).map(n => ({ key: n.key, label: n.label, quote: n.quote, by: n.by }))), cv_text: s.text.slice(0, 8000),
    status: knock.length ? 'not_a_fit' : unknown.length ? 'to_check' : 'ranked', delete_after: del, created_at: ctx.now };
  ctx.draft_request = { template_key: 'ops5_received', to_name: a.name, fields: { role: a.role } };
  delete ctx.llm; delete ctx.llm_request; return { json: ctx }; });
""")
    code(w, "List what to save", r"""
// The person is saved before anybody is asked about the thank-you note: that answer can take hours, and nobody may get lost on the way.
return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'insert', table: 'candidates', data: Object.assign({}, ctx.cand, { ack_status: 'waiting' }) };
  ctx.result = { status: ctx.cand.status, candidate: ctx.cand.record_key, role: ctx.cand.role, score: Number(ctx.cand.score), must: JSON.parse(ctx.cand.fields), evidence: JSON.parse(ctx.cand.evidence),
    reason: ctx.cand.reason, removed_lines: ctx.scr.removed.length, model_dropped: Number(ctx.cand.model_dropped) };
  return { json: ctx }; });
""")
    run_sub(w, "Save the candidate", "CORE_SUB_63")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the message", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.draft.needs_approval = true; ctx.draft.risk_flags = ['message to a candidate'];
  ctx.outbound = { channel: 'email', to: ctx.app.email, subject: ctx.draft.subject, text: ctx.draft.text }; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved'; } else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send the message", "CORE_SUB_56")
    code(w, "Note what happened", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'update', table: 'candidates', data: { record_key: ctx.cand.record_key, ack_status: (ctx.sent || {}).status || '' } }; delete ctx.store_result; return { json: ctx }; });")
    run_sub(w, "Save the note", "CORE_SUB_63")
    code(w, "Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.path = 'screen:' + ctx.result.status; delete ctx.scr; delete ctx.cand; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    code(w, "Note the reason", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'refused', why: ctx.stop }; "
         "const a = ctx.app || {}; const tip = ctx.stop === 'unknown role' ? `They typed the role \"${a.role}\". Ask which job they mean.` : 'The CV has no words we can read (a scan or a photo). Ask for a PDF with text.'; "
         "ctx.alert = ctx.stop === 'no consent' ? { skip: true } : { kind: 'info', title: 'An application needs a person', text: `${a.name || 'Someone'} (${a.email || a.phone || 'no contact'}) applied for ${a.role || 'a job'}. ${tip} Nothing was saved.` }; return { json: ctx }; });")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Return (stop)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending: no consent, unknown role or no CV text. Nothing saved.")
    w.chain("Start", "Look for a file", "Is there a file?")
    w.link("Is there a file?", "Get the words", 0)
    w.link("Is there a file?", "Skip: no file", 1)
    w.chain("Get the words", "Keep the words", "Check the must-haves")
    w.link("Skip: no file", "Check the must-haves")
    w.chain("Check the must-haves", "Can we use it?")
    w.link("Can we use it?", "Is anything still open?", 0)
    w.link("Can we use it?", "Note the reason", 1)
    w.chain("Note the reason", "Tell the team", "Return (stop)")
    w.link("Is anything still open?", "Ask the AI", 0)
    w.link("Is anything still open?", "Skip: no AI needed", 1)
    w.link("Ask the AI", "Score the points")
    w.link("Skip: no AI needed", "Score the points")
    w.chain("Score the points", "List what to save", "Save the candidate", "Write the message", "Prepare the message", "Ask the approver", "Apply the answer", "Send the message", "Note what happened", "Save the note", "Build result", "Write run log", "Return")
    w.here = {"from": "Someone applies for a job, and we get the CV.", "job": "We read one CV, and note what it shows, with proof.",
              "person": ["Read the CV, and check the things that we must have.", "Give points for the things that are nice to have.", "Save the result, and thank the person."],
              "back": "The result goes back: the points, the proof and the reason.", "example": "Aditi Jadhav applies for a job as an accountant.",
              "people": "A person approves the message, and a person picks who we meet. This workflow never picks anyone."}
    w.example = {"case": "ops5_apply", "call": 0}
    N = None
    w.step("CHECK THE MUST-HAVES",
           ["We take the words out of the CV, and do not keep the file.", "Name, age, gender and college are taken out, so they do not count.", "Then we check the things that we must have, such as the city.", "If the CV does not say, a person checks it.", "With no consent, no words or no such job, the bottom row ends the run.", "Then the team hears about it, so nobody is lost."],
           "settings.hiring.roles.must (location, notice_max_days, years_min, certificate). PDF words only; onError continues.", "input",
           [["Start", "Look for a file", "Is there a file?", "Get the words", "Keep the words", N, "Check the must-haves", "Can we use it?", N, N, N], [N, N, N, "Skip: no file", N, N, N, N, "Note the reason", "Tell the team", "Return (stop)"]], grid=True,
           like="You read the CV with a list next to you.", comes_in=["A CV for the job: {in.raw.Role}."],
           card=["The first must-have: {out.scr.must.0.label}. Is it there? {out.scr.must.0.status|say:pass=Yes;fail=No;unknown=The CV does not say}.", "Lines taken out, such as age: {out.scr.removed|count}."])
    w.step("SCORE THE REST",
           ["We look for the nice things to have, and each has its points.", "Fixed words find most of them.", "For the rest, the AI looks for a line in the CV that proves it.", "If the line is not really in the CV, it does not count."],
           "settings.hiring.roles.nice (weight, words). CORE SUB 50 (JSON answer with quotes, checked against the CV).", "model",
           [["Is anything still open?", "Ask the AI", "Score the points"], [N, "Skip: no AI needed", N]], grid=True,
           like="You put a small mark next to each good point.", card=["Points: {out.cand.score}. Lines of proof that did not count: {out.cand.model_dropped}.", "Why: \"{out.cand.reason}\""])
    w.step("SAVE IT AND THANK THEM",
           ["We save the points, the proof and the day to delete it all.", "Then the person gets a short thank-you note.", "Someone in the team reads that note first."],
           "settings.templates.ops5_received (CORE SUB 54), CORE SUB 55, CORE SUB 56, CORE SUB 62. Table ops_candidates: delete_after.", "write",
           [["List what to save", "Save the candidate", "Write the message", "Prepare the message", "Ask the approver", "Apply the answer", "Send the message", "Note what happened", "Save the note", "Build result", "Write run log", "Return"]],
           like="You file the CV, and write a short thank-you card.", card=["Saved, with {out.result.score} points. We must delete it after {rows_added.0.row.delete_after|day}."])
    return w


def sub11(base):
    w = WF("OPS5_SUB_11", "OPS5 SUB 11 Ranked List", "SUB", SYSTEM,
           "Sends the hiring manager one role's ranked list: candidates who meet every must-have, by score, each with the "
           "quotes that earned the points; then those to check by hand; then how many were not a fit. The manager decides.",
           folder=FOLDER, tables=["ops_candidates"])
    start(w)
    code(w, "Ask for candidates", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; ctx.role = String(r.role || r.Role || '').trim();
  ctx.store_request = { action: 'list', table: 'candidates', where: [{ field: 'role', value: ctx.role || '__none__' }], limit: 10000 }; return { json: ctx }; });
""")
    run_sub(w, "List candidates", "CORE_SUB_63")
    code(w, "Rank the candidates", r"""
return $input.all().map((item) => { const ctx = item.json; const H = ctx.settings.hiring || {}; const rows = (ctx.store_result || {}).rows || [];
  const ranked = rows.filter(r => r.status === 'ranked').sort((a, b) => Number(b.score) - Number(a.score) || String(a.created_at).localeCompare(String(b.created_at)));
  const top = ranked.slice(0, Number(H.shortlist_size || 6)); const check = rows.filter(r => r.status === 'to_check'); const nofit = rows.filter(r => r.status === 'not_a_fit');
  const ev = (r) => { let e = []; try { e = JSON.parse(r.evidence || '[]'); } catch (x) { e = []; } return e.map(p => `   ${p.label}: "${p.quote}"`).join('\n'); };
  ctx.alert = { kind: 'info', title: `${ctx.role}: ${top.length} to look at, ${check.length} to check, ${nofit.length} not a fit`,
    text: top.map((r, i) => `${i + 1}. ${r.record_key} - ${r.reason}\n${ev(r)}`).join('\n') + (check.length ? '\n\nTo check by hand:\n' + check.map(r => `- ${r.record_key}: ${r.reason}`).join('\n') : '') + '\n\nUse the Decision form to name the shortlist.' };
  ctx.result = { status: 'listed', role: ctx.role, shortlist: top.map(r => r.record_key), scores: top.map(r => Number(r.score)), to_check: check.map(r => r.record_key), not_a_fit: nofit.length };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Tell the manager", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json, { alert: undefined }) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for candidates", "List candidates", "Rank the candidates", "Tell the manager", "Return")
    w.here = {"from": "The boss asks for the list for one job.", "job": "We put the people in order, with the proof for each.", "person": ["Take all the people for this job.", "Put the ones with the most points on top.", "Send the list to the boss."],
              "back": "The result goes back: who is on the list.", "example": "Two people applied for the job as an accountant.", "people": "The boss reads the list and picks who we meet."}
    w.example = {"case": "ops5_list", "call": 0}
    w.step("RANK THE CANDIDATES", ["People who miss a must-have are not on the list.", "The others stand in order of their points.", "Next to each point is the line from the CV that proves it.", "If a must-have is not clear, the boss checks it by hand."],
           "settings.hiring.shortlist_size. Table ops_candidates. CORE SUB 61 (message to the manager).", "logic", [["Start", "Ask for candidates", "List candidates", "Rank the candidates", "Tell the manager", "Return"]],
           like="You lay the CVs on the table, the best one first.", comes_in=["The boss asks for the job: {in.raw.Role}."], card=["On the list: {out.result.shortlist|count}. To check by hand: {out.result.to_check|count}. Not a fit: {out.result.not_a_fit}.", "Points of the first one: {out.result.scores.0}."])
    return w


def sub14(base):
    w = WF("OPS5_SUB_14", "OPS5 SUB 14 Answer One Candidate", "SUB", SYSTEM,
           "Writes one candidate the invitation or the regret, asks a person to approve it (CORE SUB 55), sends it and saves the "
           "decision. The decision is saved only when the message went out, so a candidate without an answer is asked about again.",
           folder=FOLDER, tables=["ops_candidates"])
    start(w)
    code(w, "Choose the letter", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx._cand;
  ctx.draft_request = { template_key: c.decision === 'invited' ? 'ops5_invite' : 'ops5_regret', to_name: c.name, fields: { role: ctx.role } }; return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the message", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.draft.needs_approval = true; ctx.draft.risk_flags = ['message to a candidate: ' + ctx._cand.decision];
  ctx.outbound = { channel: 'email', to: ctx._cand.email, subject: ctx.draft.subject, text: ctx.draft.text }; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved'; } else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send the message", "CORE_SUB_56")
    code(w, "List what to save", r"""
// The decision counts only when the message went out (or in test mode). Otherwise the row stays open, and the next Decision form asks again.
return $input.all().map((item) => { const ctx = item.json; const c = ctx._cand; const st = (ctx.sent || {}).status || ''; const dec = (ctx.approval || {}).decision || '';
  const told = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = told ? { action: 'update', table: 'candidates', data: { record_key: c.key, decision: c.decision, decided_at: ctx.now, message_status: st } }
    : { action: 'find', table: 'candidates', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.alert = told || dec === 'rejected' || st === 'dry_run' ? { skip: true } : { kind: 'info', title: `No answer went out to ${c.key}`,
    text: `${dec === 'approved' ? 'The email could not be sent: ' + (st || 'no answer from the mail step') : 'Nobody approved the message in time'}. This person is still open for the job ${ctx.role}. Send the Decision form again to write to them.` };
  ctx.result = { candidate: c.key, decision: c.decision, told, send_status: st, approval: dec };
  return { json: ctx }; });
""")
    run_sub(w, "Save the decision", "CORE_SUB_63")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Choose the letter", "Write the message", "Prepare the message", "Ask the approver", "Apply the answer", "Send the message", "List what to save", "Save the decision", "Tell the team", "Return")
    w.here = {"from": "The letter desk hands over one person at a time.", "job": "We write to one person who applied: a yes or a kind no.", "person": ["Write an invite or a kind no.", "Show it to a person, and send it after a yes.", "Note the answer in the list."],
              "back": "The result goes back: did this person hear from us?", "example": "The boss wants to meet Aditi Jadhav.", "people": "A person approves each message."}
    w.example = {"case": "ops5_decide", "call": 0}
    w.step("WRITE THE LETTER", ["Someone on the list of the boss gets an invite.", "Anyone else gets a kind no."],
           "settings.templates.ops5_invite, ops5_regret (CORE SUB 54).", "logic",
           [["Start", "Choose the letter", "Write the message", "Prepare the message"]],
           like="You take a card and write a few kind words.", comes_in=["{in._cand.name} applied for the job {in.role}."], card=["The subject line is \"{out.outbound.subject}\""])
    w.step("SEND IT AFTER A YES", ["A person reads the letter before it goes out.", "Only a letter that went out counts as an answer.", "If nobody says yes in time, the team hears about it.", "The person stays on the open list, so the boss can send the form again."],
           "CORE SUB 55, CORE SUB 56, CORE SUB 61. Table ops_candidates: decision, decided_at, message_status.", "write",
           [["Ask the approver", "Apply the answer", "Send the message", "List what to save", "Save the decision", "Tell the team", "Return"]],
           like="You show the letter to your boss, post it, and tick the name.", card=["Did a person say yes? {out.result.approval}.", "Did the letter go out? {out.result.told|yesno}."])
    return w


def sub12(base):
    w = WF("OPS5_SUB_12", "OPS5 SUB 12 Decision", "SUB", SYSTEM,
           "The manager names the shortlist for a role: those candidates get an invitation, every other applicant a regret. "
           "Runs OPS5 SUB 14 once per candidate, so each one gets an own message and an own approval. A code that is not in the "
           "list stops the run: nobody is written to and the team is told.", folder=FOLDER, tables=["ops_candidates"])
    start(w)
    code(w, "Ask for candidates", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; ctx.role = String(r.role || r.Role || '').trim();
  ctx.picked = (Array.isArray(r.shortlist) ? r.shortlist : String(r.shortlist || r.Shortlist || '').split(',')).map(x => String(x).trim()).filter(Boolean);
  ctx.store_request = { action: 'list', table: 'candidates', where: [{ field: 'role', value: ctx.role || '__none__' }], limit: 10000 }; return { json: ctx }; });
""")
    run_sub(w, "List candidates", "CORE_SUB_63")
    code(w, "Check the names", r"""
// A wrong code would send that person a no. So one wrong code stops the run before anyone is written to.
return $input.all().map((item) => { const ctx = item.json; const rows = (ctx.store_result || {}).rows || []; const open = rows.filter(r => !r.decision);
  const wrong = ctx.picked.filter(k => !rows.some(r => r.record_key === k));
  ctx.why = !rows.length ? 'nobody applied for this job' : wrong.length ? 'not in the list: ' + wrong.join(', ') : !open.length ? 'everyone has an answer already' : '';
  ctx.people = ctx.why ? [] : open.map(r => ({ key: r.record_key, name: r.name, email: r.email, decision: ctx.picked.includes(r.record_key) ? 'invited' : 'regret' }));
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    if_(w, "Are the names right?", "={{ !$json.why }}")
    code(w, "Take each candidate", r"""
const ctx = $input.first().json;
return ctx.people.map((c) => { const one = Object.assign({}, ctx, { _cand: c }); delete one.people; return { json: one }; });
""")
    run_sub(w, "Write to one person", "OPS5_SUB_14", each=True)
    code(w, "Return", r"""
const ctx = Object.assign({}, $('Check the names').first().json); const p = ctx.people; delete ctx.people;
ctx.result = { status: 'decided', role: ctx.role, invited: p.filter(c => c.decision === 'invited').map(c => c.key), regrets: p.filter(c => c.decision === 'regret').length, asked: p.length };
return [{ json: ctx }];
""", notes="Ending. ctx.result: who gets which letter. Each letter's own answer is saved on the row by OPS5 SUB 14.")
    code(w, "Write to the team", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.alert = { kind: 'info', title: `Decision for ${ctx.role || 'a job'} not used`, text: `Nobody was written to, because: ${ctx.why}. Please check the job and the codes in the ranked list, and send the Decision form again.` };
  ctx.result = { status: 'refused', role: ctx.role, why: ctx.why, invited: [], regrets: 0, asked: 0 }; return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Return (refused)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json, { alert: undefined, alerted: undefined }) }));", notes="Ending when a code or the job is wrong. Nobody was written to.")
    w.chain("Start", "Ask for candidates", "List candidates", "Check the names", "Are the names right?")
    w.link("Are the names right?", "Take each candidate", 0)
    w.link("Are the names right?", "Write to the team", 1)
    w.chain("Take each candidate", "Write to one person", "Return")
    w.chain("Write to the team", "Tell the team", "Return (refused)")
    w.here = {"from": "The boss names the people we want to meet.", "job": "Each person who applied hears from us: a yes or a kind no.", "person": ["Check that the names are in our list.", "Invite the people the boss picked.", "Write a kind no to all the others."],
              "back": "The result goes back: who is invited, and how many get a no.", "example": "The boss wants to meet Aditi Jadhav.", "people": "The boss picks the people, and a person approves each message."}
    w.example = {"case": "ops5_decide", "call": 0}
    N = None
    w.step("CHECK THE NAMES", ["We look up each name from the form in our list.", "If one is not there, we stop, and write to nobody.", "A typing mistake would send a no to the wrong person.", "Then the bottom row tells the team what to fix."],
           "Table ops_candidates: role, record_key, decision. CORE SUB 61.", "logic",
           [["Start", "Ask for candidates", "List candidates", "Check the names", "Are the names right?", N, N, N], [N, N, N, N, N, "Write to the team", "Tell the team", "Return (refused)"]], grid=True,
           like="You check the names before you write the letters.", comes_in=["The boss picked for the job {in.raw.Role}: {in.raw.Shortlist}."], card=["People who still wait for an answer: {out.people|count}."])
    w.step("ANSWER EACH PERSON", ["Each person gets a letter, and a person approves each one.", "People on the list of the boss get an invite, all others a kind no.", "Nobody waits for the answer to someone else."],
           "OPS5 SUB 14 once per candidate.", "write",
           [["Take each candidate", "Write to one person", "Return"]],
           like="You call each person who sent you a CV.", card=["Invited: {out.result.invited|count}. A kind no: {out.result.regrets}."])
    return w


def sub13(base):
    w = WF("OPS5_SUB_13", "OPS5 SUB 13 Retention", "SUB", SYSTEM,
           "Finds candidates past their delete date and asks a person to approve erasing them (CORE SUB 55). Only after a yes "
           "are their name, contact, CV text and evidence blanked; the row keeps the role, the decision and the dates.",
           folder=FOLDER, tables=["ops_candidates"])
    start(w)
    code(w, "Ask for candidates", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'candidates', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List candidates", "CORE_SUB_63")
    code(w, "Find who is due", r"""
return $input.all().map((item) => { const ctx = item.json; const today = String(ctx.now).slice(0, 10);
  ctx.due = ((ctx.store_result || {}).rows || []).filter(r => r.delete_after && r.delete_after < today && r.status !== 'erased').map(r => r.record_key);
  ctx.draft = { needs_approval: true, text: `${ctx.due.length} candidates are past their delete date. Approve to erase their personal data (name, contact, CV, evidence):\n` + ctx.due.join('\n'), risk_flags: ['erase personal data'] };
  ctx.outbound = { channel: 'none', to: '' }; delete ctx.store_result; return { json: ctx }; });
""")
    if_(w, "Anyone due?", "={{ $json.due.length > 0 }}")
    noop(w, "Skip: nobody due", notes="Lane node: nobody is past the delete date.")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "List what to clean", r"""
const ctx = Object.assign({}, $input.first().json); const yes = (ctx.approval || {}).decision === 'approved';
const list = yes && ctx.due.length ? ctx.due.map(k => ({ action: 'update', table: 'candidates', data: { record_key: k, name: '', email: '', phone: '', cv_text: '', evidence: '', fields: '', reason: '', knockouts: '', unknown: '', status: 'erased', erased_at: ctx.now } }))
  : [{ action: 'find', table: 'candidates', where: [{ field: 'record_key', value: '__none__' }] }];
ctx.result = { status: yes ? 'erased' : 'not approved', count: yes ? ctx.due.length : 0 };
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Clean the rows", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('List what to clean').first().json, { store_request: undefined, draft: undefined }) }];", notes="Ending. ctx.result.")
    code(w, "Return (nobody)", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'nobody due', count: 0 }; return { json: ctx }; });", notes="Ending when nobody is due.")
    w.chain("Start", "Ask for candidates", "List candidates", "Find who is due", "Anyone due?")
    w.link("Anyone due?", "Ask the approver", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Ask the approver", "List what to clean", "Clean the rows", "Return")
    w.chain("Skip: nobody due", "Return (nobody)")
    w.here = {"from": "The morning run asks us to look for old CVs.", "job": "We clean out the data of people who applied long ago.", "person": ["Find the people whose time is over.", "Ask for a yes, and then clean out their data."],
              "back": "The result goes back: how many were cleaned.", "example": "Half a year has passed since two people applied.", "people": "A person must say yes before any data is cleaned out."}
    w.example = {"case": "ops5_clean", "call": 0}
    N = None
    w.step("CLEAN OUT OLD DATA", ["Each person has a day after which we may not keep the data.", "We ask first, since this cannot be undone.", "After a yes, the name, the contact and the CV are gone.", "The job, the points and the dates stay in the row."],
           "settings.hiring.retention_days. Table ops_candidates: delete_after, erased_at. CORE SUB 55 (approval).", "write",
           [["Start", "Ask for candidates", "List candidates", "Find who is due", "Anyone due?", "Ask the approver", "List what to clean", "Clean the rows", "Return"], [N, N, N, N, N, "Skip: nobody due", "Return (nobody)", N, N]], grid=True,
           like="You take the old CVs out of the drawer and shred them.", comes_in=["The morning run, on {in.now|when}."], card=["The result: {out.result.status}. People cleaned out: {out.result.count}."])
    return w


def build_ops5(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, hiring=HIRING)
    s["business"] = dict(base["business"], name="Mehta and Co, Chartered Accountants", industry="Accounting firm", signature="Team Mehta and Co")
    apply = {"make": lambda w: form_trigger(w, "Application form", "ops5-apply", "Apply for a job",
                                            "Your CV is read to match the job's needs. Name, photo, gender and age are not used. Data is kept for 180 days.",
                                            [{"fieldLabel": "Name", "requiredField": True}, {"fieldLabel": "Email", "requiredField": True}, {"fieldLabel": "Phone"},
                                             {"fieldLabel": "Role", "requiredField": True}, {"fieldLabel": "CV", "fieldType": "file", "acceptFileTypes": ".pdf", "requiredField": True},
                                             {"fieldLabel": "Consent", "fieldType": "checkbox", "fieldOptions": {"values": [{"option": "I agree that my data is used for this hiring"}]}, "requiredField": True}]),
             "channel": "form", "what": "A candidate applies", "needs": "Nothing"}
    shortlist = {"make": lambda w: form_trigger(w, "Shortlist form", "ops5-shortlist", "Ranked list", "Get one role's ranked list.", [{"fieldLabel": "Role", "requiredField": True}]),
                 "channel": "form", "what": "The manager asks for a ranked list", "needs": "Nothing"}
    decide = {"make": lambda w: form_trigger(w, "Decision form", "ops5-decide", "Shortlist decision", "Name the candidates to invite; everyone else gets a regret.",
                                             [{"fieldLabel": "Role", "requiredField": True}, {"fieldLabel": "Shortlist", "placeholder": "candidate keys, comma", "requiredField": True}]),
              "channel": "form", "what": "The manager names the shortlist", "needs": "Nothing"}
    # In the morning, not at night: a card that comes at 2:25 am runs out before anybody is awake.
    nightly = {"make": lambda w: schedule(w, "Each morning", "25 10 * * *", notes="10:25 every day (time zone of the business, in the workflow settings)."), "channel": "schedule", "what": "Daily retention check", "needs": "Nothing"}
    subs = [sub10(base), sub11(base), sub14(base), sub12(base), sub13(base)]
    m1 = main("OPS5_MAIN_01", "OPS5 MAIN 01 Application", SYSTEM,
              "Reads each application without the identity lines, checks the must-haves, scores the nice-to-haves with quotes from "
              "the CV, saves the candidate and sends an approved 'we received it'.", FOLDER, s, "OPS5_SUB_10", [apply], "ops5-main01-test",
              "Body: {name, email, phone, role, consent, cv_text, now}.",
              reader={
                  "story": {"job": "When someone applies for a job, we read the CV in a fair way.", "person": ["Take the CV from the form.", "Ask the reading desk to check it and thank the person."],
                            "example": "Aditi Jadhav applies for a job as an accountant.", "people": "A person approves the message, and a person picks who we meet. This workflow never picks anyone."},
                  "case": "ops5_apply", "title": "TAKE THE CV", "desk": "Run the reading desk", "like": "You take a CV from the post.",
                  "what": ["The person fills in a form and adds the CV.", "They must agree that we use their data for this job."], "needs": "Form Trigger, path ops5-apply (PDF).", "comes_in": ["A form for the job: {in.Role}."], "card": ["The form goes on as it came, with the file {out.CV.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE READING DESK", "like": "You pass the CV to the person who reads them.",
                           "what": ["We start a note with the CV and all the settings.", "The desk checks the CV and gives points.", "Its result comes back here at the end."], "card": ["Points: {out.result.score}. Why: \"{out.result.reason}\""]}})
    m2 = main("OPS5_MAIN_02", "OPS5 MAIN 02 Shortlist", SYSTEM, "Sends the hiring manager a role's ranked list with the evidence.", FOLDER, s,
              "OPS5_SUB_11", [shortlist], "ops5-main02-test", "Body: {role, now}.",
              reader={
                  "story": {"job": "The boss asks for the list of people for one job, and gets it.", "person": ["Take the name of the job from the boss.", "Ask the list desk to put the people in order."],
                            "example": "Two people applied for the job as an accountant.", "people": "The boss reads the list and picks who we meet."},
                  "case": "ops5_list", "title": "TAKE THE QUESTION", "desk": "Run the list desk", "like": "You hear from your boss: who applied for this job?",
                  "what": ["The boss types the name of the job in a form."], "needs": "Form Trigger, path ops5-shortlist.", "comes_in": ["A form that says: {in.Role}."], "card": ["The form goes on as it came: {out.Role}."],
                  "hand": {"title": "HAND OVER TO THE LIST DESK", "like": "You ask someone to lay out the CVs.",
                           "what": ["We start a note with the job and all the settings.", "The desk makes the list and sends it to the boss.", "Its result comes back here at the end."], "card": ["On the list: {out.result.shortlist|count}. Not a fit: {out.result.not_a_fit}."]}})
    m3 = main("OPS5_MAIN_03", "OPS5 MAIN 03 Decision", SYSTEM, "Invitations for the shortlist and regrets for everyone else, each approved.",
              FOLDER, s, "OPS5_SUB_12", [decide], "ops5-main03-test", "Body: {role, shortlist: [keys], now}.",
              reader={
                  "story": {"job": "The boss names the people we want to meet, and all others get a kind no.", "person": ["Take the names from the boss.", "Ask the letter desk to write to each person."],
                            "example": "The boss wants to meet Aditi Jadhav.", "people": "The boss picks the people, and a person approves each message."},
                  "case": "ops5_decide", "title": "TAKE THE NAMES", "desk": "Run the letter desk", "like": "You hear from your boss who should come.",
                  "what": ["The boss types the job and the people in a form.", "Everyone who is not in the form should get a kind no."], "needs": "Form Trigger, path ops5-decide.", "comes_in": ["A form for the job {in.Role}."], "card": ["The form goes on as it came: {out.Shortlist}."],
                  "hand": {"title": "HAND OVER TO THE LETTER DESK", "like": "You ask someone to write the letters.",
                           "what": ["We start a note with the names and all the settings.", "The desk writes to each person, after a yes.", "If a name is wrong, it writes to nobody and tells the team.", "Its result comes back here at the end."], "card": ["Invited: {out.result.invited|count}. A kind no: {out.result.regrets}."]}})
    m4 = main("OPS5_MAIN_04", "OPS5 MAIN 04 Retention", SYSTEM, "Each morning: asks a person to approve erasing candidates past their delete date.",
              FOLDER, s, "OPS5_SUB_13", [nightly], "ops5-main04-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each morning we look for old CVs that we may no longer keep.", "person": ["Start each morning, at the same time.", "Ask the cleaning desk to look for old data."],
                            "example": "Half a year has passed since two people applied.", "people": "A person must say yes before any data is cleaned out."},
                  "case": "ops5_clean", "title": "START EACH MORNING", "desk": "Run the cleaning desk", "like": "You do this job when the office opens.",
                  "what": ["A clock starts this workflow each morning.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 25 10 * * *.", "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE CLEANING DESK", "like": "You ask someone to look in the old drawer.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds old data and asks for a yes.", "Its result comes back here at the end."], "card": ["The result: {out.result.status}. People cleaned out: {out.result.count}."]}})
    return subs + [m1, m2, m3, m4]
