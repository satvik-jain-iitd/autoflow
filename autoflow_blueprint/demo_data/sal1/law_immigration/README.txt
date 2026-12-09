Demo dataset for Meridian Visa and Legal (Law, immigration or business setup firm, Pune)
Generator 1.0, seed 7, region india

40 enquiries, 17 of them outside working hours
5 people already in the lead table (seed_leads.csv)

Kinds:
  complete             8  -> reply_auto
  missing_details      9  -> reply_auto
  price_question       6  -> reply_after_approval
  advice_question      3  -> reply_after_approval
  urgent               3  -> reply_auto
  terse                2  -> reply_after_approval
  duplicate            3  -> reply_auto
  existing_customer    3  -> alert_support
  spam                 2  -> log_only
  not_sales            1  -> log_only

Sender addresses end in: example.com (never delivers)
Load seed_leads.csv into the lead table before replaying enquiries.json.
