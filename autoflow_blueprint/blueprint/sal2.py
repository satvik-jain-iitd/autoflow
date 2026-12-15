"""
sal2.py - SAL-2 First meeting booked (TUC sheet v1, wave 1).

Expert method: offer two or three real slots (never "when are you free?"), sized to the service, with a buffer and a
daily cap; hold them for a short while; book first come, first served; confirm in writing.
  SAL2 MAIN 01 Offer Slots   owner form (or SAL-1 / another system) -> SAL2 SUB 10
  SAL2 MAIN 02 Slot Picked   the lead clicks a slot link -> SAL2 SUB 11 -> a short page
  SAL2 SUB 10 Offer Slots    CORE 58 finds slots, a token per slot, rows saved as 'offered', CORE 54/55/56 send the offer
  SAL2 SUB 11 Book Slot      checks the token, CORE 58 checks the slot again, books, closes the other offers, confirms
Bookings live in sal_bookings, the same table SUP-3 reads for reminders.
"""
from lib import WF, code, if_, noop, run_sub, start, token, form_trigger
from sysbase import settings_for, main, FMT_TIME_JS

SYSTEM = "SAL-2"
FOLDER = "Blueprint / SAL-2 First Meeting Booked"
TABLES = {"leads": "sal_leads", "bookings": "sal_bookings"}

TEMPLATES = {
    "sal2_offer": "Hi {name},\n\nThank you for your interest in {service}. Please pick a time that suits you:\n\n{slot_lines}\n\n"
                  "Each link books that time for you straight away. These times are held for you for {hold_hours} hours.\n\n{signature}",
    "sal2_offer_subject": "Pick a time for your {service} meeting",
    "sal2_confirm": "Hi {name},\n\nYour {service} meeting is booked for {when} ({timezone}).\nPlace: {place}\n\n"
                    "If you need to change it, just reply to this message.\n\n{signature}",
    "sal2_confirm_subject": "Booked: {service} on {when}",
}

BOOKING = {"default_duration_min": 30, "durations": {"Teeth cleaning": 30, "Braces or aligners": 45, "Dental implant": 45,
                                                    "Teeth whitening": 30},
           "buffer_min": 10, "max_per_day": 8, "days_ahead": 5, "min_notice_hours": 3, "slots_to_offer": 3,
           "hold_hours": 48, "place": "BrightSmile Dental, FC Road, Pune",
           "pick_path": "sal2-pick", "_doc": "pick_path is the public link webhook; base URL = settings.intake.base_url"}

NOOP_FIND = "{ action: 'find', table: 'bookings', where: [{ field: 'record_key', value: '__none__' }] }"

OFFER_RESULT_JS = r"""
return $input.all().map((item) => { const ctx = item.json;
  const status = ctx.offer ? (ctx.sent && ctx.sent.status !== 'cancelled' ? 'offered' : 'not sent') : (ctx.invalid ? 'invalid' : 'no slots');
  ctx.result = { status, lead_key: ctx.lead.lead_key, offer_key: (ctx.offer || {}).offer_key || '', slots: ((ctx.offer || {}).rows || []).map(r => ({ start: r.start, end: r.end, token: ctx.test_mode ? r.token : undefined })),
    send_status: (ctx.sent || {}).status || '', text: (ctx.draft || {}).text || '' };
  ctx.path = 'offer:' + status;
  return { json: ctx }; });
"""


