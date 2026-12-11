"""
sal4.py - SAL-4 Quotes and proposals (TUC sheet v1, wave 3).

Expert method: an estimator confirms the scope and the quantities, then prices only from the price list: minimum
quantities and charges, bundle prices, a rush fee, travel, GST at each item's rate, rounding, a validity date and the
terms. They check the margin; a discount above a set limit needs the owner. The quote goes out on the letterhead with
one clear next step (accept) and a version number, so a revised quote never gets mixed up with the first.
The workflow prices, totals, lays out and tracks; a person approves every quote. An item that is not on the price list
stops the quote and the owner is told which one: nothing is guessed.
  SAL4 MAIN 01 Make Quote    owner form (or the test webhook) -> SAL4 SUB 10
  SAL4 MAIN 02 Accept        the customer's accept form (one-time token) -> SAL4 SUB 11: quote accepted, lead becomes a
                             customer, an invoice row for Finance (to issue), OPS-2 onboarding starts (OPS2 SUB 10)
  SAL4 MAIN 03 View Quote    the quote page behind the link in the message -> SAL4 SUB 12
Money: all sums are worked in paise (whole numbers), so totals are exact. Tables: sal_price_list, sal_quotes.
"""
import copy

from lib import WF, code, if_, noop, run_sub, start, form_trigger, token, webhook
from sysbase import settings_for, main
import ops2

SYSTEM = "SAL-4"
FOLDER = "Blueprint / SAL-4 Quotes and Proposals"
TABLES = dict({"price_list": "sal_price_list", "quotes": "sal_quotes", "leads": "sal_leads", "invoices": "fin_invoices"}, **ops2.TABLES)
N = None

QUOTES = {
    "discount_limit_pct": 10, "min_margin_pct": 35, "validity_days": 15, "rush_pct": 20, "free_km": 10, "per_km": 12,
    "advance_pct": 50, "business_state": "Maharashtra", "owner": "Satvik", "desk": "Anita",
    "terms": "50% advance to start, the balance on delivery. Prices in rupees. GST as shown. Valid until the date above.",
    "_doc": "discount_limit_pct: a bigger discount waits for the owner. min_margin_pct: a lower margin is flagged to the "
            "approver. rush_pct: added on the work after discount. Travel: per_km beyond free_km. All fees carry 18% GST.",
}

TEMPLATES = {
    "sal4_quote": "Hi {name},\n\nThank you for your time. Here is our quote {quote_no} (version {version}) for {service}: Rs {total} including GST, valid until {valid_until}.\n\nSee the quote: {view_link}\n\nTo go ahead, accept it here: {accept_link}{pay_line}\n\n{signature}",
    "sal4_quote_subject": "Quote {quote_no} for {service}",
}

DOC_TEMPLATE = (
    "<h2>Quotation {quote_no} &middot; version {version}</h2>"
    "<p>Date: {date}<br>Valid until: {valid_until}</p>"
    "<p><b>For:</b> {customer}<br>{service}</p>"
    "{{lines}}"
    "<table class=\"totals\"><tr><td>Work before discount</td><td class=\"num\">{subtotal}</td></tr>"
    "<tr><td>Discount</td><td class=\"num\">{discount}</td></tr><tr><td>Fees</td><td class=\"num\">{fees}</td></tr>"
    "<tr><td>Taxable value</td><td class=\"num\">{taxable}</td></tr><tr><td>{tax_label}</td><td class=\"num\">{tax}</td></tr>"
    "<tr><td>Round off</td><td class=\"num\">{round_off}</td></tr><tr><td><b>Total</b></td><td class=\"num\"><b>Rs {total}</b></td></tr></table>"
    "<p class=\"small\">{terms}</p>"
)

