"""
sal2.py - SAL-2 First meeting booked (TUC sheet v1, wave 1).

Expert method: offer two or three real slots (never "when are you free?"), sized to the service, with a buffer and a
daily cap; book first come, first served (an offered time is not held, and the email says so); confirm in writing.
  SAL2 MAIN 01 Offer Slots   owner form (or SAL-1 / another system) -> SAL2 SUB 10
  SAL2 MAIN 02 Slot Picked   the lead opens a slot link and presses the button -> SAL2 SUB 11 -> a short page
  SAL2 SUB 10 Offer Slots    CORE 58 finds slots, a token per slot, rows saved as 'offered', CORE 54/55/56 send the offer
  SAL2 SUB 11 Book Slot      checks the token, CORE 58 checks the slot again, books, closes the other offers, tells the team
  SAL2 SUB 12 Confirm Slot   the confirmation by email, after a yes; started and not waited for, so the lead's page never waits
Bookings live in sal_bookings, the same table SUP-3 reads for reminders.
"""
from lib import WF, code, if_, noop, run_sub, start, token, form_trigger
from sysbase import settings_for, main, FMT_TIME_JS

SYSTEM = "SAL-2"
FOLDER = "Blueprint / SAL-2 First Meeting Booked"
TABLES = {"leads": "sal_leads", "bookings": "sal_bookings"}

