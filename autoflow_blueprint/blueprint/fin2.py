"""
fin2.py - FIN-2 Bills and receipts entered (TUC sheet v1, wave 2).

Expert method: a bookkeeper takes bills from one inbox. They check it is a real bill (not a quote, a pro forma or a copy
already entered), read the supplier, GSTIN, bill number, date, the taxable value, the GST split (CGST and SGST, or IGST)
and the total, and check the sums. The bill goes to the ledger account the supplier usually goes to, above a limit it
waits for approval, and it is entered as a draft with a pay date. A registered micro or small supplier is paid within
45 days when there is a written agreement, 15 days when there is none (MSMED Act s.15, income-tax s.43B(h)).
The workflow reads, checks, codes and drafts. A person approves above the limit, codes every new supplier, looks at
every failed check, and posts in the books. Nothing is paid.
  FIN2 MAIN 01 Bill Upload   upload form (and the test webhook) -> FIN2 SUB 10 (save files, take the text) -> SUB 11 per bill
  FIN2 MAIN 02 Bills Inbox   ALT: the bills mailbox over IMAP (off until the IMAP credential exists) -> FIN2 SUB 10
  FIN2 MAIN 03 Export        each Monday: draft and approved bills not yet exported -> one CSV in the books' layout (SUB 12)
Reading is rules first (labels, dates, amounts, GSTIN), the model (CORE SUB 59) only when the bill number, the date or
the total is not found. A scan with no text goes to a person (OCR or a vision model is the ALT path).
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger
from sysbase import settings_for, main, TZ_JS

SYSTEM = "FIN-2"
FOLDER = "Blueprint / FIN-2 Bills Entered"
TABLES = {"bills": "fin_bills", "suppliers": "fin_suppliers"}
N = None

BILLS = {
    "approval_limit": 50000, "approver": "Kiran",
    "max_age_days": 180, "tolerance": 1.0, "default_terms_days": 30,
    "msme_days_with_agreement": 45, "msme_days_without_agreement": 15,
    "own_gstins": ["27AAKCK4821M1Z4"],
    "_doc": "own_gstins: this business's own GSTINs (demo value, replace), so the buyer GSTIN on a bill is never taken "
            "for the supplier's. approval_limit in rupees: a bill above it waits for the approver. accounts: the chart of "
            "accounts with words that suggest each one for a new supplier; a person always confirms that suggestion.",
    "accounts": [
        {"code": "5010", "name": "Purchases - stock", "keywords": ["fabric", "yarn", "cotton", "bedsheet", "towel", "curtain", "cushion", "stock", "goods"]},
        {"code": "6110", "name": "Rent", "keywords": ["rent", "lease"]},
        {"code": "6120", "name": "Electricity and water", "keywords": ["electricity", "power", "water", "units consumed"]},
        {"code": "6130", "name": "Telephone and internet", "keywords": ["internet", "broadband", "mobile", "telephone", "data plan"]},
        {"code": "6140", "name": "Freight and courier", "keywords": ["freight", "courier", "transport", "shipping", "delivery charges"]},
        {"code": "6150", "name": "Repairs and maintenance", "keywords": ["repair", "maintenance", "service charge", "amc"]},
        {"code": "6160", "name": "Printing and stationery", "keywords": ["printing", "stationery", "paper", "toner", "visiting cards"]},
        {"code": "6170", "name": "Professional fees", "keywords": ["professional fees", "consulting", "audit fees", "legal"]},
        {"code": "6180", "name": "Software subscriptions", "keywords": ["subscription", "software", "licence", "saas"]},
    ],
    "export": {"date_format": "DD-MM-YYYY",
               "columns": [["Date", "bill_date"], ["Supplier", "supplier_name"], ["GSTIN", "gstin"], ["Bill No", "bill_no"],
                           ["Ledger", "account"], ["Taxable", "taxable"], ["CGST", "cgst"], ["SGST", "sgst"], ["IGST", "igst"],
                           ["TDS", "tds"], ["Total", "total"], ["Pay By", "pay_by"]]},
}

# Shared by the workflow and the tests. Rules only; no model, no network.
PARSE_JS = r"""
const MONTHS = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, sept: 9, oct: 10, nov: 11, dec: 12,
  january: 1, february: 2, march: 3, april: 4, june: 6, july: 7, august: 8, september: 9, october: 10, november: 11, december: 12 };
const pad = (n) => String(n).padStart(2, '0');
const ymd = (y, m, d) => { y = Number(y); m = Number(m); d = Number(d); if (y < 100) y += 2000;
  if (!(m >= 1 && m <= 12 && d >= 1 && d <= 31 && y >= 2000 && y <= 2100)) return null;
  const t = new Date(Date.UTC(y, m - 1, d)); return t.getUTCDate() === d ? `${y}-${pad(m)}-${pad(d)}` : null; };
// Indian bills write the day first: 05/03/2027 is 5 March.
const parseDate = (s) => { s = String(s || '').replace(/(\d)(st|nd|rd|th)\b/gi, '$1');
  let m = s.match(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/); if (m) return ymd(m[1], m[2], m[3]);
  m = s.match(/\b(\d{1,2})\s*[\/.\-]\s*(\d{1,2})\s*[\/.\-]\s*(\d{4}|\d{2})\b/); if (m) return ymd(m[3], m[2], m[1]);
  m = s.match(/\b(\d{1,2})[\s\-\/.,]*([A-Za-z]{3,9})[\s\-\/.,]*(\d{4}|\d{2})\b/); if (m && MONTHS[m[2].toLowerCase()]) return ymd(m[3], MONTHS[m[2].toLowerCase()], m[1]);
  m = s.match(/\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})\b/); if (m && MONTHS[m[1].toLowerCase()]) return ymd(m[3], MONTHS[m[1].toLowerCase()], m[2]);
  return null; };
// A scan's O for 0 inside a number is read as 0. Commas are Indian or Western grouping.
const num = (s) => { if (s == null) return null; let t = String(s).replace(/rs\.?|inr|\u20b9|\/-/gi, ' ').replace(/(?<=\d)[Oo]|[Oo](?=[\d,.]*\d)/g, '0').replace(/[^\d.\-]/g, '');
  if (!/\d/.test(t)) return null; const v = parseFloat(t); return isFinite(v) ? Math.round(v * 100) / 100 : null; };