PRICE_JS = r"""
// Everything in paise (whole numbers). Half a paisa rounds up.
const P = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.\-]/g, '')); return isFinite(n) ? Math.round(n * 100) : 0; };
const pct = (p, r) => Math.round(p * Number(r) / 100);
const rs = (p) => (p / 100).toFixed(2);
const inr = (p) => { const neg = p < 0; let [w, f] = (Math.abs(p) / 100).toFixed(2).split('.'); if (w.length > 3) { let h = w.slice(0, -3); const t = w.slice(-3); const parts = []; while (h.length > 2) { parts.unshift(h.slice(-2)); h = h.slice(0, -2); } if (h) parts.unshift(h); w = parts.join(',') + ',' + t; } return (neg ? '-' : '') + w + '.' + f; };
const priceQuote = (req, list, Q) => {
  const find = (n) => { n = String(n || '').trim().toLowerCase(); return list.find(i => String(i.record_key).toLowerCase() === n || String(i.name).toLowerCase() === n); };
  const missing = [], work = [];
  for (const it of req.items || []) { const L = find(it.item); if (!L) { missing.push(String(it.item)); continue; }
    let qty = Math.max(0, Math.round(Number(it.qty || 1))); const notes = [];
    const minq = Number(L.min_qty || 0); if (minq && qty < minq) { notes.push(`minimum ${minq} ${L.unit}`); qty = minq; }
    const price = P(L.price); const bq = Number(L.bundle_qty || 0), bp = P(L.bundle_price); let amount;
    if (bq > 1 && bp > 0 && qty >= bq) { amount = Math.floor(qty / bq) * bp + (qty % bq) * price; notes.push(`${Math.floor(qty / bq)} x bundle of ${bq} at Rs ${rs(bp)}`); }
    else amount = qty * price;
    const minc = P(L.min_charge); if (minc && amount < minc) { amount = minc; notes.push(`minimum charge Rs ${rs(minc)}`); }
    work.push({ item: L.name, key: L.record_key, unit: L.unit, qty, rate: price, amount, tax_rate: Number(L.tax_rate || 18), cost: L.cost !== '' && L.cost != null ? qty * P(L.cost) : null, note: notes.join('; ') }); }
  if (missing.length || !work.length) return { ok: false, missing: missing.length ? missing : ['no items'] };
  const d = Number(req.discount_pct || 0);
  work.forEach(l => { l.discount = pct(l.amount, d); l.taxable = l.amount - l.discount; });
  const fees = []; const workTaxable = work.reduce((a, l) => a + l.taxable, 0);
  if (req.rush && Number(Q.rush_pct)) { const a = pct(workTaxable, Q.rush_pct); fees.push({ item: 'Rush delivery', key: 'rush', unit: 'fee', qty: 1, rate: a, amount: a, discount: 0, taxable: a, tax_rate: 18, cost: 0, note: `${Q.rush_pct}% of the work` }); }
  const km = Math.round(Number(req.travel_km || 0)) - Number(Q.free_km || 0);
  if (km > 0) { const a = km * P(Q.per_km); fees.push({ item: 'Travel', key: 'travel', unit: 'km', qty: km, rate: P(Q.per_km), amount: a, discount: 0, taxable: a, tax_rate: 18, cost: a, note: `beyond ${Q.free_km} km` }); }
  const lines = work.concat(fees); const inter = String(req.customer_state || Q.business_state).toLowerCase() !== String(Q.business_state).toLowerCase();
  lines.forEach(l => { l.tax = pct(l.taxable, l.tax_rate); if (inter) { l.igst = l.tax; l.cgst = 0; l.sgst = 0; } else { l.cgst = Math.round(l.tax / 2); l.sgst = l.tax - l.cgst; l.igst = 0; } });
  const sum = (k, arr) => (arr || lines).reduce((a, l) => a + l[k], 0);
  const t = { subtotal: sum('amount', work), discount: sum('discount', work), fees: sum('amount', fees), taxable: sum('taxable'), tax: sum('tax'), cgst: sum('cgst'), sgst: sum('sgst'), igst: sum('igst') };
  t.grand = t.taxable + t.tax; t.total = Math.round(t.grand / 100) * 100; t.round_off = t.total - t.grand;
  const costed = work.every(l => l.cost != null); const cost = costed ? sum('cost', work) : null;
  t.margin_pct = costed && workTaxable ? Math.round((workTaxable - cost) * 1000 / workTaxable) / 10 : null;
  const flags = [];
  if (d > Number(Q.discount_limit_pct)) flags.push(`discount ${d}% is above the ${Q.discount_limit_pct}% limit: the owner decides`);
  if (t.margin_pct != null && t.margin_pct < Number(Q.min_margin_pct)) flags.push(`margin ${t.margin_pct}% is below ${Q.min_margin_pct}%`);
  return { ok: true, lines, totals: t, inter, flags, discount_pct: d };
};
"""


