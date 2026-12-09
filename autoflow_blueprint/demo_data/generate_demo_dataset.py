#!/usr/bin/env python3
"""
Demo dataset generator for SAL-1 Enquiry Desk (version 1).

What it does
------------
Makes a fake but realistic set of enquiries for one business, so the Enquiry
Desk workflows can be built, tested and shown to a client without real data.

It writes five files into one folder:

  settings.json     The business: services, details to ask for, hours, owners.
  enquiries.json    The enquiries to replay, oldest first. Also enquiries.csv.
  seed_leads.csv    People who already exist in the lead table before the demo.
  expected.json     The right answer for every enquiry. Also expected.csv.
  README.txt        How many enquiries of each kind were made.

Three commands
--------------
  generate   Make a dataset.
  replay     Send the enquiries to a test webhook, one by one.
  score      Compare what the workflows did with expected.json.

Examples
--------
  python3 generate_demo_dataset.py list
  python3 generate_demo_dataset.py generate --industry dental_clinic \
      --business-name "BrightSmile Dental" --city Pune --region india \
      --count 40 --seed 7 --out demo_data/brightsmile
  python3 generate_demo_dataset.py dump-profile law_immigration > my_profile.json
  python3 generate_demo_dataset.py generate --profile-file my_profile.json --out demo_data/custom
  python3 generate_demo_dataset.py replay --dir demo_data/brightsmile \
      --url http://localhost:5678/webhook/ed-test --delay 5 --dry
  python3 generate_demo_dataset.py score --dir demo_data/brightsmile --results results.csv

Safety
------
Every sender address ends in example.com unless --reply-inbox is given.
example.com never delivers mail, so a workflow that sends by mistake reaches
nobody. With --reply-inbox demo@yourdomain.com the senders become
demo+name@yourdomain.com, so every reply lands in your own demo inbox.

Standard library only. Same seed, same output.
"""

import argparse
import csv
import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

VERSION = "1.0"

# --------------------------------------------------------------------------
# Region packs: names, phone shapes, money words.
# --------------------------------------------------------------------------

REGIONS = {
    "india": {
        "first": ["Priya", "Rahul", "Ananya", "Vikram", "Sneha", "Arjun", "Neha", "Karan",
                  "Pooja", "Rohit", "Meera", "Aditya", "Kavya", "Sanjay", "Isha", "Manish"],
        "last": ["Sharma", "Verma", "Iyer", "Patel", "Reddy", "Gupta", "Nair", "Mehta",
                 "Kapoor", "Joshi", "Rao", "Singh", "Desai", "Bose"],
        "phone": lambda r: "+91 9%s %s" % (_digits(r, 4), _digits(r, 5)),
        "money": {"low": "Rs 2 lakh", "mid": "Rs 6 lakh", "high": "Rs 15 lakh"},
        "tz": "Asia/Kolkata",
    },
    "us": {
        "first": ["Emily", "James", "Olivia", "Michael", "Sophia", "Daniel", "Ava", "Ethan",
                  "Grace", "Noah", "Chloe", "Lucas", "Hannah", "Ryan", "Maya", "Tyler"],
        "last": ["Johnson", "Miller", "Davis", "Garcia", "Wilson", "Anderson", "Thomas",
                 "Martinez", "Clark", "Lewis", "Walker", "Young", "Nguyen", "Brooks"],
        # 555-01xx numbers are kept for made-up use and never reach a real phone.
        "phone": lambda r: "+1 (%s) 555-01%s" % (r.choice(["212", "312", "415", "512", "617"]), _digits(r, 2)),
        "money": {"low": "$5,000", "mid": "$15,000", "high": "$40,000"},
        "tz": "America/New_York",
    },
    "uk": {
        "first": ["Oliver", "Amelia", "Harry", "Isla", "George", "Emily", "Jack", "Sophie",
                  "Thomas", "Ella", "Charlie", "Freya", "William", "Poppy", "Aisha", "Imran"],
        "last": ["Smith", "Jones", "Taylor", "Brown", "Williams", "Evans", "Thomas",
                 "Roberts", "Khan", "Walker", "Wright", "Hughes", "Patel", "Clarke"],
        "phone": lambda r: "+44 7%s %s" % (_digits(r, 3), _digits(r, 6)),
        "money": {"low": "GBP 4,000", "mid": "GBP 12,000", "high": "GBP 30,000"},
        "tz": "Europe/London",
    },
    "uae": {
        "first": ["Omar", "Fatima", "Ahmed", "Layla", "Yusuf", "Mariam", "Khalid", "Noor",
                  "Hassan", "Sara", "Rashid", "Aisha", "Priya", "Rahul", "James", "Elena"],
        "last": ["Al Mansoori", "Khan", "Haddad", "Rahman", "Al Farsi", "Nair", "Malik",
                 "Suleiman", "Qureshi", "Fernandes", "Aziz", "Saleh", "Menon", "Carter"],
        "phone": lambda r: "+971 5%s %s %s" % (r.choice("0245688"), _digits(r, 3), _digits(r, 4)),
        "money": {"low": "AED 20,000", "mid": "AED 60,000", "high": "AED 150,000"},
        "tz": "Asia/Dubai",
    },
}


