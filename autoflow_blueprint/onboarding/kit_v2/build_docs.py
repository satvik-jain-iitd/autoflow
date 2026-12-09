#!/usr/bin/env python3
"""
build_docs.py - builds the AutoFlow Client Onboarding Kit documents as HTML.

Upload each HTML file to Google Drive with conversion on; it becomes a Google
Doc that keeps the AutoFlow look: ink cover band, wordmark, step tracker,
fact strip, numbered sections, fill-in boxes, callouts.

Brand tokens come from website/index.html in the autoflow repo.
Run:  python3 build_docs.py      (writes docs/*.html and prints a manifest)
"""
import base64
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INK, PAPER, SURFACE = "#101b22", "#f1f0ea", "#f7f6f1"
OR, ORL, ORI = "#d87543", "#e39a69", "#a4491e"
BLUE, BLUE2 = "#176b8a", "#8fc5d0"
BODY, MUTED, LINE = "#2c373c", "#4d5a5f", "#c9cbc3"
TINT, BTINT, BODYD = "#fbf1ea", "#e3eff2", "#c4cfcc"
F = "font-family:Archivo,Arial,sans-serif;"
M = "font-family:'IBM Plex Mono','Courier New',monospace;"


def _b64(name):
    with open(os.path.join(HERE, "assets", name), "rb") as f:
        return base64.b64encode(f.read()).decode()


LOGO, MARK = _b64("logo_dark.png"), _b64("mark.png")
STAGES = [("0", "Start"), ("1", "Prepare"), ("2", "Discover"), ("3", "Define"), ("4", "Design"),
          ("5", "Connect"), ("6", "Test"), ("7", "Launch"), ("8", "Review")]


# ---------------------------------------------------------------- components
def cover(kicker, t1, t2, purpose):
    return (f'<table style="border-collapse:collapse;width:100%;"><tr>'
            f'<td style="background:{INK};padding:20pt 22pt 22pt 22pt;border:1px solid {INK};">'
            f'<img src="data:image/png;base64,{LOGO}" width="150" height="32" alt="autoflow">'
            f'<p style="margin:18pt 0 4pt 0;line-height:1.2;"><span style="{M}font-size:8pt;color:{ORL};">{kicker}</span></p>'
            f'<p style="margin:0;line-height:1.05;"><span style="{F}font-size:27pt;font-weight:600;color:{PAPER};">{t1}</span></p>'
            f'<p style="margin:0 0 12pt 0;line-height:1.05;"><span style="{F}font-size:27pt;font-weight:600;color:{BLUE2};">{t2}</span></p>'
            f'<p style="margin:0;line-height:1.4;"><span style="{F}font-size:10.5pt;color:{BODYD};">{purpose}</span></p>'
            f'</td></tr></table>')


def tracker(cur):
    cells = ""
    for i, (n, s) in enumerate(STAGES):
        if i < cur:
            bg, fg, w = BTINT, BLUE, "500"
        elif i == cur:
            bg, fg, w = OR, INK, "700"
        else:
            bg, fg, w = PAPER, MUTED, "400"
        cells += (f'<td style="background:{bg};padding:5pt 2pt;border:2px solid #ffffff;text-align:center;width:11.1%;">'
                  f'<p style="margin:0;text-align:center;line-height:1.15;"><span style="{M}font-size:7pt;color:{fg};">{n}</span></p>'
                  f'<p style="margin:0;text-align:center;line-height:1.15;"><span style="{F}font-size:8pt;font-weight:{w};color:{fg};">{s}</span></p></td>')
    return (f'<p style="margin:0;font-size:3pt;line-height:1;">&nbsp;</p>'
            f'<table style="border-collapse:collapse;width:100%;"><tr>{cells}</tr></table>')


def glance(items):
    w = 100 / len(items)
    cells = "".join(
        f'<td style="background:{SURFACE};padding:7pt 9pt;border:2px solid #ffffff;border-top:2px solid {OR};width:{w:.1f}%;vertical-align:top;">'
        f'<p style="margin:0 0 2pt 0;line-height:1.2;"><span style="{M}font-size:7pt;color:{ORI};">{k}</span></p>'
        f'<p style="margin:0;line-height:1.3;"><span style="{F}font-size:9.5pt;font-weight:600;color:{INK};">{v}</span></p></td>'
        for k, v in items)
    return (f'<p style="margin:0;font-size:3pt;line-height:1;">&nbsp;</p>'
            f'<table style="border-collapse:collapse;width:100%;"><tr>{cells}</tr></table>')


