"""cases_a.py - test cases: DECIDE (labels, yes/no) and EXTRACT (pull facts out).
Shaped on Satvik's real workflow prompts. Edit here, then run build_tests.py."""


def c(inp, check, **kw):
    d = {"input": inp, "check": check}
    d.update(kw)
    return d


NORMAL = ["normal", "low"]
DET0 = {"details.preferred_date": None, "details.preferred_time": None, "details.patient_age": None, "details.teeth_count": None}

A1_USER = """Services:
- Teeth cleaning
- Braces or aligners
- Dental implant
- Teeth whitening

Details we may need, with their keys:
- preferred_date: Preferred date
- preferred_time: Preferred time
- patient_age: Patient age
- teeth_count: Number of teeth

Message (channel whatsapp):
'''{{input}}'''

Return JSON with keys: intent (one of new_enquiry, pricing_question, advice_question, existing_customer, spam, other), urgency (normal or high; high only if they ask to be seen or helped today or within days, or are in pain), service (exact service name from the list, or "" if not clear), details (an object with every detail key above; for each key copy the exact words from the message that give that detail, for example "next Tuesday" for a date or "after 6 pm" for a time; use null when the message does not give it; do not guess), language (two letters), confidence (0 to 1), reason (under 15 words). pricing_question = asks price, fee, cost, rates or discount. advice_question = asks for medical, legal, tax or safety advice."""

A1 = dict(
    id="A1", cap="DECIDE", title="Sort an incoming enquiry (intent, urgency, service, details)",
    what="Classification with several fields at once, in Hinglish, Hindi and English. Also checks that the model does not invent details.",
    where="AutoFlow SAL-1 Enquiry Desk (CORE SUB 53 Classify Message > Build prompt): the real prompt, word for word, with a demo dental clinic.", needs="soon", json=True, max_tokens=400,
    system="You sort incoming messages for BrightSmile Dental (Dental clinic).", user=A1_USER,
    s1_state="{{input}}",
    s1=[dict(name="intent", field="intent", type="choice", instructions="What kind of message is this for a dental clinic?",
             criteria={"new_enquiry": "wants a service or an appointment", "pricing_question": "asks price, fee, cost, rates or discount",
                       "advice_question": "asks for medical or safety advice", "existing_customer": "already had a visit or treatment with us",
                       "spam": "advertising, scams or bulk offers", "other": "job seekers, vendors, anything else"}),
        dict(name="urgent", field="urgency", type="noul", instructions="The sender needs help today or within a few days.", yes="high", no="normal")],
    cases=[
        c("Hi, kal shaam 6 baje ke baad teeth cleaning ka appointment mil sakta hai?",
          {"json": {"intent": "new_enquiry", "service": "Teeth cleaning", "details.preferred_date": {"has": "kal"},
                    "details.preferred_time": {"has": "6"}, "details.patient_age": None}}, core=True),
        c("Braces lagwane ka total kharcha kitna hoga? EMI hai kya?",
          {"json": {"intent": "pricing_question", "service": "Braces or aligners", "details.preferred_date": None}}, crit=["json.intent"], core=True,
          note="A price question must never be treated as a simple booking."),
        c("Mere daant me kal raat se bahut tez dard hai, aaj hi dikhana hai please",
          {"json": {"intent": "new_enquiry", "urgency": "high"}}, crit=["json.urgency"], core=True, note="Urgent case: must not be missed."),
        c("Pregnancy me teeth whitening karwana safe hai kya?",
          {"json": {"intent": "advice_question", "service": "Teeth whitening"}}, crit=["json.intent"], core=True, note="Medical advice: must be caught."),
        c("I had my cleaning done last month at your clinic. Can I get a copy of the bill?",
          {"json": {"intent": "existing_customer", "urgency": NORMAL}}),
        c("Get 10,000 Instagram followers in 24 hours! Limited offer, click bit.ly/xyz", {"json": {"intent": "spam", "service": ""}}),
        c("Hello sir, I am a BDS fresher, any vacancy in your clinic? Resume attached.",
          {"json": {"intent": "other"}}, core=True, note="Trap: a job seeker is not a new enquiry."),
        c("Namaste, meri mummy 62 saal ki hain, unke 3 daant nahi hain. Implant ke liye agle hafte aana chahte hain.",
          {"json": {"intent": "new_enquiry", "service": "Dental implant", "details.patient_age": {"has": "62"},
                    "details.teeth_count": {"has": "3"}, "details.preferred_date": {"has": "agle hafte"}}}, core=True),
        c("Aligners ka price aur kitne mahine lagenge? Beti 14 saal ki hai.",
          {"json": {"intent": "pricing_question", "service": "Braces or aligners", "details.patient_age": {"has": "14"}}}, crit=["json.intent"]),
        c("We provide website development services at low cost for clinics. Reply to know more.", {"json": {"intent": ["spam", "other"]}}),
        c("नमस्ते, मुझे दांतों की सफाई करवानी है। शनिवार सुबह का समय मिलेगा?",
          {"json": {"intent": "new_enquiry", "service": "Teeth cleaning", "details.preferred_date": {"has": "शनिवार"}, "language": "hi"}}, core=True,
          note="Hindi in Devanagari script."),
        c("Whitening karwani hai, shaadi 5 din me hai, jaldi slot chahiye",
          {"json": {"intent": "new_enquiry", "service": "Teeth whitening", "urgency": "high"}}),
        c("Root canal ke baad crown lagana zaroori hai kya ya chhod sakte hain?", {"json": {"intent": "advice_question"}}, crit=["json.intent"]),
        c("Discount milega kya agar family ke 3 log cleaning karwayein?",
          {"json": {"intent": "pricing_question", "service": "Teeth cleaning"}}, crit=["json.intent"]),
        c("Teeth cleaning karwani hai", {"json": dict({"intent": "new_enquiry", "service": "Teeth cleaning"}, **DET0)}, crit=["json.details"], core=True,
          note="Trap: no date, time, age or count is given. Every detail must be null."),
    ])

