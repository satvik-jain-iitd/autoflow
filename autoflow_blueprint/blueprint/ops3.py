"""
ops3.py - OPS-3 Orders to fulfilment (TUC sheet v1, wave 3).

Expert method: a fulfilment manager checks each order before it moves: payment confirmed, or for cash on delivery a risk
check (a full address with a PIN code, a working mobile number, the customer's past returns to origin, the order value).
They check stock and reserve it, make the packing task, ship, save the courier and the tracking link, and take the stock
down. When the stock a SKU has left falls to its reorder point (sales per day x (supplier lead days + safety days)),
they draft a purchase order for the owner. Out-of-stock orders, bad addresses and risky cash orders go to a person.
The workflow checks, moves the order, keeps the stock and drafts purchase orders. A person decides every held order and
approves every purchase order. Stock never goes below zero: an order is reserved whole or held whole.
  OPS3 MAIN 01 New Order      store webhook, order form or the test webhook -> OPS3 SUB 10
  OPS3 MAIN 02 Shipped        warehouse form: courier and tracking link -> OPS3 SUB 11 (tracking saved for SUP-1, stock down)
  OPS3 MAIN 03 Hold Decision  a person releases or cancels a held order -> OPS3 SUB 12
Order statuses use SUP-1's words: placed (reserved, being packed), shipped, cancelled; held orders are on_hold.
MAIN: own tables and forms. ALT (not built yet): Shopify or WooCommerce order events, a courier API such as Shiprocket.
"""
from lib import WF, code, if_, noop, run_sub, start, webhook, form_trigger
from sysbase import settings_for, main, TZ_JS, FORM_PAGE

SYSTEM = "OPS-3"
FOLDER = "Blueprint / OPS-3 Orders to Fulfilment"
TABLES = {"orders": "ops_orders", "stock": "ops_stock", "pos": "ops_purchase_orders", "tasks": "ops_tasks"}
N = None

FULFIL = {
    "cod_max_value": 5000, "cod_max_rto": 1, "warehouse": "Ravi", "owner": "Satvik", "pack_hours": 24,
    "_doc": "Cash on delivery is held for a person when the order is above cod_max_value (rupees), the customer has had "
            "cod_max_rto or more orders returned to origin, the address has no house number or no 6-digit PIN, or the "
            "mobile number is not a 10-digit Indian mobile. Reorder point per SKU = daily_sales x (lead_days + safety_days).",
}

DOC_PO = ("<h2>Purchase order {po_no}</h2><p>Date: {date}<br>To: {supplier}</p>{{lines}}"
          "<p><b>Total: Rs {total}</b> (before GST)</p><p class=\"small\">{reason}</p>")

CHECK_JS = r"""
// One order: payment or cash-on-delivery risk, stock for every line (all or nothing), then the reorder points.
const num = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.\-]/g, '')); return isFinite(n) ? n : 0; };
const avail = (s) => num(s.on_hand) - num(s.reserved);
const reorderPoint = (s) => Math.ceil(num(s.daily_sales) * (num(s.lead_days) + num(s.safety_days)));
const checkOrder = (o, pastOrders, stock, F) => {
  const checks = [], hold = [];
  if (o.payment === 'prepaid') { checks.push('payment'); if (o.payment_status !== 'paid') hold.push('payment not confirmed'); }
  else if (o.payment === 'cod') { checks.push('cod');
    const rto = pastOrders.filter(p => p.status === 'returned_to_origin').length;
    if (num(o.total) > num(F.cod_max_value)) hold.push(`cash on delivery above Rs ${F.cod_max_value}`);
    if (rto >= num(F.cod_max_rto)) hold.push(`${rto} earlier order(s) returned to origin`);
    if (!/\b\d{6}\b/.test(String(o.pin || '') + ' ' + String(o.address || '')) || !/\d/.test(String(o.address || '').replace(/\b\d{6}\b/, '')) || String(o.address || '').split(',').filter(x => x.trim()).length < 3)
      hold.push('address not complete (house number, area, city and PIN)');
    const ph = String(o.phone || '').replace(/\D/g, '').replace(/^(91|0)(?=\d{10}$)/, '');
    if (!/^[6-9]\d{9}$/.test(ph)) hold.push('mobile number not valid'); }
  else hold.push('payment type unknown');
  const S = Object.fromEntries(stock.map(s => [s.record_key, s]));
  const short = o.items.filter(i => !S[i.sku] || avail(S[i.sku]) < num(i.qty)).map(i => `${i.sku}: need ${i.qty}, have ${S[i.sku] ? avail(S[i.sku]) : 'no such SKU'}`);
  checks.push('stock'); if (short.length) hold.push('not enough stock: ' + short.join('; '));
  return { ok: hold.length === 0, checks, hold };
};
// An order to the supplier that is approved, or that still waits for a yes, is open. After a no we do not ask again for a week.
// With no answer, or when a run stopped half way (a draft older than two days), the next customer order asks again.
const isOpen = (p, now) => { const days = (Date.parse(now) - Date.parse(p.created_at)) / 864e5;
  return p.status === 'approved' || (p.status === 'draft' && !(days > 2)) || (p.status === 'said_no' && !(days > 7)); };
const reorders = (stock, pos, now) => stock.filter(s => avail(s) <= reorderPoint(s) && !pos.some(p => p.sku === s.record_key && isOpen(p, now)))
  .map(s => { const qty = Math.max(num(s.min_order) || 1, Math.ceil(num(s.daily_sales) * (num(s.lead_days) + num(s.cover_days || 30))) - avail(s));
    return { sku: s.record_key, name: s.name, supplier: s.supplier, supplier_email: s.supplier_email, qty, unit_cost: num(s.unit_cost), total: Math.round(qty * num(s.unit_cost) * 100) / 100,
      reason: `${s.name}: ${avail(s)} left, reorder point ${reorderPoint(s)} (${s.daily_sales} a day x (${s.lead_days} lead + ${s.safety_days} safety days))` }; });
"""


