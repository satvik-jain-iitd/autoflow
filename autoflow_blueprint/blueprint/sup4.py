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
        "damaged": r"\b(damaged|broken|in pieces|shattered|smashed|torn|cracked|tear|ripped|stain(ed)?|dent(ed)?|crushed|burnt|hole)\b",
        "defective": r"\b(not working|stopped working|does ?n[o']?t work|defect(ive)?|faulty|dead|won'?t (turn on|start|switch on)|zip (is )?stuck|fading|colou?r (ran|bleeds?))\b",
        "wrong_item": r"\b(wrong (item|product|size|colou?r|one|design)|different (item|product|colou?r|design)|not what i ordered|instead of)\b",
        "missing_part": r"\b(missing|not in the (box|package|parcel)|only (one|two|three|\d+) (of the (\w+ )?\d+ |came|arrived)|incomplete|short by)\b",
        "size_fit": r"\b(too (small|big|large|short|long|tight|loose|tall|wide|narrow|thin|thick)|(is ?n[o']?t|is not|not) the right (fit|size)|does ?n[o']?t fit|did ?n[o']?t fit|size (is )?(wrong|small|big)|bigger size|smaller size)\b",
        "changed_mind": r"\b(changed? my mind|no use (for|of)|(bought|ordered) (it |this |them )?by mistake|did ?n[o']?t like|do not like|do ?n[o']?t (like|want|need)|no longer (need|want)|not needed|not required|ordered by mistake|don'?t need it)\b",
    },
    "exchange_words": r"\b(exchange|replace(ment)?|swap|another (one|size|piece)|different size|bigger size|smaller size|send (me )?(a |the )?(new|correct|right|proper) one|want the (correct|right) one)\b",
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
           folder=FOLDER, tables=["ops_orders", "sup_returns", "fin_refund_requests", "core_run_log"])
    start(w)
    code(w, "Read the request", r"""
// From SUP-2: ctx.message, ctx.ticket. From the form or the test webhook: raw = { name, email, text, order, photos, ticket_key }.
// From SUP4 SUB 11 (photo added): raw also carries return_key and has_photo.
return $input.all().map((item) => { const ctx = item.json; const m = ctx.message || {}; const r = ctx.raw || {};
  ctx.req = { name: (m.sender || {}).name || r.name || r.Name || '', email: String((m.sender || {}).email || r.email || r.Email || '').toLowerCase().trim(),
    text: m.text || r.text || r['What is wrong?'] || '', order: String(r.order || r['Order number'] || '').trim(), ticket_key: (ctx.ticket || {}).ticket_key || r.ticket_key || '',
    return_key: r.return_key || '', has_photo: !!(r.has_photo || (Array.isArray(r.photos) && r.photos.length)) };
  ctx.record_id = ctx.req.return_key || ctx.req.ticket_key || ctx.req.email;
  ctx.store_request = { action: 'list', table: 'orders', where: [{ field: 'customer_email', value: ctx.req.email || '__none__' }], limit: 1000 };
  return { json: ctx }; });
""")
    run_sub(w, "Their orders", "CORE_SUB_63")
    code(w, "Ask for returns", "return $input.all().map((item) => { const ctx = item.json; ctx._orders = (ctx.store_result || {}).rows || []; "
         "ctx.store_request = { action: 'list', table: 'returns', where: [{ field: 'customer_email', value: ctx.req.email || '__none__' }], limit: 1000 }; return { json: ctx }; });")
    run_sub(w, "Their returns", "CORE_SUB_63")
    code(w, "Apply the policy", POLICY_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {}; const tz = (ctx.settings.business || {}).timezone;
  const rets = (ctx.store_result || {}).rows || []; const p = policy(ctx.req, ctx._orders || [], rets, R, Date.parse(ctx.now), tz); ctx.policy = p;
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
    switch(w, "What next?", "={{ $json.policy.next }}", ["recommend", "ask_proof", "person"], fallback=False)
    noop(w, "Recommend", notes="Lane node: the policy gives a clear recommendation; the reply says it, and a person approves.")
    token(w, "Make a token", notes="Random token for the one-time photo link.")
    code(w, "Ask for the link", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {};
  ctx.return_row.token = ctx.token; ctx.intake_request = { action: 'make_link', form_path: R.photo_form_path || 'sup4-photos', token: ctx.token };
  return { json: ctx }; });
