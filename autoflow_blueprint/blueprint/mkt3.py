"""
mkt3.py - MKT-3 Brand check on every draft (TUC sheet v1, wave 4).

Expert method: a brand editor checks every draft against a written list: the voice (a few tone words), banned words,
lines that must be there, claims that need proof ("best", "guaranteed", health or money promises), names and spellings,
link and hashtag limits, length per channel, and alt text for images. They return exact fixes ("change X to Y"), never
"make it better". In regulated trades they are strictest about claims.
The workflow checks and suggests fixes; a person accepts or rejects them. The check never publishes.
Fixed rules first (the brand sheet table, plus shouting and exclamation marks). The model (CORE SUB 50) is asked about
tone and claims only when settings.brand.use_model is on, and every word it flags must be in the draft.
  MKT3 SUB 10 Check Draft   called by MKT-1, MKT-4 and any public draft: { brand_request: { draft_key, channel, text, has_image, alt_text } }
  MKT3 MAIN 01 Check        a form (paste a draft) or the test webhook -> MKT3 SUB 10
"""
from lib import WF, code, if_, noop, run_sub, start, form_trigger
from sysbase import settings_for, main

SYSTEM = "MKT-3"
FOLDER = "Blueprint / MKT-3 Brand Check"
TABLES = {"brand_rules": "mkt_brand_rules", "checks": "mkt_checks"}
N = None

BRAND = {
    "tone_words": ["warm", "plain", "confident", "no hype"], "regulated": False, "use_model": True, "shout_min_words": 2,
    "acronyms": ["GST", "PDF", "FAQ", "UPI", "COD", "EMI", "AC", "LED", "SEO", "ROI", "DIY", "USA", "UK", "OK", "T&C"],
    "_doc": "tone_words: the voice. The brand sheet (table mkt_brand_rules) holds banned words, required lines, claims, "
            "names, limits per channel. use_model: also ask the model about tone and claims (every flagged word must be in "
            "the draft). regulated: health, finance or law: every claim word is flagged.",
}

CHECK_JS = r"""
const esc = (x) => String(x).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const findWord = (text, phrase) => { const m = new RegExp('(^|[^A-Za-z0-9])(' + esc(phrase) + ')(?=$|[^A-Za-z0-9])', 'i').exec(text); return m ? m[2] : ''; };
const checkDraft = (d, rules, B) => {
  const text = String(d.text || ''); const ch = String(d.channel || '').toLowerCase(); const issues = [];
  const mine = rules.filter(r => !r.channel || r.channel === 'all' || String(r.channel).toLowerCase() === ch);
  const num = (k) => { const r = mine.find(x => x.kind === k); return r ? Number(r.value) : null; };
  for (const r of mine) {
    if (['banned', 'claim', 'tone'].includes(r.kind)) { const q = findWord(text, r.value); if (q) issues.push({ kind: r.kind === 'banned' ? 'banned word' : r.kind, quote: q, fix: r.fix || `remove "${q}"`, by: 'rule' }); }
    else if (r.kind === 'required') { if (!text.toLowerCase().includes(String(r.value).toLowerCase())) issues.push({ kind: 'required line', quote: '', fix: `add "${r.value}"`, by: 'rule' }); }
    else if (r.kind === 'name') { const [wrong, right] = String(r.value).split('=>').map(x => x.trim()); const re = new RegExp('(^|[^A-Za-z0-9])(' + esc(wrong) + ')(?=$|[^A-Za-z0-9])');
      const m = re.exec(text); if (m && m[2] !== right) issues.push({ kind: 'name spelling', quote: m[2], fix: `change "${m[2]}" to "${right}"`, by: 'rule' }); } }
  const maxLen = num('max_length'); if (maxLen && text.length > maxLen) issues.push({ kind: 'length', quote: '', fix: `cut ${text.length - maxLen} characters (limit ${maxLen} for ${ch})`, by: 'rule' });
  const links = text.match(/https?:\/\/\S+|www\.\S+/gi) || []; const maxL = num('max_links'); if (maxL != null && links.length > maxL) issues.push({ kind: 'links', quote: links[links.length - 1], fix: `keep at most ${maxL} link(s)`, by: 'rule' });
  const tags = text.match(/#[A-Za-z0-9_]+/g) || []; const maxH = num('max_hashtags'); if (maxH != null && tags.length > maxH) issues.push({ kind: 'hashtags', quote: tags.slice(maxH).join(' '), fix: `keep at most ${maxH} hashtags`, by: 'rule' });
  if (mine.some(r => r.kind === 'alt_text') && d.has_image && !String(d.alt_text || '').trim()) issues.push({ kind: 'alt text', quote: '', fix: 'add alt text for the image', by: 'rule' });
  const ac = new Set((B.acronyms || []).map(x => x.toUpperCase()));
  const caps = (text.match(/\b[A-Z]{4,}\b/g) || []).filter(w => !ac.has(w) && !/^#/.test(w));
  if (caps.length >= Number(B.shout_min_words || 2)) issues.push({ kind: 'tone', quote: caps.slice(0, 3).join(' '), fix: 'write these words in normal case', by: 'rule' });
  const bangs = text.match(/!{2,}/); if (bangs || (text.match(/!/g) || []).length >= 3) issues.push({ kind: 'tone', quote: bangs ? bangs[0] : '!', fix: 'use at most one exclamation mark', by: 'rule' });
  return issues;
};
const inDraft = (q, text) => { const n = (x) => String(x || '').toLowerCase().replace(/\s+/g, ' ').trim(); return n(q).length >= 3 && n(text).includes(n(q)); };
"""