def sub10(base):
    w = WF("OPS3_SUB_10", "OPS3 SUB 10 Check Order", "SUB", SYSTEM,
           "Checks one new order: payment, or the cash-on-delivery risk rules; stock for every line, reserved whole or held "
           "whole (never below zero). A good order is placed and gets a packing task; a held one goes to a person with the "
           "reason. SKUs at their reorder point get a draft purchase order (CORE SUB 64) that the owner approves (CORE SUB 55).",
           folder=FOLDER, tables=["ops_orders", "ops_stock", "ops_purchase_orders", "ops_tasks", "core_run_log"])
    start(w)
    code(w, "Read the order", r"""
// raw = { order_no, name, email, phone, address, pin, payment: prepaid|cod, payment_status, items: [{ sku, qty, price }], channel }
// The order form gives the items as text, one per line: "CUR-B x 3", "3 x CUR-B" or only "CUR-B".
const readLine = (x) => { let m = x.match(/^(.+?)\s*(?:\s[xX]|[*×,:])\s*(\d+)$/) || x.match(/^(.+?)\s+(\d+)$/); if (m) return { sku: m[1], qty: Number(m[2]) };
  m = x.match(/^(\d+)\s*(?:[xX]\s|[*×])\s*(.+)$/); return m ? { sku: m[2], qty: Number(m[1]) } : { sku: x, qty: 1 }; };
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const typed = String(r.Items || (typeof r.items === 'string' ? r.items : '')).split(/\n|;/).map(x => x.trim()).filter(Boolean).map(readLine);
  const items = (Array.isArray(r.items) ? r.items : typed).map(i => ({ sku: String(i.sku || '').trim(), qty: Math.max(1, Math.round(Number(i.qty || 1))), price: Number(i.price || 0), name: i.name || '' }));
  ctx.order = { order_no: String(r.order_no || r['Order number'] || '').trim().toUpperCase(), name: String(r.name || r.Name || ''), email: String(r.email || r.Email || '').toLowerCase().trim(),
    phone: String(r.phone || r.Phone || ''), address: String(r.address || r.Address || ''), pin: String(r.pin || r.PIN || ''), payment: String(r.payment || r.Payment || '').toLowerCase(),
    payment_status: String(r.payment_status || '').toLowerCase(), channel: String(r.channel || ctx.channel || ''), items,
    total: r.total != null || r['Total (Rs)'] ? Number(String(r.total ?? r['Total (Rs)']).replace(/[^0-9.]/g, '')) || 0 : items.reduce((a, i) => a + i.qty * i.price, 0) };
  ctx.record_id = ctx.order.order_no;
  ctx.store_request = { action: 'list', table: 'orders', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "List old orders", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._orders = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Look at the stock", "CORE_SUB_63")
    code(w, "Ask what we bought", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._stock = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: 'pos', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "List what we bought", "CORE_SUB_63")
    code(w, "Check the order", CHECK_JS + TZ_JS + r"""
const ctx = Object.assign({}, $input.first().json); const F = ctx.settings.fulfil || {}; const o = ctx.order; const pos = (ctx.store_result || {}).rows || [];
const dup = o.order_no ? ctx._orders.find(x => String(x.record_key).toUpperCase() === o.order_no) : null;
const low = (x) => String(x || '').toLowerCase(); const digits = (x) => String(x || '').replace(/\D/g, '').slice(-10);
const past = ctx._orders.filter(x => (o.email && low(x.customer_email) === o.email) || (digits(o.phone) && digits(x.customer_phone) === digits(o.phone)));
// A typed item may be the SKU or the name of the item, in any case. The stock list's own SKU is used from here on.
for (const i of o.items) { const s = ctx._stock.find(x => low(x.record_key) === low(i.sku) || low(x.name) === low(i.sku)); if (s) { i.sku = s.record_key; i.name = i.name || s.name || ''; } }
// The same item on two lines is one item: two lines of 3 need 6 on the shelf.
o.items = o.items.reduce((all, i) => { const same = all.find(x => x.sku === i.sku); if (same) same.qty += i.qty; else all.push(Object.assign({}, i)); return all; }, []);
const c = dup ? { ok: false, checks: [], hold: ['this order number was received before'], duplicate: true } : !o.order_no || !o.items.length ? { ok: false, checks: [], hold: ['no order number or no items'] } : checkOrder(o, past, ctx._stock, F);
ctx.check = c;
// Reserve the whole order, then see which SKUs reached their reorder point (one draft purchase order per SKU, never two open).
const stock = ctx._stock.map(s => Object.assign({}, s)); const S = Object.fromEntries(stock.map(s => [s.record_key, s]));
const writes = [];
if (!c.duplicate && o.order_no) { // with no number there is nothing to save it under: the team gets the whole order in a message
  if (c.ok) for (const i of o.items) { S[i.sku].reserved = String(num(S[i.sku].reserved) + i.qty); writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, reserved: S[i.sku].reserved, updated_at: ctx.now } }); }
  const status = c.ok ? 'placed' : 'on_hold';
  writes.unshift({ action: 'insert', table: 'orders', data: { record_key: o.order_no, customer_email: o.email, customer_name: o.name, customer_phone: o.phone, address: o.address, pin: o.pin,
    payment: o.payment, payment_status: o.payment_status, cod_risk: o.payment === 'cod' ? (c.hold.filter(h => !/stock/.test(h)).join('; ') || 'checked: ok') : '', status, hold_reason: c.hold.join('; '),
    checks: c.checks.join(','), channel: o.channel, placed_at: ctx.now, items: JSON.stringify(o.items), total: String(o.total), updated_at: ctx.now } });
  if (c.ok) writes.push({ action: 'insert', table: 'tasks', data: { record_key: 'PACK-' + o.order_no, project_key: '', title: `Pack order ${o.order_no}: ` + o.items.map(i => `${i.qty} x ${i.sku}`).join(', '),
    role: 'warehouse', owner: F.warehouse || '', due_date: new Date(Date.parse(ctx.now) + Number(F.pack_hours || 24) * 3600e3).toISOString(), status: 'open', order: '' } }); }
