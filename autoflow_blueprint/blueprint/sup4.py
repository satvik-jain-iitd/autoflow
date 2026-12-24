"""
sup4.py - SUP-4 Returns and refunds checked (TUC sheet v1, wave 2).

Expert method: a returns desk finds the order, checks the dates against the return window, the item type (some items
cannot be returned), the reason and the proof (a photo for damage, a fault or a wrong item). They apply the written
policy the same way every time and recommend one of: return and refund, exchange, partial refund, or refuse with the
reason. A late claim for our own mistake goes to the manager. Each case gets a reason code so repeat problems show up.
Paying the refund is Finance's job.
The workflow gathers the facts, asks for a missing photo and recommends. A person decides every case and approves every
message. No money moves: an approved refund only becomes a request row for Finance.
  SUP4 MAIN 01 Return Request  a ticket handed over by SUP-2, the return form, or the test webhook -> SUP4 SUB 10
  SUP4 MAIN 02 Photo Upload    the customer adds the photo through the link -> SUP4 SUB 11 -> SUP4 SUB 10 again
"""
from lib import WF, code, if_, noop, run_sub, start, switch, webhook, form_trigger, token
from sysbase import settings_for, main, TZ_JS

SYSTEM = "SUP-4"
FOLDER = "Blueprint / SUP-4 Returns and Refunds Checked"
TABLES = {"orders": "ops_orders", "returns": "sup_returns", "refunds": "fin_refund_requests", "tickets": "sup_tickets"}
N = None

RETURNS = {
    "return_window_days": 10, "exchange_window_days": 15, "simple_case_limit": 5000,
    "non_returnable_categories": ["innerwear", "customised", "clearance", "gift_card"],
    "our_fault_reasons": ["damaged", "defective", "wrong_item", "missing_part"],
    "proof_needed_for": ["damaged", "defective", "wrong_item"],
    "reason_words": {
        "damaged": r"\bin (two|three|four|five|many|several|\d+) pieces\b|\b(toot[aie]|tut[aie]|phat[aie])\b|टूट|फट|टुकड़|\b(damaged|broken|in pieces|shattered|smashed|torn|cracked|tear|ripped|stain(ed)?|dent(ed)?|crushed|burnt|hole)\b",
        "defective": r"\bthen (it )?(just )?stopped\b|\bstopped after\b|\b(chal|kaam)( hi)? nahi (kar )?(rah|kar)|\bkharab\b|काम नहीं कर|चल नहीं रह|खराब|ख़राब|\b(not working|stopped working|does ?n[o']?t work|defect(ive)?|faulty|dead|won'?t (turn on|start|switch on)|zip (is )?stuck|fading|colou?r (ran|bleeds?))\b",
        "wrong_item": r"\b(asked for|ordered|wanted)\b[^.?!]{1,40}\b(you sent|i got|got|received|came)\b|\bgalat (item|colou?r|size|samaa?n|cheez|product|saman|rang)\b|(गलत|ग़लत) (सामान|रंग|साइज़|साइज|चीज़|चीज|प्रोडक्ट)|\b(wrong (item|product|size|colou?r|one|design)|different (item|product|colou?r|design)|not what i ordered|instead of)\b",
        "missing_part": r"\bnahi (tha|thi|mila|mili)\b[^.?!]{0,15}\b(box|dabbe|packet|parcel)\b|\b(box|dabbe|packet|parcel)\b[^.?!]{0,20}\bnahi (tha|thi|hai|mila)\b|(डिब्बे|बॉक्स|पैकेट)[^।?!]{0,20}नहीं|\b(missing|not in the (box|package|parcel)|only (one|two|three|\d+) (of the (\w+ )?\d+ |came|arrived)|incomplete|short by)\b",
        "size_fit": r"\bsizes? too\b|\b(chh?ota|chh?oti|bada|badi|tight|dheel[ai]|lamb[ai]) (pad|hai|ho|size|aa)|(साइज़|साइज)[^।?!]{0,10}(छोट|बड़|बड़|ठीक नहीं)|(छोटा|छोटी|बड़ा|बड़ी|ढीला|टाइट) (है|पड़|पड़)|\b(too (small|big|large|short|long|tight|loose|tall|wide|narrow|thin|thick)|(is ?n[o']?t|is not|not) the right (fit|size)|does ?n[o']?t fit|did ?n[o']?t fit|size (is )?(wrong|small|big)|bigger size|smaller size)\b",
        "changed_mind": r"\bdon'?t want (it|this|them)\b|\b(ab|abhi)? ?nahi chahiye\b|नहीं चाहिए|मन बदल|\b(changed? my mind|no use (for|of)|(bought|ordered) (it |this |them )?by mistake|did ?n[o']?t like|do not like|do ?n[o']?t (like|want|need)|no longer (need|want)|not needed|not required|ordered by mistake|don'?t need it)\b",
    },
    "exchange_words": r"\b(bada|chh?ota|doosra|dusra) (size|piece|wala)\b|\bbadal (do|kar|ke)\b|बदल|\b(exchange|replace(ment)?|swap|another (one|size|piece)|different size|bigger size|smaller size|send (me )?(a |the )?(new|correct|right|proper) one|want the (correct|right) one)\b",
    "order_pattern": r"#?\b([A-Z]{1,3}\d{3,7})\b",
    "desk_owner": "Asha", "manager": "Meera", "photo_form_path": "sup4-photos",
    "_doc": "Windows in days from delivery. Items in non_returnable_categories can be returned only for our own mistake "
            "(damaged, faulty, wrong or missing). A claim for our mistake after the exchange window, or above "
            "simple_case_limit (rupees), is marked for the manager. reason_words decide the reason code.",
}

