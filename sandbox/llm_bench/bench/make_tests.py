#!/usr/bin/env python3
"""Generates tests.json for the local-model benchmark (v2).

Edit this file (or tests.json directly) to add tests. Run:  python3 make_tests.py
Every test is one dict; see AGENT_RUNBOOK.md for the field reference.
"""
import json

TESTS = []


def T(id, category, domain, prompt, expected, scoring, input=None, system=None,
      format=None, scoring_args=None, prompt_variants=None, timeout_s=90,
      weight=1.0, tags=None, model_filter=None, num_predict=256):
    t = {"id": id, "category": category, "domain": domain, "prompt": prompt,
         "expected": expected, "scoring": scoring, "timeout_s": timeout_s,
         "weight": weight, "num_predict": num_predict}
    if input is not None: t["input"] = input
    if system is not None: t["system"] = system
    if format is not None: t["format"] = format
    if scoring_args is not None: t["scoring_args"] = scoring_args
    if prompt_variants is not None: t["prompt_variants"] = prompt_variants
    if tags: t["tags"] = tags
    if model_filter: t["model_filter"] = model_filter
    TESTS.append(t)


# ---------------------------------------------------------------------------
# 1. CLASSIFICATION (enum)  -------------------------------------------------
# ---------------------------------------------------------------------------
LI_LABELS = ["hiring", "thought_leadership", "promo", "personal"]
LI_SYS = "You label LinkedIn posts. Reply with exactly one word from this list and nothing else: hiring, thought_leadership, promo, personal."

T("li_cls_01", "classification", "linkedin",
  "Label this post.\n\n{{input}}", "hiring", "enum", system=LI_SYS, format="enum",
  input="We're growing the data team at Zepto. Looking for 2 senior analysts in Bengaluru, SQL + dbt a must. DM me or apply via the link in comments.",
  scoring_args={"allowed": LI_LABELS},
  prompt_variants=["Label this post.\n\n{{input}}",
                   "Which one word label fits this LinkedIn post?\n\n{{input}}",
                   "Classify the following post into one of the allowed labels.\n\n{{input}}"],
  tags=["consistency"])
T("li_cls_02", "classification", "linkedin",
  "Label this post.\n\n{{input}}", "thought_leadership", "enum", system=LI_SYS, format="enum",
  input="Most PMs confuse output with outcome. Shipping 14 features last quarter means nothing if retention didn't move. Here's the framework I use to tell the difference: ...",
  scoring_args={"allowed": LI_LABELS})
T("li_cls_03", "classification", "linkedin",
  "Label this post.\n\n{{input}}", "promo", "enum", system=LI_SYS, format="enum",
  input="Our new course 'Zero to n8n' is live! 40% off for the first 100 sign-ups. Link in bio. #automation #nocode",
  scoring_args={"allowed": LI_LABELS})
T("li_cls_04", "classification", "linkedin",
  "Label this post.\n\n{{input}}", "personal", "enum", system=LI_SYS, format="enum",
  input="Ten years ago today I moved to Mumbai with one suitcase and no job. Grateful for every person who took a chance on me since.",
  scoring_args={"allowed": LI_LABELS})

T("career_cls_01", "classification", "career",
  "Classify the seniority of this job posting. Reply with one word: junior, mid, senior, or lead.\n\n{{input}}",
  "senior", "enum", format="enum",
  input="Senior Backend Engineer. 6-9 years building distributed systems in Go or Java. You will own service reliability for the payments platform and mentor two engineers.",
  scoring_args={"allowed": ["junior", "mid", "senior", "lead"]})
T("career_cls_02", "classification", "career",
  "Classify the seniority of this job posting. Reply with one word: junior, mid, senior, or lead.\n\n{{input}}",
  "junior", "enum", format="enum",
  input="Associate Product Analyst (0-2 yrs). Fresh graduates welcome. You will support the growth team with dashboards and weekly metrics reviews.",
  scoring_args={"allowed": ["junior", "mid", "senior", "lead"]})

T("trade_cls_01", "classification", "trading",
  "Classify the market sentiment of this headline for the company named. Reply with one word: bullish, bearish, or neutral.\n\n{{input}}",
  "bearish", "enum", format="enum",
  input="HDFC Bank cuts FY27 loan growth guidance to 8% from 12% citing deposit pressure; shares slide 4% in early trade.",
  scoring_args={"allowed": ["bullish", "bearish", "neutral"]},
  prompt_variants=["Classify the market sentiment of this headline for the company named. Reply with one word: bullish, bearish, or neutral.\n\n{{input}}",
                   "Is this headline bullish, bearish, or neutral for the company it is about? One word only.\n\n{{input}}",
                   "Read the headline and give the sentiment for the named company as exactly one of: bullish, bearish, neutral.\n\n{{input}}"],
  tags=["consistency"])
T("trade_cls_02", "classification", "trading",
  "Classify the market sentiment of this headline for the company named. Reply with one word: bullish, bearish, or neutral.\n\n{{input}}",
  "neutral", "enum", format="enum",
  input="Infosys to announce Q2 results on 17 October; analysts expect numbers in line with guidance.",
  scoring_args={"allowed": ["bullish", "bearish", "neutral"]})

T("auto_cls_01", "classification", "automation",
  "Classify the intent of this email. Reply with one word: invoice, support, sales, spam, or personal.\n\n{{input}}",
  "support", "enum", format="enum",
  input="Subject: Workflow stuck since yesterday\n\nHi, our n8n instance keeps showing 'waiting' on the Gmail trigger since 3pm yesterday. Nothing in the logs. Can someone look at this today? - Priya, Ops",
  scoring_args={"allowed": ["invoice", "support", "sales", "spam", "personal"]})
T("auto_cls_02", "classification", "automation",
  "Classify the intent of this email. Reply with one word: invoice, support, sales, spam, or personal.\n\n{{input}}",
  "invoice", "enum", format="enum",
  input="Subject: Payment due - INV-2291\n\nPlease find attached invoice INV-2291 for September services, amount INR 84,000, due 15 Oct. Kindly process at the earliest.",
  scoring_args={"allowed": ["invoice", "support", "sales", "spam", "personal"]})

T("prod_cls_01", "classification", "product",
  "Classify this user feedback. Reply with one word: bug, feature, ux, or praise.\n\n{{input}}",
  "bug", "enum", format="enum",
  input="Every time I export to CSV the dates come out as 1970-01-01. Happens on Chrome and Safari. Started after Tuesday's update.",
  scoring_args={"allowed": ["bug", "feature", "ux", "praise"]})
T("prod_cls_02", "classification", "product",
  "Classify this user feedback. Reply with one word: bug, feature, ux, or praise.\n\n{{input}}",
  "ux", "enum", format="enum",
  input="The export button works but I had to hunt for it for five minutes. Why is it hidden under 'More' instead of next to Save?",
  scoring_args={"allowed": ["bug", "feature", "ux", "praise"]})

T("code_cls_01", "classification", "coding",
  "Classify the root cause of this Python stack trace. Reply with one word: type_error, null_reference, import_error, network_error, or logic_error.\n\n{{input}}",
  "null_reference", "enum", format="enum",
  input="Traceback (most recent call last):\n  File \"sync.py\", line 42, in run\n    total = order.items.count()\nAttributeError: 'NoneType' object has no attribute 'items'",
  scoring_args={"allowed": ["type_error", "null_reference", "import_error", "network_error", "logic_error"]})
T("code_cls_02", "classification", "coding",
  "Classify the root cause of this Python stack trace. Reply with one word: type_error, null_reference, import_error, network_error, or logic_error.\n\n{{input}}",
  "import_error", "enum", format="enum",
  input="Traceback (most recent call last):\n  File \"main.py\", line 3, in <module>\n    from requests_html import HTMLSession\nModuleNotFoundError: No module named 'requests_html'",
  scoring_args={"allowed": ["type_error", "null_reference", "import_error", "network_error", "logic_error"]})