const touched = new Set(o.items.map(i => i.sku));
ctx.reorder = c.ok ? reorders(stock.filter(s => touched.has(s.record_key)), pos, ctx.now) : [];
const seq = new Set(pos.map(p => p.po_no)).size; ctx.today = localOf(Date.parse(ctx.now), (ctx.settings.business || {}).timezone).ymd;
ctx.reorder.forEach((r, i) => { r.po_no = `PO-${ctx.today.slice(2, 4)}${ctx.today.slice(5, 7)}-${String(seq + i + 1).padStart(4, '0')}`; });
// The purchase orders are saved as drafts now, so the next order does not ask for the same goods again.
for (const r of ctx.reorder) writes.push({ action: 'insert', table: 'pos', data: { record_key: r.po_no, po_no: r.po_no, supplier: r.supplier, supplier_email: r.supplier_email || '', sku: r.sku, qty: String(r.qty),
  unit_cost: String(r.unit_cost), total: String(r.total), status: 'draft', reason: r.reason, pdf_ref: '', approved_by: '', created_at: ctx.now } });
ctx._writes = writes; ctx._stock_after = stock.map(s => ({ sku: s.record_key, on_hand: num(s.on_hand), reserved: num(s.reserved) }));
delete ctx._orders; delete ctx._stock; delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    code(w, "List the order rows", r"""
// The order, its goods and its packing task are saved before the owner is asked about buying more: that answer can take a day,
// and until the goods are put aside, the next order could sell them again.
const ctx = $input.first().json; const doWrite = !ctx.settings.dry_run || ctx.test_mode === true;
const list = doWrite && (ctx._writes || []).length ? ctx._writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr, _writes: undefined }) }));
""")
    run_sub(w, "Save the order", "CORE_SUB_63", each=True)
    code(w, "Take one note", "const ctx = Object.assign({}, $('Check the order').first().json); delete ctx._writes; return [{ json: ctx }];", notes="Back to one item after the saves.")
    if_(w, "Is stock running low?", "={{ ($json.reorder || []).length > 0 }}")
    noop(w, "Skip: enough stock", notes="Lane node: no SKU of this order is at its reorder point (or it already has an open purchase order).")
    code(w, "Collect the facts", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.reorder;
  ctx.document_request = { template_key: 'ops3_po', file_name: r.map(x => x.po_no).join('_'), folder: 'OPS-3',
    fields: { po_no: r.map(x => x.po_no).join(', '), date: ctx.today, supplier: [...new Set(r.map(x => x.supplier))].join(', '),
      total: r.reduce((a, x) => a + x.total, 0).toFixed(2), reason: r.map(x => x.reason).join(' | ') },
    lines: r.map(x => ({ sku: x.sku, name: x.name, qty: String(x.qty), rate: x.unit_cost.toFixed(2), amount: x.total.toFixed(2) })),
    columns: [['SKU', 'sku'], ['Item', 'name'], ['Qty', 'qty'], ['Rate', 'rate'], ['Amount', 'amount']] };
  return { json: ctx }; });