TEMPLATES = {
    "sal2_offer": "Hi {name},\n\nThank you for your interest in {service}. Please pick a time that suits you:\n\n{slot_lines}\n\n"
                  "Open the link of the time you want and press the button, and it is yours. The first person to pick a time gets it. The links work for {hold_hours} hours.\n\n{signature}",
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
  const status = ctx.offer ? (ctx.sent && !['cancelled', 'blocked'].includes(ctx.sent.status) ? 'offered' : 'not sent') : (ctx.invalid ? 'invalid' : 'no slots');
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
    code(w, "Take each time", r"""
const ctx = $input.first().json; const b = ctx.settings.booking || {};
const offer_key = 'O-' + Date.parse(ctx.now).toString(36) + Math.random().toString(36).slice(2, 6);
const expires = new Date(Date.parse(ctx.now) + (b.hold_hours || 48) * 3600e3).toISOString();
return ctx.slots.map((sl, i) => ({ json: { offer_key, slot: sl, i, expires_at: expires } }));
""")
    token(w, "Make private links")
    code(w, "Build the offer rows", r"""
const ctx = $('Read lead').first().json; const L = ctx.lead;
return $input.all().map((it) => { const j = it.json;
  const row = { record_key: j.offer_key + '-' + j.i, offer_key: j.offer_key, person_key: L.lead_key, name: L.name, email: L.email, phone: L.phone,
    service: L.service, title: L.service + ' meeting', start: j.slot.start, end: j.slot.end, status: 'offered', token: j.token,
    expires_at: j.expires_at, replaces_booking: L.replaces_booking, updated_at: ctx.now };
  return { json: Object.assign({}, ctx, { slots: $('Find free slots').first().json.slots, offer_row: row, store_request: { action: 'insert', table: 'bookings', data: row } }) }; });
""")
    run_sub(w, "Save offered slot", "CORE_SUB_63", each=True)
    code(w, "Build offer message", FMT_TIME_JS + r"""
const items = $('Build the offer rows').all().map(x => x.json.offer_row);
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
    code(w, "Prepare the offer", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.lead.email, subject: ctx.draft.subject, text: ctx.draft.text }; ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send offer", "CORE_SUB_56")
    code(w, "Write a team note", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.alert = { kind: 'info', title: 'No meeting offered', text: `${ctx.lead.name || ctx.lead.email || 'A lead'} (${ctx.lead.service || 'no service'}): ${ctx.invalid || 'no free slot in the next ' + ((ctx.settings.booking || {}).days_ahead || 5) + ' days'}. Please arrange it by hand.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    for end in ("", " (no time)"):
        code(w, "Build result" + end, OFFER_RESULT_JS)
        run_sub(w, "Write run log" + end, "CORE_SUB_62")
        code(w, "Return" + end, "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result for the caller.")
    w.chain("Start", "Read lead", "Find free slots", "Slots and an email?")
    w.link("Slots and an email?", "Take each time", 0)
    w.link("Slots and an email?", "Write a team note", 1)
    w.chain("Write a team note", "Tell the team", "Build result (no time)", "Write run log (no time)", "Return (no time)")
    w.chain("Take each time", "Make private links", "Build the offer rows", "Save offered slot", "Build offer message", "Write offer",
            "Prepare the offer", "Ask the approver", "Apply the answer", "Send offer", "Build result", "Write run log", "Return")
    w.here = {"from": "The owner's form or another workflow asks for a meeting with one lead.",
              "job": "We find free times and send the lead an offer to pick from.",
              "person": ["Look in the diary for a few free times.", "Write down which times you offer to this lead.",
                         "Write a short email with one link for each time.", "Show the email to the owner and send it after a yes."],
              "back": "The result goes back: offer sent, no free time, or not sent.",
              "example": "Asha wants a teeth cleaning, and the clinic offers three times.",
              "people": "The owner says yes before the offer goes out."}
    w.example = {"case": "sal2_offer", "call": 0}
    w.step("FIND FREE TIMES",
           ["We read the details of the lead and the service that they want.",
            "The kind of service decides how many minutes the meeting takes.",
            "Then we look in the diary for free times over the next few working days."],
           "ctx.raw {name, email, phone, service, lead_key, replaces_booking}, settings.booking (durations, buffer_min, max_per_day, days_ahead, min_notice_hours, slots_to_offer), CORE SUB 58, CORE SUB 61 for the team note.",
           "logic",
           [["Start", "Read lead", "Find free slots", "Slots and an email?", None, None, None, None, None],
            [None, None, None, None, "Write a team note", "Tell the team", "Build result (no time)", "Write run log (no time)", "Return (no time)"]],
           grid=True,
           like="You look in the diary for a few times that fit.",
           cases=[("If there is no free time, or no email address", ["The team gets a note to arrange the meeting by hand, and the run ends."])],
           comes_in=["A request from {in.raw.Name}, {in.raw.Email}.", "The service: {in.raw.Service}."],
           card=["The meeting takes {out.booking_request.duration_min} minutes.",
                 "Free times found: {out.slots|count}. The first is {out.slots.0.start|when}."])
    w.step("NOTE THE TIMES, WRITE THE OFFER",
           ["Each time gets its own row in the bookings list, marked as offered.",
            "Each time also gets its own private link, which nobody can guess.",
            "The settings say when the offer runs out.",
            "Until then, the first person to click a time gets it.",
            "The email uses the owner's own words, with the links filled in."],
           "Table sal_bookings (CORE SUB 63), Crypto node for the link tokens, settings.booking.hold_hours and pick_path, settings.intake.base_url, settings.templates.sal2_offer (CORE SUB 54).",
           "write",
           [["Take each time", "Make private links", "Build the offer rows", "Save offered slot", "Build offer message", "Write offer", "Prepare the offer"]],
           like="You note which times you offered and write a short email.",
           card=["Rows added to the bookings list: {rows_added|count}, each marked {rows_added.0.row.status}.",
                 "The subject line is \"{out.outbound.subject}\"",
                 "The email starts: \"{out.outbound.text|line:2}\"",
                 "The first time offered: {rows_added.0.row.start|when}. The links work until {out.offer.expires_at|when}."])
    w.step("GET A YES AND SEND IT",
           ["The owner sees the email first and says yes or no.",
            "After a yes, the email with the offered times goes to the lead.",
            "After a no, or without any answer, nothing is sent to anyone.",
            "At the end we record the result and write one line in the log book."],
           "CORE SUB 55 (settings.approval), CORE SUB 56 (settings.send), CORE SUB 62 (core_run_log). Returns ctx.result {status, slots, send_status, text}.",
           "write",
           [["Ask the approver", "Apply the answer", "Send offer", "Build result", "Write run log", "Return"]],
           like="You show the email to the owner and post it after a yes.",
           card=["The owner's answer: {out.approval.decision}.",
                 "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}.",
                 "The result that goes back: {out.result.status}, with {out.result.slots|count} times."])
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
page = { booked: `Thank you. Your meeting is booked for ${fmtTime(row.start, tz)}. Please write it down.`,
  already_booked: `This time is already booked for you: ${fmtTime(row.start, tz)}.`,
  taken: `Sorry, that time was just taken. We will send you new times by email.`,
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
           "times, tells the team and starts the confirmation. A taken slot gets new times offered.", folder=FOLDER,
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
  ctx.store_request = { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "List booked", "CORE_SUB_63")
    code(w, "Check who was first", r"""
// Two people may click the same time at once. Both rows are 'booked' for a moment; the earlier booking wins, the other is undone.
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row; const s0 = Date.parse(me.start), e0 = Date.parse(me.end);
  const rows = ((ctx.store_result || {}).rows || []).filter(r => r.record_key !== me.record_key && Date.parse(r.start) < e0 && Date.parse(r.end) > s0);
  const myAt = ctx.now;
  const beaten = rows.some(r => (r.booked_at || '') < myAt || ((r.booked_at || '') === myAt && r.record_key < me.record_key));
  ctx.lost_race = beaten;
  ctx.store_request = beaten ? { action: 'update', table: 'bookings', data: { record_key: me.record_key, status: 'conflict', updated_at: ctx.now } }
    : { action: 'list', table: 'bookings', where: [{ field: 'offer_key', value: me.offer_key }], limit: 100000 };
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
    code(w, "Write to the team", FMT_TIME_JS + r"""
// The booking stands already, so the team hears about it at once, before anyone is asked about the confirmation.
const ctx = Object.assign({}, $('Check who was first').first().json); const s = ctx.settings; const me = ctx.offer_row; const tz = (s.business || {}).timezone;
ctx.booking = { record_key: me.record_key, start: me.start, end: me.end, status: 'booked' };
ctx.alert = { kind: 'info', title: 'Meeting booked', text: `${me.name} (${me.email}): ${me.service}, ${fmtTime(me.start, tz)}` };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    run_sub(w, "Start the confirmation", "SAL2_SUB_12", wait="={{ $json.test_mode === true }}",
            notes="Calls SAL2 SUB 12. It asks the owner for a yes, which can take hours, and the lead is looking at a page: so we do not wait, except in test mode.")
    code(w, "Mark it taken", r"""
// The time went to someone else (or is no longer free). Mark this offer and send fresh times.
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row;
  ctx.taken = true;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: me.record_key, status: ctx.lost_race ? 'conflict' : 'taken', updated_at: ctx.now } };
  return { json: ctx }; });