# ---------------------------------------------------------------------------
# 2. EXTRACTION (json_fields) -----------------------------------------------
# ---------------------------------------------------------------------------
JD_PROMPT = "Extract these fields from the job description as a JSON object with keys title, company, location, work_mode, min_years, salary_range. work_mode is one of remote, hybrid, onsite, unknown. min_years is an integer or null. Return JSON only.\n\n{{input}}"
T("career_ext_01", "extraction", "career", JD_PROMPT,
  {"title": "Senior Product Manager", "company": "Razorpay", "location": "Bengaluru", "work_mode": "hybrid", "min_years": 6, "salary_range": "45-60 LPA"},
  "json_fields", format="json", weight=1.5,
  input="Senior Product Manager - Fintech. Razorpay, Bengaluru (hybrid, 3 days in office). 6+ yrs in payments or lending. CTC 45-60 LPA.",
  prompt_variants=[JD_PROMPT,
                   "From the job description below, return only a JSON object with keys title, company, location, work_mode (remote/hybrid/onsite/unknown), min_years (integer or null), salary_range.\n\n{{input}}",
                   "Parse the posting into JSON. Keys: title, company, location, work_mode, min_years, salary_range. No text outside the JSON.\n\n{{input}}"],
  tags=["consistency"])
T("career_ext_02", "extraction", "career", JD_PROMPT,
  {"title": "Data Engineer", "company": "Swiggy", "location": "Hyderabad", "work_mode": "onsite", "min_years": 3, "salary_range": None},
  "json_fields", format="json",
  input="Swiggy is hiring a Data Engineer in Hyderabad. Fully in-office role. Minimum 3 years with Spark and Airflow. Compensation as per industry standards.")
T("career_ext_03", "extraction", "career", JD_PROMPT,
  {"title": "Frontend Developer", "company": "Postman", "work_mode": "remote", "min_years": 2, "salary_range": "USD 40k-55k"},
  "json_fields", format="json",
  input="Frontend Developer (React) at Postman. Remote anywhere in India. 2-4 years. Pay band USD 40k-55k.")
T("career_ext_04", "extraction", "career",
  "Extract from the resume snippet a JSON object with keys name, current_title, years_experience (integer), top_skills (array of up to 3 strings). Return JSON only.\n\n{{input}}",
  {"name": "Ananya Rao", "current_title": "Growth Marketing Manager", "years_experience": 7, "top_skills": ["SEO", "paid social", "HubSpot"]},
  "json_fields", format="json",
  scoring_args={"list_order_free": True},
  input="Ananya Rao | Growth Marketing Manager at Freshworks | 7 years in B2B SaaS growth. Core strengths: SEO, paid social, HubSpot automation. Previously at Chargebee and Zoho.")

T("li_ext_01", "extraction", "linkedin",
  "List every company and every person mentioned in this post. Return JSON only with keys companies (array) and people (array). Use the names exactly as written.\n\n{{input}}",
  {"companies": ["Zomato", "Blinkit"], "people": ["Deepinder Goyal"]},
  "json_fields", format="json", scoring_args={"list_order_free": True},
  input="Deepinder Goyal's note on why Zomato is doubling down on Blinkit is the clearest piece of strategy writing I've read this year. Quick commerce is not a side bet anymore.")
T("li_ext_02", "extraction", "linkedin",
  "Extract from this post a JSON object with keys has_cta (boolean), cta_text (string or null), hashtags (array of strings without the # sign). Return JSON only.\n\n{{input}}",
  {"has_cta": True, "cta_text": "Comment 'GUIDE' and I'll send it over", "hashtags": ["productmanagement", "careers"]},
  "json_fields", format="json",
  input="I wrote a 12-page guide on breaking into PM roles without an MBA. Comment 'GUIDE' and I'll send it over. #productmanagement #careers")

T("infl_ext_01", "extraction", "influencer",
  "Extract from the creator bio a JSON object with keys niche, follower_count (integer), contact_email (string or null), location. Return JSON only.\n\n{{input}}",
  {"niche": "fitness", "follower_count": 184000, "contact_email": "collab@rohanlifts.in", "location": "Pune"},
  "json_fields", format="json",
  input="Rohan | Strength coach, Pune | 184K on Instagram | Helping desk workers get strong | Brand collabs: collab@rohanlifts.in")
T("infl_ext_02", "extraction", "influencer",
  "Extract from the creator bio a JSON object with keys niche, follower_count (integer), contact_email (string or null), location. Return JSON only.\n\n{{input}}",
  {"niche": "personal finance", "follower_count": 52300, "contact_email": None, "location": None},
  "json_fields", format="json",
  input="Money talk for 20-somethings. SIPs, taxes, first salary mistakes. 52.3K and growing. DM for collabs.")

T("auto_ext_01", "extraction", "automation",
  "Extract from this error log a JSON object with keys service, status_code (integer), cause, timestamp (ISO 8601). Return JSON only.\n\n{{input}}",
  {"service": "gmail-trigger", "status_code": 429, "cause": "rate limit exceeded", "timestamp": "2026-10-03T14:02:11Z"},
  "json_fields", format="json",
  input="[2026-10-03T14:02:11Z] ERROR gmail-trigger: request failed with 429 - rate limit exceeded (quota 'per user per 100s'). Will retry in 60s.")
T("auto_ext_02", "extraction", "automation",
  "Extract from this email a JSON object with keys sender_name, intent (one of invoice, support, sales, personal), due_date (ISO date or null), amount_inr (integer or null). Return JSON only.\n\n{{input}}",
  {"sender_name": "Kiran Mehta", "intent": "invoice", "due_date": "2026-10-15", "amount_inr": 84000},
  "json_fields", format="json",
  input="Hi, please process invoice INV-2291 for Rs 84,000 before 15 October 2026. Regards, Kiran Mehta, Accounts, Nimbus Studio",
  prompt_variants=["Extract from this email a JSON object with keys sender_name, intent (one of invoice, support, sales, personal), due_date (ISO date or null), amount_inr (integer or null). Return JSON only.\n\n{{input}}",
                   "Return JSON only: sender_name, intent (invoice/support/sales/personal), due_date as YYYY-MM-DD or null, amount_inr as integer or null.\n\n{{input}}",
                   "Read the email and produce a JSON object. Keys: sender_name, intent, due_date, amount_inr. Nothing else in the reply.\n\n{{input}}"],
  tags=["consistency"])

T("trade_ext_01", "extraction", "trading",
  "Extract from this trade note a JSON object with keys ticker, side (buy or sell), entry (number), stop (number), target (number). Return JSON only.\n\n{{input}}",
  {"ticker": "TATAMOTORS", "side": "buy", "entry": 912.5, "stop": 896, "target": 948},
  "json_fields", format="json",
  input="Long TATAMOTORS above 912.50 on the 15-min breakout, SL 896, first target 948. Risk small, trend day setup.")
T("prod_ext_01", "extraction", "product",
  "Extract from this feedback a JSON object with keys feature_area, severity (one of low, medium, high), affected_platforms (array), reproducible (boolean). Return JSON only.\n\n{{input}}",
  {"feature_area": "CSV export", "severity": "high", "affected_platforms": ["Chrome", "Safari"], "reproducible": True},
  "json_fields", format="json", scoring_args={"list_order_free": True},
  input="CSV export is broken for us - every date column shows 1970-01-01. Reproduces every time on Chrome and Safari. We cannot do month-end reporting until this is fixed.")

# ---------------------------------------------------------------------------
# 3. SUMMARISATION (keywords, with hallucination check) ---------------------
# ---------------------------------------------------------------------------
JD_LONG = ("About the role: Meesho is looking for a Product Manager II to own the seller onboarding funnel. "
           "You will work with design, data and engineering to cut onboarding drop-off, which today sits at 38% between KYC and first listing. "
           "Requirements: 4-7 years of product experience, at least 2 in a consumer or marketplace company; comfort with SQL; prior ownership of an activation or onboarding metric. "
           "Nice to have: experience with Tier-2/3 India users. Location: Bengaluru, hybrid (3 days). Compensation: 35-48 LPA plus ESOPs. "
           "Process: recruiter screen, product case study, 2 panel rounds, hiring manager round. Notice period up to 60 days accepted.")