""")
    run_sub(w, "Draft the paper", "CORE_SUB_64")
    code(w, "Prepare the question", r"""
return $input.all().map((item) => { const ctx = item.json; const F = ctx.settings.fulfil || {};
  ctx.draft = { text: ctx.reorder.map(r => `${r.po_no}: ${r.qty} x ${r.name} from ${r.supplier}, Rs ${r.total.toFixed(2)}. ${r.reason}`).join('\n'), needs_approval: true,
    risk_flags: ['purchase order', `Decides: ${F.owner || 'the owner'}`] };
  ctx.outbound = { channel: 'none', to: F.owner || '' }; return { json: ctx }; });
""")
    run_sub(w, "Ask the owner", "CORE_SUB_55")
    code(w, "List what to save", r"""
// Each purchase order is approved with a name, turned down, or marked as not answered. The last kind is asked again with the next order.
const ctx = Object.assign({}, $input.first().json); const a = ctx.approval || null; const yes = !!a && a.decision === 'approved';
const writes = (ctx.reorder || []).map(r => ({ action: 'update', table: 'pos', data: { record_key: r.po_no, status: yes ? 'approved' : a && a.decision === 'rejected' ? 'said_no' : 'no_answer', pdf_ref: (ctx.document || {}).path || '', approved_by: yes ? (a.by || 'owner') : '' } }));
const doWrite = !ctx.settings.dry_run || ctx.test_mode === true;
const list = doWrite && writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.document_request; delete ctx.draft; delete ctx.outbound;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "Write to the team", r"""
const ctx = Object.assign({}, $('List what to save').first().json); const o = ctx.order; const c = ctx.check;
const what = `${o.name} ${o.phone} ${o.address}\nItems: ${o.items.map(i => `${i.qty} x ${i.sku}`).join(', ')}, Rs ${o.total}.`; const po = ctx.reorder || []; const dec = (ctx.approval || {}).decision || '';
ctx.alert = c.duplicate ? { kind: 'info', title: `Order ${o.order_no} came twice`, text: `We have an order with this number already, so this one was not saved.\n${what}\nIf it is a new order, please enter it again with its own number.` }
  : !c.ok ? { kind: 'info', title: `Order ${o.order_no} on hold`, text: `${c.hold.join('; ')}\n${what} ${o.order_no ? 'Use the Hold Decision form.' : 'It has no order number, so please enter it again.'}` }
  : po.length && !['approved', 'rejected'].includes(dec) ? { kind: 'info', title: 'No answer about buying more', text: `${po.map(r => `${r.po_no}: ${r.qty} x ${r.name} from ${r.supplier}`).join('\n')}\nNothing was ordered. The next order for this item asks again.` } : { skip: true };
delete ctx.store_request; delete ctx.store_result; return [{ json: ctx }];
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx.check;
  ctx.result = { status: c.duplicate ? 'duplicate' : c.ok ? 'placed' : 'on_hold', order: ctx.order.order_no, checks: c.checks, hold: c.hold, stock_after: ctx._stock_after,
    purchase_orders: (ctx.reorder || []).map(r => ({ po_no: r.po_no, sku: r.sku, qty: r.qty })), po_decision: (ctx.approval || {}).decision || '' };
  ctx.path = 'order:' + ctx.result.status; delete ctx._stock_after; delete ctx.alert; delete ctx.approval; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the order", "List old orders", "Ask for stock", "Look at the stock", "Ask what we bought", "List what we bought", "Check the order", "List the order rows", "Save the order", "Take one note", "Is stock running low?")
    w.link("Is stock running low?", "Collect the facts", 0)
    w.link("Is stock running low?", "Skip: enough stock", 1)
    w.chain("Collect the facts", "Draft the paper", "Prepare the question", "Ask the owner", "List what to save")
    w.link("Skip: enough stock", "List what to save")
    w.chain("List what to save", "Save the changes", "Write to the team", "Tell the team", "Build result", "Write run log", "Return")
    w.here = {"from": "The store sends us a new order, or someone types it in.", "job": "We check if an order can go out, and put the goods aside.",
              "person": ["Check the payment and the address, and look at the shelf.", "Put the goods aside for this order.", "Ask to order more from the supplier if the shelf gets empty.", "Tell the team if something is wrong."],
              "back": "The result goes back: go ahead, or on hold and why.", "example": "An order for three curtains comes in, and the shelf is getting empty.",
              "people": "A person decides about each order on hold. The owner says yes before we buy."}
    w.example = {"case": "ops3_order", "call": 0}
    N = None
    w.step("CHECK THE ORDER",
           ["Paid online: the money must be in.", "Pay at the door: we check the address, the phone, the amount and old returns.", "Each item must be on the shelf.", "The same item on two lines counts as one.", "If one item is missing, the whole order waits.", "The same order number is never used twice."],
           "Tables ops_orders, ops_stock, ops_purchase_orders. settings.fulfil: cod_max_value, cod_max_rto.", "logic",
           [["Start", "Read the order", "List old orders", "Ask for stock", "Look at the stock", "Ask what we bought", "List what we bought", "Check the order"]],
           like="You read the order and walk to the shelf.", comes_in=["Order {in.raw.order_no} for Rs {in.raw.total}, {in.raw.items.0.qty} pieces of {in.raw.items.0.sku}."],
           card=["Can it go out? {out.check.ok|yesno}. Problems: {out.check.hold|count}.", "Items that we must buy again: {out.reorder|count}."])
    w.step("PUT THE GOODS ASIDE",
           ["We save the order, and put the goods aside.", "The store room gets a task to pack it.", "We do this now, so the next order cannot sell the same goods.", "An order on hold is saved too, but takes nothing from the shelf."],
           "Tables ops_orders, ops_stock (reserved), ops_tasks, ops_purchase_orders as draft (CORE SUB 63). settings.dry_run saves nothing.", "write",
           [["List the order rows", "Save the order", "Take one note"]],
           like="You put the goods in a box with the name on it.", card=["Rows added to our lists: {rows_added|count}. The order is saved as {rows_added.0.row.status}.", "Pieces put aside now: {rows_updated.0.changed.reserved}."])
    w.step("ORDER MORE IF IT RUNS LOW",
           ["We know how many we sell a day, and how long the supplier takes.", "If the shelf would be empty before that, we write an order to the supplier.", "The owner reads it and says yes or no.", "While one is open, we do not write a second one for that item."],
           "ops_stock: daily_sales x (lead_days + safety_days). CORE SUB 64 (document), CORE SUB 55 (approval).", "write",
           [["Is stock running low?", "Collect the facts", "Draft the paper", "Prepare the question", "Ask the owner", N], [N, "Skip: enough stock", N, N, N, N]], grid=True,
           like="You see that the shelf is nearly empty, and write to the supplier.", card=["We want to buy {out.reorder.0.qty} pieces for Rs {out.reorder.0.total}.", "Why: \"{out.reorder.0.reason}\""])
    w.step("NOTE THE ANSWER, TELL THE TEAM",
           ["We save the answer of the owner.", "With no answer, the next order for that item asks again.", "If the customer's order is on hold, a person gets a message with the reason.", "At the end we write one line in the log book."],
           "Table ops_purchase_orders (status, approved_by). CORE SUB 61, CORE SUB 62.", "write",
           [["List what to save", "Save the changes", "Write to the team", "Tell the team", "Build result", "Write run log", "Return"]],
           like="You write down the answer, and tell the team.", card=["The order is now {out.result.status|say:placed=accepted, and it can be packed;on_hold=on hold;duplicate=a copy of an old one}.", "Did the owner say yes to buy more? {out.result.po_decision}."])
    return w


def sub11(base):
    w = WF("OPS3_SUB_11", "OPS3 SUB 11 Shipped", "SUB", SYSTEM,
           "The warehouse marks an order shipped with the courier and the tracking link: the order is shipped (SUP-1 can now "
           "answer with the tracking), the packing task is done, and the stock goes down (on hand and reserved).",
           folder=FOLDER, tables=["ops_orders", "ops_stock", "ops_tasks"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.ship = { order_no: String(r.order_no || r['Order number'] || '').trim().toUpperCase(), courier: String(r.courier || r.Courier || '').trim(), tracking_link: String(r.tracking_link || r['Tracking link'] || '').trim(),
    expected_at: String(r.expected_at || r['Expected delivery (YYYY-MM-DD)'] || '').trim() };
  ctx.store_request = { action: 'find', table: 'orders', where: [{ field: 'record_key', value: ctx.ship.order_no || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the order", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._order = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Look at the stock", "CORE_SUB_63")
    code(w, "List what to save", r"""
