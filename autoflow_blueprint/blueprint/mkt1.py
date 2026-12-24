"""
mkt1.py - MKT-1 Recordings into posts (TUC sheet v1, wave 4).

Expert method: a content editor listens to the whole recording and marks the moments where the speaker says one clear,
useful thing in a strong line (a number, a lesson, a mistake, a tip). They skip the welcome, sponsor reads and small talk,
and lines that would break the brand sheet. Each moment becomes one post built around the speaker's exact words with the
time it was said. The drafts pass the brand check and go to the owner; nothing is scheduled until the owner approves.
The workflow transcribes (CORE SUB 68), scores every segment by fixed rules, asks the model (CORE SUB 50) to pick the
moments, keeps only real, safe segments and fills up from the rules, then drafts, checks and asks for approval per post.
A quote is always a whole transcript segment, so it is the speaker's words by construction.
  MKT1 MAIN 01 New Recording   form (title, speaker, audio file) or the test webhook with segments -> MKT1 SUB 10
  MKT1 SUB 10 Find Moments     transcript, moments, then MKT1 SUB 11 once per moment
  MKT1 SUB 11 Draft One Post   template draft, brand check (MKT3 SUB 10), approval (CORE SUB 55), saved to mkt_posts
"""
import copy

from lib import WF, code, if_, noop, run_sub, start, form_trigger
from sysbase import settings_for, main, TZ_JS
import mkt3

SYSTEM = "MKT-1"
FOLDER = "Blueprint / MKT-1 Recordings into Posts"
TABLES = dict({"posts": "mkt_posts"}, **mkt3.TABLES)
N = None

CONTENT = {"channel": "linkedin", "per_10_min": 3, "max_per_recording": 10, "min_score": 2, "use_model": True,
           "template": "{title}\n\n\"{quote}\"\n\n- {speaker}, {recording} ({time})",
           "filler_words": ["welcome", "subscribe", "sponsor", "brought to you", "like and share", "follow us", "see you next",
                            "thanks for listening", "thank you for listening", "before we start", "quick break", "link in the description"],
           "strong_words": ["mistake", "learned", "lesson", "never", "always", "instead", "rule", "most people", "biggest", "stop",
                            "don't", "the reason", "what works", "tip", "first", "every"],
           "_doc": "channel: where the drafts go (Instagram needs an image, so it is not the default). per_10_min: moments wanted per "
                   "10 minutes; max_per_recording caps it. min_score: the weakest segment the rules may add. template: the post; "
                   "{quote} is a whole transcript segment. filler_words skip a segment; strong_words raise its score."}

SCORE_JS = r"""
// Fixed rules, the editor's first pass: a number, a lesson or contrast word, talking to 'you', a good length; filler and
// lines that would break the brand sheet are out. Score per segment.
const fmtT = (s) => { s = Math.max(0, Math.round(Number(s) || 0)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + ':' + String(m).padStart(2, '0') : String(m)) + ':' + String(x).padStart(2, '0'); };
const esc = (w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const hasWord = (t, w) => new RegExp('(^|[^a-z0-9])' + esc(String(w).toLowerCase()) + '($|[^a-z0-9])').test(String(t).toLowerCase());
const scoreSegments = (segs, C, rules) => {
  const risky = rules.filter(r => ['banned', 'claim'].includes(r.kind) && String(r.value || '').trim()).map(r => r.value);
  return segs.map((s, i) => { const t = String(s.text || '').trim(); const words = t.split(/\s+/).filter(Boolean).length;
    const filler = (C.filler_words || []).some(w => t.toLowerCase().includes(w));
    const risk = risky.filter(w => hasWord(t, w));
    let sc = 0; const why = [];
    if (/\d/.test(t) || /\b(one|two|three|four|five|six|seven|eight|nine|ten|twenty|hundred|thousand|half|twice)\b/i.test(t)) { sc += 2; why.push('number'); }
    if ((C.strong_words || []).some(w => hasWord(t, w))) { sc += 2; why.push('lesson word'); }
    if (/\byou(r)?\b/i.test(t)) { sc += 1; why.push('talks to you'); }
    if (words >= 15 && words <= 70) { sc += 1; why.push('good length'); } else if (words < 8) { sc -= 3; why.push('too short'); }
    return { n: i + 1, start: Number(s.start) || 0, time: fmtT(s.start), text: t, words, score: filler ? -9 : sc, filler, risk, why }; });
};
"""