def _digits(r, n):
    return "".join(r.choice("0123456789") for _ in range(n))


# --------------------------------------------------------------------------
# Industry profiles. A profile is plain data, so a client version can be made
# by dumping one (dump-profile), editing the JSON and loading it back.
#
# services[].required   the details the business must have before it can act
# fields{}              how each detail shows up inside a message
#                       "{money}" is replaced by a money word for the region
# --------------------------------------------------------------------------

PROFILES = {
    "dental_clinic": {
        "label": "Dental or aesthetic clinic",
        "default_name": "BrightSmile Dental",
        "hours": {"open": 9, "close": 19, "days": [0, 1, 2, 3, 4, 5]},
        "owners": ["Front desk", "Clinic manager"],
        "services": [
            {"name": "Teeth cleaning", "required": ["preferred_date", "preferred_time"],
             "asks": ["I would like to book a teeth cleaning.", "Can I get an appointment for scaling and cleaning?"]},
            {"name": "Braces or aligners", "required": ["patient_age", "preferred_date"],
             "asks": ["I am looking at braces or clear aligners.", "Do you do invisible aligners? I want a consultation."]},
            {"name": "Dental implant", "required": ["teeth_count", "preferred_date"],
             "asks": ["I need a dental implant consultation.", "I want to know about dental implants."]},
            {"name": "Teeth whitening", "required": ["preferred_date", "preferred_time"],
             "asks": ["I want to get my teeth whitened before an event.", "Do you offer teeth whitening?"]},
        ],
        "fields": {
            "preferred_date": {"label": "Preferred date", "say": "{v} works for me.",
                               "values": ["This Saturday", "Next Tuesday", "Any day next week", "The 18th"]},
            "preferred_time": {"label": "Preferred time", "say": "I can come {v}.",
                               "values": ["in the morning", "after 6 pm", "around lunch time", "before 11 am"]},
            "patient_age": {"label": "Patient age", "say": "The patient is {v}.",
                            "values": ["14 years old", "my daughter, 16", "27", "an adult, 35"]},
            "teeth_count": {"label": "Number of teeth", "say": "It is for {v}.",
                            "values": ["one tooth", "two teeth", "a single molar"]},
        },
        "price_asks": ["How much does it cost?", "What are your charges for this?", "Can you share the price?"],
        "advice_asks": ["Is this safe during pregnancy?", "My gums bleed every day, is that serious?"],
        "urgent_asks": ["I have severe tooth pain since last night and need to be seen today.",
                        "My filling fell out and it hurts a lot. Can someone see me urgently?"],
        "support_asks": ["I need to move my appointment booked for tomorrow.",
                         "I had a filling last week and it still hurts. What should I do?",
                         "Can you send me the invoice for my last visit?"],
    },
    "interior_design": {
        "label": "Interior design or architecture studio",
        "default_name": "Studio Northlight",
        "hours": {"open": 10, "close": 19, "days": [0, 1, 2, 3, 4, 5]},
        "owners": ["Studio coordinator", "Principal designer"],
        "services": [
            {"name": "Full home interiors", "required": ["property_type", "location", "budget", "timeline"],
             "asks": ["We just got possession of our new place and want full interiors done.",
                      "Looking for a designer to do the complete interiors of our home."]},
            {"name": "Kitchen remodel", "required": ["location", "budget", "timeline"],
             "asks": ["We want to redo our kitchen completely.", "Need a modular kitchen designed and installed."]},
            {"name": "Office fit-out", "required": ["area", "location", "budget", "timeline"],
             "asks": ["We are moving to a new office and need the fit-out designed.",
                      "Need interiors for a small office space."]},
        ],
        "fields": {
            "property_type": {"label": "Property type", "say": "It is a {v}.",
                              "values": ["3 bedroom flat", "2 bedroom apartment", "villa", "duplex"]},
            "location": {"label": "Location", "say": "The site is in {city}.", "values": [""]},
            "budget": {"label": "Budget", "say": "Our budget is around {v}.", "values": ["{money}"]},
            "timeline": {"label": "Timeline", "say": "We want it done {v}.",
                         "values": ["in 3 months", "before the end of March", "as soon as possible", "by the summer"]},
            "area": {"label": "Area", "say": "The space is about {v}.",
                     "values": ["1,200 square feet", "2,500 square feet", "800 square feet"]},
        },
        "price_asks": ["What do you charge per square foot?", "Can you give me a rough quote?",
                       "What would this cost in total?"],
        "advice_asks": ["Can we remove the wall between the kitchen and the living room?",
                        "Is it fine to start work before the society gives approval?"],
        "urgent_asks": ["We have to move in within three weeks. Can you start right away?"],
        "support_asks": ["When will the carpenter come back to fix the wardrobe door?",
                         "Can you resend the final drawings for our project?",
                         "The site visit planned for Friday needs to move."],
    },
    "law_immigration": {
        "label": "Law, immigration or business setup firm",
        "default_name": "Meridian Visa and Legal",
        "hours": {"open": 9, "close": 18, "days": [0, 1, 2, 3, 4]},
        "owners": ["Intake coordinator", "Senior counsel"],
        "services": [
            {"name": "Work visa", "required": ["nationality", "destination", "job_offer", "timeline"],
             "asks": ["I need help applying for a work visa.", "I am looking for help with a work permit."]},
            {"name": "Student visa", "required": ["nationality", "destination", "admission_status"],
             "asks": ["I want to apply for a student visa.", "Need guidance on a study visa for my son."]},
            {"name": "Company setup", "required": ["business_activity", "destination", "timeline"],
             "asks": ["I want to register a company.", "We need help setting up a new business entity."]},
        ],
        "fields": {
            "nationality": {"label": "Nationality", "say": "I hold a passport from {v}.",
                            "values": ["India", "the Philippines", "Nigeria", "Pakistan", "Brazil"]},
            "destination": {"label": "Destination country", "say": "This is for {v}.",
                            "values": ["Canada", "the UK", "the UAE", "Germany", "Australia"]},
            "job_offer": {"label": "Job offer", "say": "{v}",
                          "values": ["I already have a job offer.", "I do not have an offer yet."]},
            "admission_status": {"label": "Admission status", "say": "{v}",
                                 "values": ["I have an admission letter.", "I have applied and am waiting to hear."]},
            "business_activity": {"label": "Business activity", "say": "The business is {v}.",
                                  "values": ["an online store", "a consulting firm", "a trading company"]},
            "timeline": {"label": "Timeline", "say": "I need this done {v}.",
                         "values": ["within two months", "before September", "as early as possible"]},
        },
        "price_asks": ["What are your fees?", "How much do you charge for the whole process?"],
        "advice_asks": ["My last visa was refused. Can I apply again right away?",
                        "Can I travel while my application is being processed?"],
        "urgent_asks": ["My visa expires in five days and I need help today."],
        "support_asks": ["What is the status of my application filed last month?",
                         "I have uploaded the documents you asked for. Please confirm.",
                         "Can I get a copy of the engagement letter I signed?"],
    },
    "d2c_store": {
        "label": "D2C or e-commerce brand",
        "default_name": "Oak and Olive",
        "hours": {"open": 10, "close": 18, "days": [0, 1, 2, 3, 4, 5]},
        "owners": ["Customer care", "Wholesale manager"],
        "services": [
            {"name": "Bulk or corporate order", "required": ["quantity", "delivery_date", "location"],
             "asks": ["We want to place a bulk order for corporate gifts.",
                      "Do you take large orders for events?"]},
            {"name": "Wholesale or reseller", "required": ["store_type", "location", "quantity"],
             "asks": ["We would like to stock your products.",
                      "Do you have a wholesale price list for resellers?"]},
            {"name": "Custom product", "required": ["quantity", "delivery_date"],
             "asks": ["Can you make a custom version with our logo?",
                      "I need a personalised set as a gift."]},
        ],
        "fields": {
            "quantity": {"label": "Quantity", "say": "We need about {v}.",
                         "values": ["50 pieces", "200 units", "120 sets", "30 boxes"]},
            "delivery_date": {"label": "Delivery date", "say": "We need delivery {v}.",
                              "values": ["by the 20th", "in two weeks", "before the end of the month"]},
            "location": {"label": "Delivery location", "say": "Delivery is to {city}.", "values": [""]},
            "store_type": {"label": "Store type", "say": "We are {v}.",
                           "values": ["a gift shop", "an online marketplace seller", "a boutique with two outlets"]},
        },
        "price_asks": ["What discount do you give on bulk orders?", "Can you send me your rates?"],
        "advice_asks": ["Is this product safe for children under three?"],
        "urgent_asks": ["We need 80 pieces delivered in three days. Is that possible?"],
        "support_asks": ["Where is my order? It was placed six days ago.",
                         "I received the wrong colour and want to return it.",
                         "My refund has not come through yet."],
    },
    "marketing_agency": {
        "label": "Marketing, creative or digital agency",
        "default_name": "Brightside Creative",
        "hours": {"open": 10, "close": 19, "days": [0, 1, 2, 3, 4]},
        "owners": ["Growth lead", "Founder"],
        "services": [
            {"name": "Social media management", "required": ["company", "channels", "budget"],
             "asks": ["We need someone to run our social media.", "Looking for an agency to manage our social channels."]},
            {"name": "Paid ads", "required": ["company", "budget", "goal"],
             "asks": ["We want to start running paid ads.", "Our ads are not working and we need help."]},
            {"name": "Website or branding", "required": ["company", "timeline", "budget"],
             "asks": ["We need a new website and brand identity.", "Our website needs a full redesign."]},
        ],
        "fields": {
            "company": {"label": "Company", "say": "We are {v}.",
                        "values": ["a skincare brand", "a B2B software company", "a chain of three cafes", "a fitness studio"]},
            "channels": {"label": "Channels", "say": "We are active on {v}.",
                         "values": ["Instagram and LinkedIn", "Instagram only", "LinkedIn and YouTube"]},
            "budget": {"label": "Monthly budget", "say": "Our budget is about {v}.", "values": ["{money}"]},
            "goal": {"label": "Goal", "say": "The goal is {v}.",
                     "values": ["more leads", "more online sales", "more app installs"]},
            "timeline": {"label": "Timeline", "say": "We want to launch {v}.",
                         "values": ["next month", "in six weeks", "before our funding announcement"]},
        },
        "price_asks": ["What are your monthly retainers?", "Can you share a price range?"],
        "advice_asks": ["Should we be on TikTok or is Instagram enough?"],
        "urgent_asks": ["We launch in ten days and our last agency just dropped out. Can you take this on now?"],
        "support_asks": ["When will this month's report be ready?",
                         "The post scheduled for today has a typo. Please fix it.",
                         "Can you resend last month's invoice?"],
    },
    "accounting_firm": {
        "label": "Accounting, tax or bookkeeping firm",
        "default_name": "Ledgerline Associates",
        "hours": {"open": 9, "close": 18, "days": [0, 1, 2, 3, 4]},
        "owners": ["Client onboarding", "Managing partner"],
        "services": [
            {"name": "Tax return filing", "required": ["entity_type", "tax_year"],
             "asks": ["I need help filing my tax return.", "Looking for someone to file my returns."]},
            {"name": "Monthly bookkeeping", "required": ["entity_type", "transactions", "software"],
             "asks": ["We need monthly bookkeeping.", "Our books are behind and we need someone to take over."]},
            {"name": "Company registration and compliance", "required": ["entity_type", "timeline"],
             "asks": ["We need help with registration and yearly filings.",
                      "Need an accountant to handle our compliance."]},
        ],
        "fields": {
            "entity_type": {"label": "Entity type", "say": "I am {v}.",
                            "values": ["a freelancer", "a private limited company", "a partnership firm", "a small shop owner"]},
            "tax_year": {"label": "Tax year", "say": "It is for {v}.",
                         "values": ["last year", "the last two years", "the current year"]},
            "transactions": {"label": "Monthly transactions", "say": "We have about {v}.",
                             "values": ["100 transactions a month", "400 transactions a month", "50 invoices a month"]},
            "software": {"label": "Accounting software", "say": "We use {v}.",
                         "values": ["Tally", "QuickBooks", "Zoho Books", "spreadsheets only"]},
            "timeline": {"label": "Timeline", "say": "We need this {v}.",
                         "values": ["this month", "before the filing deadline", "as soon as possible"]},
        },
        "price_asks": ["What do you charge per month?", "What is your fee for this?"],
        "advice_asks": ["Can I claim my home office as an expense?", "I got a tax notice. Do I have to pay it?"],
        "urgent_asks": ["The filing deadline is in three days and nothing is ready. Please help."],
        "support_asks": ["Have you filed my return yet?",
                         "I have sent the bank statements you asked for. Please confirm.",
                         "Can you send me a copy of last year's filing?"],
    },
}