def sub10(base):
    w = WF("SAL4_SUB_10", "SAL4 SUB 10 Make Quote", "SUB", SYSTEM,
           "Prices a quote only from the price list (minimums, bundles, rush, travel, GST per item, rounding), stops and tells "
           "the owner if an item is not on the list, numbers it with a version, lays it out on the letterhead (CORE SUB 64), "
           "adds the accept link and an advance pay link (CORE SUB 65), and sends it after a person approves (CORE SUB 55, 56). "
           "A discount above the limit waits for the owner.", folder=FOLDER,
           tables=["sal_price_list", "sal_quotes", "sal_leads", "core_run_log"])
    start(w)
    code(w, "Read the request", r"""
// raw = { name, email, service, items: [{ item, qty }] or 'Items' text ('Logo design x 1' per line), discount_pct, rush, travel_km, customer_state }
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  let items = r.items; if (!Array.isArray(items)) items = String(r.Items || r.items || '').split(/\n|;/).map(x => x.trim()).filter(Boolean)
    .map(x => { const m = x.match(/^(.*?)\s*(?:x|\*|qty)\s*(\d+)\s*$/i); return m ? { item: m[1].trim(), qty: Number(m[2]) } : { item: x, qty: 1 }; });
  ctx.req = { name: String(r.name || r.Name || '').trim(), email: String(r.email || r.Email || '').trim().toLowerCase(), service: String(r.service || r.Service || '').trim(),
    items, discount_pct: Number(r.discount_pct || r['Discount %'] || 0), rush: /^(y|yes|true|1)$/i.test(String(r.rush ?? r.Rush ?? '')),
    travel_km: Number(r.travel_km || r['Travel km'] || 0), customer_state: String(r.customer_state || r.State || '').trim() };
  ctx.store_request = { action: 'list', table: 'price_list', limit: 10000 }; return { json: ctx }; });
""")
    run_sub(w, "Price list", "CORE_SUB_63")
    code(w, "Ask for quotes", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._list = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: 'quotes', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "All quotes", "CORE_SUB_63")
    code(w, "Ask for the lead", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._quotes = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'find', table: 'leads', where: [{ field: 'email', value: ctx.req.email || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "The lead", "CORE_SUB_63")
    code(w, "Price the quote", PRICE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const Q = ctx.settings.quotes || {}; const lead = ((ctx.store_result || {}).rows || [])[0] || null;
  const q = priceQuote(ctx.req, ctx._list, Q); ctx.quote = q;
  if (q.ok) {
    // A new version when this lead already has an open quote for the same service; otherwise a new number.
    const mine = ctx._quotes.filter(x => String(x.lead_email).toLowerCase() === ctx.req.email && x.service === ctx.req.service && ['sent', 'awaiting_approval'].includes(x.status));
    const prev = mine.sort((a, b) => Number(b.version) - Number(a.version))[0];
    const seq = new Set(ctx._quotes.map(x => x.quote_no)).size + 1; const day = String(ctx.now || '').slice(2, 7).replace('-', '');
    q.quote_no = prev ? prev.quote_no : `Q-${day}-${String(seq).padStart(4, '0')}`; q.version = prev ? Number(prev.version) + 1 : 1; q.previous = prev ? prev.record_key : '';
    q.record_key = `${q.quote_no}-v${q.version}`; q.lead_key = lead ? lead.record_key : '';
    const vu = new Date(Date.parse(ctx.now) + Number(Q.validity_days || 15) * 864e5); q.valid_until = vu.toISOString().slice(0, 10);
    const t = q.totals;
    ctx.document_request = { template_key: 'sal4_quote', file_name: q.record_key, folder: 'SAL-4', fields: { quote_no: q.quote_no, version: String(q.version),
      date: String(ctx.now).slice(0, 10), valid_until: q.valid_until, customer: `${ctx.req.name} (${ctx.req.email})`, service: ctx.req.service, subtotal: inr(t.subtotal),
      discount: t.discount ? '-' + inr(t.discount) : '0.00', fees: inr(t.fees), taxable: inr(t.taxable), tax_label: q.inter ? 'IGST' : `CGST ${inr(t.cgst)} + SGST ${inr(t.sgst)}`,
      tax: inr(t.tax), round_off: inr(t.round_off), total: inr(t.total), terms: Q.terms || '' },
      lines: q.lines.map(l => ({ item: l.item + (l.note ? ` (${l.note})` : ''), qty: String(l.qty), unit: l.unit, rate: inr(l.rate), amount: inr(l.taxable), tax: l.tax_rate + '%' })),
      columns: [['Item', 'item'], ['Qty', 'qty'], ['Unit', 'unit'], ['Rate', 'rate'], ['Amount', 'amount'], ['GST', 'tax']] }; }
  delete ctx._list; delete ctx.store_result; delete ctx.store_request;
  return { json: ctx }; });
""")
    if_(w, "All items on the list?", "={{ $json.quote.ok }}")
    code(w, "Missing items", r"""
return $input.all().map((item) => { const ctx = item.json; const Q = ctx.settings.quotes || {};
  ctx.alert = { kind: 'info', title: `Quote for ${ctx.req.name || ctx.req.email} not made`, text: `Not on the price list: ${ctx.quote.missing.join(', ')}. Add them to the price list (or type the price) and make the quote again. Nothing was sent.` };
  ctx.result = { status: 'stopped', why: 'not on the price list', missing: ctx.quote.missing }; return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    run_sub(w, "Make the document", "CORE_SUB_64")
    token(w, "Make a token", notes="One-time token for the accept link and the quote page.")
    code(w, "Ask for the pay link", r"""
return $input.all().map((item) => { const ctx = item.json; const Q = ctx.settings.quotes || {}; const q = ctx.quote; q.token = ctx.token;
  const adv = Math.round(q.totals.total * Number(Q.advance_pct || 0) / 100); q.advance = adv;
  ctx.payment_request = adv > 0 ? { amount: (adv / 100).toFixed(2), ref: q.record_key, description: `Advance for quote ${q.quote_no}`, customer: { name: ctx.req.name, email: ctx.req.email } } : { amount: 0 };
  return { json: ctx }; });
""")
    run_sub(w, "Pay link", "CORE_SUB_65")
    code(w, "Ask for the message", PRICE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const q = ctx.quote; const base = String((ctx.settings.intake || {}).base_url || '').replace(/\/$/, '');
  const p = ctx.payment || {};
  ctx.draft_request = { template_key: 'sal4_quote', to_name: ctx.req.name, optional_fields: ['pay_line'], fields: { quote_no: q.quote_no, version: String(q.version), service: ctx.req.service,
    total: inr(q.totals.total), valid_until: q.valid_until, view_link: `${base}/webhook/sal4-quote?t=${q.token}`, accept_link: `${base}/form/sal4-accept?token=${q.token}`,
    pay_line: p.ok && p.link ? `\n\nTo start, the advance of Rs ${inr(q.advance)} can be paid here: ${p.link}` : '' } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Message to approve", PRICE_JS + r"""
// The approver sees the totals, the margin and every flag. A discount over the limit names the owner as the one who decides.
return $input.all().map((item) => { const ctx = item.json; const q = ctx.quote; const Q = ctx.settings.quotes || {}; const t = q.totals;
  const owner = q.flags.some(f => /discount/.test(f));
  ctx.draft.needs_approval = true;
  ctx.draft.risk_flags = [`Quote ${q.record_key}: Rs ${inr(t.total)} (taxable ${inr(t.taxable)}, GST ${inr(t.tax)}, discount ${inr(t.discount)})`,
    t.margin_pct == null ? 'margin: no cost on the price list' : `margin ${t.margin_pct}%`].concat(q.flags).concat([`Decides: ${owner ? (Q.owner || 'the owner') : (Q.desk || 'the desk')}`]);
  q.approval_reason = owner ? 'owner: ' + q.flags.join('; ') : 'every quote';
  ctx.outbound = { channel: 'email', to: ctx.req.email, subject: ctx.draft.subject, text: ctx.draft.text };
  return { json: ctx }; });
""")
    run_sub(w, "Approve", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); } else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send", "CORE_SUB_56")
    code(w, "Save the quote", PRICE_JS + r"""
// The new version is saved; the one before it is marked superseded; the lead is marked quoted.
const ctx = Object.assign({}, $input.first().json); const q = ctx.quote; const t = q.totals; const a = ctx.approval || {}; const st = (ctx.sent || {}).status || '';
const sent = a.decision === 'approved' && (st === 'sent' || (ctx.test_mode === true && st === 'dry_run'));
const row = { record_key: q.record_key, quote_no: q.quote_no, version: String(q.version), lead_key: q.lead_key, lead_email: ctx.req.email, lead_name: ctx.req.name,
  service: ctx.req.service, lines: JSON.stringify(q.lines.map(l => ({ item: l.item, key: l.key, qty: l.qty, rate: rs(l.rate), amount: rs(l.amount), discount: rs(l.discount), taxable: rs(l.taxable), tax_rate: l.tax_rate, tax: rs(l.tax) }))).slice(0, 8000),
  subtotal: rs(t.subtotal), discount: rs(t.discount), fees: rs(t.fees), taxable: rs(t.taxable), tax: rs(t.tax), round_off: rs(t.round_off), total: rs(t.total),
  discount_pct: String(q.discount_pct), margin_pct: t.margin_pct == null ? '' : String(t.margin_pct), valid_until: q.valid_until,
  status: sent ? 'sent' : a.decision === 'approved' ? 'approved_not_sent' : 'awaiting_approval', pdf_ref: (ctx.document || {}).path || '', token: q.token,
  approval_reason: q.approval_reason, approved_by: a.decision === 'approved' ? (a.by || 'approver') : '', sent_at: sent ? ctx.now : '', accepted_at: '', superseded_by: '', created_at: ctx.now };
const writes = [{ action: 'insert', table: 'quotes', data: row }];
if (q.previous) writes.push({ action: 'update', table: 'quotes', data: { record_key: q.previous, status: 'superseded', superseded_by: q.record_key } });
if (q.lead_key) writes.push({ action: 'update', table: 'leads', data: { record_key: q.lead_key, status: 'quoted' } });
ctx.result = { status: 'done', quote: q.record_key, quote_no: q.quote_no, version: q.version, saved_status: row.status, totals: Object.fromEntries(Object.entries(t).map(([k, v]) => [k, typeof v === 'number' && k !== 'margin_pct' ? rs(v) : v])),
  flags: q.flags, approval_reason: q.approval_reason, approved_by: row.approved_by, token: q.token, lines: q.lines.map(l => ({ key: l.key, qty: l.qty, taxable: rs(l.taxable), tax: rs(l.tax) })),
  document: { ok: (ctx.document || {}).ok, kind: (ctx.document || {}).kind, missing_fields: (ctx.document || {}).missing_fields }, text: ctx.test_mode ? (ctx.draft || {}).text : undefined };
delete ctx._quotes;
return writes.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    for prefix in ("", "Owner: "):
        code(w, f"{prefix}Build result", "return [{ json: Object.assign({}, $input.first().json, { path: 'quote:' + ($input.first().json.result || {}).status, "
             "record_id: (($input.first().json.quote || {}).record_key || ''), store_request: undefined, store_result: undefined, document: undefined }) }];")
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the request", "Price list", "Ask for quotes", "All quotes", "Ask for the lead", "The lead", "Price the quote", "All items on the list?")
    w.link("All items on the list?", "Make the document", 0)
    w.link("All items on the list?", "Missing items", 1)
    w.chain("Missing items", "Tell the owner", "Owner: Build result", "Owner: Write run log", "Owner: Return")
    w.chain("Make the document", "Make a token", "Ask for the pay link", "Pay link", "Ask for the message", "Write the message", "Message to approve",
            "Approve", "Approved?", "Send", "Save the quote", "Save", "Build result", "Write run log", "Return")
    w.step("READ", "The request (items and quantities), the price list, earlier quotes and the lead.", "Tables sal_price_list, sal_quotes, sal_leads",
           "input", [["Start", "Read the request", "Price list", "Ask for quotes", "All quotes", "Ask for the lead", "The lead"]])
    w.step("PRICE", "Only from the price list, in paise: minimums, bundles, discount, rush, travel, GST per item, round off; number and "
                    "version. An item not on the list stops the quote and the owner is told (bottom row).", "settings.quotes", "logic",
           [["Price the quote", "All items on the list?", N, N, N, N, N],
            [N, N, "Missing items", "Tell the owner", "Owner: Build result", "Owner: Write run log", "Owner: Return"]], grid=True)
    w.step("DOCUMENT AND LINKS", "The quote on the letterhead (CORE SUB 64), a one-time token, the advance pay link (CORE SUB 65).",
           "settings.documents, settings.payments", "write", [["Make the document", "Make a token", "Ask for the pay link", "Pay link"]])
    w.step("APPROVE AND SEND", "The message with the view and accept links (CORE SUB 54); a person approves with totals, margin and flags "
                               "(CORE SUB 55); sent (CORE SUB 56).", "settings.templates.sal4_quote", "write",
           [["Ask for the message", "Write the message", "Message to approve", "Approve", "Approved?", "Send"]])
    w.step("SAVE AND FINISH", "The new version saved, the old one superseded, the lead marked quoted; result and a run-log row.",
           "Tables sal_quotes, sal_leads, core_run_log", "write", [["Save the quote", "Save", "Build result", "Write run log", "Return"]])
    return w


def sub11(base):
    w = WF("SAL4_SUB_11", "SAL4 SUB 11 Accept Quote", "SUB", SYSTEM,
           "The customer accepts through the one-time link: only the latest version, sent and still valid. The quote is marked "
           "accepted, the lead becomes a customer, an invoice row is made for Finance to issue, and OPS-2 onboarding starts "
           "(OPS2 SUB 10). The owner is told.", folder=FOLDER, tables=["sal_quotes", "sal_leads", "fin_invoices", "ops_onboarding"])
    start(w)
    code(w, "Read the token", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; ctx.accept_token = String(r.token || r.t || '').trim();
  ctx.store_request = { action: 'find', table: 'quotes', where: [{ field: 'token', value: ctx.accept_token || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the quote", "CORE_SUB_63")
    code(w, "Can it be accepted?", r"""
return $input.all().map((item) => { const ctx = item.json; const q = ((ctx.store_result || {}).rows || [])[0] || null; ctx.q = q;
  const today = String(ctx.now || '').slice(0, 10);
  ctx.stop = !q ? 'link not valid' : q.status === 'superseded' ? `a newer version (${q.superseded_by}) replaced this quote` : q.status === 'accepted' ? 'already accepted'
    : q.status !== 'sent' ? `this quote was not sent (${q.status})` : q.valid_until < today ? `this quote expired on ${q.valid_until}` : '';
  delete ctx.store_result; return { json: ctx }; });
""")
    if_(w, "Accepted?", "={{ !$json.stop }}")
    code(w, "Plan the writes", r"""
const ctx = Object.assign({}, $input.first().json); const q = ctx.q;
const writes = [{ action: 'update', table: 'quotes', data: { record_key: q.record_key, status: 'accepted', accepted_at: ctx.now } },
  { action: 'insert', table: 'invoices', data: { record_key: 'INV-' + q.record_key, invoice_no: '', customer_key: q.lead_key || ('CU-' + q.lead_email), customer_name: q.lead_name,
    customer_email: q.lead_email, customer_type: 'business', amount: q.total, taxable: q.taxable, currency: 'INR', issue_date: '', due_date: '', status: 'to_issue', paid_amount: '0', updated_at: ctx.now } }];
if (q.lead_key) writes.push({ action: 'update', table: 'leads', data: { record_key: q.lead_key, status: 'customer' } });
return writes.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Ask for onboarding", r"""
// OPS-2 starts with the same customer and service; its welcome pack waits for its own approval.
const ctx = Object.assign({}, $('Plan the writes').first().json); const q = ctx.q;
ctx.raw = { name: q.lead_name, email: q.lead_email, service: q.service, customer_key: q.lead_key || '', source: 'SAL-4 quote ' + q.record_key };
delete ctx.store_request; return [{ json: ctx }];
""")
    run_sub(w, "Start onboarding", "OPS2_SUB_10")
    code(w, "Tell the owner", r"""
return $input.all().map((item) => { const ctx = item.json; const q = ctx.q;
  ctx.alert = { kind: 'info', title: `Quote ${q.record_key} accepted`, text: `${q.lead_name} (${q.lead_email}) accepted ${q.service}: Rs ${q.total}. Invoice row INV-${q.record_key} is ready to issue. Onboarding: ${((ctx.result || {}).status) || 'started'}.` };
  ctx.result = { status: 'accepted', quote: q.record_key, invoice: 'INV-' + q.record_key, onboarding: ctx.result || null }; return { json: ctx }; });
""")
    run_sub(w, "Alert", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json, { q: undefined }) }));", notes="Ending. ctx.result.")
    code(w, "Refused", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'refused', why: ctx.stop }; return { json: ctx }; });")
    code(w, "Refused: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json, { q: undefined }) }));", notes="Ending for a refused link. ctx.result.")
    w.chain("Start", "Read the token", "Find the quote", "Can it be accepted?", "Accepted?")
    w.link("Accepted?", "Plan the writes", 0)
    w.link("Accepted?", "Refused", 1)
    w.chain("Plan the writes", "Save", "Ask for onboarding", "Start onboarding", "Tell the owner", "Alert", "Return")
    w.chain("Refused", "Refused: Return")
    w.step("CHECK", "Only the latest version, sent and not expired.", "Table sal_quotes", "input",
           [["Start", "Read the token", "Find the quote", "Can it be accepted?", "Accepted?"]])
    w.step("ACCEPT", "Quote accepted, invoice row to issue for Finance, lead becomes a customer, OPS-2 onboarding starts; the owner is told.",
           "Tables sal_quotes, fin_invoices, sal_leads; OPS2 SUB 10", "write",
           [["Plan the writes", "Save", "Ask for onboarding", "Start onboarding", "Tell the owner", "Alert", "Return"],
            ["Refused", "Refused: Return", N, N, N, N, N]], grid=True)
    return w


def sub12(base):
    w = WF("SAL4_SUB_12", "SAL4 SUB 12 Show Quote", "SUB", SYSTEM,
           "Shows a quote as a page from its saved lines, behind the one-time link in the message.", folder=FOLDER, tables=["sal_quotes"])
    start(w)
    code(w, "Read the link", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const q = r.query || r;
  ctx.store_request = { action: 'find', table: 'quotes', where: [{ field: 'token', value: String(q.t || q.token || '').trim() || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the quote", "CORE_SUB_63")
    code(w, "Ask for the page", PRICE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const q = ((ctx.store_result || {}).rows || [])[0]; const Q = ctx.settings.quotes || {};
  if (!q) { ctx.document_request = { template_key: 'sal4_missing', inline: true, fields: {} }; ctx.settings = Object.assign({}, ctx.settings, { documents: Object.assign({}, ctx.settings.documents, { templates: Object.assign({}, (ctx.settings.documents || {}).templates, { sal4_missing: '<p>This link is not valid.</p>' }) }) }); return { json: ctx }; }
  let lines = []; try { lines = JSON.parse(q.lines || '[]'); } catch (e) { lines = []; }
  const p = (x) => P(x);
  ctx.document_request = { template_key: 'sal4_quote', inline: true, fields: { quote_no: q.quote_no, version: q.version, date: String(q.created_at).slice(0, 10), valid_until: q.valid_until,
    customer: `${q.lead_name} (${q.lead_email})`, service: q.service, subtotal: inr(p(q.subtotal)), discount: p(q.discount) ? '-' + inr(p(q.discount)) : '0.00', fees: inr(p(q.fees)),
    taxable: inr(p(q.taxable)), tax_label: 'GST', tax: inr(p(q.tax)), round_off: inr(p(q.round_off)), total: inr(p(q.total)), terms: Q.terms || '' },
    lines: lines.map(l => ({ item: l.item, qty: String(l.qty), unit: '', rate: inr(p(l.rate)), amount: inr(p(l.taxable)), tax: l.tax_rate + '%' })),
    columns: [['Item', 'item'], ['Qty', 'qty'], ['Rate', 'rate'], ['Amount', 'amount'], ['GST', 'tax']] };
  return { json: ctx }; });
""")
    run_sub(w, "Make the page", "CORE_SUB_64")
    code(w, "Return", "return $input.all().map((item) => { const ctx = item.json; ctx.page = (ctx.document || {}).html || '<p>Not found.</p>'; ctx.result = { status: 'shown' }; return { json: ctx }; });",
         notes="Ending. ctx.page is the HTML.")
    w.chain("Start", "Read the link", "Find the quote", "Ask for the page", "Make the page", "Return")
    w.step("SHOW", "The quote from its saved lines, as a page (CORE SUB 64 inline).", "Table sal_quotes", "logic",
           [["Start", "Read the link", "Find the quote", "Ask for the page", "Make the page", "Return"]])
    return w


def build_sal4(base):
    # SAL-4 starts OPS-2 onboarding inside its accept step, so its Config carries OPS-2's sections and templates too.
    s = settings_for(base, SYSTEM, TABLES, dict(TEMPLATES, **ops2.TEMPLATES), quotes=QUOTES, onboarding=copy.deepcopy(ops2.ONBOARDING), booking=ops2.BOOKING,
                     documents={"pdf_url": "", "letterhead": {"name": "Brightside Creative", "address": "Pune", "gstin": "", "phone": ""},
                                "templates": {"sal4_quote": DOC_TEMPLATE},
                                "_doc": "pdf_url: the address of a Gotenberg service (empty: the quote is an HTML page). letterhead.gstin: your GSTIN."},
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "base_url: the public address of this n8n, for the view and accept links."})
    s["business"] = dict(base["business"], name="Brightside Creative", industry="Marketing agency", city="Pune", signature="Team Brightside Creative")
    form = {"make": lambda w: form_trigger(w, "Owner form: make a quote", "sal4-quote-make", "Make a quote",
                                           "One item per line, as on the price list, with the quantity: 'Logo design x 1'.",
                                           [{"fieldLabel": "Name", "requiredField": True}, {"fieldLabel": "Email", "requiredField": True},
                                            {"fieldLabel": "Service", "requiredField": True, "placeholder": "Website build, Paid ads or Social media management"},
                                            {"fieldLabel": "Items", "fieldType": "textarea", "requiredField": True}, {"fieldLabel": "Discount %"},
                                            {"fieldLabel": "Rush", "placeholder": "yes or no"}, {"fieldLabel": "Travel km"}, {"fieldLabel": "State"}]),
            "channel": "form", "what": "The owner makes a quote for a lead", "needs": "Table sal_price_list"}
    accept = {"make": lambda w: form_trigger(w, "Accept form", "sal4-accept", "Accept the quote", "Press submit to accept this quote.",
                                             [{"fieldType": "hiddenField", "fieldName": "token"}]),
              "channel": "form", "what": "The customer accepts through the link", "needs": "Nothing"}
    view = {"make": lambda w: webhook(w, "Quote link", "sal4-quote", method="GET", respond="responseNode", auth=False),
            "channel": "link", "what": "The customer opens the quote link", "needs": "Nothing"}
    subs = [sub10(base), sub11(base), sub12(base)]
    m1 = main("SAL4_MAIN_01", "SAL4 MAIN 01 Make Quote", SYSTEM,
              "Prices a quote from the price list only, lays it out on the letterhead with a version number, and sends it with an "
              "accept link after a person approves; a discount over the limit waits for the owner; an item not on the list stops it.",
              FOLDER, s, "SAL4_SUB_10", [form], "sal4-main01-test", "Body: {name, email, service, items: [{item, qty}], discount_pct, rush, travel_km, now}.")
    m2 = main("SAL4_MAIN_02", "SAL4 MAIN 02 Accept", SYSTEM,
              "When the customer accepts the latest valid quote: quote accepted, invoice row for Finance, the lead becomes a "
              "customer and OPS-2 onboarding starts.", FOLDER, s, "SAL4_SUB_11", [accept], "sal4-main02-test", "Body: {token, now}.")
    m3 = main("SAL4_MAIN_03", "SAL4 MAIN 03 View Quote", SYSTEM, "Shows the quote page behind the link in the message.", FOLDER, s,
              "SAL4_SUB_12", [view], "sal4-main03-test", "Body: {query: {t}, now}.", link_reply="={{ $json.page }}")
    return subs + [m1, m2, m3]
