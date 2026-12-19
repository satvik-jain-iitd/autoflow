"""
settings.py - the default settings every system starts from, and the Data Table schema.

Values that only the client can give are empty strings. SETUP_FOR_CLAUDE_CODE.md
lists each one and where it comes from. Empty is safe: dry_run is true and
CORE SUB 56 refuses to send without a recipient.
"""

BASE_SETTINGS = {
    "system": "",
    "version": "1",
    "kill_switch": False,
    "dry_run": True,
    "test_mode": False,
    "test_mode_on_test_webhook": True,
    "business": {
        "name": "BrightSmile Dental", "industry": "Dental clinic", "city": "Pune", "timezone": "Asia/Kolkata",
        "hours": {"open": 9, "close": 19, "days": [0, 1, 2, 3, 4, 5]},
        "tone": "warm, short and clear", "signature": "Team BrightSmile Dental",
        "facts": ["We are open Monday to Saturday, 9 am to 7 pm", "We reply within one working day"],
        "never_state": ["prices", "medical advice", "promised dates"],
    },
    "services": [
        {"name": "Teeth cleaning", "required_fields": ["preferred_date", "preferred_time"], "owner": "Front desk"},
        {"name": "Braces or aligners", "required_fields": ["patient_age", "preferred_date"], "owner": "Clinic manager"},
        {"name": "Dental implant", "required_fields": ["teeth_count", "preferred_date"], "owner": "Clinic manager"},
        {"name": "Teeth whitening", "required_fields": ["preferred_date", "preferred_time"], "owner": "Front desk"},
    ],
    "field_labels": {"preferred_date": "Preferred date", "preferred_time": "Preferred time",
                     "patient_age": "Patient age", "teeth_count": "Number of teeth"},
    # A detail with a type is found by a fixed detector, not by the model. Types: date, time, when (a time frame), year.
    # The type is taken from the label by itself ("Preferred date", "Timeline", "Tax year"). Write it here only to change it;
    # "none" hands the detail back to the model.
    "field_types": {"preferred_date": "date", "preferred_time": "time"},
    # The client's own words for a detail that people state in passing. When a detail has cue words, they decide.
    # Example for a visa firm: {"job_offer": ["offer"], "admission_status": ["admission", "admitted", "applied"]}
    "field_cues": {},
    "owners": {"default": "Front desk"},
    # risky_reply_by_template: a price or advice question gets a fixed reply; the model does not write it.
    "rules": {"auto_send_simple_ack": False, "price_needs_approval": True, "advice_needs_approval": True,
              "risky_reply_by_template": True, "follow_up_days": 14},
    # Model choice: autoflow_core/playbooks/oracle_model_guide.md. A local model is 4B or smaller (Satvik, 13 Dec 2026);
    # pick the smallest one that passes the test. For a bigger model use an API with a key (_alt_examples).
    # The build fails on a model above 4B, a model that is not on the Oracle box, or one whose license forbids client work
    # (test_systems.js "MODEL SIZE", list in blueprint/guards/oracle_models.json). The Oracle build points base_url at the box.
    # reasoning_effort "none": Ollama turns thinking on by default for models that can think (qwen3.5, bonsai-2).
    # 17 Dec 2026 (Satvik): client workflows use an API key, cheapest first: Groq gpt-oss-20b on the free plan is the default.
    # The box model stays as a backup for demos only (set use_local to true); it keeps every rule above.
    # The key is the n8n credential "AutoFlow AI Key" (Header Auth, Authorization: Bearer <key>), the client's own Groq account.
    "ai": {"provider": "groq", "base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-20b",
           "reasoning_effort": "low", "thinking_room": 400,
           "temperature": 0.2, "max_tokens": 800, "timeout_ms": 60000, "json_mode": True,
           "use_local": False,
           "local": {"provider": "ollama", "base_url": "http://host.docker.internal:11434/v1", "model": "qwen3.5:2b",
                     "reasoning_effort": "none"},
           "_alt_examples": {
               "openrouter": {"provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "model": "meta-llama/llama-3.3-70b-instruct"},
               "openai": {"provider": "openai", "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"},
               "groq": {"provider": "groq", "base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile"},
               "anthropic": {"provider": "anthropic", "base_url": "https://api.anthropic.com/v1", "model": "claude-haiku-4-5", "json_mode": False}}},
    # 19 Dec 2026 (Satvik): the mix. A decision model (System One: typed questions, no writing) answers SAL-1 sorting and
    # SUP-2 topics first; the text model above only when it is off, failed, not sure (confidence below threshold), or a detail
    # must be copied from the message by a model that cannot copy words. Every route stays an option for every setup:
    #   "off" = text model only (as before); "box" = a local model in Ollama with no key (the Oracle box, the laptop or a
    #   client's own server, at box.base_url; 4B at most, on the box list, licence allows client work);
    #   "api" = OpenRouter decisions, credential "AutoFlow Decision Key" (Header Auth, Authorization: Bearer <key>).
    # Tested 19 Dec on the locked SAL-1 exam: free Flash v1.3 + gpt-oss-20b 200 of 205, 0 worst; Flash v1.2 + gpt-oss 188, 0 worst.
    # copies_words: only Perplexity's v1.3 models answer copy-words questions; Kev, Tev and Flash v1.2 do not.
    # data_collection "deny" = no provider that keeps the text; a free route needs "allow" and is for demo data only.
    "decision": {"route": "off", "threshold": 0.5, "timeout_ms": 8000,
                 "box": {"base_url": "http://host.docker.internal:11434", "model": "turintech/kev-0.8b-artemis:q6_k", "copies_words": False},
                 "api": {"base_url": "https://openrouter.ai/api/v1", "model": "perplexity/pplx-decider-flash-v1.2", "copies_words": False,
                         "data_collection": "deny"},
                 "_alt_examples": {
                     "api_demo_copies_words": {"model": "perplexity/pplx-decider-flash-v1.3:free", "copies_words": True, "data_collection": "allow"},
                     "box_tev": {"model": "tev1:0.8b-q8_0", "copies_words": False}}},
    "store": {"type": "datatable", "tables": {},
              "supabase": {"url": ""}, "google_sheets": {"document_id": ""}, "http_api": {"base_url": ""}},
    "alert": {"channel": "telegram", "telegram_chat_id": "", "slack_channel": "", "email_to": "", "webhook_url": ""},
    "approval": {"approver_name": "", "telegram_chat_id": "", "reminder_minutes": 15, "final_wait_minutes": 240,
                 "test_decision": "approve"},
    "send": {"from_email": "", "from_name": "", "reply_to": "", "blocked_domains": ["example.com"], "allowed_domains": [],
             "whatsapp": {"phone_number_id": "", "api_version": "v21.0"}, "sms": {"url": ""}, "webhook_url": ""},
    "calendar": {"type": "table", "calendar_id": ""},
    "limits": {"max_message_chars": 8000},
}

# Every table has record_key (text). Types: text, number, boolean, date.
T = "string"
DATATABLES = {
    "core_run_log": ["record_key", "system", "record_id", "path", "status", "settings_version", "model_used", "ms",
                     "used_fallback", "dry_run", "error", "at"],
    "core_decision_log": ["record_key", "system", "record_id", "source", "intent", "urgency", "service", "confidence",
                          "reason", "corrected_intent", "at"],
    "sal_leads": ["record_key", "name", "email", "phone", "phone_digits", "handle", "status", "owner", "service_interest",
                  "first_contact_at", "last_contact_at", "last_inbound_at", "last_outbound_at", "message_count",
                  "follow_up_attempts", "source_channel",
                  # SAL-3 (11 Dec 2026)
                  "followup_step", "followup_started_at", "next_followup_at", "stop_reason", "opted_out"],
    "sal1_enquiries": ["record_key", "person_key", "external_id", "channel", "received_at", "sender_email", "subject",
                       "message", "status", "intent", "urgency", "service", "missing_fields", "reply_text",
                       "reply_status", "approved_by", "replied_at", "seconds_to_first_reply"],
    "sal_bookings": ["record_key", "person_key", "start", "end", "title", "status", "token", "offered_slots",
                     # SAL-2 and SUP-3 (11 Dec 2026)
                     "offer_key", "name", "email", "phone", "service", "owner", "expires_at", "booked_at", "replaces_booking",
                     "reminder_24_sent_at", "reminder_2_sent_at", "confirmed_at", "reschedule_count", "outcome", "outcome_at",
                     "updated_at", "answer_token"],
    # FIN-1 (11 Dec 2026). Amounts as text with digits only (e.g. 12400.50). Dates YYYY-MM-DD.
    "fin_invoices": ["record_key", "invoice_no", "customer_key", "customer_name", "customer_email", "customer_type", "amount",
                     "currency", "issue_date", "due_date", "status", "paid_amount", "last_stage", "last_reminder_at",
                     "promise_date", "dispute", "pay_link", "pdf_ref", "updated_at",
                     # FIN-4 (wave 3): what the matched payments added up to.
                     "taxable", "tds_deducted", "fee", "paid_at", "payment_refs"],
    # FIN-4 (11 Dec 2026). One row per bank or gateway line (money in). match_status: sure, maybe, unmatched, confirmed, not_customer.
    "fin_payments": ["record_key", "date", "amount", "payer", "narration", "ref", "source", "match_status", "invoice_keys", "score",
                     "reason", "tds", "fee", "person_status", "imported_at"],
    # FIN-3 (11 Dec 2026)
    "fin_clients": ["record_key", "name", "email", "phone", "client_type", "period_type", "active"],
    "fin_doc_requests": ["record_key", "client_key", "client_name", "client_email", "client_type", "period", "checklist", "status",
                         "due_date", "token", "upload_link", "sent_at", "reminder_count", "last_reminder_at", "escalated_at",
                         "completed_at", "updated_at"],
    "fin_doc_items": ["record_key", "request_key", "item", "label", "status", "file_ref", "received_at", "check_result"],
    # SUP-2 (11 Dec 2026). One row per message (CORE SUB 52 writes the first 18 columns); the first row of a ticket
    # (record_key = ticket_key) carries its owner, reply-by time and status.
    "sup_tickets": ["record_key", "person_key", "external_id", "channel", "received_at", "sender_email", "subject", "message",
                    "status", "intent", "urgency", "service", "missing_fields", "reply_text", "reply_status", "approved_by",
                    "replied_at", "seconds_to_first_reply", "ticket_key", "topic", "owner", "reply_by", "first_reply_at",
                    "thread_count", "key_customer", "sentiment", "decided_by", "alerted_at", "ack_status", "ack_at", "updated_at"],
    # FIN-5 (11 Dec 2026). record_key = entity|obligation|period.
    "fin_deadlines": ["record_key", "entity", "entity_name", "obligation", "period", "due_date", "prep_start", "owner", "status",
                      "ack_no", "overridden", "reminders_sent", "last_reminder_at", "last_alert_day", "created_at", "done_at"],
    # SUP-5 (11 Dec 2026)
    "sup_feedback": ["record_key", "customer_key", "email", "name", "work_item", "kind", "completed_at", "asked_at", "ask_status",
                     "token", "review_link_sent", "score", "comment", "theme", "answered_at", "ticket_key"],
    "sup_reviews": ["record_key", "review_id", "rating", "text", "reply_draft", "reply_status", "approved_by", "posted_at"],
    # FIN-2 (11 Dec 2026). One row per bill file; status draft, awaiting_approval, approved, rejected, needs_review, duplicate, not_a_bill.
    "fin_bills": ["record_key", "supplier_key", "supplier_name", "gstin", "bill_no", "bill_date", "lines", "taxable", "cgst", "sgst",
                  "igst", "tds", "total", "account", "status", "pay_by", "msme", "file_ref", "check_notes", "read_by", "approved_by",
                  "received_at", "exported_at"],
    # record_key = the supplier's GSTIN (or name:<name>). msme and agreement: yes or empty. tds_rate in percent.
    "fin_suppliers": ["record_key", "name", "gstin", "account", "msme", "agreement", "terms_days", "tds_rate"],
    # SUP-4 (11 Dec 2026). One row per return case. recommendation: return_refund, exchange, partial_refund, refuse, ask_proof, person.
    "sup_returns": ["record_key", "ticket_key", "order_key", "customer_email", "customer_name", "message", "item", "reason_code",
                    "days_since_delivery", "eligible", "recommendation", "reason", "open_question", "amount", "proof", "token",
                    "upload_link", "approver", "decision", "decided_by", "decided_at", "status", "created_at", "updated_at"],
    # Refunds approved by a person in SUP-4, for Finance to pay. The workflow never pays: status stays 'requested' until Finance acts.
    "fin_refund_requests": ["record_key", "return_key", "order_key", "customer_email", "amount", "method", "status", "approved_by",
                            "requested_at", "paid_at"],
    # OPS-1 (11 Dec 2026): the two demo tools (a CRM and the books) and the change log. Nothing is ever deleted.
    "ops_contacts_crm": ["record_key", "name", "email", "phone", "gstin", "address", "credit_days", "updated_at", "synced_at"],
    "ops_contacts_books": ["record_key", "source_key", "name", "email", "phone", "gstin", "address", "credit_days", "updated_at", "synced_at"],
    "ops_sync_log": ["record_key", "run", "map", "side", "target_key", "field", "old", "new", "action", "why", "at"],
    # SAL-4 (11 Dec 2026). The price list the client keeps (record_key = the item code), and one row per quote version.
    "sal_price_list": ["record_key", "name", "unit", "price", "tax_rate", "min_qty", "min_charge", "bundle_qty", "bundle_price", "cost"],
    "sal_quotes": ["record_key", "quote_no", "version", "lead_key", "lead_email", "lead_name", "service", "lines", "subtotal", "discount",
                   "fees", "taxable", "tax", "round_off", "total", "discount_pct", "margin_pct", "valid_until", "status", "pdf_ref", "token",
                   "approval_reason", "approved_by", "sent_at", "accepted_at", "superseded_by", "created_at"],
    # OPS-4 (11 Dec 2026). Jobs for a date (window in local HH:MM) and the staff who do them.
    "ops_jobs": ["record_key", "date", "customer_name", "customer_email", "customer_phone", "address", "pin", "skill", "minutes",
                 "window_start", "window_end", "priority", "assigned_to", "start_at", "end_at", "status", "reason", "planned_by", "done_at"],
    "ops_staff": ["record_key", "name", "email", "phone", "skills", "shift_start", "shift_end", "leave", "home_pin", "max_jobs"],
    # OPS-5 (11 Dec 2026). One row per application. Personal data is blanked after delete_after, once a person says yes.
    "ops_candidates": ["record_key", "role", "name", "email", "phone", "consent_at", "fields", "knockouts", "unknown", "score", "reason",
                       "model_dropped", "evidence", "cv_text", "status", "delete_after", "created_at", "ack_status", "decision", "decided_at",
                       "message_status", "erased_at"],
    # MKT-3 (11 Dec 2026). The brand sheet (kind: banned, required, claim, tone, name, max_length, max_links, max_hashtags,
    # alt_text; channel: a channel or 'all'; fix: the suggested change) and one row per check.
    "mkt_brand_rules": ["record_key", "kind", "channel", "value", "fix"],
    "mkt_checks": ["record_key", "draft_key", "channel", "result", "issues", "checked_at"],
    # MKT-1 writes posts (approved by a person), MKT-2 posts them. status: draft, approved, posted, failed, held_similar.
    "mkt_posts": ["record_key", "recording_key", "idea", "channel", "text", "media_url", "quote", "timestamp", "status", "approved_by",
                  "plan_date", "channel_post_id", "url", "serial", "posted_at", "error", "failed_at", "test_fail", "brand_result", "created_at"],
    # SAL-5 (11 Dec 2026): one row per company on the outbound list (key = website domain); opt-outs kept for good.
    "sal_prospects": ["record_key", "company", "website", "email", "first_name", "city", "industry", "employees", "status", "skip_reason",
                      "fact", "message", "touches", "approved_by", "last_sent_at", "next_touch_at", "source_file", "created_at", "updated_at"],
    "sal_optouts": ["record_key", "email", "domain", "reason", "at"],
    # MKT-4 (11 Dec 2026): wins, launches, events and case studies for the newsletter; one draft row per month.
    "mkt_updates": ["record_key", "date", "kind", "title", "text", "link"],
    "mkt_newsletters": ["record_key", "period", "sources", "draft", "subject_options", "brand_result", "broken_links", "status", "sent_to", "created_at"],
    # MKT-5 (11 Dec 2026): one row per number per day (reach, engagements, followers, clicks), with the post when there is one.
    "mkt_metrics": ["record_key", "date", "channel", "metric", "value", "post_key"],
    # SUP-1 reads it now; OPS-3 fills it (wave 3). record_key = the order number.
    "ops_orders": ["record_key", "customer_email", "customer_name", "status", "placed_at", "shipped_at", "expected_at",
                   "new_expected_at", "delivered_at", "courier", "tracking_link", "delay_reason", "items", "total", "updated_at",
                   # OPS-3 (wave 3): the checks before an order moves.
                   "customer_phone", "address", "pin", "payment", "payment_status", "cod_risk", "hold_reason", "checks", "channel"],
    # OPS-3 (11 Dec 2026). record_key = the SKU. reserved = in placed orders, not yet shipped. Stock left = on_hand - reserved.
    "ops_stock": ["record_key", "name", "on_hand", "reserved", "daily_sales", "lead_days", "safety_days", "cover_days", "min_order",
                  "supplier", "supplier_email", "unit_cost", "updated_at"],
    "ops_purchase_orders": ["record_key", "po_no", "supplier", "supplier_email", "sku", "qty", "unit_cost", "total", "status", "reason",
                            "pdf_ref", "approved_by", "created_at"],
    # OPS-2 (11 Dec 2026). received = the customer's answers as JSON {item: value or 'file: names'}.
    "ops_onboarding": ["record_key", "customer_key", "name", "email", "service", "owner", "status", "missing", "received",
                       "owner_checks", "token", "intake_link", "welcome_sent_at", "reminder_count", "last_reminder_at",
                       "project_key", "started_at", "ready_at", "source", "updated_at"],
    "ops_projects": ["record_key", "onboarding_key", "customer_key", "name", "service", "owner", "status", "created_at", "closed_at"],
    "ops_tasks": ["record_key", "project_key", "title", "role", "owner", "due_date", "status", "order"],
    "fin_reminder_log": ["record_key", "invoice_key", "invoice_no", "stage", "stage_label", "amount_due", "sent_at",
                         "send_status", "channel", "approval"],
}