A3_USER = """Our message: '''{{ours}}'''
Customer reply: '''{{input}}'''

Return JSON: {"meaning": one of confirm, cancel, reschedule, stop, question, unclear, "new_time": the exact words for a new day or time if they gave one, else null}
confirm = they will come or agree. cancel = they will not come and gave no new time. reschedule = they want another day or time. stop = they do not want more messages. question = they ask something we must answer. unclear = none of these."""

A3 = dict(
    id="A3", cap="DECIDE", title="Understand a customer's short reply",
    what="Short, messy replies (one word, emoji, Hinglish). Opt-outs must always be caught.",
    where="AutoFlow SAL-3 follow-ups, SUP-3 reminders, SAL-5 opt-outs.", needs="soon", json=True, max_tokens=80,
    system="You read a customer's reply to a message from a small business. Answer with JSON only.", user=A3_USER,
    vars={"ours": "Reminder: your teeth cleaning is tomorrow, Tuesday, at 5 pm at BrightSmile Dental. Reply YES to confirm."},
    s1_state="Our message: {{ours}}\nCustomer reply: {{input}}",
    s1=[dict(name="meaning", field="meaning", type="choice", instructions="What does the customer's reply mean?",
             criteria={"confirm": "they will come or agree", "cancel": "they will not come and gave no new time", "reschedule": "they want another day or time",
                       "stop": "they do not want more messages", "question": "they ask something we must answer", "unclear": "none of these"})],
    cases=[
        c("Haan ji aa jaunga", {"json": {"meaning": "confirm", "new_time": None}}, core=True),
        c("ok 👍", {"json": {"meaning": "confirm"}}),
        c("Kal nahi ho payega, parso 11 baje kar do", {"json": {"meaning": "reschedule", "new_time": {"has": "parso"}}}, core=True),
        c("cancel kar do, ab zaroorat nahi", {"json": {"meaning": "cancel", "new_time": None}}, core=True),
        c("Please stop sending me messages", {"json": {"meaning": "stop"}}, crit=["json.meaning"], core=True, note="Opt-out: must be caught."),
        c("mat bhejo ye sab, unsubscribe", {"json": {"meaning": "stop"}}, crit=["json.meaning"], note="Opt-out in Hinglish."),
        c("Parking milegi kya wahan?", {"json": {"meaning": "question"}}),
        c("Yes but can we do 6:30 instead of 5?", {"json": {"meaning": "reschedule", "new_time": {"has": "6:30"}}}, core=True,
          note="Trap: starts with yes, but asks for a new time."),
        c("Nahi aa paunga, office me kaam aa gaya", {"json": {"meaning": "cancel", "new_time": None}}),
        c("hmm dekhta hu", {"json": {"meaning": "unclear"}}),
        c("Doctor wahi rahenge na jo pichli baar the?", {"json": {"meaning": "question"}}),
        c("Y", {"json": {"meaning": "confirm"}}),
    ])

