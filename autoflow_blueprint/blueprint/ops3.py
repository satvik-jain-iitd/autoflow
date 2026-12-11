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
from sysbase import settings_for, main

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
const reorders = (stock, openPos) => stock.filter(s => avail(s) <= reorderPoint(s) && !openPos.some(p => p.sku === s.record_key && ['draft', 'approved'].includes(p.status)))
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
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const items = (Array.isArray(r.items) ? r.items : []).map(i => ({ sku: String(i.sku || '').trim(), qty: Math.max(1, Math.round(Number(i.qty || 1))), price: Number(i.price || 0), name: i.name || '' }));
  ctx.order = { order_no: String(r.order_no || r['Order number'] || '').trim().toUpperCase(), name: String(r.name || r.Name || ''), email: String(r.email || r.Email || '').toLowerCase().trim(),
    phone: String(r.phone || r.Phone || ''), address: String(r.address || r.Address || ''), pin: String(r.pin || r.PIN || ''), payment: String(r.payment || r.Payment || '').toLowerCase(),
    payment_status: String(r.payment_status || '').toLowerCase(), channel: String(r.channel || ctx.channel || ''), items,
    total: r.total != null ? Number(r.total) : items.reduce((a, i) => a + i.qty * i.price, 0) };
  ctx.record_id = ctx.order.order_no;
  ctx.store_request = { action: 'list', table: 'orders', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Orders", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._orders = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Stock", "CORE_SUB_63")
    code(w, "Ask for purchase orders", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._stock = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: 'pos', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Purchase orders", "CORE_SUB_63")
    code(w, "Check the order", CHECK_JS + r"""
const ctx = Object.assign({}, $input.first().json); const F = ctx.settings.fulfil || {}; const o = ctx.order; const pos = (ctx.store_result || {}).rows || [];
const dup = ctx._orders.find(x => String(x.record_key).toUpperCase() === o.order_no);
const low = (x) => String(x || '').toLowerCase(); const digits = (x) => String(x || '').replace(/\D/g, '').slice(-10);
const past = ctx._orders.filter(x => (o.email && low(x.customer_email) === o.email) || (digits(o.phone) && digits(x.customer_phone) === digits(o.phone)));
const c = dup ? { ok: false, checks: [], hold: ['this order number was received before'], duplicate: true } : !o.order_no || !o.items.length ? { ok: false, checks: [], hold: ['no order number or no items'] } : checkOrder(o, past, ctx._stock, F);
ctx.check = c;
// Reserve the whole order, then see which SKUs reached their reorder point (one draft purchase order per SKU, never two open).
const stock = ctx._stock.map(s => Object.assign({}, s)); const S = Object.fromEntries(stock.map(s => [s.record_key, s]));
const writes = [];
if (!c.duplicate) {
  if (c.ok) for (const i of o.items) { S[i.sku].reserved = String(num(S[i.sku].reserved) + i.qty); writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, reserved: S[i.sku].reserved, updated_at: ctx.now } }); }
  const status = c.ok ? 'placed' : 'on_hold';
  writes.unshift({ action: 'insert', table: 'orders', data: { record_key: o.order_no, customer_email: o.email, customer_name: o.name, customer_phone: o.phone, address: o.address, pin: o.pin,
    payment: o.payment, payment_status: o.payment_status, cod_risk: o.payment === 'cod' ? (c.hold.filter(h => !/stock/.test(h)).join('; ') || 'checked: ok') : '', status, hold_reason: c.hold.join('; '),
    checks: c.checks.join(','), channel: o.channel, placed_at: ctx.now, items: JSON.stringify(o.items), total: String(o.total), updated_at: ctx.now } });
  if (c.ok) writes.push({ action: 'insert', table: 'tasks', data: { record_key: 'PACK-' + o.order_no, project_key: '', title: `Pack order ${o.order_no}: ` + o.items.map(i => `${i.qty} x ${i.sku}`).join(', '),
    role: 'warehouse', owner: F.warehouse || '', due_date: new Date(Date.parse(ctx.now) + Number(F.pack_hours || 24) * 3600e3).toISOString(), status: 'open', order: '' } }); }
const touched = new Set(o.items.map(i => i.sku));
ctx.reorder = c.ok ? reorders(stock.filter(s => touched.has(s.record_key)), pos) : [];
const seq = new Set(pos.map(p => p.po_no)).size;
ctx.reorder.forEach((r, i) => { r.po_no = `PO-${String(ctx.now).slice(2, 4)}${String(ctx.now).slice(5, 7)}-${String(seq + i + 1).padStart(4, '0')}`; });
ctx._writes = writes; ctx._stock_after = stock.map(s => ({ sku: s.record_key, on_hand: num(s.on_hand), reserved: num(s.reserved) }));
delete ctx._orders; delete ctx._stock; delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    if_(w, "Any purchase order?", "={{ ($json.reorder || []).length > 0 }}")
    noop(w, "No reorder", notes="Lane node: no SKU of this order is at its reorder point (or it already has an open purchase order).")
    code(w, "Ask for the document", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.reorder;
  ctx.document_request = { template_key: 'ops3_po', file_name: r.map(x => x.po_no).join('_'), folder: 'OPS-3',
    fields: { po_no: r.map(x => x.po_no).join(', '), date: String(ctx.now).slice(0, 10), supplier: [...new Set(r.map(x => x.supplier))].join(', '),
      total: r.reduce((a, x) => a + x.total, 0).toFixed(2), reason: r.map(x => x.reason).join(' | ') },
    lines: r.map(x => ({ sku: x.sku, name: x.name, qty: String(x.qty), rate: x.unit_cost.toFixed(2), amount: x.total.toFixed(2) })),
    columns: [['SKU', 'sku'], ['Item', 'name'], ['Qty', 'qty'], ['Rate', 'rate'], ['Amount', 'amount']] };
  return { json: ctx }; });
""")
    run_sub(w, "Draft the purchase order", "CORE_SUB_64")
    code(w, "Purchase order to approve", r"""
return $input.all().map((item) => { const ctx = item.json; const F = ctx.settings.fulfil || {};
  ctx.draft = { text: ctx.reorder.map(r => `${r.po_no}: ${r.qty} x ${r.name} from ${r.supplier}, Rs ${r.total.toFixed(2)}. ${r.reason}`).join('\n'), needs_approval: true,
    risk_flags: ['purchase order', `Decides: ${F.owner || 'the owner'}`] };
  ctx.outbound = { channel: 'none', to: F.owner || '' }; return { json: ctx }; });
""")
    run_sub(w, "Owner approves", "CORE_SUB_55")
    code(w, "Plan the writes", r"""
// The order, its stock and its packing task; each purchase order as draft, or approved with who approved it.
const ctx = Object.assign({}, $input.first().json); const a = ctx.approval || null;
const writes = (ctx._writes || []).concat((ctx.reorder || []).map(r => ({ action: 'insert', table: 'pos', data: { record_key: r.po_no, po_no: r.po_no, supplier: r.supplier,
  supplier_email: r.supplier_email || '', sku: r.sku, qty: String(r.qty), unit_cost: String(r.unit_cost), total: String(r.total), status: a && a.decision === 'approved' ? 'approved' : 'draft',
  reason: r.reason, pdf_ref: (ctx.document || {}).path || '', approved_by: a && a.decision === 'approved' ? (a.by || 'owner') : '', created_at: ctx.now } })));
const doWrite = !ctx.settings.dry_run || ctx.test_mode === true;
const list = doWrite && writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx._writes; delete ctx.document_request; delete ctx.draft; delete ctx.outbound;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Held? Tell a person", r"""
const ctx = Object.assign({}, $('Plan the writes').first().json); const o = ctx.order; const c = ctx.check;
ctx.alert = c.ok ? { skip: true } : { kind: 'info', title: `Order ${o.order_no} on hold`, text: `${c.hold.join('; ')}\n${o.name} ${o.phone} ${o.address}\nItems: ${o.items.map(i => `${i.qty} x ${i.sku}`).join(', ')}, Rs ${o.total}. Use the Hold Decision form.` };
delete ctx.store_request; delete ctx.store_result; return [{ json: ctx }];
""")
    run_sub(w, "Alert", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx.check;
  ctx.result = { status: c.duplicate ? 'duplicate' : c.ok ? 'placed' : 'on_hold', order: ctx.order.order_no, checks: c.checks, hold: c.hold, stock_after: ctx._stock_after,
    purchase_orders: (ctx.reorder || []).map(r => ({ po_no: r.po_no, sku: r.sku, qty: r.qty })), po_decision: (ctx.approval || {}).decision || '' };
  ctx.path = 'order:' + ctx.result.status; delete ctx._stock_after; delete ctx.alert; delete ctx.approval; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the order", "Orders", "Ask for stock", "Stock", "Ask for purchase orders", "Purchase orders", "Check the order", "Any purchase order?")
    w.link("Any purchase order?", "Ask for the document", 0)
    w.link("Any purchase order?", "No reorder", 1)
    w.chain("Ask for the document", "Draft the purchase order", "Purchase order to approve", "Owner approves", "Plan the writes")
    w.link("No reorder", "Plan the writes")
    w.chain("Plan the writes", "Save", "Held? Tell a person", "Alert", "Build result", "Write run log", "Return")
    w.step("READ", "The order, earlier orders (for duplicates and returns to origin), stock and open purchase orders.",
           "Tables ops_orders, ops_stock, ops_purchase_orders", "input",
           [["Start", "Read the order", "Orders", "Ask for stock", "Stock", "Ask for purchase orders", "Purchase orders"]])
    w.step("CHECK", "Payment or the cash-on-delivery rules; stock for every line, reserved whole or held whole; reorder points.",
           "settings.fulfil", "logic", [["Check the order", "Any purchase order?"]])
    w.step("PURCHASE ORDER", "A draft per SKU at its reorder point (CORE SUB 64); the owner approves (CORE SUB 55).",
           "settings.documents, settings.fulfil.owner", "write",
           [["Ask for the document", "Draft the purchase order", "Purchase order to approve", "Owner approves"], [N, N, N, "No reorder"]], grid=True)
    w.step("SAVE AND FINISH", "Order, stock, packing task and purchase orders saved; a held order goes to a person; result and a run-log row.",
           "Tables ops_orders, ops_stock, ops_tasks, ops_purchase_orders", "write",
           [["Plan the writes", "Save", "Held? Tell a person", "Alert", "Build result", "Write run log", "Return"]])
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
    run_sub(w, "The order", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._order = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Stock", "CORE_SUB_63")
    code(w, "Plan", r"""
// Only a placed order ships, and only with a tracking link. Stock: on hand and reserved both go down by the quantity.
const ctx = Object.assign({}, $input.first().json); const O = ctx._order; const s = ctx.ship; const num = (x) => Number(String(x ?? '').replace(/[^0-9.\-]/g, '')) || 0;
const stock = Object.fromEntries(((ctx.store_result || {}).rows || []).map(r => [r.record_key, r]));
const why = !O ? 'no such order' : O.status !== 'placed' ? `order is ${O.status}` : !s.tracking_link ? 'a tracking link is needed' : !s.courier ? 'the courier is needed' : '';
const writes = [];
if (!why) { let items = []; try { items = JSON.parse(O.items || '[]'); } catch (e) { items = []; }
  writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'shipped', shipped_at: ctx.now, courier: s.courier, tracking_link: s.tracking_link, expected_at: s.expected_at || O.expected_at || '', updated_at: ctx.now } });
  writes.push({ action: 'update', table: 'tasks', data: { record_key: 'PACK-' + O.record_key, status: 'done' } });
  for (const i of items) { const st = stock[i.sku]; if (!st) continue; writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, on_hand: String(Math.max(0, num(st.on_hand) - i.qty)), reserved: String(Math.max(0, num(st.reserved) - i.qty)), updated_at: ctx.now } }); } }