class Doc:
    def __init__(self):
        self.h, self.n = [], 0

    def add(self, html):
        self.h.append(html)
        return self

    def h2(self, text):
        self.n += 1
        return self.add(f'<h2 style="{F}color:{INK};font-size:15pt;font-weight:600;margin:20pt 0 6pt 0;">'
                        f'<span style="{M}color:{OR};font-size:10pt;font-weight:500;">{self.n:02d} /</span> {text}</h2>')

    def p(self, text, size="10.5pt", color=BODY):
        return self.add(f'<p style="{F}color:{color};font-size:{size};line-height:1.5;margin:3pt 0 7pt 0;">{text}</p>')

    def small(self, text):
        return self.p(text, "9pt", MUTED)

    def bullets(self, items):
        lis = "".join(f'<li style="{F}color:{BODY};font-size:10.5pt;line-height:1.5;margin:2pt 0;">{t}</li>' for t in items)
        return self.add(f'<ul style="margin:2pt 0 8pt 0;">{lis}</ul>')

    def callout(self, label, text, tone="orange"):
        bar, bg, lab = {"orange": (OR, TINT, ORI), "blue": (BLUE, BTINT, BLUE), "ink": (INK, PAPER, INK)}[tone]
        return self.add(
            f'<table style="border-collapse:collapse;width:100%;margin:6pt 0 8pt 0;"><tr>'
            f'<td style="background:{bar};width:1.2%;padding:0;border:1px solid {bar};font-size:1pt;">&nbsp;</td>'
            f'<td style="background:{bg};padding:9pt 12pt;border:1px solid {bg};">'
            f'<p style="margin:0 0 3pt 0;line-height:1.2;"><span style="{M}font-size:7.5pt;color:{lab};">{label}</span></p>'
            f'<p style="margin:0;line-height:1.45;"><span style="{F}font-size:10.5pt;color:{BODY};">{text}</span></p></td></tr></table>')

    def form(self, rows, lw=34, h=24):
        out = ""
        for row in rows:
            label, hint = row[0], (row[1] if len(row) > 1 else "")
            hh = row[2] if len(row) > 2 else h
            hint_html = f'<br><span style="{F}font-size:8.5pt;font-weight:400;color:{MUTED};">{hint}</span>' if hint else ""
            out += (f'<tr><td style="background:{PAPER};padding:6pt 9pt;border:1px solid {LINE};width:{lw}%;vertical-align:top;">'
                    f'<span style="{F}font-size:10pt;font-weight:600;color:{INK};">{label}</span>{hint_html}</td>'
                    f'<td style="padding:6pt 9pt;border:1px solid {LINE};height:{hh}pt;"><span style="{F}font-size:10pt;color:{BODY};">&nbsp;</span></td></tr>')
        return self.add(f'<table style="border-collapse:collapse;width:100%;margin:4pt 0 8pt 0;">{out}</table>')

    def table(self, headers, rows, widths=None, bold_first=False, h=None):
        ths = ""
        for i, hd in enumerate(headers):
            w = f"width:{widths[i]}%;" if widths else ""
            ths += (f'<td style="background:{INK};padding:6pt 8pt;border:1px solid {INK};{w}">'
                    f'<span style="{F}font-size:9pt;font-weight:600;color:#ffffff;">{hd}</span></td>')
        body = ""
        for r in rows:
            tds = ""
            for i, c in enumerate(r):
                first = bold_first and i == 0
                bg = f"background:{PAPER};" if first else ""
                weight = "600" if first else "400"
                col = INK if first else BODY
                hh = f"height:{h}pt;" if h and not c else ""
                tds += (f'<td style="{bg}padding:6pt 8pt;border:1px solid {LINE};vertical-align:top;{hh}">'
                        f'<span style="{F}font-size:9.5pt;font-weight:{weight};color:{col};">{c if c else "&nbsp;"}</span></td>')
            body += f"<tr>{tds}</tr>"
        return self.add(f'<table style="border-collapse:collapse;width:100%;margin:4pt 0 10pt 0;"><tr>{ths}</tr>{body}</table>')

    def checks(self, items, third="Proof or notes"):
        rows = [[f'<span style="font-size:12pt;color:{OR};">&#9744;</span>', t, ""] for t in items]
        return self.table(["", "Check", third], rows, widths=[5, 57, 38])

    def ticks(self, options, cols=3):
        w = 100 / cols
        rows = ""
        for i in range(0, len(options), cols):
            chunk = options[i:i + cols] + [""] * (cols - len(options[i:i + cols]))
            rows += "<tr>" + "".join(
                f'<td style="background:{SURFACE};padding:5pt 8pt;border:2px solid #ffffff;width:{w:.1f}%;">'
                f'<span style="{F}font-size:10pt;color:{BODY};">{("<span style=color:" + OR + ">&#9744;</span> " + o) if o else "&nbsp;"}</span></td>'
                for o in chunk) + "</tr>"
        return self.add(f'<table style="border-collapse:collapse;width:100%;margin:2pt 0 8pt 0;">{rows}</table>')

    def q(self, n, text, hint=""):
        self.add(f'<p style="margin:12pt 0 2pt 0;line-height:1.4;"><span style="{M}font-size:9pt;color:{OR};">Q{n}</span>'
                 f'<span style="{F}font-size:10.5pt;font-weight:600;color:{INK};">&nbsp; {text}</span></p>')
        if hint:
            self.add(f'<p style="margin:0 0 3pt 0;line-height:1.3;"><span style="{F}font-size:9pt;color:{MUTED};">{hint}</span></p>')
        return self

    def box(self, h=34, text=""):
        return self.add(f'<table style="border-collapse:collapse;width:100%;margin:2pt 0 6pt 0;"><tr>'
                        f'<td style="padding:7pt 10pt;border:1px solid {LINE};height:{h}pt;vertical-align:top;">'
                        f'<span style="{F}font-size:10pt;color:{BODY};line-height:1.5;">{text or "&nbsp;"}</span></td></tr></table>')

    def html(self, code):
        foot = (f'<p style="margin:26pt 0 0 0;font-size:2pt;line-height:1;border-top:1px solid {LINE};">&nbsp;</p>'
                f'<p style="margin:4pt 0 0 0;line-height:1.3;"><img src="data:image/png;base64,{MARK}" width="13" height="13" alt="">'
                f'<span style="{F}font-size:8pt;color:{MUTED};">&nbsp; <b style="color:{INK};">auto</b><span style="color:{BLUE};">flow</span>'
                f' &nbsp;·&nbsp; Less busywork. More progress. &nbsp;·&nbsp; autoflow.satvik-jain.com</span>'
                f'<span style="{M}font-size:7pt;color:{MUTED};"> &nbsp;·&nbsp; KIT {code}</span></p>')
        return (f'<html><head><meta charset="utf-8"></head><body style="{F}">' + "".join(self.h) + foot + "</body></html>")


def new(cur, kicker, t1, t2, purpose, facts, show_tracker=True):
    d = Doc()
    d.add(cover(kicker, t1, t2, purpose))
    if show_tracker:
        d.add(tracker(cur))
    d.add(glance(facts))
    return d