def sub10(base):
    w = WF("SAL2_SUB_10", "SAL2 SUB 10 Offer Slots", "SUB", SYSTEM,
           "Finds free slots for a lead, saves each one as an offer with its own link, and sends the offer after approval. "
           "Returns ctx.result (offered, no slots, or not sent).", folder=FOLDER, tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Read lead", r"""
// ctx.raw = { name, email, phone, service, lead_key, replaces_booking }  (owner form, SAL-1, or SUP-3 for a change)
return $input.all().map((item) => {
  const ctx = item.json; const r = ctx.raw || {}; const b = (ctx.settings || {}).booking || {};
  const lead = { name: String(r.name || r.Name || '').trim(), email: String(r.email || r.Email || '').trim().toLowerCase(),
    phone: String(r.phone || r.Phone || '').trim(), service: String(r.service || r.Service || '').trim(), lead_key: r.lead_key || r.person_key || '',
    replaces_booking: r.replaces_booking || '' };
  lead.lead_key = lead.lead_key || ('L-' + (lead.email || lead.phone || 'unknown'));
  const dur = (b.durations || {})[lead.service] || b.default_duration_min || 30;
  ctx.lead = lead; ctx.record_id = lead.lead_key;
  ctx.booking_request = { action: 'find_slots', duration_min: dur, buffer_min: b.buffer_min || 0, max_per_day: b.max_per_day || 0,
    days_ahead: b.days_ahead || 5, min_notice_hours: b.min_notice_hours ?? 3, max_slots: b.slots_to_offer || 3, now: ctx.now };
  ctx.invalid = !lead.email ? 'no email' : '';
  return { json: ctx };
});
""")
    run_sub(w, "Find free slots", "CORE_SUB_58")
    if_(w, "Slots and an email?", "={{ ($json.slots || []).length > 0 && !$json.invalid }}")
    code(w, "One item per slot", r"""
const ctx = $input.first().json; const b = ctx.settings.booking || {};
const offer_key = 'O-' + Date.parse(ctx.now).toString(36) + Math.random().toString(36).slice(2, 6);
const expires = new Date(Date.parse(ctx.now) + (b.hold_hours || 48) * 3600e3).toISOString();
return ctx.slots.map((sl, i) => ({ json: { offer_key, slot: sl, i, expires_at: expires } }));
""")
    token(w, "Make link tokens")
    code(w, "Offer rows", r"""
const ctx = $('Read lead').first().json; const L = ctx.lead;
return $input.all().map((it) => { const j = it.json;
  const row = { record_key: j.offer_key + '-' + j.i, offer_key: j.offer_key, person_key: L.lead_key, name: L.name, email: L.email, phone: L.phone,
    service: L.service, title: L.service + ' meeting', start: j.slot.start, end: j.slot.end, status: 'offered', token: j.token,
    expires_at: j.expires_at, replaces_booking: L.replaces_booking, updated_at: ctx.now };
  return { json: Object.assign({}, ctx, { slots: $('Find free slots').first().json.slots, offer_row: row, store_request: { action: 'insert', table: 'bookings', data: row } }) }; });
""")
    run_sub(w, "Save offered slot", "CORE_SUB_63", each=True)
    code(w, "Build offer message", FMT_TIME_JS + r"""
const items = $('Offer rows').all().map(x => x.json.offer_row);
const ctx = Object.assign({}, $('Read lead').first().json); const s = ctx.settings; const b = s.booking || {};
const base = String((s.intake || {}).base_url || '').replace(/\/$/, '');
const tz = (s.business || {}).timezone;
const lines = items.map(r => `- ${fmtTime(r.start, tz)}: ${base}/webhook/${b.pick_path || 'sal2-pick'}?t=${r.token}`).join('\n');
ctx.offer = { offer_key: items[0].offer_key, rows: items.map(r => ({ record_key: r.record_key, start: r.start, end: r.end, token: r.token })), expires_at: items[0].expires_at };
ctx.draft_request = { template_key: 'sal2_offer', to_name: ctx.lead.name,
  fields: { service: ctx.lead.service || 'your', slot_lines: lines, hold_hours: String(b.hold_hours || 48) } };
return [{ json: ctx }];
""")
    run_sub(w, "Write offer", "CORE_SUB_54")
    code(w, "Offer to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.lead.email, subject: ctx.draft.subject, text: ctx.draft.text }; ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Approve offer", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send offer", "CORE_SUB_56")
    code(w, "No slots or no email", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.alert = { kind: 'info', title: 'No meeting offered', text: `${ctx.lead.name || ctx.lead.email || 'A lead'} (${ctx.lead.service || 'no service'}): ${ctx.invalid || 'no free slot in the next ' + ((ctx.settings.booking || {}).days_ahead || 5) + ' days'}. Please arrange it by hand.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    for prefix in ("", "No slot: "):
        code(w, f"{prefix}Build result" if prefix else "Build result", OFFER_RESULT_JS)
        run_sub(w, f"{prefix}Write run log" if prefix else "Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return" if prefix else "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result for the caller.")
    w.chain("Start", "Read lead", "Find free slots", "Slots and an email?")
    w.link("Slots and an email?", "One item per slot", 0)
    w.link("Slots and an email?", "No slots or no email", 1)
    w.chain("No slots or no email", "Tell the team", "No slot: Build result", "No slot: Write run log", "No slot: Return")
    w.chain("One item per slot", "Make link tokens", "Offer rows", "Save offered slot", "Build offer message", "Write offer",
            "Offer to send", "Approve offer", "Approved?", "Send offer", "Build result", "Write run log", "Return")
    w.step("READ LEAD AND FIND SLOTS", "Reads the lead and finds free slots (CORE SUB 58: hours, time zone, buffer, daily cap). "
           "No slot or no email: the team is told to arrange it by hand.",
           "ctx.raw, settings.booking, settings.business, settings.alert", "logic",
           [["Start", "Read lead", "Find free slots", "Slots and an email?", None, None, None, None, None],
            [None, None, None, None, "No slots or no email", "Tell the team", "No slot: Build result", "No slot: Write run log", "No slot: Return"]],
           grid=True)
    w.step("SAVE THE OFFER", "One row per slot, status offered, each with its own random link token.",
           "Table sal_bookings (CORE SUB 63)", "write", [["One item per slot", "Make link tokens", "Offer rows", "Save offered slot"]])
    w.step("WRITE THE OFFER", "The owner's offer template, filled with the slot links.", "settings.templates.sal2_offer", "logic",
           [["Build offer message", "Write offer", "Offer to send"]])
    w.step("APPROVE AND SEND", "A person approves (CORE SUB 55), then CORE SUB 56 sends.", "settings.approval, settings.send",
           "write", [["Approve offer", "Approved?", "Send offer"]])
    w.step("FINISH", "Result for the caller and one run-log row.", "Table core_run_log", "logic",
           [["Build result", "Write run log", "Return"]])
    return w


BOOK_RESULT_JS = r"""
// One result whatever the path: booked, taken (new times sent), already booked, expired or invalid. page = what the person sees.
const ctx = Object.assign({}, $input.first().json); const tz = ((ctx.settings || {}).business || {}).timezone;
let status, page;
if (ctx.stop) { status = ctx.stop; }
else if (ctx.booking) status = 'booked';
else status = 'taken';
const biz = ((ctx.settings || {}).business || {}).name || 'us';
const row = ctx.offer_row || {};
page = { booked: `Thank you. Your meeting is booked for ${fmtTime(row.start, tz)}. A confirmation is on its way.`,
  already_booked: `This time is already booked for you: ${fmtTime(row.start, tz)}.`,
  taken: `Sorry, that time was just taken. We have sent you new times by email.`,
  expired: `This link has expired. Please reply to our email and we will send new times.`,
  invalid: `This link is not valid. Please contact ${biz}.` }[status];
ctx.result = { status, record_key: row.record_key || '', start: row.start || '', page,
  new_offer: status === 'taken' ? ((ctx.result || {}).offer_key || '') : '', send_status: (ctx.sent || {}).status || '' };
ctx.page_html = `<!doctype html><html><head><meta name="viewport" content="width=device-width"><title>${biz}</title></head><body style="font-family:sans-serif;max-width:520px;margin:48px auto;padding:0 16px"><h2>${biz}</h2><p>${page}</p></body></html>`;
ctx.path = 'book:' + status;
return [{ json: ctx }];
"""


def sub11(base):
    w = WF("SAL2_SUB_11", "SAL2 SUB 11 Book Slot", "SUB", SYSTEM,
           "Books the slot behind a clicked link: checks the token, checks the slot again, books it, closes the other offered "
           "times and sends the confirmation. A taken slot gets new times offered.", folder=FOLDER,
           tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Read click", r"""
return $input.all().map((item) => { const ctx = item.json; const t = String((ctx.raw || {}).t || (ctx.raw || {}).token || '').trim();
  ctx.click_token = t; ctx.record_id = t.slice(0, 8);
  ctx.store_request = { action: 'find', table: 'bookings', where: [{ field: 'token', value: t || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the offer", "CORE_SUB_63")
    code(w, "Check offer", r"""
return $input.all().map((item) => { const ctx = item.json; const row = ((ctx.store_result || {}).rows || [])[0] || null; const b = ctx.settings.booking || {};
  let stop = '';
  if (!ctx.click_token || !row) stop = 'invalid';
  else if (row.status === 'booked') stop = 'already_booked';
  else if (row.status !== 'offered') stop = 'expired';
  else if (row.expires_at && Date.parse(row.expires_at) < Date.parse(ctx.now)) stop = 'expired';
  ctx.offer_row = row; ctx.stop = stop;
  if (!stop) ctx.booking_request = { action: 'check', slot: { start: row.start, end: row.end }, buffer_min: b.buffer_min || 0, max_per_day: b.max_per_day || 0, now: ctx.now };
  return { json: ctx }; });
""")
    if_(w, "Offer still open?", "={{ !$json.stop }}")
    run_sub(w, "Check the slot again", "CORE_SUB_58")
    if_(w, "Slot free?", "={{ ($json.slot_check || {}).free === true }}")
    code(w, "Mark booked", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: ctx.offer_row.record_key, status: 'booked', booked_at: ctx.now, updated_at: ctx.now } };
  return { json: ctx }; });
""")
    run_sub(w, "Save booking", "CORE_SUB_63")
    code(w, "Read booked again", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }] }; return { json: ctx }; });
""")
    run_sub(w, "List booked", "CORE_SUB_63")
    code(w, "Who won?", r"""
// Two people may click the same time at once. Both rows are 'booked' for a moment; the earlier booking wins, the other is undone.
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row; const s0 = Date.parse(me.start), e0 = Date.parse(me.end);
  const rows = ((ctx.store_result || {}).rows || []).filter(r => r.record_key !== me.record_key && Date.parse(r.start) < e0 && Date.parse(r.end) > s0);
  const myAt = ctx.now;
  const beaten = rows.some(r => (r.booked_at || '') < myAt || ((r.booked_at || '') === myAt && r.record_key < me.record_key));
  ctx.lost_race = beaten;
  ctx.store_request = beaten ? { action: 'update', table: 'bookings', data: { record_key: me.record_key, status: 'conflict', updated_at: ctx.now } }
    : { action: 'list', table: 'bookings', where: [{ field: 'offer_key', value: me.offer_key }] };
  return { json: ctx }; });
""")
    if_(w, "Lost the race?", "={{ $json.lost_race === true }}")
    run_sub(w, "Read my other offers", "CORE_SUB_63")
    code(w, "Close the rest", r"""
// The other times in this offer expire. If this booking replaces an earlier one (a change asked for in SUP-3), that one is cancelled.
const ctx = $input.first().json; const me = ctx.offer_row;
const ups = ((ctx.store_result || {}).rows || []).filter(r => r.record_key !== me.record_key && r.status === 'offered')
  .map(r => ({ action: 'update', table: 'bookings', data: { record_key: r.record_key, status: 'expired', updated_at: ctx.now } }));
if (me.replaces_booking) ups.push({ action: 'update', table: 'bookings', data: { record_key: me.replaces_booking, status: 'cancelled', outcome: 'rescheduled', updated_at: ctx.now } });
const list = ups.length ? ups : [""" + NOOP_FIND + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save closed offers", "CORE_SUB_63", each=True)
    code(w, "Build confirmation", FMT_TIME_JS + r"""
const ctx = Object.assign({}, $('Who won?').first().json); const s = ctx.settings; const me = ctx.offer_row; const tz = (s.business || {}).timezone;
ctx.booking = { record_key: me.record_key, start: me.start, end: me.end, status: 'booked' };
ctx.draft_request = { template_key: 'sal2_confirm', to_name: me.name, fields: { service: me.service || 'your', when: fmtTime(me.start, tz), timezone: tz || 'UTC', place: (s.booking || {}).place } };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Write confirmation", "CORE_SUB_54")
    code(w, "Confirmation to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.offer_row.email, subject: ctx.draft.subject, text: ctx.draft.text }; return { json: ctx }; });
""")
    run_sub(w, "Approve confirmation", "CORE_SUB_55")
    code(w, "Send if approved", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  ctx.alert = { kind: 'info', title: 'Meeting booked', text: `${ctx.offer_row.name} (${ctx.offer_row.email}): ${ctx.offer_row.service}, ${ctx.offer_row.start}` };
  return { json: ctx }; });
""")
    run_sub(w, "Send confirmation", "CORE_SUB_56")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Slot is taken", r"""
// The time went to someone else (or is no longer free). Mark this offer and send fresh times.
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row;
  ctx.taken = true;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: me.record_key, status: ctx.lost_race ? 'conflict' : 'taken', updated_at: ctx.now } };
  return { json: ctx }; });