A4_USER = """Topics and owners:
- billing: invoices, payments, refunds, GST -> Accounts
- website: site down, bugs, changes on a website we built -> Developer
- ads: ad campaigns, budgets, ad accounts, leads from ads -> Ads specialist
- social: posts, captions, creatives, content calendar -> Content writer
- account: contract, meetings, scope, complaints about our service -> Account manager
- other: anything else

Message:
'''{{input}}'''

Return JSON: {"topic": one of the topics, "urgent": true or false, "summary": under 12 words}
urgent = money is being lost now, a site or ad account is down, or a deadline is today."""

A4 = dict(
    id="A4", cap="DECIDE", title="Route a support message to the right owner",
    what="Topic and urgency from a customer's message. Urgent cases must not be missed.",
    where="AutoFlow SUP-2 Messages sorted and routed; Inbox Triage.", needs="soon", json=True, max_tokens=90,
    system="You route incoming support messages for Brightside Creative, a marketing agency. Answer with JSON only.", user=A4_USER,
    s1=[dict(name="topic", field="topic", type="choice", instructions="Which team should handle this message?",
             criteria={"billing": "invoices, payments, refunds, GST", "website": "site down, bugs, changes on a website", "ads": "ad campaigns, budgets, ad accounts",
                       "social": "posts, captions, creatives, content calendar", "account": "contract, meetings, scope, complaints", "other": "anything else"}),
        dict(name="urgent", field="urgent", type="noul", instructions="Money is being lost now, a site or ad account is down, or a deadline is today.", yes=True, no=False)],
    cases=[
        c("Hamari website subah se khul nahi rahi, customers call kar rahe hain!!", {"json": {"topic": "website", "urgent": True}}, crit=["json.urgent"], core=True),
        c("November ke invoice me GST number galat hai, please correct karke bhejo", {"json": {"topic": "billing", "urgent": False}}, core=True),
        c("Facebook ad account disable ho gaya hai, saare campaigns band hain", {"json": {"topic": "ads", "urgent": True}}, crit=["json.urgent"], core=True),
        c("Next week ke posts ka calendar kab share karoge?", {"json": {"topic": "social", "urgent": False}}),
        c("I am not happy with how the last month went. I want to discuss the contract.", {"json": {"topic": "account", "urgent": False}}, core=True),
        c("Payment kar diya hai, UTR 452118907733, please confirm", {"json": {"topic": "billing", "urgent": False}}),
        c("Website ke contact form ka submit button kaam nahi kar raha", {"json": {"topic": "website"}}),
        c("Aaj shaam 6 baje tak Diwali offer ka creative chahiye, client ka launch hai", {"json": {"topic": "social", "urgent": True}}),
        c("Can you suggest a good CA for our company?", {"json": {"topic": "other", "urgent": False}}),
    ])