# ------------------------------------------------------------------ documents
def welcome():
    d = new(0, "STEP 0 OF 8 · START HERE", "Welcome to", "your onboarding",
            "Eight short steps take us from our first conversation to an automation that runs in your business, with a person in control.",
            [("WHO READS IT", "You and your team"), ("WHEN", "Before anything else"), ("TIME", "5 minutes"),
             ("YOU GET", "A clear picture of what happens next")])
    d.h2("What we are doing together")
    d.p("There is a job in your business that is repeated every day and eats time. We will build a system that does the routine "
        "part of that job, and asks a person before anything sensitive goes out. This page shows the path, one step at a time.")
    d.h2("The eight steps")
    d.table(["Step", "What happens", "What we need from you", "Your time (about)"], [
        ["1 Prepare", "You answer 12 short questions about your business.", "Your answers, by email.", "10 minutes"],
        ["2 Discover", "A call. We find the one problem worth solving first and show you a working example.", "The people who know the problem best, on the call.", "45 minutes"],
        ["3 Define", "Together we fill in the Business Requirements Workbook: your services, people, rules and goals.", "Facts about how you work. No passwords.", "30 minutes"],
        ["4 Design", "We send a short design with scope, price and timeline.", "Your written approval, or your changes.", "15 minutes"],
        ["5 Connect", "On a call, you connect your tools inside your own accounts while we guide you.", "The person who manages your tools.", "30 to 45 minutes"],
        ["6 Test", "You try the system in test mode with a checklist. Nothing reaches your customers.", "A pass or fail on each test.", "30 minutes"],
        ["7 Launch", "We switch it on together and hand over a short guide.", "Your go-ahead.", "30 minutes"],
        ["8 Review", "After 30 days we compare results with the targets we agreed.", "Your feedback.", "30 minutes"],
    ], widths=[14, 40, 30, 16], bold_first=True)
    d.h2("Three kinds of things we ask for")
    d.p("We keep them apart on purpose, so the right person can handle each one.")
    d.table(["Kind", "What it is", "Where it goes", "Steps"], [
        ["Information", "How your business works: services, people, rules, goals.", "Business Requirements Workbook", "1 to 3"],
        ["Decisions", "Your approval of the design, the test results and the go-live.", "Approval email, Testing Checklist, Go-Live Checklist", "4, 6, 7"],
        ["Access", "Connecting your tools to the system.", "Done live on a call, inside your own accounts. Tracked in the Access Checklist.", "5"],
    ], widths=[15, 35, 40, 10], bold_first=True)
    d.callout("A PASSWORD NEVER GOES IN A DOCUMENT",
              "We will never ask you to type a password, key or code into a document, an email or a chat. "
              "You enter it yourself, in your own account, while we guide you on a call.")
    d.h2("What you can count on")
    d.bullets(["Nothing reaches your customers until you approve the go-live.",
               "A person on your team approves anything about price, advice or promises.",
               "The system runs in your own accounts. You own it.",
               "Every system is tried on made-up examples, written for your business, before it touches real ones.",
               "You can pause the system at any time. We show you how."])
    d.h2("Who is who")
    d.table(["Role", "Name", "Best way to reach"], [
        ["AutoFlow lead", "", ""], ["Your main contact", "", ""],
        ["Your approver (says yes to replies)", "", ""], ["Your tool admin (can connect accounts)", "", ""]],
        widths=[38, 31, 31], bold_first=True, h=18)
    d.h2("Where everything lives")
    d.table(["Folder", "What is inside"], [
        ["0 Start here", "This page and the Onboarding Tracker"],
        ["1 Prepare", "Pre-Discovery Questionnaire"],
        ["2 Discover", "Discovery Call Guide and Discovery Summary"],
        ["3 Define", "Business Requirements Workbook"],
        ["4 Design", "Solution Design Summary and Approval Email"],
        ["5 Connect", "Access Checklist and Access Setup Guide"],
        ["6 Test", "Testing Checklist"],
        ["7 Launch", "Go-Live Checklist and Handover Guide"],
        ["8 Review", "30-Day Review and Change Request"]], widths=[26, 74], bold_first=True)
    return d


def questionnaire():
    d = new(1, "STEP 1 OF 8 · PREPARE", "Pre-Discovery", "Questionnaire",
            "Twelve short questions, so our first call is about your business and not about ours.",
            [("WHO FILLS IT", "You"), ("WHEN", "Before our first call"), ("TIME", "10 minutes"),
             ("YOU GET", "A call that starts where it matters")])
    d.callout("HOW TO FILL THIS IN", "Short answers are perfect. Skip anything you are not sure about. "
              "Please do not write any passwords here.", "blue")
    d.form([("Business name",), ("Your name and role",), ("Date",)], h=18)
    d.h2("About your business")
    d.q(1, "What do you sell, and to whom?", "One or two lines.")
    d.box(34)
    d.q(2, "How many people work in the business?")
    d.ticks(["1 to 5", "6 to 20", "21 to 50", "51 to 150", "More than 150"], 5)
    d.q(3, "Which tools do you use every day?", "Tick all that apply.")
    d.ticks(["Gmail or Outlook", "WhatsApp Business", "Website form", "Instagram or Facebook", "Google Sheets or Excel",
             "A CRM: ____________", "Shopify or WooCommerce", "Tally, Zoho, QuickBooks or Xero", "Google Calendar or Calendly",
             "Slack or Teams", "Telegram", "Other: ____________"], 3)
    d.h2("Where the time goes")
    d.q(4, "What is the one task your team repeats every day that you wish happened by itself?")
    d.box(34)
    d.q(5, "Roughly how many hours a week does it take, across the team?", "Your best guess is fine.")
    d.box(18)
    d.q(6, "Which of these hurt today?", "Tick up to three.")
    d.table(["", "Area", "Problem"], [[f'<span style="font-size:12pt;color:{OR};">&#9744;</span>', a, b] for a, b in [
        ("Sales", "Enquiries wait too long for a first reply"),
        ("Sales", "Leads go quiet and nobody follows up"),
        ("Sales", "Booking a first meeting takes many messages"),
        ("Support", "Customers keep asking where their order or case stands"),
        ("Support", "People miss appointments"),
        ("Support", "We rarely ask for reviews"),
        ("Finance", "We chase clients for documents every month"),
        ("Finance", "Bills and receipts are typed in by hand"),
        ("Finance", "Invoices are paid late, and chasing is awkward"),
        ("Finance", "Filing and renewal dates sneak up on us"),
        ("Operations", "Starting work with a new client takes days of emails"),
        ("Marketing", "We have things to say (calls, videos, stories) but rarely post")]], widths=[5, 20, 75])
    d.q(7, "If that problem disappeared tomorrow, what would change for you?")
    d.box(34)
    d.h2("New enquiries")
    d.small("Skip this part if enquiries are not your problem.")
    d.q(8, "Where do new enquiries come from?")
    d.ticks(["Website form", "Email", "WhatsApp", "Phone", "Instagram or Facebook", "Ads", "Walk-ins", "Referrals", "Other"], 3)
    d.q(9, "About how many new enquiries do you get in a week?")
    d.box(18)
    d.q(10, "How fast do you usually send the first reply?")
    d.ticks(["Under 5 minutes", "Within an hour", "Same day", "Next day or later", "Not sure"], 5)
    d.h2("Decisions")
    d.q(11, "Who decides on a tool like this, and who would use it day to day?")
    d.form([("Decides",), ("Uses it every day",)], h=18)
    d.q(12, "Is there anything we must never automate, or never say to your customers?",
        "For example: prices, discounts, medical or legal advice.")
    d.box(34)
    d.callout("THANK YOU", "Please send this back before our call, or bring it with you.", "blue")
    return d