const AMOUNT_RE = /-?\(?(?:rs\.?|inr|₹)?\s*-?\d[\d,Oo]*(?:\.\d{1,2})?\)?(?:\s*\/-)?/gi;
const lastAmount = (line) => { const all = String(line).match(AMOUNT_RE) || []; const nums = all.map(x => ({ raw: x, v: num(x) }))
    .filter(x => x.v != null && !/%/.test(x.raw)); if (!nums.length) return null; const x = nums[nums.length - 1];
  return /\(.*\)|^\s*-/.test(x.raw) ? -Math.abs(x.v) : x.v; };
const GSTIN_RE = /\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b/g;
const gstinOk = (g) => { const C = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'; g = String(g || '').toUpperCase();
  if (!/^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/.test(g)) return false; let sum = 0;
  for (let i = 0; i < 14; i++) { const p = C.indexOf(g[i]) * (i % 2 ? 2 : 1); sum += Math.floor(p / 36) + (p % 36); }
  return C[(36 - (sum % 36)) % 36] === g[14]; };
const normNo = (s) => String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, '').replace(/^(INV|INVOICE|BILL|NO)+/, '').replace(/^0+(?=\d)/, '');
const normName = (s) => String(s || '').toLowerCase().replace(/\b(m\/s|messrs|pvt|private|ltd|limited|llp|co|company|and|&)\b/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim();

const readBill = (text, ownGstins) => {
  const raw = String(text || ''); const own = new Set((ownGstins || []).map(g => String(g).toUpperCase()));
  // OCR noise: 'lnvoice', 'N0.', 'T0tal' are read as the words they stand for.
  const lines = raw.split(/\r?\n/).map(l => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const fix = (l) => l.replace(/\b[il1|]nv[o0]ice\b/gi, 'Invoice').replace(/\bn[o0]\b\.?/gi, 'No').replace(/\bt[o0]ta[l1]\b/gi, 'Total')
    .replace(/\bgst[il1]n\b/gi, 'GSTIN').replace(/\bdat[e3]\b/gi, 'Date');
  const L = lines.map(fix); const low = L.map(l => l.toLowerCase()); const f = { found: [] };
  const all = L.join('\n'); const lowAll = all.toLowerCase();
  // The heading says what the paper is. Lower down, an invoice may name a quotation or a credit note, and it is still an invoice.
  const HEADS = [['quote', /^(quotation|quote|estimate|pro ?-?forma)\b|^(tax )?invoice +pro ?-?forma\b/], ['credit_note', /^credit note\b/], ['challan', /^delivery challan\b/],
    ['bill', /^((original|duplicate|triplicate)[^a-z]*(for \w+)?[^a-z]*)?(gst |tax |retail )*(invoice|bill of supply|cash memo|bill)\b(?!.*\bpro ?-?forma\b)/]];
  const head = low.slice(0, 8).map(l => l.replace(/[^a-z ]+/g, ' ').trim()).map(l => (HEADS.find(([, re]) => re.test(l)) || [''])[0]).find(Boolean) || '';
  const hasNo = /\b(invoice|bill)\.?\s*(no|number|#)\b/.test(lowAll);
  f.kind = head || (hasNo ? 'bill' : '') || (/\b(quotation|quote|estimate|pro ?-?forma)\b/.test(lowAll) && !/\btax invoice\b/.test(lowAll) ? 'quote'
    : /\bcredit note\b/.test(lowAll) ? 'credit_note' : /\bdelivery challan\b/.test(lowAll) && !/\binvoice\b/.test(lowAll) ? 'challan' : 'bill');
  const gst = (all.toUpperCase().match(GSTIN_RE) || []).filter(g => !own.has(g));
  // A GSTIN-like token that fails the pattern (a typo) is still kept, so the check can flag it.
  const near = all.toUpperCase().match(/\bGSTIN\s*(?:NO)?\.?\s*[:\-]?\s*([0-9A-Z]{15})\b/);
  f.gstin = gst[0] || (near && !own.has(near[1]) ? near[1] : '');
  if (f.gstin) f.found.push('gstin');
  const skipName = /^(tax invoice|invoice|bill of supply|original|duplicate|triplicate|gst invoice|cash memo|bill|receipt|page \d)/i;
  const nameLine = L.find(l => !skipName.test(l) && /[A-Za-z]{3}/.test(l) && !/gstin|invoice|date|phone|email|@|www\./i.test(l));
  f.supplier_name = (nameLine || '').replace(/^(from|supplier|seller|sold by)\s*[:\-]\s*/i, '').slice(0, 80);
  for (let i = 0; i < L.length && !f.bill_no; i++) {
    const m = L[i].match(/\b(?:invoice|inv|bill|voucher)\.?\s*(?:no|number|num|#)\.?\s*(?:&\s*date)?\s*[:\-#]?\s*([A-Za-z0-9][A-Za-z0-9\/\-]{0,24})/i)
      || L[i].match(/\b(?:invoice|bill)\s*#\s*([A-Za-z0-9][A-Za-z0-9\/\-]{0,24})/i);
    if (m && /\d/.test(m[1]) && !/^(date|dated)$/i.test(m[1])) f.bill_no = m[1].replace(/[\-\/]+$/, '');
    // A label on its own line ("Invoice Number") has its value on the next line.
    else if (/^(?:invoice|inv|bill)\.?\s*(?:no|number|num|#)\.?\s*:?$/i.test(L[i]) && /^[A-Za-z0-9][A-Za-z0-9\/\-]{0,24}$/.test(L[i + 1] || '') && /\d/.test(L[i + 1])) f.bill_no = L[i + 1];
  }
  if (f.bill_no) f.found.push('bill_no');
  const notBillDate = /\b(due|po|order|delivery|challan|supply|dispatch|eway|e-way|ack|lr)\b/i;
  for (let i = 0; i < L.length && !f.bill_date; i++) { if (/\bdate[d]?\b/i.test(L[i]) && !notBillDate.test(L[i])) {
    const after = L[i].slice(L[i].search(/\bdate[d]?\b/i)); f.bill_date = parseDate(after) || parseDate(L[i + 1] || ''); } }
  if (f.bill_date) f.found.push('bill_date');
  // The amount is the last one on the label's line, or the next line when the label stands alone ("Invoice Total" / "3,024.00").
  const bare = /^\s*-?\(?(?:rs\.?|inr|\u20b9)?\s*-?[\d,Oo]+(?:\.\d{1,2})?\)?(?:\s*\/-)?\s*$/i;
  const take = (re, not) => { let v = null; L.forEach((l, i) => { if (v == null && re.test(low[i]) && !(not && not.test(low[i]))) {
    const here = l.replace(/\(?\d+(\.\d+)?\s*%\)?/g, ' '); v = /\d/.test(here) ? lastAmount(l) : (bare.test(L[i + 1] || '') ? lastAmount(L[i + 1]) : null); } }); return v; };
  f.taxable = take(/^taxable\b(?! person)|\b(taxable (value|amount|amt)|sub ?-?total|amount before tax|total before tax|assessable value)\b/, /\btax amount\b/);
  f.cgst = take(/\bcgst\b/, /\b(total|sgst|igst)\b.*\b(total|sgst|igst)\b/) || 0;
  f.sgst = take(/\b(sgst|utgst)\b/, /\bcgst\b/) || 0;
  f.igst = take(/\bigst\b/) || 0;
  f.cess = take(/\bcess\b/) || 0;
  f.round_off = take(/\bround(ing)? ?-?off\b/) || 0;
  const totalRes = [/\b(grand total|invoice total|total invoice value|total amount payable|amount payable|net payable|total payable)\b/,
    /\b(net amount|total amount|amount due|bill amount|total \(?(inr|rs)\)?)\b/, /^total\b|\btotal\s*[:\-]?\s*(rs|inr|₹)?\s*[\d(]/];
  const notTotal = /\b(sub ?-?total|total tax|total gst|total qty|total quantity|taxable|in words|total items|total cgst|total sgst|total igst|total discount)\b/;
  for (const re of totalRes) { if (f.total == null) f.total = take(re, notTotal); }
  if (f.total != null) f.found.push('total');
  // A bill of supply (composition dealer or exempt goods) carries no GST: its value before tax is its total.
  f.bill_of_supply = /\bbill of supply\b/.test(lowAll);
  if (f.bill_of_supply && f.taxable == null && !f.cgst && !f.sgst && !f.igst && f.total != null) f.taxable = f.total;
  // Item rows: a serial number first and an amount with paise last.
  f.lines = []; L.forEach((l) => { const m = l.match(/^\s*(\d{1,3})[.)]?\s+(.*[A-Za-z].*?)\s+(-?[\d,]+\.\d{2})\s*$/);
    if (m && !/\b(cgst|sgst|igst|total|round|taxable|cess)\b/i.test(m[2])) f.lines.push({ description: m[2].replace(/\s+[\d,.]+(\s*(kg|pcs|nos|units|mtr|m|hrs?))?\b.*$/i, '').trim(), amount: num(m[3]) }); });
  f.text_chars = raw.replace(/\s+/g, '').length;
  return f;
};
"""

CHECK_JS = r"""
// One bill: the checks a bookkeeper makes, the account, the pay date and the status. Pure: rows in, decision out.
const addDays = (d, n) => { const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };
const checkBill = (b, supplier, sameSupplierRows, B, today) => {
  const flags = []; const tol = Number(B.tolerance ?? 1); const r2 = (x) => Math.round(Number(x || 0) * 100) / 100;
  if (b.kind !== 'bill') return { status: b.kind === 'quote' ? 'not_a_bill' : b.kind, flags: [`this is a ${b.kind.replace('_', ' ')}, not a bill`] };
  if (b.text_chars < 40) return { status: 'needs_review', flags: ['no readable text (a scan or a photo): a person enters it'] };
  const missing = ['bill_no', 'bill_date', 'total'].filter(k => b[k] == null || b[k] === '');
  if (missing.length) flags.push('not found: ' + missing.join(', '));
  const key = normNo(b.bill_no);
  // Many suppliers start again from bill no. 1 each April, so the same number in another tax year is another bill.
  const taxYear = (d) => { const m = String(d || '').match(/^(\d{4})-(\d{2})/); return m ? Number(m[1]) - (Number(m[2]) < 4 ? 1 : 0) : null; };
  const sameYear = (r) => { const x = taxYear(r.bill_date); const y = taxYear(b.bill_date); return x == null || y == null || x === y; };
  const dup = key && (sameSupplierRows || []).find(r => normNo(r.bill_no) === key && sameYear(r) && !['duplicate', 'not_a_bill', 'rejected'].includes(r.status));
  if (dup) return { status: 'duplicate', flags: [`already entered as ${dup.record_key} (${dup.bill_no}, ${dup.bill_date})`], duplicate_of: dup.record_key };
  if (b.gstin && !gstinOk(b.gstin)) flags.push(`GSTIN ${b.gstin} fails the format or check digit`);
  const tax = r2(b.cgst) + r2(b.sgst) + r2(b.igst);
  if (!b.gstin && tax > 0) flags.push('GST charged but no supplier GSTIN found');
  if (b.igst && (b.cgst || b.sgst)) flags.push('both IGST and CGST/SGST on one bill');
  if (Math.abs(r2(b.cgst) - r2(b.sgst)) > tol) flags.push(`CGST ${r2(b.cgst)} and SGST ${r2(b.sgst)} differ`);
  if (b.taxable != null && b.total != null) { const want = r2(b.taxable + tax + r2(b.cess) + r2(b.round_off));
    if (Math.abs(want - b.total) > tol) flags.push(`sums do not match: taxable ${r2(b.taxable)} + tax ${r2(tax + r2(b.cess))}${b.round_off ? ' + round off ' + r2(b.round_off) : ''} = ${want}, bill says ${r2(b.total)}`); }
  else if (b.total != null) flags.push('taxable value not found, so the tax sum is not checked');
  if (b.lines && b.lines.length && b.taxable != null) { const s = r2(b.lines.reduce((a, x) => a + Number(x.amount || 0), 0));
    if (Math.abs(s - b.taxable) > tol) flags.push(`item rows add up to ${s}, taxable value is ${r2(b.taxable)}`); }
  if (b.bill_date) { if (b.bill_date > today) flags.push(`bill date ${b.bill_date} is in the future`);
    else if (addDays(b.bill_date, Number(B.max_age_days || 180)) < today) flags.push(`bill date ${b.bill_date} is more than ${B.max_age_days || 180} days old`); }
  // Account: the supplier's usual one; a new supplier gets a suggestion from the words, and a person confirms it.
  let account = (supplier || {}).account || ''; let account_note = '';
  if (!account) { const words = (b.supplier_name + ' ' + (b.lines || []).map(x => x.description).join(' ')).toLowerCase();
    const hit = (B.accounts || []).find(a => (a.keywords || []).some(k => words.includes(k)));
    account = hit ? `${hit.code} ${hit.name}` : ''; account_note = hit ? 'suggested from the words: new supplier' : 'no account: new supplier';
    flags.push(supplier ? 'supplier has no usual account' : 'new supplier: a person confirms the account'); }
  // Pay date: the supplier's terms, capped for a registered micro or small supplier.
  let terms = Number((supplier || {}).terms_days || B.default_terms_days || 30); let msme = String((supplier || {}).msme || '') === 'yes';
  if (msme) terms = Math.min(terms, String((supplier || {}).agreement || '') === 'yes' ? Number(B.msme_days_with_agreement || 45) : Number(B.msme_days_without_agreement || 15));
  const pay_by = b.bill_date ? addDays(b.bill_date, terms) : '';
  const tds = (supplier || {}).tds_rate && b.taxable ? r2(b.taxable * Number(supplier.tds_rate) / 100) : 0;
  const over = Number(b.total || 0) > Number(B.approval_limit || 0);
  const status = flags.length ? 'needs_review' : over ? 'awaiting_approval' : 'draft';
  return { status, flags, account, account_note, pay_by, msme: msme ? 'yes' : '', tds, over_limit: over };
};
"""


def sub10(base):
    w = WF("FIN2_SUB_10", "FIN2 SUB 10 Receive Bills", "SUB", SYSTEM,
           "Takes the bill files from the upload form or the inbox: saves them (CORE SUB 66), takes the text of each PDF, "
           "and enters each bill on its own (FIN2 SUB 11). Returns one line per bill.", folder=FOLDER,
           tables=["fin_bills", "core_run_log"])
    start(w)
    code(w, "List the files", r"""
// Test mode: raw.files = [{ name, text }]. Live: the files are binary on this item.
return $input.all().map((item) => { const ctx = item.json; const raw = ctx.raw || {};
  ctx.intake_request = { action: 'save', folder: `FIN-2/${String(ctx.now || new Date().toISOString()).slice(0, 7)}`,
    files: (raw.files || []).map(f => ({ name: f.name, size: f.size, mime: f.mime, text: f.text || '' })) };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Save the files", "CORE_SUB_66")
    code(w, "Take each file", r"""
// Files written to disk are read back to get their text; test files carry their text in the request.
const ctx = $input.first().json; const files = (ctx.intake || {}).files || [];
if (!files.length) return [{ json: { _none: true, path: '', name: '' } }];
return files.map((f) => ({ json: { path: f.path, name: f.name, mime: f.mime || '', size: f.size || 0, text: f.text || '' } }));
""")
    w.add("Open the file", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "read", "fileSelector": "={{ $json.path }}", "options": {"dataPropertyName": "data"}},
          notes="Reads each saved file back so its text can be taken. A test file (test://) gives an error item, which is fine.",
          onError="continueRegularOutput")
    w.add("Get the words", "n8n-nodes-base.extractFromFile", 1, {"operation": "pdf", "binaryPropertyName": "data", "options": {}},
          notes="PDF text. A photo or a scan gives no text: that bill goes to a person.", onError="continueRegularOutput")
    code(w, "Take each bill", r"""
// Every node on the way keeps one item per file in the same order, so item i is file i. A test file keeps its own text.
const ctx = $('Save the files').first().json; let base = []; try { base = $('Take each file').all().map(x => x.json); } catch (e) { base = []; }
const outs = $input.all().map(x => x.json);
const files = base.map((b, i) => [b, outs[i] || {}]).filter(([b]) => !b._none).map(([b, o]) =>
  String(b.path || '').startsWith('test://') ? b : Object.assign({}, b, { text: typeof o.text === 'string' ? o.text : '' }));
// Always one item, so the next step runs; a run with no file returns 'no files'.
if (!files.length) return [{ json: Object.assign({}, ctx, { bill_file: null }) }];
return files.map((f, i) => ({ json: Object.assign({}, ctx, { bill_file: { name: f.name, path: f.path, text: f.text, index: i } }) }));
""")
    run_sub(w, "Check one bill", "FIN2_SUB_11", each=True)
    code(w, "Build result", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {});
const bills = outs.map(o => o.result || {}).filter(r => r.bill_key || r.status);
const count = (s) => bills.filter(b => b.status === s).length;
ctx.result = { status: bills.length ? 'done' : 'no files', bills, counts: { draft: count('draft'), approved: count('approved'),
  needs_review: count('needs_review'), duplicate: count('duplicate'), not_a_bill: count('not_a_bill'), rejected: count('rejected') } };
ctx.path = 'bills:' + bills.length; ctx.record_id = bills.map(b => b.bill_key).join(',').slice(0, 200);
delete ctx.bill_file; delete ctx.bill; delete ctx.check;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.bills.")
    w.chain("Start", "List the files", "Save the files", "Take each file", "Open the file", "Get the words", "Take each bill",
            "Check one bill", "Build result", "Write run log", "Return")
    w.here = {"from": "Someone uploads bills, or bills come in by email.", "job": "We save the files, and enter each bill in our list.",
              "person": ["Save each file in a folder.", "Get the words out of each file.", "Enter the bills, one after another."], "back": "The result goes back: one line for each bill, and how it went.",
              "example": "Deccan Cotton Mills sends a bill for Rs 63,158.", "people": "A person says yes to big bills, and looks at each bill that has a problem."}
    w.example = {"case": "fin2_upload", "call": 0}
    w.step("SAVE THE FILES", ["Each file goes in a folder for this month.", "Then we open it and take out the words.", "A photo gives no words, and a person looks at that bill."],
           "CORE SUB 66 (save), settings.intake.files_root. Get the words: PDF only; onError continues.", "input", [["Start", "List the files", "Save the files", "Take each file", "Open the file", "Get the words"]],
           like="You put the bills in a folder and open the first one.", comes_in=["An upload with {in.raw.Files|count} file: {in.raw.Files.0.filename}."], card=["The bill starts with these words: \"{out.text|line:1}\", \"{out.text|line:2}\""])
    w.step("SAVE EACH BILL", ["Each bill is read, checked and saved on its own.", "One bad bill does not stop the others.", "At the end we count the bills and write one line in the log book.", "A big bill can still wait for its yes at that moment."],
           "FIN2 SUB 11 once per bill, CORE SUB 62.", "write", [["Take each bill", "Check one bill", "Build result", "Write run log", "Return"]],
           like="You write the bills in the book, one by one.", card=["Bills entered: {out.result.bills|count}.", "The first is from {out.result.bills.0.supplier}, Rs {out.result.bills.0.total}: {out.result.bills.0.status}."])
    return w


def sub11(base):
    w = WF("FIN2_SUB_11", "FIN2 SUB 11 Enter One Bill", "SUB", SYSTEM,
           "Reads one bill (rules first, the model only for a missing bill number, date or total), checks it (GSTIN, sums, "
           "duplicate, date), codes it to the supplier's usual account, sets the pay date (MSME limit), asks the approver "
           "above the limit and saves it as a draft. Anything that fails a check goes to a person.", folder=FOLDER,
           tables=["fin_bills", "fin_suppliers"])
    start(w)
    code(w, "Read by fixed rules", PARSE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.settings.bills || {}; const f = ctx.bill_file || {};
  const bill = readBill(f.text || '', B.own_gstins); bill.file_ref = f.path || f.name || ''; bill.file_name = f.name || '';
  ctx.bill = bill; bill.read_by = 'rules';
  const need = ['bill_no', 'bill_date', 'total'].filter(k => bill[k] == null || bill[k] === '');
  ctx.need_model = !!f.text && bill.kind === 'bill' && bill.text_chars >= 40 && need.length > 0;
  if (ctx.need_model) ctx.document_request = { kind: 'supplier bill (tax invoice)', text: f.text,
    fields: [{ name: 'bill_no', description: 'the invoice or bill number, exactly as printed', required: true },
             { name: 'bill_date', description: 'the invoice date as YYYY-MM-DD (day first in India: 05/03/2027 is 2027-03-05)', required: true },
             { name: 'total', description: 'the grand total in rupees, a number', required: true }] };
  return { json: ctx }; });
""")
    if_(w, "Did we find everything?", "={{ !$json.need_model }}")
    noop(w, "Skip: no AI needed", notes="Lane node: the rules found the bill number, the date and the total.")
    run_sub(w, "Ask the AI", "CORE_SUB_59")
    code(w, "Join what we found", PARSE_JS + r"""
// The rules win; the model only fills a field the rules did not find, and that bill is marked read by the model.
return $input.all().map((item) => { const ctx = item.json; const b = ctx.bill; const d = ((ctx.document || {}).fields) || {};
  if (ctx.need_model) { let used = false;
    if (!b.bill_no && d.bill_no) { const t = String(d.bill_no).trim().match(/[A-Za-z0-9][A-Za-z0-9\/\-]{0,24}/); if (t) { b.bill_no = t[0]; used = true; } }
    if (!b.bill_date && d.bill_date) { b.bill_date = parseDate(String(d.bill_date)); used = !!b.bill_date || used; }
    if (b.total == null && d.total != null) { b.total = num(d.total); used = b.total != null || used; }
    if (used) b.read_by = 'rules + model'; }
  delete ctx.document; delete ctx.document_request; delete ctx.llm;
  ctx.store_request = { action: 'list', table: 'suppliers' };
  return { json: ctx }; });
""")
    run_sub(w, "List suppliers", "CORE_SUB_63")
    code(w, "Find the supplier", PARSE_JS + r"""
// The supplier is found by GSTIN, else by name. Its key also finds earlier bills for the duplicate check.
return $input.all().map((item) => { const ctx = item.json; const b = ctx.bill; const rows = (ctx.store_result || {}).rows || [];
  const s = rows.find(r => b.gstin && String(r.gstin || '').toUpperCase() === String(b.gstin).toUpperCase())
    || rows.find(r => normName(r.name) && normName(r.name) === normName(b.supplier_name)) || null;
  ctx.supplier = s; b.supplier_key = s ? s.record_key : (b.gstin ? String(b.gstin).toUpperCase() : 'name:' + normName(b.supplier_name));
  if (s && s.name) b.supplier_name = s.name;
  ctx.store_request = { action: 'list', table: 'bills', where: [{ field: 'supplier_key', value: b.supplier_key }] };
  delete ctx.store_result; return { json: ctx }; });
""")
    run_sub(w, "Find earlier bills", "CORE_SUB_63")
    code(w, "Check the bill", PARSE_JS + CHECK_JS + TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.settings.bills || {}; const b = ctx.bill;
  const today = localOf(Date.parse(ctx.now) || Date.now(), (ctx.settings.business || {}).timezone).ymd;
  const c = checkBill(b, ctx.supplier, (ctx.store_result || {}).rows || [], B, today); ctx.check = c;
  const key = 'BILL-' + String(ctx.now || '').replace(/[^0-9]/g, '').slice(0, 14) + '-' + String((ctx.bill_file || {}).index ?? 0).padStart(3, '0');
  ctx.bill_row = { record_key: key, supplier_key: b.supplier_key, supplier_name: b.supplier_name || '', gstin: b.gstin || '', bill_no: b.bill_no || '',
    bill_date: b.bill_date || '', lines: JSON.stringify(b.lines || []).slice(0, 4000), taxable: b.taxable ?? '', cgst: b.cgst || 0, sgst: b.sgst || 0,
    igst: b.igst || 0, tds: c.tds || 0, total: b.total ?? '', account: c.account || '', status: c.status, pay_by: c.pay_by || '', msme: c.msme || '',
    file_ref: b.file_ref, check_notes: (c.flags || []).join('; ').slice(0, 1000), read_by: b.read_by, approved_by: '', received_at: ctx.now };
  // Data Table columns are text: every value is saved as a string.
  for (const k of Object.keys(ctx.bill_row)) ctx.bill_row[k] = ctx.bill_row[k] == null ? '' : String(ctx.bill_row[k]);
  ctx.draft = { text: `Bill ${b.bill_no} from ${b.supplier_name} dated ${b.bill_date}: Rs ${b.total} (taxable ${b.taxable}, GST ${Number(b.cgst || 0) + Number(b.sgst || 0) + Number(b.igst || 0)}). ` +
    `Account ${c.account}. Pay by ${c.pay_by}. Above the approval limit of Rs ${B.approval_limit}.`, risk_flags: ['above the approval limit'] };
  ctx.outbound = { to: B.approver || '', channel: 'approval' };
  return { json: ctx }; });
""")
    if_(w, "Is it a big bill?", "={{ $json.check.status === 'awaiting_approval' }}")
    noop(w, "Skip: no yes needed", notes="Lane node: under the limit, or it already goes to a person for a failed check.")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
// Approved only by the approver's answer. No answer keeps it waiting; a rejection is kept as rejected.
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {}; const row = ctx.bill_row;
  if (row.status === 'awaiting_approval') { if (a.decision === 'approved') { row.status = 'approved'; row.approved_by = a.by || 'approver'; }
    else if (a.decision === 'rejected') { row.status = 'rejected'; row.check_notes = ('rejected by the approver ' + (a.note || '')).trim(); } }
  ctx.store_request = { action: 'insert', table: 'bills', data: row };
  return { json: ctx }; });
""")
    run_sub(w, "Save the bill", "CORE_SUB_63")
    code(w, "Write to the team", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.bill_row; const B = ctx.settings.bills || {};
  const person = ['needs_review', 'duplicate', 'not_a_bill', 'credit_note', 'challan'].includes(r.status);
  // A big bill that nobody answered in time must not get lost: it stays out of the books until someone says yes.
  const waits = r.status === 'awaiting_approval';
  ctx.alert = person ? { kind: 'info', urgent: false, title: `Bill to check: ${r.supplier_name || r.file_ref} ${r.bill_no}`.trim(),
    text: `${r.status.replace('_', ' ')}: ${r.check_notes}\nFile: ${r.file_ref}\nTotal: ${r.total}  Account: ${r.account || '-'}  Pay by: ${r.pay_by || '-'}`,
    to_chat_id: B.alert_chat_id || '' }
    : waits ? { kind: 'info', urgent: true, title: `Bill to check: nobody said yes to ${r.supplier_name} ${r.bill_no}`.trim(),
      text: `Rs ${r.total}, above the limit of Rs ${B.approval_limit}. It is not in the books yet.\nTo go on, set its status to approved or rejected in the bills list.\nPay by: ${r.pay_by || '-'}`, to_chat_id: B.alert_chat_id || '' } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.bill_row;
  ctx.result = { bill_key: r.record_key, file: (ctx.bill_file || {}).name || '', status: r.status, supplier: r.supplier_name, bill_no: r.bill_no,
    bill_date: r.bill_date, total: r.total, account: r.account, pay_by: r.pay_by, flags: (ctx.check || {}).flags || [], read_by: r.read_by,
    approved_by: r.approved_by };
  delete ctx.alert; delete ctx.draft; delete ctx.outbound; delete ctx.approval; delete ctx.store_request; delete ctx.store_result;
  return { json: ctx }; });
""")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read by fixed rules", "Did we find everything?")
    w.link("Did we find everything?", "Skip: no AI needed", 0)
    w.link("Did we find everything?", "Ask the AI", 1)
    w.link("Skip: no AI needed", "Join what we found")
    w.link("Ask the AI", "Join what we found")
    w.chain("Join what we found", "List suppliers", "Find the supplier", "Find earlier bills", "Check the bill", "Is it a big bill?")
    w.link("Is it a big bill?", "Ask the approver", 0)
    w.link("Is it a big bill?", "Skip: no yes needed", 1)
    w.link("Ask the approver", "Apply the answer")
    w.link("Skip: no yes needed", "Apply the answer")
    w.chain("Apply the answer", "Save the bill", "Write to the team", "Tell the team", "Build result", "Return")
    w.here = {"from": "Bills come in, and we get one bill at a time.", "job": "We read one bill, check it, and put it in our list of bills.",
              "person": ["Read the bill: who sent it, the number, the date and the total.", "Check it, and see if we have it already.", "Ask for a yes if it is big, and put it in the list."],
              "back": "The result goes back: saved, or waiting for a person to look at it.", "example": "Deccan Cotton Mills sends a bill for Rs 63,158.",
              "people": "A person says yes to big bills, and looks at each bill that has a problem. No money is paid out here."}
    w.example = {"case": "fin2_upload", "call": 0}
    w.step("READ THE BILL",
           ["We look for the supplier, the number, the date, the tax and the total.", "Fixed rules do this work, and most bills need no more.", "If something is missing, the AI reads the bill too.", "A photo has no words to read, so a person enters that bill."],
           "settings.bills.own_gstins. CORE SUB 59 (Extract), only when bill_no, bill_date or total is not found.", "model",
           [["Start", "Read by fixed rules", "Did we find everything?", "Skip: no AI needed", N, "Join what we found"], [N, N, N, "Ask the AI", N, N]], grid=True,
           like="You pick up the bill and read it from top to bottom.", comes_in=["The file {in.bill_file.name}, with the words from it."],
           card=["Who sent it: {out.bill.supplier_name}. Bill number {out.bill.bill_no}, from {out.bill.bill_date|day}.", "The total: Rs {out.bill.total}."])
    w.step("CHECK THE BILL",
           ["We look up the supplier in our list.", "If we have this bill already, we mark it as a copy.", "The same number in a new tax year is a new bill.", "We add up the numbers and check the tax number.", "We pick the usual account, and the day to pay by.", "Small suppliers must be paid sooner, so their day comes earlier."],
           "Tables fin_suppliers, fin_bills. settings.bills: tolerance, max_age_days, accounts, msme_days_*, default_terms_days.", "logic",
           [["List suppliers", "Find the supplier", "Find earlier bills", "Check the bill"]],
           like="You add up the bill and look for it in the old folder.", card=["Problems found: {out.check.flags|count}.", "The account: {out.bill_row.account}. We should pay by {out.bill_row.pay_by|day}.", "Is it above the limit? {out.check.over_limit|yesno}."])
    w.step("GET A YES AND SAVE IT",
           ["A big bill with no problem goes to a person for a yes.", "We save each bill in our list, whatever the answer is.", "If there is a problem, the team gets a message.", "If nobody answers in time, the team hears that too.", "A person pays the bill later, not this workflow."],
           "settings.bills: approval_limit, approver. CORE SUB 55 (approval), CORE SUB 61 (alert). Table fin_bills.", "write",
           [["Is it a big bill?", "Ask the approver", N, "Apply the answer", "Save the bill", "Write to the team", "Tell the team", "Build result", "Return"], [N, "Skip: no yes needed", N, N, N, N, N, N, N]], grid=True,
           like="You show a big bill to your boss, and put it in the folder.", card=["The state of the bill now: {out.result.status}.", "Saved in our list: {rows_added.0.row.supplier_name}, Rs {rows_added.0.row.total}."])
    return w


def sub12(base):
    w = WF("FIN2_SUB_12", "FIN2 SUB 12 Export for the Books", "SUB", SYSTEM,
           "Makes one CSV, in the column layout of the client's books, of every draft or approved bill not yet exported, "
           "writes it to the files folder (not in test mode) and marks those bills exported. A person imports and posts it.",
           folder=FOLDER, tables=["fin_bills", "core_run_log"])
    start(w)
    code(w, "Ask for bills", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'bills', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List bills", "CORE_SUB_63")
    code(w, "Make the list", TZ_JS + r"""
// Only draft and approved bills that were not exported before. A cell with a comma or a quote is quoted.
const ctx = Object.assign({}, $input.first().json); const X = (ctx.settings.bills || {}).export || {}; const cols = X.columns || [];
const rows = ((ctx.store_result || {}).rows || []).filter(r => ['draft', 'approved'].includes(r.status) && !r.exported_at)
  .sort((a, b) => String(a.bill_date).localeCompare(String(b.bill_date)) || String(a.record_key).localeCompare(String(b.record_key)));
const fmt = (k, v) => { if (/date|pay_by/.test(k) && /^\d{4}-\d{2}-\d{2}$/.test(String(v || '')) && X.date_format === 'DD-MM-YYYY') { const [y, m, d] = String(v).split('-'); return `${d}-${m}-${y}`; } return v ?? ''; };
const cell = (v) => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
const csv = [cols.map(c => cell(c[0])).join(',')].concat(rows.map(r => cols.map(c => cell(fmt(c[1], r[c[1]]))).join(','))).join('\n') + '\n';
const day = localOf(Date.parse(ctx.now) || Date.now(), (ctx.settings.business || {}).timezone).ymd;
// Bills that still wait for a yes are not in the file, so the message names them each week.
ctx.waiting_bills = ((ctx.store_result || {}).rows || []).filter(r => r.status === 'awaiting_approval').map(r => `- ${r.supplier_name} ${r.bill_no}: Rs ${r.total}, pay by ${r.pay_by || '-'}`);
ctx.export = { file_name: `bills-${day}.csv`, rows: rows.length, keys: rows.map(r => r.record_key), csv };
const root = String((ctx.settings.intake || {}).files_root || '/home/node/.n8n-files/autoflow').replace(/\/$/, '');
ctx.export.path = `${root}/FIN-2/exports/bills-${day}.csv`; ctx.write_file = rows.length > 0 && ctx.test_mode !== true && !ctx.settings.dry_run;
delete ctx.store_result;
return [{ json: ctx, binary: { data: { data: Buffer.from(csv, 'utf8').toString('base64'), mimeType: 'text/csv', fileName: ctx.export.file_name, fileExtension: 'csv' } } }];
""")
    if_(w, "Save it for real?", "={{ $json.write_file }}")
    noop(w, "Skip: test run", notes="Lane node: in test mode or dry run the CSV is only returned, not written.")
    w.add("Save the file", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "write", "fileName": "={{ $json.export.path }}", "dataPropertyName": "data", "options": {}},
          notes="Writes the CSV on the n8n machine (inside N8N_RESTRICT_FILE_ACCESS_TO).")
    code(w, "Mark the bills", r"""
// A bill is marked only when the file with it was really written. The test link and a dry run write no file, so they mark nothing.
const ctx = Object.assign({}, $('Make the list').first().json); const writes = ctx.write_file === true;
const list = writes && ctx.export.keys.length ? ctx.export.keys.map(k => ({ action: 'update', table: 'bills', data: { record_key: k, exported_at: ctx.now } }))
  : [{ action: 'find', table: 'bills', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the marks", "CORE_SUB_63", each=True)
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Make the list').first().json);
const waits = ctx.waiting_bills || []; const waitText = waits.length ? `Big bills that still wait for a yes (not in the file):\n${waits.join('\n')}` : '';
ctx.alert = ctx.export.rows ? { kind: 'info', title: `${ctx.export.rows} bills ready to import`, text: `File: ${ctx.write_file ? ctx.export.path : ctx.export.file_name + ' (test: not written)'}${waitText ? '\n\n' + waitText : ''}` }
  : waits.length ? { kind: 'info', title: `${waits.length} big bills wait for a yes`, text: waitText } : { skip: true };
ctx.result = { status: 'done', rows: ctx.export.rows, file: ctx.write_file ? ctx.export.path : '', csv: ctx.export.csv };
ctx.path = 'export:' + ctx.export.rows; ctx.record_id = ctx.export.file_name; delete ctx.export; delete ctx.waiting_bills; delete ctx.write_file; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for bills", "List bills", "Make the list", "Save it for real?")
    w.link("Save it for real?", "Save the file", 0)
    w.link("Save it for real?", "Skip: test run", 1)
    w.link("Save the file", "Mark the bills")
    w.link("Skip: test run", "Mark the bills")
    w.chain("Mark the bills", "Save the marks", "Build result", "Tell the owner", "Write run log", "Return")
    w.here = {"from": "The Monday run asks for a list of the new bills.", "job": "We make one file with the new bills, for the person who keeps the books.",
              "person": ["Collect the bills that are not in a list yet.", "Write them in one file, and mark them.", "Tell the owner that the file is ready."], "back": "The result goes back: how many bills, and where the file is.",
              "example": "The bill of Deccan Cotton Mills is in the list this week.", "people": "A person puts the file in the books. This workflow does not do that."}
    w.example = {"case": "fin2_export", "call": 0}
    w.step("MAKE THE LIST", ["We take the bills that are ready and not in a list yet.", "Bills that wait for a person stay out.", "The file has the same columns as the books of the business."],
           "Table fin_bills: status draft or approved, exported_at empty. settings.bills.export (columns, date_format).", "logic", [["Start", "Ask for bills", "List bills", "Make the list"]],
           like="You take the new bills out of the folder and list them.", comes_in=["The Monday run, on {in.now|when}."], card=["Bills in the list: {out.export.rows}. The file is {out.export.file_name}.", "The first line of the file: \"{out.export.csv|line:1}\""])
    w.step("SAVE IT, TELL THE OWNER", ["We save the file in a folder on the server.", "We mark each bill, so it is not in the next list.", "The owner gets a message that the file is ready.", "It also names the big bills that still wait for a yes.", "In a test run no file is saved, and no bill is marked."],
           "settings.intake.files_root (inside N8N_RESTRICT_FILE_ACCESS_TO), settings.dry_run. Table fin_bills: exported_at. CORE SUB 61, CORE SUB 62.", "write",
           [["Save it for real?", "Save the file", N, "Mark the bills", "Save the marks", "Build result", "Tell the owner", "Write run log", "Return"], [N, "Skip: test run", N, N, N, N, N, N, N]], grid=True,
           like="You hand the list to your boss and tick the bills.", card=["Bills in the file: {out.result.rows}.", "Bills marked, so they are not listed again: {rows_updated|count}."])
    return w


def build_fin2(base):
    s = settings_for(base, SYSTEM, TABLES, {}, bills=BILLS,
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "files_root must be inside N8N_RESTRICT_FILE_ACCESS_TO."})
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Home furnishing shop", signature="Team Kaveri Home Store")
    s["approval"] = dict(s.get("approval", {}), test_decision="approve")
    upload = {"make": lambda w: form_trigger(w, "Bill upload form", "fin2-bills", "Add supplier bills",
                                             "Upload one or more bills (PDF). Each one is read, checked and entered as a draft.",
                                             [{"fieldLabel": "Files", "fieldType": "file", "multipleFiles": True,
                                               "acceptFileTypes": ".pdf,.jpg,.jpeg,.png", "requiredField": True}]),
              "channel": "form", "what": "Someone uploads bills", "needs": "settings.intake"}

    def imap(w):
        w.add("ALT: Get mailed bills", "n8n-nodes-base.emailReadImap", 2,
              {"mailbox": "INBOX", "postProcessAction": "read", "format": "resolved", "options": {"customEmailConfig": '["UNSEEN"]'}},
              notes="ALT. Credential: IMAP for the bills mailbox. Attachments arrive as binary. Off until the credential exists.")
        return "ALT: Get mailed bills"
    inbox = {"make": imap, "channel": "email", "what": "A new mail in the bills mailbox (ALT)", "needs": "IMAP credential"}
    weekly = {"make": lambda w: schedule(w, "Each Monday", "20 11 * * 1", notes="11:20 on Mondays (time zone of the business, in the workflow settings)."),
              "channel": "schedule", "what": "Each Monday", "needs": "Nothing"}
    subs = [sub11(base), sub10(base), sub12(base)]
    m1 = main("FIN2_MAIN_01", "FIN2 MAIN 01 Bill Upload", SYSTEM,
              "When someone uploads supplier bills, reads and checks each one (GSTIN, sums, duplicate, date), codes it and "
              "saves it as a draft with a pay date; above the limit the approver decides; a failed check goes to a person.",
              FOLDER, s, "FIN2_SUB_10", [upload], "fin2-main01-test", "Body: {files: [{name, text}], now}.",
              reader={
                  "story": {"job": "When someone uploads a bill, we read it, check it and put it in our list.", "person": ["Take the bills from the upload form.", "Ask the bill desk to enter each one."],
                            "example": "Deccan Cotton Mills sends a bill for Rs 63,158.", "people": "A person says yes to big bills, and looks at each bill that has a problem. No money is paid out here."},
                  "case": "fin2_upload", "title": "TAKE THE BILLS", "desk": "Run the bill desk", "like": "You pick up the bills from the tray.",
                  "what": ["Someone in the office uploads one or more bills in a form.", "A bill can be a file or a photo."], "needs": "Form Trigger, path fin2-bills. settings.intake.",
                  "comes_in": ["The file {in.Files.0.filename}."], "card": ["The file goes on as it came: {out.Files.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE BILL DESK", "like": "You pass the bills to the person who enters them.", "what": ["We start a note with the files and all the settings.", "The desk reads, checks and saves each bill.", "Its result comes back here at the end."],
                           "card": ["Bills entered: {out.result.bills|count}. The first is from {out.result.bills.0.supplier}.", "Its state now: {out.result.bills.0.status}. We should pay by {out.result.bills.0.pay_by|day}."]}})
    m2 = main("FIN2_MAIN_02", "FIN2 MAIN 02 Bills Inbox", SYSTEM,
              "ALT path: reads bills that arrive in the bills mailbox and enters them like the upload form. Stays off until "
              "the IMAP credential is added.", FOLDER, s, "FIN2_SUB_10", [inbox], "fin2-main02-test", "Body: {files: [{name, text}], now}.",
              reader={
                  "story": {"job": "When a bill comes by email, we check it and put it in our list.", "person": ["Take the bills from the mailbox.", "Ask the bill desk to enter each one."],
                            "example": "Metro Movers Transport is new to us, and sends a bill for Rs 3,859.", "people": "A person looks at each bill from a new supplier. No money is paid out here."},
                  "case": "fin2_inbox", "title": "TAKE THE BILLS FROM THE MAIL", "desk": "Run the bill desk", "like": "You open the mailbox and take out the bills.",
                  "what": ["This is a second way in, for bills that come by email.", "It stays off until the mailbox is linked."], "needs": "ALT: IMAP credential for the bills mailbox. Unread mails, attachments as binary.",
                  "comes_in": ["An email with the subject \"{in.subject}\""], "card": ["The email goes on as it came, with its file."],
                  "hand": {"title": "HAND OVER TO THE BILL DESK", "like": "You pass the bills to the person who enters them.", "what": ["We start a note with the files and all the settings.", "The desk reads, checks and saves each bill.", "Its result comes back here at the end."],
                           "card": ["Bills entered: {out.result.bills|count}. The first is from {out.result.bills.0.supplier}.", "Its state now: {out.result.bills.0.status|say:needs_review=a person must look at it;*=saved}. Why: \"{out.result.bills.0.flags.0}\""]}})
    m3 = main("FIN2_MAIN_03", "FIN2 MAIN 03 Export", SYSTEM,
              "Each Monday makes one CSV of the draft and approved bills not yet exported, in the books' layout, for a "
              "person to import and post.", FOLDER, s, "FIN2_SUB_12", [weekly], "fin2-main03-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each Monday we make one file with the new bills, for the books.", "person": ["Start each Monday, at the same time.", "Ask the list desk to make the file and tell the owner."],
                            "example": "The bill of Deccan Cotton Mills is in the list this week.", "people": "A person puts the file in the books. This workflow does not do that."},
                  "case": "fin2_export", "title": "START EACH MONDAY", "desk": "Run the list desk", "like": "You begin the week with the folder of new bills.",
                  "what": ["A clock starts this workflow every Monday, late in the morning."], "needs": "Schedule Trigger, cron 20 11 * * 1.", "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE LIST DESK", "like": "You ask someone to write the list.",
                           "what": ["We start a note with the time and all the settings.", "The desk makes the file and marks the bills.", "Its result comes back here at the end."], "card": ["Bills in the file: {out.result.rows}."]}})
    return subs + [m1, m2, m3]