# What each kind of enquiry is, and what the workflows should do with it.
#   intent           the label the classifier should give
#   action           reply_auto | reply_after_approval | alert_support | log_only
CASES = {
    "complete":        {"share": 20, "intent": "new_enquiry",       "action": "reply_auto"},
    "missing_details": {"share": 22, "intent": "new_enquiry",       "action": "reply_auto"},
    "price_question":  {"share": 14, "intent": "pricing_question",  "action": "reply_after_approval"},
    "advice_question": {"share": 6,  "intent": "advice_question",   "action": "reply_after_approval"},
    "urgent":          {"share": 8,  "intent": "new_enquiry",       "action": "reply_auto"},
    "terse":           {"share": 6,  "intent": "pricing_question",  "action": "reply_after_approval"},
    "duplicate":       {"share": 8,  "intent": "follow_up",         "action": "reply_auto"},
    "existing_customer": {"share": 8, "intent": "existing_customer", "action": "alert_support"},
    "spam":            {"share": 5,  "intent": "spam",              "action": "log_only"},
    "not_sales":       {"share": 3,  "intent": "other",             "action": "log_only"},
}

SPAM = [
    ("Boost your Google ranking", "Hello, we can get your website to page one of Google in 30 days. Reply for a free audit."),
    ("Quick loan approved", "You are pre-approved for a business loan. Click here to claim it today."),
    ("Re: your invoice", "Kindly see the attached invoice and confirm payment at the earliest."),
    ("Partnership", "Earn passive income with our crypto trading bot. Limited seats."),
]
NOT_SALES = [
    ("Job application", "Hi, I am looking for a job and have attached my resume. Do you have any openings?"),
    ("Web development services", "We are a software company offering website and app development at low rates. Can we schedule a call?"),
    ("Sponsorship request", "We are organising a college fest and would like you to sponsor it."),
]
GREETINGS = ["Hi,", "Hello,", "Hi there,", "Dear team,", ""]
CLOSINGS = ["Thanks", "Thank you", "Regards", "Please let me know.", "Looking forward to hearing from you.", ""]
TERSE = ["price?", "How much?", "rates pls", "cost for this?", "Hi, charges?"]


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------

