# Demo runs: which input gave which output

Made by `blueprint/reader/results.py` from the records in this folder. Nothing here is typed by hand.
The runs use the real step code of the built workflows, outside n8n. No AI was called, no message was sent and no person was asked.
Each case lists what was a stand-in. The people and the messages are demo data.

| Case | Started by | Workflow runs | Messages it would send |
|---|---|---|---|
| [sal1_sneha_whatsapp](#sal1_sneha_whatsapp) | SAL1 MAIN 04 WhatsApp Enquiry | 19 | 2 |
| [sal1_vikram_webhook](#sal1_vikram_webhook) | SAL1 MAIN 05 Webhook Enquiry | 13 | 1 |
| [sal1_arjun_email](#sal1_arjun_email) | SAL1 MAIN 02 Email Enquiry | 19 | 2 |
| [sal1_aditya_form](#sal1_aditya_form) | SAL1 MAIN 01 Form Enquiry | 19 | 2 |
| [sal1_scorecard](#sal1_scorecard) | SAL1 MAIN 03 Daily Scorecard | 3 | 1 |
| [core_error_alert](#core_error_alert) | CORE MAIN 01 Error Alert | 2 | 1 |
| [core_due_check](#core_due_check) | CORE SUB 57 Due Check | 1 | 0 |
| [core_slots](#core_slots) | CORE SUB 58 Slots and Booking | 2 | 0 |
| [core_read_document](#core_read_document) | CORE SUB 59 Read Document | 2 | 0 |
| [core_checklist](#core_checklist) | CORE SUB 60 Checklist Status | 1 | 0 |
| [sal2_offer](#sal2_offer) | SAL2 MAIN 01 Offer Slots | 13 | 1 |
| [sal2_pick](#sal2_pick) | SAL2 MAIN 02 Slot Picked | 17 | 2 |
| [sal3_run](#sal3_run) | SAL3 MAIN 01 Follow-up Run | 21 | 2 |
| [sal4_quote](#sal4_quote) | SAL4 MAIN 01 Make Quote | 15 | 1 |
| [sal4_view](#sal4_view) | SAL4 MAIN 03 View Quote | 4 | 0 |
| [sal4_accept](#sal4_accept) | SAL4 MAIN 02 Accept | 18 | 2 |
| [sal5_import](#sal5_import) | SAL5 MAIN 01 Upload List | 11 | 0 |
| [sal5_day](#sal5_day) | SAL5 MAIN 02 Daily Outreach | 11 | 1 |
| [sal5_stop](#sal5_stop) | SAL5 MAIN 03 Opt Out | 5 | 0 |
| [sup1_order](#sup1_order) | SUP1 MAIN 01 Status Question | 13 | 1 |
| [sup2_urgent](#sup2_urgent) | SUP2 MAIN 01 Support Intake | 19 | 2 |
| [sup2_clock](#sup2_clock) | SUP2 MAIN 02 Reply Clock | 7 | 1 |
| [sup2_replied](#sup2_replied) | SUP2 MAIN 03 Replied | 5 | 0 |
| [sup3_run](#sup3_run) | SUP3 MAIN 01 Reminder Run | 13 | 1 |
| [sup3_change](#sup3_change) | SUP3 MAIN 02 Customer Answer | 18 | 1 |
| [sup3_outcome](#sup3_outcome) | SUP3 MAIN 03 Visit Outcome | 5 | 0 |
| [sup4_return](#sup4_return) | SUP4 MAIN 01 Return Request | 13 | 1 |
| [sup4_photo](#sup4_photo) | SUP4 MAIN 02 Photo Upload | 15 | 1 |
| [sup5_ask](#sup5_ask) | SUP5 MAIN 01 Ask Run | 14 | 1 |
| [sup5_rating](#sup5_rating) | SUP5 MAIN 02 Rating | 8 | 1 |
| [sup5_review](#sup5_review) | SUP5 MAIN 03 Review Replies | 6 | 1 |
| [fin1_chase](#fin1_chase) | FIN1 MAIN 01 Invoice Chase | 16 | 1 |
| [fin1_reply](#fin1_reply) | FIN1 MAIN 02 Customer Reply | 7 | 1 |
| [fin2_upload](#fin2_upload) | FIN2 MAIN 01 Bill Upload | 12 | 1 |
| [fin2_inbox](#fin2_inbox) | FIN2 MAIN 02 Bills Inbox | 10 | 1 |
| [fin2_export](#fin2_export) | FIN2 MAIN 03 Export | 7 | 1 |
| [fin3_request](#fin3_request) | FIN3 MAIN 01 New Period | 18 | 2 |
| [fin3_upload](#fin3_upload) | FIN3 MAIN 02 Upload | 17 | 3 |
| [fin3_chase](#fin3_chase) | FIN3 MAIN 03 Chase Run | 15 | 3 |
| [fin4_statement](#fin4_statement) | FIN4 MAIN 01 Statement Upload | 14 | 1 |
| [fin4_decide](#fin4_decide) | FIN4 MAIN 02 Person Decides | 6 | 0 |
| [fin4_gateway](#fin4_gateway) | FIN4 MAIN 03 Gateway Payment | 10 | 0 |
| [fin5_calendar](#fin5_calendar) | FIN5 MAIN 01 Make Calendar | 27 | 1 |
| [fin5_reminder](#fin5_reminder) | FIN5 MAIN 02 Reminder Run | 13 | 1 |
| [fin5_done](#fin5_done) | FIN5 MAIN 03 Done or Moved | 5 | 0 |
| [ops1_night](#ops1_night) | OPS1 MAIN 01 Nightly Sync | 13 | 1 |
| [ops1_changed](#ops1_changed) | OPS1 MAIN 02 Record Changed | 10 | 0 |
| [ops2_start](#ops2_start) | OPS2 MAIN 01 New Customer | 12 | 2 |
| [ops2_form_part](#ops2_form_part) | OPS2 MAIN 02 Intake | 8 | 0 |
| [ops2_remind](#ops2_remind) | OPS2 MAIN 04 Reminder Run | 13 | 2 |
| [ops2_form_rest](#ops2_form_rest) | OPS2 MAIN 02 Intake | 29 | 3 |
| [ops2_tick_contract](#ops2_tick_contract) | OPS2 MAIN 03 Owner Check | 7 | 0 |
| [ops2_tick_paid](#ops2_tick_paid) | OPS2 MAIN 03 Owner Check | 7 | 1 |
| [ops3_order](#ops3_order) | OPS3 MAIN 01 New Order | 15 | 1 |
| [ops3_shipped](#ops3_shipped) | OPS3 MAIN 02 Shipped | 7 | 0 |
| [ops3_held](#ops3_held) | OPS3 MAIN 01 New Order | 9 | 1 |
| [ops3_release](#ops3_release) | OPS3 MAIN 03 Hold Decision | 7 | 0 |
| [ops4_plan](#ops4_plan) | OPS4 MAIN 01 Evening Plan | 14 | 7 |
| [ops4_not_done](#ops4_not_done) | OPS4 MAIN 02 Job Done | 4 | 1 |
| [ops5_apply](#ops5_apply) | OPS5 MAIN 01 Application | 10 | 2 |
| [ops5_apply_two](#ops5_apply_two) | OPS5 MAIN 01 Application | 10 | 2 |
| [ops5_list](#ops5_list) | OPS5 MAIN 02 Shortlist | 4 | 1 |
| [ops5_decide](#ops5_decide) | OPS5 MAIN 03 Decision | 8 | 3 |
| [ops5_clean](#ops5_clean) | OPS5 MAIN 04 Retention | 7 | 1 |
| [mkt1_talk](#mkt1_talk) | MKT1 MAIN 01 New Recording | 36 | 4 |
| [mkt2_first](#mkt2_first) | MKT2 MAIN 01 Posting Run | 10 | 0 |
| [mkt2_post](#mkt2_post) | MKT2 MAIN 01 Posting Run | 10 | 1 |
| [mkt3_check](#mkt3_check) | MKT3 MAIN 01 Check | 5 | 0 |
| [mkt4_update](#mkt4_update) | MKT4 MAIN 02 Add an Update | 3 | 0 |
| [mkt4_draft](#mkt4_draft) | MKT4 MAIN 01 Monthly Draft | 10 | 1 |
| [mkt5_report](#mkt5_report) | MKT5 MAIN 01 Monthly Report | 10 | 2 |
| [sal1_small_ai](#sal1_small_ai) | SAL1 MAIN 01 Form Enquiry | 20 | 2 |

## sal1_sneha_whatsapp

Sneha Iyer must move in within three weeks and asks if work can start right away. The demo row E-0009 is a form message; here the same words arrive as a WhatsApp message.

Clock of the run: 2026-12-02T10:50:00+05:30

**Input**

> We have to move in within three weeks. Can you start right away?
> Thanks
> Sneha

**Output**

- Kind: new enquiry. Urgent: yes. Service: not named.
- Still missing: nothing.
- Path: a new enquiry. Final status in the list: `dry_run`.
- The reply (written, not sent):

> Hi Sneha,
>
> Thank you for your message about moving in within three weeks. Our team has been told and will contact you as soon as possible.
>
> Team Studio Northlight

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] URGENT SAL-1 Approval needed
> To: 9918058887 (whatsapp)
> Why: approval rule
>
> Hi Sneha,
>
> Thank you for your message about moving in within three weeks. Our team has been told and will contact you as soon as possible.
>
> Team Studio Northlight
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] URGENT SAL-1 New enquiry
> Sneha Iyer (919918058887)
> Service: not clear | Intent: new_enquiry
> Owner: Studio coordinator | Reply: dry_run
>
> "We have to move in within three weeks. Can you start right away?
> Thanks
> Sneha"

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.
- The demo data has no WhatsApp rows, so row E-0009 is put in the shape WhatsApp sends.
- CORE_SUB_50/ALT: Ask AI with key: The AI's labels are a stand-in: the answer the demo data expects for E-0009 (expected.json).
- CORE_SUB_50/ALT: Ask AI with key: The AI's two reply sentences are a stand-in, written to pass the reply checks.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL1 SUB 10 Process Enquiry**

| Step | What changed in the data |
|---|---|
| 1. TAKE THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = enquiries; `match_request.follow_up_days` = 14 |
| 2. SAVE WHO WROTE | `message.channel` = whatsapp; `message.received_at` = 2026-12-02T05:19:51.000Z; `message.sender.name` = Sneha Iyer; `message.sender.phone` = 919918058887; `message.sender.handle` = 919918058887; `message.sender.phone_digits` = 9918058887; `message.text` = We have to move in within three weeks. Can you start right away? / Thanks / Sneha; `message.is_auto_reply` = false; and 8 more |
| 3. WORK OUT WHAT THEY WANT | `classification.intent` = new_enquiry; `classification.urgency` = high; `classification.given_details.timeline` = within three weeks; `classification.language` = en; `classification.confidence` = 0.8; `classification.source` = model; `classification.reason` = must move in soon; `classification.decided` = true; and 19 more |
| 4. WRITE, ASK, SEND | `llm.text` = {"subject": "We have your message", "thanks": "Thank you for your message about moving in within three weeks.", "next_step": "Our team has been told and will...; `llm.data.subject` = We have your message; `llm.data.thanks` = Thank you for your message about moving in within three weeks.; `llm.data.next_step` = Our team has been told and will contact you as soon as possible.; `draft.subject` = We have your message; `draft.text` = Hi Sneha, /  / Thank you for your message about moving in within three weeks. Our team has been told and will contact you as soon as possible. /  / Team Studio North...; `draft.needs_approval` = false; `draft.used_fallback` = false; and 18 more |
| 5. TELL THE TEAM, NOTE IT DOWN | `result.record_id` = SAL1-mx5ofoca-75jw; `result.enquiry_id` = wamid.E-0009; `result.intent` = new_enquiry; `result.urgency` = high; `result.action` = reply_auto; `result.path` = sales_reply; `result.status` = dry_run; `result.approval` = approved; and 5 more |

Every step of every run in this case: `sal1_sneha_whatsapp.json`.

## sal1_vikram_webhook

Vikram Joshi, a customer the studio already knows, asks when the carpenter will come back. Another system posts the message to the web link.

Clock of the run: 2026-12-02T14:06:05+05:30

**Input**

> Hi there,
> When will the carpenter come back to fix the wardrobe door?
> Please let me know.
> Vikram

**Output**

- Kind: existing customer. Urgent: no. Service: not named.
- Still missing: nothing.
- Path: a customer we know. Final status in the list: `sent_to_support`.

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-1 Existing customer wrote in
> Vikram Joshi (vikram.joshi93@example.com)
> Service: not clear | Intent: existing_customer
> Owner: Studio coordinator | Reply: sent_to_support
>
> "Hi there,
> When will the carpenter come back to fix the wardrobe door?
> Please let me know.
> Vikram"

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.
- The demo row E-0010 is an email; here another system posts the same row to the web link.

**Step by step, SAL1 SUB 10 Process Enquiry**

| Step | What changed in the data |
|---|---|
| 1. TAKE THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = enquiries; `match_request.follow_up_days` = 14 |
| 2. SAVE WHO WROTE | `message.channel` = email; `message.received_at` = 2026-12-02T14:05:59; `message.sender.name` = Vikram Joshi; `message.sender.email` = vikram.joshi93@example.com; `message.subject` = Question about my booking; `message.text` = Hi there, / When will the carpenter come back to fix the wardrobe door? / Please let me know. / Vikram; `message.is_auto_reply` = false; `message.external_id` = E-0010; and 8 more |
| 3. WORK OUT WHAT THEY WANT | `classification.urgency` = normal; `classification.language` = en; `classification.confidence` = 1; `classification.source` = rules; `classification.decided` = true; `classification.intent` = existing_customer; `classification.reason` = sender is a customer; `owner` = Studio coordinator; and 6 more |
| 4. WRITE, ASK, SEND | `support_note` = Existing customer. No sales reply sent. Support should pick this up. |
| 5. TELL THE TEAM, NOTE IT DOWN | `result.record_id` = SAL1-mx5vfu9u-i2kx; `result.enquiry_id` = E-0010; `result.intent` = existing_customer; `result.urgency` = normal; `result.action` = alert_support; `result.path` = support_handoff; `result.status` = sent_to_support; `result.used_fallback` = false; and 2 more |

Every step of every run in this case: `sal1_vikram_webhook.json`.

## sal1_arjun_email

Arjun Reddy emails Studio Northlight about full home interiors. The email gives the property type, the place and the budget, but no timeline.

Clock of the run: 2026-12-02T14:28:40+05:30

**Input**

> Hi there,
> We just got possession of our new place and want full interiors done. It is a duplex. The site is in Pune. Our budget is around Rs 15 lakh.
> Thank you

**Output**

- Kind: new enquiry. Urgent: no. Service: Full home interiors.
- Still missing: timeline.
- Path: a new enquiry. Final status in the list: `dry_run`.
- The reply (written, not sent):

> Hi Arjun,
>
> Thank you for your message about full home interiors for your new duplex in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: timeline?
>
> Team Studio Northlight

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-1 Approval needed
> To: arjun.reddy50@example.com (email)
> Why: approval rule
>
> Hi Arjun,
>
> Thank you for your message about full home interiors for your new duplex in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: timeline?
>
> Team Studio Northlight
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-1 New enquiry
> Arjun Reddy (arjun.reddy50@example.com)
> Service: Full home interiors | Intent: new_enquiry
> Owner: Studio coordinator | Reply: dry_run
>
> "Hi there,
> We just got possession of our new place and want full interiors done. It is a duplex. The site is in Pune. Our budget is around Rs 15 lakh.
> Thank you"

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.
- CORE_SUB_50/ALT: Ask AI with key: The AI's labels are a stand-in: the answer the demo data expects for E-0011 (expected.json), with the words Arjun used for each detail.
- CORE_SUB_50/ALT: Ask AI with key: The AI's two reply sentences are a stand-in, written to pass the reply checks.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL1 SUB 10 Process Enquiry**

| Step | What changed in the data |
|---|---|
| 1. TAKE THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = enquiries; `match_request.follow_up_days` = 14 |
| 2. SAVE WHO WROTE | `message.channel` = email; `message.received_at` = 2026-12-02T14:28:32+05:30; `message.sender.name` = Arjun Reddy; `message.sender.email` = arjun.reddy50@example.com; `message.subject` = Enquiry: Full home interiors; `message.text` = Hi there, / We just got possession of our new place and want full interiors done. It is a duplex. The site is in Pune. Our budget is around Rs 15 lakh. / Thank you; `message.is_auto_reply` = false; `message.external_id` = <E-0011@mail.example.com>; and 7 more |
| 3. WORK OUT WHAT THEY WANT | `classification.intent` = new_enquiry; `classification.urgency` = normal; `classification.service` = Full home interiors; `classification.missing_fields` = ["timeline"]; `classification.given_details.property_type` = It is a duplex; `classification.given_details.location` = The site is in Pune; `classification.given_details.budget` = around Rs 15 lakh; `classification.language` = en; and 27 more |
| 4. WRITE, ASK, SEND | `llm.text` = {"subject": "Your enquiry about full home interiors", "thanks": "Thank you for your message about full home interiors for your new duplex in Pune.", "next_st...; `llm.data.subject` = Your enquiry about full home interiors; `llm.data.thanks` = Thank you for your message about full home interiors for your new duplex in Pune.; `llm.data.next_step` = A member of our team will contact you soon.; `draft.subject` = Your enquiry about full home interiors; `draft.text` = Hi Arjun, /  / Thank you for your message about full home interiors for your new duplex in Pune. A member of our team will contact you soon. /  / To help us prepare,...; `draft.needs_approval` = false; `draft.used_fallback` = false; and 18 more |
| 5. TELL THE TEAM, NOTE IT DOWN | `result.record_id` = SAL1-mx5w8vsq-0f63; `result.enquiry_id` = <E-0011@mail.example.com>; `result.intent` = new_enquiry; `result.urgency` = normal; `result.service` = Full home interiors; `result.missing_fields` = ["timeline"]; `result.action` = reply_auto; `result.path` = sales_reply; and 7 more |

Every step of every run in this case: `sal1_arjun_email.json`.

## sal1_aditya_form

Aditya Iyer fills in the web form for an office fit-out. The form gives the place and the budget, but not the area or the timeline.

Clock of the run: 2026-12-02T18:01:20+05:30

**Input**

> Dear team,
> We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh.
> Regards

**Output**

- Kind: new enquiry. Urgent: no. Service: Office fit-out.
- Still missing: area, timeline.
- Path: a new enquiry. Final status in the list: `dry_run`.
- The reply (written, not sent):

> Hi Aditya,
>
> Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: area, timeline?
>
> Team Studio Northlight

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-1 Approval needed
> To: aditya.iyer80@example.com (email)
> Why: approval rule
>
> Hi Aditya,
>
> Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: area, timeline?
>
> Team Studio Northlight
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-1 New enquiry
> Aditya Iyer (aditya.iyer80@example.com)
> Service: Office fit-out | Intent: new_enquiry
> Owner: Principal designer | Reply: dry_run
>
> "Dear team,
> We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh.
> Regards"

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.
- CORE_SUB_50/ALT: Ask AI with key: The AI's labels are a stand-in: the answer the demo data expects for E-0014 (expected.json), with the words Aditya used for each detail.
- CORE_SUB_50/ALT: Ask AI with key: The AI's two reply sentences are a stand-in, written to pass the reply checks.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL1 SUB 10 Process Enquiry**

| Step | What changed in the data |
|---|---|
| 1. TAKE THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = enquiries; `match_request.follow_up_days` = 14 |
| 2. SAVE WHO WROTE | `message.channel` = form; `message.received_at` = 2026-12-02T18:01:13+05:30; `message.sender.name` = Aditya Iyer; `message.sender.email` = aditya.iyer80@example.com; `message.sender.phone` = +91 98414 85253; `message.sender.phone_digits` = 9841485253; `message.text` = Dear team, / We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh. / Regards; `message.service_selected` = Office fit-out; and 9 more |
| 3. WORK OUT WHAT THEY WANT | `classification.intent` = new_enquiry; `classification.urgency` = normal; `classification.service` = Office fit-out; `classification.missing_fields` = ["area", "timeline"]; `classification.given_details.location` = The site is in Pune; `classification.given_details.budget` = around Rs 15 lakh; `classification.language` = en; `classification.confidence` = 0.9; and 25 more |
| 4. WRITE, ASK, SEND | `llm.text` = {"subject": "Your enquiry about an office fit-out", "thanks": "Thank you for your message about the fit-out of your new office in Pune.", "next_step": "A mem...; `llm.data.subject` = Your enquiry about an office fit-out; `llm.data.thanks` = Thank you for your message about the fit-out of your new office in Pune.; `llm.data.next_step` = A member of our team will contact you soon.; `draft.subject` = Your enquiry about an office fit-out; `draft.text` = Hi Aditya, /  / Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon. /  / To help us prepare, could y...; `draft.needs_approval` = false; `draft.used_fallback` = false; and 18 more |
| 5. TELL THE TEAM, NOTE IT DOWN | `result.record_id` = SAL1-mx63udh6-5mk3; `result.enquiry_id` = SAL1-mx63udh6-5mk3; `result.intent` = new_enquiry; `result.urgency` = normal; `result.service` = Office fit-out; `result.missing_fields` = ["area", "timeline"]; `result.action` = reply_auto; `result.path` = sales_reply; and 7 more |

Every step of every run in this case: `sal1_aditya_form.json`.

## sal1_scorecard

The morning after: the daily scorecard counts the four demo enquiries above and posts the numbers to the team.

Clock of the run: 2026-12-03T09:00:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "alerted": {
  "channel": "telegram",
  "skipped": false,
  "reason": "",
  "at": "2026-12-03T03:30:00.250Z"
 }
}
```

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-1 Daily scorecard
> Enquiries in the last 24 hours: 4
> By status: {"dry_run":3,"sent_to_support":1}
> By intent: {"new_enquiry":3,"existing_customer":1}
> Not finished yet (waiting for approval, or stopped): 0
> Average seconds to first reply: no replies sent

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.

**Step by step, SAL1 MAIN 03 Daily Scorecard**

| Step | What changed in the data |
|---|---|
| 1. START EACH MORNING | `settings.system` = SAL-1; `settings.stop_switch_on` = false; `settings.test_run_on` = true; `settings.test_mode_on` = false; `settings.business` = Studio Northlight; `settings.alert_by` = telegram |
| 2. COUNT AND TELL THE TEAM | `system` = SAL-1; `store_request.action` = list; `store_request.table` = enquiries; `store_request.limit` = 5000; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2026-12-03T03:30:00.250Z |

Every step of every run in this case: `sal1_scorecard.json`.

## core_error_alert

A pretend failure: the email workflow could not reach the inbox. n8n hands the failure to the error alert workflow.

Clock of the run: 2026-12-02T15:00:00+05:30

**Input**

```json
{
 "execution": {
  "id": "231",
  "url": "https://n8n.example.com/workflow/demo/executions/231",
  "error": {
   "message": "The email inbox did not answer in time."
  },
  "lastNodeExecuted": "New email",
  "mode": "trigger"
 },
 "workflow": {
  "id": "wf-SAL1_MAIN_02",
  "name": "SAL1 MAIN 02 Email Enquiry"
 }
}
```

**Output**

```json
{
 "alerted": {
  "channel": "telegram",
  "skipped": false,
  "reason": "",
  "at": "2026-12-02T09:30:00.000Z"
 }
}
```

Message it would send by telegram to `demo-team-chat`:

> URGENT CORE Workflow failed
> SAL1 MAIN 02 Email Enquiry
> Step: New email
> Error: The email inbox did not answer in time.
> https://n8n.example.com/workflow/demo/executions/231

**Stand-ins in this case**

- The failure is made up. The team chat name stands in the Config values.

**Step by step, CORE MAIN 01 Error Alert**

| Step | What changed in the data |
|---|---|
| 1. CATCH THE FAILURE | `settings.system` = CORE; `settings.stop_switch_on` = false; `settings.test_run_on` = false; `settings.test_mode_on` = false; `settings.alert_by` = telegram |
| 2. TELL THE TEAM | `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2026-12-02T09:30:00.000Z |

Every step of every run in this case: `core_error_alert.json`.

## core_due_check

The follow-up system asks which of three leads are due for a follow-up today. The leads are from the SAL-3 demo data, in their starting state.

Clock of the run: 2027-09-22T10:40:00+05:30

**Input**

```json
{
 "system": "SAL-3",
 "now": "2027-09-22T05:10:00.000Z",
 "due_request": {
  "mode": "calendar_days",
  "days": [
   2,
   5,
   10,
   21
  ],
  "max_attempts": 4,
  "max_per_run": 40,
  "anchor_field": "_anchor",
  "attempts_field": "followup_step",
  "last_field": "last_outbound_at",
  "inbound_field": "last_inbound_at",
  "stop_if": [
   {
    "field": "_opted",
    "op": "eq",
    "value": "yes",
    "why": "opted out"
   },
   {
    "field": "_booked",
    "op": "eq",
    "value": "yes",
    "why": "booked"
   }
  ],
  "business": {
   "name": "BrightSmile Dental",
   "industry": "Dental clinic",
   "city": "Pune",
   "timezone": "Asia/Kolkata",
   "hours": {
    "open": 9,
    "close": 19,
    "days": [
     0,
     1,
     2,
     3,
     4,
     5
    ]
   },
   "tone": "warm, short and clear",
   "signature": "Team BrightSmile Dental",
   "facts": [
    "We are open Monday to Saturday, 9 am to 7 pm",
    "We reply within one working day"
   ],
   "never_state": [
    "prices",
    "medical advice",
    "promised dates"
   ],
   "holidays": [
    "2027-01-26",
    "2027-08-15",
    "2027-10-02",
    "2027-12-25"
   ]
  },
  "now": "2027-09-22T05:10:00.000Z",
  "items": [
   {
    "record_key": "P-DEMO-001",
    "name": "Lalit Iyer",
    "email": "lalit.1@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-13T08:50:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-13T08:50:00.000Z",
    "_topic": "Dental implant",
    "_named": true,
    "_opted": "no",
    "_booked": "no"
   },
   {
    "record_key": "P-DEMO-006",
    "name": "Priya Iyer",
    "email": "priya.6@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-20T09:50:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-20T09:50:00.000Z",
    "_topic": "Braces or aligners",
    "_named": true,
    "_opted": "no",
    "_booked": "no"
   },
   {
    "record_key": "P-DEMO-005",
    "name": "Vani Mehta",
    "email": "vani.5@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-21T10:10:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-21T10:10:00.000Z",
    "_topic": "Teeth whitening",
    "_named": true,
    "_opted": "no",
    "_booked": "no"
   }
  ]
 }
}
```

**Output**

```json
{
 "due": {
  "due": [
   {
    "record_key": "P-DEMO-001",
    "name": "Lalit Iyer",
    "email": "lalit.1@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-13T08:50:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-13T08:50:00.000Z",
    "_topic": "Dental implant",
    "_named": true,
    "_opted": "no",
    "_booked": "no",
    "_attempt": 1,
    "_final": false,
    "_due_day": "2027-09-15",
    "_skipped": 0
   },
   {
    "record_key": "P-DEMO-006",
    "name": "Priya Iyer",
    "email": "priya.6@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-20T09:50:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-20T09:50:00.000Z",
    "_topic": "Braces or aligners",
    "_named": true,
    "_opted": "no",
    "_booked": "no",
    "_attempt": 1,
    "_final": false,
    "_due_day": "2027-09-22",
    "_skipped": 0
   }
  ],
  "escalate": [],
  "stopped": [],
  "waiting": [
   {
    "record_key": "P-DEMO-005",
    "name": "Vani Mehta",
    "email": "vani.5@example.com",
    "followup_step": 0,
    "last_inbound_at": "2027-09-21T10:10:00.000Z",
    "last_outbound_at": "",
    "_anchor": "2027-09-21T10:10:00.000Z",
    "_topic": "Teeth whitening",
    "_named": true,
    "_opted": "no",
    "_booked": "no",
    "_due_day": "2027-09-23"
   }
  ],
  "held": [],
  "today": "2027-09-22",
  "checked_at": "2027-09-22T05:10:00.000Z"
 }
}
```

**Stand-ins in this case**

- The three leads are put in the shape SAL3 SUB 10 hands over, with their starting dates from the demo data.

**Step by step, CORE SUB 57 Due Check**

| Step | What changed in the data |
|---|---|
| 1. SORT WHAT IS DUE | `due.due` = [{"record_key":"P-DEMO-001","name":"Lalit Iyer","email":"lalit.1@example.com","followup_step":0,"last_inbound_at":"2027-09-13T08:50:00.000Z","last_outbound_a...; `due.waiting` = [{"record_key": "P-DEMO-005", "name": "Vani Mehta", "email": "vani.5@example.com", "followup_step": 0, "last_inbound_at": "2027-09-21T10:10:00.000Z", "last_o...; `due.today` = 2027-09-22; `due.checked_at` = 2027-09-22T05:10:00.000Z |

Every step of every run in this case: `core_due_check.json`.

## core_slots

The booking system asks for three free times for a 30 minute visit. One time that day is already taken.

Clock of the run: 2027-03-01T09:30:00+05:30

**Input**

```json
{
 "system": "SAL-2",
 "now": "2027-03-01T04:00:00.000Z",
 "lead": {
  "name": "Asha Shah",
  "email": "asha.34@example.com",
  "service": "Teeth cleaning"
 },
 "booking_request": {
  "action": "find_slots",
  "duration_min": 30,
  "buffer_min": 10,
  "max_per_day": 8,
  "days_ahead": 5,
  "min_notice_hours": 3,
  "max_slots": 3,
  "now": "2027-03-01T04:00:00.000Z"
 }
}
```

**Output**

```json
{
 "slots": [
  {
   "start": "2027-03-01T08:00:00.000Z",
   "end": "2027-03-01T08:30:00.000Z"
  },
  {
   "start": "2027-03-01T08:30:00.000Z",
   "end": "2027-03-01T09:00:00.000Z"
  },
  {
   "start": "2027-03-01T09:00:00.000Z",
   "end": "2027-03-01T09:30:00.000Z"
  }
 ]
}
```

**Stand-ins in this case**

- One earlier booking (12:30 pm that day) is put in the bookings list, so the example shows a taken time.

**Step by step, CORE SUB 58 Slots and Booking**

| Step | What changed in the data |
|---|---|
| 1. READ THE REQUEST | `_cal.type` = table; `_cal.action` = find_slots; `_cal.from` = 2027-03-01T04:00:00.000Z; `_cal.to` = 2027-03-07T04:00:00.000Z; `_cal.title` = Meeting; `store_request.action` = list; `store_request.table` = bookings; `store_request.where` = [{"field": "status", "value": "booked"}] |
| 2. LOOK AT THE CALENDAR | `store_result.rows` = [{"id": 1, "record_key": "B-DEMO-1", "person_key": "P-DEMO-2", "name": "Rohan Gill", "start": "2027-03-01T07:00:00.000Z", "end": "2027-03-01T07:30:00.000Z", ...; `store_result.count` = 1; `store_result.action` = list; `store_result.table` = bookings |
| 3. FIND FREE TIMES OR BOOK | `slots` = [{"start": "2027-03-01T08:00:00.000Z", "end": "2027-03-01T08:30:00.000Z"}, {"start": "2027-03-01T08:30:00.000Z", "end": "2027-03-01T09:00:00.000Z"}, {"start"... |

Every step of every run in this case: `core_slots.json`.

## core_read_document

The bills system asks the AI to read three facts from a supplier's bill: the bill number, the date and the total.

Clock of the run: 2027-03-01T11:00:00+05:30

**Input**

```json
{
 "system": "FIN-2",
 "document_request": {
  "kind": "supplier bill (tax invoice)",
  "text": "Patil and Associates\nBill No: PA/27-28/267\nBill Date: March 1, 2027\nGSTIN: 27AAKFP3378H1ZU\nCustomer: Kaveri Home Store GSTIN 27AAKCK4821M1Z4\nDescription: Professional fees, GST filing March\nAmount before tax 4,750.00\nCGST 9% 427.50\nSGST 9% 427.50\nTotal Amount Payable Rs. 5,605.00\nPay by NEFT to the account on file.",
  "fields": [
   {
    "name": "bill_no",
    "description": "the invoice or bill number, exactly as printed",
    "required": true
   },
   {
    "name": "bill_date",
    "description": "the invoice date as YYYY-MM-DD (day first in India: 05/03/2027 is 2027-03-05)",
    "required": true
   },
   {
    "name": "total",
    "description": "the grand total in rupees, a number",
    "required": true
   }
  ]
 }
}
```

**Output**

```json
{
 "document": {
  "fields": {
   "bill_no": "PA/27-28/267",
   "bill_date": "2027-03-01",
   "total": 5605
  },
  "line_items": [],
  "confidence": 0.9,
  "missing": [],
  "problems": [],
  "needs_review": false
 }
}
```

**Stand-ins in this case**

- The bill's text is the text of demo bill B001.
- CORE_SUB_50/ALT: Ask AI with key: The AI's answer is a stand-in: the true values of bill B001 from the demo data.

**Step by step, CORE SUB 59 Read Document**

| Step | What changed in the data |
|---|---|
| 1. GET THE TEXT | nothing added |
| 2. ASK THE AI TO COPY FACTS | `document_text` = "Patil and Associates\nBill No: PA/27-28/267\nBill Date: March 1, 2027\nGSTIN: 27AAKFP3378H1ZU\nCustomer: Kaveri Home Store GSTIN 27AAKCK4821M1Z4\nDescriptio...; `llm_request.json` = true; `llm_request.max_tokens` = 900; `llm_request.temperature` = 0; `llm_request.system` = You copy facts from business documents exactly. If a field is not in the document, return null for it. Never guess.; `llm_request.user` = "Document kind: supplier bill (tax invoice)\nFields:\n- bill_no: the invoice or bill number, exactly as printed\n- bill_date: the invoice date as YYYY-MM-DD ...; `llm.ok` = true; `llm.text` = {"fields": {"bill_no": "PA/27-28/267", "bill_date": "2027-03-01", "total": 5605}, "line_items": [], "confidence": 0.9}; and 7 more |
| 3. CHECK THE FACTS | `document.fields.bill_no` = PA/27-28/267; `document.fields.bill_date` = 2027-03-01; `document.fields.total` = 5605; `document.confidence` = 0.9; `document.needs_review` = false |

Every step of every run in this case: `core_read_document.json`.

## core_checklist

The papers system asks which papers a client has sent for June and which are still missing.

Clock of the run: 2027-07-04T14:00:00+05:30

**Input**

```json
{
 "system": "FIN-3",
 "checklist_request": {
  "items": [
   {
    "key": "bank_statement",
    "label": "Bank statement"
   },
   {
    "key": "sales_invoices",
    "label": "Sales invoices"
   },
   {
    "key": "purchase_invoices",
    "label": "Purchase invoices"
   },
   {
    "key": "gstr_2b",
    "label": "GSTR-2B"
   }
  ],
  "received": [
   {
    "name": "June bank statement.pdf",
    "item_key": "bank_statement"
   },
   {
    "name": "June purchase invoices.pdf",
    "item_key": "purchase_invoices"
   },
   {
    "name": "June GSTR-2B.pdf",
    "item_key": "gstr_2b"
   }
  ]
 }
}
```

**Output**

```json
{
 "checklist": {
  "items": [
   {
    "key": "bank_statement",
    "label": "Bank statement",
    "status": "received"
   },
   {
    "key": "sales_invoices",
    "label": "Sales invoices",
    "status": "missing"
   },
   {
    "key": "purchase_invoices",
    "label": "Purchase invoices",
    "status": "received"
   },
   {
    "key": "gstr_2b",
    "label": "GSTR-2B",
    "status": "received"
   }
  ],
  "missing": [
   "Sales invoices"
  ],
  "received": [
   {
    "name": "June bank statement.pdf",
    "item_key": "bank_statement"
   },
   {
    "name": "June purchase invoices.pdf",
    "item_key": "purchase_invoices"
   },
   {
    "name": "June GSTR-2B.pdf",
    "item_key": "gstr_2b"
   }
  ],
  "unmatched": [],
  "complete": false
 }
}
```

**Stand-ins in this case**

- The list of papers and the three files that passed FIN-3's own check are from the demo plan of client C-DEMO-001.

**Step by step, CORE SUB 60 Checklist Status**

| Step | What changed in the data |
|---|---|
| 1. TICK OFF THE LIST | `checklist.items` = [{"key": "bank_statement", "label": "Bank statement", "status": "received"}, {"key": "sales_invoices", "label": "Sales invoices", "status": "missing"}, {"key...; `checklist.missing` = ["Sales invoices"]; `checklist.received` = [{"name": "June bank statement.pdf", "item_key": "bank_statement"}, {"name": "June purchase invoices.pdf", "item_key": "purchase_invoices"}, {"name": "June G...; `checklist.complete` = false |

Every step of every run in this case: `core_checklist.json`.

## sal2_offer

The owner of BrightSmile Dental asks for meeting times for Asha Shah, who wants a teeth cleaning.

Clock of the run: 2027-03-01T09:30:00+05:30

**Input**

```json
{
 "Name": "Asha Shah",
 "Email": "asha.34@example.com",
 "Phone": "",
 "Service": "Teeth cleaning",
 "submittedAt": "2027-03-01T09:30:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "offered",
 "lead_key": "L-asha.34@example.com",
 "offer_key": "O-n0orrls00f63",
 "slots": [
  {
   "start": "2027-03-01T07:00:00.000Z",
   "end": "2027-03-01T07:30:00.000Z"
  },
  {
   "start": "2027-03-01T07:30:00.000Z",
   "end": "2027-03-01T08:00:00.000Z"
  },
  {
   "start": "2027-03-01T08:00:00.000Z",
   "end": "2027-03-01T08:30:00.000Z"
  }
 ],
 "send_status": "dry_run",
 "text": "Hi Asha,\n\nThank you for your interest in Teeth cleaning. Please pick a time that suits you:\n\n- Mon 1 Mar, 12:30 pm: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a\n- Mon 1 Mar, 1:00 pm: https://n8n.example.com/webhook/sal2-pick?t=f9ed025601c567fbb5522e53a50ae8da\n- Mon 1 Mar, 1:30 pm: https://n8n.example.com/webhook/sal2-pick?t=e18aefd9ff8d085b8cf8d6ab84300fda\n\nEach link books that time for you straight away. These times are held for you for 48 hours.\n\nTeam BrightSmile Dental"
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-2 Approval needed
> To: asha.34@example.com (email)
> Why: approval rule
>
> Hi Asha,
>
> Thank you for your interest in Teeth cleaning. Please pick a time that suits you:
>
> - Mon 1 Mar, 12:30 pm: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a
> - Mon 1 Mar, 1:00 pm: https://n8n.example.com/webhook/sal2-pick?t=f9ed025601c567fbb5522e53a50ae8da
> - Mon 1 Mar, 1:30 pm: https://n8n.example.com/webhook/sal2-pick?t=e18aefd9ff8d085b8cf8d6ab84300fda
>
> Each link books that time for you straight away. These times are held for you for 48 hours.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL2 SUB 10 Offer Slots**

| Step | What changed in the data |
|---|---|
| 1. FIND FREE TIMES | `lead.name` = Asha Shah; `lead.email` = asha.34@example.com; `lead.service` = Teeth cleaning; `lead.lead_key` = L-asha.34@example.com; `record_id` = L-asha.34@example.com; `booking_request.action` = find_slots; `booking_request.duration_min` = 30; `booking_request.days_ahead` = 5; and 6 more |
| 2. NOTE THE TIMES, WRITE THE OFFER | `offer.offer_key` = O-n0orrls00f63; `offer.rows` = [{"record_key":"O-n0orrls00f63-0","start":"2027-03-01T07:00:00.000Z","end":"2027-03-01T07:30:00.000Z","token":"0fb86738b42c835484f3e32248c1e89a"},{"record_ke...; `offer.expires_at` = 2027-03-03T04:00:00.000Z; `draft_request.template_key` = sal2_offer; `draft_request.to_name` = Asha Shah; `draft_request.fields.service` = Teeth cleaning; `draft_request.fields.slot_lines` = "- Mon 1 Mar, 12:30 pm: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a\n- Mon 1 Mar, 1:00 pm: https://n8n.example.com/webhook/s...; `draft_request.fields.hold_hours` = 48; and 13 more |
| 3. GET A YES AND SEND IT | `approval.decision` = approved; `approval.final_text` = "Hi Asha,\n\nThank you for your interest in Teeth cleaning. Please pick a time that suits you:\n\n- Mon 1 Mar, 12:30 pm: https://n8n.example.com/webhook/sal2...; `approval.edited` = false; `approval.by` = approver; `approval.at` = 2027-03-01T04:00:01.500Z; `sent.status` = dry_run; `sent.reason` = dry run; `sent.channel` = email; and 9 more |

Every step of every run in this case: `sal2_offer.json`.

## sal2_pick

Ten minutes later Asha Shah clicks the first of the three offered times.

Clock of the run: 2027-03-01T09:40:00+05:30

**Input**

```json
{
 "headers": {
  "host": "n8n.example.com"
 },
 "params": {},
 "query": {
  "t": "0fb86738b42c835484f3e32248c1e89a"
 },
 "body": {}
}
```

**Output**

```json
{
 "status": "booked",
 "record_key": "O-n0orrls00f63-0",
 "start": "2027-03-01T07:00:00.000Z",
 "page": "Thank you. Your meeting is booked for Mon 1 Mar, 12:30 pm. A confirmation is on its way.",
 "new_offer": "",
 "send_status": "dry_run"
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-2 Approval needed
> To: asha.34@example.com (email)
> Why: approval rule
>
> Hi Asha,
>
> Your Teeth cleaning meeting is booked for Mon 1 Mar, 12:30 pm (Asia/Kolkata).
> Place: BrightSmile Dental, FC Road, Pune
>
> If you need to change it, just reply to this message.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-2 Meeting booked
> Asha Shah (asha.34@example.com): Teeth cleaning, 2027-03-01T07:00:00.000Z

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL2 SUB 11 Book Slot**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE LINK | `click_token` = 0fb86738b42c835484f3e32248c1e89a; `record_id` = 0fb86738; `store_request.action` = find; `store_request.table` = bookings; `store_request.where` = [{"field": "token", "value": "0fb86738b42c835484f3e32248c1e89a"}]; `store_result.rows` = [{"id":1,"record_key":"O-n0orrls00f63-0","person_key":"L-asha.34@example.com","start":"2027-03-01T07:00:00.000Z","end":"2027-03-01T07:30:00.000Z","title":"Te...; `store_result.count` = 1; `store_result.action` = find; and 23 more |
| 2. BOOK THE TIME | `store_request.action` = update; `store_request.data.record_key` = O-n0orrls00f63-1; `store_request.data.status` = expired; `store_request.data.updated_at` = 2027-03-01T04:10:00.000Z; `store_result.rows` = [{"id":2,"record_key":"O-n0orrls00f63-1","person_key":"L-asha.34@example.com","start":"2027-03-01T07:30:00.000Z","end":"2027-03-01T08:00:00.000Z","title":"Te...; `store_result.action` = update; `booking_request.duration_min` = 30; `booking_request.days_ahead` = 7; and 6 more |
| 3. CONFIRM IT AND TELL THE TEAM | `booking.record_key` = O-n0orrls00f63-0; `booking.start` = 2027-03-01T07:00:00.000Z; `booking.end` = 2027-03-01T07:30:00.000Z; `booking.status` = booked; `draft_request.template_key` = sal2_confirm; `draft_request.to_name` = Asha Shah; `draft_request.fields.service` = Teeth cleaning; `draft_request.fields.when` = Mon 1 Mar, 12:30 pm; and 35 more |

Every step of every run in this case: `sal2_pick.json`.

## sal3_run

The morning run of BrightSmile Dental on Wednesday 22 September 2027. Three quiet leads are in the list.

Clock of the run: 2027-09-22T10:40:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "today": "2027-09-22",
 "due": 2,
 "held": 0,
 "waiting": 1,
 "stopped": [],
 "skipped": {
  "not_open": 0,
  "no_email": 0
 },
 "sent": [
  {
   "lead_key": "P-DEMO-001",
   "name": "Lalit Iyer",
   "step": 1,
   "final": false,
   "template": "sal3_step1",
   "due_day": "2027-09-15",
   "topic": "Dental implant",
   "named_topic": true,
   "approval": "approved",
   "send_status": "dry_run",
   "outcome": "waiting"
  },
  {
   "lead_key": "P-DEMO-006",
   "name": "Priya Iyer",
   "step": 1,
   "final": false,
   "template": "sal3_step1",
   "due_day": "2027-09-22",
   "topic": "Braces or aligners",
   "named_topic": true,
   "approval": "approved",
   "send_status": "dry_run",
   "outcome": "waiting"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-3 Approval needed
> To: lalit.1@example.com (email)
> Why: approval rule
>
> Hi Lalit,
>
> Thank you again for your enquiry about Dental implant. In case it helps: the first visit is a short check-up where we explain your options and answer your questions.
>
> Would a weekday or a Saturday suit you better?
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-3 Approval needed
> To: priya.6@example.com (email)
> Why: approval rule
>
> Hi Priya,
>
> Thank you again for your enquiry about Braces or aligners. In case it helps: the first visit is a short check-up where we explain your options and answer your questions.
>
> Would a weekday or a Saturday suit you better?
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL3 SUB 10 Follow Up Leads**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE DAY | `today_local` = 2027-09-22; `store_request.action` = list; `store_request.table` = leads; `store_request.limit` = 100000 |
| 2. SEE WHO IS DUE | `skipped.not_open` = 0; `skipped.no_email` = 0; `due_leads` = [{"record_key":"P-DEMO-001","name":"Lalit Iyer","email":"lalit.1@example.com","_topic":"Dental implant","_named":true,"_anchor":"2027-09-13T08:50:00.000Z","_...; `summary.today` = 2027-09-22; `summary.due` = 2; `summary.held` = 0; `summary.waiting` = 1; `summary.skipped.not_open` = 0; and 1 more |
| 3. FOLLOW UP AND NOTE IT | `sent_list` = [{"lead_key":"P-DEMO-001","name":"Lalit Iyer","step":1,"final":false,"template":"sal3_step1","due_day":"2027-09-15","topic":"Dental implant","named_topic":tr...; `result.status` = done; `result.today` = 2027-09-22; `result.due` = 2; `result.held` = 0; `result.waiting` = 1; `result.skipped.not_open` = 0; `result.skipped.no_email` = 0; and 3 more |

Every step of every run in this case: `sal3_run.json`.

## sal4_quote

The owner of Brightside Creative makes a quote for Kiran Rao: six social media posts, customer in Gujarat.

Clock of the run: 2027-03-01T11:00:00+05:30

**Input**

```json
{
 "Name": "Kiran Rao",
 "Email": "s04@example.com",
 "Service": "Social media management",
 "Items": "Social media post x 6",
 "Discount %": "",
 "Rush": "no",
 "Travel km": "",
 "State": "Gujarat",
 "submittedAt": "2027-03-01T11:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "done",
 "quote": "Q-2703-0001-v1",
 "quote_no": "Q-2703-0001",
 "version": 1,
 "saved_status": "approved_not_sent",
 "totals": {
  "subtotal": "8997.00",
  "discount": "0.00",
  "fees": "0.00",
  "taxable": "8997.00",
  "tax": "1619.46",
  "cgst": "0.00",
  "sgst": "0.00",
  "igst": "1619.46",
  "grand": "10616.46",
  "total": "10616.00",
  "round_off": "-0.46",
  "margin_pct": 66.7
 },
 "flags": [],
 "approval_reason": "every quote",
 "approved_by": "approver",
 "token": "4032789a7931e6baca913d51ce8751c8",
 "lines": [
  {
   "key": "post",
   "qty": 6,
   "taxable": "8997.00",
   "tax": "1619.46"
  }
 ],
 "document": {
  "ok": true,
  "kind": "html",
  "missing_fields": []
 }
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-4 Approval needed
> To: s04@example.com (email)
> Why: Quote Q-2703-0001-v1: Rs 10,616.00 (taxable 8,997.00, GST 1,619.46, discount 0.00), margin 66.7%, Decides: Anita
>
> Hi Kiran,
>
> Thank you for your time. Here is our quote Q-2703-0001 (version 1) for Social media management: Rs 10,616.00 including GST, valid until 2027-03-16.
>
> See the quote: https://n8n.example.com/webhook/sal4-quote?t=4032789a7931e6baca913d51ce8751c8
>
> To go ahead, accept it here: https://n8n.example.com/form/sal4-accept?token=4032789a7931e6baca913d51ce8751c8
>
> Team Brightside Creative
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo agency.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL4 SUB 10 Make Quote**

| Step | What changed in the data |
|---|---|
| 1. READ THE REQUEST | `req.name` = Kiran Rao; `req.email` = s04@example.com; `req.service` = Social media management; `req.items` = [{"item": "Social media post", "qty": 6}]; `req.discount_pct` = 0; `req.rush` = false; `req.travel_km` = 0; `req.customer_state` = Gujarat; and 8 more |
| 2. WORK OUT THE PRICE | `quote.ok` = true; `quote.lines` = [{"item": "Social media post", "key": "post", "unit": "post", "qty": 6, "rate": 149950, "amount": 899700, "tax_rate": 18, "cost": 300000, "note": "", "discou...; `quote.totals.subtotal` = 899700; `quote.totals.discount` = 0; `quote.totals.fees` = 0; `quote.totals.taxable` = 899700; `quote.totals.tax` = 161946; `quote.totals.cgst` = 0; and 33 more |
| 3. WRITE THE QUOTE | `quote.token` = 4032789a7931e6baca913d51ce8751c8; `quote.advance` = 530800; `document.ok` = true; `document.kind` = html; `document.file_name` = Q-2703-0001-v1.html; `document.path` = /home/node/.n8n-files/autoflow/SAL-4/Q-2703-0001-v1.html; `document.chars` = 1642; `token` = 4032789a7931e6baca913d51ce8751c8; and 29 more |
| 4. GET A YES AND SEND IT | `quote.approval_reason` = every quote; `draft.risk_flags` = ["Quote Q-2703-0001-v1: Rs 10,616.00 (taxable 8,997.00, GST 1,619.46, discount 0.00)", "margin 66.7%", "Decides: Anita"]; `draft.needs_approval` = true; `outbound.channel` = email; `outbound.to` = s04@example.com; `outbound.subject` = Quote Q-2703-0001 for Social media management; `outbound.text` = "Hi Kiran,\n\nThank you for your time. Here is our quote Q-2703-0001 (version 1) for Social media management: Rs 10,616.00 including GST, valid until 2027-03...; `approval.decision` = approved; and 34 more |

Every step of every run in this case: `sal4_quote.json`.

## sal4_view

The next morning Kiran Rao opens the quote from the link in the email.

Clock of the run: 2027-03-02T10:15:00+05:30

**Input**

```json
{
 "headers": {
  "host": "n8n.example.com"
 },
 "params": {},
 "query": {
  "t": "4032789a7931e6baca913d51ce8751c8"
 },
 "body": {}
}
```

**Output**

```json
{
 "status": "shown"
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo agency.
- A test run never really sends, so the saved quote was marked "sent" by hand before this case.

**Step by step, SAL4 SUB 12 Show Quote**

| Step | What changed in the data |
|---|---|
| 1. SHOW THE QUOTE | `store_request.action` = find; `store_request.table` = quotes; `store_request.where` = [{"field": "token", "value": "4032789a7931e6baca913d51ce8751c8"}]; `store_result.rows` = [{"id":14,"record_key":"Q-2703-0001-v1","quote_no":"Q-2703-0001","version":"1","lead_key":"P-DEMO-S04","lead_email":"s04@example.com","lead_name":"Kiran Rao"...; `store_result.count` = 1; `store_result.action` = find; `store_result.table` = quotes; `document_request.template_key` = sal4_quote; and 26 more |

Every step of every run in this case: `sal4_view.json`.

## sal4_accept

Five minutes later Kiran Rao accepts the quote.

Clock of the run: 2027-03-02T10:20:00+05:30

**Input**

```json
{
 "token": "4032789a7931e6baca913d51ce8751c8",
 "submittedAt": "2027-03-02T10:20:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "accepted",
 "quote": "Q-2703-0001-v1",
 "invoice": "INV-Q-2703-0001-v1",
 "onboarding": {
  "status": "not sent",
  "onboarding_key": "OB-P-DEMO-S04",
  "service": "Social media management",
  "send_status": "dry_run"
 }
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-4 Approval needed
> To: s04@example.com (email)
> Why: approval rule
>
> Hi Kiran,
>
> Welcome to Brightside Creative! We are glad to start your Social media management with you.
>
> What happens next:
> 1. Kickoff call in the first week
> 2. Content plan in week 2
> 3. First posts in week 3
>
> Who is who:
> - Account manager: Riya Sen
> - Content writer: Tara Gill
> - Designer: Kabir Das
>
> Please fill in this one form with everything we need (you can come back to it): https://n8n.example.com/form/ops2-intake-social?token=00fb86738b42c835484f3e32248c1e89
>
> Once it is complete we will send you times for the kickoff call.
>
> Team Brightside Creative
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-4 Quote Q-2703-0001-v1 accepted
> Kiran Rao (s04@example.com) accepted Social media management: Rs 10616.00. Invoice row INV-Q-2703-0001-v1 is ready to issue. Onboarding: not sent.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo agency.
- A test run never really sends, so the saved quote was marked "sent" by hand before this case.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL4 SUB 11 Accept Quote**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE QUOTE | `accept_token` = 4032789a7931e6baca913d51ce8751c8; `store_request.action` = find; `store_request.table` = quotes; `store_request.where` = [{"field": "token", "value": "4032789a7931e6baca913d51ce8751c8"}]; `q.id` = 14; `q.record_key` = Q-2703-0001-v1; `q.quote_no` = Q-2703-0001; `q.version` = 1; and 23 more |
| 2. RECORD THE YES, START THE WORK | `raw.name` = Kiran Rao; `raw.email` = s04@example.com; `raw.service` = Social media management; `raw.customer_key` = P-DEMO-S04; `raw.source` = SAL-4 quote Q-2703-0001-v1; `token` = 00fb86738b42c835484f3e32248c1e89; `customer.name` = Kiran Rao; `customer.email` = s04@example.com; and 38 more |

Every step of every run in this case: `sal4_accept.json`.

## sal5_import

The owner uploads a list of four clinics. One fits, one is in another city, one is already a customer and one said stop last year.

Clock of the run: 2027-03-01T09:30:00+05:30

**Input**

```json
{
 "List": {
  "filename": "clinics.csv",
  "mimetype": "text/csv"
 },
 "submittedAt": "2027-03-01T09:30:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "imported",
 "rows": 4,
 "counts": {
  "new": 1,
  "outside the filters": 1,
  "already a lead": 1,
  "opted out before": 1
 },
 "new_keys": [
  "omlotusdentala.example.com"
 ],
 "skipped": [
  {
   "row": 2,
   "key": "taralotusclinica.example.com",
   "why": "outside the filters: city \"nashik\""
  },
  {
   "row": 3,
   "key": "primeomskina.example.com",
   "why": "already a lead"
  },
  {
   "row": 4,
   "key": "visionhopedentala.example.com",
   "why": "opted out before"
  }
 ]
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo of Miraya AutoFlow.
- SAL5_SUB_10/Read the file: The four lines of the uploaded file are a stand-in, taken from the demo list.

**Step by step, SAL5 SUB 10 Import List**

| Step | What changed in the data |
|---|---|
| 1. READ THE LIST | `file_kind` = csv; `rows` = [{"row":1,"company":"Om Lotus Dental","website":"https://omlotusdentala.example.com","domain":"omlotusdentala.example.com","email":"meera@omlotusdentala.exam...; `store_request.action` = list; `store_request.table` = leads; `store_request.limit` = 100000 |
| 2. CHECK EACH COMPANY | `store_request.action` = insert; `store_request.table` = prospects; `store_request.data.record_key` = omlotusdentala.example.com; `store_request.data.company` = Om Lotus Dental; `store_request.data.website` = https://omlotusdentala.example.com; `store_request.data.email` = meera@omlotusdentala.example.com; `store_request.data.first_name` = Meera; `store_request.data.city` = pune; and 14 more |
| 3. SAVE THE LIST | `result.status` = imported; `result.rows` = 4; `result.counts.new` = 1; `result.counts.outside the filters` = 1; `result.counts.already a lead` = 1; `result.counts.opted out before` = 1; `result.new_keys` = ["omlotusdentala.example.com"]; `result.skipped` = [{"row": 2, "key": "taralotusclinica.example.com", "why": "outside the filters: city \"nashik\""}, {"row": 3, "key": "primeomskina.example.com", "why": "alre...; and 2 more |

Every step of every run in this case: `sal5_import.json`.

## sal5_day

The next morning the run writes the first note to Om Lotus Dental.

Clock of the run: 2027-03-02T10:05:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "day": {
  "date": "2027-03-02",
  "cap": 15,
  "sent_before": 0,
  "picked": [
   "omlotusdentala.example.com"
  ],
  "follow_ups": 0,
  "fresh": 1
 },
 "touches": [
  {
   "key": "omlotusdentala.example.com",
   "status": "sent",
   "follow_up": false,
   "fact": "Our Viman Nagar clinic won the city wellness award in 2025",
   "to": "meera@omlotusdentala.example.com",
   "text": "Hi Meera,\n\nI was reading your website and saw this: \"Our Viman Nagar clinic won the city wellness award in 2025.\"\n\nClinics that are growing often lose new-patient enquiries that arrive after hours or on busy mornings.\n\nWe set up a small enquiry desk that answers within a minute and books the visit, and your team approves every reply.\n\nWould a 15-minute call next week be useful?\n\nSatvik Jain, Miraya AutoFlow, Pune\n\nIf you would rather not hear from us, reply stop and we will not write again."
  }
 ],
 "sent": 1
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-5 Approval needed
> To: meera@omlotusdentala.example.com (email)
> Why: outbound email, Om Lotus Dental, dental clinic, pune, first note
>
> Hi Meera,
>
> I was reading your website and saw this: "Our Viman Nagar clinic won the city wellness award in 2025."
>
> Clinics that are growing often lose new-patient enquiries that arrive after hours or on busy mornings.
>
> We set up a small enquiry desk that answers within a minute and books the visit, and your team approves every reply.
>
> Would a 15-minute call next week be useful?
>
> Satvik Jain, Miraya AutoFlow, Pune
>
> If you would rather not hear from us, reply stop and we will not write again.
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo of Miraya AutoFlow.
- SAL5_SUB_12/Read the website: The website page is a stand-in, taken from the demo pages.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL5 SUB 11 Daily Outreach**

| Step | What changed in the data |
|---|---|
| 1. PICK TODAY'S COMPANIES | `day.date` = 2027-03-02; `day.cap` = 15; `day.sent_before` = 0; `day.picked` = ["omlotusdentala.example.com"]; `day.follow_ups` = 0; `day.fresh` = 1; `prospect.id` = 3; `prospect.record_key` = omlotusdentala.example.com; and 14 more |
| 2. WRITE TO EACH ONE | `is_follow_up` = false; `_fetch` = true; `fact` = Our Viman Nagar clinic won the city wellness award in 2025; `message` = "Hi Meera,\n\nI was reading your website and saw this: \"Our Viman Nagar clinic won the city wellness award in 2025.\"\n\nClinics that are growing often lose...; `has_message` = true; `sent.status` = dry_run; `sent.reason` = dry run; `sent.channel` = email; and 13 more |

Every step of every run in this case: `sal5_day.json`.

## sal5_stop

Two days later Meera at Om Lotus Dental answers: please stop.

Clock of the run: 2027-03-04T16:20:00+05:30

**Input**

```json
{
 "Email": "meera@omlotusdentala.example.com",
 "Reason": "replied stop",
 "submittedAt": "2027-03-04T16:20:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "opted out",
 "email": "meera@omlotusdentala.example.com",
 "domain": "omlotusdentala.example.com",
 "prospects": [
  "omlotusdentala.example.com"
 ]
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo of Miraya AutoFlow.

**Step by step, SAL5 SUB 13 Opt Out**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN THE STOP | `result.status` = opted out; `result.email` = meera@omlotusdentala.example.com; `result.domain` = omlotusdentala.example.com; `result.prospects` = ["omlotusdentala.example.com"] |

Every step of every run in this case: `sal5_stop.json`.

## sup1_order

A customer of Kaveri Home Store asks about one order, and gives its number.

Clock of the run: 2027-03-10T11:30:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "name": "Asha",
  "email": "buyer004@example.com",
  "text": "Any update on order #K1057?",
  "ticket_key": "T-DEMO-004",
  "owner": "Asha"
 }
}
```

**Output**

```json
{
 "action": "answer",
 "item": "K1057",
 "kind": "order",
 "why": "number given",
 "items": [
  "K1057",
  "K1090"
 ],
 "send_status": "dry_run",
 "facts": {
  "status": "out_for_delivery",
  "dates": [
   "2027-03-11"
  ],
  "link": "https://track.example.com/K1057"
 }
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-1 Approval needed
> To: buyer004@example.com (email)
> Why: approval rule
>
> Hi Asha,
>
> Your order K1057 is out for delivery today.
>
> Expected delivery: 11 Mar 2027.
>
> Track it here: https://track.example.com/K1057
>
> Team Kaveri Home Store
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo store.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP1 SUB 10 Answer Status**

| Step | What changed in the data |
|---|---|
| 1. READ THE QUESTION, OPEN THE LISTS | `q.name` = Asha; `q.email` = buyer004@example.com; `q.text` = Any update on order #K1057?; `q.ticket_key` = T-DEMO-004; `q.owner` = Asha; `record_id` = T-DEMO-004; `store_request.action` = list; `store_request.table` = tasks; and 5 more |
| 2. FIND THE RIGHT ONE | `items` = [{"kind": "order", "key": "K1057", "label": "order K1057 (placed 2 Mar 2027)", "open": true}, {"kind": "order", "key": "K1090", "label": "order K1090 (placed...; `pick.kind` = order; `pick.key` = K1057; `pick.label` = order K1057 (placed 2 Mar 2027); `pick.open` = true; `pick.row.id` = 5; `pick.row.record_key` = K1057; `pick.row.customer_email` = buyer004@example.com; and 22 more |
| 3. ANSWER, OR TELL THE OWNER | `draft_request.template_only` = true; `draft.subject` = Your order K1057; `draft.text` = Hi Asha, /  / Your order K1057 is out for delivery today. /  / Expected delivery: 11 Mar 2027. /  / Track it here: https://track.example.com/K1057 /  / Team Kaveri Home Store; `draft.needs_approval` = true; `draft.used_fallback` = false; `draft.source` = template_system; `draft.repaired` = false; `draft.purpose` = sup1_order; and 25 more |

Every step of every run in this case: `sup1_order.json`.

## sup2_urgent

Arjun writes on the support form that a charger from the shop caught fire.

Clock of the run: 2027-03-01T10:05:00+05:30

**Input**

```json
{
 "Name": "Arjun",
 "Email": "cust065@example.com",
 "Phone": "",
 "Message": "The charger you sold me caught fire last night. This is dangerous.",
 "submittedAt": "2027-03-01T10:05:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "ticket_key": "SUP2-n0ot0mj8-0f63",
 "record_key": "SUP2-n0ot0mj8-0f63",
 "joined": false,
 "topic": "complaint",
 "urgency": "high",
 "urgent_why": "urgent words",
 "owner": "Meera",
 "reply_by": "2027-03-01T06:35:00.000Z",
 "decided_by": "rules",
 "model_used": "",
 "key_customer": false,
 "ack_status": "dry_run",
 "ack_seconds": 2.5,
 "handoff": null
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-2 Approval needed
> To: cust065@example.com (email)
> Why: approval rule
>
> Hi Arjun,
>
> Thank you for writing to us. We have your message (ticket SUP2-n0ot0mj8-0f63) and Meera will reply by Mon 1 Mar, 12:05 pm.
>
> We have marked it urgent and told the team now.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] URGENT SUP-2 Urgent ticket for Meera
> SUP2-n0ot0mj8-0f63 (complaint, urgent words): Arjun: "The charger you sold me caught fire last night. This is dangerous."
> Reply by 2027-03-01T06:35:00.000Z.

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo business.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP2 SUB 10 Triage**

| Step | What changed in the data |
|---|---|
| 1. READ THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = tickets; `match_request.follow_up_days` = 7; `message.channel` = form; `message.received_at` = 2027-03-01T10:05:00+05:30; `message.sender.name` = Arjun; `message.sender.email` = cust065@example.com; `message.text` = The charger you sold me caught fire last night. This is dangerous.; and 8 more |
| 2. WORK OUT WHAT IT IS ABOUT | `triage.topic` = complaint; `triage.urgency` = high; `triage.urgent_why` = urgent words; `triage.angry` = false; `triage.key_customer` = false; `triage.decided_by` = rules; `store_request.action` = list; `store_request.table` = tickets; and 2 more |
| 3. GIVE IT TO ONE PERSON | `store_request.action` = update; `store_request.data.record_key` = SUP2-n0ot0mj8-0f63; `store_request.data.ticket_key` = SUP2-n0ot0mj8-0f63; `store_request.data.topic` = complaint; `store_request.data.intent` = complaint; `store_request.data.urgency` = high; `store_request.data.owner` = Meera; `store_request.data.reply_by` = 2027-03-01T06:35:00.000Z; and 20 more |
| 4. TELL THE CUSTOMER WE HAVE IT | `draft_request.template_only` = true; `ack_started` = 1803875701750; `draft.subject` = We have your message: ticket SUP2-n0ot0mj8-0f63; `draft.text` = Hi Arjun, /  / Thank you for writing to us. We have your message (ticket SUP2-n0ot0mj8-0f63) and Meera will reply by Mon 1 Mar, 12:05 pm. /  / We have marked it urge...; `draft.needs_approval` = false; `draft.used_fallback` = false; `draft.source` = template_system; `draft.repaired` = false; and 17 more |
| 5. ALERT THE OWNER, PASS IT ON | `ack_status` = dry_run; `ack_seconds` = 2.5; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-03-01T04:35:03.250Z; `result.ticket_key` = SUP2-n0ot0mj8-0f63; `result.record_key` = SUP2-n0ot0mj8-0f63; `result.joined` = false; and 13 more |

Every step of every run in this case: `sup2_urgent.json`.

## sup2_clock

Later that day the clock finds that nobody has answered Arjun yet.

Clock of the run: 2027-03-01T12:15:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "warn": [],
 "missed": [
  {
   "ticket_key": "SUP2-n0ot0mj8-0f63",
   "owner": "Meera",
   "reply_by": "2027-03-01T06:35:00.000Z"
  }
 ]
}
```

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] URGENT SUP-2 1 reply-by time(s) missed
> MISSED SUP2-n0ot0mj8-0f63 (Meera, was due 2027-03-01T06:35:00.000Z)

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo business.

**Step by step, SUP2 SUB 11 Watch the Clock**

| Step | What changed in the data |
|---|---|
| 1. CHECK WHO IS LATE | `store_request.action` = find; `store_request.table` = tickets; `store_request.where` = [{"field": "record_key", "value": "__none__"}]; `late.missed` = [{"ticket_key": "SUP2-n0ot0mj8-0f63", "owner": "Meera", "reply_by": "2027-03-01T06:35:00.000Z"}]; `alert.kind` = info; `alert.urgent` = true; `alert.title` = 1 reply-by time(s) missed; `alert.text` = MISSED SUP2-n0ot0mj8-0f63 (Meera, was due 2027-03-01T06:35:00.000Z); and 3 more |
| 2. TELL THE TEAM | `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-03-01T06:45:00.500Z; `result.status` = done; `result.missed` = [{"ticket_key": "SUP2-n0ot0mj8-0f63", "owner": "Meera", "reply_by": "2027-03-01T06:35:00.000Z"}]; `path` = clock:1; `record_id` = 2027-03-01T06:45:00.000Z |

Every step of every run in this case: `sup2_clock.json`.

## sup2_replied

Ten minutes later the owner answers and closes the ticket.

Clock of the run: 2027-03-01T12:25:00+05:30

**Input**

```json
{
 "Ticket": "SUP2-n0ot0mj8-0f63",
 "Close it": "Yes",
 "submittedAt": "2027-03-01T12:25:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "replied and closed",
 "ticket_key": "SUP2-n0ot0mj8-0f63"
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values. The rest is the built demo business.

**Step by step, SUP2 SUB 12 Mark Replied**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN THE ANSWER | `record_id` = SUP2-n0ot0mj8-0f63; `store_request.action` = update; `store_request.table` = tickets; `store_request.data.record_key` = SUP2-n0ot0mj8-0f63; `store_request.data.first_reply_at` = 2027-03-01T06:55:00.000Z; `store_request.data.updated_at` = 2027-03-01T06:55:00.000Z; `store_request.data.status` = closed; `result.status` = replied and closed; and 5 more |

Every step of every run in this case: `sup2_replied.json`.

## sup3_run

The day before the visit of Chitra Shah, the clock finds that the first reminder is due.

Clock of the run: 2027-03-07T11:00:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "due": 1,
 "quiet": false,
 "waiting": 0,
 "sent": [
  {
   "record_key": "B-DEMO-003",
   "stage": "r24",
   "start": "2027-03-08T05:30:00.000Z",
   "sent_at": "",
   "send_status": "dry_run",
   "approval": "approved"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-3 Approval needed
> To: chitra.3@example.com (email)
> Why: approval rule
>
> Hi Chitra,
>
> A reminder of your Dental implant visit tomorrow, Mon 8 Mar, 11:00 am, at BrightSmile Dental, FC Road, Pune.
> Please eat a light meal before you come and bring any X-rays you have.
>
> Please let us know:
> Confirm: https://n8n.example.com/webhook/sup3-answer?t=4032789a7931e6baca913d51ce8751c8&amp;a=confirm
> Change the time: https://n8n.example.com/webhook/sup3-answer?t=4032789a7931e6baca913d51ce8751c8&amp;a=change
> Cancel: https://n8n.example.com/webhook/sup3-answer?t=4032789a7931e6baca913d51ce8751c8&amp;a=cancel
>
> Or just reply to this message.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP3 SUB 10 Reminder Run**

| Step | What changed in the data |
|---|---|
| 1. FIND WHO NEEDS A REMINDER | `due_visits` = [{"record_key": "B-DEMO-003", "name": "Chitra Shah", "email": "chitra.3@example.com", "phone": "+91 9837080310", "service": "Dental implant", "start": "2027-...; `summary.due` = 1; `summary.quiet` = false; `summary.waiting` = 0 |
| 2. SEND EACH ONE | `result.status` = done; `result.due` = 1; `result.quiet` = false; `result.waiting` = 0; `result.sent` = [{"record_key": "B-DEMO-003", "stage": "r24", "start": "2027-03-08T05:30:00.000Z", "sent_at": "", "send_status": "dry_run", "approval": "approved"}]; `path` = reminders:1; `record_id` = 2027-03-07T05:30:00.000Z |

Every step of every run in this case: `sup3_run.json`.

## sup3_change

Some minutes later Chitra clicks the link to change the time.

Clock of the run: 2027-03-07T11:45:00+05:30

**Input**

```json
{
 "headers": {
  "host": "n8n.example.com"
 },
 "params": {},
 "query": {
  "t": "4032789a7931e6baca913d51ce8751c8",
  "a": "change"
 },
 "body": {}
}
```

**Output**

```json
{
 "status": "change_offered",
 "meaning": "change",
 "record_key": "B-DEMO-003",
 "start": "2027-03-08T05:30:00.000Z",
 "page": "We have sent you new times by email. Your visit on Mon 8 Mar, 11:00 am stays booked until you pick a new time.",
 "new_offer": "O-n0xh8bs00f63",
 "alerted": false
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-3 Approval needed
> To: chitra.3@example.com (email)
> Why: approval rule
>
> Hi Chitra,
>
> Thank you for your interest in Dental implant. Please pick a time that suits you:
>
> - Mon 8 Mar, 9:00 am: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a
> - Mon 8 Mar, 9:45 am: https://n8n.example.com/webhook/sal2-pick?t=f9ed025601c567fbb5522e53a50ae8da
> - Mon 8 Mar, 12:00 pm: https://n8n.example.com/webhook/sal2-pick?t=e18aefd9ff8d085b8cf8d6ab84300fda
>
> Each link books that time for you straight away. These times are held for you for 48 hours.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP3 SUB 11 Handle Answer**

| Step | What changed in the data |
|---|---|
| 1. READ THE ANSWER | `answer.token` = 4032789a7931e6baca913d51ce8751c8; `answer.action` = change; `store_request.action` = find; `store_request.table` = bookings; `store_request.where` = [{"field": "answer_token", "value": "4032789a7931e6baca913d51ce8751c8"}]; `visit.id` = 1; `visit.record_key` = B-DEMO-003; `visit.offer_key` = O-DEMO-003; and 19 more |
| 2. CHANGE THE DIARY | `store_request.action` = update; `store_request.data.record_key` = B-DEMO-003; `store_request.data.reschedule_count` = 1; `store_request.data.updated_at` = 2027-03-07T06:15:00.000Z; `answer_status` = change_offered; `offer_raw.name` = Chitra Shah; `offer_raw.email` = chitra.3@example.com; `offer_raw.phone` = +91 9837080310; and 18 more |

Every step of every run in this case: `sup3_change.json`.

## sup3_outcome

Chitra kept the old time after all, and came. The front desk marks it.

Clock of the run: 2027-03-08T12:00:00+05:30

**Input**

```json
{
 "Booking": "B-DEMO-003",
 "Outcome": "Attended",
 "submittedAt": "2027-03-08T12:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "saved",
 "record_key": "B-DEMO-003",
 "outcome": "attended"
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.

**Step by step, SUP3 SUB 12 Mark Outcome**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN WHO CAME | `outcome` = attended; `record_id` = B-DEMO-003; `store_request.action` = update; `store_request.table` = bookings; `store_request.data.record_key` = B-DEMO-003; `store_request.data.outcome` = attended; `store_request.data.outcome_at` = 2027-03-08T06:30:00.000Z; `store_request.data.updated_at` = 2027-03-08T06:30:00.000Z; and 8 more |

Every step of every run in this case: `sup3_outcome.json`.

## sup4_return

Priya asks for the money back for a lamp that arrived broken. There is no photo.

Clock of the run: 2027-03-20T13:57:00+05:30

**Input**

```json
{
 "Name": "Priya",
 "Email": "s40@example.com",
 "Order number": "",
 "What is wrong?": "Lamp from KH1039 arrived broken. I want a refund.",
 "submittedAt": "2027-03-20T13:57:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "return_key": "RET-20270320082700-s40",
 "next": "ask_proof",
 "recommendation": "ask_proof",
 "reason": "damaged: a photo is needed first",
 "reason_code": "damaged",
 "question": "",
 "order": "KH1039",
 "item": "Ceramic table lamp",
 "amount": 1899,
 "exception": "",
 "decision": "",
 "refund_requested": false,
 "upload_link": "https://n8n.example.com/form/sup4-photos?token=4032789a7931e6baca913d51ce8751c8",
 "token": "4032789a7931e6baca913d51ce8751c8",
 "send_status": "dry_run"
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-4 Approval needed
> To: s40@example.com (email)
> Why: photo request, Order KH1039, Ceramic table lamp, Rs 1899, Decides: Asha
>
> Hi Priya,
>
> Sorry about the problem with your Ceramic table lamp. Please add a clear photo of it here, so we can sort it out quickly:
> https://n8n.example.com/form/sup4-photos?token=4032789a7931e6baca913d51ce8751c8
>
> Team Kaveri Home Store
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo store.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP4 SUB 10 Check Return**

| Step | What changed in the data |
|---|---|
| 1. READ THE REQUEST | `req.name` = Priya; `req.email` = s40@example.com; `req.text` = Lamp from KH1039 arrived broken. I want a refund.; `req.has_photo` = false; `record_id` = s40@example.com; `store_request.action` = list; `store_request.table` = returns; `store_request.where` = [{"field": "customer_email", "value": "s40@example.com"}]; and 5 more |
| 2. CHECK IT AGAINST THE RULES | `policy.next` = ask_proof; `policy.reason` = damaged: a photo is needed first; `policy.reason_code` = damaged; `policy.order` = KH1039; `policy.item` = Ceramic table lamp; `policy.days` = 1; `policy.amount` = 1899; `return_row.record_key` = RET-20270320082700-s40; and 26 more |
| 3. ANSWER THE CUSTOMER | `draft_request.template_only` = true; `draft.subject` = A photo of your Ceramic table lamp, please; `draft.text` = Hi Priya, /  / Sorry about the problem with your Ceramic table lamp. Please add a clear photo of it here, so we can sort it out quickly: / https://n8n.example.com/...; `draft.risk_flags` = ["photo request", "Order KH1039, Ceramic table lamp, Rs 1899", "Decides: Asha"]; `draft.needs_approval` = true; `draft.used_fallback` = false; `draft.source` = template_system; `draft.repaired` = false; and 30 more |

Every step of every run in this case: `sup4_return.json`.

## sup4_photo

An hour later Priya adds a photo through the link, and the case is checked again.

Clock of the run: 2027-03-20T14:57:00+05:30

**Input**

```json
{
 "Photos": [
  {
   "filename": "lamp.jpg",
   "mimetype": "image/jpeg",
   "size": 182000
  }
 ],
 "token": "4032789a7931e6baca913d51ce8751c8",
 "submittedAt": "2027-03-20T14:57:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "return_key": "RET-20270320082700-s40",
 "next": "recommend",
 "recommendation": "return_refund",
 "reason": "damaged with a photo (day 1)",
 "reason_code": "damaged",
 "question": "",
 "order": "KH1039",
 "item": "Ceramic table lamp",
 "amount": 1899,
 "exception": "",
 "decision": "approved",
 "refund_requested": true,
 "upload_link": "",
 "token": "",
 "send_status": "dry_run"
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-4 Approval needed
> To: s40@example.com (email)
> Why: Recommendation: return refund (damaged with a photo (day 1)), Order KH1039, Ceramic table lamp, Rs 1899, Decides: Asha
>
> Hi Priya,
>
> We can take back your Ceramic table lamp from order KH1039. Our courier will collect it within 3 working days. Once it reaches us, we will refund Rs 1899 to your original payment method.
>
> Team Kaveri Home Store
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo store.
- The photo is an empty file with a name. Nobody looks inside the photo in this workflow.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP4 SUB 11 Photo Received**

| Step | What changed in the data |
|---|---|
| 1. FIND THE CASE | `upload_token` = 4032789a7931e6baca913d51ce8751c8; `store_request.action` = find; `store_request.table` = returns; `store_request.where` = [{"field": "token", "value": "4032789a7931e6baca913d51ce8751c8"}]; `case.id` = 2; `case.record_key` = RET-20270320082700-s40; `case.order_key` = KH1039; `case.customer_email` = s40@example.com; and 18 more |
| 2. SAVE THE PHOTO, CHECK AGAIN | `raw.name` = Priya; `raw.email` = s40@example.com; `raw.text` = Lamp from KH1039 arrived broken. I want a refund.; `raw.order` = KH1039; `raw.return_key` = RET-20270320082700-s40; `raw.has_photo` = true; `raw.photos` = [{"name": "lamp.jpg"}]; `req.name` = Priya; and 39 more |

Every step of every run in this case: `sup4_photo.json`.

## sup5_ask

The morning run finds that Rohan came to a visit, and asks how it went.

Clock of the run: 2027-03-08T11:25:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "items": 1,
 "to_ask": 1,
 "skipped": {
  "too_soon": 0,
  "asked_recently": 0,
  "already_asked": 0
 },
 "asked": [
  {
   "feedback_key": "FB-BO-031-1",
   "email": "client031@example.com",
   "item": "BO-031-1",
   "asked": false,
   "review_link_in_text": true,
   "send_status": "dry_run"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-5 Approval needed
> To: client031@example.com (email)
> Why: approval rule
>
> Hi Rohan,
>
> Thank you for visiting us. How did we do? One question, ten seconds: https://n8n.example.com/form/sup5-rating?token=4032789a7931e6baca913d51ce8751c8
>
> If you have a minute, you can also review us publicly here: https://review.example.com/brightsmile
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP5 SUB 10 Ask Run**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE DAY | `today_local` = 2027-03-08; `store_request.action` = list; `store_request.table` = bookings; `store_request.limit` = 100000 |
| 2. CHOOSE WHO TO ASK | `to_ask` = [{"kind": "booking", "item_key": "BO-031-1", "email": "client031@example.com", "name": "Rohan", "customer_key": "client031@example.com", "completed_at": "202...; `summary.items` = 1; `summary.to_ask` = 1; `summary.skipped.too_soon` = 0; `summary.skipped.asked_recently` = 0; `summary.skipped.already_asked` = 0 |
| 3. ASK EACH ONE | `result.status` = done; `result.items` = 1; `result.to_ask` = 1; `result.skipped.too_soon` = 0; `result.skipped.asked_recently` = 0; `result.skipped.already_asked` = 0; `result.asked` = [{"feedback_key": "FB-BO-031-1", "email": "client031@example.com", "item": "BO-031-1", "asked": false, "review_link_in_text": true, "send_status": "dry_run"}]; `path` = ask:1; and 1 more |

Every step of every run in this case: `sup5_ask.json`.

## sup5_rating

Rohan answers with a low score.

Clock of the run: 2027-03-08T18:10:00+05:30

**Input**

```json
{
 "How did we do? (1 to 5)": "2",
 "Anything to add?": "Waited 40 minutes and nobody updated me",
 "token": "4032789a7931e6baca913d51ce8751c8",
 "submittedAt": "2027-03-08T18:10:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "saved",
 "score": 2,
 "theme": "waiting time",
 "low": true,
 "ticket": "FBT-FB-BO-031-1"
}
```

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SUP-5 Low rating: 2/5
> Rohan (booking BO-031-1): "Waited 40 minutes and nobody updated me". Ticket FBT-FB-BO-031-1 for Meera; please call within a day.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.

**Step by step, SUP5 SUB 12 Save Rating**

| Step | What changed in the data |
|---|---|
| 1. READ THE SCORE | `rating.token` = 4032789a7931e6baca913d51ce8751c8; `rating.score` = 2; `rating.comment` = Waited 40 minutes and nobody updated me; `store_request.action` = find; `store_request.table` = feedback; `store_request.where` = [{"field": "token", "value": "4032789a7931e6baca913d51ce8751c8"}]; `fb.id` = 2; `fb.record_key` = FB-BO-031-1; and 33 more |
| 2. SAVE IT, TELL THE OWNER | `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-03-08T12:40:01.000Z; `result.status` = saved; `result.score` = 2; `result.theme` = waiting time; `result.low` = true; `result.ticket` = FBT-FB-BO-031-1; and 1 more |

Every step of every run in this case: `sup5_rating.json`.

## sup5_review

Pia Das writes a public review with two stars.

Clock of the run: 2027-03-09T10:00:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "review_id": "GR-03",
  "rating": 2,
  "reviewer": "Pia Das",
  "text": "Long wait"
 }
}
```

**Output**

```json
{
 "review_id": "GR-03",
 "approval": "approved",
 "reply_status": "approved_not_posted"
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SUP-5 Approval needed
> To: GR-03 (review)
> Why: approval rule
>
> Pia, we are sorry to hear this. We would like to make it right: please call or write to us at BrightSmile Dental so we can talk it through. - BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The rest is the built demo clinic.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SUP5 SUB 13 Reply to Review**

| Step | What changed in the data |
|---|---|
| 1. WRITE A REPLY | `review.review_id` = GR-03; `review.rating` = 2; `review.reviewer` = Pia; `review.text` = Long wait; `record_id` = GR-03; `draft_request.template_key` = sup5_review_sorry; `draft_request.to_name` = Pia; `draft_request.fields.reviewer` = Pia; and 13 more |
| 2. GET A YES AND POST IT | `result.review_id` = GR-03; `result.approval` = approved; `result.reply_status` = approved_not_posted |

Every step of every run in this case: `sup5_review.json`.

## fin1_chase

The morning run finds that the invoice of Sunita Kumar is three days late.

Clock of the run: 2027-09-30T10:50:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "today": "2027-09-30",
 "due": 1,
 "held": 0,
 "waiting": 0,
 "done": 0,
 "promised": 0,
 "stopped": [],
 "sent": [
  {
   "record_key": "INV-DEMO-013",
   "invoice_no": "BSD/27-28/113",
   "stage": 3,
   "label": "+3",
   "skipped": 0,
   "kind": "note",
   "balance": 11800,
   "amount_text": "₹11,800.00",
   "send_status": "dry_run",
   "approval": "approved",
   "outcome": "waiting"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] FIN-1 Approval needed
> To: accounts.13@example.com (email)
> Why: approval rule
>
> Hi Sunita,
>
> Invoice BSD/27-28/113 for ₹11,800.00 was due on 27 Sep 2027 and is now 3 days overdue.
>
> You can pay here: https://pay.example.com/i/113
>
> Invoice: https://files.example.com/inv/113.pdf
>
> If something about the invoice is not right, just reply and tell us.
>
> Team BrightSmile Dental
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The invoice says that the note for the due date went out. The rest is the built demo business.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, FIN1 SUB 10 Chase Run**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE DAY | `today_local` = 2027-09-30; `store_request.action` = list; `store_request.table` = invoices; `store_request.where` = [{"field": "status", "value": "open"}]; `store_request.limit` = 100000 |
| 2. CHOOSE WHO TO REMIND | `due_invoices` = [{"record_key":"INV-DEMO-013","invoice_no":"BSD/27-28/113","customer_key":"C-013","customer_name":"Sunita Kumar","customer_email":"accounts.13@example.com","...; `summary.today` = 2027-09-30; `summary.due` = 1; `summary.held` = 0; `summary.waiting` = 0; `summary.done` = 0; `summary.promised` = 0 |
| 3. REMIND EACH ONE | `sent_list` = [{"record_key": "INV-DEMO-013", "invoice_no": "BSD/27-28/113", "stage": 3, "label": "+3", "skipped": 0, "kind": "note", "balance": 11800, "amount_text": "₹11...; `result.status` = done; `result.today` = 2027-09-30; `result.due` = 1; `result.held` = 0; `result.waiting` = 0; `result.done` = 0; `result.promised` = 0; and 3 more |

Every step of every run in this case: `fin1_chase.json`.

## fin1_reply

That afternoon Sunita writes that the money will come on 10 October.

Clock of the run: 2027-09-30T16:20:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "from": "accounts.13@example.com",
  "text": "Will transfer the amount by 10 October"
 }
}
```

**Output**

```json
{
 "status": "promised",
 "meaning": "promise",
 "promise_date": "2027-10-10",
 "invoice_no": "BSD/27-28/113"
}
```

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] FIN-1 Promise to pay
> Sunita Kumar: invoice BSD/27-28/113 promised for 2027-10-10. The chase waits until then.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values. The invoice says that the note for the due date went out. The rest is the built demo business.

**Step by step, FIN1 SUB 12 Read Reply**

| Step | What changed in the data |
|---|---|
| 1. READ THE REPLY | `reply.from` = accounts.13@example.com; `reply.text` = Will transfer the amount by 10 October; `today_local` = 2027-09-30; `store_request.action` = list; `store_request.table` = invoices; `store_request.where` = [{"field": "customer_email", "value": "accounts.13@example.com"}]; `store_request.limit` = 100000; `invoice.id` = 1; and 19 more |
| 2. CHANGE THE INVOICE | `reply_status` = promised; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-09-30T10:50:00.750Z; `result.status` = promised; `result.meaning` = promise; `result.promise_date` = 2027-10-10; `result.invoice_no` = BSD/27-28/113; and 1 more |

Every step of every run in this case: `fin1_reply.json`.

## fin2_upload

Someone in the office uploads a big bill from Deccan Cotton Mills.

Clock of the run: 2027-03-15T15:30:00+05:30

**Input**

```json
{
 "Files": [
  {
   "filename": "bill_011.pdf",
   "mimetype": "application/pdf",
   "size": 88000
  }
 ],
 "submittedAt": "2027-03-15T15:30:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "done",
 "bills": [
  {
   "bill_key": "BILL-20270315100000-000",
   "file": "bill_011.pdf",
   "status": "approved",
   "supplier": "Deccan Cotton Mills",
   "bill_no": "INV-6349",
   "bill_date": "2027-03-15",
   "total": "63158",
   "account": "5010 Purchases - stock",
   "pay_by": "2027-03-30",
   "flags": [],
   "read_by": "rules",
   "approved_by": "approver"
  }
 ],
 "counts": {
  "draft": 0,
  "approved": 1,
  "needs_review": 0,
  "duplicate": 0,
  "not_a_bill": 0,
  "rejected": 0
 }
}
```

Message it would send by telegram to `demo-owner-chat`:

> FIN-2 Approval needed
> To: Kiran (approval)
> Why: above the approval limit
>
> Bill INV-6349 from Deccan Cotton Mills dated 2027-03-15: Rs 63158 (taxable 60150, GST 3007.5). Account 5010 Purchases - stock. Pay by 2027-03-30. Above the approval limit of Rs 50000.
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo shop.
- The PDF is an empty file with a name. Its words come from the demo data.
- FIN2_SUB_10/Get the words: The words of the PDF bill_011.pdf come from the demo data. No real PDF was opened.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, FIN2 SUB 10 Receive Bills**

| Step | What changed in the data |
|---|---|
| 1. SAVE THE FILES | `text` = "TAX INVOICE\nDeccan Cotton Mills\nPlot 14, MIDC Bhosari, Pune\nGSTIN/UIN: 27AABCD7721M1ZF\nInvoice No.: INV-6349    Dated: 15-Mar-27\nBuyer: Kaveri Home Sto...; `numpages` = 1 |
| 2. SAVE EACH BILL | `system` = FIN-2; `channel` = form; `raw.Files` = [{"filename": "bill_011.pdf", "mimetype": "application/pdf", "size": 88000}]; `raw.submittedAt` = 2027-03-15T15:30:00+05:30; `raw.formMode` = production; `settings.system` = FIN-2; `settings.stop_switch_on` = false; `settings.test_run_on` = false; and 46 more |

Every step of every run in this case: `fin2_upload.json`.

## fin2_inbox

A bill from a supplier we do not know yet comes in by email.

Clock of the run: 2027-03-22T09:40:00+05:30

**Input**

```json
{
 "subject": "Bill for transport",
 "from": "accounts@example.com",
 "textPlain": "Please find our bill attached.",
 "date": "2027-03-22T09:38:00+05:30"
}
```

**Output**

```json
{
 "status": "done",
 "bills": [
  {
   "bill_key": "BILL-20270322041000-000",
   "file": "bill_020.pdf",
   "status": "needs_review",
   "supplier": "Metro Movers Transport",
   "bill_no": "20306",
   "bill_date": "2027-03-22",
   "total": "3859",
   "account": "6140 Freight and courier",
   "pay_by": "2027-04-21",
   "flags": [
    "new supplier: a person confirms the account"
   ],
   "read_by": "rules",
   "approved_by": ""
  }
 ],
 "counts": {
  "draft": 0,
  "approved": 0,
  "needs_review": 1,
  "duplicate": 0,
  "not_a_bill": 0,
  "rejected": 0
 }
}
```

Message it would send by telegram to `demo-team-chat`:

> FIN-2 Bill to check: Metro Movers Transport 20306
> needs review: new supplier: a person confirms the account
> File: /home/node/.n8n-files/autoflow/FIN-2/2027-03/bill_020.pdf
> Total: 3859  Account: 6140 Freight and courier  Pay by: 2027-04-21

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo shop.
- The PDF is an empty file with a name. Its words come from the demo data.
- FIN2_SUB_10/Get the words: The words of the PDF bill_020.pdf come from the demo data. No real PDF was opened.

**Step by step, FIN2 SUB 10 Receive Bills**

| Step | What changed in the data |
|---|---|
| 1. SAVE THE FILES | `text` = "Metro Movers Transport\nGSTIN 06AAMFM7789L1ZB\nINVOICE\nInvoice # 20306\nInvoice Date: 22/03/2027\nDue Date: 22/04/2027\nBill To: Kaveri Home Store (GSTIN 2...; `numpages` = 1 |
| 2. SAVE EACH BILL | `system` = FIN-2; `channel` = email; `raw.subject` = Bill for transport; `raw.from` = accounts@example.com; `raw.textPlain` = Please find our bill attached.; `raw.date` = 2027-03-22T09:38:00+05:30; `settings.system` = FIN-2; `settings.stop_switch_on` = false; and 45 more |

Every step of every run in this case: `fin2_inbox.json`.

## fin2_export

On Monday the list for the books is made. The bill of the new supplier stays out, because a person must look at it first.

Clock of the run: 2027-03-22T11:20:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "rows": 1,
 "file": "/home/node/.n8n-files/autoflow/FIN-2/exports/bills-2027-03-22.csv",
 "csv": "Date,Supplier,GSTIN,Bill No,Ledger,Taxable,CGST,SGST,IGST,TDS,Total,Pay By\n15-03-2027,Deccan Cotton Mills,27AABCD7721M1ZF,INV-6349,5010 Purchases - stock,60150,1503.75,1503.75,0,0,63158,30-03-2027\n"
}
```

Message it would send by telegram to `demo-team-chat`:

> FIN-2 1 bills ready to import
> File: /home/node/.n8n-files/autoflow/FIN-2/exports/bills-2027-03-22.csv

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo shop.
- The PDF is an empty file with a name. Its words come from the demo data.

**Step by step, FIN2 SUB 12 Export for the Books**

| Step | What changed in the data |
|---|---|
| 1. MAKE THE LIST | `store_request.action` = list; `store_request.table` = bills; `store_request.limit` = 100000; `export.file_name` = bills-2027-03-22.csv; `export.rows` = 1; `export.keys` = ["BILL-20270315100000-000"]; `export.csv` = Date,Supplier,GSTIN,Bill No,Ledger,Taxable,CGST,SGST,IGST,TDS,Total,Pay By / 15-03-2027,Deccan Cotton Mills,27AABCD7721M1ZF,INV-6349,5010 Purchases - stock,601...; `export.path` = /home/node/.n8n-files/autoflow/FIN-2/exports/bills-2027-03-22.csv; and 1 more |
| 2. SAVE IT, TELL THE OWNER | `result.status` = done; `result.rows` = 1; `result.file` = /home/node/.n8n-files/autoflow/FIN-2/exports/bills-2027-03-22.csv; `result.csv` = Date,Supplier,GSTIN,Bill No,Ledger,Taxable,CGST,SGST,IGST,TDS,Total,Pay By / 15-03-2027,Deccan Cotton Mills,27AABCD7721M1ZF,INV-6349,5010 Purchases - stock,601...; `path` = export:1; `record_id` = bills-2027-03-22.csv; `alerted.channel` = telegram; `alerted.skipped` = false; and 1 more |

Every step of every run in this case: `fin2_export.json`.

## fin3_request

On the first of July, Khan Logistics is asked for the papers of June.

Clock of the run: 2027-07-01T10:55:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "period": "2027-06",
 "clients": 1,
 "already": 0,
 "new_requests": 1,
 "requests": [
  {
   "request_key": "R-C-DEMO-005-2027-06",
   "client_key": "C-DEMO-005",
   "period": "2027-06",
   "items": [
    "bank_statement",
    "sales_invoices",
    "purchase_invoices",
    "gstr_2b"
   ],
   "link_ok": true,
   "send_status": "sent"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> FIN-3 Approval needed
> To: office.5@example.com (email)
> Why: approval rule
>
> Hi Khan,
>
> For June 2027, please upload these documents:
>
> - Bank statement for June 2027 (for example: the PDF your bank emails you, or a download from net banking)
> - Sales invoices for June 2027 (for example: every tax invoice you issued this month)
> - Purchase invoices for June 2027 (for example: tax invoices from your suppliers)
> - GSTR-2B for June 2027 (for example: download it from the GST portal: Returns, GSTR-2B)
>
> Upload them here, all at once or one by one: https://n8n.example.com/form/fin3-upload?token=4032789a7931e6baca913d51ce8751c8
>
> We need them by 7 Jul 2027. Thank you!
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `office.5@example.com`:

> Hi Khan,
>
> For June 2027, please upload these documents:
>
> - Bank statement for June 2027 (for example: the PDF your bank emails you, or a download from net banking)
> - Sales invoices for June 2027 (for example: every tax invoice you issued this month)
> - Purchase invoices for June 2027 (for example: tax invoices from your suppliers)
> - GSTR-2B for June 2027 (for example: download it from the GST portal: Returns, GSTR-2B)
>
> Upload them here, all at once or one by one: https://n8n.example.com/form/fin3-upload?token=4032789a7931e6baca913d51ce8751c8
>
> We need them by 7 Jul 2027. Thank you!
>
> Team Mehta and Co

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, FIN3 SUB 10 Make Requests**

| Step | What changed in the data |
|---|---|
| 1. FIND WHO TO ASK | `period` = 2027-06; `period_type` = monthly; `record_id` = 2027-06; `todo` = [{"record_key": "C-DEMO-005", "name": "Khan Logistics", "email": "office.5@example.com", "client_type": "gst", "period_type": "monthly", "_period": "2027-06"}]; `summary.period` = 2027-06; `summary.clients` = 1; `summary.already` = 0; `summary.new_requests` = 1 |
| 2. ASK EACH ONE | `result.status` = done; `result.period` = 2027-06; `result.clients` = 1; `result.already` = 0; `result.new_requests` = 1; `result.requests` = [{"request_key": "R-C-DEMO-005-2027-06", "client_key": "C-DEMO-005", "period": "2027-06", "items": ["bank_statement", "sales_invoices", "purchase_invoices", ...; `path` = requests:1 |

Every step of every run in this case: `fin3_request.json`.

## fin3_upload

Two days later Khan Logistics uploads four files. The bank statement is for May, not for June.

Clock of the run: 2027-07-03T14:00:00+05:30

**Input**

```json
{
 "Files": [
  {
   "filename": "bank statement.pdf",
   "mimetype": "application/pdf",
   "size": 52000
  },
  {
   "filename": "June sales invoices.pdf",
   "mimetype": "application/pdf",
   "size": 52000
  },
  {
   "filename": "June purchase invoices.pdf",
   "mimetype": "application/pdf",
   "size": 52000
  },
  {
   "filename": "June GSTR-2B.pdf",
   "mimetype": "application/pdf",
   "size": 52000
  }
 ],
 "token": "4032789a7931e6baca913d51ce8751c8",
 "submittedAt": "2027-07-03T14:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "open",
 "request_key": "R-C-DEMO-005-2027-06",
 "files": [
  {
   "name": "bank statement.pdf",
   "item": "bank_statement",
   "status": "flagged",
   "reason": "wrong period: its dates are in May 2027, not June 2027"
  },
  {
   "name": "June sales invoices.pdf",
   "item": "sales_invoices",
   "status": "received",
   "reason": ""
  },
  {
   "name": "June purchase invoices.pdf",
   "item": "purchase_invoices",
   "status": "received",
   "reason": ""
  },
  {
   "name": "June GSTR-2B.pdf",
   "item": "gstr_2b",
   "status": "received",
   "reason": ""
  }
 ],
 "items": [
  {
   "item": "bank_statement",
   "label": "Bank statement",
   "status": "flagged",
   "check_result": "wrong period: its dates are in May 2027, not June 2027"
  },
  {
   "item": "sales_invoices",
   "label": "Sales invoices",
   "status": "received",
   "check_result": "ok"
  },
  {
   "item": "purchase_invoices",
   "label": "Purchase invoices",
   "status": "received",
   "check_result": "ok"
  },
  {
   "item": "gstr_2b",
   "label": "GSTR-2B",
   "status": "received",
   "check_result": "ok"
  }
 ],
 "receipt_status": "sent"
}
```

Message it would send by telegram to `demo-owner-chat`:

> FIN-3 Approval needed
> To: office.5@example.com (email)
> Why: approval rule
>
> Hi Khan,
>
> Thank you. We received: Sales invoices, Purchase invoices, GSTR-2B.
>
> There is a problem with:
> - bank statement.pdf: wrong period: its dates are in May 2027, not June 2027
>
> Still needed:
> - Bank statement
>
> You can upload them with the same link.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `office.5@example.com`:

> Hi Khan,
>
> Thank you. We received: Sales invoices, Purchase invoices, GSTR-2B.
>
> There is a problem with:
> - bank statement.pdf: wrong period: its dates are in May 2027, not June 2027
>
> Still needed:
> - Bank statement
>
> You can upload them with the same link.
>
> Team Mehta and Co

Message it would send by telegram to `demo-team-chat`:

> FIN-3

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- Each PDF is an empty file with a name. Its words come from the demo data.
- FIN3_SUB_12/Get the words: The words of each PDF come from the demo data. No real PDF was opened.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, FIN3 SUB 12 Receive Upload**

| Step | What changed in the data |
|---|---|
| 1. OPEN THE FILES | `text` = HDFC Bank Statement of Account. Statement period 01/05/2027 to 31/05/2027. 03/05/2027 NEFT receipt 45,000.00. 12/05/2027 Rent paid 18,000.00. 21/05/2027 GST ...; `numpages` = 1 |
| 2. CHECK EACH PAPER | `system` = FIN-3; `channel` = form; `raw.Files` = [{"filename":"bank statement.pdf","mimetype":"application/pdf","size":52000},{"filename":"June sales invoices.pdf","mimetype":"application/pdf","size":52000}...; `raw.token` = 4032789a7931e6baca913d51ce8751c8; `raw.submittedAt` = 2027-07-03T14:00:00+05:30; `raw.formMode` = production; `settings.system` = FIN-3; `settings.stop_switch_on` = false; and 45 more |
| 3. TELL THE CLIENT | `draft_request.template_key` = fin3_receipt; `draft_request.to_name` = Khan Logistics; `draft_request.optional_fields` = ["problem_lines", "missing_lines"]; `draft_request.fields.period_label` = June 2027; `draft_request.fields.received_list` = Sales invoices, Purchase invoices, GSTR-2B; `draft_request.fields.problem_lines` =  /  / There is a problem with: / - bank statement.pdf: wrong period: its dates are in May 2027, not June 2027; `draft_request.fields.missing_lines` =  /  / Still needed: / - Bank statement /  / You can upload them with the same link.; `draft_request.template_only` = true; and 32 more |

Every step of every run in this case: `fin3_upload.json`.

## fin3_chase

On 5 July the right bank statement is still missing, and the last day is close.

Clock of the run: 2027-07-05T11:05:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "today": "2027-07-05",
 "due": 1,
 "waiting": 0,
 "escalated": [
  "R-C-DEMO-005-2027-06"
 ],
 "sent": [
  {
   "request_key": "R-C-DEMO-005-2027-06",
   "reminder": 1,
   "missing": [
    "bank_statement"
   ],
   "send_status": "sent",
   "outcome": "sent"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> FIN-3 Approval needed
> To: office.5@example.com (email)
> Why: approval rule
>
> Hi Khan,
>
> A reminder for June 2027. We still need:
>
> - Bank statement (the file we got: wrong period: its dates are in May 2027, not June 2027)
>
> Upload here: https://n8n.example.com/form/fin3-upload?token=4032789a7931e6baca913d51ce8751c8
> We need them by 7 Jul 2027.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `office.5@example.com`:

> Hi Khan,
>
> A reminder for June 2027. We still need:
>
> - Bank statement (the file we got: wrong period: its dates are in May 2027, not June 2027)
>
> Upload here: https://n8n.example.com/form/fin3-upload?token=4032789a7931e6baca913d51ce8751c8
> We need them by 7 Jul 2027.
>
> Team Mehta and Co

Message it would send by telegram to `demo-team-chat`:

> URGENT FIN-3 Documents still missing near the deadline
> Khan Logistics (2027-06, due 2027-07-07): Bank statement

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, FIN3 SUB 13 Chase Missing**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE DAY | `today_local` = 2027-07-05; `store_request.action` = list; `store_request.table` = requests; `store_request.where` = [{"field": "status", "value": "open"}]; `store_request.limit` = 100000 |
| 2. FIND WHO IS LATE | `escalate` = [{"record_key": "R-C-DEMO-005-2027-06", "client": "Khan Logistics", "period": "2027-06", "due": "2027-07-07", "missing": ["Bank statement"]}]; `due_requests` = [{"record_key":"R-C-DEMO-005-2027-06","client_key":"C-DEMO-005","client_name":"Khan Logistics","client_email":"office.5@example.com","period":"2027-06","due_...; `summary.today` = 2027-07-05; `summary.due` = 1; `summary.waiting` = 0; `summary.escalated` = ["R-C-DEMO-005-2027-06"] |
| 3. REMIND EACH ONE | `sent_list` = [{"request_key": "R-C-DEMO-005-2027-06", "reminder": 1, "missing": ["bank_statement"], "send_status": "sent", "outcome": "sent"}]; `result.status` = done; `result.today` = 2027-07-05; `result.due` = 1; `result.waiting` = 0; `result.escalated` = ["R-C-DEMO-005-2027-06"]; `result.sent` = [{"request_key": "R-C-DEMO-005-2027-06", "reminder": 1, "missing": ["bank_statement"], "send_status": "sent", "outcome": "sent"}]; `path` = chase:done; and 1 more |

Every step of every run in this case: `fin3_chase.json`.

## fin4_statement

Someone uploads a statement. Two payments are clear, one fits two invoices, and one is not from a customer.

Clock of the run: 2027-03-04T10:00:00+05:30

**Input**

```json
{
 "Statement": [
  {
   "filename": "march-statement.csv",
   "mimetype": "text/csv",
   "size": 2100
  }
 ],
 "submittedAt": "2027-03-04T10:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "done",
 "lines": 4,
 "repeat_lines": 0,
 "summary": {
  "sure": 2,
  "maybe": 1,
  "unmatched": 1,
  "right_unused": 3
 },
 "invoices_updated": 2,
 "matches": [
  {
   "line": "PAY-bs72t7",
   "status": "sure",
   "invoices": [
    "I2814"
   ],
   "score": 100,
   "reason": "invoice number in the narration; amount equals the balance of MC/27-28/2814",
   "parts": [
    {
     "key": "I2814",
     "cash": 6490,
     "kind": "exact",
     "tds": 0,
     "fee": 0
    }
   ]
  },
  {
   "line": "PAY-r3jw71",
   "status": "sure",
   "invoices": [
    "I2721"
   ],
   "score": 95,
   "reason": "invoice number in the narration; balance of MC/27-28/2721 less TDS at 2% (Rs 800)",
   "parts": [
    {
     "key": "I2721",
     "cash": 46400,
     "kind": "tds",
     "tds": 800,
     "fee": 0,
     "rate": 2
    }
   ]
  },
  {
   "line": "PAY-zdhey7",
   "status": "maybe",
   "invoices": [
    "I2904",
    "I2905"
   ],
   "score": 50,
   "reason": "payer name matches and 2 invoices fit the amount (INV-2904, INV-2905): which one?",
   "parts": []
  },
  {
   "line": "PAY-wgx8t2",
   "status": "unmatched",
   "invoices": [],
   "score": 0,
   "reason": "no invoice number, no known payer and no invoice with this amount",
   "parts": []
  }
 ],
 "person_list": {
  "maybe": [
   "PAY-zdhey7"
  ],
  "unmatched": [
   "PAY-wgx8t2"
  ]
 }
}
```

Message it would send by telegram to `demo-team-chat`:

> FIN-4 Bank lines to check: 1 to confirm, 1 not matched
> To confirm:
> - 2027-03-03 Rs 10856 "IMPS-749525211812-JYOTI ELECTRICALS" [PAY-zdhey7] -&gt; I2904, I2905: payer name matches and 2 invoices fit the amount (INV-2904, INV-2905): which one?
>
> Not matched:
> - 2027-03-02 Rs 1500 "CASH DEPOSIT BY SELF" [PAY-wgx8t2]: no invoice number, no known payer and no invoice with this amount
>
> Use the Person Decides form for each.

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.
- The file is empty. Its rows come from the demo statement. One row for money that went out was added by hand.
- FIN4_SUB_10/Read CSV: The rows of the bank file come from the demo statement.

**Step by step, FIN4 SUB 10 Match Statement**

| Step | What changed in the data |
|---|---|
| 1. READ THE STATEMENT | `file_kind` = csv; `lines` = [{"record_key":"PAY-bs72t7","date":"2027-03-01","amount":6490,"narration":"RTGS WADIA PLASTICS BILL NO MC/27-28/2814","ref":"482785708519","payer":"","source...; `store_request.action` = list; `store_request.table` = payments; `store_request.limit` = 100000 |
| 2. MATCH EACH PAYMENT | `repeat_lines` = 0; `_invoices` = [{"id":1,"record_key":"I2721","invoice_no":"MC/27-28/2721","customer_key":"C03","customer_name":"Deepak Motors","customer_email":"c03@example.com","customer_...; `matches` = [{"left_key":"PAY-bs72t7","amount":6490,"status":"sure","right_keys":["I2814"],"parts":[{"key":"I2814","cash":6490,"kind":"exact","tds":0,"fee":0}],"score":1...; `match_summary.sure` = 2; `match_summary.maybe` = 1; `match_summary.unmatched` = 1; `match_summary.right_unused` = 3 |
| 3. SAVE IT, LIST THE REST | `plan.lines` = 4; `plan.invoices_updated` = 2; `person_list.maybe` = ["PAY-zdhey7"]; `person_list.unmatched` = ["PAY-wgx8t2"]; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-03-04T04:30:02.000Z; `result.status` = done; and 12 more |

Every step of every run in this case: `fin4_statement.json`.

## fin4_decide

A person says which invoice the payment of Jyoti Electricals is for.

Clock of the run: 2027-03-04T12:10:00+05:30

**Input**

```json
{
 "Bank line": "PAY-zdhey7",
 "Invoice numbers (comma)": "INV-2904",
 "Not a customer payment": "",
 "Your name": "Meera",
 "submittedAt": "2027-03-04T12:10:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "confirmed",
 "line": "PAY-zdhey7",
 "invoices": [
  "INV-2904"
 ]
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.

**Step by step, FIN4 SUB 11 Person Decides**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN THE ANSWER | `decision.line` = PAY-zdhey7; `decision.invoices` = ["INV-2904"]; `decision.not_ours` = false; `decision.by` = Meera; `result.status` = confirmed; `result.line` = PAY-zdhey7; `result.invoices` = ["INV-2904"] |

Every step of every run in this case: `fin4_decide.json`.

## fin4_gateway

A customer pays an invoice with the pay link.

Clock of the run: 2027-03-05T18:00:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "event": "payment.captured",
  "payload": {
   "payment": {
    "entity": {
     "id": "pay_DEMO2806",
     "amount": 4720000,
     "currency": "INR",
     "email": "c19@example.com",
     "description": "Invoice payment",
     "notes": {
      "invoice_no": "INV-2806"
     },
     "created_at": 1804249800
    }
   }
  }
 }
}
```

**Output**

```json
{
 "status": "done",
 "lines": 1,
 "repeat_lines": 0,
 "summary": {
  "sure": 1,
  "maybe": 0,
  "unmatched": 0,
  "right_unused": 4
 },
 "invoices_updated": 1,
 "matches": [
  {
   "line": "PAY-bchnl8",
   "status": "sure",
   "invoices": [
    "I2806"
   ],
   "score": 100,
   "reason": "invoice number in the narration; amount equals the balance of INV-2806",
   "parts": [
    {
     "key": "I2806",
     "cash": 47200,
     "kind": "exact",
     "tds": 0,
     "fee": 0
    }
   ]
  }
 ],
 "person_list": {
  "maybe": [],
  "unmatched": []
 }
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo firm.

**Step by step, FIN4 SUB 10 Match Statement**

| Step | What changed in the data |
|---|---|
| 1. READ THE STATEMENT | `file_kind` = none; `lines` = [{"record_key": "PAY-bchnl8", "date": "2027-03-05", "amount": 47200, "narration": "RAZORPAY pay_DEMO2806 Invoice payment INV-2806", "ref": "pay_DEMO2806", "p...; `store_request.action` = list; `store_request.table` = payments; `store_request.limit` = 100000 |
| 2. MATCH EACH PAYMENT | `repeat_lines` = 0; `_invoices` = [{"id":1,"record_key":"I2721","invoice_no":"MC/27-28/2721","customer_key":"C03","customer_name":"Deepak Motors","customer_email":"c03@example.com","customer_...; `matches` = [{"left_key": "PAY-bchnl8", "amount": 47200, "status": "sure", "right_keys": ["I2806"], "parts": [{"key": "I2806", "cash": 47200, "kind": "exact", "tds": 0, ...; `match_summary.sure` = 1; `match_summary.maybe` = 0; `match_summary.unmatched` = 0; `match_summary.right_unused` = 4 |
| 3. SAVE IT, LIST THE REST | `plan.lines` = 1; `plan.invoices_updated` = 1; `alerted.channel` = telegram; `alerted.skipped` = true; `alerted.reason` = not needed; `alerted.at` = 2027-03-05T12:30:01.000Z; `result.status` = done; `result.lines` = 1; and 9 more |

Every step of every run in this case: `fin4_gateway.json`.

## fin5_calendar

On the first of September the dates of Sharma Textiles are worked out.

Clock of the run: 2027-09-01T10:35:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "window": {
  "from": "2027-09-01",
  "to": "2027-11-30"
 },
 "deadlines": [
  {
   "key": "E1|TDS deposit|Aug 2027",
   "due": "2027-09-07"
  },
  {
   "key": "E1|GSTR-1|Aug 2027",
   "due": "2027-09-11"
  },
  {
   "key": "E1|Advance tax (45%)|Tax year 2027-28",
   "due": "2027-09-15"
  },
  {
   "key": "E1|ESI payment|Aug 2027",
   "due": "2027-09-15"
  },
  {
   "key": "E1|PF (EPF) payment and return|Aug 2027",
   "due": "2027-09-15"
  },
  {
   "key": "E1|GSTR-3B|Aug 2027",
   "due": "2027-09-20"
  },
  {
   "key": "E1|Tax audit report|Tax year 2026-27",
   "due": "2027-09-30"
  },
  {
   "key": "E1|TDS deposit|Sep 2027",
   "due": "2027-10-07"
  },
  {
   "key": "E1|GSTR-1|Sep 2027",
   "due": "2027-10-11"
  },
  {
   "key": "E1|ESI payment|Sep 2027",
   "due": "2027-10-15"
  },
  {
   "key": "E1|PF (EPF) payment and return|Sep 2027",
   "due": "2027-10-15"
  },
  {
   "key": "E1|GSTR-3B|Sep 2027",
   "due": "2027-10-20"
  },
  {
   "key": "E1|AOC-4 (financial statements)|Tax year 2026-27",
   "due": "2027-10-25"
  },
  {
   "key": "E1|Income-tax return (audit)|Tax year 2026-27",
   "due": "2027-10-31"
  },
  {
   "key": "E1|TDS return|Q2 2027-28",
   "due": "2027-10-31"
  },
  {
   "key": "E1|TDS deposit|Oct 2027",
   "due": "2027-11-07"
  },
  {
   "key": "E1|GSTR-1|Oct 2027",
   "due": "2027-11-11"
  },
  {
   "key": "E1|ESI payment|Oct 2027",
   "due": "2027-11-15"
  },
  {
   "key": "E1|PF (EPF) payment and return|Oct 2027",
   "due": "2027-11-15"
  },
  {
   "key": "E1|GSTR-3B|Oct 2027",
   "due": "2027-11-20"
  },
  {
   "key": "E1|MGT-7 (annual return)|Tax year 2026-27",
   "due": "2027-11-24"
  }
 ],
 "new_rows": 21
}
```

Message it would send by telegram to `demo-team-chat`:

> FIN-5 Deadlines 2027-09-01 to 2027-11-30: please check
> 2027-09-07  Sharma Textiles Pvt Ltd: TDS deposit (Aug 2027) - Riya
> 2027-09-11  Sharma Textiles Pvt Ltd: GSTR-1 (Aug 2027) - Riya
> 2027-09-15  Sharma Textiles Pvt Ltd: Advance tax (45%) (Tax year 2027-28) - Riya
> 2027-09-15  Sharma Textiles Pvt Ltd: ESI payment (Aug 2027) - Riya
> 2027-09-15  Sharma Textiles Pvt Ltd: PF (EPF) payment and return (Aug 2027) - Riya
> 2027-09-20  Sharma Textiles Pvt Ltd: GSTR-3B (Aug 2027) - Riya
> 2027-09-30  Sharma Textiles Pvt Ltd: Tax audit report (Tax year 2026-27) - Riya
> 2027-10-07  Sharma Textiles Pvt Ltd: TDS deposit (Sep 2027) - Riya
> 2027-10-11  Sharma Textiles Pvt Ltd: GSTR-1 (Sep 2027) - Riya
> 2027-10-15  Sharma Textiles Pvt Ltd: ESI payment (Sep 2027) - Riya
> 2027-10-15  Sharma Textiles Pvt Ltd: PF (EPF) payment and return (Sep 2027) - Riya
> 2027-10-20  Sharma Textiles Pvt Ltd: GSTR-3B (Sep 2027) - Riya
> 2027-10-25  Sharma Textiles Pvt Ltd: AOC-4 (financial statements) (Tax year 2026-27) - Riya
> 2027-10-31  Sharma Textiles Pvt Ltd: Income-tax return (audit) (Tax year 2026-27) - Riya
> 2027-10-31  Sharma Textiles Pvt Ltd: TDS return (Q2 2027-28) - Riya
> 2027-11-07  Sharma Textiles Pvt Ltd: TDS deposit (Oct 2027) - Riya
> 2027-11-11  Sharma Textiles Pvt Ltd: GSTR-1 (Oct 2027) - Riya
> 2027-11-15  Sharma Textiles Pvt Ltd: ESI payment (Oct 2027) - Riya
> 2027-11-15  Sharma Textiles Pvt Ltd: PF (EPF) payment and return (Oct 2027) - Riya
> 2027-11-20  Sharma Textiles Pvt Ltd: GSTR-3B (Oct 2027) - Riya
> 2027-11-24  Sharma Textiles Pvt Ltd: MGT-7 (annual return) (Tax year 2026-27) - Riya
> A date moved by a notice: use the Done or Moved form.

**Stand-ins in this case**

- The two chat names and one demo business stand in the Config values, and the safe test switch is off, so the demo list is really changed.

**Step by step, FIN5 SUB 10 Make Calendar**

| Step | What changed in the data |
|---|---|
| 1. WORK OUT THE DATES | `window.from` = 2027-09-01; `window.to` = 2027-11-30; `store_request.action` = insert; `store_request.table` = deadlines; `store_request.data.record_key` = E1\|TDS deposit\|Aug 2027; `store_request.data.entity` = E1; `store_request.data.entity_name` = Sharma Textiles Pvt Ltd; `store_request.data.obligation` = TDS deposit; and 13 more |
| 2. TELL THE OWNER | `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-09-01T05:05:05.750Z; `result.status` = done; `result.window.from` = 2027-09-01; `result.window.to` = 2027-11-30; `result.deadlines` = [{"key":"E1\|TDS deposit\|Aug 2027","due":"2027-09-07"},{"key":"E1\|GSTR-1\|Aug 2027","due":"2027-09-11"},{"key":"E1\|Advance tax (45%)\|Tax year 2027-28","due":"2...; `result.new_rows` = 21; and 2 more |

Every step of every run in this case: `fin5_calendar.json`.

## fin5_reminder

Ten days later one date is over, and more dates are close.

Clock of the run: 2027-09-10T09:50:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "today": "2027-09-10",
 "reminders": [
  {
   "key": "E1|GSTR-1|Aug 2027",
   "step": 3,
   "due": "2027-09-11"
  },
  {
   "key": "E1|Advance tax (45%)|Tax year 2027-28",
   "step": 2,
   "due": "2027-09-15"
  },
  {
   "key": "E1|ESI payment|Aug 2027",
   "step": 2,
   "due": "2027-09-15"
  },
  {
   "key": "E1|PF (EPF) payment and return|Aug 2027",
   "step": 2,
   "due": "2027-09-15"
  },
  {
   "key": "E1|GSTR-3B|Aug 2027",
   "step": 1,
   "due": "2027-09-20"
  }
 ],
 "overdue": [
  {
   "key": "E1|TDS deposit|Aug 2027",
   "due": "2027-09-07"
  }
 ]
}
```

Message it would send by telegram to `demo-team-chat`:

> URGENT FIN-5 1 overdue, 5 coming up
> OVERDUE since 2027-09-07: Sharma Textiles Pvt Ltd - TDS deposit (Aug 2027) - Riya
> in 1 days (2027-09-11): Sharma Textiles Pvt Ltd - GSTR-1 (Aug 2027) - Riya
> in 5 days (2027-09-15): Sharma Textiles Pvt Ltd - Advance tax (45%) (Tax year 2027-28) - Riya
> in 5 days (2027-09-15): Sharma Textiles Pvt Ltd - ESI payment (Aug 2027) - Riya
> in 5 days (2027-09-15): Sharma Textiles Pvt Ltd - PF (EPF) payment and return (Aug 2027) - Riya
> in 10 days (2027-09-20): Sharma Textiles Pvt Ltd - GSTR-3B (Aug 2027) - Riya

**Stand-ins in this case**

- The two chat names and one demo business stand in the Config values, and the safe test switch is off, so the demo list is really changed.

**Step by step, FIN5 SUB 11 Reminder Run**

| Step | What changed in the data |
|---|---|
| 1. FIND WHAT IS CLOSE | `today_local` = 2027-09-10; `overdue` = [{"id":1,"record_key":"E1\|TDS deposit\|Aug 2027","entity":"E1","entity_name":"Sharma Textiles Pvt Ltd","obligation":"TDS deposit","period":"Aug 2027","due_dat...; `due_request.mode` = calendar_days; `due_request.items` = [{"id":2,"record_key":"E1\|GSTR-1\|Aug 2027","entity":"E1","entity_name":"Sharma Textiles Pvt Ltd","obligation":"GSTR-1","period":"Aug 2027","due_date":"2027-0...; `due_request.days` = [-10, -5, -2, 0]; `due_request.anchor_field` = due_date; `due_request.attempts_field` = reminders_sent; `due_request.last_field` = last_reminder_at; and 18 more |
| 2. TELL THE OWNER | `sent_now.reminders` = [{"key":"E1\|GSTR-1\|Aug 2027","step":3,"due":"2027-09-11"},{"key":"E1\|Advance tax (45%)\|Tax year 2027-28","step":2,"due":"2027-09-15"},{"key":"E1\|ESI payment\|...; `sent_now.overdue` = [{"key": "E1\|TDS deposit\|Aug 2027", "due": "2027-09-07"}]; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-09-10T04:20:02.000Z; `result.status` = done; `result.today` = 2027-09-10; `result.reminders` = [{"key":"E1\|GSTR-1\|Aug 2027","step":3,"due":"2027-09-11"},{"key":"E1\|Advance tax (45%)\|Tax year 2027-28","step":2,"due":"2027-09-15"},{"key":"E1\|ESI payment\|...; and 3 more |

Every step of every run in this case: `fin5_reminder.json`.

## fin5_done

The owner paid the late one, and enters the number from the government.

Clock of the run: 2027-09-10T13:15:00+05:30

**Input**

```json
{
 "Deadline": "E1|TDS deposit|Aug 2027",
 "Acknowledgement number": "DEMO-0907-114",
 "New date (YYYY-MM-DD)": "",
 "Notice": "",
 "submittedAt": "2027-09-10T13:15:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "done",
 "deadline": "E1|TDS deposit|Aug 2027"
}
```

**Stand-ins in this case**

- The two chat names and one demo business stand in the Config values, and the safe test switch is off, so the demo list is really changed.
- The number in the form is made up for this demo.

**Step by step, FIN5 SUB 12 Done or Moved**

| Step | What changed in the data |
|---|---|
| 1. TICK IT OR MOVE IT | `record_id` = E1\|TDS deposit\|Aug 2027; `store_request.action` = update; `store_request.table` = deadlines; `store_request.data.record_key` = E1\|TDS deposit\|Aug 2027; `store_request.data.status` = done; `store_request.data.ack_no` = DEMO-0907-114; `store_request.data.done_at` = 2027-09-10T07:45:00.000Z; `result.status` = done; and 5 more |

Every step of every run in this case: `fin5_done.json`.

## ops1_night

At night the sales list and the books are compared. One phone number is new, one name differs, and one person is missing in the books.

Clock of the run: 2027-03-02T01:40:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "maps": [
  {
   "status": "done",
   "map": "crm_to_books",
   "wrote": true,
   "changes": [
    {
     "side": "target",
     "record_key": "BK-019",
     "field": "phone",
     "old": "9781212658",
     "new": "9878509595",
     "why": "source to target"
    }
   ],
   "creates": [
    "BK-CRM-034"
   ],
   "conflicts": [
    {
     "source": "CRM-031",
     "target": "BK-031",
     "field": "name",
     "source_value": "Rekha Kulkarni",
     "target_value": "Rekha Kulkarni (HUF)",
     "why": "both changed; the map says person decides"
    }
   ],
   "duplicates": [],
   "missing_in_source": [],
   "deletes": 0
  }
 ]
}
```

Message it would send by telegram to `demo-team-chat`:

> OPS-1 Sync crm_to_books: 1 conflicts, 0 duplicates, 0 missing
> - conflict CRM-031 / BK-031: name is "Rekha Kulkarni" here and "Rekha Kulkarni (HUF)" there (both changed; the map says person decides)

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo shop.

**Step by step, OPS1 SUB 11 All Maps**

| Step | What changed in the data |
|---|---|
| 1. COMPARE EACH PAIR | `map_name` = crm_to_books; `map.name` = crm_to_books; `map.source` = crm; `map.target` = books; `map.keys` = ["email", "phone", "gstin"]; `map.create_missing` = true; `map.target_key_prefix` = BK-; `map.fields` = [{"field":"name","direction":"both","winner":"person"},{"field":"phone","direction":"source_to_target"},{"field":"email","direction":"source_to_target"},{"fi...; and 9 more |

Every step of every run in this case: `ops1_night.json`.

## ops1_changed

The next morning Asha Iyer gets a new phone number in the sales list.

Clock of the run: 2027-03-02T11:15:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "map": "crm_to_books",
  "record_keys": [
   "CRM-001"
  ]
 }
}
```

**Output**

```json
{
 "status": "done",
 "map": "crm_to_books",
 "wrote": true,
 "changes": [
  {
   "side": "target",
   "record_key": "BK-001",
   "field": "phone",
   "old": "9882373836",
   "new": "9820044556",
   "why": "source to target"
  }
 ],
 "creates": [],
 "conflicts": [],
 "duplicates": [],
 "missing_in_source": [],
 "deletes": 0
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo shop.
- The new phone number was put in the sales list by hand, between the two runs.

**Step by step, OPS1 SUB 10 Sync One Map**

| Step | What changed in the data |
|---|---|
| 1. PUT THE LISTS SIDE BY SIDE | `map.name` = crm_to_books; `map.source` = crm; `map.target` = books; `map.keys` = ["email", "phone", "gstin"]; `map.create_missing` = true; `map.target_key_prefix` = BK-; `map.fields` = [{"field":"name","direction":"both","winner":"person"},{"field":"phone","direction":"source_to_target"},{"field":"email","direction":"source_to_target"},{"fi...; `only_keys` = ["CRM-001"]; and 8 more |
| 2. COPY WHAT IS NEW | `wrote` = true; `alerted.channel` = telegram; `alerted.skipped` = true; `alerted.reason` = not needed; `alerted.at` = 2027-03-02T05:45:01.000Z; `result.status` = done; `result.map` = crm_to_books; `result.wrote` = true; and 4 more |

Every step of every run in this case: `ops1_changed.json`.

## ops2_start

The owner starts a new customer: Arjun Nair, for a new website.

Clock of the run: 2027-09-13T10:30:00+05:30

**Input**

```json
{
 "Name": "Arjun Nair",
 "Email": "demo004@example.com",
 "Service": "Website build",
 "Owner": "Riya Sen",
 "submittedAt": "2027-09-13T10:30:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "welcome_sent",
 "onboarding_key": "OB-CU-demo004@example.com",
 "service": "Website build",
 "send_status": "sent"
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-2 Approval needed
> To: demo004@example.com (email)
> Why: approval rule
>
> Hi Arjun,
>
> Welcome to Brightside Creative! We are glad to start your Website build with you.
>
> What happens next:
> 1. Kickoff call in the first week
> 2. Site map and design draft in week 2
> 3. Build in weeks 3 and 4
> 4. Launch in week 5
>
> Who is who:
> - Account manager: Riya Sen
> - Designer: Kabir Das
> - Developer: Arjun Rao
>
> Please fill in this one form with everything we need (you can come back to it): https://n8n.example.com/form/ops2-intake-website?token=00fb86738b42c835484f3e32248c1e89
>
> Once it is complete we will send you times for the kickoff call.
>
> Team Brightside Creative
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `demo004@example.com`:

> Hi Arjun,
>
> Welcome to Brightside Creative! We are glad to start your Website build with you.
>
> What happens next:
> 1. Kickoff call in the first week
> 2. Site map and design draft in week 2
> 3. Build in weeks 3 and 4
> 4. Launch in week 5
>
> Who is who:
> - Account manager: Riya Sen
> - Designer: Kabir Das
> - Developer: Arjun Rao
>
> Please fill in this one form with everything we need (you can come back to it): https://n8n.example.com/form/ops2-intake-website?token=00fb86738b42c835484f3e32248c1e89
>
> Once it is complete we will send you times for the kickoff call.
>
> Team Brightside Creative

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS2 SUB 10 Start Onboarding**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE CUSTOMER | `token` = 00fb86738b42c835484f3e32248c1e89; `customer.name` = Arjun Nair; `customer.email` = demo004@example.com; `customer.service` = Website build; `customer.owner` = Riya Sen; `customer.source` = form; `customer.customer_key` = CU-demo004@example.com; `record_id` = OB-CU-demo004@example.com; and 9 more |
| 2. OPEN A FILE FOR THEM | `store_request.action` = insert; `store_request.data.record_key` = OB-CU-demo004@example.com; `store_request.data.customer_key` = CU-demo004@example.com; `store_request.data.name` = Arjun Nair; `store_request.data.email` = demo004@example.com; `store_request.data.service` = Website build; `store_request.data.owner` = Riya Sen; `store_request.data.status` = welcome_sent; and 26 more |
| 3. SEND THE WELCOME LETTER | `draft_request.template_key` = ops2_welcome; `draft_request.to_name` = Arjun Nair; `draft_request.fields.service` = Website build; `draft_request.fields.next_steps` = 1. Kickoff call in the first week / 2. Site map and design draft in week 2 / 3. Build in weeks 3 and 4 / 4. Launch in week 5; `draft_request.fields.team_lines` = - Account manager: Riya Sen / - Designer: Kabir Das / - Developer: Arjun Rao; `draft_request.fields.intake_link` = https://n8n.example.com/form/ops2-intake-website?token=00fb86738b42c835484f3e32248c1e89; `draft_request.template_only` = true; `draft.subject` = Welcome to Brightside Creative: next steps for your Website build; and 26 more |

Every step of every run in this case: `ops2_start.json`.

## ops2_form_part

The next day Arjun Nair fills in a part of the form.

Clock of the run: 2027-09-14T15:00:00+05:30

**Input**

```json
{
 "What your business does": "We make handmade soaps and sell them online.",
 "Domain name": "soapworks.example.com",
 "Pages you want": "",
 "token": "00fb86738b42c835484f3e32248c1e89",
 "submittedAt": "2027-09-14T15:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "waiting_intake",
 "onboarding_key": "OB-CU-demo004@example.com",
 "missing": [
  "pages_wanted",
  "logo"
 ],
 "owner_missing": [
  "contract_signed",
  "advance_paid"
 ],
 "project": null,
 "saved": [
  "business_description",
  "domain_name"
 ]
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.

**Step by step, OPS2 SUB 11 Receive Intake**

| Step | What changed in the data |
|---|---|
| 1. PUT IT IN THEIR FILE | `intake_token` = 00fb86738b42c835484f3e32248c1e89; `store_request.action` = find; `store_request.table` = onboarding; `store_request.where` = [{"field": "token", "value": "00fb86738b42c835484f3e32248c1e89"}]; `onboarding.id` = 1; `onboarding.record_key` = OB-CU-demo004@example.com; `onboarding.customer_key` = CU-demo004@example.com; `onboarding.name` = Arjun Nair; and 20 more |
| 2. SEE IF WE CAN START | `open_project` = false; `became_ready` = false; `state.status` = waiting_intake; `state.missing` = [{"key": "pages_wanted", "label": "Pages you want"}, {"key": "logo", "label": "Logo"}]; `state.owner_missing` = [{"key": "contract_signed", "label": "Contract signed"}, {"key": "advance_paid", "label": "Advance paid"}]; `state.customer_done` = false; `state.ready` = false; `alerted.channel` = telegram; and 10 more |

Every step of every run in this case: `ops2_form_part.json`.

## ops2_remind

Two days after the welcome the first reminder is due.

Clock of the run: 2027-09-15T11:15:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "today": "2027-09-15",
 "due": 1,
 "waiting": 0,
 "all_used": [],
 "sent": [
  {
   "onboarding_key": "OB-CU-demo004@example.com",
   "reminder": 1,
   "missing": [
    "pages_wanted",
    "logo"
   ],
   "send_status": "sent",
   "outcome": "sent"
  }
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-2 Approval needed
> To: demo004@example.com (email)
> Why: approval rule
>
> Hi Arjun,
>
> To start your Website build, we still need:
>
> - Pages you want
> - Logo
>
> You can add them here: https://n8n.example.com/form/ops2-intake-website?token=00fb86738b42c835484f3e32248c1e89
>
> Team Brightside Creative
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `demo004@example.com`:

> Hi Arjun,
>
> To start your Website build, we still need:
>
> - Pages you want
> - Logo
>
> You can add them here: https://n8n.example.com/form/ops2-intake-website?token=00fb86738b42c835484f3e32248c1e89
>
> Team Brightside Creative

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS2 SUB 13 Remind Missing**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE DAY | `today_local` = 2027-09-15; `store_request.action` = list; `store_request.table` = onboarding; `store_request.where` = [{"field": "status", "value": "waiting_intake"}]; `store_request.limit` = 100000 |
| 2. FIND WHO TO REMIND | `due_list` = [{"record_key":"OB-CU-demo004@example.com","name":"Arjun Nair","email":"demo004@example.com","service":"Website build","intake_link":"https://n8n.example.com...; `summary.today` = 2027-09-15; `summary.due` = 1; `summary.waiting` = 0 |
| 3. REMIND EACH ONE | `result.status` = done; `result.today` = 2027-09-15; `result.due` = 1; `result.waiting` = 0; `result.sent` = [{"onboarding_key": "OB-CU-demo004@example.com", "reminder": 1, "missing": ["pages_wanted", "logo"], "send_status": "sent", "outcome": "sent"}]; `path` = remind:done; `record_id` = 2027-09-15; `alerted.channel` = telegram; and 3 more |

Every step of every run in this case: `ops2_remind.json`.

## ops2_form_rest

Arjun Nair sends the rest, with the logo. The project opens.

Clock of the run: 2027-09-16T15:00:00+05:30

**Input**

```json
{
 "What your business does": "",
 "Domain name": "",
 "Pages you want": "Home, Shop, About, Contact",
 "token": "00fb86738b42c835484f3e32248c1e89",
 "submittedAt": "2027-09-16T15:00:00+05:30",
 "formMode": "production",
 "Logo": [
  {
   "filename": "logo.png",
   "mimetype": "image/png",
   "size": 24000
  }
 ]
}
```

**Output**

```json
{
 "status": "project_open",
 "onboarding_key": "OB-CU-demo004@example.com",
 "missing": [],
 "owner_missing": [
  "contract_signed",
  "advance_paid"
 ],
 "project": {
  "project": "PR-CU-demo004@example.com",
  "tasks": 6,
  "kickoff": "offered"
 },
 "saved": [
  "pages_wanted",
  "logo"
 ]
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-2 Approval needed
> To: demo004@example.com (email)
> Why: approval rule
>
> Hi Arjun,
>
> Thank you, we have everything we need. Please pick a time for your kickoff call:
>
> - Fri 17 Sep, 3:15 pm: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a
> - Fri 17 Sep, 4:00 pm: https://n8n.example.com/webhook/sal2-pick?t=f9ed025601c567fbb5522e53a50ae8da
> - Fri 17 Sep, 4:45 pm: https://n8n.example.com/webhook/sal2-pick?t=e18aefd9ff8d085b8cf8d6ab84300fda
>
> Each link books that time straight away. These times are held for 48 hours.
>
> Team Brightside Creative
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `demo004@example.com`:

> Hi Arjun,
>
> Thank you, we have everything we need. Please pick a time for your kickoff call:
>
> - Fri 17 Sep, 3:15 pm: https://n8n.example.com/webhook/sal2-pick?t=0fb86738b42c835484f3e32248c1e89a
> - Fri 17 Sep, 4:00 pm: https://n8n.example.com/webhook/sal2-pick?t=f9ed025601c567fbb5522e53a50ae8da
> - Fri 17 Sep, 4:45 pm: https://n8n.example.com/webhook/sal2-pick?t=e18aefd9ff8d085b8cf8d6ab84300fda
>
> Each link books that time straight away. These times are held for 48 hours.
>
> Team Brightside Creative

Message it would send by telegram to `demo-team-chat`:

> OPS-2 Project opened
> Arjun Nair: Website build: 6 tasks created (Kickoff call - Riya Sen; Site map - Kabir Das; Design draft - Kabir Das; Build the site - Arjun Rao; Customer review - Riya Sen; Launch - Arjun Rao). Kickoff times: offered.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.
- The logo is an empty file with a name.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS2 SUB 11 Receive Intake**

| Step | What changed in the data |
|---|---|
| 1. PUT IT IN THEIR FILE | `intake_token` = 00fb86738b42c835484f3e32248c1e89; `store_request.action` = find; `store_request.table` = onboarding; `store_request.where` = [{"field": "token", "value": "00fb86738b42c835484f3e32248c1e89"}]; `onboarding.id` = 1; `onboarding.record_key` = OB-CU-demo004@example.com; `onboarding.customer_key` = CU-demo004@example.com; `onboarding.name` = Arjun Nair; and 22 more |
| 2. SEE IF WE CAN START | `open_project` = true; `became_ready` = false; `state.status` = project_open; `state.owner_missing` = [{"key": "contract_signed", "label": "Contract signed"}, {"key": "advance_paid", "label": "Advance paid"}]; `state.customer_done` = true; `state.ready` = false; `project_opened.project` = PR-CU-demo004@example.com; `project_opened.tasks` = 6; and 14 more |

Every step of every run in this case: `ops2_form_rest.json`.

## ops2_tick_contract

The owner ticks: contract signed.

Clock of the run: 2027-09-16T16:00:00+05:30

**Input**

```json
{
 "Customer": "CU-demo004@example.com",
 "Check": "Contract signed",
 "submittedAt": "2027-09-16T16:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "project_open",
 "onboarding_key": "OB-CU-demo004@example.com",
 "missing": [],
 "owner_missing": [
  "advance_paid"
 ],
 "project": null,
 "saved": []
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.

**Step by step, OPS2 SUB 12 Owner Check**

| Step | What changed in the data |
|---|---|
| 1. PUT THE TICK IN THEIR FILE | `tick` = contract_signed; `record_id` = OB-CU-demo004@example.com; `store_request.action` = find; `store_request.table` = onboarding; `store_request.where` = [{"field": "record_key", "value": "OB-CU-demo004@example.com"}]; `onboarding.id` = 1; `onboarding.record_key` = OB-CU-demo004@example.com; `onboarding.customer_key` = CU-demo004@example.com; and 19 more |
| 2. SEE IF WE CAN START | `open_project` = false; `became_ready` = false; `state.status` = project_open; `state.owner_missing` = [{"key": "advance_paid", "label": "Advance paid"}]; `state.customer_done` = true; `state.ready` = false; `alerted.channel` = telegram; `alerted.skipped` = true; and 6 more |

Every step of every run in this case: `ops2_tick_contract.json`.

## ops2_tick_paid

The next day the owner ticks: advance paid. Now the work can start.

Clock of the run: 2027-09-17T16:00:00+05:30

**Input**

```json
{
 "Customer": "CU-demo004@example.com",
 "Check": "Advance paid",
 "submittedAt": "2027-09-17T16:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "ready",
 "onboarding_key": "OB-CU-demo004@example.com",
 "missing": [],
 "owner_missing": [],
 "project": null,
 "saved": []
}
```

Message it would send by telegram to `demo-team-chat`:

> OPS-2 Ready to start
> Arjun Nair (Website build): every input and every owner check is in. Work can start.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo agency.
- No mail left the simulator: the mail step only notes what it would send.
- The forms come a few days sooner than in the demo data.

**Step by step, OPS2 SUB 12 Owner Check**

| Step | What changed in the data |
|---|---|
| 1. PUT THE TICK IN THEIR FILE | `tick` = advance_paid; `record_id` = OB-CU-demo004@example.com; `store_request.action` = find; `store_request.table` = onboarding; `store_request.where` = [{"field": "record_key", "value": "OB-CU-demo004@example.com"}]; `onboarding.id` = 1; `onboarding.record_key` = OB-CU-demo004@example.com; `onboarding.customer_key` = CU-demo004@example.com; and 19 more |
| 2. SEE IF WE CAN START | `open_project` = false; `became_ready` = true; `state.status` = ready; `state.customer_done` = true; `state.ready` = true; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-09-17T10:30:00.750Z; and 3 more |

Every step of every run in this case: `ops2_tick_paid.json`.

## ops3_order

A paid order for three curtains comes in. The shelf runs low, so more must be bought.

Clock of the run: 2027-03-01T12:20:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "order_no": "KH1007",
  "name": "Customer 7",
  "email": "khc7@example.com",
  "phone": "7097907047",
  "address": "22/4, MG Road, Camp, Pune 411001",
  "pin": "",
  "payment": "prepaid",
  "payment_status": "paid",
  "items": [
   {
    "sku": "CUR-B",
    "qty": 3,
    "price": 2199
   }
  ],
  "total": 6597
 }
}
```

**Output**

```json
{
 "status": "placed",
 "order": "KH1007",
 "checks": [
  "payment",
  "stock"
 ],
 "hold": [],
 "stock_after": [
  {
   "sku": "BED-D",
   "on_hand": 40,
   "reserved": 0
  },
  {
   "sku": "BED-K",
   "on_hand": 25,
   "reserved": 0
  },
  {
   "sku": "CUR-B",
   "on_hand": 16,
   "reserved": 3
  },
  {
   "sku": "LMP-C",
   "on_hand": 15,
   "reserved": 0
  }
 ],
 "purchase_orders": [
  {
   "po_no": "PO-2703-0001",
   "sku": "CUR-B",
   "qty": 27
  }
 ],
 "po_decision": "approved"
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-3 Approval needed
> To: Satvik (none)
> Why: purchase order, Decides: Satvik
>
> PO-2703-0001: 27 x Blackout curtain pair from Supplier CUR, Rs 29700.00. Blackout curtain pair: 13 left, reorder point 14 (1.0 a day x (10 lead + 4 safety days))
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed.
- The stock of curtains was set to 16 by hand, so that the shelf runs low. The rest is the built demo store.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS3 SUB 10 Check Order**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE ORDER | `order.order_no` = KH1007; `order.name` = Customer 7; `order.email` = khc7@example.com; `order.phone` = 7097907047; `order.address` = 22/4, MG Road, Camp, Pune 411001; `order.payment` = prepaid; `order.payment_status` = paid; `order.channel` = webhook; and 8 more |
| 2. ORDER MORE IF IT RUNS LOW | `document_request.template_key` = ops3_po; `document_request.file_name` = PO-2703-0001; `document_request.folder` = OPS-3; `document_request.fields.po_no` = PO-2703-0001; `document_request.fields.date` = 2027-03-01; `document_request.fields.supplier` = Supplier CUR; `document_request.fields.total` = 29700.00; `document_request.fields.reason` = Blackout curtain pair: 13 left, reorder point 14 (1.0 a day x (10 lead + 4 safety days)); and 17 more |
| 3. SAVE IT, TELL THE TEAM | `alerted.channel` = telegram; `alerted.skipped` = true; `alerted.reason` = not needed; `alerted.at` = 2027-03-01T06:50:02.000Z; `result.status` = placed; `result.order` = KH1007; `result.checks` = ["payment", "stock"]; `result.stock_after` = [{"sku": "BED-D", "on_hand": 40, "reserved": 0}, {"sku": "BED-K", "on_hand": 25, "reserved": 0}, {"sku": "CUR-B", "on_hand": 16, "reserved": 3}, {"sku": "LMP...; and 3 more |

Every step of every run in this case: `ops3_order.json`.

## ops3_shipped

The next day the curtains leave the store room.

Clock of the run: 2027-03-02T16:00:00+05:30

**Input**

```json
{
 "Order number": "KH1007",
 "Courier": "Demo Couriers",
 "Tracking link": "https://track.example.com/KH1007",
 "Expected delivery (YYYY-MM-DD)": "2027-03-05",
 "submittedAt": "2027-03-02T16:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "shipped",
 "why": "",
 "order": "KH1007"
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed.
- The stock of curtains was set to 16 by hand, so that the shelf runs low. The rest is the built demo store.

**Step by step, OPS3 SUB 11 Shipped**

| Step | What changed in the data |
|---|---|
| 1. MARK IT AS SENT | `ship.order_no` = KH1007; `ship.courier` = Demo Couriers; `ship.tracking_link` = https://track.example.com/KH1007; `ship.expected_at` = 2027-03-05; `result.status` = shipped; `result.order` = KH1007 |

Every step of every run in this case: `ops3_shipped.json`.

## ops3_held

A big order with payment at the door comes in. It goes on hold.

Clock of the run: 2027-03-02T17:10:00+05:30

**Input**

```json
{
 "headers": {
  "content-type": "application/json"
 },
 "params": {},
 "query": {},
 "body": {
  "order_no": "KH1013",
  "name": "Customer 13",
  "email": "khc13@example.com",
  "phone": "9842688076",
  "address": "Flat 12, Shanti Apartments, Kothrud, Pune 411038",
  "pin": "",
  "payment": "cod",
  "payment_status": "",
  "items": [
   {
    "sku": "BED-K",
    "qty": 3,
    "price": 1850
   }
  ],
  "total": 5550
 }
}
```

**Output**

```json
{
 "status": "on_hold",
 "order": "KH1013",
 "checks": [
  "cod",
  "stock"
 ],
 "hold": [
  "cash on delivery above Rs 5000"
 ],
 "stock_after": [
  {
   "sku": "BED-D",
   "on_hand": 40,
   "reserved": 0
  },
  {
   "sku": "BED-K",
   "on_hand": 25,
   "reserved": 0
  },
  {
   "sku": "CUR-B",
   "on_hand": 13,
   "reserved": 0
  },
  {
   "sku": "LMP-C",
   "on_hand": 15,
   "reserved": 0
  }
 ],
 "purchase_orders": [],
 "po_decision": ""
}
```

Message it would send by telegram to `demo-team-chat`:

> OPS-3 Order KH1013 on hold
> cash on delivery above Rs 5000
> Customer 13 9842688076 Flat 12, Shanti Apartments, Kothrud, Pune 411038
> Items: 3 x BED-K, Rs 5550. Use the Hold Decision form.

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed.
- The stock of curtains was set to 16 by hand, so that the shelf runs low. The rest is the built demo store.

**Step by step, OPS3 SUB 10 Check Order**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE ORDER | `order.order_no` = KH1013; `order.name` = Customer 13; `order.email` = khc13@example.com; `order.phone` = 9842688076; `order.address` = Flat 12, Shanti Apartments, Kothrud, Pune 411038; `order.payment` = cod; `order.channel` = webhook; `order.items` = [{"sku": "BED-K", "qty": 3, "price": 1850, "name": ""}]; and 7 more |
| 2. ORDER MORE IF IT RUNS LOW | nothing added |
| 3. SAVE IT, TELL THE TEAM | `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-03-02T11:40:00.750Z; `result.status` = on_hold; `result.order` = KH1013; `result.checks` = ["cod", "stock"]; `result.hold` = ["cash on delivery above Rs 5000"]; `result.stock_after` = [{"sku": "BED-D", "on_hand": 40, "reserved": 0}, {"sku": "BED-K", "on_hand": 25, "reserved": 0}, {"sku": "CUR-B", "on_hand": 13, "reserved": 0}, {"sku": "LMP...; and 1 more |

Every step of every run in this case: `ops3_held.json`.

## ops3_release

A person called the customer, and lets the big order go.

Clock of the run: 2027-03-02T18:00:00+05:30

**Input**

```json
{
 "Order number": "KH1013",
 "Decision": "release",
 "Your name": "Meera",
 "submittedAt": "2027-03-02T18:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "placed",
 "why": "",
 "order": "KH1013"
}
```

**Stand-ins in this case**

- The web address and the two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed.
- The stock of curtains was set to 16 by hand, so that the shelf runs low. The rest is the built demo store.

**Step by step, OPS3 SUB 12 Hold Decision**

| Step | What changed in the data |
|---|---|
| 1. APPLY THE DECISION | `decide.order_no` = KH1013; `decide.action` = release; `decide.by` = Meera; `result.status` = placed; `result.order` = KH1013 |

Every step of every run in this case: `ops3_release.json`.

## ops4_plan

On Sunday evening the plan for Monday is made. One job needs a skill that nobody has.

Clock of the run: 2027-03-14T18:10:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "planned",
 "date": "2027-03-15",
 "assigned": [
  {
   "job": "D1J15",
   "to": "T5",
   "name": "Esha",
   "start": "09:20",
   "end": "10:50",
   "travel": 20,
   "inside": true
  },
  {
   "job": "D1J03",
   "to": "T3",
   "name": "Chitra",
   "start": "11:00",
   "end": "11:45",
   "travel": 20,
   "inside": true
  },
  {
   "job": "D1J02",
   "to": "T1",
   "name": "Amit",
   "start": "13:00",
   "end": "14:00",
   "travel": 20,
   "inside": true
  }
 ],
 "unassigned": [
  {
   "job": "D1X1",
   "reason": "nobody has the skill 'gas_pipeline'"
  }
 ],
 "days": [
  {
   "staff": "T1",
   "name": "Amit",
   "jobs": [
    {
     "job": "D1J02",
     "start": "13:00",
     "end": "14:00"
    }
   ]
  },
  {
   "staff": "T3",
   "name": "Chitra",
   "jobs": [
    {
     "job": "D1J03",
     "start": "11:00",
     "end": "11:45"
    }
   ]
  },
  {
   "staff": "T5",
   "name": "Esha",
   "jobs": [
    {
     "job": "D1J15",
     "start": "09:20",
     "end": "10:50"
    }
   ]
  }
 ],
 "notices": 6
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-4 Approval needed
> To: Meera (none)
> Why: day plan, Decides: Meera
>
> Plan for 2027-03-15: 3 jobs placed, 1 not placed.
>
> Amit: 13:00-14:00 D1J02 (411014)
> Chitra: 11:00-11:45 D1J03 (411057)
> Esha: 09:20-10:50 D1J15 (411001)
>
> Not placed:
> - D1X1: nobody has the skill 'gas_pipeline'
>
> Approving sends each person their day and each customer their window (3 notices, fixed wording).
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `amit@example.com`:

> Hi Amit,
>
> Your jobs for 2027-03-15:
>
> 13:00-14:00  Customer D1J2, 10, Lane 2, Pune (electrical, 60 min)
>
> Team CoolFix

Message it would send by email to `chitra@example.com`:

> Hi Chitra,
>
> Your jobs for 2027-03-15:
>
> 11:00-11:45  Customer D1J3, 8, Lane 6, Pune (appliance, 45 min)
>
> Team CoolFix

Message it would send by email to `esha@example.com`:

> Hi Esha,
>
> Your jobs for 2027-03-15:
>
> 09:20-10:50  Customer D1J15, 38, Lane 8, Pune (carpentry, 90 min)
>
> Team CoolFix

Message it would send by email to `d1j15@example.com`:

> Hi Customer,
>
> Your carpentry visit is planned for 2027-03-15, between 09:00 and 12:00. Our technician will call before coming.
>
> Team CoolFix

Message it would send by email to `d1j3@example.com`:

> Hi Customer,
>
> Your appliance visit is planned for 2027-03-15, between 11:00 and 15:00. Our technician will call before coming.
>
> Team CoolFix

Message it would send by email to `d1j2@example.com`:

> Hi Customer,
>
> Your electrical visit is planned for 2027-03-15, between 13:00 and 15:00. Our technician will call before coming.
>
> Team CoolFix

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo business.
- No mail left the simulator: the mail step only notes what it would send.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS4 SUB 10 Plan the Day**

| Step | What changed in the data |
|---|---|
| 1. MAKE THE PLAN | `plan_date` = 2027-03-15; `_jobs` = [{"id":1,"record_key":"D1J02","date":"2027-03-15","customer_name":"Customer D1J2","customer_email":"d1j2@example.com","customer_phone":"","address":"10, Lane...; `_staff` = [{"id":5,"record_key":"T1","name":"Amit","email":"amit@example.com","phone":"","skills":"ac_service,electrical","shift_start":"09:00","shift_end":"18:00","le...; `plan.assigned` = [{"job": "D1J15", "to": "T5", "name": "Esha", "start": "09:20", "end": "10:50", "travel": 20, "inside": true}, {"job": "D1J03", "to": "T3", "name": "Chitra",...; `plan.unassigned` = [{"job": "D1X1", "reason": "nobody has the skill 'gas_pipeline'"}]; `plan.days` = [{"staff": "T1", "name": "Amit", "jobs": [{"job": "D1J02", "start": "13:00", "end": "14:00"}]}, {"staff": "T3", "name": "Chitra", "jobs": [{"job": "D1J03", "...; `draft.needs_approval` = true; `draft.text` = "Plan for 2027-03-15: 3 jobs placed, 1 not placed.\n\nAmit: 13:00-14:00 D1J02 (411014)\nChitra: 11:00-11:45 D1J03 (411057)\nEsha: 09:20-10:50 D1J15 (411001)\...; and 3 more |
| 2. GET A YES | `approval.decision` = approved; `approval.final_text` = "Plan for 2027-03-15: 3 jobs placed, 1 not placed.\n\nAmit: 13:00-14:00 D1J02 (411014)\nChitra: 11:00-11:45 D1J03 (411057)\nEsha: 09:20-10:50 D1J15 (411001)\...; `approval.edited` = false; `approval.by` = approver; `approval.at` = 2027-03-14T12:40:00.750Z |
| 3. SAVE IT, TELL THEM ALL | `notice_count` = 6; `draft_request.template_key` = ops4_day_sheet; `draft_request.to_name` = Amit; `draft_request.fields.date` = 2027-03-15; `draft_request.fields.lines` = 13:00-14:00  Customer D1J2, 10, Lane 2, Pune (electrical, 60 min); `draft_request.template_only` = true; `result.status` = planned; `result.date` = 2027-03-15; and 6 more |

Every step of every run in this case: `ops4_plan.json`.

## ops4_not_done

On Monday nobody is at home at one address.

Clock of the run: 2027-03-15T14:20:00+05:30

**Input**

```json
{
 "Job": "D1J02",
 "Done": "no",
 "Note": "Nobody was at home",
 "submittedAt": "2027-03-15T14:20:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "not_done",
 "job": "D1J02"
}
```

Message it would send by telegram to `demo-team-chat`:

> OPS-4 Job D1J02 not done
> Nobody was at home

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo lists are really changed. The rest is the built demo business.
- No mail left the simulator: the mail step only notes what it would send.

**Step by step, OPS4 SUB 11 Job Done**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN HOW IT WENT | `done.job` = D1J02; `done.done` = false; `done.note` = Nobody was at home; `store_request.action` = update; `store_request.table` = jobs; `store_request.data.record_key` = D1J02; `store_request.data.status` = not_done; `store_request.data.reason` = Nobody was at home; and 10 more |

Every step of every run in this case: `ops4_not_done.json`.

## ops5_apply

Aditi Jadhav applies for a job as an accountant.

Clock of the run: 2027-03-01T10:10:00+05:30

**Input**

```json
{
 "Name": "Aditi Jadhav",
 "Email": "c01@example.com",
 "Phone": "",
 "Role": "Accountant",
 "CV": [
  {
   "filename": "cv.pdf",
   "mimetype": "application/pdf",
   "size": 41000
  }
 ],
 "Consent": [
  "I agree that my data is used for this hiring"
 ],
 "submittedAt": "2027-03-01T10:10:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "ranked",
 "candidate": "CAND-c01@example.com-accountant",
 "role": "Accountant",
 "score": 5,
 "must": [
  {
   "key": "location",
   "label": "Lives in or near Pune",
   "status": "pass",
   "evidence": "Location: Pimpri, Pune"
  },
  {
   "key": "notice",
   "label": "Notice period 30 days or less",
   "status": "pass",
   "evidence": "Notice period: one month"
  },
  {
   "key": "years",
   "label": "2 or more years in accounts",
   "status": "pass",
   "evidence": "6 years"
  },
  {
   "key": "tally",
   "label": "Knows Tally",
   "status": "pass",
   "evidence": "Completed a Tally ERP 9 course."
  }
 ],
 "evidence": [
  {
   "key": "gst",
   "label": "Files GST returns",
   "quote": "Handled the monthly indirect tax filings for the company.",
   "by": "model"
  },
  {
   "key": "excel",
   "label": "Advanced Excel",
   "quote": "Made monthly MIS sheets with lookups and summaries.",
   "by": "model"
  },
  {
   "key": "payroll",
   "label": "Runs payroll",
   "quote": "- Ran payroll for 120 staff including PF and ESI.",
   "by": "words"
  }
 ],
 "reason": "5 points: Files GST returns, Advanced Excel, Runs payroll",
 "removed_lines": 3,
 "model_dropped": 0
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-5 Approval needed
> To: c01@example.com (email)
> Why: message to a candidate
>
> Hi Aditi,
>
> Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `c01@example.com`:

> Hi Aditi,
>
> Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision.
>
> Team Mehta and Co

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- The PDF is an empty file with a name. Its words come from the demo data.
- OPS5_SUB_10/Get the words: The words of the CV come from the demo data. No real PDF was opened.
- CORE_SUB_50/ALT: Ask AI with key: The AI's answer is a stand-in: lines from this CV, picked by hand after the answer sheet of the demo data.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS5 SUB 10 Screen Candidate**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE MUST-HAVES | `raw.cv_text` = "Aditi Jadhav\naditi0@example.com \| +91 9823699638\nGender: Male\nDate of Birth: 09/01/1990\nLocation: Pimpri, Pune\n\nSUMMARY\nAccountant with 6 years of ex...; `has_cv_file` = true; `app.name` = Aditi Jadhav; `app.email` = c01@example.com; `app.role` = Accountant; `app.consent` = true; `app.cv` = "Aditi Jadhav\naditi0@example.com \| +91 9823699638\nGender: Male\nDate of Birth: 09/01/1990\nLocation: Pimpri, Pune\n\nSUMMARY\nAccountant with 6 years of ex...; `scr.text` = "[name] [name]\n[email] \| [phone]\nLocation: Pimpri, Pune\n\nSUMMARY\nAccountant with 6 years of experience in a CA firm and in industry.\n\nEXPERIENCE\n- Ma...; and 10 more |
| 2. SCORE THE REST | `scr.nice` = [{"key":"gst","label":"Files GST returns","weight":3,"quote":"Handled the monthly indirect tax filings for the company.","by":"model"},{"key":"tds","label":"...; `cand.record_key` = CAND-c01@example.com-accountant; `cand.role` = Accountant; `cand.name` = Aditi Jadhav; `cand.email` = c01@example.com; `cand.consent_at` = 2027-03-01T04:40:00.000Z; `cand.fields` = "[{\"key\":\"location\",\"label\":\"Lives in or near Pune\",\"status\":\"pass\",\"evidence\":\"Location: Pimpri, Pune\"},{\"key\":\"notice\",\"label\":\"Noti...; `cand.score` = 5; and 10 more |
| 3. THANK THEM AND SAVE IT | `draft_request.template_only` = true; `draft.subject` = Your application for Accountant; `draft.text` = Hi Aditi, /  / Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision. /  / Team Mehta and Co; `draft.risk_flags` = ["message to a candidate"]; `draft.needs_approval` = true; `draft.used_fallback` = false; `draft.source` = template_system; `draft.repaired` = false; and 25 more |

Every step of every run in this case: `ops5_apply.json`.

## ops5_apply_two

Bhavesh Shaikh applies for the same job, from another city.

Clock of the run: 2027-03-02T09:30:00+05:30

**Input**

```json
{
 "Name": "Bhavesh Shaikh",
 "Email": "c02@example.com",
 "Phone": "",
 "Role": "Accountant",
 "CV": [
  {
   "filename": "cv.pdf",
   "mimetype": "application/pdf",
   "size": 41000
  }
 ],
 "Consent": [
  "I agree that my data is used for this hiring"
 ],
 "submittedAt": "2027-03-02T09:30:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "not_a_fit",
 "candidate": "CAND-c02@example.com-accountant",
 "role": "Accountant",
 "score": 2,
 "must": [
  {
   "key": "location",
   "label": "Lives in or near Pune",
   "status": "fail",
   "evidence": "Location: Bengaluru"
  },
  {
   "key": "notice",
   "label": "Notice period 30 days or less",
   "status": "pass",
   "evidence": "Notice period: one month"
  },
  {
   "key": "years",
   "label": "2 or more years in accounts",
   "status": "pass",
   "evidence": "3 years"
  },
  {
   "key": "tally",
   "label": "Knows Tally",
   "status": "pass",
   "evidence": "Tally Prime certified (2021)."
  }
 ],
 "evidence": [
  {
   "key": "audit",
   "label": "Supported an audit",
   "quote": "- Supported the statutory audit for two years.",
   "by": "words"
  }
 ],
 "reason": "not a fit: Lives in or near Pune",
 "removed_lines": 3,
 "model_dropped": 0
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-5 Approval needed
> To: c02@example.com (email)
> Why: message to a candidate
>
> Hi Bhavesh,
>
> Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `c02@example.com`:

> Hi Bhavesh,
>
> Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision.
>
> Team Mehta and Co

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- The PDF is an empty file with a name. Its words come from the demo data.
- OPS5_SUB_10/Get the words: The words of the CV come from the demo data. No real PDF was opened.
- CORE_SUB_50/ALT: Ask AI with key: The AI's answer is a stand-in: lines from this CV, picked by hand after the answer sheet of the demo data.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS5 SUB 10 Screen Candidate**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE MUST-HAVES | `raw.cv_text` = "Bhavesh Shaikh\nbhavesh1@example.com \| +91 9879041859\nGender: Male\nDate of Birth: 15/06/1990\nLocation: Bengaluru\n\nSUMMARY\nAccountant with 3 years of e...; `has_cv_file` = true; `app.name` = Bhavesh Shaikh; `app.email` = c02@example.com; `app.role` = Accountant; `app.consent` = true; `app.cv` = "Bhavesh Shaikh\nbhavesh1@example.com \| +91 9879041859\nGender: Male\nDate of Birth: 15/06/1990\nLocation: Bengaluru\n\nSUMMARY\nAccountant with 3 years of e...; `scr.text` = [name] [name] / [email] \| [phone] / Location: Bengaluru /  / SUMMARY / Accountant with 3 years of experience in a CA firm and in industry. /  / EXPERIENCE / - Supported the ...; and 10 more |
| 2. SCORE THE REST | `cand.record_key` = CAND-c02@example.com-accountant; `cand.role` = Accountant; `cand.name` = Bhavesh Shaikh; `cand.email` = c02@example.com; `cand.consent_at` = 2027-03-02T04:00:00.000Z; `cand.fields` = "[{\"key\":\"location\",\"label\":\"Lives in or near Pune\",\"status\":\"fail\",\"evidence\":\"Location: Bengaluru\"},{\"key\":\"notice\",\"label\":\"Notice ...; `cand.knockouts` = Lives in or near Pune; `cand.score` = 2; and 10 more |
| 3. THANK THEM AND SAVE IT | `draft_request.template_only` = true; `draft.subject` = Your application for Accountant; `draft.text` = Hi Bhavesh, /  / Thank you for applying for Accountant. We have your application and will get back to you within two weeks, whatever the decision. /  / Team Mehta an...; `draft.risk_flags` = ["message to a candidate"]; `draft.needs_approval` = true; `draft.used_fallback` = false; `draft.source` = template_system; `draft.repaired` = false; and 25 more |

Every step of every run in this case: `ops5_apply_two.json`.

## ops5_list

The boss asks for the list for this job.

Clock of the run: 2027-03-08T11:00:00+05:30

**Input**

```json
{
 "Role": "Accountant",
 "submittedAt": "2027-03-08T11:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "listed",
 "role": "Accountant",
 "shortlist": [
  "CAND-c01@example.com-accountant"
 ],
 "scores": [
  5
 ],
 "to_check": [],
 "not_a_fit": 1
}
```

Message it would send by telegram to `demo-team-chat`:

> OPS-5 Accountant: 1 to look at, 0 to check, 1 not a fit
> 1. CAND-c01@example.com-accountant - 5 points: Files GST returns, Advanced Excel, Runs payroll
>    Files GST returns: "Handled the monthly indirect tax filings for the company."
>    Advanced Excel: "Made monthly MIS sheets with lookups and summaries."
>    Runs payroll: "- Ran payroll for 120 staff including PF and ESI."
>
> Use the Decision form to name the shortlist.

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.

**Step by step, OPS5 SUB 11 Ranked List**

| Step | What changed in the data |
|---|---|
| 1. RANK THE CANDIDATES | `role` = Accountant; `result.status` = listed; `result.role` = Accountant; `result.shortlist` = ["CAND-c01@example.com-accountant"]; `result.scores` = [5]; `result.not_a_fit` = 1; `alerted.channel` = telegram; `alerted.skipped` = false; and 1 more |

Every step of every run in this case: `ops5_list.json`.

## ops5_decide

The boss wants to meet Aditi Jadhav.

Clock of the run: 2027-03-08T15:00:00+05:30

**Input**

```json
{
 "Role": "Accountant",
 "Shortlist": "CAND-c01@example.com-accountant",
 "submittedAt": "2027-03-08T15:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "decided",
 "role": "Accountant",
 "invited": [
  "CAND-c01@example.com-accountant"
 ],
 "regrets": 0,
 "messages": 1
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-5 Approval needed
> To: c01@example.com (email)
> Why: message to a candidate: invited
>
> Hi Aditi,
>
> Thank you for applying for Accountant. We would like to meet you. Please reply with two times that suit you next week.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-owner-chat`:

> OPS-5 Approval needed
> To: c02@example.com (email)
> Why: message to a candidate: regret
>
> Hi Bhavesh,
>
> Thank you for applying for Accountant. We have decided to go ahead with other candidates this time. We wish you the best.
>
> Team Mehta and Co
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by email to `c01@example.com`:

> Hi Aditi,
>
> Thank you for applying for Accountant. We would like to meet you. Please reply with two times that suit you next week.
>
> Team Mehta and Co

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS5 SUB 12 Decision**

| Step | What changed in the data |
|---|---|
| 1. ANSWER EACH PERSON | `role` = Accountant; `picked` = ["CAND-c01@example.com-accountant"]; `store_request.action` = list; `store_request.table` = candidates; `store_request.where` = [{"field": "role", "value": "Accountant"}]; `store_request.limit` = 10000; `result.status` = decided; `result.role` = Accountant; and 3 more |

Every step of every run in this case: `ops5_decide.json`.

## ops5_clean

Half a year later the time to keep the data is over.

Clock of the run: 2027-09-01T02:25:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "erased",
 "count": 2
}
```

Message it would send by telegram to `demo-owner-chat`:

> OPS-5 Approval needed
> To:  (none)
> Why: erase personal data
>
> 2 candidates are past their delete date. Approve to erase their personal data (name, contact, CV, evidence):
> CAND-c01@example.com-accountant
> CAND-c02@example.com-accountant
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo firm.
- No mail left the simulator: the mail step only notes what it would send.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, OPS5 SUB 13 Retention**

| Step | What changed in the data |
|---|---|
| 1. CLEAN OUT OLD DATA | `due` = ["CAND-c01@example.com-accountant", "CAND-c02@example.com-accountant"]; `outbound.channel` = none; `approval.decision` = approved; `approval.final_text` = 2 candidates are past their delete date. Approve to erase their personal data (name, contact, CV, evidence): / CAND-c01@example.com-accountant / CAND-c02@example...; `approval.edited` = false; `approval.by` = approver; `approval.at` = 2027-08-31T20:55:00.750Z; `result.status` = erased; and 1 more |

Every step of every run in this case: `ops5_clean.json`.

## mkt1_talk

Meera uploads a 12 minute talk about starting a home store.

Clock of the run: 2027-03-01T11:00:00+05:30

**Input**

```json
{
 "Title": "Starting a home store",
 "Speaker": "Meera",
 "Recording": [
  {
   "filename": "talk.mp3",
   "mimetype": "audio/mpeg",
   "size": 9400000
  }
 ],
 "submittedAt": "2027-03-01T11:00:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "drafted",
 "error": "",
 "recording_key": "REC-starting-a-home-store-2027-03-01",
 "minutes": 12,
 "wanted": 4,
 "moments": [
  {
   "n": 12,
   "time": "5:30",
   "title": "Wash linen cold and it lasts longer",
   "quote": "Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long.",
   "score": 6,
   "by": "model"
  },
  {
   "n": 14,
   "time": "6:30",
   "title": "Thank repeat customers with a small gift",
   "quote": "Instead of a big sale, try a small thank-you gift for repeat customers; 1 in 3 come back within a month.",
   "score": 6,
   "by": "model"
  },
  {
   "n": 16,
   "time": "7:30",
   "title": "Order small and watch what sells",
   "quote": "Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder.",
   "score": 5,
   "by": "model"
  },
  {
   "n": 20,
   "time": "9:30",
   "title": "A clean store sells more",
   "quote": "I learned that a clean store sells more than a big store; we cut our range by a third and sales rose.",
   "score": 3,
   "by": "model"
  }
 ],
 "moments_dropped": 0,
 "risky_skipped": [
  21
 ],
 "drafts": [
  {
   "key": "REC-starting-a-home-store-2027-03-01-12",
   "n": 12,
   "time": "5:30",
   "title": "Wash linen cold and it lasts longer",
   "quote": "Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long.",
   "by": "model",
   "text": "Wash linen cold and it lasts longer\n\n\"Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long.\"\n\n- Meera, Starting a home store (5:30)",
   "brand": "pass",
   "brand_issues": [],
   "decision": "approved"
  },
  {
   "key": "REC-starting-a-home-store-2027-03-01-14",
   "n": 14,
   "time": "6:30",
   "title": "Thank repeat customers with a small gift",
   "quote": "Instead of a big sale, try a small thank-you gift for repeat customers; 1 in 3 come back within a month.",
   "by": "model",
   "text": "Thank repeat customers with a small gift\n\n\"Instead of a big sale, try a small thank-you gift for repeat customers; 1 in 3 come back within a month.\"\n\n- Meera, Starting a home store (6:30)",
   "brand": "pass",
   "brand_issues": [],
   "decision": "approved"
  },
  {
   "key": "REC-starting-a-home-store-2027-03-01-16",
   "n": 16,
   "time": "7:30",
   "title": "Order small and watch what sells",
   "quote": "Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder.",
   "by": "model",
   "text": "Order small and watch what sells\n\n\"Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder.\"\n\n- Meera, Starting a home store (7:30)",
   "brand": "pass",
   "brand_issues": [],
   "decision": "approved"
  },
  {
   "key": "REC-starting-a-home-store-2027-03-01-20",
   "n": 20,
   "time": "9:30",
   "title": "A clean store sells more",
   "quote": "I learned that a clean store sells more than a big store; we cut our range by a third and sales rose.",
   "by": "model",
   "text": "A clean store sells more\n\n\"I learned that a clean store sells more than a big store; we cut our range by a third and sales rose.\"\n\n- Meera, Starting a home store (9:30)",
   "brand": "pass",
   "brand_issues": [],
   "decision": "approved"
  }
 ],
 "ideas_per_10_min": 3.3
}
```

Message it would send by telegram to `demo-owner-chat`:

> MKT-1 Approval needed
> To: owner (none)
> Why: post from a recording, quote at 5:30
>
> Wash linen cold and it lasts longer
>
> "Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long."
>
> - Meera, Starting a home store (5:30)
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-owner-chat`:

> MKT-1 Approval needed
> To: owner (none)
> Why: post from a recording, quote at 6:30
>
> Thank repeat customers with a small gift
>
> "Instead of a big sale, try a small thank-you gift for repeat customers; 1 in 3 come back within a month."
>
> - Meera, Starting a home store (6:30)
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-owner-chat`:

> MKT-1 Approval needed
> To: owner (none)
> Why: post from a recording, quote at 7:30
>
> Order small and watch what sells
>
> "Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder."
>
> - Meera, Starting a home store (7:30)
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-owner-chat`:

> MKT-1 Approval needed
> To: owner (none)
> Why: post from a recording, quote at 9:30
>
> A clean store sells more
>
> "I learned that a clean store sells more than a big store; we cut our range by a third and sales rose."
>
> - Meera, Starting a home store (9:30)
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo shop.
- The sound file is an empty file with a name. The words come from the demo data.
- CORE_SUB_68/MAIN: Use our own tool: The words of the talk come from the demo data. No sound was played.
- CORE_SUB_50/ALT: Ask AI with key: The AI's picks are a stand-in: four good lines from the answer sheet of the demo data, with titles written by hand.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, MKT1 SUB 10 Find Moments**

| Step | What changed in the data |
|---|---|
| 1. WRITE DOWN THE TALK | `rec.key` = REC-starting-a-home-store-2027-03-01; `rec.title` = Starting a home store; `rec.speaker` = Meera; `rec.already` = false; `transcript.ok` = true; `transcript.segments` = [{"start":0,"end":30,"text":"Hi everyone, welcome back to the Kaveri shop talk, I am Meera."},{"start":30,"end":60,"text":"Welcome to this short talk for the...; `transcript.text` = "Hi everyone, welcome back to the Kaveri shop talk, I am Meera. Welcome to this short talk for the traders' association evening. I had two cups of chai befor...; `transcript.minutes` = 12 |
| 2. PICK THE BEST MOMENTS | `_want` = 4; `_minutes` = 12; `want_model` = true; `moments` = [{"n":12,"time":"5:30","title":"Wash linen cold and it lasts longer","quote":"Most people wash linen too hot; you should use cold water and dry it in the sha...; `moments_dropped` = 0; `risky_skipped` = [21]; `moment.n` = 12; `moment.time` = 5:30; and 4 more |
| 3. MAKE THE POSTS | `post_draft.key` = REC-starting-a-home-store-2027-03-01-12; `post_draft.channel` = linkedin; `post_draft.text` = Wash linen cold and it lasts longer /  / "Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long." /  / - Meer...; `_rules_count` = 26; `result.status` = drafted; `result.recording_key` = REC-starting-a-home-store-2027-03-01; `result.minutes` = 12; `result.wanted` = 4; and 7 more |

Every step of every run in this case: `mkt1_talk.json`.

## mkt2_first

The first LinkedIn post of April goes out.

Clock of the run: 2027-04-05T09:45:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "local": "2027-04-05 09:45",
 "posted": [
  "P14"
 ],
 "failed": [],
 "held": []
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is on, so nothing is posted. The list of posts still changes. The rest is the built demo shop.

**Step by step, MKT2 SUB 10 Posting Run**

| Step | What changed in the data |
|---|---|
| 1. SEE WHAT GOES OUT NOW | `run_plan.local` = 2027-04-05 09:45; `run_plan.go` = ["P14"]; `_serials.instagram` = 0; `_serials.linkedin` = 0; `_serials.facebook` = 0; `_serials.gbp` = 0; `publish_request.post_key` = P14; `publish_request.channel` = linkedin; and 2 more |
| 2. POST IT | `published.ok` = true; `published.dry_run` = true; `published.id` = dry-linkedin-P14; `published.url` = https://example.com/linkedin/P14; `published.read_back` = true; `store_request.action` = update; `store_request.table` = posts; `store_request.data.record_key` = P14; and 16 more |
| 3. TELL ABOUT HELD POSTS | `alerted.at` = 2027-04-05T04:15:01.000Z; `results` = [{"key": "P14", "channel": "linkedin", "ok": true, "error": ""}]; `result.status` = done; `result.local` = 2027-04-05 09:45; `result.posted` = ["P14"]; `path` = post:1:0; `record_id` = 2027-04-05 09:45 |

Every step of every run in this case: `mkt2_first.json`.

## mkt2_post

Nine days later one post goes out, and one is held back because it is the same as the first.

Clock of the run: 2027-04-14T09:45:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "local": "2027-04-14 09:45",
 "posted": [
  "P38"
 ],
 "failed": [],
 "held": [
  {
   "key": "P30",
   "why": "too close to P14 (100% the same words)"
  }
 ]
}
```

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] MKT-2 1 post(s) held: too close to a recent post
> P30: too close to P14 (100% the same words)

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is on, so nothing is posted. The list of posts still changes. The rest is the built demo shop.

**Step by step, MKT2 SUB 10 Posting Run**

| Step | What changed in the data |
|---|---|
| 1. SEE WHAT GOES OUT NOW | `run_plan.local` = 2027-04-14 09:45; `run_plan.go` = ["P38"]; `run_plan.held` = [{"key": "P30", "why": "too close to P14 (100% the same words)"}]; `_serials.instagram` = 0; `_serials.linkedin` = 1; `_serials.facebook` = 0; `_serials.gbp` = 0; `publish_request.post_key` = P38; and 3 more |
| 2. POST IT | `published.ok` = true; `published.dry_run` = true; `published.id` = dry-linkedin-P38; `published.url` = https://example.com/linkedin/P38; `published.read_back` = true; `store_request.action` = update; `store_request.table` = posts; `store_request.data.record_key` = P38; and 16 more |
| 3. TELL ABOUT HELD POSTS | `alerted.skipped` = false; `alerted.at` = 2027-04-14T04:15:01.250Z; `results` = [{"key": "P38", "channel": "linkedin", "ok": true, "error": ""}]; `result.status` = done; `result.local` = 2027-04-14 09:45; `result.posted` = ["P38"]; `result.held` = [{"key": "P30", "why": "too close to P14 (100% the same words)"}]; `path` = post:1:0; and 1 more |

Every step of every run in this case: `mkt2_post.json`.

## mkt3_check

Someone checks a LinkedIn draft with a rude last line.

Clock of the run: 2027-03-04T12:10:00+05:30

**Input**

```json
{
 "Channel": "linkedin",
 "Draft": "This month we moved our bedsheet range to cotton from two family mills in Solapur. Here is what changed for our customers and why we did it. Don't be a loser, buy today.",
 "submittedAt": "2027-03-04T12:10:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "checked",
 "result": "issues",
 "issues": [
  {
   "kind": "tone",
   "quote": "Don't be a loser, buy today.",
   "fix": "Come and see the range this week.",
   "by": "model"
  }
 ],
 "model_dropped": 0,
 "model_used": true
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo shop.
- CORE_SUB_50/ALT: Ask AI with key: The AI's answer is a stand-in: the problem named in the answer sheet of the demo data, with a fix written by hand.

**Step by step, MKT3 SUB 10 Check Draft**

| Step | What changed in the data |
|---|---|
| 1. CHECK THE FIXED RULES | `brand_request.draft_key` = form; `brand_request.channel` = linkedin; `brand_request.text` = This month we moved our bedsheet range to cotton from two family mills in Solapur. Here is what changed for our customers and why we did it. Don't be a loser...; `_rules_count` = 26; `brand_model` = true; `llm_request.json` = true; `llm_request.max_tokens` = 200; `llm_request.temperature` = 0; and 2 more |
| 2. ASK THE AI, LIST THE FIXES | `brand_check.result` = issues; `brand_check.issues` = [{"kind": "tone", "quote": "Don't be a loser, buy today.", "fix": "Come and see the range this week.", "by": "model"}]; `brand_check.model_dropped` = 0; `brand_check.model_used` = true; `result.status` = checked; `result.result` = issues; `result.issues` = [{"kind": "tone", "quote": "Don't be a loser, buy today.", "fix": "Come and see the range this week.", "by": "model"}]; `result.model_dropped` = 0; and 1 more |

Every step of every run in this case: `mkt3_check.json`.

## mkt4_update

The owner tells us about new bath towels.

Clock of the run: 2027-04-12T16:20:00+05:30

**Input**

```json
{
 "Kind": "launch",
 "Title": "Bamboo bath towels",
 "Text": "Soft, quick to dry, and gentle on skin.",
 "Link": "",
 "Date": "",
 "submittedAt": "2027-04-12T16:20:00+05:30",
 "formMode": "production"
}
```

**Output**

```json
{
 "status": "saved"
}
```

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo shop.
- The other lists hold the demo rows of the whole month, also those from after this day.

**Step by step, MKT4 SUB 11 Add Update**

| Step | What changed in the data |
|---|---|
| 1. SAVE THE NEWS | `store_request.action` = insert; `store_request.table` = updates; `store_request.data.record_key` = UP-20270412105000; `store_request.data.date` = 2027-04-12; `store_request.data.kind` = launch; `store_request.data.title` = Bamboo bath towels; `store_request.data.text` = Soft, quick to dry, and gentle on skin.; `result.status` = saved; and 4 more |

Every step of every run in this case: `mkt4_update.json`.

## mkt4_draft

On the first of May the newsletter for April is written. One link does not work.

Clock of the run: 2027-05-01T09:40:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "drafted",
 "period": {
  "from": "2027-04-01",
  "to": "2027-04-30"
 },
 "main": "UP-20270412105000",
 "items": [
  "AU10",
  "AP15",
  "AP14"
 ],
 "material": [
  "UP-20270412105000",
  "AU10",
  "AP15",
  "AP14",
  "AP13",
  "AP12",
  "AP11",
  "AP10"
 ],
 "faq": "Can I exchange a size?",
 "subjects": [
  "Bamboo bath towels",
  "This month at Kaveri Home Store: Bamboo bath towels",
  "4 things from Kaveri Home Store this month"
 ],
 "links": [
  {
   "link": "https://kaveri.example.com/A1u0",
   "status": 404,
   "ok": false
  },
  {
   "link": "https://instagram.example.com/p/A15",
   "status": 200,
   "ok": true
  },
  {
   "link": "https://instagram.example.com/p/A14",
   "status": 200,
   "ok": true
  }
 ],
 "broken": [
  "https://kaveri.example.com/A1u0"
 ],
 "brand": "issues",
 "brand_issues": [
  {
   "kind": "required line",
   "quote": "",
   "fix": "add \"You get this email because you shop with us.\"",
   "by": "rule"
  }
 ],
 "sent_to": "owner@example.com",
 "text": "Hi {first_name},\n\nBamboo bath towels\nSoft, quick to dry, and gentle on skin.\n\nAlso this month:\n- A cafe in Baner: How we dressed 18 tables in block-print linen.\n- Towels that last: Tip: towels that last. Small changes make a calm home. https://instagram.example.com/p/A15\n- A guest room in an hour: Tip: a guest room in an hour. Small changes make a calm home. https://instagram.example.com/p/A14\n\nYou asked us: \"Can I exchange a size?\". Reply to this email and we will help.\n\nVisit us on FC Road, or reply to this email to ask anything.\n\nTeam Kaveri Home Store"
}
```

Message it would send by email to `owner@example.com`:

> Subject options:
> - Bamboo bath towels
> - This month at Kaveri Home Store: Bamboo bath towels
> - 4 things from Kaveri Home Store this month
>
> Brand check: issues
> - required line:  -> add "You get this email because you shop with us."
>
> Broken links taken out:
> https://kaveri.example.com/A1u0
>
> --- draft ---
> Hi {first_name},
>
> Bamboo bath towels
> Soft, quick to dry, and gentle on skin.
>
> Also this month:
> - A cafe in Baner: How we dressed 18 tables in block-print linen.
> - Towels that last: Tip: towels that last. Small changes make a calm home. https://instagram.example.com/p/A15
> - A guest room in an hour: Tip: a guest room in an hour. Small changes make a calm home. https://instagram.example.com/p/A14
>
> You asked us: "Can I exchange a size?". Reply to this email and we will help.
>
> Visit us on FC Road, or reply to this email to ask anything.
>
> Team Kaveri Home Store

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo shop.
- MKT4_SUB_10/Open each link: The link was not opened. Its state comes from the demo data.

**Step by step, MKT4 SUB 10 Draft Newsletter**

| Step | What changed in the data |
|---|---|
| 1. COLLECT THE NEWS | `period.from` = 2027-04-01; `period.to` = 2027-04-30; `store_request.action` = list; `store_request.table` = tickets; `store_request.limit` = 100000; `store_result.rows` = [{"id":9,"record_key":"AT10","topic":"how_to","subject":"Can I exchange a size?","received_at":"2027-04-02T05:00:00.000Z"},{"id":10,"record_key":"AT11","topi...; `store_result.count` = 10; `store_result.action` = list; and 3 more |
| 2. WRITE IT, TRY THE LINKS | `nl.ok` = true; `nl.main` = UP-20270412105000; `nl.items` = ["AU10", "AP15", "AP14"]; `nl.faq` = Can I exchange a size?; `nl.material` = ["UP-20270412105000", "AU10", "AP15", "AP14", "AP13", "AP12", "AP11", "AP10"]; `nl.subjects` = ["Bamboo bath towels", "This month at Kaveri Home Store: Bamboo bath towels", "4 things from Kaveri Home Store this month"]; `nl.text` = "Hi {first_name},\n\nBamboo bath towels\nSoft, quick to dry, and gentle on skin.\n\nAlso this month:\n- A cafe in Baner: How we dressed 18 tables in block-pr...; `nl.links` = ["https://kaveri.example.com/A1u0", "https://instagram.example.com/p/A15", "https://instagram.example.com/p/A14"]; and 5 more |
| 3. SEND IT TO THE OWNER | `_rules_count` = 26; `brand_check.result` = issues; `brand_check.issues` = [{"kind": "required line", "quote": "", "fix": "add \"You get this email because you shop with us.\"", "by": "rule"}]; `brand_check.model_dropped` = 0; `brand_check.model_used` = false; `result.status` = drafted; `result.period.from` = 2027-04-01; `result.period.to` = 2027-04-30; and 19 more |

Every step of every run in this case: `mkt4_draft.json`.

## mkt5_report

On the second of April the owner gets the report for March.

Clock of the run: 2027-04-02T10:35:00+05:30

**Input**

Nothing. The clock started the run.

**Output**

```json
{
 "status": "done",
 "period": {
  "from": "2027-03-01",
  "to": "2027-03-31"
 },
 "numbers": {
  "now": {
   "reach": 110354,
   "engagements": 11292,
   "rate": 10.2,
   "followers": 12333,
   "clicks": 2225,
   "leads": 23,
   "by_source": {
    "instagram": 8,
    "referral": 7,
    "whatsapp": 6,
    "google": 2
   },
   "posts": [
    {
     "name": "POST-2027-03-01-gbp",
     "engagements": 256
    },
    {
     "name": "POST-2027-03-04-facebook",
     "engagements": 364
    },
    {
     "name": "POST-2027-03-08-gbp",
     "engagements": 64
    },
    {
     "name": "POST-2027-03-11-instagram",
     "engagements": 52
    },
    {
     "name": "POST-2027-03-15-linkedin",
     "engagements": 147
    },
    {
     "name": "POST-2027-03-18-instagram",
     "engagements": 202
    },
    {
     "name": "POST-2027-03-22-linkedin",
     "engagements": 324
    },
    {
     "name": "POST-2027-03-25-instagram",
     "engagements": 273
    },
    {
     "name": "POST-2027-03-29-gbp",
     "engagements": 323
    }
   ]
  },
  "before": {
   "reach": 109626,
   "engagements": 9646,
   "rate": 8.8,
   "followers": 11841,
   "clicks": 2131,
   "leads": 29,
   "by_source": {
    "website": 5,
    "instagram": 6,
    "whatsapp": 4,
    "referral": 6,
    "google": 8
   },
   "posts": [
    {
     "name": "POST-2027-02-01-facebook",
     "engagements": 228
    },
    {
     "name": "POST-2027-02-04-gbp",
     "engagements": 29
    },
    {
     "name": "POST-2027-02-08-gbp",
     "engagements": 170
    },
    {
     "name": "POST-2027-02-11-linkedin",
     "engagements": 108
    },
    {
     "name": "POST-2027-02-15-linkedin",
     "engagements": 259
    },
    {
     "name": "POST-2027-02-18-instagram",
     "engagements": 145
    },
    {
     "name": "POST-2027-02-22-gbp",
     "engagements": 45
    },
    {
     "name": "POST-2027-02-25-gbp",
     "engagements": 397
    }
   ]
  },
  "previous": {
   "from": "2027-02-01",
   "to": "2027-02-28"
  }
 },
 "metrics": [
  {
   "key": "reach",
   "label": "Reach",
   "value": 110354,
   "previous": 109626,
   "change": 728,
   "change_pct": 0.7,
   "direction": "better"
  },
  {
   "key": "engagements",
   "label": "Engagements",
   "value": 11292,
   "previous": 9646,
   "change": 1646,
   "change_pct": 17.1,
   "direction": "better"
  },
  {
   "key": "rate",
   "label": "Engagement rate",
   "value": 10.2,
   "previous": 8.8,
   "unit": "%",
   "change": 1.4,
   "change_pct": 15.9,
   "direction": "better"
  },
  {
   "key": "followers",
   "label": "Followers",
   "value": 12333,
   "previous": 11841,
   "change": 492,
   "change_pct": 4.2,
   "direction": "better"
  },
  {
   "key": "clicks",
   "label": "Clicks",
   "value": 2225,
   "previous": 2131,
   "change": 94,
   "change_pct": 4.4,
   "direction": "better"
  },
  {
   "key": "leads",
   "label": "Leads",
   "value": 23,
   "previous": 29,
   "change": -6,
   "change_pct": -20.7,
   "direction": "worse"
  }
 ],
 "best": "POST-2027-03-04-facebook",
 "worst": "POST-2027-03-11-instagram",
 "observations": [
  "Engagements rose to 11,292.",
  "Leads fell to 23.",
  "The engagement rate went up to 10.2%."
 ],
 "observations_dropped": 0,
 "text": "Kaveri Home Store marketing report - 2027-03-01 to 2027-03-31\n\nReach: 1,10,354 (+728, +0.7% vs 2027-02-01 to 2027-02-28)\nEngagements: 11,292 (+1,646, +17.1% vs 2027-02-01 to 2027-02-28)\nEngagement rate: 10.2% (+1.4%, +15.9% vs 2027-02-01 to 2027-02-28)\nFollowers: 12,333 (+492, +4.2% vs 2027-02-01 to 2027-02-28)\nClicks: 2,225 (+94, +4.4% vs 2027-02-01 to 2027-02-28)\nLeads: 23 (-6, -20.7% vs 2027-02-01 to 2027-02-28)\n\nBest: POST-2027-03-04-facebook (364 engagements)\nWorst: POST-2027-03-11-instagram (52 engagements)\n\nLeads by source:\n- instagram: 8\n- referral: 7\n- whatsapp: 6\n- google: 2\n\nObservations:\n- Engagements rose to 11,292.\n- Leads fell to 23.\n- The engagement rate went up to 10.2%.\n\nNext: decide three actions for the coming period."
}
```

Message it would send by email to `owner@example.com`:

> Kaveri Home Store marketing report - 2027-03-01 to 2027-03-31
>
> Reach: 1,10,354 (+728, +0.7% vs 2027-02-01 to 2027-02-28)
> Engagements: 11,292 (+1,646, +17.1% vs 2027-02-01 to 2027-02-28)
> Engagement rate: 10.2% (+1.4%, +15.9% vs 2027-02-01 to 2027-02-28)
> Followers: 12,333 (+492, +4.2% vs 2027-02-01 to 2027-02-28)
> Clicks: 2,225 (+94, +4.4% vs 2027-02-01 to 2027-02-28)
> Leads: 23 (-6, -20.7% vs 2027-02-01 to 2027-02-28)
>
> Best: POST-2027-03-04-facebook (364 engagements)
> Worst: POST-2027-03-11-instagram (52 engagements)
>
> Leads by source:
> - instagram: 8
> - referral: 7
> - whatsapp: 6
> - google: 2
>
> Observations:
> - Engagements rose to 11,292.
> - Leads fell to 23.
> - The engagement rate went up to 10.2%.
>
> Next: decide three actions for the coming period.

Message it would send by telegram to `demo-team-chat`:

> MKT-5 Marketing report
> Kaveri Home Store marketing report - 2027-03-01 to 2027-03-31
>
> Reach: 1,10,354 (+728, +0.7% vs 2027-02-01 to 2027-02-28)
> Engagements: 11,292 (+1,646, +17.1% vs 2027-02-01 to 2027-02-28)
> Engagement rate: 10.2% (+1.4%, +15.9% vs 2027-02-01 to 2027-02-28)
> Followers: 12,333 (+492, +4.2% vs 2027-02-01 to 2027-02-28)
> Clicks: 2,225 (+94, +4.4% vs 2027-02-01 to 2027-02-28)
> Leads: 23 (-6, -20.7% vs 2027-02-01 to 2027-02-28)
>
> Best: POST-2027-03-04-facebook (364 engagements)
> Worst: POST-2027-03-11-instagram (52 engagements)
>
> Leads by source:
> - instagram: 8
> - referral: 7
> - whatsapp: 6
> - google: 2
>
> Observations:
> - Engagements rose to 11,292.
> - Leads fell to 23.
> - The engagement rate went up to 10.2%.
>
> Next: decide three actions for the coming period.

**Stand-ins in this case**

- The two chat names stand in the Config values, and the safe test switch is off, so the demo list is really changed. The rest is the built demo shop.
- CORE_SUB_50/ALT: Ask AI with key: The AI's three lines are a stand-in, written by hand from the numbers in the report.

**Step by step, MKT5 SUB 10 Make Report**

| Step | What changed in the data |
|---|---|
| 1. ADD UP THE NUMBERS | `period.from` = 2027-03-01; `period.to` = 2027-03-31; `numbers.now.reach` = 110354; `numbers.now.engagements` = 11292; `numbers.now.rate` = 10.2; `numbers.now.followers` = 12333; `numbers.now.clicks` = 2225; `numbers.now.leads` = 23; and 24 more |
| 2. FIND WHAT STANDS OUT | `report.text` = "Kaveri Home Store marketing report - 2027-03-01 to 2027-03-31\n\nReach: 1,10,354 (+728, +0.7% vs 2027-02-01 to 2027-02-28)\nEngagements: 11,292 (+1,646, +17...; `want_model` = true; `observations` = ["Engagements rose to 11,292.", "Leads fell to 23.", "The engagement rate went up to 10.2%."]; `obs_dropped` = 0; `alert.kind` = info; `alert.title` = Marketing report; `alert.text` = "Kaveri Home Store marketing report - 2027-03-01 to 2027-03-31\n\nReach: 1,10,354 (+728, +0.7% vs 2027-02-01 to 2027-02-28)\nEngagements: 11,292 (+1,646, +17...; `outbound.channel` = email; and 3 more |
| 3. SEND THE REPORT | `sent.status` = sent; `sent.channel` = email; `sent.to` = owner@example.com; `sent.at` = 2027-04-02T05:05:01.000Z; `alerted.channel` = telegram; `alerted.skipped` = false; `alerted.at` = 2027-04-02T05:05:01.250Z; `result.status` = done; and 35 more |

Every step of every run in this case: `mkt5_report.json`.

## sal1_small_ai

The same form of Aditya Iyer, with the small AI switched on. It sorts the message, and the bigger AI copies the details.

Clock of the run: 2026-12-02T18:01:20+05:30

**Input**

> Dear team,
> We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh.
> Regards

**Output**

- Kind: new enquiry. Urgent: no. Service: Office fit-out.
- Still missing: area, timeline.
- Path: a new enquiry. Final status in the list: `dry_run`.
- The reply (written, not sent):

> Hi Aditya,
>
> Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: area, timeline?
>
> Team Studio Northlight

Message it would send by telegram to `demo-owner-chat`:

> [DRY RUN] SAL-1 Approval needed
> To: aditya.iyer80@example.com (email)
> Why: approval rule
>
> Hi Aditya,
>
> Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon.
>
> To help us prepare, could you share: area, timeline?
>
> Team Studio Northlight
>
> Open the link to approve, edit or reject:
> https://n8n.example.com/form-waiting/demo

Message it would send by telegram to `demo-team-chat`:

> [DRY RUN] SAL-1 New enquiry
> Aditya Iyer (aditya.iyer80@example.com)
> Service: Office fit-out | Intent: new_enquiry
> Owner: Principal designer | Reply: dry_run
>
> "Dear team,
> We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh.
> Regards"

**Stand-ins in this case**

- The demo studio's own words (name, services, owners, team chat) stand in the Config values, as a client would set them. Source: demo_data/sal1/interior_design/settings.json.
- The setting for the small AI is on in this case. In the built workflows it is off.
- CORE_SUB_71/MAIN: Ask our own AI: The small AI's answer is a stand-in, from the answer sheet of the demo data (E-0014).
- CORE_SUB_50/ALT: Ask AI with key: The AI's labels are a stand-in: the answer the demo data expects for E-0014 (expected.json), with the words Aditya used for each detail.
- CORE_SUB_50/ALT: Ask AI with key: The AI's two reply sentences are a stand-in, written to pass the reply checks.
- CORE_SUB_55/Wait for decision: The owner's answer on the approval form is a stand-in: Approve, with no edit.

**Step by step, SAL1 SUB 10 Process Enquiry**

| Step | What changed in the data |
|---|---|
| 1. TAKE THE MESSAGE | `match_request.people_table` = leads; `match_request.messages_table` = enquiries; `match_request.follow_up_days` = 14 |
| 2. SAVE WHO WROTE | `message.channel` = form; `message.received_at` = 2026-12-02T18:01:13+05:30; `message.sender.name` = Aditya Iyer; `message.sender.email` = aditya.iyer80@example.com; `message.sender.phone` = +91 98414 85253; `message.sender.phone_digits` = 9841485253; `message.text` = Dear team, / We are moving to a new office and need the fit-out designed. The site is in Pune. Our budget is around Rs 15 lakh. / Regards; `message.service_selected` = Office fit-out; and 9 more |
| 3. WORK OUT WHAT THEY WANT | `classification.intent` = new_enquiry; `classification.urgency` = normal; `classification.service` = Office fit-out; `classification.missing_fields` = ["area", "timeline"]; `classification.given_details.location` = The site is in Pune; `classification.given_details.budget` = around Rs 15 lakh; `classification.language` = en; `classification.confidence` = 0.9; and 49 more |
| 4. WRITE, ASK, SEND | `llm.text` = {"subject": "Your enquiry about an office fit-out", "thanks": "Thank you for your message about the fit-out of your new office in Pune.", "next_step": "A mem...; `llm.data.subject` = Your enquiry about an office fit-out; `llm.data.thanks` = Thank you for your message about the fit-out of your new office in Pune.; `llm.data.next_step` = A member of our team will contact you soon.; `draft.subject` = Your enquiry about an office fit-out; `draft.text` = Hi Aditya, /  / Thank you for your message about the fit-out of your new office in Pune. A member of our team will contact you soon. /  / To help us prepare, could y...; `draft.needs_approval` = false; `draft.used_fallback` = false; and 18 more |
| 5. TELL THE TEAM, NOTE IT DOWN | `result.record_id` = SAL1-mx63udh6-75jw; `result.enquiry_id` = SAL1-mx63udh6-75jw; `result.intent` = new_enquiry; `result.urgency` = normal; `result.service` = Office fit-out; `result.missing_fields` = ["area", "timeline"]; `result.action` = reply_auto; `result.path` = sales_reply; and 7 more |

Every step of every run in this case: `sal1_small_ai.json`.