def sub10(base):
    w = WF("MKT3_SUB_10", "MKT3 SUB 10 Check Draft", "SUB", SYSTEM,
           "Checks one draft against the brand sheet: banned words, required lines, claims, names, length, links, hashtags, alt "
           "text, shouting and exclamation marks; optionally the model on tone and claims (its flags must quote the draft). "
           "Returns pass or issues, each with the quoted words and an exact fix. Never publishes.",
           folder=FOLDER, tables=["mkt_brand_rules", "mkt_checks"])
    start(w)
    code(w, "Ask for the rules", r"""
// Callers set ctx.brand_request; the MAIN gives it in raw (test webhook) or as the form's Channel and Draft.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.brand_request = ctx.brand_request || r.brand_request || { draft_key: 'form', channel: String(r.Channel || r.channel || ''), text: String(r.Draft || r.text || '') };
  ctx.store_request = { action: 'list', table: 'brand_rules', limit: 10000 }; return { json: ctx }; });
""")
    run_sub(w, "Open the sheet", "CORE_SUB_63")
    code(w, "Check the draft", CHECK_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.settings.brand || {}; const d = ctx.brand_request || {};
  const rules = (ctx.store_result || {}).rows || []; ctx._rules_count = rules.length;
  ctx.brand_issues = checkDraft(d, rules, B);
  const toneHit = ctx.brand_issues.some(i => ['tone', 'claim'].includes(i.kind));
  ctx.brand_model = !!B.use_model && !toneHit && String(d.text || '').length > 20;
  if (ctx.brand_model) ctx.llm_request = { json: true, max_tokens: 200, temperature: 0,
    system: 'You are a strict brand editor. You only quote words that are in the draft.',
    user: `Brand voice: ${(B.tone_words || []).join(', ')}.${B.regulated ? ' This is a regulated trade: any promise of results is a claim.' : ''}\n\nDraft:\n'''${String(d.text).slice(0, 2500)}'''\n\n` +
      `List only clear problems: words that break the voice (hype, slang, pressure) or an unproven claim (best, guaranteed, cures, sure returns). If there are none, return an empty list.\n` +
      `Return JSON {"issues": [{"kind": "tone" or "claim", "quote": "exact words from the draft", "fix": "the replacement"}]}` };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    if_(w, "Do we ask the AI?", "={{ $json.brand_model }}")
    noop(w, "Skip: rules are enough", notes="Lane node: the model is off, or the rules already found a tone or claim problem.")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    code(w, "Join what we found", CHECK_JS + r"""
// A model flag counts only if its quote is in the draft. The result is pass, or the issues with their exact fixes.
return $input.all().map((item) => { const ctx = item.json; const d = ctx.brand_request || {}; let dropped = 0;
  for (const i of ((((ctx.llm || {}).data) || {}).issues) || []) { if (inDraft(i.quote, d.text) && ['tone', 'claim'].includes(i.kind)) ctx.brand_issues.push({ kind: i.kind, quote: String(i.quote).slice(0, 120), fix: String(i.fix || '').slice(0, 160), by: 'model' }); else dropped++; }
  ctx.brand_check = { result: ctx.brand_issues.length ? 'issues' : 'pass', issues: ctx.brand_issues, model_dropped: dropped, model_used: !!ctx.brand_model };
  ctx.store_request = { action: 'insert', table: 'checks', data: { record_key: `${d.draft_key || 'draft'}-${String(ctx.now || '').replace(/[^0-9]/g, '').slice(0, 14)}`, draft_key: d.draft_key || '',
    channel: d.channel || '', result: ctx.brand_check.result, issues: JSON.stringify(ctx.brand_issues).slice(0, 4000), checked_at: ctx.now } };
  delete ctx.llm; delete ctx.llm_request; delete ctx.brand_issues; delete ctx.brand_model; return { json: ctx }; });
""")
    run_sub(w, "Save the check", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; ctx.result = Object.assign({ status: 'checked' }, ctx.brand_check); delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });",
         notes="Ending. ctx.brand_check (and ctx.result): result, issues [{kind, quote, fix, by}].")
    w.chain("Start", "Ask for the rules", "Open the sheet", "Check the draft", "Do we ask the AI?")
    w.link("Do we ask the AI?", "Ask the AI", 0)
    w.link("Do we ask the AI?", "Skip: rules are enough", 1)
    w.link("Ask the AI", "Join what we found")
    w.link("Skip: rules are enough", "Join what we found")
    w.chain("Join what we found", "Save the check", "Return")
    w.here = {"from": "Someone has a draft, or another workflow made one.", "job": "We read the draft, and list what does not fit the brand.",
              "person": ["Read the draft with the brand rules next to you.", "Mark each problem, and say how to fix it."],
              "back": "The result goes back: all is well, or a list of problems and fixes.", "example": "Someone wants to post a text about cotton sheets on LinkedIn.",
              "people": "A person makes the changes. This workflow only points at them, and never posts."}
    w.example = {"case": "mkt3_check", "call": 0}
    N = None
    w.step("CHECK THE FIXED RULES", ["The brand sheet has words we never use, and lines that must be there.", "We also check names, length, links and tags.", "Many capital letters or many exclamation marks are a problem too.", "For each problem we note the words and the fix."],
           "Table mkt_brand_rules, settings.brand (acronyms, shout_min_words).", "logic", [["Start", "Ask for the rules", "Open the sheet", "Check the draft"]],
           like="You read the draft and tick off a list.", comes_in=["A draft for {in.raw.Channel}."], card=["Problems found by the fixed rules: {out.brand_issues|count}.", "Do we ask the AI too? {out.brand_model|yesno}."])
    w.step("ASK THE AI, LIST THE FIXES", ["The AI looks for a wrong tone, or a promise with no proof.", "It must show the exact words, and we check that they are in the draft.", "If the rules found such a problem already, we do not ask the AI.", "At the end we save the list of problems."],
           "settings.brand.use_model, tone_words. CORE SUB 50. Table mkt_checks.", "model", [["Do we ask the AI?", "Ask the AI", "Join what we found", "Save the check", "Return"], [N, "Skip: rules are enough", N, N, N]], grid=True,
           like="You ask a friend how the text sounds.", card=["Problems in all: {out.result.issues|count}.", "The first: the words \"{out.result.issues.0.quote}\". The fix: {out.result.issues.0.fix}."])
    return w