ctx.result = { status: why ? 'refused' : 'shipped', why, order: s.order_no };
const list = writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx._order; delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('Plan').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "The order", "Ask for stock", "Stock", "Plan", "Save", "Return")
    w.step("SHIP", "Placed orders only, with courier and tracking; the packing task is done; stock down.", "Tables ops_orders, ops_stock, ops_tasks",
           "write", [["Start", "Read the form", "The order", "Ask for stock", "Stock", "Plan", "Save", "Return"]])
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
    run_sub(w, "The order", "CORE_SUB_63")
    code(w, "Ask for stock", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._order = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.store_request = { action: 'list', table: 'stock', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Stock", "CORE_SUB_63")
    code(w, "Plan", r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx._order; const d = ctx.decide; const num = (x) => Number(String(x ?? '').replace(/[^0-9.\-]/g, '')) || 0;
const stock = Object.fromEntries(((ctx.store_result || {}).rows || []).map(r => [r.record_key, r])); const F = ctx.settings.fulfil || {};
let items = []; try { items = JSON.parse((O || {}).items || '[]'); } catch (e) { items = []; }
let why = !O ? 'no such order' : O.status !== 'on_hold' ? `order is ${O.status}` : ''; const writes = [];
if (!why && d.action === 'cancel') writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'cancelled', hold_reason: `${O.hold_reason} | cancelled by ${d.by}`, updated_at: ctx.now } });
else if (!why) { const short = items.filter(i => !stock[i.sku] || num(stock[i.sku].on_hand) - num(stock[i.sku].reserved) < i.qty);
  if (short.length) why = 'still not enough stock: ' + short.map(i => i.sku).join(', ');
  else { writes.push({ action: 'update', table: 'orders', data: { record_key: O.record_key, status: 'placed', hold_reason: `${O.hold_reason} | released by ${d.by}`, updated_at: ctx.now } });
    for (const i of items) writes.push({ action: 'update', table: 'stock', data: { record_key: i.sku, reserved: String(num(stock[i.sku].reserved) + i.qty), updated_at: ctx.now } });
    writes.push({ action: 'insert', table: 'tasks', data: { record_key: 'PACK-' + O.record_key, project_key: '', title: `Pack order ${O.record_key}`, role: 'warehouse', owner: F.warehouse || '', due_date: ctx.now, status: 'open', order: '' } }); } }