// Only a placed order ships, and only with a tracking link. Stock: on hand and reserved both go down by the quantity.
const ctx = Object.assign({}, $input.first().json); const O = ctx._order; const s = ctx.ship; const num = (x) => Number(String(x ?? '').replace(/[^0-9.\-]/g, '')) || 0;
const stock = Object.fromEntries(((ctx.store_result || {}).rows || []).map(r => [r.record_key, r]));
const why = !O ? 'no such order' : O.status !== 'placed' ? `order is ${O.status}` : !s.tracking_link ? 'a tracking link is needed' : !s.courier ? 'the courier is needed' : '';
const writes = [];
if (!why) { let items = []; try { items = JSON.parse(O.items || '[]'); } catch (e) { items = []; }
  items = items.reduce((all, i) => { const same = all.find(x => x.sku === i.sku); if (same) same.qty += Number(i.qty) || 0; else all.push({ sku: i.sku, qty: Number(i.qty) || 0 }); return all; }, []); // one line for each item
  writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'shipped', shipped_at: ctx.now, courier: s.courier, tracking_link: s.tracking_link, expected_at: s.expected_at || O.expected_at || '', updated_at: ctx.now } });
  writes.push({ action: 'update', table: 'tasks', data: { record_key: 'PACK-' + O.record_key, status: 'done' } });
  for (const i of items) { const st = stock[i.sku]; if (!st) continue; writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, on_hand: String(Math.max(0, num(st.on_hand) - i.qty)), reserved: String(Math.max(0, num(st.reserved) - i.qty)), updated_at: ctx.now } }); } }