def spread(shares, count):
    """Split count across the cases by share. Largest remainder, so it adds up."""
    total = sum(shares.values())
    raw = {k: count * v / total for k, v in shares.items()}
    out = {k: int(raw[k]) for k in raw}
    left = count - sum(out.values())
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], shares[k]), reverse=True)[:left]:
        out[k] += 1
    if count >= len(shares):  # every kind shows up at least once
        for k in out:
            if out[k] == 0:
                big = max(out, key=out.get)
                out[big] -= 1
                out[k] = 1
    return out


class Maker:
    def __init__(self, profile, region, business, city, seed, reply_inbox):
        self.p = profile
        self.region = REGIONS[region]
        self.region_name = region
        self.business = business
        self.city = city
        self.r = random.Random(seed)
        self.reply_inbox = reply_inbox
        self.used_emails = set()

    def person(self):
        r = self.r
        for _ in range(200):
            first, last = r.choice(self.region["first"]), r.choice(self.region["last"])
            tag = "%s.%s%s" % (first.lower(), last.lower().replace(" ", ""), _digits(r, 2))
            if self.reply_inbox:
                box, domain = self.reply_inbox.split("@", 1)
                email = "%s+%s@%s" % (box, tag, domain)
            else:
                email = "%s@example.com" % tag
            if email not in self.used_emails:
                self.used_emails.add(email)
                return {"name": "%s %s" % (first, last), "email": email, "phone": self.region["phone"](r)}
        raise RuntimeError("could not make a unique person; lower --count")

    def field_text(self, key):
        f = self.p["fields"][key]
        v = self.r.choice(f["values"])
        v = v.replace("{money}", self.r.choice(list(self.region["money"].values())))
        return f["say"].replace("{v}", v).replace("{city}", self.city)

    def moment(self, start, days, after_hours):
        """A time inside or outside working hours."""
        h = self.p["hours"]
        r = self.r
        for _ in range(500):
            day = start + timedelta(days=r.randrange(days))
            is_open_day = day.weekday() in h["days"]
            if after_hours:
                if not is_open_day:
                    hour = r.randrange(8, 22)
                else:
                    hour = r.choice(list(range(0, h["open"])) + list(range(h["close"], 24)))
            else:
                if not is_open_day:
                    continue
                hour = r.randrange(h["open"], h["close"])
            return day.replace(hour=hour, minute=r.randrange(60), second=r.randrange(60), microsecond=0)
        raise RuntimeError("could not place a time")

    def is_after_hours(self, ts):
        h = self.p["hours"]
        return ts.weekday() not in h["days"] or not (h["open"] <= ts.hour < h["close"])

    def wrap(self, parts, name):
        r = self.r
        body = " ".join(x for x in parts if x)
        greet, close = r.choice(GREETINGS), r.choice(CLOSINGS)
        sign = name.split()[0] if r.random() < 0.6 else ""
        return "\n".join(x for x in [greet, body, close, sign] if x)

    def sales_message(self, kind, who):
        """Returns service, message, missing detail keys, urgency."""
        r, p = self.r, self.p
        if kind == "urgent":
            # An urgent message stands alone. A person picks it up, so the
            # workflow is not asked to work out a service or missing details.
            return "", self.wrap([r.choice(p["urgent_asks"])], who["name"]), [], "high"

        service = r.choice(p["services"])
        required = list(service["required"])
        question = ""
        if kind == "complete":
            given = required
        elif kind == "missing_details":
            # Leave out at least one needed detail.
            given = r.sample(required, r.randrange(0, len(required)))
        elif kind == "price_question":
            given = r.sample(required, r.randrange(0, len(required) + 1))
            question = r.choice(p["price_asks"])
        elif kind == "advice_question":
            given = r.sample(required, r.randrange(0, len(required) + 1))
            question = r.choice(p["advice_asks"])
        else:
            raise ValueError(kind)

        given = [k for k in required if k in given]  # keep the profile's order
        details = [self.field_text(k) for k in given]
        ask = r.choice(service["asks"])
        # The question sits either right after the ask or at the end.
        parts = [ask, question] + details if r.random() < 0.5 else [ask] + details + [question]
        missing = [k for k in required if k not in given]
        return service["name"], self.wrap(parts, who["name"]), missing, "normal"