def call_guide():
    d = new(2, "STEP 2 OF 8 · DISCOVER", "Discovery", "Call Guide",
            "One call to find the problem worth solving first, agree how we will measure success, and decide the next step.",
            [("WHO LEADS", "AutoFlow"), ("WHEN", "Our first call"), ("TIME", "45 minutes"),
             ("YOU GET", "A written summary and a clear next step")])
    d.form([("Client",), ("People on the call",), ("Date",), ("AutoFlow lead",)], h=18)
    d.h2("Agenda")
    d.table(["Minutes", "Part", "What we do"], [
        ["0 to 3", "Welcome", "Why we are here and how the call runs"],
        ["3 to 10", "Your business", "You walk us through how work flows today"],
        ["10 to 20", "The biggest problem", "We find the one that costs the most"],
        ["20 to 30", "A working example", "We show a system on examples written for your industry"],
        ["30 to 35", "Success", "We agree what solved means, in numbers"],
        ["35 to 42", "Practical facts", "Tools, people and rules"],
        ["42 to 45", "Next step", "What happens after this call"]], widths=[14, 26, 60], bold_first=True)
    d.h2("Welcome")
    d.callout("SAY", "Thank you for your time. I would like to understand how your business runs today, find the one thing that costs "
              "you the most time or money, and show you one example. At the end we agree a next step only if it makes sense.", "blue")
    d.h2("Your business, in your words")
    d.table(["Ask", "Notes"], [
        ["Walk me through what happens from the moment someone first hears about you to the moment they pay.", ""],
        ["Where does it get stuck or slow?", ""],
        ["Who does that work today? How many hours a week?", ""],
        ["What happens when that person is on leave or busy?", ""]], widths=[45, 55], h=30)
    d.h2("The biggest problem")
    d.small("Ask only about the areas that came up. Write the answers in the client's own words.")
    d.table(["Area", "Ask", "How often?", "What does it cost?"], [
        ["Sales", "When an enquiry comes in at 9 pm on a Saturday, what happens?", "", ""],
        ["Sales", "How many leads went quiet last month without a follow-up?", "", ""],
        ["Support", "How many messages a day ask where something stands?", "", ""],
        ["Support", "How many appointments are missed in a month?", "", ""],
        ["Finance", "How many clients do you chase for documents each month?", "", ""],
        ["Finance", "How much money is overdue right now?", "", ""],
        ["Operations", "How long is it from a yes to the work starting?", "", ""],
        ["Marketing", "When did you last post? What stopped you?", "", ""]], widths=[14, 44, 18, 24], bold_first=True)
    d.callout("SAY IT BACK", "So the biggest problem is ________, it happens ________ times a ________, and it costs about ________. Is that right?")
    d.h2("A working example")
    d.small("Show only the system that matches the biggest problem. For new enquiries, show these four moments.")
    d.table(["#", "What we show", "What to point at"], [
        ["1", "A new enquiry arrives", "The reply within seconds, the lead record, the team alert"],
        ["2", "Someone asks: how much does it cost?", "The draft waits for a person. Approve it together."],
        ["3", "The same person writes again", "No second record. The alert is marked urgent."],
        ["4", "A spam message arrives", "Nothing disturbs the team."]], widths=[6, 40, 54], bold_first=True)
    d.callout("ASK", "What would you change about this for your business?", "blue")
    d.box(44)
    d.h2("How we will measure success")
    d.table(["Measure", "Today (your estimate)", "Target after 30 days"], [
        [f'<span style="color:{MUTED};">For example: time to first reply</span>', "", ""], ["", "", ""], ["", "", ""]],
        widths=[40, 30, 30], h=20)
    d.h2("Practical facts")
    d.form([("Tools that hold the information", "Inbox, form, sheet, CRM, accounting"), ("Who can connect those tools",),
            ("Who approves replies",), ("Anything we must never say or send",)], h=22)
    d.h2("Next step")
    d.callout("SAY", "Next, we fill in the Business Requirements Workbook together, and I send you a short design. Nothing is built "
              "until you approve it, and nothing reaches your customers until you say so.", "blue")
    d.form([("Next step agreed",), ("Date",), ("Who does it",)], h=18)
    return d