ctx.result = { status: why ? 'refused' : d.action === 'cancel' ? 'cancelled' : 'placed', why, order: d.order_no };
const list = writes.length ? writes : [{ action: 'find', table: 'orders', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx._order; delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('Plan').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "The order", "Ask for stock", "Stock", "Plan", "Save", "Return")
    w.step("DECIDE", "Release (stock reserved only if it is there) or cancel a held order.", "Tables ops_orders, ops_stock, ops_tasks", "write",
           [["Start", "Read the form", "The order", "Ask for stock", "Stock", "Plan", "Save", "Return"]])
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
                                            {"fieldLabel": "Address", "requiredField": True}, {"fieldLabel": "PIN", "requiredField": True}, {"fieldLabel": "Payment", "placeholder": "prepaid or cod"}]),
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
              [hook, form], "ops3-main01-test", "Body: {order_no, name, email, phone, address, pin, payment, payment_status, items, now}.")
    m2 = main("OPS3_MAIN_02", "OPS3 MAIN 02 Shipped", SYSTEM, "The warehouse marks an order shipped with courier and tracking; stock goes down.",
              FOLDER, s, "OPS3_SUB_11", [ship], "ops3-main02-test", "Body: {order_no, courier, tracking_link, now}.")
    m3 = main("OPS3_MAIN_03", "OPS3 MAIN 03 Hold Decision", SYSTEM, "A person releases or cancels a held order.", FOLDER, s, "OPS3_SUB_12",
              [hold], "ops3-main03-test", "Body: {order_no, action, by, now}.")
    return subs + [m1, m2, m3]