TEMPLATES = {
    "sup4_ask_photo": "Hi {name},\n\nSorry about the problem with your {item}. Please add a clear photo of it here, so we can sort it out quickly:\n{link}\n\n{signature}",
    "sup4_ask_photo_subject": "A photo of your {item}, please",
    "sup4_return_refund": "Hi {name},\n\nWe can take back your {item} from order {order_no}. Our courier will collect it within 3 working days. Once it reaches us, we will refund Rs {amount} to your original payment method.\n\n{signature}",
    "sup4_return_refund_subject": "Your return for order {order_no}",
    "sup4_exchange": "Hi {name},\n\nWe will exchange your {item} from order {order_no}. Our courier will collect it within 3 working days and bring the replacement.\n\n{signature}",
    "sup4_exchange_subject": "Your exchange for order {order_no}",
    "sup4_partial_refund": "Hi {name},\n\nSorry that part of order {order_no} is missing. We will refund the missing {item}; a team member will confirm the amount with you today.\n\n{signature}",
    "sup4_partial_refund_subject": "The missing item in order {order_no}",
    "sup4_refuse": "Hi {name},\n\nThank you for writing to us about your {item} from order {order_no}. We are sorry, we cannot take it back: {why}.\n\nIf something is wrong with the item itself, reply with a photo and we will look again.\n\n{signature}",
    "sup4_refuse_subject": "About your return request for order {order_no}",
}