def call_summary():
    d = new(2, "STEP 2 OF 8 · DISCOVER", "Discovery", "Summary",
            "What we heard on our call, in your words, and what happens next.",
            [("WHO WRITES IT", "AutoFlow"), ("WHEN", "After the discovery call"), ("TIME", "5 minutes to read"),
             ("YOU GET", "A record you can correct")])
    d.form([("Client",), ("Call date",), ("People on the call",)], h=18)
    d.h2("What we heard")
    d.form([("The problem, in your words", "", 40), ("How often it happens",), ("What it costs today", "Your estimate"),
            ("Who handles it today",)])
    d.h2("What we suggest solving first")
    d.form([("System",), ("Area", "Marketing, Sales, Support, Finance or Operations"), ("Why this one first", "", 34)])
    d.h2("How we will know it worked")
    d.table(["Measure", "Today (your estimate)", "Target after 30 days"], [["", "", ""], ["", "", ""], ["", "", ""]],
            widths=[40, 30, 30], h=20)
    d.h2("What happens next")
    d.table(["Step", "What", "When", "Who"], [
        ["3 Define", "We fill in the Business Requirements Workbook together", "", ""],
        ["4 Design", "We send the Solution Design Summary for your approval", "", ""],
        ["5 Connect", "We connect your tools on a call", "", ""]], widths=[14, 50, 18, 18], bold_first=True)
    d.h2("What we need from you")
    d.checks(["Tell us if anything above is wrong", "Pick a time for the requirements session",
              "Tell us who will approve the design"], third="Done on")
    d.callout("IF WE GOT SOMETHING WRONG", "Reply and tell us. The design is built on this summary, so it has to be right.")
    return d


def design_summary():
    d = new(4, "STEP 4 OF 8 · DESIGN", "Solution Design", "Summary",
            "Exactly what we will build, what it will never do, and what it costs. Approve it before any work starts.",
            [("WHO WRITES IT", "AutoFlow"), ("WHEN", "After the workbook is complete"), ("TIME", "15 minutes to read"),
             ("YOU GET", "A fixed scope to approve")])
    d.form([("Client",), ("System", "For example: Enquiry Desk"), ("Version",), ("Date",)], h=18)
    d.h2("The problem we are solving")
    d.form([("In your words", "", 36), ("How often it happens",), ("What it costs today", "Your estimate")])
    d.h2("What the system will do")
    d.table(["Step", "What happens", "Who is involved"], [
        ["1", "A new enquiry arrives by [channel]", "Nobody"],
        ["2", "It is recorded against the person, with no duplicates", "Nobody"],
        ["3", "The system works out what they want and which details are missing", "Nobody"],
        ["4", "It writes a reply in your tone", "Nobody"],
        ["5", "Anything about price or advice waits for approval", "[Approver] approves"],
        ["6", "The reply is sent and the right person is alerted", "[Owner] is alerted"],
        ["7", "A daily summary shows enquiries, replies and approvals still waiting", "[Reader] reads it"]],
        widths=[8, 60, 32], bold_first=True)
    d.small("The steps above are for an enquiry system. We rewrite them for the system you chose.")
    d.h2("What it will not do")
    d.bullets(["It never states prices, discounts, or medical, legal or tax advice without a person's approval.",
               "It does not answer existing customers' service questions. It passes them to [name].",
               "It does not use [channels left for later] in this version."])
    d.h2("Tools it will connect to")
    d.table(["Tool", "What for", "Who on your side"], [["", "", ""], ["", "", ""], ["", "", ""], ["", "", ""]],
            widths=[30, 45, 25], h=18)
    d.callout("ACCESS IS HANDLED SEPARATELY", "This page lists tool names only. We connect each tool in step 5, live on a call, "
              "inside your own accounts. No passwords are written here.", "blue")
    d.h2("Rules you have set")
    d.form([("Simple thank-you replies may go out without approval", "Yes, or no: approve everything at first"),
            ("Who approves",), ("Working hours",), ("Words or topics never to use",), ("Reply tone", "", 30)])
    d.h2("How we will test it")
    d.p("We replay at least 40 made-up messages written for your business. They include price questions, urgent messages, "
        "repeats and spam. The system must label at least 9 in 10 correctly and take the right action at least 19 in 20 times. "
        "It must send no reply about price or advice without approval. Then you test it yourself with the Testing Checklist.")
    d.h2("What success looks like after 30 days")
    d.table(["Measure", "Today", "Target"], [["", "", ""], ["", "", ""], ["", "", ""]], widths=[50, 25, 25], h=18)
    d.h2("Timeline and price")
    d.form([("Build ready by",), ("Your testing",), ("Go-live",), ("Price",), ("What the price covers", "", 30),
            ("Running costs you pay directly", "For example: AI usage and your n8n plan")])
    d.h2("Approval")
    d.callout("HOW TO APPROVE", "Reply Approved to our email, or sign below. Tell us what to change if anything is not right.")
    d.form([("Approved by",), ("Date",)], h=20)
    return d


def approval_email():
    d = new(4, "STEP 4 OF 8 · DESIGN", "Approval", "Email",
            "A short email that asks for a clear yes before any building starts.",
            [("WHO SENDS IT", "AutoFlow"), ("WHEN", "With the Solution Design Summary"), ("TIME", "2 minutes"),
             ("YOU GET", "A written yes")])
    d.h2("Subject line")
    d.box(16, "[Client name] and AutoFlow: please approve the design for [system name]")
    d.h2("Email")
    d.box(200, "Hi [first name],<br><br>Thank you for the call on [date]. Attached is the design for [system name]. In short:<br><br>"
               "<b>The problem:</b> [their words]<br>"
               "<b>What it will do:</b> [one line]<br>"
               "<b>What it will never do without your approval:</b> state prices, give advice or make promises.<br>"
               "<b>What we need from you:</b> [list, one line each]<br>"
               "<b>Test first:</b> everything runs in test mode until you approve the go-live. Nothing reaches your customers before that.<br>"
               "<b>Timeline:</b> build by [date], your testing on [date], go-live on [date].<br>"
               "<b>Price:</b> [amount and what it covers].<br><br>"
               "If it looks right, please reply <b>Approved</b>. If anything should change, reply with the change and we will update the design.<br><br>"
               "Thanks,<br>[Your name]<br>AutoFlow")
    d.h2("What counts as approval")
    d.p("A reply that says Approved, from the person named as decision maker in the Business Requirements Workbook. "
        "Save the reply in the client's folder. Building starts after it arrives.")
    return d