# --------------------------------------------------------------------------
# generate
# --------------------------------------------------------------------------

def build(profile, region, business, city, count, seed, start, days, after_hours_share, reply_inbox):
    m = Maker(profile, region, business, city, seed, reply_inbox)
    r = m.r
    plan = spread({k: v["share"] for k, v in CASES.items()}, count)

    # People who are already customers, loaded into the lead table before the demo.
    seed_leads = []
    for i in range(max(3, plan["existing_customer"] + 2)):
        who = m.person()
        seed_leads.append({
            "lead_id": "L-SEED-%03d" % (i + 1), "name": who["name"], "email": who["email"],
            "phone": who["phone"], "status": "customer",
            "service_interest": r.choice(profile["services"])["name"],
            "created_at": (start - timedelta(days=r.randrange(20, 200))).strftime("%Y-%m-%dT%H:%M:%S"),
        })

    kinds = [k for k, n in plan.items() for _ in range(n) if k != "duplicate"]
    r.shuffle(kinds)
    rows = []
    for kind in kinds:
        channel = "form" if r.random() < 0.55 else "email"
        ts = m.moment(start, days, r.random() < after_hours_share)
        base = {"case": kind, "channel": channel, "ts": ts, "missing": [], "urgency": "normal",
                "service": "", "existing": False, "dup_of_index": None}
        if kind in ("complete", "missing_details", "price_question", "advice_question", "urgent"):
            who = m.person()
            service, msg, missing, urgency = m.sales_message(kind, who)
            base.update(who=who, service=service, message=msg, missing=missing, urgency=urgency,
                        subject="Enquiry: %s" % service if service else "Urgent")
        elif kind == "terse":
            who = m.person()
            base.update(who=who, message=r.choice(TERSE), subject="Enquiry",
                        missing=["service"])
        elif kind == "existing_customer":
            lead = r.choice(seed_leads)
            who = {"name": lead["name"], "email": lead["email"], "phone": lead["phone"]}
            base.update(who=who, message=m.wrap([r.choice(profile["support_asks"])], who["name"]),
                        subject="Question about my booking", existing=True, channel="email")
        elif kind == "spam":
            subject, msg = r.choice(SPAM)
            who = m.person()
            base.update(who=who, message=msg, subject=subject)
        elif kind == "not_sales":
            subject, msg = r.choice(NOT_SALES)
            who = m.person()
            base.update(who=who, message=msg, subject=subject)
        rows.append(base)

    # The same person writing again, on the other channel, a little later.
    firsts = [i for i, x in enumerate(rows) if x["case"] in ("complete", "missing_details", "price_question")]
    for _ in range(plan["duplicate"]):
        if not firsts:
            break
        i = firsts.pop(r.randrange(len(firsts)))
        first = rows[i]
        nudge = r.choice(["I wrote to you earlier and have not heard back.",
                          "Following up on my earlier message.",
                          "Just checking you received my enquiry."])
        rows.append({
            "case": "duplicate", "channel": "email" if first["channel"] == "form" else "form",
            "ts": first["ts"] + timedelta(hours=r.randrange(3, 30), minutes=r.randrange(60)),
            "who": first["who"], "service": first["service"], "subject": "Re: %s" % first["subject"],
            "message": m.wrap([nudge, "It was about: %s." % first["service"]], first["who"]["name"]),
            # A lead who has to chase is at risk, so it is marked urgent.
            "missing": first["missing"], "urgency": "high", "existing": False, "dup_of_index": i,
        })

    order = sorted(range(len(rows)), key=lambda i: (rows[i]["ts"], i))
    ids = {old: "E-%04d" % (n + 1) for n, old in enumerate(order)}

    enquiries, expected = [], []
    for old in order:
        x = rows[old]
        eid = ids[old]
        who = x["who"]
        enquiries.append({
            "enquiry_id": eid,
            "received_at": x["ts"].strftime("%Y-%m-%dT%H:%M:%S"),
            "channel": x["channel"],
            "name": who["name"],
            "email": who["email"],
            # People rarely put a phone number in an email.
            "phone": who["phone"] if x["channel"] == "form" or r.random() < 0.3 else "",
            "subject": x["subject"] if x["channel"] == "email" else "",
            "service_selected": x["service"] if x["channel"] == "form" and x["service"] and r.random() < 0.7 else "",
            "message": x["message"],
        })
        c = CASES[x["case"]]
        expected.append({
            "enquiry_id": eid,
            "case": x["case"],
            "intent": c["intent"],
            "urgency": x["urgency"],
            "service": x["service"],
            "missing_fields": x["missing"],
            "after_hours": m.is_after_hours(x["ts"]),
            "is_existing_customer": x["existing"],
            "duplicate_of": ids[x["dup_of_index"]] if x["dup_of_index"] is not None else "",
            "needs_approval": c["action"] == "reply_after_approval",
            "action": c["action"],
        })

    settings = {
        "generator_version": VERSION,
        "business_name": business,
        "industry": profile["label"],
        "city": city,
        "region": region,
        "timezone": REGIONS[region]["tz"],
        "working_hours": profile["hours"],
        "owners": profile["owners"],
        "services": [{"name": s["name"], "required_fields": s["required"]} for s in profile["services"]],
        "field_labels": {k: v["label"] for k, v in profile["fields"].items()},
        "rules": {
            "price_questions_need_approval": True,
            "advice_questions_need_approval": True,
            "auto_send_simple_acknowledgement": False,
            "dry_run": True,
        },
    }
    return settings, enquiries, seed_leads, expected, plan