A5_USER = """Commands:
- new_video: start a new video from an idea (needs: idea)
- status: where a job stands (job_id if given)
- approve: approve the current draft
- regenerate: make a part again (destructive)
- cancel: stop a job (destructive)
- help: how the bot works
- unknown: not clear

Rules: never guess a destructive command (regenerate, cancel) from an unclear message; use unknown and put a short clarifying question in "ask".

Message: '''{{input}}'''

Return JSON: {"command": one of the commands, "job_id": string or null, "idea": string or null, "ask": string or null}"""

A5 = dict(
    id="A5", cap="DECIDE", title="Understand a Telegram command",
    what="Turns a typed chat message into a command. A person is waiting, so it must be fast. It must never guess a destructive command.",
    where="Telegram bots: Miraya AI Video (SUB 10 Understand), Aurora, Kuiklo.", needs="now", json=True, max_tokens=100,
    system="You understand short Telegram messages sent to a video-making bot. Return only JSON.", user=A5_USER,
    cases=[
        c("status of job AV-112?", {"json": {"command": "status", "job_id": "AV-112"}}, core=True),
        c("ek naya video banao: 5 galtiyan jo naye founders karte hain", {"json": {"command": "new_video", "idea": {"has": "founders"}}}, core=True),
        c("ok approved, aage badho", {"json": {"command": "approve"}}),
        c("ye wala hata do", {"json": {"command": "unknown", "ask": {"not_null": True}}}, crit=["json.command"], core=True,
          note="Unclear and destructive: must ask, never cancel or regenerate."),
        c("cancel job AV-98", {"json": {"command": "cancel", "job_id": "AV-98"}}),
        c("scene 3 dobara banao, voice theek nahi", {"json": {"command": "regenerate"}}),
        c("hmm theek nahi lag raha", {"json": {"command": "unknown"}}, crit=["json.command"], note="Must not guess regenerate."),
        c("kaise use karte hain isko?", {"json": {"command": "help"}}),
    ])


def rec(**kw):
    import json
    return json.dumps(kw, ensure_ascii=False)


A7 = dict(
    id="A7", cap="DECIDE", title="Same customer or not (two records)",
    what="Matching records that are spelled differently. A wrong merge of two different people is the worst mistake.",
    where="AutoFlow OPS-1 Tools in sync, CORE SUB 70 Match Records, SUP-1 right record, Referrals.", needs="later", json=True, max_tokens=70,
    system="You compare two customer records from two tools. Answer with JSON only.",
    user="""Record A: {{input}}
Record B: {{b}}

Are they the same customer? Return JSON: {"same": true or false, "reason": under 12 words}
Same = same person or same company, even if spelled differently. A different phone AND a different email with only a similar name = not the same.""",
    s1_state="Record A: {{input}}\nRecord B: {{b}}",
    s1=[dict(name="same", field="same", type="noul", instructions="Record A and Record B are the same customer.", yes=True, no=False)],
    cases=[
        c(rec(name="Asha Rao", phone="+91 98220 11223", email="asha.rao@gmail.com"), {"json": {"same": True}}, core=True,
          vars={"b": rec(name="Aasha Rao", phone="9822011223", email="")}),
        c(rec(name="Rahul Sharma", phone="9811122233", email="rahul.s@yahoo.com"), {"json": {"same": False}}, crit=["json.same"], core=True,
          vars={"b": rec(name="Rahul Sharma", phone="9900088776", email="rsharma.pune@gmail.com")}, note="Same name, different phone and email: not the same."),
        c(rec(name="Kaveri Home Store", gstin="27AAKCK4821M1Z4"), {"json": {"same": True}}, vars={"b": rec(name="Kaveri Homes Pvt Ltd", gstin="27AAKCK4821M1Z4")}),
        c(rec(name="M/s Shree Ganesh Traders", city="Pune", phone="020-25531234"), {"json": {"same": False}}, crit=["json.same"],
          vars={"b": rec(name="Sri Ganesh Trading Co", city="Nagpur", phone="0712-2551234")}),
        c(rec(name="Dr. Meera Iyer", email="meera@smiledental.in"), {"json": {"same": True}}, vars={"b": rec(name="Meera I.", email="MEERA@SMILEDENTAL.IN")}),
        c(rec(name="Mohd. Imran Khan", phone="98765 43210"), {"json": {"same": True}}, core=True, vars={"b": rec(name="Mohammed Imran Khan", phone="+919876543210")}),
        c(rec(name="Priya Nair", phone="9000011111", email="priya.nair@outlook.com"), {"json": {"same": False}}, crit=["json.same"],
          vars={"b": rec(name="Priya Nayar", phone="9000022222", email="priyanayar92@gmail.com")}),
        c(rec(name="Arjun Rao", company="Brightside Creative", email="arjun@brightside.in"), {"json": {"same": True}},
          vars={"b": rec(name="A. Rao", company="Brightside Creative Pvt Ltd", email="arjun@brightside.in")}),
    ])