ctx.result = { status: why ? 'refused' : 'shipped', why, order: s.order_no };
ctx.page = !why ? { title: 'Saved', text: `Order ${s.order_no} is marked as sent.` } : { title: 'Nothing was saved', text: !O ? `There is no order with the number "${s.order_no}". Please check the number and send the form again.` : `Order ${s.order_no}: ${why}.` };
const list = writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx._order; delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('List what to save').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "Find the order", "Ask for stock", "Look at the stock", "List what to save", "Save the changes", "Return")
    w.here = {"from": "The store room fills in a form when a parcel leaves.", "job": "We mark the order as sent, and take the goods off the shelf list.",
              "person": ["Find the order in the list.", "Write down the delivery company and the link to follow the parcel.", "Lower the number on the shelf list."], "back": "The result goes back: sent, or what was wrong in the form.",
              "example": "The three curtains leave the store room.", "people": "A person packs the box and fills in the form."}
    w.example = {"case": "ops3_shipped", "call": 0}
    w.step("MARK IT AS SENT", ["Only an order that is packed can be sent.", "We need the delivery company, and the link to follow the parcel.", "The customer can then ask where the parcel is.", "The packing task is done, and the shelf list goes down."],
           "Tables ops_orders (status, courier, tracking_link), ops_tasks, ops_stock (on_hand, reserved). SUP-1 reads the link.", "write",
           [["Start", "Read the form", "Find the order", "Ask for stock", "Look at the stock", "List what to save", "Save the changes", "Return"]],
           like="You hand over the parcel and cross it off the shelf list.", comes_in=["A form about order {in.raw.Order number}, sent with {in.raw.Courier}."],
           card=["The result: {out.result.status}.", "Pieces left on the shelf: {rows_updated.2.changed.on_hand}."])
    return w


def sub12(base):
    w = WF("OPS3_SUB_12", "OPS3 SUB 12 Hold Decision", "SUB", SYSTEM,
           "A person settles a held order: release it (stock is reserved if it is there, never below zero) or cancel it.",
           folder=FOLDER, tables=["ops_orders", "ops_stock", "ops_tasks"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.decide = { order_no: String(r.order_no || r['Order number'] || '').trim().toUpperCase(), action: String(r.action || r.Decision || '').toLowerCase().startsWith('c') ? 'cancel' : 'release', by: String(r.by || r['Your name'] || 'person') };
  ctx.store_request = { action: 'find', table: 'orders', where: [{ field: 'record_key', value: ctx.decide.order_no || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the order", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._order = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Look at the stock", "CORE_SUB_63")
    code(w, "List what to save", r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx._order; const d = ctx.decide; const num = (x) => Number(String(x ?? '').replace(/[^0-9.\-]/g, '')) || 0;
const stock = Object.fromEntries(((ctx.store_result || {}).rows || []).map(r => [r.record_key, r])); const F = ctx.settings.fulfil || {};
let items = []; try { items = JSON.parse((O || {}).items || '[]'); } catch (e) { items = []; }
items = items.reduce((all, i) => { const same = all.find(x => x.sku === i.sku); if (same) same.qty += Number(i.qty) || 0; else all.push({ sku: i.sku, qty: Number(i.qty) || 0 }); return all; }, []); // one line for each item
let why = !O ? 'no such order' : O.status !== 'on_hold' ? `order is ${O.status}` : ''; const writes = [];
if (!why && d.action === 'cancel') writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'cancelled', hold_reason: `${O.hold_reason} | cancelled by ${d.by}`, updated_at: ctx.now } });
else if (!why) { const short = items.filter(i => !stock[i.sku] || num(stock[i.sku].on_hand) - num(stock[i.sku].reserved) < i.qty);
  if (short.length) why = 'still not enough stock: ' + short.map(i => i.sku).join(', ');
  else { writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'placed', hold_reason: `${O.hold_reason} | released by ${d.by}`, updated_at: ctx.now } });
    for (const i of items) writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, reserved: String(num(stock[i.sku].reserved) + i.qty), updated_at: ctx.now } });
    writes.push({ action: 'insert', table: 'tasks', data: { record_key: 'PACK-' + O.record_key, project_key: '', title: `Pack order ${O.record_key}`, role: 'warehouse', owner: F.warehouse || '', due_date: ctx.now, status: 'open', order: '' } }); } }
