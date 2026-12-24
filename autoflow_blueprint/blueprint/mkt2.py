"""
mkt2.py - MKT-2 Posts scheduled (TUC sheet v1, wave 4).

Expert method: a social media manager works from a calendar: what goes out where, at the best time for that audience,
never two near-identical posts close together, and never anything unapproved. They check each platform's format, confirm
the post is live after posting and fix a failure at once. (INSTA-2 already does this for the Instagram page: peak-time
windows, a random minute inside the window, serial numbers, no repeats, a read-back.)
The workflow posts only items marked approved (with who approved them), at the planned time, inside the channel's window;
any failure or hold goes to a person.
  MKT2 MAIN 01 Posting Run   every 15 minutes -> MKT2 SUB 10: per channel, inside a window and past that window's minute
                             for today, the next approved post due (plan date today or earlier), gap and daily cap kept,
                             a near copy of a recent post held; CORE SUB 69 posts (dry run in tests); saved or alerted.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule
from sysbase import settings_for, main, TZ_JS

SYSTEM = "MKT-2"
FOLDER = "Blueprint / MKT-2 Posts Scheduled"
TABLES = {"posts": "mkt_posts"}
N = None

POSTING = {
    "windows": {"instagram": [["11:00", "13:00"], ["19:00", "21:00"]], "linkedin": [["08:30", "10:00"]], "facebook": [["12:00", "14:00"]], "gbp": [["10:00", "12:00"]]},
    "min_gap_hours": 20, "daily_cap": 1, "similar_days": 14, "similar_limit": 0.6, "owner": "Satvik",
    "_doc": "windows per channel in the business time zone; each day's post goes at a minute inside the window that is fixed "
            "per day and channel. min_gap_hours between two posts on one channel; daily_cap per channel; a post whose words "
            "overlap a post from the last similar_days days by similar_limit or more is held for a person.",
}

PLAN_JS = TZ_JS + r"""
// Which post goes now, per channel. Only status 'approved' with a name in approved_by. Inside a window, at or after that
// window's minute for today (a fixed spread inside the window), gap and daily cap kept, never a near copy of a recent post.
const hm = (s) => { const [h, m] = String(s).split(':').map(Number); return h * 60 + m; };
const words = (t) => new Set(String(t || '').toLowerCase().replace(/https?:\/\/\S+/g, '').split(/[^a-z0-9#]+/).filter(w => w.length > 2));
const jacc = (a, b) => { const A = words(a), B = words(b); if (!A.size || !B.size) return 0; let n = 0; for (const x of A) if (B.has(x)) n++; return n / (A.size + B.size - n); };
const hash = (s) => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0; return h; };
const planRun = (posts, P, nowMs, tz) => {
  const L = localOf(nowMs, tz); const mins = Math.round(L.hr * 60); const today = L.ymd; const out = [], held = [];
  for (const [ch, wins] of Object.entries(P.windows || {})) {
    const win = wins.find(w => mins >= hm(w[0]) && mins < hm(w[1])); if (!win) continue;
    const slot = hm(win[0]) + (hash(today + ch + win[0]) % Math.max(1, hm(win[1]) - hm(win[0]) - 15));
    if (mins < slot) continue;
    const mine = posts.filter(p => p.channel === ch);
    const posted = mine.filter(p => p.status === 'posted').sort((a, b) => String(b.posted_at).localeCompare(String(a.posted_at)));
    if (posted.filter(p => localOf(Date.parse(p.posted_at), tz).ymd === today).length >= Number(P.daily_cap || 1)) continue;
    if (posted[0] && nowMs - Date.parse(posted[0].posted_at) < Number(P.min_gap_hours || 0) * 3600e3) continue;
    const due = mine.filter(p => p.status === 'approved' && String(p.approved_by || '').trim() && String(p.plan_date || '') <= today)
      .sort((a, b) => String(a.plan_date).localeCompare(String(b.plan_date)) || String(a.record_key).localeCompare(String(b.record_key)));
    const recent = posted.filter(p => nowMs - Date.parse(p.posted_at) < Number(P.similar_days || 14) * 864e5);
    for (const p of due) { const twin = recent.find(r => jacc(r.text, p.text) >= Number(P.similar_limit || 0.6));
      if (twin) { held.push({ key: p.record_key, why: `too close to ${twin.record_key} (${Math.round(jacc(twin.text, p.text) * 100)}% the same words)` }); continue; }
      out.push({ key: p.record_key, channel: ch, text: p.text, media_url: p.media_url || '', test_fail: p.test_fail === 'yes', window: win.join('-'), slot });
      break; } }
  return { go: out, held, local: `${today} ${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}` };
};
"""


def sub10(base):
    w = WF("MKT2_SUB_10", "MKT2 SUB 10 Posting Run", "SUB", SYSTEM,
           "Posts the next approved post per channel when it is inside the channel's window and past today's minute, with the "
           "gap and daily cap kept and no near copy of a recent post (held for a person). CORE SUB 69 posts and reads back "
           "(dry run in tests); the post gets its serial, link and time, or a failure alert.", folder=FOLDER, tables=["mkt_posts", "core_run_log"])
    start(w)
    code(w, "Ask for posts", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'posts', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List the posts", "CORE_SUB_63")
    code(w, "Pick what goes now", PLAN_JS + r"""
const ctx = Object.assign({}, $input.first().json); const rows = (ctx.store_result || {}).rows || [];
const plan = planRun(rows, ctx.settings.posting || {}, Date.parse(ctx.now), (ctx.settings.business || {}).timezone);
ctx.run_plan = { local: plan.local, go: plan.go.map(g => g.key), held: plan.held };
ctx._serials = Object.fromEntries(Object.keys((ctx.settings.posting || {}).windows || {}).map(ch => [ch, rows.filter(r => r.channel === ch && r.status === 'posted').length]));
delete ctx.store_result; delete ctx.store_request;
if (!plan.go.length) return [{ json: Object.assign({}, ctx, { _none: true }) }];
return plan.go.map(g => ({ json: Object.assign({}, ctx, { publish_request: { post_key: g.key, channel: g.channel, text: g.text, media_url: g.media_url, test_fail: g.test_fail } }) }));
""")
    if_(w, "Anything to post?", "={{ !$json._none }}")
    run_sub(w, "Post each one", "CORE_SUB_69", each=True)
    code(w, "Note how it went", r"""
// Posted: serial, link, time. Failed: status failed, the error, and an alert to the owner.
// A dry run outside test mode posts nothing, so it changes nothing: the post still goes out once we are live.
return $input.all().map((item) => { const ctx = item.json; const p = ctx.publish_request; const r = ctx.published || {}; const dry = !!ctx.settings.dry_run && ctx.test_mode !== true;
  const serial = (ctx._serials[p.channel] || 0) + 1;
  ctx.store_request = dry ? { action: 'find', table: 'posts', where: [{ field: 'record_key', value: '__none__' }] }
    : r.ok ? { action: 'update', table: 'posts', data: { record_key: p.post_key, status: 'posted', posted_at: ctx.now, channel_post_id: r.id || '', url: r.url || '', serial: String(serial), error: '' } }
    : { action: 'update', table: 'posts', data: { record_key: p.post_key, status: 'failed', error: (r.errors || []).join('; ').slice(0, 500), failed_at: ctx.now } };
  ctx.alert = r.ok || dry ? { skip: true } : { kind: 'info', urgent: true, title: `Post ${p.post_key} failed on ${p.channel}`, text: (r.errors || []).join('; ') + '\nFirst look at the page itself: with a slow answer the post can be there all the same. If it is not, fix it and set it back to approved.' };
  ctx.post_result = { key: p.post_key, channel: p.channel, ok: !!r.ok, dry_run: dry, error: (r.errors || []).join('; ') };
  return { json: ctx }; });
""")
    run_sub(w, "Save the result", "CORE_SUB_63", each=True)
    run_sub(w, "Tell the team", "CORE_SUB_61", each=True)
    noop(w, "Skip: nothing due", notes="Lane node: no channel is in its window, or nothing approved is due, or the gap or cap holds.")
    noop(w, "Skip: go on", notes="Lane node: carries the empty run past the posting steps.")
    code(w, "List the held posts", r"""
// Held near copies are marked once and the owner is told; posted and failed results are gathered.
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {});
ctx.results = outs.map(o => o.post_result).filter(Boolean);
const held = ctx.settings.dry_run && ctx.test_mode !== true ? [] : ((ctx.run_plan || {}).held) || [];  // a dry run marks nothing
ctx.alert = held.length ? { kind: 'info', title: `${held.length} post(s) held: too close to a recent post`, text: held.map(h => `${h.key}: ${h.why}`).join('\n') } : { skip: true };
const list = held.length ? held.map(h => ({ action: 'update', table: 'posts', data: { record_key: h.key, status: 'held_similar', error: h.why } })) : [{ action: 'find', table: 'posts', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.post_result; delete ctx.published; delete ctx.publish_request;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Mark the held posts", "CORE_SUB_63", each=True)
    code(w, "Join to one note", "return [{ json: $('List the held posts').first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'done', local: (ctx.run_plan || {}).local, posted: (ctx.results || []).filter(r => r.ok && !r.dry_run).map(r => r.key),
  would_post: (ctx.results || []).filter(r => r.ok && r.dry_run).map(r => r.key),
  failed: (ctx.results || []).filter(r => !r.ok), held: ((ctx.run_plan || {}).held || []) };
  ctx.path = `post:${ctx.result.posted.length}:${ctx.result.failed.length}`; ctx.record_id = ctx.result.local; delete ctx.alert; delete ctx.store_request; delete ctx.store_result; delete ctx._serials; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for posts", "List the posts", "Pick what goes now", "Anything to post?")
    w.link("Anything to post?", "Post each one", 0)
    w.link("Anything to post?", "Skip: nothing due", 1)
    w.chain("Post each one", "Note how it went", "Save the result", "Tell the team", "List the held posts")
    w.chain("Skip: nothing due", "Skip: go on", "List the held posts")
    w.chain("List the held posts", "Mark the held posts", "Join to one note", "Tell the owner", "Build result", "Write run log", "Return")
    w.here = {"from": "The clock asks us to look at the posts.", "job": "We post what the owner said yes to, at a good time of the day.",
              "person": ["Look which post should go out now.", "Post it, and write down that it is done.", "Tell the owner if something is wrong."],
              "back": "The result goes back: what went out, what failed, and what we held back.", "example": "One morning in April, two posts wait for LinkedIn.",
              "people": "A post only goes out if a person said yes to it before."}
    w.example = {"case": "mkt2_post", "call": 0}
    N = None
    w.step("SEE WHAT GOES OUT NOW", ["Each place has its own good hours, such as the morning for LinkedIn.", "We take the oldest post that has a yes and whose day has come.", "The settings say how many posts a day go out in each place.", "A post that is almost the same as a recent one is held back."],
           "Table mkt_posts (status approved, approved_by set). settings.posting: windows, min_gap_hours, daily_cap, similar_limit.", "logic", [["Start", "Ask for posts", "List the posts", "Pick what goes now", "Anything to post?"]],
           like="You look at the calendar to see what goes out now.", comes_in=["The clock, at {in.now|when}."], card=["Posts to send now: {out.run_plan.go|count}. Held back: {out.run_plan.held|count}.", "The post says: \"{out.publish_request.text}\""])
    w.step("POST IT", ["We send each post to its place.", "If it went out, we save the time and the link.", "If it failed, we save why, and the owner gets a message.", "In a test run nothing goes out, and the list stays as it is.", "The bottom row is for a run with nothing to post."],
           "CORE SUB 69 (settings.social, settings.dry_run), CORE SUB 63, CORE SUB 61.", "write",
           [["Post each one", "Note how it went", "Save the result", "Tell the team"], ["Skip: nothing due", N, N, "Skip: go on"]], grid=True,
           like="You put the post up and tick it in the calendar.", card=["The place: {out.post_result.channel}. Did it work? {out.post_result.ok|yesno}.", "The list now says: {rows_updated.0.changed.status}."])
    w.step("TELL ABOUT HELD POSTS", ["A post we held back is marked, so we do not look at it again.", "The owner gets one message with the reason.", "We write one line in the log book."],
           "Table mkt_posts: status held_similar. CORE SUB 61, CORE SUB 62.", "write", [["List the held posts", "Mark the held posts", "Join to one note", "Tell the owner", "Build result", "Write run log", "Return"]],
           like="You tell your boss that one post looks like an old one.", card=["Went out: {out.result.posted|count}. Failed: {out.result.failed|count}. Held back: {out.result.held|count}.", "Why it was held: {out.result.held.0.why}."])
    return w


def build_mkt2(base):
    s = settings_for(base, SYSTEM, TABLES, {}, posting=POSTING,
                     social={"facebook_page_id": "", "instagram_user_id": "", "linkedin_author": "", "gbp_location": "",
                             "_doc": "Page and account ids for live posting. Empty: live posting stays off (dry run)."})
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    every = {"make": lambda w: schedule(w, "Every 15 minutes", "*/15 * * * *", notes="Every 15 minutes; it only posts inside a channel's window."),
             "channel": "schedule", "what": "Every 15 minutes", "needs": "Nothing"}
    m1 = main("MKT2_MAIN_01", "MKT2 MAIN 01 Posting Run", SYSTEM,
              "Every 15 minutes posts the next approved post per channel inside its window (gap, daily cap and no near copies "
              "kept), saves its link and serial, and alerts the owner about any failure or held post.", FOLDER, s, "MKT2_SUB_10",
              [every], "mkt2-main01-test", "Body: {now}.",
              reader={
                  "story": {"job": "We put the posts out at the right time, so nobody has to remember.", "person": ["Look at the clock all day long.", "Ask the posting desk if something should go out now."],
                            "example": "One morning in April, two posts wait for LinkedIn.", "people": "A post only goes out if a person said yes to it before."},
                  "case": "mkt2_post", "title": "LOOK AT THE CLOCK", "desk": "Run the posting desk", "like": "You look at the clock now and then.",
                  "what": ["A clock starts this workflow many times a day.", "Most times nothing is due, and the run ends soon."], "needs": "Schedule Trigger, cron */15 * * * *.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE POSTING DESK", "like": "You ask someone to look at the calendar.",
                           "what": ["We start a note with the time and all the settings.", "The desk posts what is due.", "Its result comes back here at the end."], "card": ["Went out: {out.result.posted|count}. Failed: {out.result.failed|count}. Held back: {out.result.held|count}."]}})
    return [sub10(base), m1]