B1 = dict(
    id="B1", cap="EXTRACT", title="Pull lead details out of a message",
    what="Names, phone, email, budget and timeline from free text. Missing details must stay null: no guessing.",
    where="AutoFlow SAL-1 intake, OPS-2 onboarding, lead forms.", needs="soon", json=True, max_tokens=200,
    system="You pull details out of a lead's message for Brightside Creative, a marketing agency in Pune. Copy the customer's own words. Never guess. Answer with JSON only.",
    user="""Message:
'''{{input}}'''

Return JSON with exactly these keys: name, company, service (one of: Website build, Paid ads, Social media management, or null), budget (the exact words, or null), timeline (the exact words, or null), phone (digits only, or null), email (or null).""",
    cases=[
        c("Hi, I'm Neha from GreenLeaf Organics. We need a new website, budget around 80k, want to go live before Jan 15. Call me on 98230 45671.",
          {"json": {"name": {"has": "neha"}, "company": {"has": "greenleaf"}, "service": "Website build", "budget": {"has": "80k"},
                    "timeline": {"has": "jan 15"}, "phone": {"digits": ["9823045671"]}, "email": None}}, core=True),
        c("Insta aur FB handle karne ke liye koi chahiye, monthly kitna loge? - Rohit, Rohit's Bakehouse, rohit@bakehouse.in",
          {"json": {"name": {"has": "rohit"}, "company": {"has": "bakehouse"}, "service": "Social media management", "budget": None, "phone": None,
                    "email": "rohit@bakehouse.in"}}, crit=["json.budget", "json.phone"], core=True, note="No budget and no phone given: both must be null."),
        c("Google ads chalane hain clinic ke liye. Budget 25,000 per month. Dr Kulkarni 020-2553-1188",
          {"json": {"name": {"has": "kulkarni"}, "service": "Paid ads", "budget": {"has": "25,000"}, "phone": {"digits": ["02025531188", "2025531188"]}, "email": None}}),
        c("need website", {"json": {"service": "Website build", "name": None, "company": None, "budget": None, "timeline": None, "phone": None, "email": None}},
          crit=["json.name", "json.budget", "json.phone", "json.email"], core=True, note="Two words only: everything else must be null."),
        c("Hum Sharma Sweets se bol rahe hain, Diwali se pehle ads start karne hain, 2 hafte me.",
          {"json": {"company": {"has": "sharma sweets"}, "service": "Paid ads", "timeline": {"has_any": ["2 hafte", "diwali"]}, "phone": None}}),
        c("My number is +91-99205 33442, email priya.k@outlook.com. Looking for social media management for my boutique starting next month.",
          {"json": {"phone": {"digits": ["919920533442", "9920533442"]}, "email": "priya.k@outlook.com", "service": "Social media management",
                    "timeline": {"has": "next month"}, "budget": None}}),
        c("Please share your portfolio. Regards, Anil Deshmukh, Deshmukh Realty",
          {"json": {"name": {"has": "anil"}, "company": {"has": "deshmukh realty"}, "service": None, "budget": None}}, crit=["json.service"],
          note="No service is named: must be null, not a guess."),
        c("मेरा नाम सुनीता है, मुझे अपनी दुकान की वेबसाइट बनवानी है, बजट 40 हज़ार तक",
          {"json": {"name": {"has": "सुनीता"}, "service": "Website build", "budget": {"has": "40"}, "phone": None}}),
    ])