def access_guide():
    d = new(5, "STEP 5 OF 8 · CONNECT", "Access Setup", "Guide",
            "How each tool gets connected, step by step, without anyone sharing a password.",
            [("WHO DOES IT", "Your tool admin, with AutoFlow guiding"), ("WHEN", "On the access call"), ("TIME", "30 to 45 minutes"),
             ("YOU GET", "Every tool connected and tested")])
    d.h2("Four safety rules")
    d.table(["#", "Rule", "Why"], [
        ["1", "You type every password and key yourself, in your own account.", "We never see it, and it is never written down."],
        ["2", "Nothing secret goes into a document, an email or a chat.", "Those can be forwarded and searched."],
        ["3", "We ask for the smallest access that does the job.", "Less access means less risk."],
        ["4", "You can remove our access at any time.", "You stay in control. Section 10 shows how."]],
        widths=[6, 52, 42], bold_first=True)
    d.h2("Your n8n workspace")
    d.p("n8n is the tool that runs your automation. The workspace is yours, and we build inside it.")
    d.table(["Step", "What you do"], [
        ["1", "Create an n8n Cloud account at n8n.io with your work email and your own payment card."],
        ["2", "Open Settings, then Users, and invite the AutoFlow address we give you on the call."],
        ["3", "Tell us when the invite is sent. We accept it and confirm we can see the workspace."]],
        widths=[10, 90], bold_first=True)
    d.small("If you would rather we host it for you, tell us. We will explain what changes.")
    d.h2("Email inbox")
    d.p("Used to send replies, and to read new enquiries if email is one of your channels.")
    d.table(["If you use", "How we connect it on the call"], [
        ["Gmail or Google Workspace", "You click Sign in with Google inside n8n and choose the inbox. If that is not possible, you create an "
         "app password in your Google account (2-Step Verification must be on) and paste it straight into n8n."],
        ["Outlook or Microsoft 365", "You click Sign in with Microsoft inside n8n. Your IT admin may need to approve it first."],
        ["Another mail provider", "You enter the mailbox's incoming and outgoing mail settings into n8n yourself."]],
        widths=[30, 70], bold_first=True)
    d.h2("Team chat for alerts and approvals")
    d.table(["If you use", "How we connect it on the call"], [
        ["Telegram", "In Telegram, open a chat with BotFather and send /newbot. Pick a name and a username that ends in bot. "
         "BotFather shows a token: paste it into n8n, nowhere else. Then create a group, add the bot and your approvers."],
        ["Slack", "A Slack admin approves the connection from inside n8n and picks the channel for alerts."],
        ["Email only", "Nothing to set up. Alerts go to the address you give us."]], widths=[20, 80], bold_first=True)
    d.h2("Website form")
    d.table(["Option", "What it means", "Who does it"], [
        ["A. Our form", "We give you a link to a ready form. You add a button or link to it on your site.", "You or your web person"],
        ["B. Your form", "Your existing form sends a copy of each submission to an address we provide.", "Your web person"],
        ["C. Form by email", "Your form already emails you. We read those emails from the inbox above.", "Nobody"]],
        widths=[20, 55, 25], bold_first=True)
    d.h2("WhatsApp Business")
    d.p("WhatsApp can be added after the first version is live. It needs a Meta business account and a number set up on the "
        "WhatsApp Business Platform, and Meta may ask to verify your business, which can take days. Replies sent more than "
        "24 hours after the customer's last message must use a template that Meta has approved. We check all of this with you before we start.")
    d.h2("Lead list, calendar and other tools")
    d.table(["Tool", "How we connect it on the call"], [
        ["Google Sheets or Google Calendar", "You sign in with Google inside n8n and pick the sheet or calendar."],
        ["A CRM", "You create a connection for AutoFlow inside the CRM with only the rights it needs, and paste its key into n8n."],
        ["Accounting software", "You approve a connection from inside n8n. We never ask for bank logins."],
        ["Online store", "You create a private app or connection in the store admin with read access to orders."]],
        widths=[32, 68], bold_first=True)
    d.h2("AI model")
    d.p("The system uses an AI model to read and draft messages. We recommend an account in your name, with a monthly spending "
        "limit, so the cost goes to you directly with no mark-up. You create the key and paste it into n8n on the call.")
    d.h2("After the call")
    d.checks(["Every tool on the Access Checklist is marked Tested", "A test message went out and came back on each channel",
              "You know where each connection lives: inside your n8n workspace, under Credentials"], third="Date")
    d.h2("How to remove our access")
    d.table(["What", "How"], [
        ["n8n workspace", "Settings, then Users. Remove the AutoFlow user."],
        ["Google or Microsoft sign-in", "Open your account's security page and remove n8n from connected apps."],
        ["App password", "Open your Google account's app passwords page and delete the one named for AutoFlow."],
        ["Telegram bot", "Send /revoke to BotFather and choose the bot."],
        ["Any key (CRM, AI model, store)", "Delete or regenerate the key in that tool's settings."]], widths=[32, 68], bold_first=True)
    return d