ctx.result = { status: why ? 'refused' : d.action === 'cancel' ? 'cancelled' : 'placed', why, order: d.order_no };
ctx.page = !why ? { title: 'Saved', text: d.action === 'cancel' ? `Order ${d.order_no} is cancelled.` : `Order ${d.order_no} can go out. The store room has a task to pack it.` }
  : { title: 'Nothing was changed', text: !O ? `There is no order with the number "${d.order_no}". Please check the number and send the form again.` : `Order ${d.order_no}: ${why}.` };
const list = writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx._order; delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('List what to save').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "Find the order", "Ask for stock", "Look at the stock", "List what to save", "Save the changes", "Return")
    w.here = {"from": "A person decides about an order on hold.", "job": "We let the order go out, or we cancel it.", "person": ["Find the order in the list.", "Look at the shelf again.", "Put the goods aside, or cross out the order."],
              "back": "The result goes back: go ahead, cancelled, or why it is not possible.", "example": "A big order with payment at the door was on hold.", "people": "A person decides here, often after a call to the customer."}
    w.example = {"case": "ops3_release", "call": 0}
    w.step("APPLY THE DECISION", ["The person says: let it go, or cancel it.", "To let it go, all items must be on the shelf now.", "Then the goods are put aside, and the store room gets a task.", "We also save who decided."],
           "Tables ops_orders (status, hold_reason), ops_stock (reserved), ops_tasks.", "write",
           [["Start", "Read the form", "Find the order", "Ask for stock", "Look at the stock", "List what to save", "Save the changes", "Return"]],
           like="You ask your boss, and write the answer on the order.", comes_in=["A form about order {in.raw.Order number}: {in.raw.Decision}."],
           card=["The order is now {out.result.status|say:placed=accepted, and it can be packed;cancelled=cancelled;refused=still on hold}. It was decided by {out.decide.by}."])
    return w