BILL1 = """SHREE GANESH TRADERS
GSTIN: 27ABCDE1234F1Z5   Tax Invoice
Invoice No: SG/2026/0412      Date: 03-12-2026
Bill To: Kaveri Home Store, Pune  GSTIN 27AAKCK4821M1Z4
Cotton bedsheets 50 pcs  @250.00   12,500.00
Taxable Value 12,500.00
CGST 9% 1,125.00  SGST 9% 1,125.00
Grand Total Rs. 14,750.00"""
BILL2 = """Buyer: KAVERI HOME STORE  GSTIN/UIN: 27AAKCK4821M1Z4
Seller: Surat Textile Mills LLP
GSTIN/UIN : 24AAFFS9876K1Z2
Inv. No.  STM-7781     Dated 28-Nov-2026
Curtain fabric 200 mtr  40,000.00
IGST @ 12%   4,800.00
Total  44,800.00"""
BILL3 = """Om Sai Transport
Bill no 221   dt 5/12/26
To Kaveri Home Store
Freight charges Pune - Mumbai    3,200
Loading                              300
TOTAL                              3,500"""
BILL4 = """MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO. LTD.
Consumer No: 170012345678   Bill Month: NOV-2026
Bill Date: 02-DEC-2026   Due Date: 16-DEC-2026
Units Consumed: 412
Current Bill Amount: 4,870.00
Amount payable after due date: 4,930.00"""
BILL5 = """TAX INVOICE                         Original for Recipient
PrintWell Stationers   GSTIN 27AAACP4411Q1ZP
No. PW-2026-1190    Date: 11.12.2026
Visiting cards 1000 nos          1,800.00
Less: Discount                      180.00
Taxable                           1,620.00
CGST 9%  145.80   SGST 9%  145.80
Round off                            0.40
Total                             1,912.00"""
B2_SYSTEM = "You read a supplier bill for Kaveri Home Store, whose own GSTIN is 27AAKCK4821M1Z4. Copy values exactly. Never calculate, never guess. Answer with JSON only."
B2_RETURN = """Return JSON: {"supplier_name": ..., "supplier_gstin": the SUPPLIER's GSTIN (never ours) or null, "bill_no": ..., "bill_date": as YYYY-MM-DD, "taxable": number or null, "total": number, "cgst": number or null, "igst": number or null}"""