# Pure policy: request, order and open returns in, one recommendation out. Shared with the tests.
POLICY_JS = TZ_JS + r"""
const lowS = (x) => String(x || '').toLowerCase();
const policy = (req, orders, returns, R, now, tz) => {
  const text = ' ' + lowS(req.text).replace(/[’']/g, "'") + ' ';
  const out = { next: 'person', rec: '', reason: '', reason_code: '', question: '', order: null, item: null, days: null, amount: 0, exception: '' };
  // 1. The order: a number in the message (only theirs), else their one delivered order within the exchange window.
  const mine = orders.filter(o => lowS(o.customer_email) === lowS(req.email));
  const nums = Array.from(String(req.text || '').toUpperCase().matchAll(new RegExp(R.order_pattern || '#?\\b([A-Z]{1,3}\\d{3,7})\\b', 'g'))).map(m => m[1]).concat(req.order ? [String(req.order).toUpperCase()] : []);
  let order = null;
  if (nums.length) { order = mine.find(o => nums.includes(String(o.record_key).toUpperCase())) || null;
    if (!order) { out.question = `Order ${nums[0]} is not one of this customer's orders: which order is it?`; out.reason_code = 'which_order'; return out; } }
  else { const recent = mine.filter(o => o.status === 'delivered' && o.delivered_at && daysBetween(Date.parse(o.delivered_at), now, tz) <= Number(R.exchange_window_days || 15));
    if (recent.length === 1) order = recent[0];
    else { out.question = recent.length ? `More than one recent order (${recent.map(o => o.record_key).join(', ')}): which order is it?` : 'No recent delivered order for this customer: which order is it?'; out.reason_code = 'which_order'; return out; } }
  out.order = order.record_key;
  const open = returns.find(r => r.order_key === order.record_key && r.record_key !== req.return_key && !['closed', 'decided', 'duplicate'].includes(r.status));
  if (open) { out.question = `A return for order ${order.record_key} is already open (${open.record_key}): same request?`; out.reason_code = 'already_open'; return out; }
  if (order.status !== 'delivered') { out.question = `Order ${order.record_key} is not delivered yet (${order.status}): cancel it instead?`; out.reason_code = 'not_delivered'; return out; }
  // 2. The item: named in the message, or the only one in the order.
  let items = []; try { items = JSON.parse(order.items || '[]'); } catch (e) { items = []; }
  const named = items.filter(it => String(it.name || '').toLowerCase().split(/\s+/).filter(w => w.length > 3).some(w => text.includes(' ' + w)));
  const item = named.length === 1 ? named[0] : items.length === 1 ? items[0] : null;
  if (!item) { out.question = `Which item from order ${order.record_key}? (${items.map(i => i.name).join(', ')})`; out.reason_code = 'which_item'; return out; }
  // An item that was already taken back, swapped or refunded is not decided a second time by the rules: a person looks.
  const done = returns.find(r => r.order_key === order.record_key && r.record_key !== req.return_key && r.status === 'decided' && r.decision === 'approved' && ['return_refund', 'partial_refund', 'exchange'].includes(r.recommendation) && lowS(r.item) === lowS(item.name));
  if (done) { out.item = item.name; out.question = `${item.name} from order ${order.record_key} was already settled (${done.recommendation.replace('_', ' ')}, ${done.record_key}): is this a new problem?`; out.reason_code = 'already_settled'; return out; }
  out.item = item.name; out.amount = Math.round(Number(item.price || 0) * Number(item.qty || 1) * 100) / 100;
  // 3. The reason, by the policy's words. Our own mistakes first.
  const codes = Object.entries(R.reason_words || {}).filter(([k, re]) => new RegExp(re, 'i').test(text)).map(([k]) => k);
  const fault = (R.our_fault_reasons || []).find(k => codes.includes(k));
  const code = fault || codes[0] || '';
  if (!code) { out.question = 'What is wrong with the item? (damaged, faulty, wrong item, size, or no longer needed)'; out.reason_code = 'reason'; return out; }
  out.reason_code = code;
  const days = daysBetween(Date.parse(order.delivered_at), now, tz); out.days = days;
  const wantsExchange = new RegExp(R.exchange_words, 'i').test(text);
  const ours = (R.our_fault_reasons || []).includes(code);
  const cat = String(item.category || '').toLowerCase();
  out.next = 'recommend';
  if (!ours) {
    if ((R.non_returnable_categories || []).includes(cat)) { out.rec = 'refuse'; out.reason = `${item.name} is a ${cat.replace('_', ' ')} item, which cannot be returned unless it is faulty, damaged or wrong`; }
    else if (days > Number(R.return_window_days)) {
      if (wantsExchange && code === 'size_fit' && days <= Number(R.exchange_window_days)) { out.rec = 'exchange'; out.reason = `size exchange within ${R.exchange_window_days} days (day ${days})`; }
      else { out.rec = 'refuse'; out.reason = `it was delivered ${days} days ago and returns are open for ${R.return_window_days} days`; } }
    else if (wantsExchange && code === 'size_fit') { out.rec = 'exchange'; out.reason = `size exchange within ${R.return_window_days} days (day ${days})`; }
    else { out.rec = 'return_refund'; out.reason = `${code.replace('_', ' ')} within ${R.return_window_days} days (day ${days})`; }
  } else {
    if (days > Number(R.exchange_window_days)) { out.next = 'person'; out.rec = ''; out.question = `${code.replace('_', ' ')} reported ${days} days after delivery (after ${R.exchange_window_days} days): the manager decides`; out.reason_code = 'late_claim'; return out; }
    if ((R.proof_needed_for || []).includes(code) && !req.has_photo) { out.next = 'ask_proof'; out.reason = `${code.replace('_', ' ')}: a photo is needed first`; return out; }
    if (code === 'missing_part') { out.rec = 'partial_refund'; out.reason = `missing part reported on day ${days}`; }
    else if (wantsExchange) { out.rec = 'exchange'; out.reason = `${code.replace('_', ' ')} with a photo, exchange asked (day ${days})`; }
    else { out.rec = 'return_refund'; out.reason = `${code.replace('_', ' ')} with a photo (day ${days})`; }
  }
  if (out.amount > Number(R.simple_case_limit || 0) && out.rec !== 'refuse') out.exception = `Rs ${out.amount} is above the simple-case limit of Rs ${R.simple_case_limit}: the manager decides`;
  return out;
};
"""


SAVE_JS = r"""
// One row per case: inserted the first time, updated after a photo arrives.
return $input.all().map((item) => { const ctx = item.json; const row = Object.assign({}, ctx.return_row); const exists = row.exists === 'yes'; delete row.exists;
  for (const k of Object.keys(row)) row[k] = row[k] == null ? '' : String(row[k]);
  if (exists) delete row.created_at;
  ctx.store_request = { action: exists ? 'update' : 'insert', table: 'returns', data: row };
  return { json: ctx }; });
"""
BUILD_JS = r"""
return $input.all().map((item) => { const ctx = item.json; const p = ctx.policy || {}; const r = ctx.return_row;
  ctx.result = { return_key: r.record_key, next: p.next, recommendation: r.recommendation, reason: r.reason, reason_code: r.reason_code, question: r.open_question,
    order: r.order_key, item: r.item, amount: Number(r.amount || 0), exception: p.exception || '', decision: r.decision || '', refund_requested: !!ctx.refund_requested,
    upload_link: r.upload_link || '', token: r.token || '', send_status: (ctx.sent || {}).status || '', text: ctx.test_mode ? (ctx.draft || {}).text : undefined };
  ctx.path = 'return:' + (p.next === 'recommend' ? p.rec : p.next); delete ctx.store_request; delete ctx.store_result; delete ctx.alert;
  return { json: ctx }; });
"""


