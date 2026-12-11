"""
mkt4.py - MKT-4 Newsletter drafted (TUC sheet v1, wave 4).

Expert method: a newsletter editor gathers the month's material (published posts, launches, wins, events, common
customer questions), picks one main story and two or three short items, writes a few subject lines, puts in one call to
action, checks every link, and sends a test to themselves before scheduling. They never invent news to fill space.
The workflow gathers and drafts from that material only (fixed templates, no model), checks every link, runs the brand
check (MKT3 SUB 10) and sends the draft to the owner. A person edits, picks the subject and sends it from the email tool.
The workflow never sends a newsletter to the list.
  MKT4 MAIN 01 Monthly Draft   the 1st of each month (or the test webhook) -> MKT4 SUB 10
  MKT4 MAIN 02 Add an Update   the owner adds a win, launch or event -> MKT4 SUB 11
"""
import copy

from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger
from sysbase import settings_for, main, TZ_JS
import mkt3

SYSTEM = "MKT-4"
FOLDER = "Blueprint / MKT-4 Newsletter Drafted"
TABLES = dict({"posts": "mkt_posts", "updates": "mkt_updates", "tickets": "sup_tickets", "newsletters": "mkt_newsletters"}, **mkt3.TABLES)
N = None

NEWSLETTER = {"items": 3, "cta": "Visit us on FC Road, or reply to this email to ask anything.", "owner_email": "owner@example.com",
              "_doc": "items: short items after the main story. cta: the one call to action. owner_email: the draft goes here "
                      "(demo value, replace). The workflow never sends to the subscriber list."}

DRAFT_JS = r"""
// From the month's material only. Main story: the latest launch, win or case study, else the latest post. Then up to
// 'items' short items, the most asked question from support, one call to action and three subject lines.
const inMonth = (d, P) => String(d || '').slice(0, 10) >= P.from && String(d || '').slice(0, 10) <= P.to;
const draftNewsletter = (posts, updates, tickets, P, N, biz) => {
  const ups = updates.filter(u => inMonth(u.date, P)).sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const pst = posts.filter(p => p.status === 'posted' && inMonth(p.posted_at, P)).sort((a, b) => String(b.posted_at).localeCompare(String(a.posted_at)));
  const material = ups.map(u => ({ id: u.record_key, kind: u.kind, title: u.title, text: u.text, link: u.link || '' }))
    .concat(pst.map(p => ({ id: p.record_key, kind: 'post', title: String(p.idea || '').replace(/^./, c => c.toUpperCase()), text: String(p.text || '').slice(0, 220), link: p.url || '' })));
  if (!material.length) return { ok: false, why: 'no material this month: nothing to write about' };
  const main = material.find(m => ['launch', 'win', 'case study'].includes(m.kind)) || material[0];
  const items = material.filter(m => m !== main).slice(0, Number(N.items || 3));
  const q = {}; for (const t of tickets.filter(t => inMonth(t.received_at, P) && ['how_to', 'other'].includes(t.topic))) { const k = String(t.subject || '').trim(); if (k) q[k] = (q[k] || 0) + 1; }
  const faq = Object.entries(q).sort((a, b) => b[1] - a[1])[0];
  const text = [`Hi {first_name},`, '', main.title, main.text, main.link, '', items.length ? 'Also this month:' : '', ...items.map(i => `- ${i.title}: ${i.text}${i.link ? ' ' + i.link : ''}`),
    faq ? `\nYou asked us: "${faq[0]}". Reply to this email and we will help.` : '', '', N.cta || '', '', `${biz.signature || ''}`].filter((x, i, a) => !(x === '' && a[i - 1] === '')).join('\n');
  const subjects = [main.title, `This month at ${biz.name}: ${main.title}`, `${items.length + 1} things from ${biz.name} this month`];
  const links = [main, ...items].map(m => m.link).filter(Boolean);
  return { ok: true, main: main.id, items: items.map(i => i.id), faq: faq ? faq[0] : '', material: material.map(m => m.id), subjects, text, links };
};
"""