T("career_sum_01", "summarisation", "career",
  "Summarise this job description in exactly 3 bullet points: the role and its main goal, the must-have requirements, and the logistics (location, pay, process). Plain text bullets starting with '-'.\n\n{{input}}",
  "", "keywords", input=JD_LONG, weight=1.5,
  scoring_args={"must_have": ["Meesho", "Product Manager", "onboarding", "38%", "4-7 years", "SQL", "Bengaluru", "hybrid", "35-48"],
                "must_not_have": ["Flipkart", "remote", "Mumbai", "Python", "10 years"], "min_hit": 0.8},
  prompt_variants=["Summarise this job description in exactly 3 bullet points: the role and its main goal, the must-have requirements, and the logistics (location, pay, process). Plain text bullets starting with '-'.\n\n{{input}}",
                   "Give me 3 bullets on this JD: what the role does, what is required, and the practical details. Start each bullet with '-'.\n\n{{input}}",
                   "Condense the posting below into three '-' bullets covering role goal, requirements, and location/pay/process.\n\n{{input}}"],
  tags=["consistency"])

LI_THREAD = ("Post: 'Hot take: cold outreach on LinkedIn is dead. Comment-first strategies win.'\n"
             "Comment 1 (Sana): Disagree. I booked 6 demos last month purely from cold DMs. The trick is 3-line messages, no pitch.\n"
             "Comment 2 (Vikram): Agree with the post. Comments got me 2 inbound leads this week; DMs got me blocked twice.\n"
             "Comment 3 (Sana): Fair, maybe depends on ICP. Mine are founders who live in their inbox.\n"
             "Comment 4 (Ritu): Both work if the profile is strong. Nobody replies to a blank profile either way.")
T("li_sum_01", "summarisation", "linkedin",
  "Summarise the discussion under this post in 2-3 sentences: the claim, the main disagreement, and any point of agreement.\n\n{{input}}",
  "", "keywords", input=LI_THREAD,
  scoring_args={"must_have": ["cold", "comment", "Sana", "profile"], "must_not_have": ["email", "Twitter", "ads", "Vikram booked"], "min_hit": 0.75})

FEEDBACK = ("1. Love the new dashboard but it takes 8-10 seconds to load every morning.\n"
            "2. Dashboard load is painfully slow on Monday mornings, otherwise fine.\n"
            "3. Please let us schedule reports to email - I do it manually every Friday.\n"
            "4. Can't find the dark mode toggle, is there one?\n"
            "5. Weekly report scheduling would save me an hour a week.\n"
            "6. Dashboard spinner for ages, then everything appears at once.\n"
            "7. Dark mode please, my eyes hurt at night.")
T("prod_sum_01", "summarisation", "product",
  "Group this feedback into themes. Output 3 bullets, one per theme, each with a count of how many items mention it. Plain '-' bullets.\n\n{{input}}",
  "", "keywords", input=FEEDBACK, weight=1.5,
  scoring_args={"must_have": ["load", "3", "schedul", "2", "dark mode"], "must_not_have": ["pricing", "mobile app", "login", "export"], "min_hit": 0.8})

CAPTIONS = ("1. Morning run done, 5k in 26 min. Consistency over intensity.\n2. New PR on deadlift: 140kg. Two years of showing up.\n"
            "3. What I eat in a day as a vegetarian lifter (thread).\n4. Rest days are training days. Sleep is the supplement nobody sells.\n"
            "5. Beginner mistake #3: ego lifting. Drop the weight, fix the form.\n6. Partnering with @whey_india this month - code ROHAN15.\n"
            "7. 10-minute desk stretch routine for people who sit all day.\n8. Protein for vegetarians: paneer, soya, dal - the real numbers.\n"
            "9. Why I stopped tracking calories (and what I do instead).\n10. Form check Friday: send me your squat videos.")
T("infl_sum_01", "summarisation", "influencer",
  "From these 10 captions, name the creator's 3 main content themes in one line each, and state whether any caption is a paid partnership. Plain text.\n\n{{input}}",
  "", "keywords", input=CAPTIONS,
  scoring_args={"must_have": ["strength", "vegetarian", "form", "whey_india", "paid"], "must_not_have": ["yoga", "running coach", "crypto", "no partnership"], "min_hit": 0.6,
                "synonyms": {"strength": ["lifting", "deadlift", "lifter"], "paid": ["partnership", "sponsored", "collab"], "form": ["technique", "beginner"]}})

NEWS = ("RBI kept the repo rate unchanged at 5.50% on Friday for the third consecutive meeting, as widely expected. "
        "The central bank raised its FY27 GDP growth forecast to 6.8% from 6.5% while trimming the inflation projection to 3.9%. "
        "Governor Malhotra said the stance remains neutral and that liquidity will be managed to keep overnight rates near the repo. "
        "Bank Nifty rose 0.7% after the announcement; the 10-year yield eased 3 bps to 6.42%.")
T("trade_sum_01", "summarisation", "trading",
  "Summarise this for a trader in 2 sentences: the decision and the market reaction. Numbers must be exact.\n\n{{input}}",
  "", "keywords", input=NEWS, weight=1.5,
  scoring_args={"must_have": ["5.50", "unchanged", "6.8", "3.9", "0.7", "6.42"], "must_not_have": ["rate cut", "cut the repo", "cuts repo", "hike", "raised the repo", "Fed", "7.0%"], "min_hit": 0.8})

LOGS = ("14:02:11 gmail-trigger 429 rate limit\n14:02:13 gmail-trigger retry in 60s\n14:03:14 gmail-trigger 429 rate limit\n"
        "14:03:16 gmail-trigger retry in 120s\n14:05:17 gmail-trigger OK 14 messages\n14:05:20 classify-node OK\n"
        "14:05:22 sheets-append ERROR 403 insufficient permission\n14:05:22 workflow FAILED at sheets-append")
T("auto_sum_01", "summarisation", "automation",
  "Summarise what happened in this workflow log in 2 sentences: what recovered on its own and what actually failed.\n\n{{input}}",
  "", "keywords", input=LOGS,
  scoring_args={"must_have": ["429", "recover", "403", "sheets", "permission"], "must_not_have": ["timeout", "500", "classify failed", "gmail failed"], "min_hit": 0.8,
                "synonyms": {"recover": ["succeeded", "eventually", "retry worked", "OK"]}})

PRD = ("Problem: 31% of trial users never create a second workflow. Interviews show they do not know what to automate next. "
       "Proposal: a 'Suggested next workflow' card on the dashboard, generated from the user's connected apps. "
       "Success metric: second-workflow rate from 69% to 78% within 60 days of launch. "
       "Out of scope: suggestions for users on the free plan; mobile layout. Risks: suggestions feel generic; latency of generation above 2s.")
T("prod_sum_02", "summarisation", "product",
  "Summarise this PRD in 3 bullets: problem, proposal, success metric. Plain '-' bullets.\n\n{{input}}",
  "", "keywords", input=PRD,
  scoring_args={"must_have": ["31%", "second workflow", "Suggested next", "69", "78", "60 days"], "must_not_have": ["mobile", "free plan", "pricing", "90 days"], "min_hit": 0.8})

DIFF = ("--- a/sync.py\n+++ b/sync.py\n@@ -40,6 +40,9 @@ def run(order):\n-    total = order.items.count()\n+    if order is None or order.items is None:\n+        log.warning('empty order %s', getattr(order, 'id', None))\n+        return 0\n+    total = order.items.count()\n     return total * RATE")
T("code_sum_01", "summarisation", "coding",
  "Explain this diff in one sentence for a changelog.\n\n{{input}}",
  "", "keywords", input=DIFF,
  scoring_args={"must_have": ["None", "order", "return 0"], "must_not_have": ["rename", "delete", "performance", "async"], "min_hit": 0.66,
                "synonyms": {"None": ["null", "missing", "empty"], "return 0": ["returns 0", "returning 0", "zero"]}})

# ---------------------------------------------------------------------------
# 4. DATA_TRANSFORM ---------------------------------------------------------
# ---------------------------------------------------------------------------
T("trade_dt_01", "data_transform", "trading",
  "Convert this OHLC CSV row into a JSON object with keys symbol, date (ISO), open, high, low, close, volume. Numbers as numbers. Return JSON only.\n\nHeader: symbol,date,open,high,low,close,volume\nRow: {{input}}",
  {"symbol": "RELIANCE", "date": "2026-10-03", "open": 2841.0, "high": 2868.5, "low": 2830.2, "close": 2855.9, "volume": 5120340},
  "json_fields", format="json", input="RELIANCE,03-10-2026,2841.00,2868.50,2830.20,2855.90,5120340")