def sub10(base):
    w = WF("SUP4_SUB_10", "SUP4 SUB 10 Check Return", "SUB", SYSTEM,
           "Checks one return or refund request against the written policy: finds the order and the item, the reason, the "
           "days since delivery, the item type and the photo. Recommends return and refund, exchange, partial refund or "
           "refuse; asks for a photo when one is needed; sends an unclear case to a person with the open question. A person "
           "approves every reply; an approved refund becomes a request for Finance. No money moves.",
           folder=FOLDER, tables=["ops_orders", "sup_returns", "fin_refund_requests", "sup_tickets", "core_run_log"])
    start(w)
    code(w, "Read the request", r"""
// From SUP-2: ctx.message, ctx.ticket. From the form or the test webhook: raw = { name, email, text, order, photos, ticket_key }.
// From SUP4 SUB 11 (photo added): raw also carries return_key and has_photo.
return $input.all().map((item) => { const ctx = item.json; const m = ctx.message || {}; const r = ctx.raw || {};
  ctx.req = { name: (m.sender || {}).name || r.name || r.Name || '', email: String((m.sender || {}).email || r.email || r.Email || '').toLowerCase().trim(),
    text: m.text || r.text || r['What is wrong?'] || '', order: String(r.order || r['Order number'] || '').trim(), ticket_key: (ctx.ticket || {}).ticket_key || r.ticket_key || '',
    return_key: r.return_key || '', asked_at: r.asked_at || '', has_photo: !!(r.has_photo || (Array.isArray(r.photos) && r.photos.length)) };
  ctx.record_id = ctx.req.return_key || ctx.req.ticket_key || ctx.req.email;
  ctx.store_request = { action: 'list', table: 'orders', where: [{ field: 'customer_email', value: ctx.req.email || '__none__' }], limit: 1000 };
  return { json: ctx }; });
""")
    run_sub(w, "List their orders", "CORE_SUB_63")
    code(w, "Ask for returns", "return $input.all().map((item) => { const ctx = item.json; ctx._orders = (ctx.store_result || {}).rows || []; "
         "ctx.store_request = { action: 'list', table: 'returns', where: [{ field: 'customer_email', value: ctx.req.email || '__none__' }], limit: 1000 }; return { json: ctx }; });")
    run_sub(w, "List their returns", "CORE_SUB_63")
    code(w, "Apply the policy", POLICY_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {}; const tz = (ctx.settings.business || {}).timezone;
  const rets = (ctx.store_result || {}).rows || []; const p = policy(ctx.req, ctx._orders || [], rets, R, Date.parse(ctx.req.asked_at) || Date.parse(ctx.now), tz); ctx.policy = p;
  const key = ctx.req.return_key || ('RET-' + String(ctx.now || '').replace(/[^0-9]/g, '').slice(0, 14) + '-' + (ctx.req.email.split('@')[0] || 'x').replace(/[^a-z0-9]/g, '').slice(0, 8));
  ctx.return_row = { record_key: key, ticket_key: ctx.req.ticket_key, order_key: p.order || '', customer_email: ctx.req.email, customer_name: ctx.req.name,
    message: String(ctx.req.text).slice(0, 1000), item: p.item || '', reason_code: p.reason_code, days_since_delivery: p.days == null ? '' : String(p.days),
    eligible: p.next === 'recommend' ? (p.rec === 'refuse' ? 'no' : 'yes') : '', recommendation: p.next === 'recommend' ? p.rec : p.next === 'ask_proof' ? 'ask_proof' : 'person',
    reason: p.reason || '', open_question: p.question || '', amount: String(p.amount || 0), proof: ctx.req.has_photo ? 'yes' : '',
    // A second request about a case already open is kept as a pointer (status duplicate), so it never blocks the first case.
    approver: p.exception ? (R.manager || '') : (R.desk_owner || ''), status: p.next === 'ask_proof' ? 'waiting_proof' : p.reason_code === 'already_open' ? 'duplicate' : 'with_person',
    created_at: ctx.now, updated_at: ctx.now, exists: rets.some(r => r.record_key === key) ? 'yes' : '' };
  const B = ctx.settings.business || {}; const f = { item: p.item || 'item', order_no: p.order || '', amount: String(p.amount || 0) };
  if (p.next === 'recommend') ctx.draft_request = { template_key: 'sup4_' + p.rec, to_name: ctx.req.name, fields: p.rec === 'refuse' ? Object.assign(f, { why: p.reason }) : f };
  delete ctx._orders; delete ctx.store_result; delete ctx.store_request;
  return { json: ctx }; });