def sub10(base):
    w = WF("MKT4_SUB_10", "MKT4 SUB 10 Draft Newsletter", "SUB", SYSTEM,
           "Gathers the month's posts, updates and common questions, drafts the newsletter from them only, checks every link "
           "(a broken one is taken out and listed), runs the brand check, and sends the draft to the owner. Never to the list.",
           folder=FOLDER, tables=["mkt_posts", "mkt_updates", "sup_tickets", "mkt_newsletters"])
    start(w)
    code(w, "Which month?", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const tz = (ctx.settings.business || {}).timezone; const l = localOf(Date.parse(ctx.now), tz);
  ctx.period = { from: String(r.from || new Date(Date.UTC(l.y, l.m - 1, 1)).toISOString().slice(0, 10)), to: String(r.to || new Date(Date.UTC(l.y, l.m, 0)).toISOString().slice(0, 10)) };
  ctx.store_request = { action: 'list', table: 'posts', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Posts", "CORE_SUB_63")
    code(w, "Ask for updates", "return $input.all().map((item) => { const ctx = item.json; ctx._posts = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'updates', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Updates", "CORE_SUB_63")
    code(w, "Ask for questions", "return $input.all().map((item) => { const ctx = item.json; ctx._updates = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'tickets', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Questions", "CORE_SUB_63")
    code(w, "Draft", DRAFT_JS + r"""
const ctx = Object.assign({}, $input.first().json); const N = ctx.settings.newsletter || {};
ctx.nl = draftNewsletter(ctx._posts, ctx._updates, (ctx.store_result || {}).rows || [], ctx.period, N, ctx.settings.business || {});
delete ctx._posts; delete ctx._updates; delete ctx.store_result; delete ctx.store_request;
// One item per link to check. Test mode reads raw.link_status instead of calling the sites.
const links = ctx.nl.ok ? ctx.nl.links : [];
if (!links.length) return [{ json: Object.assign({}, ctx, { _link: null }) }];
return links.map(l => ({ json: Object.assign({}, ctx, { _link: l }) }));
""")
    if_(w, "Check on the web?", "={{ !!$json._link && $json.test_mode !== true }}")
    w.add("Open the link", "n8n-nodes-base.httpRequest", 4.2,
          {"method": "GET", "url": "={{ $json._link }}", "options": {"timeout": 15000, "redirect": {"redirect": {"maxRedirects": 5}},
                                                                     "response": {"response": {"fullResponse": True, "neverError": True}}}},
          notes="Opens each link once. A status of 400 or more, or no answer, is a broken link.", onError="continueRegularOutput")
    noop(w, "Test: link status given", notes="Lane node: test mode (raw.link_status) or no link to check.")
    code(w, "Fix the links", r"""
// A broken link is taken out of the draft and listed for the owner. Nothing else changes.
const base = $('Draft').all().map(x => x.json); const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, base[0]);
const given = (ctx.raw || {}).link_status || {};
const status = base.map((b, i) => { if (!b._link) return null; const o = outs[i] || {}; const code = ctx.test_mode === true ? Number(given[b._link] ?? 200) : Number(o.statusCode || 0);
  return { link: b._link, status: code, ok: code >= 200 && code < 400 }; }).filter(Boolean);
const broken = status.filter(s => !s.ok).map(s => s.link);
if (ctx.nl.ok) for (const b of broken) ctx.nl.text = ctx.nl.text.split(' ' + b).join('').split('\n' + b).join('');
ctx.nl.links_checked = status; ctx.nl.broken = broken; delete ctx._link;
ctx.brand_request = { draft_key: 'NL-' + ctx.period.from, channel: 'email', text: ctx.nl.text || '' };
return [{ json: ctx }];
""")
    run_sub(w, "Brand check", "MKT3_SUB_10")
    code(w, "Draft to the owner", r"""
return $input.all().map((item) => { const ctx = item.json; const N = ctx.settings.newsletter || {}; const nl = ctx.nl; const bc = ctx.brand_check || {};
  ctx.outbound = nl.ok ? { channel: 'email', to: N.owner_email || '', subject: `Newsletter draft: ${nl.subjects[0]}`,
    text: `Subject options:\n${nl.subjects.map(s => '- ' + s).join('\n')}\n\nBrand check: ${bc.result || '-'}${(bc.issues || []).length ? '\n' + bc.issues.map(i => `- ${i.kind}: ${i.quote} -> ${i.fix}`).join('\n') : ''}` +
      (nl.broken.length ? `\n\nBroken links taken out:\n${nl.broken.join('\n')}` : '') + `\n\n--- draft ---\n${nl.text}` } : { cancelled: true, cancel_reason: nl.why };
  return { json: ctx }; });
""")
    run_sub(w, "Send to the owner", "CORE_SUB_56")
    code(w, "Save the draft", r"""
return $input.all().map((item) => { const ctx = item.json; const nl = ctx.nl; const bc = ctx.brand_check || {};
  ctx.store_request = { action: 'insert', table: 'newsletters', data: { record_key: 'NL-' + ctx.period.from, period: `${ctx.period.from} to ${ctx.period.to}`,
    sources: JSON.stringify({ main: nl.main, items: nl.items, faq: nl.faq }), draft: String(nl.text || '').slice(0, 8000), subject_options: (nl.subjects || []).join(' | '),
    brand_result: bc.result || '', broken_links: (nl.broken || []).join(' '), status: nl.ok ? 'draft_to_owner' : 'no_material', sent_to: ctx.outbound.to || '', created_at: ctx.now } };
  ctx.result = { status: nl.ok ? 'drafted' : 'no material', period: ctx.period, main: nl.main, items: nl.items, material: nl.material, faq: nl.faq, subjects: nl.subjects,
    links: nl.links_checked, broken: nl.broken, brand: bc.result, brand_issues: bc.issues, sent_to: ctx.outbound.to || '', text: nl.text };
  return { json: ctx }; });
""")
    run_sub(w, "Save", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx.store_request; delete ctx.store_result; delete ctx.brand_request; return { json: ctx }; });", notes="Ending. ctx.result.")
    w.chain("Start", "Which month?", "Posts", "Ask for updates", "Updates", "Ask for questions", "Questions", "Draft", "Check on the web?")
    w.link("Check on the web?", "Open the link", 0)
    w.link("Check on the web?", "Test: link status given", 1)
    w.link("Open the link", "Fix the links")
    w.link("Test: link status given", "Fix the links")
    w.chain("Fix the links", "Brand check", "Draft to the owner", "Send to the owner", "Save the draft", "Save", "Return")
    w.step("GATHER AND DRAFT", "The month's posts, updates and support questions; main story, items, question, call to action, subjects.",
           "Tables mkt_posts, mkt_updates, sup_tickets, settings.newsletter", "input",
           [["Start", "Which month?", "Posts", "Ask for updates", "Updates", "Ask for questions", "Questions", "Draft"]])
    w.step("LINKS", "Every link opened once; a broken one is taken out and listed.", "Nothing", "logic",
           [["Check on the web?", "Open the link", "Fix the links"], [N, "Test: link status given", N]], grid=True)
    w.step("CHECK AND SEND TO THE OWNER", "Brand check (MKT3 SUB 10); the draft with subject options to the owner only; saved.",
           "MKT3 SUB 10, settings.newsletter.owner_email, Table mkt_newsletters", "write",
           [["Brand check", "Draft to the owner", "Send to the owner", "Save the draft", "Save", "Return"]])
    return w


def sub11(base):
    w = WF("MKT4_SUB_11", "MKT4 SUB 11 Add Update", "SUB", SYSTEM, "Saves a win, launch, event or case study for the newsletter.",
           folder=FOLDER, tables=["mkt_updates"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const date = String(r.date || r.Date || ctx.now).slice(0, 10);
  ctx.store_request = { action: 'insert', table: 'updates', data: { record_key: 'UP-' + String(ctx.now).replace(/[^0-9]/g, '').slice(0, 14), date, kind: String(r.kind || r.Kind || 'update').toLowerCase(),
    title: String(r.title || r.Title || ''), text: String(r.text || r.Text || ''), link: String(r.link || r.Link || '') } };
  ctx.result = { status: 'saved' }; return { json: ctx }; });
""")
    run_sub(w, "Save", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending.")
    w.chain("Start", "Read the form", "Save", "Return")
    w.step("SAVE", "One update for the month's newsletter.", "Table mkt_updates", "write", [["Start", "Read the form", "Save", "Return"]])
    return w


def build_mkt4(base):
    s = settings_for(base, SYSTEM, TABLES, {}, newsletter=NEWSLETTER, brand=dict(copy.deepcopy(mkt3.BRAND), use_model=False))
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    monthly = {"make": lambda w: schedule(w, "First of each month", "40 9 1 * *", notes="09:40 on the 1st: last month's draft."),
               "channel": "schedule", "what": "The 1st of each month", "needs": "Nothing"}
    form = {"make": lambda w: form_trigger(w, "Update form", "mkt4-update", "Add an update for the newsletter", "A win, a launch, an event or a case study.",
                                           [{"fieldLabel": "Kind", "placeholder": "win, launch, event, case study", "requiredField": True}, {"fieldLabel": "Title", "requiredField": True},
                                            {"fieldLabel": "Text", "fieldType": "textarea", "requiredField": True}, {"fieldLabel": "Link"}, {"fieldLabel": "Date"}]),
            "channel": "form", "what": "The owner adds an update", "needs": "Nothing"}
    m1 = main("MKT4_MAIN_01", "MKT4 MAIN 01 Monthly Draft", SYSTEM,
              "On the 1st of each month drafts the newsletter from last month's posts, updates and common questions only, "
              "checks every link and the brand rules, and sends the draft to the owner. Never sends to the list.",
              FOLDER, s, "MKT4_SUB_10", [monthly], "mkt4-main01-test", "Body: {from, to, link_status, now}.")
    m2 = main("MKT4_MAIN_02", "MKT4 MAIN 02 Add an Update", SYSTEM, "The owner adds a win, launch, event or case study for the newsletter.",
              FOLDER, s, "MKT4_SUB_11", [form], "mkt4-main02-test", "Body: {kind, title, text, link, date, now}.")
    return [sub10(base), sub11(base), m1, m2]