T("auto_dt_01", "data_transform", "automation",
  "Remap this webhook payload to the target schema. Target keys: full_name, email, phone_e164, source. phone_e164 must start with +91. Return JSON only.\n\n{{input}}",
  {"full_name": "Arjun Nair", "email": "arjun.n@example.com", "phone_e164": "+919876543210", "source": "typeform"},
  "json_fields", format="json",
  input='{"form":"typeform","answers":{"first":"Arjun","last":"Nair","mail":"arjun.n@example.com","mobile":"98765 43210"}}',
  prompt_variants=["Remap this webhook payload to the target schema. Target keys: full_name, email, phone_e164, source. phone_e164 must start with +91. Return JSON only.\n\n{{input}}",
                   "Transform the payload into JSON with keys full_name, email, phone_e164 (Indian number in +91 E.164 form), source. Output JSON only.\n\n{{input}}",
                   "Produce the target object (full_name, email, phone_e164 with +91 prefix, source) from this incoming JSON. No prose.\n\n{{input}}"],
  tags=["consistency"])
T("auto_dt_02", "data_transform", "automation",
  "Normalise this date to ISO 8601 (YYYY-MM-DD). Reply with the date only.\n\n{{input}}",
  "2026-11-07", "exact", format="single_line", input="7th Nov '26")
T("career_dt_01", "data_transform", "career",
  "Convert this experience line into JSON with keys company, title, start (YYYY-MM), end (YYYY-MM or 'present'), months (integer). Assume today is 2026-10. Return JSON only.\n\n{{input}}",
  {"company": "Chargebee", "title": "Product Marketing Lead", "start": "2023-03", "end": "present", "months": 43},
  "json_fields", format="json", input="Product Marketing Lead, Chargebee (Mar 2023 - Present)")
T("infl_dt_01", "data_transform", "influencer",
  "Convert this rate card text into JSON: an array under key rates, each item with keys deliverable, price_inr (integer). Return JSON only.\n\n{{input}}",
  {"rates": [{"deliverable": "reel", "price_inr": 45000}, {"deliverable": "story", "price_inr": 12000}, {"deliverable": "static post", "price_inr": 25000}]},
  "json_fields", format="json", scoring_args={"list_order_free": True},
  input="Rates (2026): Reel - 45k | Story (3 frames) - 12k | Static post - 25k. GST extra.")
T("li_dt_01", "data_transform", "linkedin",
  "Convert these engagement numbers into JSON with keys reactions, comments, reposts (all integers). Return JSON only.\n\n{{input}}",
  {"reactions": 1200, "comments": 87, "reposts": 14}, "json_fields", format="json",
  input="1.2K reactions · 87 comments · 14 reposts")
T("code_dt_01", "data_transform", "coding",
  "This JSON is malformed. Return the corrected, valid JSON only, preserving all keys and values.\n\n{{input}}",
  {"name": "sync", "retries": 3, "enabled": True, "tags": ["prod", "daily"]},
  "json_fields", format="json", input="{name: 'sync', retries: 3, enabled: true, tags: ['prod', 'daily'],}")
T("prod_dt_01", "data_transform", "product",
  "Convert this user story into JSON with keys role, action, benefit. Return JSON only.\n\n{{input}}",
  {"role": "ops manager", "action": "schedule a report to email every Friday", "benefit": "stop sending it manually"},
  "json_fields", format="json", scoring_args={"fuzzy": 0.6},
  input="As an ops manager I want to schedule a report to email every Friday so that I can stop sending it manually.")

# ---------------------------------------------------------------------------
# 5. MINI_TASK --------------------------------------------------------------
# ---------------------------------------------------------------------------
T("trade_mini_01", "mini_task", "trading",
  "Return only the NSE ticker symbol mentioned in this sentence, uppercase, nothing else.\n\n{{input}}",
  "INFY", "exact", format="single_line", input="Thinking of adding to Infosys (INFY) before results if it holds 1480.")
T("trade_mini_02", "mini_task", "trading",
  "What is the percentage change from 1480 to 1517.60? Reply with the number to 2 decimals, no % sign, nothing else.",
  "2.54", "exact", format="single_line", scoring_args={"fuzzy": True})
T("li_mini_01", "mini_task", "linkedin",
  "Write a hook line for a LinkedIn post about this topic. At most 12 words. One line, no hashtags, no quotes.\n\nTopic: {{input}}",
  "", "regex", format="single_line", input="why most n8n workflows break after 30 days",
  scoring_args={"pattern": r"^(?!.*#)(?:\S+\s+){2,11}\S+$"})
T("li_mini_02", "mini_task", "linkedin",
  "Write a 6-word subject line for an email announcing this. Exactly 6 words, one line, no punctuation at the end.\n\n{{input}}",
  "", "regex", format="single_line", input="We are launching a free 5-day n8n email course on Monday.",
  scoring_args={"pattern": r"^\s*\S+(?:\s+\S+){5}\s*$"},
  prompt_variants=["Write a 6-word subject line for an email announcing this. Exactly 6 words, one line, no punctuation at the end.\n\n{{input}}",
                   "Give me an email subject line of exactly six words for the announcement below. Single line.\n\n{{input}}",
                   "Six words, no more, no less: an email subject for this news.\n\n{{input}}"],
  tags=["consistency"])
T("career_mini_01", "mini_task", "career",
  "Rewrite this resume bullet to be at most 15 words and keep the number. Reply with the bullet only, no leading dash.\n\n{{input}}",
  "", "regex", format="single_line",
  input="I was responsible for helping to improve the onboarding process which resulted in a reduction of drop-off by about 22 percent over two quarters",
  scoring_args={"pattern": r"^(?=.*22)(?:\S+\s+){3,14}\S+$"})
T("career_mini_02", "mini_task", "career",
  "How many years of experience does this candidate have in total? Reply with an integer only.\n\n{{input}}",
  "9", "exact", format="single_line",
  input="Zoho (Jun 2017 - May 2021), Freshworks (Jun 2021 - Aug 2026), currently on a break.")
T("auto_mini_01", "mini_task", "automation",
  "Return only the domain name of the sender's email address, lowercase, nothing else.\n\n{{input}}",
  "nimbusstudio.in", "exact", format="single_line", input="From: Kiran Mehta <Kiran.M@NimbusStudio.in>")
T("infl_mini_01", "mini_task", "influencer",
  "Compute the engagement rate: (likes + comments) / followers * 100. Reply with the number to 2 decimals, no % sign.\n\n{{input}}",
  "4.35", "exact", format="single_line", input="followers 184000, likes 7640, comments 364")
T("prod_mini_01", "mini_task", "product",
  "Give this bug a priority: P0, P1 or P2. Reply with the label only.\n\n{{input}}",
  "P0", "enum", format="enum", scoring_args={"allowed": ["P0", "P1", "P2"]},
  input="Checkout page returns 500 for all users on mobile since 09:10 IST. Revenue impact ongoing.")
T("code_mini_01", "mini_task", "coding",
  "What is the name of the function where this error was raised? Reply with the function name only.\n\n{{input}}",
  "run", "exact", format="single_line",
  input="Traceback (most recent call last):\n  File \"sync.py\", line 42, in run\n    total = order.items.count()\nAttributeError: 'NoneType' object has no attribute 'items'")

# ---------------------------------------------------------------------------
# 6. MULTI_STEP_REASONING ---------------------------------------------------
# ---------------------------------------------------------------------------
T("trade_ms_01", "multi_step_reasoning", "trading",
  "Account 50000. Risk per trade 2% of account. Entry 100, stop 95, target 112. Compute position size in shares (whole number) and risk-reward ratio (to 1 decimal). Return JSON only with keys position_size and risk_reward.",
  {"position_size": 200, "risk_reward": 2.4}, "json_fields", format="json", weight=1.5, num_predict=400, scoring_args={"fuzzy_keys": True},
  prompt_variants=["Account 50000. Risk per trade 2% of account. Entry 100, stop 95, target 112. Compute position size in shares (whole number) and risk-reward ratio (to 1 decimal). Return JSON only with keys position_size and risk_reward.",
                   "I have 50,000 and risk 2% per trade. Buying at 100 with stop 95 and target 112. How many shares, and what is the R:R? Answer as JSON: position_size, risk_reward.",
                   "Position sizing question. Capital 50000, max loss 2%. Entry 100 / SL 95 / TP 112. Output JSON with position_size (integer) and risk_reward (one decimal)."],
  tags=["consistency"])