""")
    switch(w, "Are the rules clear?", "={{ $json.policy.next }}", ["recommend", "ask_proof", "person"], fallback=False,
           labels={"recommend": "The rules are clear", "ask_proof": "A photo is missing", "person": "A person must look"})
    noop(w, "Skip: rules are clear", notes="Lane node: the policy gives a clear recommendation; the reply says it, and a person approves.")
    token(w, "Make private code", notes="Random token for the one-time photo link.")
    code(w, "Ask for the link", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {};
  ctx.return_row.token = ctx.token; ctx.intake_request = { action: 'make_link', form_path: R.photo_form_path || 'sup4-photos', token: ctx.token };
  return { json: ctx }; });
""")
    run_sub(w, "Make the photo link", "CORE_SUB_66")
    code(w, "Ask for a photo", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.return_row.upload_link = (ctx.intake || {}).link || '';
  ctx.draft_request = { template_key: 'sup4_ask_photo', to_name: ctx.req.name, fields: { item: ctx.policy.item || 'item', link: ctx.return_row.upload_link } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the reply", "CORE_SUB_54")
    code(w, "Prepare the reply", r"""
// The card names the recommendation, the reason and who decides. Every reply waits for a person.
return $input.all().map((item) => { const ctx = item.json; const p = ctx.policy;
  ctx.draft.needs_approval = true;
  ctx.draft.risk_flags = [p.next === 'ask_proof' ? 'photo request' : `Recommendation: ${p.rec.replace('_', ' ')} (${p.reason})`, `Order ${p.order}, ${p.item}, Rs ${p.amount}`]
    .concat(p.exception ? [p.exception] : [`Decides: ${ctx.return_row.approver}`]);
  ctx.outbound = { channel: 'email', to: ctx.req.email, subject: ctx.draft.subject, text: ctx.draft.text };
  return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Read the decision", r"""
// A person's yes decides the case. Only an approved refund becomes a request for Finance (status requested). Nothing is paid.
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {}; const row = ctx.return_row; const p = ctx.policy;
  const yes = a.decision === 'approved';
  // A dry run outside test mode reaches no customer, so it decides nothing: the case stays open, and Finance gets no request.
  const live = !ctx.settings.dry_run || ctx.test_mode === true;
  if (!yes) { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); } else ctx.outbound.text = a.final_text || ctx.outbound.text;
  if (p.next === 'recommend' && !live) row.status = 'with_person';
  else if (p.next === 'recommend') { row.decision = a.decision || 'no answer'; row.decided_by = a.by || ''; row.decided_at = ctx.now; row.status = yes ? 'decided' : 'with_person'; }
  const refund = live && yes && p.next === 'recommend' && ['return_refund', 'partial_refund'].includes(p.rec);
  ctx.store_request = refund ? { action: 'insert', table: 'refunds', data: { record_key: 'RF-' + row.record_key, return_key: row.record_key, order_key: row.order_key,
      customer_email: row.customer_email, amount: p.rec === 'partial_refund' ? '' : String(p.amount), method: 'original payment', status: 'requested',
      approved_by: a.by || '', requested_at: ctx.now, paid_at: '' } }
    : { action: 'find', table: 'refunds', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.refund_requested = refund;
  // No other workflow reads the refund list, so the money team gets a message too.
  ctx.alert = refund ? { kind: 'info', title: `Refund to pay: ${row.order_key || row.customer_email}`, text: `${a.by || 'A person'} said yes to a refund for ${row.customer_name || row.customer_email}${row.order_key ? ', order ' + row.order_key : ''}. ` +
    `${p.rec === 'partial_refund' ? 'It is for a part of the order, so please check the amount.' : 'Amount: Rs ' + p.amount + '.'} Please pay it back the way the customer paid, and fill in the day in the refund list. Request RF-${row.record_key}.` } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Save finance request", "CORE_SUB_63")
    run_sub(w, "Tell the money team", "CORE_SUB_61")
    run_sub(w, "Send the reply", "CORE_SUB_56")
    code(w, "Write the question", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {}; const r = ctx.return_row;
  const who = r.reason_code === 'late_claim' ? (R.manager || '') : (R.desk_owner || '');
  r.approver = who;
  ctx.alert = { kind: 'info', title: `Return request needs ${who || 'a person'}: ${r.reason_code.replace('_', ' ')}`,
    text: `Open question: ${r.open_question}\nCustomer: ${r.customer_name || r.customer_email}${r.order_key ? ', order ' + r.order_key : ''}\nThey wrote: "${String(r.message).slice(0, 300)}"` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    code(w, "List what to save", SAVE_JS)
    run_sub(w, "Save the case", "CORE_SUB_63")
    for end in ("", " (person)"):
        if end:
            code(w, "List what to save (person)", SAVE_JS)
            run_sub(w, "Save the case (person)", "CORE_SUB_63")
        else:
            code(w, "Mark the ticket", r"""
// The customer has an answer now, so the ticket from the support desk is marked as answered. Without this its clock would still warn.
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || ''; const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run'); const key = ctx.req.ticket_key;
  ctx.store_request = ok && key ? { action: 'update', table: 'tickets', data: { record_key: key, first_reply_at: ctx.now, updated_at: ctx.now } }
    : { action: 'find', table: 'tickets', where: [{ field: 'record_key', value: '__none__' }] };
  return { json: ctx }; });
""")
            run_sub(w, "Save on the ticket", "CORE_SUB_63")
        code(w, f"Build result{end}", BUILD_JS)
        run_sub(w, f"Write run log{end}", "CORE_SUB_62")
        code(w, f"Return{end}", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the request", "List their orders", "Ask for returns", "List their returns", "Apply the policy", "Are the rules clear?")
    w.link("Are the rules clear?", "Skip: rules are clear", 0)
    w.link("Are the rules clear?", "Make private code", 1)
    w.link("Are the rules clear?", "Write the question", 2)
    w.link("Skip: rules are clear", "Write the reply")
    w.chain("Make private code", "Ask for the link", "Make the photo link", "Ask for a photo")
    w.link("Ask for a photo", "Write the reply")
    w.chain("Write the reply", "Prepare the reply", "Ask the approver", "Read the decision", "Save finance request", "Tell the money team", "Send the reply", "List what to save")
    w.chain("Write the question", "Tell a person", "List what to save (person)", "Save the case (person)", "Build result (person)", "Write run log (person)", "Return (person)")
    w.chain("List what to save", "Save the case", "Mark the ticket", "Save on the ticket", "Build result", "Write run log", "Return")
    w.here = {"from": "A customer wants to return something, or wants the money back.", "job": "We check the request against our rules, and a person decides.",
              "person": ["Read the request and find the order.", "Check the date, the item and the photo against the rules.", "Answer the customer after a yes, and tell the finance team."],
              "back": "The result goes back: what the rules say, and what we did.", "example": "Priya writes that a lamp arrived broken, and then adds a photo.",
              "people": "A person decides every case, and no money moves here."}
    w.example = {"case": "sup4_photo", "call": 0}
    w.step("READ THE REQUEST",
           ["We read what the customer wrote, and look for a photo.", "Then we look up their orders and their earlier returns."],
           "Tables ops_orders, sup_returns (CORE SUB 63).", "input", [["Start", "Read the request", "List their orders", "Ask for returns", "List their returns"]],
           like="You read the letter and take out the file of this customer.",
           comes_in=["A request from {in.raw.name}: \"{in.raw.text}\""], card=["Is there a photo? {out.req.has_photo|yesno}.", "Orders of this customer: {out._orders|count}."])
    w.step("CHECK IT AGAINST THE RULES",
           ["We find the order and the item, and count the days since it came.", "The days count from the first message, also when a photo comes later.", "Our written rules say what can be returned, and for how long.", "An item that we took back before goes to a person.",
            "If a photo is needed and missing, we ask for one with a private link.", "If something is not clear, we do not guess, and a person gets the question."],
           "settings.returns: return_window_days, exchange_window_days, reason_words, non_returnable_categories, proof_needed_for, simple_case_limit. CORE SUB 66 (photo link), CORE SUB 61.",
           "logic",
           [["Apply the policy", "Are the rules clear?", "Skip: rules are clear", N, N, N], [N, N, "Make private code", "Ask for the link", "Make the photo link", "Ask for a photo"], [N, N, "Write the question", "Tell a person", N, N]], grid=True,
           like="You put the request next to the rule book and check line by line.",
           card=["The item: {out.policy.item}, Rs {out.policy.amount}. Days since it came: {out.policy.days}.", "What the rules say: {out.policy.rec|say:return_refund=take it back, and give the money back;exchange=exchange it;partial_refund=give part of the money back;refuse=say no;ask_proof=ask for a photo;person=a person must look}.", "The reason: {out.policy.reason}."])
    w.step("ANSWER THE CUSTOMER",
           ["We write the answer that fits the rules.", "A person says yes or no, and that decides the case.", "If the money goes back, the finance team gets a request to pay it.",
            "Then the answer goes out, and we save the case.", "If it came from the support desk, its ticket is marked as answered.", "The bottom row saves a case that a person must still look at."],
           "settings.templates.sup4_* (CORE SUB 54), CORE SUB 55, tables fin_refund_requests, sup_returns, sup_tickets (CORE SUB 63), CORE SUB 56, CORE SUB 62.",
           "write",
           [["Write the reply", "Prepare the reply", "Ask the approver", "Read the decision", "Save finance request", "Tell the money team", "Send the reply", "List what to save", "Save the case", "Mark the ticket", "Save on the ticket", "Build result", "Write run log", "Return"], [N]*14,
            ["List what to save (person)", "Save the case (person)", "Build result (person)", "Write run log (person)", "Return (person)", N, N, N, N, N, N, N, N, N]], grid=True,
           like="You write the answer, show it to your boss, and file the case.",
           card=["The answer says: \"{out.draft.text|line:2|sentence}\"", "The decision: {out.result.decision}. Did finance get a request? {out.result.refund_requested|yesno}.", "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    return w


def sub11(base):
    w = WF("SUP4_SUB_11", "SUP4 SUB 11 Photo Received", "SUB", SYSTEM,
           "Takes the photo a customer added through the one-time link: finds the case by its token, saves the files "
           "(CORE SUB 66) and checks the case again with the photo (SUP4 SUB 10).", folder=FOLDER, tables=["sup_returns"])
    start(w)
    code(w, "Read the upload", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; ctx.upload_token = String(r.token || '').trim();
  ctx.store_request = { action: 'find', table: 'returns', where: [{ field: 'token', value: ctx.upload_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find the case", "CORE_SUB_63")
    code(w, "Check the link", r"""
const up = $('Read the upload').first();
return $input.all().map((item) => { const ctx = item.json; const C = ((ctx.store_result || {}).rows || [])[0] || null; const raw = ctx.raw || {};
  ctx.case = C; ctx.stop = !C ? 'invalid link' : C.status !== 'waiting_proof' ? 'this case is not waiting for a photo' : '';
  ctx.intake_request = { action: 'save', folder: `SUP-4/${(C || {}).record_key || 'unknown'}`, files: (raw.photos || raw.files || []).map(f => ({ name: f.name, size: f.size, mime: f.mime })) };
  delete ctx.store_result; return { json: ctx, binary: up.binary }; });
""")
    if_(w, "Is the link good?", "={{ !$json.stop }}")
    run_sub(w, "Save the photos", "CORE_SUB_66")
    code(w, "Prepare a new check", r"""
// The same request, now with the photo, goes through the policy again; the case keeps its key. The days count from the first message.
return $input.all().map((item) => { const ctx = item.json; const C = ctx.case; const files = (ctx.intake || {}).files || [];
  ctx.raw = { name: C.customer_name, email: C.customer_email, text: C.message, order: C.order_key, ticket_key: C.ticket_key, return_key: C.record_key, asked_at: C.created_at,
    has_photo: files.length > 0, photos: files.map(f => ({ name: f.name })) };
  delete ctx.intake; delete ctx.intake_request; delete ctx.case; return { json: ctx }; });
""")
    run_sub(w, "Check the case", "SUP4_SUB_10")
    code(w, "Note the refusal", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'refused', why: ctx.stop }; return { json: ctx }; });
""")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    code(w, "Return (refused)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for a bad link. ctx.result.")
    w.chain("Start", "Read the upload", "Find the case", "Check the link", "Is the link good?")
    w.link("Is the link good?", "Save the photos", 0)
    w.link("Is the link good?", "Note the refusal", 1)
    w.chain("Save the photos", "Prepare a new check", "Check the case", "Return")
    w.link("Note the refusal", "Return (refused)")
    w.here = {"from": "A customer adds a photo through the private link.", "job": "We save the photo and check the return again.",
              "person": ["Find the case that waits for this photo.", "Save the photo, and check the case once more."], "back": "The result of the new check goes back, or why the link failed.",
              "example": "Priya adds a photo of the broken lamp.", "people": "A person still decides the case after the new check."}
    w.example = {"case": "sup4_photo", "call": 0}
    w.step("FIND THE CASE",
           ["The private code in the link belongs to one case.", "The case must still be waiting for a photo.", "If the link is wrong or old, the bottom row ends the run."],
           "Table sup_returns, found by its token (CORE SUB 63).", "input",
           [["Start", "Read the upload", "Find the case", "Check the link", "Is the link good?", N, N], [N, N, N, N, N, "Note the refusal", "Return (refused)"]], grid=True,
           like="You look for the case that belongs to this photo.", comes_in=["A form with a photo, sent through the private link."],
           card=["It is the case of {out.case.customer_name}, about order {out.case.order_key}.", "The case says: {out.case.status|say:waiting_proof=waiting for a photo;*=not waiting}."])
    w.step("SAVE THE PHOTO, CHECK AGAIN",
           ["We save the photo in the folder of this case.", "Then the returns desk checks the case again, now with the photo."],
           "CORE SUB 66 (save files), SUP4 SUB 10.", "write", [["Save the photos", "Prepare a new check", "Check the case", "Return"]],
           like="You put the photo in the file and pass it to the returns desk.",
           card=["What the rules say now: {out.result.recommendation|say:return_refund=take it back, and give the money back;exchange=exchange it;partial_refund=give part of the money back;refuse=say no;ask_proof=ask for a photo;person=a person must look}.", "The decision: {out.result.decision}."])
    return w


def build_sup4(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, returns=RETURNS,
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "base_url: the public address of this n8n, for the photo link."})
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Online store", signature="Team Kaveri Home Store")
    form = {"make": lambda w: form_trigger(w, "Return form", "sup4-return", "Return or refund request",
                                           "Tell us what is wrong and we will get back to you within one working day.",
                                           [{"fieldLabel": "Name", "requiredField": True}, {"fieldLabel": "Email", "requiredField": True},
                                            {"fieldLabel": "Order number"}, {"fieldLabel": "What is wrong?", "fieldType": "textarea", "requiredField": True}]),
            "channel": "form", "what": "A customer fills the return form", "needs": "Nothing"}
    hook = {"make": lambda w: webhook(w, "Return ticket", "sup4-return-ticket", respond="onReceived", auth=True),
            "channel": "handoff", "what": "A return ticket from another tool (SUP-2 calls SUP4 SUB 10 directly)", "needs": "Header Auth 'AutoFlow Intake Key'"}
    photos = {"make": lambda w: form_trigger(w, "Photo upload form", "sup4-photos", "Add a photo",
                                             "Add a clear photo of the item and the problem.",
                                             [{"fieldLabel": "Photos", "fieldType": "file", "multipleFiles": True, "acceptFileTypes": ".jpg,.jpeg,.png,.pdf", "requiredField": True},
                                              {"fieldType": "hiddenField", "fieldName": "token"}]),
              "channel": "form", "what": "The customer adds a photo through the link", "needs": "settings.intake"}
    subs = [sub10(base), sub11(base)]
    m1 = main("SUP4_MAIN_01", "SUP4 MAIN 01 Return Request", SYSTEM,
              "Checks a return or refund request against the written policy and recommends; asks for a photo when needed; an "
              "unclear case goes to a person with the open question. A person approves every reply. No money moves.",
              FOLDER, s, "SUP4_SUB_10", [form, hook], "sup4-main01-test", "Body: {name, email, text, order, photos, now}.",
              reader={
                  "story": {"job": "A customer wants to give something back, and we check our rules.",
                            "person": ["Take the return form from the customer.", "Pass it to the returns desk, which checks the rules.", "A person decides, and the customer gets an answer."],
                            "example": "Priya writes that a lamp arrived broken.", "people": "A person decides every case, and no money moves here."},
                  "case": "sup4_return", "title": "TAKE THE FORM", "desk": "Run the returns desk", "like": "You take a return slip from the customer.",
                  "what": ["The customer fills in a short return form.", "Another tool can also pass a ticket to us."],
                  "needs": "Form Trigger, path sup4-return. Webhook POST sup4-return-ticket, Header Auth 'AutoFlow Intake Key'. SUP2 calls SUP4 SUB 10 directly.",
                  "comes_in": ["The form from {in.Name}: \"{in.What is wrong?}\""], "card": ["The form goes on as it came, from {out.Email}."],
                  "hand": {"title": "HAND OVER TO THE RETURNS DESK", "like": "You pass the slip to the person who knows the rules.",
                           "what": ["We start a note with the form and all the settings.", "The desk checks the rules, and asks for a photo if one is missing.", "Its result comes back here at the end."],
                           "card": ["What the rules say: {out.result.recommendation|say:ask_proof=a photo is needed first;person=a person must look;*=clear}.", "The case is about order {out.result.order}, a {out.result.item}."]}})
    m2 = main("SUP4_MAIN_02", "SUP4 MAIN 02 Photo Upload", SYSTEM,
              "When a customer adds the photo through the link, checks the case again with it.", FOLDER, s, "SUP4_SUB_11",
              [photos], "sup4-main02-test", "Body: {token, photos: [{name}], now}.",
              reader={
                  "story": {"job": "When a customer adds the missing photo, we check the return again.",
                            "person": ["Take the photo from the customer.", "Pass it to the photo desk, which finds the case and checks it again."],
                            "example": "Priya adds a photo of the broken lamp.", "people": "A person still decides the case after the new check."},
                  "case": "sup4_photo", "title": "TAKE THE PHOTO", "desk": "Run the photo desk", "like": "You take a photo from the customer.",
                  "what": ["Our email has a link to a small form for photos.", "The link carries a private code that belongs to one case."],
                  "needs": "Form Trigger, path sup4-photos, with the hidden field token. settings.intake.",
                  "comes_in": ["The photo {in.Photos.0.filename}, sent through the private link."], "card": ["The photo goes on as it came: {out.Photos.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE PHOTO DESK", "like": "You pass the photo to the person with the files.",
                           "what": ["We start a note with the photo and all the settings.", "The desk saves the photo and checks the case again.", "Its result comes back here at the end."],
                           "card": ["What the rules say now: {out.result.recommendation|say:return_refund=take it back, and give the money back;exchange=exchange it;partial_refund=give part of the money back;refuse=say no;ask_proof=ask for a photo;person=a person must look}.", "Did finance get a request? {out.result.refund_requested|yesno}."]}})
    return subs + [m1, m2]