""")
    run_sub(w, "Save taken", "CORE_SUB_63")
    code(w, "New offer request", r"""
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row;
  return { json: { system: ctx.system, channel: 'reoffer', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at,
    raw: { name: me.name, email: me.email, phone: me.phone, service: me.service, lead_key: me.person_key, replaces_booking: me.replaces_booking }, offer_row: me, lost_race: ctx.lost_race } }; });
""")
    run_sub(w, "Offer new times", "SAL2_SUB_10")
    for prefix in ("", "Stop: ", "Taken: "):
        code(w, f"{prefix}Build result", FMT_TIME_JS + BOOK_RESULT_JS)
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result and ctx.page_html.")
    w.chain("Start", "Read click", "Find the offer", "Check offer", "Offer still open?")
    w.link("Offer still open?", "Check the slot again", 0)
    w.link("Offer still open?", "Stop: Build result", 1)
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    w.chain("Check the slot again", "Slot free?")
    w.link("Slot free?", "Mark booked", 0)
    noop(w, "Not free any more", notes="Lane node: carries a slot that is no longer free along the empty row to 'Slot is taken'.")
    w.link("Slot free?", "Not free any more", 1)
    w.link("Not free any more", "Slot is taken")
    w.chain("Mark booked", "Save booking", "Read booked again", "List booked", "Who won?", "Lost the race?")
    w.link("Lost the race?", "Slot is taken", 0)
    w.link("Lost the race?", "Read my other offers", 1)
    w.chain("Slot is taken", "Save taken", "New offer request", "Offer new times", "Taken: Build result", "Taken: Write run log", "Taken: Return")
    w.chain("Read my other offers", "Close the rest", "Save closed offers", "Build confirmation", "Write confirmation",
            "Confirmation to send", "Approve confirmation", "Send if approved", "Send confirmation", "Tell the team", "Build result",
            "Write run log", "Return")
    w.step("CHECK THE LINK", "Finds the offer by its token. An unknown, used or expired link ends here with a short page.",
           "Table sal_bookings (CORE SUB 63)", "logic",
           [["Start", "Read click", "Find the offer", "Check offer", "Offer still open?", None, None, None],
            [None, None, None, None, None, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
    w.step("BOOK", "Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no "
           "longer free, the offer is marked and fresh times are sent (SAL2 SUB 10).", "settings.booking", "write",
           [["Check the slot again", "Slot free?", "Mark booked", "Save booking", "Read booked again", "List booked", "Who won?", "Lost the race?", None, None, None, None, None, None, None],
            [None, None, "Not free any more", None, None, None, None, None, "Slot is taken", "Save taken", "New offer request", "Offer new times", "Taken: Build result", "Taken: Write run log", "Taken: Return"]],
           grid=True)
    w.step("CLOSE THE REST", "The other offered times expire; a booking this one replaces is cancelled.", "Table sal_bookings",
           "write", [["Read my other offers", "Close the rest", "Save closed offers"]])
    w.step("CONFIRM", "The owner's confirmation template, approved by a person, then sent; the team is told.",
           "settings.templates.sal2_confirm, settings.alert", "write",
           [["Build confirmation", "Write confirmation", "Confirmation to send"], ["Approve confirmation", "Send if approved", "Send confirmation", "Tell the team"]])
    w.step("FINISH", "Result, page text and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
    return w


def build_sal2(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, booking=BOOKING,
                     intake={"base_url": "", "_doc": "The public address of this n8n, for example https://n8n.yourclinic.in"})
    offer_form = {"make": lambda w: form_trigger(w, "Owner form: offer times", "sal2-offer", "Offer meeting times",
                                                 "Sends a lead two or three free times to pick from.",
                                                 [{"fieldLabel": "Name", "requiredField": True},
                                                  {"fieldLabel": "Email", "fieldType": "email", "requiredField": True},
                                                  {"fieldLabel": "Phone"},
                                                  {"fieldLabel": "Service", "requiredField": True}]),
                  "channel": "form", "what": "An owner form (or another system) asks for times to be offered",
                  "needs": "Nothing"}
    subs = [sub10(base), sub11(base)]
    m1 = main("SAL2_MAIN_01", "SAL2 MAIN 01 Offer Slots", SYSTEM,
              "Sends a lead two or three free meeting times, each with its own booking link, after a person approves the message.",
              FOLDER, s, "SAL2_SUB_10", [offer_form], "sal2-main01-test",
              "Body: {name, email, service, now}. The result lists the offered times and, in test mode, their tokens.")
    link = {"make": lambda w: _pick_hook(w), "channel": "link", "what": "A lead clicks a time in the offer email",
            "needs": "settings.intake.base_url so the links point here"}
    m2 = main("SAL2_MAIN_02", "SAL2 MAIN 02 Slot Picked", SYSTEM,
              "Runs when a lead clicks one of the offered times: books it if it is still free and shows a short page.",
              FOLDER, s, "SAL2_SUB_11", [link], "sal2-main02-test", "Body: {t: <token>, now}.",
              link_reply="={{ $json.page_html }}",
              wf_settings={"saveDataSuccessExecution": "none", "saveManualExecutions": False})
    return subs + [m1, m2]


def _pick_hook(w):
    from lib import webhook
    return webhook(w, "Lead clicks a time", "sal2-pick", method="GET", respond="responseNode", auth=False)