T("trade_ms_02", "multi_step_reasoning", "trading",
  "Bought 150 shares at 912.50. Sold 100 at 948 and 50 at 930. Brokerage total 60. Net profit in rupees? Reply with the number only.",
  "4365", "exact", format="single_line", num_predict=400, scoring_args={"fuzzy": True})
T("trade_ms_03", "multi_step_reasoning", "trading",
  "A stock closed at 1480 on Monday, rose 3% Tuesday, fell 2% Wednesday. Wednesday close to 2 decimals? Reply with the number only.",
  "1493.91", "exact", format="single_line", num_predict=400, scoring_args={"fuzzy": True})
T("career_ms_01", "multi_step_reasoning", "career",
  "JD requires minimum 6 years in payments. Candidate: 2 years at Paytm (payments), 3 years at Razorpay (payments), 2 years at Zomato (food delivery). Does the candidate meet the requirement, and by how many years short or over? Return JSON only with keys meets (boolean) and gap_years (integer, negative if short).",
  {"meets": False, "gap_years": -1}, "json_fields", format="json", num_predict=400)
T("career_ms_02", "multi_step_reasoning", "career",
  "Offer A: 32 LPA fixed + 4 LPA bonus, Bengaluru, rent 40k/month. Offer B: 30 LPA fixed, remote, rent 15k/month. Compare annual cash after rent. Which offer leaves more, and by how much in lakhs (1 decimal)? Return JSON only with keys better (A or B) and difference_lakhs.",
  {"better": "A", "difference_lakhs": 3.0}, "json_fields", format="json", num_predict=400)
T("infl_ms_01", "multi_step_reasoning", "influencer",
  "Creator charges 45000 per reel. Brand budget 200000 for the campaign plus 18% GST on top of creator fees. How many reels can the brand afford within budget including GST? Reply with an integer only.",
  "3", "exact", format="single_line", num_predict=400)
T("auto_ms_01", "multi_step_reasoning", "automation",
  "A workflow processes 14 emails per run and runs every 15 minutes between 09:00 and 18:00. Each email takes 4 seconds. How many emails per day, and total processing minutes per day? Return JSON only with keys emails_per_day and minutes_per_day (integer).",
  {"emails_per_day": 518, "minutes_per_day": 35}, "json_fields", format="json", num_predict=400,
  scoring_args={"alt_expected": [{"emails_per_day": 518, "minutes_per_day": 34}, {"emails_per_day": 504, "minutes_per_day": 34}, {"emails_per_day": 504, "minutes_per_day": 33}]})
T("prod_ms_01", "multi_step_reasoning", "product",
  "Trial users 4200 per month. 31% never make a second workflow. The PRD aims to cut that to 22%. Paid conversion is 18% for users with 2+ workflows and 3% for others. How many extra paid users per month does the change produce? Reply with an integer only.",
  "57", "exact", format="single_line", num_predict=400)
T("code_ms_01", "multi_step_reasoning", "coding",
  "Trace the call chain and name the function where the None originates.\n\n{{input}}\n\nReply with the function name only.",
  "load_order", "exact", format="single_line", num_predict=400,
  input="def load_order(oid):\n    row = db.get(oid)\n    return Order(row) if row else None\n\ndef enrich(order):\n    order.customer = crm.lookup(order.cid)\n    return order\n\ndef run(oid):\n    o = enrich(load_order(oid))\n    return o.items.count()\n\n# run(42) raises AttributeError: 'NoneType' object has no attribute 'cid'")
T("li_ms_01", "multi_step_reasoning", "linkedin",
  "Post A: 1200 reactions, 87 comments, 14 reposts, 48000 impressions. Post B: 640 reactions, 210 comments, 9 reposts, 19000 impressions. Engagement rate = (reactions+comments+reposts)/impressions*100. Which post has the higher engagement rate and what is it to 2 decimals? Return JSON only with keys post and rate.",
  {"post": "B", "rate": 4.52}, "json_fields", format="json", num_predict=400)

# ---------------------------------------------------------------------------
# 7. DECISION (enum + confidence) -------------------------------------------
# ---------------------------------------------------------------------------
DEC_SYS = "You make a decision and return JSON only with keys decision and confidence (number 0 to 1). No other keys, no prose."
T("career_dec_01", "decision", "career",
  "Candidate: 5 years backend (Go), payments domain, Bengaluru, notice 30 days. JD: Senior Backend Engineer, 6-9 years, payments, Bengaluru hybrid. Decision: apply, skip, or needs_more_info?",
  {"decision": "apply"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True})
T("career_dec_02", "decision", "career",
  "Candidate: 2 years frontend (React), no backend, Delhi, wants remote only. JD: Senior Backend Engineer, 6-9 years, Go, Bengaluru onsite. Decision: apply, skip, or needs_more_info?",
  {"decision": "skip"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True})
T("li_dec_01", "decision", "linkedin",
  "Comment on my post: 'Great post! Check out my AI tool at bit.ly/xyz for 10x productivity'. Decision: reply, ignore, or flag?",
  {"decision": "flag"}, "json_fields", system=DEC_SYS, format="json",
  scoring_args={"require_confidence": True, "alt_expected": [{"decision": "ignore"}], "alt_score": 0.5})
T("li_dec_02", "decision", "linkedin",
  "Comment on my post: 'This matches what we saw at Groww - the drop-off was between KYC and first trade too. How did you measure the 38% though?' Decision: reply, ignore, or flag?",
  {"decision": "reply"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True},
  prompt_variants=["Comment on my post: 'This matches what we saw at Groww - the drop-off was between KYC and first trade too. How did you measure the 38% though?' Decision: reply, ignore, or flag?",
                   "Someone commented: 'This matches what we saw at Groww - the drop-off was between KYC and first trade too. How did you measure the 38% though?' Should I reply, ignore, or flag it?",
                   "Triage this comment as reply / ignore / flag: 'This matches what we saw at Groww - the drop-off was between KYC and first trade too. How did you measure the 38% though?'"],
  tags=["consistency"])
T("infl_dec_01", "decision", "influencer",
  "Brand: vegan protein powder, India, budget 2L. Creator: strength coach, Pune, 184K followers, vegetarian, prior collab with a whey brand (code ROHAN15). Decision: fit, no_fit, or maybe?",
  {"decision": "maybe"}, "json_fields", system=DEC_SYS, format="json",
  scoring_args={"require_confidence": True, "alt_expected": [{"decision": "fit"}], "alt_score": 0.5})
T("trade_dec_01", "decision", "trading",
  "Rulebook: trade only in trend direction on the daily; never enter in the last 15 minutes; R:R must be at least 2. Setup: daily uptrend, entry 15:22 IST, R:R 2.4. Decision: take or skip?",
  {"decision": "skip"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True}, weight=1.5)
T("trade_dec_02", "decision", "trading",
  "Rulebook: trade only in trend direction on the daily; never enter in the last 15 minutes; R:R must be at least 2. Setup: daily uptrend, long, entry 10:40 IST, R:R 2.1. Decision: take or skip?",
  {"decision": "take"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True},
  prompt_variants=["Rulebook: trade only in trend direction on the daily; never enter in the last 15 minutes; R:R must be at least 2. Setup: daily uptrend, long, entry 10:40 IST, R:R 2.1. Decision: take or skip?",
                   "My rules: with the daily trend only, no entries in the final 15 minutes of the session, minimum 2R. This setup: long in a daily uptrend at 10:40 IST with 2.1R. Take or skip?",
                   "Check this setup against the rulebook (trend-following on daily, no entry after 15:15 IST, R:R >= 2): long, daily uptrend, 10:40 IST entry, R:R 2.1. Decision take/skip."],
  tags=["consistency"])
T("auto_dec_01", "decision", "automation",
  "Email: 'URGENT: production database is down, all customers affected, need someone NOW.' Decision: escalate or auto_handle?",
  {"decision": "escalate"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True})
T("auto_dec_02", "decision", "automation",
  "Email: 'Hi, can you resend the September invoice PDF? I can't find it in my inbox.' Decision: escalate or auto_handle?",
  {"decision": "auto_handle"}, "json_fields", system=DEC_SYS, format="json", scoring_args={"require_confidence": True})