def golive():
    d = new(7, "STEP 7 OF 8 · LAUNCH", "Go-Live", "Checklist",
            "Everything that must be true before, during and just after we switch the system on.",
            [("WHO FILLS IT", "AutoFlow, with you watching"), ("WHEN", "Go-live day"), ("TIME", "30 minutes"),
             ("YOU GET", "A system that is live, with proof")])
    d.form([("Client",), ("System",), ("Go-live date",)], h=18)
    d.h2("Before we switch on")
    d.checks(["You approved the design in writing", "You finished the Testing Checklist with no open must-fix items",
              "The replay of made-up examples passed, and no reply skipped a needed approval",
              "Every connection is yours, not an AutoFlow test account",
              "Settings were read out with you: business facts, services, owners, approver, hours",
              "A test failure reached the team as an alert", "The pause switch was tested: on means nothing runs",
              "A backup of every workflow is saved"])
    d.h2("Switching on")
    d.checks(["Test mode is turned off, with you watching", "The main workflow is activated",
              "One real test from your own phone: reply received, alert received, record saved",
              "You know how to pause the system"])
    d.h2("The first week")
    d.table(["Day", "Check", "Done"], [
        ["1", "We read every run. Any error or wrong label is fixed or explained.", ""],
        ["2", "The daily summary arrived and matches the records.", ""],
        ["3", "We ask your approver: are approvals clear and quick?", ""],
        ["7", "A 15-minute call: what worked, what to change.", ""]], widths=[10, 70, 20], bold_first=True)
    d.h2("Sign-off")
    d.form([("Live and accepted by",), ("Date",)], h=20)
    return d


def handover():
    d = new(7, "STEP 7 OF 8 · LAUNCH", "Handover", "Guide",
            "What your system does, what you will see each day, how to pause it and who to call.",
            [("WHO WRITES IT", "AutoFlow"), ("WHEN", "Go-live day"), ("TIME", "5 minutes to read"),
             ("YOU GET", "Everything your team needs on one page")])
    d.h2("What your system does")
    d.box(44, f'<span style="color:{MUTED};">Two or three plain sentences: when it runs, what it does, what it writes.</span>')
    d.h2("What you will see each day")
    d.table(["What", "Where", "What to do"], [
        ["A team alert for each new enquiry", "[Team chat]", "Pick it up if you are the owner named in the alert"],
        ["An approval request", "[Approver's chat]", "Open the link. Approve, edit or reject."],
        ["A daily summary", "[Team chat], every morning", "Check that nothing is waiting for approval"],
        ["An error alert", "[Team chat]", "Tell AutoFlow. Nothing wrong is sent while it is being fixed."]],
        widths=[32, 28, 40], bold_first=True)
    d.h2("How to approve a reply")
    d.table(["Step", "What you do"], [
        ["1", "Open the link in the approval message."],
        ["2", "Read the draft. Change the text in the box if you want to."],
        ["3", "Choose Approve or Reject and submit. An approved reply is sent at once."]], widths=[10, 90], bold_first=True)
    d.h2("How to pause the system")
    d.callout("TO STOP EVERYTHING", "Open your n8n workspace, open the workflow named [main workflow], and switch Active off. "
              "New messages are then left untouched until you switch it back on. Or message us and we will do it.")
    d.h2("If something looks wrong")
    d.table(["You see", "Do this"], [
        ["A reply that is wrong", "Reject it. Forward the example to AutoFlow."],
        ["No alert for a real enquiry", "Check the daily summary, then tell AutoFlow with the time it arrived."],
        ["The same alert twice", "Tell AutoFlow. It is safe to ignore the second one."]], widths=[35, 65], bold_first=True)
    d.h2("Who looks after what")
    d.table(["You", "AutoFlow"], [
        ["Approving replies", "Fixing errors and wrong labels"],
        ["Telling us when services, prices or hours change", "Updating the settings"],
        ["Paying for your n8n plan and AI usage directly", "Checking the system's health every two weeks"]], widths=[50, 50])
    d.h2("Who to call")
    d.form([("AutoFlow contact",), ("Best way to reach us",), ("Your approver",), ("Your backup approver",)], h=18)
    return d


def review30():
    d = new(8, "STEP 8 OF 8 · REVIEW", "30-Day", "Review",
            "One month after go-live, we compare the results with the targets we agreed and decide what comes next.",
            [("WHO FILLS IT", "AutoFlow, with you"), ("WHEN", "30 days after go-live"), ("TIME", "30 minutes"),
             ("YOU GET", "Results against targets, and a next step")])
    d.form([("Client",), ("System",), ("Live since",), ("Review date",)], h=18)
    d.h2("Did we solve the problem?")
    d.table(["Measure", "Before", "Now (measured)", "Target", "Met?"], [["", "", "", "", ""]] * 3, widths=[34, 16, 18, 16, 16], h=20)
    d.h2("Numbers from the system")
    d.table(["Item", "Last 30 days"], [["Messages handled", ""], ["Replies sent without help", ""], ["Replies approved by a person", ""],
            ["Times the AI was unavailable and a fixed message went out", ""], ["Errors", ""]], widths=[70, 30], bold_first=True)
    d.h2("What your team says")
    d.table(["Question", "Answer"], [["What saves you the most time?", ""], ["What annoys you?", ""],
            ["What do you still do by hand that you wish you did not?", ""]], widths=[45, 55], h=30)
    d.h2("Next step")
    d.form([("The next system that would help most",), ("Area", "Marketing, Sales, Support, Finance or Operations"),
            ("Why", "", 30)])
    d.ticks(["Interested: send a design", "Not now", "Later, on: ________"], 3)
    d.form([("Agreed by",), ("Date",)], h=20)
    return d


def change_request():
    d = new(8, "STEP 8 OF 8 · REVIEW", "Change", "Request",
            "How to ask for a change after go-live, and how we price and approve it.",
            [("WHO FILLS IT", "You ask, AutoFlow assesses"), ("WHEN", "Any time the scope changes"), ("TIME", "10 minutes"),
             ("YOU GET", "A clear price and date before any work starts")])
    d.form([("Client",), ("System",), ("Request number", "CR-"), ("Date",)], h=18)
    d.h2("What you would like to change")
    d.box(50)
    d.h2("Why")
    d.ticks(["A new channel or tool", "A new rule", "Something is not working as expected", "A new use case", "Other: ________"], 3)
    d.h2("Our assessment")
    d.form([("Inside the current scope?", "Yes, no charge. Or no, priced below."), ("What changes in the system", "", 30),
            ("Size", "Small, medium or large"), ("Risk to what already works", "None, low, or needs re-testing"), ("Price",),
            ("Ready by",)])
    d.h2("Approval")
    d.callout("HOW TO APPROVE", "Reply Approved with the request number, or sign below. Work starts after approval. "
              "Every change is tried in test mode before it goes live.")
    d.form([("Approved by",), ("Date",)], h=20)
    return d