""")
    run_sub(w, "Save taken", "CORE_SUB_63")
    code(w, "Ask for new times", r"""
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row;
  return { json: { system: ctx.system, channel: 'reoffer', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at,
    raw: { name: me.name, email: me.email, phone: me.phone, service: me.service, lead_key: me.person_key, replaces_booking: me.replaces_booking }, offer_row: me, lost_race: ctx.lost_race } }; });
""")
    run_sub(w, "Offer new times", "SAL2_SUB_10", wait="={{ $json.test_mode === true }}",
            notes="Calls SAL2 SUB 10. The new offer needs a yes first, so we do not wait for it, except in test mode.")
    for end in ("", " (stop)", " (taken)"):
        code(w, "Build result" + end, FMT_TIME_JS + BOOK_RESULT_JS)
        run_sub(w, "Write run log" + end, "CORE_SUB_62")
        code(w, "Return" + end, "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result and ctx.page_html.")
    w.chain("Start", "Read click", "Find the offer", "Check offer", "Offer still open?")
    w.link("Offer still open?", "Check the slot again", 0)
    w.link("Offer still open?", "Build result (stop)", 1)
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    w.chain("Check the slot again", "Slot free?")
    w.link("Slot free?", "Mark booked", 0)
    noop(w, "Skip: not free now", notes="Lane node: carries a slot that is no longer free along the empty row to 'Mark it taken'.")
    w.link("Slot free?", "Skip: not free now", 1)
    w.link("Skip: not free now", "Mark it taken")
    w.chain("Mark booked", "Save booking", "Read booked again", "List booked", "Check who was first", "Lost the race?")
    w.link("Lost the race?", "Mark it taken", 0)
    w.link("Lost the race?", "Read my other offers", 1)
    w.chain("Mark it taken", "Save taken", "Ask for new times", "Offer new times", "Build result (taken)", "Write run log (taken)", "Return (taken)")
    w.chain("Read my other offers", "Close the rest", "Save closed offers", "Write to the team", "Tell the team", "Start the confirmation",
            "Build result", "Write run log", "Return")
    w.here = {"from": "A lead picks one of the times in the offer email.",
              "job": "We book that time, if it is still free, and tell the team.",
              "person": ["Check that the link belongs to a real offer.", "Look in the diary again, in case the time is gone.",
                         "Write the booking in and cross out the other times.", "Tell the team, and ask for a letter that confirms it."],
              "back": "The result goes back with a short page for the person who clicked.",
              "example": "Asha picks the first of the three times that the clinic offered.",
              "people": "The owner says yes before the confirmation goes out."}
    w.example = {"case": "sal2_pick", "call": 0}
    w.step("CHECK THE LINK",
           ["Each link belongs to one time in the bookings list.",
            "We look up the link and see whether that offer is still open.",
            "A wrong, used or expired link ends here, and the person sees a short page."],
           "ctx.raw.t = the token, table sal_bookings (CORE SUB 63). ctx.stop = invalid, already_booked or expired.",
           "logic",
           [["Start", "Read click", "Find the offer", "Check offer", "Offer still open?", None, None, None],
            [None, None, None, None, None, "Build result (stop)", "Write run log (stop)", "Return (stop)"]],
           grid=True,
           like="You check the name on the ticket before you let someone in.",
           comes_in=["One of the links in the offer email, with the button pressed."],
           card=["The link belongs to {out.offer_row.name}, for {out.offer_row.service}.",
                 "The time: {out.offer_row.start|when}. The offer is still {out.offer_row.status|say:offered=open;*=closed}."])
    w.step("BOOK THE TIME",
           ["We look in the diary once more, because someone else may have taken the time.",
            "If the time is free, we mark it as booked.",
            "Two people can click at the same moment, and then the first one wins.",
            "The other times of this offer are closed, so their links stop working."],
           "settings.booking (buffer_min, max_per_day), CORE SUB 58 (check), CORE SUB 63 (sal_bookings), SAL2 SUB 10 for fresh times. A booking that this one replaces is cancelled.",
           "write",
           [["Check the slot again", "Slot free?", "Mark booked", "Save booking", "Read booked again", "List booked", "Check who was first", "Lost the race?", "Read my other offers", "Close the rest", "Save closed offers", None, None, None, None],
            [None, None, "Skip: not free now", None, None, None, None, None, "Mark it taken", "Save taken", "Ask for new times", "Offer new times", "Build result (taken)", "Write run log (taken)", "Return (taken)"]],
           grid=True,
           like="You write the name in the diary and cross out the other times.",
           cases=[("If the time is gone", ["The bottom row says sorry and sends the lead new times."])],
           card=["Is the time still free? {out.slot_check.free|yesno}.",
                 "The booking row now says {rows_updated.0.changed.status}.",
                 "Rows changed in all: {rows_updated|count}. The other times of this offer now say {rows_updated.1.changed.status}."])
    w.step("TELL THE TEAM",
           ["The team gets a short note about the new meeting at once.",
            "The confirmation is a job of its own, and it starts here.",
            "We do not wait for it, because the lead is looking at the page.",
            "At the end we write the result, the page text and one log line."],
           "CORE SUB 61, SAL2 SUB 12 (waited for in test mode only), CORE SUB 62. Sets ctx.result and ctx.page_html.",
           "write",
           [["Write to the team", "Tell the team", "Start the confirmation", "Build result", "Write run log", "Return"]],
           like="You tell your team about the meeting, and ask for a letter.",
           card=["The team reads: \"{would_send.0.text|plain|line:2}\"",
                 "The page that {out.offer_row.name|first} sees: \"{out.result.page}\""])
    return w


def sub12(base):
    w = WF("SAL2_SUB_12", "SAL2 SUB 12 Confirm Slot", "SUB", SYSTEM,
           "Writes the confirmation of one booked meeting, sends it after a person says yes, and tells the team when it did not "
           "go out. SAL2 SUB 11 starts it and does not wait.", folder=FOLDER)
    start(w)
    code(w, "Collect the facts", FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const s = ctx.settings; const me = ctx.offer_row; const tz = (s.business || {}).timezone;
  ctx.draft_request = { template_key: 'sal2_confirm', to_name: me.name, fields: { service: me.service || 'your', when: fmtTime(me.start, tz), timezone: tz || 'UTC', place: (s.booking || {}).place } };
  return { json: ctx }; });
""")
    run_sub(w, "Write confirmation", "CORE_SUB_54")
    code(w, "Prepare the email", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.offer_row.email, subject: ctx.draft.subject, text: ctx.draft.text }; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Send if approved", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send confirmation", "CORE_SUB_56")
    code(w, "Check it went out", FMT_TIME_JS + r"""
// The meeting stands, whatever happens to the letter. When the letter did not go out, someone must tell the lead.
return $input.all().map((item) => { const ctx = item.json; const me = ctx.offer_row; const st = ctx.sent || {}; const gone = ['sent', 'dry_run'].includes(st.status);
  ctx.alert = gone ? { skip: true } : { kind: 'info', title: 'A confirmation did not go out', text: `${me.name} (${me.email || me.phone || 'no address'}) has a meeting on ${fmtTime(me.start, ((ctx.settings || {}).business || {}).timezone)}, but got no letter (${st.reason || st.status}). Please call or write.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.sent and ctx.approval.")
    w.chain("Start", "Collect the facts", "Write confirmation", "Prepare the email", "Ask the approver", "Send if approved", "Send confirmation", "Check it went out", "Tell the team", "Return")
    w.here = {"from": "The booking desk has just written a meeting in the diary.", "job": "We send the person a letter that confirms it.",
              "person": ["Write a short letter with the day, the time and the place.", "Show it to the owner, and send it after a yes."],
              "back": "Nobody waits for us, so the result only stays in this run.", "example": "Asha has a teeth cleaning at the clinic.",
              "people": "The owner says yes before the letter goes out."}
    w.example = {"case": "sal2_pick", "call": 0}
    w.step("WRITE THE LETTER",
           ["The letter names the service, the time and the place.", "Each fact comes from the booking, and nothing is guessed."],
           "ctx.offer_row, settings.booking.place, settings.templates.sal2_confirm (CORE SUB 54).", "logic",
           [["Start", "Collect the facts", "Write confirmation", "Prepare the email"]],
           like="You write a short letter about the meeting.",
           comes_in=["A meeting for {in.offer_row.name}: {in.offer_row.service}, {in.offer_row.start|when}."],
           card=["The email says: \"{out.outbound.text|line:2}\""])
    w.step("GET A YES AND SEND IT",
           ["The owner reads the letter first.", "After a yes, it goes out by email.",
            "If it does not go out, the team is told, and the meeting still stands."],
           "CORE SUB 55 (approval), CORE SUB 56 (send), CORE SUB 61 (alert). A run that fails sets off CORE MAIN 01 by itself.", "write",
           [["Ask the approver", "Send if approved", "Send confirmation", "Check it went out", "Tell the team", "Return"]],
           like="You show the letter to the owner, and post it after a yes.",
           card=["The owner's answer: {out.approval.decision}.",
                 "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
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
    subs = [sub10(base), sub12(base), sub11(base)]
    m1 = main("SAL2_MAIN_01", "SAL2 MAIN 01 Offer Slots", SYSTEM,
              "Sends a lead two or three free meeting times, each with its own booking link, after a person approves the message.",
              FOLDER, s, "SAL2_SUB_10", [offer_form], "sal2-main01-test",
              "Body: {name, email, service, now}. The result lists the offered times and, in test mode, their tokens.",
              reader={
                  "story": {"job": "The owner names a lead, and we email that person several meeting times to pick from.",
                            "person": ["Take the form with the lead's name, email address and service.", "Read the house rules, and stop if the owner said stop.",
                                       "Pass the request to the booking desk, which finds the times.", "The desk writes the offer and sends it after a yes."],
                            "example": "The clinic offers Asha three times for a teeth cleaning.",
                            "people": "The owner says yes before the offer goes out."},
                  "case": "sal2_offer", "title": "TAKE THE REQUEST", "desk": "Run the offer desk",
                  "like": "You take a slip that says who wants a meeting.",
                  "what": ["The owner fills in a short form about one lead.",
                           "The form asks for the name, the email, the phone and the service.",
                           "Another workflow can hand over the same request."],
                  "needs": "Form Trigger, path sal2-offer.",
                  "comes_in": ["A form about {in.Name}, {in.Email}.", "The service: {in.Service}."],
                  "card": ["The form goes on as it came, for {out.Name}."],
                  "hand": {"title": "HAND OVER TO THE OFFER DESK", "like": "You pass the slip to the person who keeps the diary.",
                           "what": ["We start a note that carries the request and all the settings.", "The offer desk finds the available times and writes the email.",
                                    "Its result comes back here after the desk has finished."],
                           "card": ["The desk's result: {out.result.status}, with {out.result.slots|count} times.",
                                    "The first time offered: {out.result.slots.0.start|when}.",
                                    "The reply: {out.result.send_status|say:dry_run=written, but not sent in a test run;sent=sent;blocked=blocked;cancelled=cancelled}."]}})
    link = {"make": lambda w: _pick_hook(w), "channel": "link", "what": "A lead clicks a time in the offer email",
            "needs": "settings.intake.base_url so the links point here"}
    m2 = main("SAL2_MAIN_02", "SAL2 MAIN 02 Slot Picked", SYSTEM,
              "Runs when a lead opens one of the offered times: shows a button, books the time when it is pressed and still free, and shows a short page.",
              FOLDER, s, "SAL2_SUB_11", [link], "sal2-main02-test", "Body: {t: <token>, now}.",
              link_reply="={{ $json.page_html }}", link_ask={"": ["Press the button to book the time that you picked.", "Book this time"]},
              reader={
                  "story": {"job": "When a lead picks an offered time, we book the meeting and show a short page.",
                            "person": ["See which meeting time the person picked from the email.", "Read the house rules, and stop if the owner said stop.",
                                       "Ask the person to press a button, to be sure.", "Ask the booking desk to write the time in the diary.", "Tell the person at once if the time is booked."],
                            "example": "Asha opens the first time in the offer email and presses the button.",
                            "people": "The owner says yes before the confirmation goes out."},
                  "case": "sal2_pick", "title": "TAKE THE CLICK", "desk": "Run the booking desk",
                  "like": "You pick up the phone, and the lead says which time they want.",
                  "what": ["The offer email has a separate link for every meeting time.", "Opening a link starts one run of this workflow, and so does its button.",
                           "The link carries a private code that belongs to one meeting time."],
                  "needs": "Webhook GET and POST sal2-pick, open to everyone. settings.intake.base_url so the links point here.",
                  "comes_in": ["The button was pressed, and the private code is {in.query.t|clip:12}."],
                  "card": ["The click goes on as it came, with its private code."],
                  "hand": {"title": "BOOK IT AND ANSWER THE PERSON", "like": "You write the time in the diary and tell the person at once.",
                           "what": ["Opening the link shows one button and changes nothing.", "Some mail programs open every link by themselves, so only the button counts.",
                                    "Then the booking desk checks the link and books the meeting.", "The person sees a short page at once.", "A run from the test door gets the result as data instead."],
                           "card": ["The desk's result: {out.result.status}, for {out.result.start|when}.",
                                    "The page says: \"{out.result.page}\""]}},
              wf_settings={"saveDataSuccessExecution": "none", "saveManualExecutions": False})
    return subs + [m1, m2]


def _pick_hook(w):
    from lib import webhook
    return webhook(w, "Lead clicks a time", "sal2-pick", method=["GET", "POST"], respond="responseNode", auth=False)
