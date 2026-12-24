"""
mkt5.py - MKT-5 One performance report (TUC sheet v1, wave 4).

Expert method: a marketing analyst reports the same few numbers every period (reach, engagement rate, followers, clicks,
leads by source), compares them with the last period, names the best and the worst post, and ends with what to do next.
They leave out numbers nobody acts on.
The workflow collects, computes and drafts (CORE SUB 67); the model (CORE SUB 50) writes three observations, and each must
name a number that is in the report, or it is replaced by a fixed one. A person reads it and decides the actions.
  MKT5 MAIN 01 Monthly Report   on the 2nd of each month (or the test webhook with from/to) -> MKT5 SUB 10
MAIN: metrics land in mkt_metrics (from MKT-2's posts, a CSV export or ALT API pulls). ALT: Facebook Graph insights,
Google Analytics, YouTube, LinkedIn page statistics (not built).
"""
from lib import WF, code, if_, noop, run_sub, start, schedule
from sysbase import settings_for, main, TZ_JS

SYSTEM = "MKT-5"
FOLDER = "Blueprint / MKT-5 Performance Report"
TABLES = {"metrics": "mkt_metrics", "leads": "sal_leads"}
N = None

REPORTING = {"use_model": True, "owner": "Satvik", "owner_email": "owner@example.com",
             "_doc": "The report covers reach, engagements, engagement rate, followers, clicks and leads by source; this period "
                     "against the one before. owner_email: where the report goes (demo value, replace)."}

COMPUTE_JS = r"""
// Totals for a period: sums of reach, engagements and clicks; followers at the end of the period (last value per channel);
// engagement rate = engagements / reach; leads by source from sal_leads. Best and worst post by engagements.
const inP = (d, P) => String(d || '').slice(0, 10) >= P.from && String(d || '').slice(0, 10) <= P.to;
const totals = (rows, leads, P) => { const R = rows.filter(r => inP(r.date, P)); const sum = (m) => R.filter(r => r.metric === m).reduce((a, r) => a + Number(r.value || 0), 0);
  const last = {}; for (const r of R.filter(r => r.metric === 'followers').sort((a, b) => String(a.date).localeCompare(String(b.date)))) last[r.channel] = Number(r.value || 0);
  const reach = sum('reach'), eng = sum('engagements');
  const L = leads.filter(l => inP(l.first_contact_at, P)); const bySource = {}; for (const l of L) { const k = l.source_channel || 'unknown'; bySource[k] = (bySource[k] || 0) + 1; }
  const posts = {}; for (const r of R.filter(r => r.metric === 'engagements' && r.post_key)) posts[r.post_key] = (posts[r.post_key] || 0) + Number(r.value || 0);
  return { reach, engagements: eng, rate: reach ? Math.round(eng / reach * 1000) / 10 : 0, followers: Object.values(last).reduce((a, b) => a + b, 0), clicks: sum('clicks'),
    leads: L.length, by_source: bySource, posts: Object.entries(posts).map(([k, v]) => ({ name: k, engagements: v })) }; };
// The period before: the calendar month before when the period is one whole month, else the same number of days before.
const prevPeriod = (P) => { const f = new Date(P.from + 'T00:00:00Z'), t = new Date(P.to + 'T00:00:00Z'); const iso = (d) => d.toISOString().slice(0, 10);
  const pt = new Date(f.getTime() - 864e5);
  if (f.getUTCDate() === 1 && f.getUTCMonth() === t.getUTCMonth() && new Date(t.getTime() + 864e5).getUTCDate() === 1) return { from: iso(new Date(Date.UTC(f.getUTCFullYear(), f.getUTCMonth() - 1, 1))), to: iso(pt) };
  const days = Math.round((t - f) / 864e5) + 1; return { from: iso(new Date(f.getTime() - days * 864e5)), to: iso(pt) }; };
"""