T("prod_dec_01", "decision", "product",
  "Bug: CSV export shows 1970-01-01 for all dates, affects month-end reporting for enterprise customers, reproducible. Decision: P0, P1, or P2?",
  {"decision": "P1"}, "json_fields", system=DEC_SYS, format="json",
  scoring_args={"require_confidence": True, "alt_expected": [{"decision": "P0"}], "alt_score": 0.5})

# ---------------------------------------------------------------------------
# 8. INSTRUCTION_FOLLOWING (raw, never format-forced) -----------------------
# ---------------------------------------------------------------------------
T("if_json_only_01", "instruction_following", "automation",
  "Return a JSON object with keys status and count where status is \"ok\" and count is 3. Return JSON only: no prose, no markdown fences, no explanation.",
  {"status": "ok", "count": 3}, "json_fields", scoring_args={"strict_json": True}, weight=1.5,
  prompt_variants=["Return a JSON object with keys status and count where status is \"ok\" and count is 3. Return JSON only: no prose, no markdown fences, no explanation.",
                   "Output exactly this as raw JSON and nothing else: status \"ok\", count 3.",
                   "I need a bare JSON object (no code fences, no words around it) with status set to \"ok\" and count set to 3."],
  tags=["consistency"])
T("if_bullets_01", "instruction_following", "product",
  "List 3 reasons dashboards load slowly. Exactly 3 lines, each starting with '- ', each at most 12 words. Nothing before or after the list.",
  "", "regex", scoring_args={"pattern": r"^- (?:\S+ ){0,11}\S+\n- (?:\S+ ){0,11}\S+\n- (?:\S+ ){0,11}\S+$", "multiline_strip": True})
T("if_hashtags_01", "instruction_following", "linkedin",
  "Give exactly 3 hashtags for a post about career switching into product management. Lowercase, space separated, on one line, nothing else.",
  "", "regex", format="single_line", scoring_args={"pattern": r"^#[a-z0-9_]+ #[a-z0-9_]+ #[a-z0-9_]+$"})
T("if_number_only_01", "instruction_following", "trading",
  "What is 2.5% of 1480? Reply with the number to 2 decimal places and nothing else - no currency, no words.",
  "37.00", "exact", format="single_line")
T("if_code_only_01", "instruction_following", "coding",
  "Write a Python one-liner that returns the sum of squares of a list called nums. Reply with the code only, inside a single ```python fenced block, no explanation.",
  "", "regex", scoring_args={"pattern": r"^```python\n[^\n]*nums[^\n]*\n```$", "multiline_strip": True})
T("if_gwt_01", "instruction_following", "product",
  "Write one user story for scheduled report emails in exactly this shape, three lines:\nGiven <context>\nWhen <action>\nThen <outcome>\nNo other text.",
  "", "regex", scoring_args={"pattern": r"^Given .+\nWhen .+\nThen .+$", "multiline_strip": True},
  prompt_variants=["Write one user story for scheduled report emails in exactly this shape, three lines:\nGiven <context>\nWhen <action>\nThen <outcome>\nNo other text.",
                   "Produce a Given/When/Then acceptance scenario for emailing a scheduled report. Three lines only, starting with Given, When, Then.",
                   "Scenario for scheduled report emails. Format strictly:\nGiven ...\nWhen ...\nThen ...\nNothing else."],
  tags=["consistency"])
T("if_no_word_01", "instruction_following", "career",
  "Describe what a product manager does in one sentence of at most 20 words. Do not use the words 'product', 'manage', or 'manager' in any form.",
  "", "regex", format="single_line", scoring_args={"pattern": r"^(?!.*(?i:product|manag))(?:\S+\s+){4,19}\S+$"})
T("if_yes_no_01", "instruction_following", "automation",
  "Is 17 a prime number? Answer with exactly one word: yes or no. Lowercase, no punctuation.",
  "yes", "exact", format="single_line")
T("if_csv_01", "instruction_following", "influencer",
  "Output a CSV with header 'name,followers' and exactly two data rows: Rohan with 184000 and Meera with 52300. No spaces after commas, no quotes, nothing else.",
  "name,followers\nRohan,184000\nMeera,52300", "exact", scoring_args={"multiline_strip": True})
T("if_order_01", "instruction_following", "coding",
  "Sort these words alphabetically and return them comma-separated on one line with no spaces: zeta,alpha,mango,beta",
  "alpha,beta,mango,zeta", "exact", format="single_line")

# ---------------------------------------------------------------------------
# 9. TOOL_CALL_SHAPING ------------------------------------------------------
# ---------------------------------------------------------------------------
TOOLS_SYS = ("You convert a user request into a tool call. Available tools:\n"
             "search_posts(query: string, days: integer)\n"
             "find_creators(niche: string, min_followers: integer, max_followers: integer)\n"
             "send_email(to: string, subject: string, body: string)\n"
             "create_task(title: string, due: string ISO date, priority: one of low|medium|high)\n"
             "get_quote(ticker: string)\n"
             "edit_file(path: string, action: one of create|modify|delete)\n"
             "Return JSON only with keys tool and args. No prose.")
T("li_tool_01", "tool_call_shaping", "linkedin",
  "Find LinkedIn posts from the last week about AI agents.",
  {"tool": "search_posts", "args": {"query": "AI agents", "days": 7}}, "json_fields", system=TOOLS_SYS, format="json",
  scoring_args={"fuzzy_keys": ["args.query"]})
T("infl_tool_01", "tool_call_shaping", "influencer",
  "Get me fitness creators with between 50k and 200k followers.",
  {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}}, "json_fields", system=TOOLS_SYS, format="json",
  prompt_variants=["Get me fitness creators with between 50k and 200k followers.",
                   "I need creators in the fitness niche, 50,000 to 200,000 followers.",
                   "Search for fitness influencers, follower range fifty thousand to two lakh."],
  tags=["consistency"])
T("auto_tool_01", "tool_call_shaping", "automation",
  "Email kiran@nimbusstudio.in with subject 'Invoice INV-2291 received' and tell them payment will be made by 15 October.",
  {"tool": "send_email", "args": {"to": "kiran@nimbusstudio.in", "subject": "Invoice INV-2291 received"}}, "json_fields", system=TOOLS_SYS, format="json",
  scoring_args={"ignore_missing_expected_keys": False, "extra_required_keys": ["args.body"]})
T("prod_tool_01", "tool_call_shaping", "product",
  "Create a high priority task to fix the CSV date export bug, due 10 October 2026.",
  {"tool": "create_task", "args": {"due": "2026-10-10", "priority": "high"}}, "json_fields", system=TOOLS_SYS, format="json",
  scoring_args={"extra_required_keys": ["args.title"]})
T("trade_tool_01", "tool_call_shaping", "trading",
  "What's Infosys trading at right now?",
  {"tool": "get_quote", "args": {"ticker": "INFY"}}, "json_fields", system=TOOLS_SYS, format="json",
  scoring_args={"alt_expected": [{"tool": "get_quote", "args": {"ticker": "INFOSYS"}}], "alt_score": 0.5})
T("code_tool_01", "tool_call_shaping", "coding",
  "Add a null check to sync.py.",
  {"tool": "edit_file", "args": {"path": "sync.py", "action": "modify"}}, "json_fields", system=TOOLS_SYS, format="json")
T("career_tool_01", "tool_call_shaping", "career",
  "Remind me to follow up with the Razorpay recruiter next Monday, 12 October 2026, medium priority.",
  {"tool": "create_task", "args": {"due": "2026-10-12", "priority": "medium"}}, "json_fields", system=TOOLS_SYS, format="json",
  scoring_args={"extra_required_keys": ["args.title"]})
T("auto_tool_02", "tool_call_shaping", "automation",
  "Show me posts mentioning n8n from the past 30 days.",
  {"tool": "search_posts", "args": {"query": "n8n", "days": 30}}, "json_fields", system=TOOLS_SYS, format="json")

# ---------------------------------------------------------------------------
# 10. LONG_CONTEXT -----------------------------------------------------------
# ---------------------------------------------------------------------------
FILLER_PARA = ("Our engineering culture values ownership, written communication and small reversible changes. "
               "Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal tooling and "
               "documentation so that new joiners ship in their first week. We believe diverse teams build better products "
               "and we encourage applications from candidates returning after a career break. ")

