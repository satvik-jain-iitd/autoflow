#!/usr/bin/env python3
"""Writes the requests that ask a free model to write NEW demo training messages for the two decision models.

SAL-1: 5 industries x 4 labels x 20 messages, plus spam and other (40 each). SUP-2: 3 industries x 7 topics x 20.
The label meanings are copied from the prompts the workflows use. No real person's data is sent.
The answers are read by extract_gen.py; any message that equals an exam or held-back message is dropped there.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.join(os.path.dirname(os.path.dirname(HERE)), "autoflow_blueprint", "demo_data")
OUT = os.path.join(HERE, "gen", "requests.jsonl")

STYLE = ("Mix the style: about 4 in 10 in plain English, 4 in 10 in Hinglish (Hindi written in English letters), "
         "2 in 10 short and messy like WhatsApp (no punctuation, small typos). Vary the length from 4 to 70 words. "
         "Vary the people (age, city, job), the channel (email, WhatsApp, website form) and the details. "
         "Do not number the messages. Do not use real names of companies or real phone numbers.")

SAL1_MEANING = {
    "new_enquiry": "wants to buy or start one of the services. Does NOT ask the price and does NOT ask for medical, legal, tax or safety advice. Some are urgent, some give many details, some very few.",
    "pricing_question": "asks the price, fee, cost, rates, charges, a quote or a discount (often together with what they want).",
    "advice_question": "asks for medical, legal, tax or safety advice (is it safe, is it allowed, should I, what will happen), not just to buy a service.",
    "existing_customer": "is already a client or customer and writes about their own ongoing work, order, file, bill or a problem with what was already done.",
}
SAL1_SHARED = {
    "spam": "spam: sales pitches to the business (SEO, website, loans, followers), scams, lottery or crypto offers, mass promotions.",
    "other": "other: not a customer asking for a service: a job seeker, a supplier, a wrong number, a thank-you or greeting, a student doing a survey, a partnership offer from a person.",
}
SUP2_MEANING = {
    "other": "NOT about one of their own orders, bookings, bills or cases: a general question (opening hours, location, staff, what we offer, where we deliver), a thank-you, a greeting, or a notice or problem from someone else.",
    "status": "asks where THEIR order, booking, case, application or delivery is, or when it will be done.",
    "complaint": "unhappy with how they were treated, poor quality, or a mistake we made (without asking for money back).",
    "refund_or_return": "wants money back from us, a return, a replacement or an exchange.",
    "booking_change": "wants to move or cancel THEIR appointment or meeting.",
    "how_to": "asks how to do something with our product, service, app or portal.",
    "billing": "a problem with our invoice, a charge, a payment or a receipt.",
}
SUP2_BIZ = {"store": "an online home and clothing store that delivers in India",
            "dental": "a dental clinic in an Indian city",
            "accounts": "an accounting and tax firm for small businesses in India"}


def req(rid, gold, state, system, user):
    return {"id": rid, "gold": gold, "state": state,
            "llm": {"system": system, "user": user, "json": True, "max_tokens": 1800, "temperature": 0.9}}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows = []
    sys_msg = "You write realistic test messages for a small business's inbox. You return JSON only."
    for ind in ["accounting_firm", "d2c_store", "dental_clinic", "law_immigration", "marketing_agency"]:
        st = json.load(open(os.path.join(DEMO, "sal1", ind, "settings.json")))
        biz = {"name": st.get("business_name", ind), "type": "%s in %s" % (ind.replace("_", " "), st.get("city", "India"))}
        services = [s["name"] if isinstance(s, dict) else s for s in st.get("services", [])]
        what = "%s (%s). Services: %s." % (biz.get("name", ind), biz.get("type", ind.replace("_", " ")), ", ".join(services))
        for lab, meaning in SAL1_MEANING.items():
            user = ("The business: %s\nWrite 20 different messages that this business could receive, where the sender %s\n%s\n"
                    'Return JSON: {"messages": ["...", "..."]} with exactly 20 strings.' % (what, meaning, STYLE))
            rows.append(req("sal1:%s:%s" % (ind, lab), lab, {"job": "sal1", "industry": ind}, sys_msg, user))
    for lab, meaning in SAL1_SHARED.items():
        for n, kind in enumerate(["an accounting firm, a dental clinic or an online store", "an immigration law firm or a marketing agency"], 1):
            user = ("The business: %s in India.\nWrite 20 different messages it could receive that are %s\n%s\n"
                    'Return JSON: {"messages": ["...", "..."]} with exactly 20 strings.' % (kind, meaning, STYLE))
            rows.append(req("sal1:shared%d:%s" % (n, lab), lab, {"job": "sal1", "industry": "shared"}, sys_msg, user))
    for ind, biz in SUP2_BIZ.items():
        for topic, meaning in SUP2_MEANING.items():
            user = ("The business: %s.\nWrite 20 different support messages from customers where the topic is %s: %s\n%s\n"
                    'Return JSON: {"messages": ["...", "..."]} with exactly 20 strings.' % (biz, topic, meaning, STYLE))
            rows.append(req("sup2:%s:%s" % (ind, topic), topic, {"job": "sup2", "industry": ind}, sys_msg, user))
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), "requests ->", OUT)


if __name__ == "__main__":
    main()