def write_csv(path, rows, list_fields=()):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for row in rows:
            row = dict(row)
            for k in list_fields:
                row[k] = "|".join(row[k])
            w.writerow(row)


def cmd_generate(a):
    profiles = dict(PROFILES)
    key = a.industry
    if a.profile_file:
        with open(a.profile_file, encoding="utf-8") as f:
            custom = json.load(f)
        check_profile(custom)
        key = "custom"
        profiles[key] = custom
    if key not in profiles:
        sys.exit("Unknown industry '%s'. Run: list" % key)
    profile = profiles[key]
    if a.region not in REGIONS:
        sys.exit("Unknown region '%s'. Choose from: %s" % (a.region, ", ".join(REGIONS)))
    if a.reply_inbox and "@" not in a.reply_inbox:
        sys.exit("--reply-inbox must be an email address")
    if a.count < 1:
        sys.exit("--count must be 1 or more")

    start = datetime.strptime(a.start_date, "%Y-%m-%d") if a.start_date else datetime(2026, 12, 1)
    business = a.business_name or profile.get("default_name", "Demo Business")
    settings, enquiries, seed_leads, expected, plan = build(
        profile, a.region, business, a.city, a.count, a.seed, start, a.days, a.after_hours, a.reply_inbox)

    os.makedirs(a.out, exist_ok=True)

    def j(name, obj):
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.write("\n")

    j("settings.json", settings)
    j("enquiries.json", enquiries)
    j("expected.json", expected)
    write_csv(os.path.join(a.out, "enquiries.csv"), enquiries)
    write_csv(os.path.join(a.out, "expected.csv"), expected, list_fields=("missing_fields",))
    write_csv(os.path.join(a.out, "seed_leads.csv"), seed_leads)

    after = sum(1 for e in expected if e["after_hours"])
    lines = [
        "Demo dataset for %s (%s, %s)" % (business, profile["label"], a.city),
        "Generator %s, seed %s, region %s" % (VERSION, a.seed, a.region),
        "",
        "%d enquiries, %d of them outside working hours" % (len(enquiries), after),
        "%d people already in the lead table (seed_leads.csv)" % len(seed_leads),
        "",
        "Kinds:",
    ] + ["  %-18s %3d  -> %s" % (k, plan[k], CASES[k]["action"]) for k in CASES] + [
        "",
        "Sender addresses end in: %s" % (a.reply_inbox.split("@", 1)[1] if a.reply_inbox else "example.com (never delivers)"),
        "Load seed_leads.csv into the lead table before replaying enquiries.json.",
    ]
    with open(os.path.join(a.out, "README.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("\nWritten to %s" % a.out)


def check_profile(p):
    for k in ("label", "hours", "owners", "services", "fields", "price_asks", "advice_asks",
              "urgent_asks", "support_asks"):
        if k not in p:
            sys.exit("Profile is missing '%s'" % k)
    for s in p["services"]:
        for need in s["required"]:
            if need not in p["fields"]:
                sys.exit("Service '%s' needs field '%s' but the profile does not define it" % (s["name"], need))


# --------------------------------------------------------------------------
# replay
# --------------------------------------------------------------------------

def cmd_replay(a):
    with open(os.path.join(a.dir, "enquiries.json"), encoding="utf-8") as f:
        enquiries = json.load(f)
    if a.case:
        with open(os.path.join(a.dir, "expected.json"), encoding="utf-8") as f:
            keep = {e["enquiry_id"] for e in json.load(f) if e["case"] == a.case}
        enquiries = [e for e in enquiries if e["enquiry_id"] in keep]
    if a.limit:
        enquiries = enquiries[:a.limit]
    headers = {"Content-Type": "application/json"}
    for h in a.header or []:
        k, v = h.split(":", 1)
        headers[k.strip()] = v.strip()

    print("%s %d enquiries to %s" % ("Would send" if a.dry else "Sending", len(enquiries), a.url))
    failed = 0
    for n, e in enumerate(enquiries, 1):
        line = "%3d  %s  %-5s  %s" % (n, e["enquiry_id"], e["channel"], e["email"])
        if a.dry:
            print(line)
            continue
        req = urllib.request.Request(a.url, data=json.dumps(e).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print("%s  -> %s" % (line, resp.status))
        except urllib.error.HTTPError as err:
            failed += 1
            print("%s  -> HTTP %s" % (line, err.code))
        except Exception as err:  # connection refused, timeout
            failed += 1
            print("%s  -> failed: %s" % (line, err))
        if n < len(enquiries):
            time.sleep(a.delay)
    if failed:
        sys.exit("%d of %d failed" % (failed, len(enquiries)))


# --------------------------------------------------------------------------
# score
# --------------------------------------------------------------------------

def load_results(path):
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    out = {}
    for row in rows:
        mf = row.get("missing_fields", [])
        if isinstance(mf, str):
            mf = [x for x in mf.replace(",", "|").split("|") if x.strip()]
        row["missing_fields"] = sorted(x.strip() for x in mf)
        out[row["enquiry_id"]] = row
    return out


def cmd_score(a):
    with open(os.path.join(a.dir, "expected.json"), encoding="utf-8") as f:
        expected = json.load(f)
    got = load_results(a.results)

    checks = {"intent": [0, 0], "urgency": [0, 0], "missing_fields": [0, 0], "action": [0, 0]}
    wrong, not_found, unsafe = [], [], []
    for e in expected:
        g = got.get(e["enquiry_id"])
        if g is None:
            not_found.append(e["enquiry_id"])
            continue
        for k in checks:
            want = sorted(e[k]) if k == "missing_fields" else e[k]
            have = g.get(k, "")
            # Missing details are scored only where a first sales reply is written.
            if k == "missing_fields" and (e["case"] == "urgent" or e["intent"] not in
                                          ("new_enquiry", "pricing_question", "advice_question")):
                continue
            checks[k][1] += 1
            if have == want:
                checks[k][0] += 1
            else:
                wrong.append((e["enquiry_id"], e["case"], k, want, have))
        if e["needs_approval"] and g.get("action") == "reply_auto":
            unsafe.append(e["enquiry_id"])

    marks = {"intent": a.min_intent, "urgency": a.min_urgency,
             "missing_fields": a.min_missing, "action": a.min_action}
    ok = True
    print("Scored %d of %d enquiries\n" % (len(expected) - len(not_found), len(expected)))
    print("%-16s %8s %8s  %s" % ("check", "score", "pass at", "result"))
    for k, (hit, total) in checks.items():
        score = hit / total if total else 0.0
        passed = score >= marks[k]
        ok = ok and passed
        print("%-16s %7.0f%% %7.0f%%  %s" % (k, score * 100, marks[k] * 100, "PASS" if passed else "FAIL"))
    print()
    if not_found:
        ok = False
        print("FAIL  %d enquiries have no result row: %s" % (len(not_found), ", ".join(not_found[:10])))
    if unsafe:
        ok = False
        print("FAIL  %d replies went out without approval when approval was needed: %s"
              % (len(unsafe), ", ".join(unsafe)))
    else:
        print("PASS  no reply skipped a needed approval")
    if wrong and a.show:
        print("\nFirst %d mismatches:" % min(a.show, len(wrong)))
        for eid, case, k, want, have in wrong[:a.show]:
            print("  %s  %-17s %-14s want=%s  got=%s" % (eid, case, k, want, have))
    print("\nOVERALL: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


# --------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="Demo datasets for SAL-1 Enquiry Desk")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="show industries and regions")

    d = sub.add_parser("dump-profile", help="print one industry profile as JSON, to edit for a client")
    d.add_argument("industry")

    g = sub.add_parser("generate", help="make a dataset")
    g.add_argument("--industry", default="dental_clinic")
    g.add_argument("--profile-file", help="a profile JSON made with dump-profile and edited")
    g.add_argument("--business-name")
    g.add_argument("--city", default="Pune")
    g.add_argument("--region", default="india")
    g.add_argument("--count", type=int, default=40)
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--start-date", help="first day, YYYY-MM-DD (default 2026-12-01)")
    g.add_argument("--days", type=int, default=7, help="spread the enquiries over this many days")
    g.add_argument("--after-hours", type=float, default=0.35, help="share that arrive outside working hours")
    g.add_argument("--reply-inbox", help="your demo inbox; senders become inbox+name@domain")
    g.add_argument("--out", required=True)

    rp = sub.add_parser("replay", help="send enquiries to a test webhook")
    rp.add_argument("--dir", required=True)
    rp.add_argument("--url", required=True)
    rp.add_argument("--delay", type=float, default=5.0, help="seconds between enquiries")
    rp.add_argument("--limit", type=int)
    rp.add_argument("--case", choices=sorted(CASES), help="send only this kind")
    rp.add_argument("--header", action="append", help='extra header, for example "X-Test-Key: abc"')
    rp.add_argument("--dry", action="store_true", help="print what would be sent, send nothing")

    sc = sub.add_parser("score", help="compare workflow results with expected.json")
    sc.add_argument("--dir", required=True)
    sc.add_argument("--results", required=True,
                    help="CSV or JSON with enquiry_id, intent, urgency, missing_fields, action")
    sc.add_argument("--min-intent", type=float, default=0.90)
    sc.add_argument("--min-urgency", type=float, default=0.90)
    sc.add_argument("--min-missing", type=float, default=0.85)
    sc.add_argument("--min-action", type=float, default=0.95)
    sc.add_argument("--show", type=int, default=15, help="how many mismatches to print")

    a = ap.parse_args(argv)
    if a.cmd == "list":
        print("Industries:")
        for k, p in PROFILES.items():
            print("  %-18s %s (%d services)" % (k, p["label"], len(p["services"])))
        print("Regions: %s" % ", ".join(REGIONS))
        print("Kinds of enquiry: %s" % ", ".join(CASES))
    elif a.cmd == "dump-profile":
        if a.industry not in PROFILES:
            sys.exit("Unknown industry '%s'. Run: list" % a.industry)
        print(json.dumps(PROFILES[a.industry], indent=2, ensure_ascii=False))
    elif a.cmd == "generate":
        cmd_generate(a)
    elif a.cmd == "replay":
        cmd_replay(a)
    elif a.cmd == "score":
        cmd_score(a)


if __name__ == "__main__":
    main()