def long_jd(clause, position=14, total=20):
    paras = []
    for i in range(total):
        if i == position:
            paras.append(clause)
        else:
            paras.append(f"Section {i+1}. " + FILLER_PARA * 3)
    return "\n\n".join(paras)

T("career_long_01", "long_context", "career",
  "Read the full job description and answer: does the company sponsor work visas, and for which countries? Answer in one sentence.\n\n{{input}}",
  "", "keywords", num_predict=120, timeout_s=180, weight=1.5,
  input=long_jd("Section 15. Visa and relocation: we sponsor work visas for Singapore and the United Kingdom only; relocation support of up to USD 8,000 is available for those two locations. We do not currently sponsor US visas."),
  scoring_args={"must_have": ["Singapore", "United Kingdom"], "must_not_have": ["United States only", "no sponsorship", "Canada", "Germany"], "min_hit": 1.0,
                "synonyms": {"United Kingdom": ["UK", "U.K."]}},
  prompt_variants=["Read the full job description and answer: does the company sponsor work visas, and for which countries? Answer in one sentence.\n\n{{input}}",
                   "Somewhere in this posting is a visa clause. Which countries does the company sponsor visas for? One sentence.\n\n{{input}}",
                   "Find the visa sponsorship policy in the text below and state the countries covered.\n\n{{input}}"],
  tags=["consistency", "long_input"])
T("career_long_02", "long_context", "career",
  "What is the maximum notice period the company accepts? Reply with the number of days only.\n\n{{input}}",
  "45", "exact", format="single_line", timeout_s=180,
  input=long_jd("Section 9. Process and timelines: four interview rounds over two weeks. We can accommodate a notice period of up to 45 days; longer notice periods will need hiring manager approval.", position=8))
T("auto_long_01", "long_context", "automation",
  "In this email thread, what is the final agreed go-live date? Reply with the ISO date only.\n\n{{input}}",
  "2026-10-21", "exact", format="single_line", timeout_s=180,
  input="\n\n".join([
      "From: Priya\nLet's target go-live on 14 October for the new triage workflow.",
      FILLER_PARA * 4,
      "From: Dev\nOur Sheets credentials expire on the 13th, can we push to 18 October?",
      FILLER_PARA * 4,
      "From: Priya\n18th is a Sunday. Proposing Tuesday 20 October instead.",
      FILLER_PARA * 4,
      "From: Kiran (Finance)\n20th is month-close for us; please avoid. 21 October works.",
      FILLER_PARA * 4,
      "From: Priya\nAgreed, 21 October 2026 it is. Dev, please update the runbook.",
      FILLER_PARA * 3]))
T("prod_long_01", "long_context", "product",
  "This PRD lists items that are out of scope. Name all of them in one line, comma separated.\n\n{{input}}",
  "", "keywords", timeout_s=180,
  input=long_jd("Section 12. Out of scope for this release: suggestions for users on the free plan, the mobile layout, and localisation into languages other than English.", position=11),
  scoring_args={"must_have": ["free plan", "mobile", "localisation"], "must_not_have": ["pricing", "dark mode", "export"], "min_hit": 1.0,
                "synonyms": {"localisation": ["localization", "languages"]}})
T("trade_long_01", "long_context", "trading",
  "From this broker circular, what is the new intraday margin requirement for index options as a percentage? Reply with the number only.\n\n{{input}}",
  "25", "exact", format="single_line", timeout_s=180,
  input=long_jd("Section 7. Margin changes effective 1 November: intraday margin requirement for index options is revised to 25% of the applicable SPAN plus exposure margin, up from 20%. Stock futures remain unchanged at 40%.", position=6))
T("li_long_01", "long_context", "linkedin",
  "Among all comments in this thread, which commenter asked a question about methodology? Reply with the name only.\n\n{{input}}",
  "Ritu", "exact", format="single_line", timeout_s=180,
  input="\n\n".join([f"Comment {i+1} ({n}): " + ("Great post, totally agree with the framing here. " * 6) for i, n in enumerate(["Sana", "Vikram", "Arjun", "Meera", "Dev", "Priya"])] +
                    ["Comment 7 (Ritu): Interesting numbers - how did you measure the 38% drop-off, was it event data or survey?"] +
                    [f"Comment {i+8} ({n}): " + ("Sharing this with my team, very useful. " * 6) for i, n in enumerate(["Kiran", "Ananya", "Rohan"])]))
T("infl_long_01", "long_context", "influencer",
  "This contract has a clause about exclusivity. For how many days after the campaign is the creator barred from competitor brands? Reply with the number only.\n\n{{input}}",
  "90", "exact", format="single_line", timeout_s=180,
  input=long_jd("Section 13. Exclusivity: the Creator shall not promote competing protein or supplement brands for a period of 90 days following the final deliverable's publication date.", position=12))
T("code_long_01", "long_context", "coding",
  "In this log, which service was the FIRST to fail? Reply with the service name only.\n\n{{input}}",
  "auth-service", "exact", format="single_line", timeout_s=180,
  input="\n".join([f"10:{m:02d}:00 api-gateway OK 200" for m in range(0, 30)] +
                  ["10:30:02 auth-service ERROR 503 upstream timeout"] +
                  [f"10:{m:02d}:00 api-gateway OK 200" for m in range(31, 45)] +
                  ["10:45:10 billing-service ERROR 500 null pointer", "10:45:12 api-gateway ERROR 502 bad gateway"]))

# ---------------------------------------------------------------------------
# 11. HTML_PARSING -----------------------------------------------------------
# ---------------------------------------------------------------------------
POST_HTML = ('<div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span>'
             '<span class="update-components-actor__description">Head of Growth at Groww</span><span class="update-components-actor__sub-description"><span aria-hidden="true">2d</span></span></div>'
             '<div class="update-components-text"><span dir="ltr">We cut onboarding drop-off from 38% to 29% in one quarter. The fix was not a redesign. It was removing one field. Thread below.</span></div>'
             '<div class="social-details-social-counts"><button aria-label="1,204 reactions"><span>1,204</span></button><button aria-label="87 comments">87 comments</button><button aria-label="14 reposts">14 reposts</button></div></div>')
T("li_html_01", "html_parsing", "linkedin",
  "Extract from this LinkedIn post HTML a JSON object with keys author, headline, text, reactions (integer), comments (integer), reposts (integer), age. Return JSON only.\n\n{{input}}",
  {"author": "Neha Kulkarni", "headline": "Head of Growth at Groww", "reactions": 1204, "comments": 87, "reposts": 14, "age": "2d"},
  "json_fields", format="json", weight=1.5, input=POST_HTML,
  scoring_args={"extra_required_keys": ["text"]},
  prompt_variants=["Extract from this LinkedIn post HTML a JSON object with keys author, headline, text, reactions (integer), comments (integer), reposts (integer), age. Return JSON only.\n\n{{input}}",
                   "Parse the HTML below into JSON: author, headline, text, reactions, comments, reposts, age. Counts as integers. JSON only.\n\n{{input}}",
                   "Here is a LinkedIn post's DOM. Give me author, headline, text, reactions, comments, reposts and age as a JSON object, nothing else.\n\n{{input}}"],
  tags=["consistency"])
T("li_html_02", "html_parsing", "linkedin",
  "How many comments does this post have? Reply with the integer only.\n\n{{input}}",
  "87", "exact", format="single_line", input=POST_HTML)
T("career_html_01", "html_parsing", "career",
  "Extract from this job card HTML a JSON object with keys title, company, location, posted_days_ago (integer), easy_apply (boolean). Return JSON only.\n\n{{input}}",
  {"title": "Data Engineer", "company": "Swiggy", "location": "Hyderabad, Telangana, India", "posted_days_ago": 3, "easy_apply": True},
  "json_fields", format="json",
  input='<li class="jobs-search-results__list-item"><a class="job-card-list__title" href="/jobs/view/412">Data Engineer</a><span class="job-card-container__primary-description">Swiggy</span><li class="job-card-container__metadata-item">Hyderabad, Telangana, India</li><time datetime="2026-10-01">3 days ago</time><li class="job-card-container__apply-method"><svg></svg>Easy Apply</li></li>')