""")
    run_sub(w, "Photo link", "CORE_SUB_66")
    code(w, "Photo request", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.return_row.upload_link = (ctx.intake || {}).link || '';
  ctx.draft_request = { template_key: 'sup4_ask_photo', to_name: ctx.req.name, fields: { item: ctx.policy.item || 'item', link: ctx.return_row.upload_link } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the reply", "CORE_SUB_54")
    code(w, "Reply to approve", r"""
// The card names the recommendation, the reason and who decides. Every reply waits for a person.
return $input.all().map((item) => { const ctx = item.json; const p = ctx.policy;
  ctx.draft.needs_approval = true;
  ctx.draft.risk_flags = [p.next === 'ask_proof' ? 'photo request' : `Recommendation: ${p.rec.replace('_', ' ')} (${p.reason})`, `Order ${p.order}, ${p.item}, Rs ${p.amount}`]
    .concat(p.exception ? [p.exception] : [`Decides: ${ctx.return_row.approver}`]);
  ctx.outbound = { channel: 'email', to: ctx.req.email, subject: ctx.draft.subject, text: ctx.draft.text };
  return { json: ctx }; });
""")
    run_sub(w, "Approve", "CORE_SUB_55")
    code(w, "Read the decision", r"""
// A person's yes decides the case. Only an approved refund becomes a request for Finance (status requested). Nothing is paid.
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {}; const row = ctx.return_row; const p = ctx.policy;
  const yes = a.decision === 'approved';
  if (!yes) { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); } else ctx.outbound.text = a.final_text || ctx.outbound.text;
  if (p.next === 'recommend') { row.decision = a.decision || 'no answer'; row.decided_by = a.by || ''; row.decided_at = ctx.now; row.status = yes ? 'decided' : 'with_person'; }
  const refund = yes && p.next === 'recommend' && ['return_refund', 'partial_refund'].includes(p.rec);
  ctx.store_request = refund ? { action: 'insert', table: 'refunds', data: { record_key: 'RF-' + row.record_key, return_key: row.record_key, order_key: row.order_key,
      customer_email: row.customer_email, amount: p.rec === 'partial_refund' ? '' : String(p.amount), method: 'original payment', status: 'requested',
      approved_by: a.by || '', requested_at: ctx.now, paid_at: '' } }
    : { action: 'find', table: 'refunds', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.refund_requested = refund;
  return { json: ctx }; });
""")
    run_sub(w, "Request for Finance", "CORE_SUB_63")
    run_sub(w, "Send", "CORE_SUB_56")
    code(w, "Question for a person", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.settings.returns || {}; const r = ctx.return_row;
  const who = r.reason_code === 'late_claim' ? (R.manager || '') : (R.desk_owner || '');
  r.approver = who;
  ctx.alert = { kind: 'info', title: `Return request needs ${who || 'a person'}: ${r.reason_code.replace('_', ' ')}`,
    text: `Open question: ${r.open_question}\nCustomer: ${r.customer_name || r.customer_email}${r.order_key ? ', order ' + r.order_key : ''}\nThey wrote: "${String(r.message).slice(0, 300)}"` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    code(w, "Save the case", SAVE_JS)
    run_sub(w, "Save it", "CORE_SUB_63")
    for prefix in ("", "Person: "):
        if prefix:
            code(w, "Person: Save the case", SAVE_JS)
            run_sub(w, "Person: Save it", "CORE_SUB_63")
        code(w, f"{prefix}Build result", BUILD_JS)
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the request", "Their orders", "Ask for returns", "Their returns", "Apply the policy", "What next?")
    w.link("What next?", "Recommend", 0)
    w.link("What next?", "Make a token", 1)
    w.link("What next?", "Question for a person", 2)
    w.link("Recommend", "Write the reply")
    w.chain("Make a token", "Ask for the link", "Photo link", "Photo request")
    w.link("Photo request", "Write the reply")
    w.chain("Write the reply", "Reply to approve", "Approve", "Read the decision", "Request for Finance", "Send", "Save the case")
    w.chain("Question for a person", "Tell a person", "Person: Save the case", "Person: Save it", "Person: Build result", "Person: Write run log", "Person: Return")
    w.chain("Save the case", "Save it", "Build result", "Write run log", "Return")
    w.step("READ", "The request, and this customer's orders and earlier returns (CORE SUB 63).", "Tables ops_orders, sup_returns",
           "input", [["Start", "Read the request", "Their orders", "Ask for returns", "Their returns"]])
    w.step("POLICY", "Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. "
                     "Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question.",
           "settings.returns", "logic",
           [["Apply the policy", "What next?", "Recommend", N, N, N],
            [N, N, "Make a token", "Ask for the link", "Photo link", "Photo request"],
            [N, N, "Question for a person", "Tell a person", N, N]], grid=True)
    w.step("REPLY AND DECIDE", "The policy's reply (CORE SUB 54); a person approves it and so decides the case (CORE SUB 55); "
                               "an approved refund is a request row for Finance; then it is sent (CORE SUB 56).",
           "settings.templates.sup4_*, Table fin_refund_requests", "write",
           [["Write the reply", "Reply to approve", "Approve", "Read the decision", "Request for Finance", "Send"],
            [N, N, N, N, N, N],
            ["Person: Save the case", "Person: Save it", "Person: Build result", "Person: Write run log", "Person: Return", N]], grid=True)
    w.step("SAVE AND FINISH", "One row per case with its reason code; result and a run-log row. (An unclear case is saved in the row "
                              "below the reply, with the open question.)", "Table sup_returns, core_run_log",
           "write", [["Save the case", "Save it", "Build result", "Write run log", "Return"]])
    return w


def sub11(base):
    w = WF("SUP4_SUB_11", "SUP4 SUB 11 Photo Received", "SUB", SYSTEM,
           "Takes the photo a customer added through the one-time link: finds the case by its token, saves the files "
           "(CORE SUB 66) and checks the case again with the photo (SUP4 SUB 10).", folder=FOLDER, tables=["sup_returns"])
    start(w)
    code(w, "Read upload", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; ctx.upload_token = String(r.token || '').trim();
  ctx.store_request = { action: 'find', table: 'returns', where: [{ field: 'token', value: ctx.upload_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find the case", "CORE_SUB_63")
    code(w, "Case waiting?", r"""