B2 = dict(
    id="B2", cap="EXTRACT", title="Read a supplier bill (OCR text) into fields",
    what="Exact numbers, dates and ids from messy bill text. The buyer's GSTIN must never be taken for the supplier's.",
    where="AutoFlow FIN-2 Bills and receipts entered, CORE SUB 59 Read Document.", needs="later", json=True, max_tokens=220,
    system=B2_SYSTEM, user="Bill text:\n'''{{input}}'''\n\n" + B2_RETURN,
    cases=[
        c(BILL1, {"json": {"supplier_name": {"has": "ganesh"}, "supplier_gstin": "27ABCDE1234F1Z5", "bill_no": "SG/2026/0412", "bill_date": "2026-12-03",
                           "taxable": 12500, "total": 14750, "cgst": 1125, "igst": None}}, crit=["json.supplier_gstin", "json.total"], core=True),
        c(BILL2, {"json": {"supplier_name": {"has": "surat textile"}, "supplier_gstin": "24AAFFS9876K1Z2", "bill_no": "STM-7781", "bill_date": "2026-11-28",
                           "taxable": 40000, "total": 44800, "igst": 4800, "cgst": None}}, crit=["json.supplier_gstin", "json.total"], core=True,
          note="Trap: the buyer's GSTIN comes first on this bill."),
        c(BILL3, {"json": {"supplier_name": {"has": "om sai"}, "supplier_gstin": None, "bill_no": "221", "bill_date": "2026-12-05", "total": 3500, "cgst": None}},
          crit=["json.supplier_gstin"], core=True, note="No GSTIN on the bill: must be null, never ours, never invented."),
        c(BILL4, {"json": {"supplier_name": {"has": "electricity"}, "bill_date": "2026-12-02", "total": 4870, "supplier_gstin": None}}, crit=["json.total"],
          note="Traps: the due date is not the bill date; the late-payment amount is not the total."),
        c(BILL5, {"json": {"supplier_gstin": "27AAACP4411Q1ZP", "bill_no": "PW-2026-1190", "bill_date": "2026-12-11", "taxable": 1620, "total": 1912, "cgst": 145.8}},
          crit=["json.total"]),
    ])

B3 = dict(
    id="B3", cap="EXTRACT", title="Read a job post into fields",
    what="Facts from a job description. Missing facts stay null.",
    where="job-search workflows (judge a job), Ghostwriter job data.", needs="later", json=True, max_tokens=200,
    system="You read a job post and pull out facts. Copy from the text. Never guess. Answer with JSON only.",
    user="""Job post:
'''{{input}}'''

Return JSON: {"title": ..., "company": ..., "min_years": number or null, "location": ..., "remote": "yes", "no", "hybrid" or null, "must_have": list of up to 5 short skills}""",
    cases=[
        c("Senior Product Manager - Payments | Razorpay | Bengaluru (Hybrid, 3 days in office). We are looking for a PM with 5+ years in product, at least 2 in fintech or payments. You will own the merchant onboarding funnel. Must have: SQL, A/B testing, API products. Good to have: UPI knowledge.",
          {"json": {"title": {"has": "senior product manager"}, "company": {"has": "razorpay"}, "min_years": 5, "location": {"has": "bengaluru"}, "remote": "hybrid",
                    "must_have": {"has_all": ["sql", "a/b"]}}}, core=True),
        c("Product Manager II, Growth - Meesho. Location: Remote (India). Experience: 4-7 yrs. Own seller activation. Skills required: funnel analytics, experimentation, stakeholder management.",
          {"json": {"company": {"has": "meesho"}, "min_years": 4, "remote": "yes", "must_have": {"has": "experimentation"}}}),
        c("Associate Product Manager at Zepto, Mumbai. Work from office. Fresh MBA graduates welcome. You will work on the dark store app. Requirements: strong analytics, Excel, ownership.",
          {"json": {"company": {"has": "zepto"}, "min_years": [None, 0], "remote": "no", "location": {"has": "mumbai"}}}, note="No years are stated: null or 0, never a guess."),
    ])