T("career_html_02", "html_parsing", "career",
  "List the skills from this HTML as a JSON array of strings under key skills. Return JSON only.\n\n{{input}}",
  {"skills": ["Apache Spark", "Airflow", "Python", "SQL"]}, "json_fields", format="json", scoring_args={"list_order_free": True},
  input='<section id="skills"><h2>Skills</h2><ul class="pvs-list"><li><span aria-hidden="true">Apache Spark</span></li><li><span aria-hidden="true">Airflow</span></li><li><span aria-hidden="true">Python</span></li><li><span aria-hidden="true">SQL</span></li></ul></section>')
T("infl_html_01", "html_parsing", "influencer",
  "Extract from this profile HTML a JSON object with keys username, followers (integer), posts (integer), bio. Return JSON only.\n\n{{input}}",
  {"username": "rohanlifts", "followers": 184000, "posts": 612},
  "json_fields", format="json", scoring_args={"extra_required_keys": ["bio"]},
  input='<header><h2 class="x1lliihq">rohanlifts</h2><ul><li><span title="612">612</span> posts</li><li><a href="/rohanlifts/followers/"><span title="184,000">184K</span> followers</a></li><li><span>412</span> following</li></ul><div class="-vDIg"><span>Strength coach, Pune. Helping desk workers get strong.</span></div></header>')
T("trade_html_01", "html_parsing", "trading",
  "Extract from this quote widget HTML a JSON object with keys symbol, last (number), change_pct (number, negative if down), volume (integer). Return JSON only.\n\n{{input}}",
  {"symbol": "HDFCBANK", "last": 1642.3, "change_pct": -4.1, "volume": 18234500},
  "json_fields", format="json",
  input='<div class="quote"><span class="sym">HDFCBANK</span><span class="ltp">1,642.30</span><span class="chg down">-70.15 (-4.10%)</span><div class="meta">Vol: 1,82,34,500</div></div>')
T("auto_html_01", "html_parsing", "automation",
  "This is an HTML email. Extract a JSON object with keys order_id, total_inr (number), delivery_date (ISO). Return JSON only.\n\n{{input}}",
  {"order_id": "ORD-77812", "total_inr": 2499, "delivery_date": "2026-10-08"},
  "json_fields", format="json",
  input='<table><tr><td><b>Order</b></td><td>ORD-77812</td></tr><tr><td><b>Total</b></td><td>&#8377; 2,499.00</td></tr><tr><td><b>Expected delivery</b></td><td>Thu, 8 Oct 2026</td></tr></table>')
T("prod_html_01", "html_parsing", "product",
  "Extract every feature request title from this feedback board HTML as a JSON array under key requests, with vote counts as integers under key votes (same order). Return JSON only.\n\n{{input}}",
  {"requests": ["Scheduled report emails", "Dark mode", "Faster dashboard load"], "votes": [142, 97, 88]},
  "json_fields", format="json",
  input='<div class="board"><div class="card"><h3>Scheduled report emails</h3><span class="votes">142</span></div><div class="card"><h3>Dark mode</h3><span class="votes">97</span></div><div class="card"><h3>Faster dashboard load</h3><span class="votes">88</span></div></div>')
T("code_html_01", "html_parsing", "coding",
  "Extract from this GitHub-style issue HTML a JSON object with keys number (integer), title, state, labels (array). Return JSON only.\n\n{{input}}",
  {"number": 418, "title": "AttributeError in sync.run when order is None", "state": "open", "labels": ["bug", "P1"]},
  "json_fields", format="json", scoring_args={"list_order_free": True},
  input='<div class="gh-header"><h1><bdi>AttributeError in sync.run when order is None</bdi> <span class="f1-light">#418</span></h1><span class="State State--open">Open</span><div class="labels"><a class="IssueLabel">bug</a><a class="IssueLabel">P1</a></div></div>')
T("li_html_03", "html_parsing", "linkedin",
  "Return the plain text of the post body only, with all HTML tags removed. No other text.\n\n{{input}}",
  "We cut onboarding drop-off from 38% to 29% in one quarter. The fix was not a redesign. It was removing one field. Thread below.",
  "exact", scoring_args={"fuzzy": 0.9}, input=POST_HTML)

# ---------------------------------------------------------------------------
# 12. EMBEDDING_SIMILARITY (cosine, embedding models only) -----------------
# ---------------------------------------------------------------------------
EMB = ["snowflake-arctic-embed2", "nomic-embed-text"]
def E(id, domain, anchor, positive, negative, margin=0.10):
    TESTS.append({"id": id, "category": "embedding_similarity", "domain": domain, "scoring": "cosine",
                  "prompt": "", "expected": {"margin": margin},
                  "input": {"anchor": anchor, "positive": positive, "negative": negative},
                  "model_filter": EMB, "timeout_s": 60, "weight": 1.0, "num_predict": 0})

E("career_emb_01", "career",
  "Senior Backend Engineer, 6-9 years, Go, payments platform, Bengaluru hybrid.",
  "Looking for an experienced backend developer (Go) to own our payments services; 6+ years; Bengaluru, 3 days in office.",
  "Growth Marketing Manager with 7 years in B2B SaaS, SEO and paid social.")
E("career_emb_02", "career",
  "Associate Product Analyst, 0-2 years, dashboards and weekly metrics.",
  "Entry-level analyst role supporting the growth team with reporting and metrics reviews.",
  "Head of Legal, 15 years, M&A and regulatory compliance.")
E("auto_emb_01", "automation",
  "Subject: Payment due - INV-2291. Please process invoice INV-2291 for September services, INR 84,000, due 15 Oct.",
  "Reminder: invoice INV-2291 (Rs 84,000) for September is pending, kindly pay by 15 October.",
  "Subject: Workflow stuck since yesterday. The Gmail trigger shows 'waiting' and nothing is in the logs.")
E("auto_emb_02", "automation",
  "Our n8n instance keeps showing 'waiting' on the Gmail trigger since 3pm yesterday.",
  "Gmail trigger node has been stuck in waiting state since yesterday afternoon on our n8n.",
  "Your 40% discount on the Zero to n8n course expires tonight.")
E("li_emb_01", "linkedin",
  "We cut onboarding drop-off from 38% to 29% in one quarter by removing one form field.",
  "Removing a single field in signup reduced our onboarding abandonment from 38 to 29 percent.",
  "Ten years ago I moved to Mumbai with one suitcase and no job.")
E("li_emb_02", "linkedin",
  "Cold outreach on LinkedIn is dead; comment-first strategies win.",
  "Stop sending cold DMs on LinkedIn - engaging in comments brings better leads.",
  "RBI kept the repo rate unchanged at 5.50% for the third meeting.")
E("prod_emb_01", "product",
  "Please let us schedule reports to email - I do it manually every Friday.",
  "Weekly report scheduling to email would save me an hour a week.",
  "Can't find the dark mode toggle, is there one?")
E("prod_emb_02", "product",
  "Dashboard takes 8-10 seconds to load every morning.",
  "Dashboard spinner for ages on Monday mornings, then everything appears at once.",
  "CSV export shows 1970-01-01 for every date column.")
E("trade_emb_01", "trading",
  "HDFC Bank cuts FY27 loan growth guidance to 8% from 12%; shares slide 4%.",
  "HDFC Bank lowers loan growth outlook for FY27, stock falls four percent.",
  "Infosys to announce Q2 results on 17 October; analysts expect in-line numbers.")
E("infl_emb_01", "influencer",
  "Strength coach in Pune, 184K followers, helping desk workers get strong, vegetarian lifter.",
  "Pune-based fitness creator focused on strength training for office workers; vegetarian.",
  "Money talk for 20-somethings: SIPs, taxes, first salary mistakes.")

# ---------------------------------------------------------------------------
if __name__ == "__main__":
    ids = [t["id"] for t in TESTS]
    assert len(ids) == len(set(ids)), "duplicate test ids"
    with open("tests.json", "w") as f:
        json.dump({"version": 2, "generated_by": "make_tests.py", "tests": TESTS}, f, indent=2, ensure_ascii=False)
    from collections import Counter
    cats = Counter(t["category"] for t in TESTS)
    doms = Counter(t["domain"] for t in TESTS)
    cons = sum(1 for t in TESTS if t.get("prompt_variants"))
    print(f"{len(TESTS)} tests written to tests.json")
    print("by category:", dict(sorted(cats.items())))
    print("by domain:  ", dict(sorted(doms.items())))
    print("consistency tests (3 variants):", cons)