const up = $('Read upload').first();
return $input.all().map((item) => { const ctx = item.json; const C = ((ctx.store_result || {}).rows || [])[0] || null; const raw = ctx.raw || {};
  ctx.case = C; ctx.stop = !C ? 'invalid link' : C.status !== 'waiting_proof' ? 'this case is not waiting for a photo' : '';
  ctx.intake_request = { action: 'save', folder: `SUP-4/${(C || {}).record_key || 'unknown'}`, files: (raw.photos || raw.files || []).map(f => ({ name: f.name, size: f.size, mime: f.mime })) };
  delete ctx.store_result; return { json: ctx, binary: up.binary }; });
""")
    if_(w, "Link valid?", "={{ !$json.stop }}")
    run_sub(w, "Save the photos", "CORE_SUB_66")
    code(w, "Check again", r"""
// The same request, now with the photo, goes through the policy again; the case keeps its key.
return $input.all().map((item) => { const ctx = item.json; const C = ctx.case; const files = (ctx.intake || {}).files || [];
  ctx.raw = { name: C.customer_name, email: C.customer_email, text: C.message, order: C.order_key, ticket_key: C.ticket_key, return_key: C.record_key,
    has_photo: files.length > 0, photos: files.map(f => ({ name: f.name })) };
  delete ctx.intake; delete ctx.intake_request; delete ctx.case; return { json: ctx }; });
""")
    run_sub(w, "Check the case", "SUP4_SUB_10")
    code(w, "Refused", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'refused', why: ctx.stop }; return { json: ctx }; });
""")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    code(w, "Refused: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for a bad link. ctx.result.")
    w.chain("Start", "Read upload", "Find the case", "Case waiting?", "Link valid?")
    w.link("Link valid?", "Save the photos", 0)
    w.link("Link valid?", "Refused", 1)
    w.chain("Save the photos", "Check again", "Check the case", "Return")
    w.link("Refused", "Refused: Return")
    w.step("FIND THE CASE", "The one-time token finds the case; it must be waiting for a photo.", "Table sup_returns", "input",
           [["Start", "Read upload", "Find the case", "Case waiting?", "Link valid?"]])
    w.step("CHECK AGAIN", "Saves the photos (CORE SUB 66) and runs the policy again with the photo (SUP4 SUB 10).",
           "CORE SUB 66, SUP4 SUB 10", "write", [["Save the photos", "Check again", "Check the case", "Return"], ["Refused", "Refused: Return", N, N]], grid=True)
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
              FOLDER, s, "SUP4_SUB_10", [form, hook], "sup4-main01-test", "Body: {name, email, text, order, photos, now}.")
    m2 = main("SUP4_MAIN_02", "SUP4 MAIN 02 Photo Upload", SYSTEM,
              "When a customer adds the photo through the link, checks the case again with it.", FOLDER, s, "SUP4_SUB_11",
              [photos], "sup4-main02-test", "Body: {token, photos: [{name}], now}.")
    return subs + [m1, m2]