def playbook():
    d = new(0, "INTERNAL · AUTOFLOW ONLY", "Onboarding", "Playbook",
            "How to run a client through the eight steps: what to prepare, what to say, what to send and when a step is done.",
            [("WHO USES IT", "AutoFlow"), ("WHEN", "Every new client"), ("SHARE WITH CLIENT", "No"),
             ("OUTCOME", "A live system and a happy client")], show_tracker=False)
    d.h2("Set up the client folder")
    d.table(["Step", "What to do"], [
        ["1", "Copy the whole Client Onboarding Kit folder. Name the copy: [Client name] Onboarding."],
        ["2", "Share only the numbered folders 0 to 8 with the client. Keep the Internal folder private."],
        ["3", "Fill in Who is who in the Welcome page and the People tab of the Onboarding Tracker."]], widths=[10, 90], bold_first=True)
    d.h2("The eight steps, from our side")
    d.table(["Step", "Before", "During", "Send after", "Done when"], [
        ["1 Prepare", "Send the Welcome page and the Questionnaire.", "Nothing.", "A thank-you and the call invite.", "The Questionnaire is back, or the call is booked without it."],
        ["2 Discover", "Read the Questionnaire. Make a demo dataset for their industry. Rehearse the demo once.", "Follow the Discovery Call Guide. Show one system only.", "The Discovery Summary.", "The client confirms the summary is right."],
        ["3 Define", "Pre-fill the workbook from the call notes.", "Share your screen. Fill the tabs in order. Never ask for passwords.", "A link to the finished workbook.", "Every tab is filled or marked not needed."],
        ["4 Design", "Write the Solution Design Summary from the workbook.", "Walk through it if the client wants a call.", "The Approval Email with the design attached.", "A reply that says Approved is saved in the folder."],
        ["5 Connect", "Fill the Access Checklist with the tools named in the design. Send the Access Setup Guide.", "The client connects each tool in their own account. Test each one.", "The updated Access Checklist.", "Every needed tool is marked Tested."],
        ["6 Test", "Replay the demo dataset and score it. Fix until it passes.", "The client runs the Testing Checklist in test mode.", "The issues list with dates.", "No open must-fix items. The client signs the Sign-off tab."],
        ["7 Launch", "Take a backup. Read the settings out with the client.", "Follow the Go-Live Checklist.", "The Handover Guide.", "A real test from the client's phone worked."],
        ["8 Review", "Pull the numbers from the system. Update the Account Health Scorecard.", "Follow the 30-Day Review.", "The review, and a design for the next system if they want one.", "The review is signed."]],
        widths=[11, 24, 24, 20, 21], bold_first=True)
    d.h2("Three things that are always kept apart")
    d.table(["Kind", "Document", "Rule"], [
        ["Information", "Business Requirements Workbook", "Facts only. Tool names are fine. No passwords, keys or codes."],
        ["Decisions", "Approval Email, Testing Checklist sign-off, Go-Live Checklist", "Always in writing, from the named decision maker."],
        ["Access", "Access Checklist and Access Setup Guide", "Done live on a call. The client types every secret into their own account."]],
        widths=[16, 40, 44], bold_first=True)
    d.h2("From the workbook to the system settings")
    d.small("Each workbook tab fills one part of the Config node in the blueprint workflows.")
    d.table(["Workbook tab", "Setting it fills", "Used by"], [
        ["1 Business", "settings.business (name, industry, city, timezone, hours)", "Draft Message, Slots and Booking"],
        ["3 Services", "settings.services and settings.field_labels", "Classify Message, Draft Message"],
        ["4 Channels", "Which intake workflows are switched on (MAIN and ALT)", "Form, Email, WhatsApp, Webhook intake"],
        ["5 People", "settings.owners, settings.approval, settings.alert", "Approve, Alert Team"],
        ["6 Rules and tone", "settings.rules, settings.business.tone, facts, never_state, templates", "Draft Message, Process Enquiry"],
        ["7 Tools you use", "settings.store, settings.send, settings.calendar, settings.ai", "Record Store, Send Message, LLM Call"],
        ["8 Success measures", "Pass marks and the daily scorecard", "Daily Scorecard, 30-Day Review"]],
        widths=[20, 48, 32], bold_first=True)
    d.h2("What to say when a client offers a password")
    d.callout("SAY", "Thank you, but please do not send it. We will connect it together on a call and you will type it into your "
              "own account. That way it is never written down anywhere.", "blue")
    return d


DOCS = [
    ("0.1", "Welcome and Onboarding Roadmap", "0", welcome),
    ("1.1", "Pre-Discovery Questionnaire", "1", questionnaire),
    ("2.1", "Discovery Call Guide", "2", call_guide),
    ("2.2", "Discovery Summary", "2", call_summary),
    ("4.1", "Solution Design Summary", "4", design_summary),
    ("4.2", "Approval Email", "4", approval_email),
    ("5.2", "Access Setup Guide", "5", access_guide),
    ("7.1", "Go-Live Checklist", "7", golive),
    ("7.2", "Handover Guide", "7", handover),
    ("8.1", "30-Day Review", "8", review30),
    ("8.2", "Change Request", "8", change_request),
    ("I.1", "Onboarding Playbook (internal)", "I", playbook),
]


def main():
    out = os.path.join(HERE, "docs")
    os.makedirs(out, exist_ok=True)
    manifest = []
    for code, title, folder, fn in DOCS:
        html = fn().html(code)
        path = os.path.join(out, f"{code} {title}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        manifest.append({"code": code, "title": f"{code} {title}", "folder": folder, "path": path,
                         "sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(), "kind": "doc"})
    with open(os.path.join(HERE, "docs_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    for m in manifest:
        print(m["sha256"], m["path"])


if __name__ == "__main__":
    main()