def build_mkt3(base):
    s = settings_for(base, SYSTEM, TABLES, {}, brand=BRAND)
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    form = {"make": lambda w: form_trigger(w, "Check a draft form", "mkt3-check", "Brand check", "Paste a draft to check it against the brand sheet.",
                                           [{"fieldLabel": "Channel", "requiredField": True, "placeholder": "instagram, linkedin, email, gbp"},
                                            {"fieldLabel": "Draft", "fieldType": "textarea", "requiredField": True}]),
            "channel": "form", "what": "Someone pastes a draft", "needs": "Table mkt_brand_rules"}
    m1 = main("MKT3_MAIN_01", "MKT3 MAIN 01 Check", SYSTEM, "Checks a pasted draft against the brand sheet and returns exact fixes. Never publishes.",
              FOLDER, s, "MKT3_SUB_10", [form], "mkt3-main01-test", "Body: {brand_request: {draft_key, channel, text, has_image, alt_text}, now}.",
              reader={
                  "story": {"job": "We check a draft before it goes out, so it fits the brand.", "person": ["Take the draft from the person who wrote it.", "Ask the brand desk to check it."],
                            "example": "Someone wants to post a text about cotton sheets on LinkedIn.", "people": "A person makes the changes. This workflow only points at them, and never posts."},
                  "case": "mkt3_check", "title": "TAKE THE DRAFT", "desk": "Run the brand desk", "like": "You hear a friend ask: can you read this for me?",
                  "what": ["A person puts the text in a form, and says where it will go.", "The form does not show the result, which is only in our list of checks."], "needs": "Form Trigger, path mkt3-check. Table mkt_checks.",
                  "comes_in": ["A draft for {in.Channel}. It starts: \"{in.Draft|sentence}\""], "card": ["The form goes on as it came, for {out.Channel}."],
                  "hand": {"title": "HAND OVER TO THE BRAND DESK", "like": "You pass the text to the person who knows the brand.",
                           "what": ["We start a note with the draft and all the settings.", "The desk lists what to fix.", "Its result comes back here at the end."], "card": ["Problems: {out.result.issues|count}. The first fix: {out.result.issues.0.fix}."]}})
    return [sub10(base), m1]