def build_ops3(base):
    s = settings_for(base, SYSTEM, TABLES, {}, fulfil=FULFIL,
                     documents={"pdf_url": "", "letterhead": {"name": "Kaveri Home Store", "address": "Pune", "gstin": "", "phone": ""}, "templates": {"ops3_po": DOC_PO},
                                "_doc": "pdf_url: a Gotenberg service for PDF purchase orders (empty: HTML)."},
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk"})
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Online store", signature="Team Kaveri Home Store")
    hook = {"make": lambda w: webhook(w, "New order", "ops3-order", respond="onReceived", auth=True),
            "channel": "webhook", "what": "The store posts a new order", "needs": "Header Auth 'AutoFlow Intake Key'"}
    form = {"make": lambda w: form_trigger(w, "Order form", "ops3-order-form", "Enter an order", "For phone and WhatsApp orders.",
                                           [{"fieldLabel": "Order number", "requiredField": True}, {"fieldLabel": "Name", "requiredField": True}, {"fieldLabel": "Phone", "requiredField": True},
                                            {"fieldLabel": "Address", "requiredField": True}, {"fieldLabel": "PIN", "requiredField": True},
                                            {"fieldLabel": "Items", "fieldType": "textarea", "requiredField": True, "placeholder": "One item per line, with the number: CUR-B x 3"},
                                            {"fieldLabel": "Total (Rs)", "requiredField": True}, {"fieldLabel": "Payment", "placeholder": "prepaid or cod", "requiredField": True}]),
            "channel": "form", "what": "Someone enters a phone order", "needs": "Nothing"}
    ship = {"make": lambda w: form_trigger(w, "Shipped form", "ops3-shipped", "Order shipped", "Courier and tracking link for one order.",
                                           [{"fieldLabel": "Order number", "requiredField": True}, {"fieldLabel": "Courier", "requiredField": True},
                                            {"fieldLabel": "Tracking link", "requiredField": True}, {"fieldLabel": "Expected delivery (YYYY-MM-DD)"}]),
            "channel": "form", "what": "The warehouse ships an order", "needs": "Nothing"}
    hold = {"make": lambda w: form_trigger(w, "Hold decision form", "ops3-hold", "Held order", "Release or cancel a held order.",
                                           [{"fieldLabel": "Order number", "requiredField": True}, {"fieldLabel": "Decision", "placeholder": "release or cancel", "requiredField": True},
                                            {"fieldLabel": "Your name", "requiredField": True}]),
            "channel": "form", "what": "A person decides a held order", "needs": "Nothing"}
    subs = [sub10(base), sub11(base), sub12(base)]
    m1 = main("OPS3_MAIN_01", "OPS3 MAIN 01 New Order", SYSTEM,
              "Checks each new order (payment or cash-on-delivery risk, stock), places it with a packing task or holds it for a "
              "person, and drafts a purchase order for the owner when a SKU reaches its reorder point.", FOLDER, s, "OPS3_SUB_10",
              [hook, form], "ops3-main01-test", "Body: {order_no, name, email, phone, address, pin, payment, payment_status, items, now}.",
              reader={
                  "story": {"job": "Each new order is checked, and good ones go to the store room.", "person": ["Take the order from the shop.", "Ask the order desk to check it and put the goods aside."],
                            "example": "An order for three curtains comes in, and the shelf is getting empty.", "people": "A person decides about each order on hold. The owner says yes before we buy."},
                  "case": "ops3_order", "title": "TAKE THE ORDER", "desk": "Run the order desk", "like": "You take the order from the customer.",
                  "what": ["The web shop sends each new order to us.", "For orders by phone, someone fills in a form.", "The form asks for each item, how many, and the total."], "needs": "Webhook POST ops3-order, Header Auth 'AutoFlow Intake Key'. Form Trigger, path ops3-order-form.",
                  "comes_in": ["Order {in.body.order_no} for Rs {in.body.total}."], "card": ["The order goes on as it came, with {out.body.items|count} item."],
                  "hand": {"title": "HAND OVER TO THE ORDER DESK", "like": "You pass the order to the person at the shelf.",
                           "what": ["We start a note with the order and all the settings.", "The desk checks the order and puts the goods aside.", "Its result comes back here at the end."],
                           "card": ["Order {out.result.order} is {out.result.status|say:placed=accepted, and it can be packed;on_hold=on hold;duplicate=a copy of an old one}."]}})
    m2 = main("OPS3_MAIN_02", "OPS3 MAIN 02 Shipped", SYSTEM, "The warehouse marks an order shipped with courier and tracking; stock goes down.",
              FOLDER, s, "OPS3_SUB_11", [ship], "ops3-main02-test", "Body: {order_no, courier, tracking_link, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "When a parcel leaves, we mark the order as sent.", "person": ["Take the short form from the store room.", "Ask the parcel desk to mark the order."],
                            "example": "The three curtains leave the store room.", "people": "A person packs the box and fills in the form."},
                  "case": "ops3_shipped", "title": "TAKE THE FORM", "desk": "Run the parcel desk", "like": "You hear from the store room that a parcel is gone.",
                  "what": ["The store room fills in a form for each parcel."], "needs": "Form Trigger, path ops3-shipped.", "comes_in": ["A form about order {in.Order number}."], "card": ["The form goes on as it came: sent with {out.Courier}."],
                  "hand": {"title": "HAND OVER TO THE PARCEL DESK", "like": "You ask someone to cross it off the list.",
                           "what": ["We start a note with the form and all the settings.", "The desk marks the order and the shelf list.", "The person sees a page: saved, or what was wrong.", "Its result comes back here at the end."], "card": ["Order {out.result.order} is {out.result.status}."]}})
    m3 = main("OPS3_MAIN_03", "OPS3 MAIN 03 Hold Decision", SYSTEM, "A person releases or cancels a held order.", FOLDER, s, "OPS3_SUB_12",
              [hold], "ops3-main03-test", "Body: {order_no, action, by, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "A person decides about an order on hold, and we do the rest.", "person": ["Take the answer from the person.", "Ask the order desk to let it go or cancel it."],
                            "example": "A big order with payment at the door was on hold.", "people": "A person decides here, often after a call to the customer."},
                  "case": "ops3_release", "title": "TAKE THE ANSWER", "desk": "Run the order desk", "like": "You hear from your boss what to do with the order.",
                  "what": ["The person types the order number, and says what to do."], "needs": "Form Trigger, path ops3-hold.", "comes_in": ["A form from {in.Your name}, about order {in.Order number}."], "card": ["The form goes on as it came: {out.Decision}."],
                  "hand": {"title": "HAND OVER TO THE ORDER DESK", "like": "You pass the answer to the person at the shelf.",
                           "what": ["We start a note with the answer and all the settings.", "The desk looks at the shelf again, and changes the order.", "The person sees a page: saved, or what was wrong.", "Its result comes back here at the end."],
                           "card": ["Order {out.result.order} is {out.result.status|say:placed=accepted, and it can be packed;cancelled=cancelled;refused=still on hold}."]}})
    return subs + [m1, m2, m3]