def sub10(base):
    w = WF("MKT5_SUB_10", "MKT5 SUB 10 Make Report", "SUB", SYSTEM,
           "Computes the period's numbers from mkt_metrics and sal_leads against the period before, builds the report (CORE SUB "
           "67), adds three observations that each name a number from the report (CORE SUB 50, checked; fixed ones otherwise), "
           "and sends it to the owner.", folder=FOLDER, tables=["mkt_metrics", "sal_leads", "core_run_log"])
    start(w)
    code(w, "Pick the month", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const tz = (ctx.settings.business || {}).timezone;
  const l = localOf(Date.parse(ctx.now), tz); const first = new Date(Date.UTC(l.y, l.m - 1, 1)).toISOString().slice(0, 10); const last = new Date(Date.UTC(l.y, l.m, 0)).toISOString().slice(0, 10);
  ctx.period = { from: String(r.from || first), to: String(r.to || last) };
  ctx.store_request = { action: 'list', table: 'metrics', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "List the numbers", "CORE_SUB_63")
    code(w, "Ask for leads", "return $input.all().map((item) => { const ctx = item.json; ctx._metrics = (ctx.store_result || {}).rows || []; ctx.store_request = { action: 'list', table: 'leads', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List the leads", "CORE_SUB_63")
    code(w, "Add up the numbers", COMPUTE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const leads = (ctx.store_result || {}).rows || []; const P = ctx.period; const Q = prevPeriod(P);
  const a = totals(ctx._metrics, leads, P), b = totals(ctx._metrics, leads, Q); ctx.numbers = { now: a, before: b, previous: Q };
  const M = (key, label, v, p, unit, better) => ({ key, label, value: v, previous: p, unit, better });
  ctx.report_request = { title: `${(ctx.settings.business || {}).name || ''} marketing report`.trim(), period: { label: `${P.from} to ${P.to}` }, previous_label: `${Q.from} to ${Q.to}`,
    metrics: [M('reach', 'Reach', a.reach, b.reach), M('engagements', 'Engagements', a.engagements, b.engagements), M('rate', 'Engagement rate', a.rate, b.rate, '%'),
      M('followers', 'Followers', a.followers, b.followers), M('clicks', 'Clicks', a.clicks, b.clicks), M('leads', 'Leads', a.leads, b.leads)],
    rows: a.posts, rank_by: 'engagements', rank_label: 'engagements',
    sections: [{ heading: 'Leads by source', lines: Object.entries(a.by_source).sort((x, y) => y[1] - x[1]).map(([k, v]) => `${k}: ${v}`) }] };
  delete ctx._metrics; delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Build the report", "CORE_SUB_67")
    code(w, "Prepare the question", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.reporting || {};
  ctx.want_model = !!R.use_model;
  if (ctx.want_model) ctx.llm_request = { json: true, max_tokens: 250, temperature: 0, system: 'You are a marketing analyst. You only use numbers that are in the report.',
    user: `Report:\n${ctx.report.text}\n\nWrite exactly 3 short observations for the owner. Each must quote one number exactly as it appears in the report. No advice beyond the numbers.\nReturn JSON {"observations": ["...", "...", "..."]}` };
  return { json: ctx }; });
""")
    if_(w, "Do we ask the AI?", "={{ $json.want_model }}")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    noop(w, "Skip: fixed lines only", notes="Lane node: settings.reporting.use_model is off.")
    code(w, "Check each line", r"""
// An observation counts only if it names a number that is in the report. Missing ones are filled with fixed observations.
// Dates are not numbers from the table: they are taken out on both sides first.
const numsOf = (t) => (String(t).replace(/\d{4}-\d{2}-\d{2}/g, ' ').match(/\d[\d,]*(?:\.\d+)?/g) || []).map(x => x.replace(/,/g, '')).filter(x => x.length >= 2);
return $input.all().map((item) => { const ctx = item.json; const rep = ctx.report; const nums = new Set(numsOf(rep.text));
  const has = (o) => numsOf(o).some(x => nums.has(x));
// A number alone is not enough: an observation that says a measure went up when the table says down (or the other way),
// or compares with a week or a year when the period is a month, is dropped too.
const span = Math.round((Date.parse(ctx.period.to) - Date.parse(ctx.period.from)) / 864e5) + 1; const unit = span <= 7 ? 'week' : span <= 31 ? 'month' : span <= 92 ? 'quarter' : 'year';
const byLen = rep.metrics.slice().sort((a, b) => b.label.length - a.label.length);
const fair = (o) => { const t = String(o).toLowerCase();
  const m = byLen.find(x => t.includes(x.label.toLowerCase())); const up = /(increas|rose|rise|grew|grow|\bup\b|higher|improv|gain|more)/.test(t), down = /(decreas|fell|fall|drop|\bdown\b|lower|declin|less|fewer)/.test(t);
  if (m && m.change != null && ((up && !down && m.change < 0) || (down && !up && m.change > 0))) return false;
  const per = t.match(/\b(previous|last|prior) (day|week|month|quarter|year)\b/); if (per && per[2] !== unit) return false; return true; };
  const all = (((((ctx.llm || {}).data) || {}).observations) || []).map(String);
  const got = all.filter(o => has(o) && fair(o)).slice(0, 3); const dropped = all.length - got.length;
  const m = rep.metrics.filter(x => x.change != null && x.previous).sort((a, b) => Math.abs(b.change_pct || 0) - Math.abs(a.change_pct || 0));
  const shown = (x) => (rep.text.split('\n').find(l => l.startsWith(x.label + ': ')) || '').slice(x.label.length + 2).split(' (')[0] || String(x.value);
  const fixed = m.filter(x => x.change).map(x => `${x.label} ${x.change > 0 ? 'rose' : 'fell'} ${Math.abs(x.change_pct)}% to ${shown(x)}.`)
    .concat(rep.best ? [`The best post was ${rep.best}.`] : []);
  while (got.length < 3 && fixed.length) got.push(fixed.shift());
  ctx.observations = got; ctx.obs_dropped = Math.max(0, dropped);
  ctx.report.text += '\n\nObservations:\n' + got.map(o => '- ' + o).join('\n') + '\n\nNext: decide three actions for the coming period.';
  ctx.alert = { kind: 'info', title: 'Marketing report', text: ctx.report.text };
  ctx.outbound = { channel: 'email', to: (ctx.settings.reporting || {}).owner_email || '', subject: `Marketing report ${ctx.period.from} to ${ctx.period.to}`, text: ctx.report.text };
  delete ctx.llm; delete ctx.llm_request; return { json: ctx }; });
""")
    run_sub(w, "Send to the owner", "CORE_SUB_56")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: 'done', period: ctx.period, numbers: ctx.numbers, metrics: ctx.report.metrics, best: ctx.report.best, worst: ctx.report.worst, observations: ctx.observations,
    observations_dropped: ctx.obs_dropped, text: ctx.report.text };
  ctx.path = 'report'; ctx.record_id = ctx.period.from; delete ctx.alert; delete ctx.outbound; delete ctx.report_request; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Pick the month", "List the numbers", "Ask for leads", "List the leads", "Add up the numbers", "Build the report", "Prepare the question", "Do we ask the AI?")
    w.link("Do we ask the AI?", "Ask the AI", 0)
    w.link("Do we ask the AI?", "Skip: fixed lines only", 1)
    w.link("Ask the AI", "Check each line")
    w.link("Skip: fixed lines only", "Check each line")
    w.chain("Check each line", "Send to the owner", "Tell the owner", "Build result", "Write run log", "Return")
    w.here = {"from": "On the second day of the month, the clock asks for a report.", "job": "We show the owner how the posts did last month.",
              "person": ["Add up the numbers of last month, and the month before.", "Say in three short lines what stands out.", "Send the report to the owner."],
              "back": "The result goes back: the numbers, the best post, and the three lines.", "example": "The report for March, next to February.",
              "people": "The owner reads the report and decides what to do next."}
    w.example = {"case": "mkt5_report", "call": 0}
    N = None
    w.step("ADD UP THE NUMBERS", ["We add up who saw the posts, who liked them and who clicked.", "We count new leads, and where they came from.", "We put each number next to the one from the month before.", "Someone must put the numbers in our list first."],
           "Tables mkt_metrics (nothing fills it yet: import it by hand), sal_leads. CORE SUB 67.", "logic", [["Start", "Pick the month", "List the numbers", "Ask for leads", "List the leads", "Add up the numbers", "Build the report"]],
           like="You take a sheet and add up each column.", comes_in=["The run of the month, on {in.now|when}."], card=["Seen by {out.report.metrics.0.value} people, and {out.report.metrics.0.previous} the month before.", "New leads: {out.report.metrics.5.value}, and {out.report.metrics.5.previous} the month before."])
    w.step("FIND WHAT STANDS OUT", ["The AI writes three short lines about the numbers.", "Each line must name a number that is in the report.", "We drop a line that says up when the number went down.", "If a line is missing, we fill in a fixed one."],
           "settings.reporting.use_model. CORE SUB 50.", "model", [["Prepare the question", "Do we ask the AI?", "Ask the AI", "Check each line"], [N, N, "Skip: fixed lines only", N]], grid=True,
           like="You look at the sheet and say what you notice.", card=["Lines kept: {out.observations|count}. Lines dropped: {out.obs_dropped}.", "The first one: \"{out.observations.0}\""])
    w.step("SEND THE REPORT", ["The owner gets the report by email and as a message.", "It ends with a line that asks for three things to do next."],
           "settings.reporting.owner_email, settings.alert. CORE SUB 56, CORE SUB 61, CORE SUB 62.", "write", [["Send to the owner", "Tell the owner", "Build result", "Write run log", "Return"]],
           like="You put the sheet on the desk of your boss.", card=["Messages to the owner: {would_send|count}.", "The best post: {out.result.best}."])
    return w


def build_mkt5(base):
    s = settings_for(base, SYSTEM, TABLES, {}, reporting=REPORTING)
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    monthly = {"make": lambda w: schedule(w, "Second of each month", "35 10 2 * *", notes="10:35 on the 2nd: last month's report."),
               "channel": "schedule", "what": "The 2nd of each month", "needs": "Nothing"}
    m1 = main("MKT5_MAIN_01", "MKT5 MAIN 01 Monthly Report", SYSTEM,
              "On the 2nd of each month sends the owner one marketing report: the same numbers as always against the month "
              "before, best and worst post, leads by source, and three observations that each name a number from the report.",
              FOLDER, s, "MKT5_SUB_10", [monthly], "mkt5-main01-test", "Body: {from, to, now}.",
              reader={
                  "story": {"job": "Once a month the owner gets one short report about the posts.", "person": ["Start on the second day of the month.", "Ask the report desk to add up the numbers."],
                            "example": "The report for March, next to February.", "people": "The owner reads the report and decides what to do next."},
                  "case": "mkt5_report", "title": "START EACH MONTH", "desk": "Run the report desk", "like": "You see on the calendar that the report is due.",
                  "what": ["A clock starts this workflow on the second day of each month.", "It uses the time zone of the n8n server, not of the business."], "needs": "Schedule Trigger, cron 35 10 2 * *.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE REPORT DESK", "like": "You ask someone to add up the numbers.",
                           "what": ["We start a note with the time and all the settings.", "The desk makes the report and sends it to the owner.", "Its result comes back here at the end."], "card": ["The best post: {out.result.best}.", "The first line: \"{out.result.observations.0}\""]}})
    return [sub10(base), m1]