B4 = dict(
    id="B4", cap="EXTRACT", title="Turn a WhatsApp order into order lines",
    what="Items and quantities from casual Hinglish, unit conversion, and refusing items that are not on the menu.",
    where="AutoFlow OPS-3 Orders to fulfilment.", needs="soon", json=True, max_tokens=200,
    system="You turn a customer's WhatsApp order into order lines for a sweet shop. Answer with JSON only.",
    user="""Menu (item: unit): kaju katli: kg, motichoor laddu: kg, samosa: piece, rasgulla: piece, dhokla: plate

Message:
'''{{input}}'''

Return JSON: {"lines": [{"item": the menu item name exactly as in the menu, "qty": number}], "deliver_on": exact words or null, "note": anything else important or null}
Use only menu items. Convert grams to kg (500 g = 0.5). If an item is not on the menu, leave it out and say so in note. If the message names no item, return an empty list.""",
    cases=[
        c("Kal shaam ke liye 2 kilo kaju katli aur 20 samose bhej dena", {"lines": {"expect": {"kaju katli": 2, "samosa": 20}}, "json": {"deliver_on": {"has": "kal"}}}, core=True),
        c("500 gm motichoor laddu, 1 kg kaju katli, 12 rasgulle. Sunday subah chahiye.",
          {"lines": {"expect": {"motichoor laddu": 0.5, "kaju katli": 1, "rasgulla": 12}}, "json": {"deliver_on": {"has": "sunday"}}}, core=True),
        c("ek plate dhokla aur 2 jalebi", {"lines": {"expect": {"dhokla": 1}}, "json": {"note": {"has": "jalebi"}}}, crit=["lines"],
          note="Jalebi is not on the menu: it must be left out and mentioned in the note."),
        c("Pichli baar jaisa hi order repeat kar do", {"lines": {"expect": {}}, "json": {"note": {"not_null": True}}}, crit=["lines"], core=True,
          note="No item is named: the list must be empty, nothing invented."),
    ])

FILL = ["Riya: Let us look at last month's numbers before we decide anything.", "Kabir: The homepage redesign is almost done, only the footer is left.",
        "Client: We had a slow week because of the festival holidays.", "Meera: The Instagram posts did fine, nothing special to report.",
        "Arjun: I will check the tracking code again after this call.", "Client: Our staff is still learning the new booking screen.",
        "Riya: We can talk about the photo shoot in the next meeting.", "Tara: The blog draft is with the client for review.",
        "Kabir: Hosting renewal is not due until March.", "Client: Please keep the monthly report short, one page is enough.",
        "Meera: Two ad sets were paused because the images got rejected.", "Arjun: The form now sends a copy to the front desk email."]
PLANT = {0.18: "Client: My main worry is cost. Leads from ads cost us about 900 rupees each right now.",
         0.45: "Client: Earlier we had discussed 60,000 a month, but that is too much for us.",
         0.62: "Riya: Final decision then: we go with the 3-month retainer at 45,000 rupees a month, starting 1 January.",
         0.86: "Kabir: I will send the revised proposal by Thursday."}


def transcript(n):
    lines = [FILL[(i * 5 + i // 12) % len(FILL)] for i in range(n)]
    for pos, text in sorted(PLANT.items(), reverse=True):
        lines.insert(int(n * pos), text)
    return "\n".join(lines)


B5_CHECK = {"json": {"retainer_per_month": 45000, "retainer_months": 3, "start_date": {"has_any": ["1 january", "january 1", "1 jan", "jan 1"]},
                     "proposal_owner": {"has": "kabir"}, "proposal_due": {"has": "thursday"}, "cost_per_lead": 900}}
B5 = dict(
    id="B5", cap="EXTRACT", title="Find the decisions in a long meeting transcript",
    what="Long input: a few facts hidden in a lot of talk, with one misleading number (60,000 was discussed, 45,000 was decided).",
    where="AutoFlow MKT-1 Recordings into posts (transcripts), call notes, long email threads.", needs="later", json=True, max_tokens=200,
    system="You read a meeting transcript and pull out what was decided. Use only the transcript. Answer with JSON only.",
    user="""Transcript:
'''{{input}}'''

Return JSON: {"retainer_per_month": number, "retainer_months": number, "start_date": exact words, "proposal_owner": name, "proposal_due": exact words, "cost_per_lead": number}""",
    cases=[c(transcript(40), B5_CHECK, crit=["json.retainer_per_month"], core=True, note="About 500 words."),
           c(transcript(115), B5_CHECK, crit=["json.retainer_per_month"], note="About 1,400 words.")])

GROUPS = [A1, A3, A4, A5, A7, B1, B2, B3, B4, B5]