def sub10(base):
    w = WF("MKT1_SUB_10", "MKT1 SUB 10 Find Moments", "SUB", SYSTEM,
           "Transcribes a recording (CORE SUB 68), scores every segment by fixed rules, asks the model to pick the moments "
           "(CORE SUB 50), keeps only real, safe segments and fills up from the rules, then drafts one post per moment "
           "(MKT1 SUB 11). A recording is done once.", folder=FOLDER, tables=["mkt_posts", "mkt_brand_rules", "core_run_log"])
    start(w)
    code(w, "Read the request", TZ_JS + r"""
// The form gives the file as binary; the test webhook gives segments. One recording key per recording.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const b = item.binary || {}; const k = Object.keys(b)[0];
  const title = String(r.title || r.Title || 'Recording').trim(); const key = String(r.recording_key || ('REC-' + title.toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 40) + '-' + localOf(Date.parse(ctx.now), ((ctx.settings || {}).business || {}).timezone).ymd));
  ctx.rec = { key, title, speaker: String(r.speaker || r.Speaker || '').trim() || (ctx.settings.business || {}).name || '', language: r.language || '' };
  ctx._tr = Array.isArray(r.segments) ? { segments: r.segments } : { language: ctx.rec.language };
  ctx.store_request = { action: 'find', table: 'posts', where: [{ field: 'recording_key', value: key }] };
  return { json: ctx, binary: k ? { data: b[k] } : undefined }; });
""")
    run_sub(w, "Look for old posts", "CORE_SUB_63")
    code(w, "Get ready", r"""
// A recording already turned into drafts is not done again: it skips transcription (no segments).
return $input.all().map((item) => { const ctx = item.json; ctx.rec.already = (((ctx.store_result || {}).rows) || []).length > 0;
  ctx.transcribe_request = ctx.rec.already ? { segments: [] } : ctx._tr; delete ctx._tr; delete ctx.store_result; delete ctx.store_request;
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Write down the words", "CORE_SUB_68")
    code(w, "Ask for brand rules", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'brand_rules', limit: 10000 }; return { json: ctx }; });")
    run_sub(w, "List the brand rules", "CORE_SUB_63")
    code(w, "Score each line", SCORE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const C = ctx.settings.content || {}; const T = ctx.transcript || {};
  const segs = T.ok === false ? [] : (T.segments || []); ctx._rules = ((ctx.store_result || {}).rows) || [];
  ctx._scored = scoreSegments(segs, C, ctx._rules); const minutes = Number(T.minutes) || (segs.length ? (Number(segs[segs.length - 1].end) || 0) / 60 : 0);
  ctx._want = Math.min(Number(C.max_per_recording || 10), Math.max(1, Math.ceil(minutes / 10 * Number(C.per_10_min || 3))));
  ctx._minutes = Math.round(minutes * 10) / 10;
  ctx.want_model = !!C.use_model && ctx._scored.length > 0;
  if (ctx.want_model) ctx.llm_request = { json: true, max_tokens: 60 + 30 * ctx._want, temperature: 0,
    system: 'You are a social media editor. You pick moments from a transcript. You never invent words.',
    user: `Transcript of "${ctx.rec.title}" by ${ctx.rec.speaker}, in numbered segments:\n` + ctx._scored.map(s => `[${s.n}] (${s.time}) ${s.text.slice(0, 220)}`).join('\n') +
      `\n\nPick the ${ctx._want} best moments for posts. A good moment says one clear, useful thing in a strong line: a lesson, a number, a mistake or a tip. Skip greetings, sponsor reads and small talk.\n` +
      `Return JSON {"moments": [{"n": segment number, "title": "a 4 to 9 word headline in plain words"}]}` };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    if_(w, "Do we ask the AI?", "={{ $json.want_model }}")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    noop(w, "Skip: rules only", notes="Lane node: settings.content.use_model is off, or there is no transcript.")
    code(w, "Pick the moments", TZ_JS + r"""
// The model's picks count only when the segment exists, is not filler, breaks no brand rule, scores at least 0 and is not
// next to another pick. Then the rules fill up to the wanted number with segments at min_score or more.
const ctx = Object.assign({}, $input.first().json); const C = ctx.settings.content || {}; const S = ctx._scored || [];
const ok = (s) => s && !s.filler && !s.risk.length && s.score >= 0; const taken = [];
const near = (n) => taken.some(t => Math.abs(t.n - n) <= 1);
const cleanTitle = (t, s) => { t = String(t || '').replace(/["“”]/g, '').trim(); const w = t.split(/\s+/).filter(Boolean).length;
  const risky = (ctx._rules || []).filter(r => ['banned', 'claim'].includes(r.kind)).some(r => new RegExp('\\b' + String(r.value).toLowerCase() + '\\b').test(t.toLowerCase()));
  if (w >= 3 && w <= 12 && !risky) return t; const first = s.text.split(/[.!?]/)[0].split(/\s+/).slice(0, 9).join(' '); return first.charAt(0).toUpperCase() + first.slice(1); };
let dropped = 0;
for (const m of ((((ctx.llm || {}).data) || {}).moments) || []) { const s = S.find(x => x.n === Number(m.n));
  if (!ok(s) || near(s.n) || taken.length >= ctx._want) { dropped++; continue; } taken.push(Object.assign({}, s, { title: cleanTitle(m.title, s), by: 'model' })); }
for (const s of S.filter(x => ok(x) && x.score >= Number(C.min_score || 2)).sort((a, b) => b.score - a.score || a.n - b.n)) {
  if (taken.length >= ctx._want) break; if (near(s.n)) continue; taken.push(Object.assign({}, s, { title: cleanTitle('', s), by: 'rules' })); }
taken.sort((a, b) => a.n - b.n);
ctx.moments = taken.map(t => ({ n: t.n, time: t.time, title: t.title, quote: t.text, score: t.score, by: t.by }));
ctx.moments_dropped = dropped; ctx.risky_skipped = S.filter(s => s.risk.length).map(s => s.n);
delete ctx.llm; delete ctx.llm_request; delete ctx._scored; delete ctx._rules;
if (!taken.length) return [{ json: Object.assign({}, ctx, { _none: true }) }];
const day = (k) => localOf(Date.parse(ctx.now) + (k + 1) * 864e5, ((ctx.settings || {}).business || {}).timezone).ymd;
return taken.map((t, k) => ({ json: Object.assign({}, ctx, { moment: { n: t.n, time: t.time, title: t.title, quote: t.text, by: t.by, plan_date: day(k) } }) }));
""")
    if_(w, "Did we find any?", "={{ !$json._none }}")
    run_sub(w, "Draft each post", "MKT1_SUB_11", each=True)
    noop(w, "Skip: no moments", notes="Lane node: already done, no transcript, or no segment good enough.")
    code(w, "Build result", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {}); const T = ctx.transcript || {};
const drafts = outs.map(o => o.post_saved).filter(Boolean);
ctx.result = { status: ctx.rec.already ? 'already done' : T.ok === false ? 'not transcribed' : drafts.length ? 'drafted' : 'no moments', error: T.error || '',
  recording_key: ctx.rec.key, minutes: ctx._minutes || 0, wanted: ctx._want || 0, moments: ctx.moments || [], moments_dropped: ctx.moments_dropped || 0,
  risky_skipped: ctx.risky_skipped || [], drafts, ideas_per_10_min: ctx._minutes ? Math.round(drafts.length / ctx._minutes * 100) / 10 : 0 };
ctx.path = 'moments:' + ctx.result.status; ctx.record_id = ctx.rec.key;
// Someone sent a recording and waits for posts. When none come, they must hear why.
const why = { 'not transcribed': `We could not write down the words. ${T.error || 'The tool did not answer.'} Please check the file and send it again.`,
  'no moments': 'We found no line that is good enough for a post.', 'already done': 'This recording was done today already, so we made no new posts.' }[ctx.result.status];
ctx.alert = why ? { kind: 'info', title: `No posts from "${ctx.rec.title}"`, text: why } : { skip: true };
for (const k of ['moment', 'post_saved', 'brand_check', 'brand_request', 'brand_issues', 'approval', 'draft', 'outbound', '_none']) delete ctx[k];
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the request", "Look for old posts", "Get ready", "Write down the words", "Ask for brand rules", "List the brand rules", "Score each line", "Do we ask the AI?")
    w.link("Do we ask the AI?", "Ask the AI", 0)
    w.link("Do we ask the AI?", "Skip: rules only", 1)
    w.link("Ask the AI", "Pick the moments")
    w.link("Skip: rules only", "Pick the moments")
    w.chain("Pick the moments", "Did we find any?")
    w.link("Did we find any?", "Draft each post", 0)
    w.link("Did we find any?", "Skip: no moments", 1)
    w.link("Draft each post", "Build result")
    w.link("Skip: no moments", "Build result")
    w.chain("Build result", "Tell the owner", "Write run log", "Return")
    w.here = {"from": "Someone gives us a recording of a talk.", "job": "We find the best lines in the talk, and make a post from each.",
              "person": ["Write down what the speaker says, with the time.", "Mark the lines that teach something.", "Make one post from each line."],
              "back": "The result goes back: the lines we picked, and the posts we made.", "example": "Meera gives a talk about starting a home store.",
              "people": "The owner says yes or no to each post. Nothing goes out from here."}
    w.example = {"case": "mkt1_talk", "call": 0}
    N = None
    w.step("WRITE DOWN THE TALK", ["We look if this talk was done today already, so we do not do it twice.", "A tool listens to the talk and writes down the words.", "Each line gets the time at which it was said."],
           "Table mkt_posts (recording_key), settings.transcribe.url. CORE SUB 68.", "input", [["Start", "Read the request", "Look for old posts", "Get ready", "Write down the words"]],
           like="You play the talk and write down each line.", comes_in=["A recording with the name \"{in.raw.Title}\", by {in.raw.Speaker}."], card=["Lines written down: {out.transcript.segments|count}, from {out.transcript.minutes} minutes.", "The first line: \"{out.transcript.segments.0.text}\""])
    w.step("PICK THE BEST MOMENTS", ["Each line gets points: for a number, a lesson, or a good length.", "Hello, goodbye and ads are left out.", "Then the AI picks the best lines, and gives each a title.", "We refuse a line that is not in the talk or breaks a brand rule.", "If there are too few, we add the lines with the most points."],
           "settings.content (per_10_min, min_score, filler_words, strong_words, use_model). Table mkt_brand_rules. CORE SUB 50.", "model",
           [["Ask for brand rules", "List the brand rules", "Score each line", "Do we ask the AI?", "Ask the AI", "Pick the moments"], [N, N, N, N, "Skip: rules only", N]], grid=True,
           like="You take a pen and mark the lines worth sharing.", card=["Lines picked: {out.moments|count}. Left out for a brand rule: {out.risky_skipped|count}.", "The first, at {out.moment.time}: \"{out.moment.quote}\"", "Its title: {out.moment.title}."])
    w.step("MAKE THE POSTS", ["Each line becomes one post, and the owner gets a card for each.", "Each post gets its own day, from tomorrow on.", "If there is no good line, or no words, the owner hears why."],
           "MKT1 SUB 11 once per moment, CORE SUB 61, CORE SUB 62.", "write", [["Did we find any?", "Draft each post", "Build result", "Tell the owner", "Write run log", "Return"], [N, "Skip: no moments", N, N, N, N]], grid=True,
           like="You write one post for each line you marked.", card=["Posts made: {out.result.drafts|count}.", "The first one: {out.result.drafts.0.title}. The owner said: {out.result.drafts.0.decision}."])
    return w


def sub11(base):
    w = WF("MKT1_SUB_11", "MKT1 SUB 11 Draft One Post", "SUB", SYSTEM,
           "One moment into one post: the owner's template around the speaker's exact words and time, the brand check "
           "(MKT3 SUB 10), the owner's approval (CORE SUB 55, with any brand issues on the card), saved to mkt_posts as "
           "approved or rejected. Never posts.", folder=FOLDER, tables=["mkt_posts", "mkt_checks"])
    start(w)
    code(w, "Write the draft", r"""
return $input.all().map((item) => { const ctx = item.json; const C = ctx.settings.content || {}; const m = ctx.moment;
  const text = String(C.template || '{title}\n\n"{quote}"').replace('{title}', m.title).replace('{quote}', m.quote).replace('{speaker}', ctx.rec.speaker)
    .replace('{recording}', ctx.rec.title).replace('{time}', m.time);
  ctx.post_draft = { key: `${ctx.rec.key}-${m.n}`, channel: C.channel || 'linkedin', text };
  ctx.brand_request = { draft_key: ctx.post_draft.key, channel: ctx.post_draft.channel, text };
  return { json: ctx }; });
""")
    run_sub(w, "Check the brand rules", "MKT3_SUB_10")
    code(w, "Prepare the question", r"""
return $input.all().map((item) => { const ctx = item.json; const bc = ctx.brand_check || {};
  ctx.draft = { text: ctx.post_draft.text, needs_approval: true, risk_flags: ['post from a recording', `quote at ${ctx.moment.time}`]
    .concat((bc.issues || []).map(i => `brand: ${i.kind} "${i.quote}" -> ${i.fix}`)) };
  ctx.outbound = { channel: 'none', to: ((ctx.settings.approval || {}).approver) || 'owner' }; return { json: ctx }; });
""")
    run_sub(w, "Ask the owner", "CORE_SUB_55")
    code(w, "List what to save", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {}; const bc = ctx.brand_check || {}; const ok = a.decision === 'approved';
  ctx.store_request = { action: 'insert', table: 'posts', data: { record_key: ctx.post_draft.key, recording_key: ctx.rec.key, idea: ctx.moment.title, channel: ctx.post_draft.channel,
    text: a.final_text || ctx.post_draft.text, media_url: '', quote: ctx.moment.quote, timestamp: ctx.moment.time, status: ok ? 'approved' : a.decision === 'timed_out' ? 'waiting' : 'rejected',
    approved_by: ok ? (a.by || 'owner') : '', plan_date: ctx.moment.plan_date, brand_result: bc.result || '', created_at: ctx.now } };
  ctx.post_saved = { key: ctx.post_draft.key, n: ctx.moment.n, time: ctx.moment.time, title: ctx.moment.title, quote: ctx.moment.quote, by: ctx.moment.by,
    text: ctx.post_draft.text, brand: bc.result || '', brand_issues: bc.issues || [], decision: a.decision || '' };
  ctx.alert = a.decision === 'timed_out' ? { kind: 'info', title: 'No answer about a post', text: `"${ctx.moment.title}" is saved, but it will not go out. To use it, open the post list, set its status to approved, and write your name in approved_by.` } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Save the post", "CORE_SUB_63")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });", notes="Ending. ctx.post_saved.")
    w.chain("Start", "Write the draft", "Check the brand rules", "Prepare the question", "Ask the owner", "List what to save", "Save the post", "Tell the owner", "Return")
    w.here = {"from": "The talk desk gives us one good line from a talk.", "job": "We make one post from it, and ask the owner.",
              "person": ["Put the line in a post, with the name and the time.", "Check it against the brand rules.", "Ask the owner, and save the post."],
              "back": "The result goes back: the post, and what the owner said.", "example": "A line from the talk by Meera becomes a post.", "people": "The owner says yes or no to each post. Nothing goes out from here."}
    w.example = {"case": "mkt1_talk", "call": 0}
    w.step("WRITE THE POST", ["The post has a title, the exact words, the name and the time.", "We do not change the words of the speaker.", "Then we check it against the brand rules."],
           "settings.content.template, settings.content.channel. MKT3 SUB 10 (brand check).", "logic", [["Start", "Write the draft", "Check the brand rules"]],
           like="You copy the line onto a card, word for word.", comes_in=["A line from the talk, said at {in.moment.time}."], card=["The post starts: \"{out.post_draft.text|line:1}\"", "It is for {out.post_draft.channel}. Brand check: {out.brand_check.result|say:pass=nothing to fix;*=something to fix}."])
    w.step("ASK THE OWNER AND SAVE IT", ["The owner sees the post, and each brand problem next to it.", "The owner can say yes, say no, or change the words.", "We save the post with the answer and a day to post it.", "Another workflow posts it later, but only after a yes.", "With no answer, the post stays in the list, and the owner hears it."],
           "CORE SUB 55 (approval), CORE SUB 61 (alert). Table mkt_posts: status approved, rejected or waiting.", "write", [["Prepare the question", "Ask the owner", "List what to save", "Save the post", "Tell the owner", "Return"]],
           like="You show the card to your boss, and put it in the folder.", card=["The answer: {out.post_saved.decision}.", "Saved for {rows_added.0.row.plan_date|day}, as: {rows_added.0.row.status}."])
    return w


def build_mkt1(base):
    s = settings_for(base, SYSTEM, TABLES, {}, content=copy.deepcopy(CONTENT), brand=dict(copy.deepcopy(mkt3.BRAND), use_model=False))
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    s["ai"] = dict(s.get("ai") or {}, timeout_ms=240000)
    form = {"make": lambda w: form_trigger(w, "Recording form", "mkt1-recording", "Turn a recording into posts",
                                           "Upload a talk, podcast or video. You get draft posts to approve; nothing is posted.",
                                           [{"fieldLabel": "Title", "requiredField": True}, {"fieldLabel": "Speaker", "requiredField": True},
                                            {"fieldLabel": "Recording", "fieldType": "file", "requiredField": True, "acceptFileTypes": ".mp3,.m4a,.wav,.mp4,.ogg"}]),
            "channel": "form", "what": "The owner uploads a recording", "needs": "settings.transcribe.url (a local Whisper, needs a yes)"}
    m1 = main("MKT1_MAIN_01", "MKT1 MAIN 01 New Recording", SYSTEM,
              "Turns an uploaded talk, podcast or video into draft posts: the best moments in the speaker's exact words with the "
              "time, each brand-checked and sent to the owner to approve. Nothing is posted.",
              FOLDER, s, "MKT1_SUB_10", [form], "mkt1-main01-test", "Body: {recording_key, title, speaker, segments: [{start, end, text}], now}.",
              reader={
                  "story": {"job": "We turn a recorded talk into a few short posts.", "person": ["Take the recording from the owner.", "Ask the talk desk to find the best lines and make posts."],
                            "example": "Meera gives a talk about starting a home store.", "people": "The owner says yes or no to each post. Nothing goes out from here."},
                  "case": "mkt1_talk", "title": "TAKE THE RECORDING", "desk": "Run the talk desk", "like": "You get a recording from your boss.",
                  "what": ["The owner fills in a form and adds the sound or video file.", "The form also asks for a title and the name of the speaker."], "needs": "Form Trigger, path mkt1-recording. settings.transcribe.url (a local Whisper).",
                  "comes_in": ["A form with the title \"{in.Title}\"."], "card": ["The form goes on as it came, with the file {out.Recording.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE TALK DESK", "like": "You pass the recording to the person who writes posts.",
                           "what": ["We start a note with the file and all the settings.", "The desk picks the best lines and makes the posts.", "Its result comes back here at the end."], "card": ["Posts made: {out.result.drafts|count}. The first one: {out.result.drafts.0.title}."]}})
    return [sub10(base), sub11(base), m1]
