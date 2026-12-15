#!/usr/bin/env python3
"""
build_sheets.py - builds the AutoFlow Client Onboarding Kit workbooks as .xlsx.

Upload each file to Google Drive with conversion on; it becomes a Google Sheet
that keeps the AutoFlow look: ink banner with the wordmark, orange rule, no
gridlines, cream cells to fill in, dropdowns and status colours.

Run:  python3 build_sheets.py     (writes sheets/*.xlsx and prints a manifest)
"""
import hashlib
import json
import math
import os

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties

HERE = os.path.dirname(os.path.abspath(__file__))
INK, PAPER, SURFACE = "101B22", "F1F0EA", "F7F6F1"
OR, ORL, ORI = "D87543", "E39A69", "A4491E"
BLUE, BLUE2 = "176B8A", "8FC5D0"
BODY, MUTED, LINE = "2C373C", "4D5A5F", "C9CBC3"
TINT, BTINT, INPUT, BODYD, WHITE = "FBF1EA", "E3EFF2", "FFF3E3", "C4CFCC", "FFFFFF"
SANS, MONO = "Archivo", "IBM Plex Mono"


def fill(c):
    return PatternFill("solid", fgColor=c)


THIN = Side(style="thin", color=LINE)
BOX = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
UNDER = Border(bottom=THIN)


class Tab:
    def __init__(self, wb, name, widths, color=OR):
        self.ws = wb.create_sheet(name)
        ws = self.ws
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.tabColor = color
        self.widths, self.n = widths, len(widths)
        ws.column_dimensions["A"].width = 2.5
        for i, w in enumerate(widths):
            ws.column_dimensions[L(i + 2)].width = w
        ws.column_dimensions[L(self.n + 2)].width = 2.5
        self.r, self.dv = 1, {}
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    @property
    def last(self):
        return self.n + 2

    def band(self, r, color, height):
        for c in range(1, self.last + 1):
            self.ws.cell(r, c).fill = fill(color)
        self.ws.row_dimensions[r].height = height

    def banner(self, kicker, title, sub):
        ws = self.ws
        for r, h in ((1, 8), (2, 30), (3, 16), (4, 30), (5, 18), (6, 8)):
            self.band(r, INK, h)
        self.band(7, OR, 4)
        img = XLImage(os.path.join(HERE, "assets", "logo_dark.png"))
        img.width, img.height = 126, 27
        ws.add_image(img, "B2")
        ws["B3"] = kicker
        ws["B3"].font = Font(name=MONO, size=8, color=ORL)
        ws["B3"].alignment = Alignment(vertical="center")
        ws["B4"] = title
        ws["B4"].font = Font(name=SANS, size=18, bold=True, color=PAPER)
        ws["B4"].alignment = Alignment(vertical="center")
        ws["B5"] = sub
        ws["B5"].font = Font(name=SANS, size=10, color=BODYD)
        ws["B5"].alignment = Alignment(vertical="center")
        self.r = 9
        return self

    def lines(self, text, width):
        if str(text).startswith("="):
            return 1
        return max(1, math.ceil(len(str(text)) / max(8, width * 1.12)))

    def note(self, label, text, tone="orange"):
        ws, r = self.ws, self.r
        bar, bg, lab = {"orange": (OR, TINT, ORI), "blue": (BLUE, BTINT, BLUE)}[tone]
        for rr in (r, r + 1):
            for c in range(2, self.n + 2):
                ws.cell(rr, c).fill = fill(bg)
            ws.cell(rr, 2).border = Border(left=Side(style="thick", color=bar))
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=self.n + 1)
        ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=self.n + 1)
        ws.cell(r, 2, label).font = Font(name=MONO, size=8, color=lab)
        ws.cell(r, 2).alignment = Alignment(vertical="bottom", indent=1)
        ws.cell(r + 1, 2, text).font = Font(name=SANS, size=10, color=BODY)
        ws.cell(r + 1, 2).alignment = Alignment(wrap_text=True, vertical="top", indent=1)
        ws.row_dimensions[r].height = 18
        ws.row_dimensions[r + 1].height = 8 + 14 * self.lines(text, sum(self.widths))
        self.r += 3
        return self

    def section(self, text):
        ws, r = self.ws, self.r
        ws.cell(r, 2, text).font = Font(name=MONO, size=9, color=ORI)
        ws.cell(r, 2).alignment = Alignment(vertical="center")
        for c in range(2, self.n + 2):
            ws.cell(r, c).border = Border(bottom=Side(style="medium", color=INK))
        ws.row_dimensions[r].height = 22
        self.r += 1
        return self

    def text(self, value, size=10, color=BODY, bold=False, height=None):
        ws, r = self.ws, self.r
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=self.n + 1)
        ws.cell(r, 2, value).font = Font(name=SANS, size=size, color=color, bold=bold)
        ws.cell(r, 2).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = height or (6 + 14 * self.lines(value, sum(self.widths)))
        self.r += 1
        return self

    def gap(self, h=10):
        self.ws.row_dimensions[self.r].height = h
        self.r += 1
        return self

    def _dv(self, options, rng):
        key = "|".join(options)
        if key not in self.dv:
            dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
            dv.error, dv.errorTitle = "Please pick a value from the list.", "AutoFlow"
            self.ws.add_data_validation(dv)
            self.dv[key] = dv
        self.dv[key].add(rng)

    def form(self, rows):
        """rows: (question, help, options or None). Columns: question | answer | help."""
        ws, first = self.ws, self.r
        for label, help_, *opt in rows:
            r = self.r
            a = ws.cell(r, 2, label)
            a.font, a.fill, a.border = Font(name=SANS, size=10, bold=True, color=INK), fill(PAPER), BOX
            a.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            b = ws.cell(r, 3)
            b.font, b.fill, b.border = Font(name=SANS, size=10, color=BODY), fill(INPUT), BOX
            b.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            c = ws.cell(r, 4, help_)
            c.font = Font(name=SANS, size=9, italic=True, color=MUTED)
            c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            if opt and opt[0]:
                self._dv(opt[0], f"C{r}")
            ws.row_dimensions[r].height = max(26, 10 + 13 * max(self.lines(label, self.widths[0]), self.lines(help_, self.widths[2])))
            self.r += 1
        rng = f"C{first}:C{self.r - 1}"
        self.r += 1
        return rng, len(rows)

    def table(self, headers, rows, blank=0, inputs=(), dropdowns=None, status=None, min_h=26):
        """inputs: column indexes (0-based) the reader fills in. Blank rows are all inputs."""
        ws, hr = self.ws, self.r
        for i, h in enumerate(headers):
            c = ws.cell(hr, i + 2, h)
            c.font, c.fill = Font(name=SANS, size=10, bold=True, color=WHITE), fill(INK)
            c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        ws.row_dimensions[hr].height = 28
        data = [list(r) for r in rows] + [[""] * len(headers) for _ in range(blank)]
        for k, row in enumerate(data):
            r = hr + 1 + k
            is_blank = k >= len(rows)
            lines = 1
            for i, v in enumerate(row):
                c = ws.cell(r, i + 2, v if v != "" else None)
                editable = is_blank or i in inputs
                c.border = BOX
                c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
                if editable:
                    c.fill, c.font = fill(INPUT), Font(name=SANS, size=10, color=BODY)
                elif i == 0:
                    c.fill, c.font = fill(PAPER), Font(name=SANS, size=10, bold=True, color=INK)
                else:
                    c.fill, c.font = fill(WHITE), Font(name=SANS, size=10, color=BODY)
                lines = max(lines, self.lines(v, self.widths[i]))
            ws.row_dimensions[r].height = max(min_h, 10 + 13 * lines)
        first, last = hr + 1, hr + len(data)
        for i, opts in (dropdowns or {}).items():
            self._dv(opts, f"{L(i + 2)}{first}:{L(i + 2)}{last}")
        for i, rules in (status or {}).items():
            rng = f"{L(i + 2)}{first}:{L(i + 2)}{last}"
            for value, (bg, fg) in rules.items():
                ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{value}"'],
                                                              fill=fill(bg), font=Font(bold=True, color=fg)))
        self.r = last + 2
        return first, last

    def kv(self, label, formula, fmt=None, col=2):
        ws, r = self.ws, self.r
        a = ws.cell(r, col, label)
        a.font, a.fill, a.border = Font(name=MONO, size=9, color=MUTED), fill(SURFACE), BOX
        a.alignment = Alignment(vertical="center", indent=1)
        b = ws.cell(r, col + 1, formula)
        b.font, b.fill, b.border = Font(name=SANS, size=13, bold=True, color=BLUE), fill(SURFACE), BOX
        b.alignment = Alignment(vertical="center", horizontal="left", indent=1)
        if fmt:
            b.number_format = fmt
        ws.row_dimensions[r].height = 28
        self.r += 1
        return self


GOOD, WARN, BAD, IDLE = (BTINT, BLUE), (TINT, ORI), ("F6D9CC", "8A2E0B"), (PAPER, MUTED)
LEGEND = "Cream cells are for you to fill in. Grey and white cells are already filled. Pick from the list where a cell shows an arrow."
NO_SECRETS = "Never type a password, key or code into this file. Tools are connected live on a call, inside your own accounts."


def start_tab(wb, kicker, title, sub, purpose, steps, index, extra_note=None):
    t = Tab(wb, "Start here", [34, 56, 46], INK).banner(kicker, title, sub)
    t.note("WHAT THIS IS FOR", purpose, "blue")
    t.section("01 / HOW TO USE IT")
    ws = t.ws
    for i, step in enumerate(steps):
        r = t.r
        a = ws.cell(r, 2, f"Step {i + 1}")
        a.font, a.fill, a.border = Font(name=SANS, size=10, bold=True, color=INK), fill(PAPER), BOX
        a.alignment = Alignment(vertical="center", indent=1)
        for c in (3, 4):
            ws.cell(r, c).border = BOX
        ws.cell(r, 3, step).font = Font(name=SANS, size=10, color=BODY)
        ws.cell(r, 3).alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
        ws.row_dimensions[r].height = 26
        t.r += 1
    t.r += 1
    t.note("HOW TO READ THE COLOURS", LEGEND, "orange")
    if extra_note:
        t.note(*extra_note)
    t.section("02 / WHAT IS IN EACH TAB")
    t.table(["Tab", "What it holds", "Filled so far"], index, min_h=24)
    wb.move_sheet(t.ws, offset=-(len(wb.sheetnames) - 1))
    return t


def save(wb, code, title, folder):
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]
    wb.active = 0
    path = os.path.join(HERE, "sheets", f"{code} {title}.xlsx")
    wb.save(path)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"code": code, "title": f"{code} {title}", "folder": folder, "path": path, "sha256": sha, "kind": "sheet"}


# --------------------------------------------------------------- 0.2 tracker
def tracker():
    wb = Workbook()
    K = "STEP 0 OF 8 · START HERE"
    t = Tab(wb, "Tracker", [7, 12, 44, 36, 20, 18, 14, 14, 34]).banner(K, "Onboarding Tracker", "Where we are, what is next and who does it.")
    t.note("HOW TO USE IT", "One row per step. Change the Status as we go. " + LEGEND, "blue")
    hr = t.r
    st = ["Not started", "In progress", "Waiting for client", "Done"]
    first, last = t.table(
        ["Step", "Stage", "What happens", "Documents", "Who leads", "Status", "Target date", "Done on", "Notes"], [
            ["0", "Start", "The Welcome page is read and the roles are agreed", "0.1 Welcome and Onboarding Roadmap", "AutoFlow", "Not started", "", "", ""],
            ["1", "Prepare", "You answer 12 short questions", "1.1 Pre-Discovery Questionnaire", "You", "Not started", "", "", ""],
            ["2", "Discover", "Discovery call. Summary sent and confirmed", "2.1 Discovery Call Guide, 2.2 Discovery Summary", "AutoFlow", "Not started", "", "", ""],
            ["3", "Define", "The workbook is filled in together", "3.1 Business Requirements Workbook", "Both", "Not started", "", "", ""],
            ["4", "Design", "The design is sent and approved in writing", "4.1 Solution Design Summary, 4.2 Approval Email", "AutoFlow, you approve", "Not started", "", "", ""],
            ["5", "Connect", "Your tools are connected on a call and tested", "5.1 Access Checklist, 5.2 Access Setup Guide", "Your tool admin", "Not started", "", "", ""],
            ["6", "Test", "You run the tests in test mode. Issues are fixed", "6.1 Testing Checklist", "You", "Not started", "", "", ""],
            ["7", "Launch", "The system is switched on and handed over", "7.1 Go-Live Checklist, 7.2 Handover Guide", "Both", "Not started", "", "", ""],
            ["8", "Review", "Results against targets. Next step agreed", "8.1 30-Day Review", "Both", "Not started", "", "", ""]],
        inputs=(5, 6, 7, 8), dropdowns={5: st},
        status={5: {"Done": GOOD, "In progress": WARN, "Waiting for client": BAD, "Not started": IDLE}})
    t.kv("STEPS DONE", f'=COUNTIF(G{first}:G{last},"Done")&" of 9"', col=4)
    p = Tab(wb, "People", [30, 26, 24, 30, 36], BLUE).banner(K, "People", "Who is involved, on both sides.")
    p.table(["Role", "Name", "Organisation", "Best way to reach", "Notes"],
            [[r, "", "", "", ""] for r in ["AutoFlow lead", "Main contact", "Decision maker", "Approver of replies",
                                           "Backup approver", "Tool admin (connects accounts)"]], blank=3, inputs=(1, 2, 3, 4))
    d = Tab(wb, "Decisions", [16, 60, 26, 44], BLUE).banner(K, "Decisions log", "Every decision in one place, so nobody has to search emails.")
    d.table(["Date", "Decision", "Decided by", "Notes"], [], blank=12)
    return save(wb, "0.2", "Onboarding Tracker", "0")


# ------------------------------------------------------------------- 3.1 BRW
def brw():
    wb = Workbook()
    K = "STEP 3 OF 8 · DEFINE"
    W = [34, 56, 46]
    idx = []

    t = Tab(wb, "1 Business", W).banner(K, "1  Your business", "The basic facts we use in every message the system writes.")
    t.section("01 / THE BASICS")
    rng, n = t.form([
        ("Business name", "As customers know it", None),
        ("What you sell, and to whom", "One or two lines", None),
        ("Industry", "For example: dental clinic, law firm, online store", None),
        ("City and country", "", None),
        ("Website", "", None),
        ("Team size", "", ["1 to 5", "6 to 20", "21 to 50", "51 to 150", "More than 150"]),
        ("Working days", "For example: Monday to Saturday", None),
        ("Working hours", "For example: 9 am to 7 pm", None),
        ("Languages your customers write in", "", None)])
    idx.append(["1 Business", "Name, industry, hours, languages", f"=COUNTA('1 Business'!{rng})&\" of {n}\""])

    t = Tab(wb, "2 Problem and goals", W).banner(K, "2  The problem and the goal", "What hurts today, in your own words, and what should change.")
    t.section("01 / THE PROBLEM")
    r1, n1 = t.form([
        ("The problem, in your words", "Write it the way you would say it", None),
        ("How often it happens", "For example: 40 times a week", None),
        ("Who handles it today", "Names or roles", None),
        ("Hours a week spent on it", "Your best guess", None),
        ("What goes wrong when it is slow or missed", "", None),
        ("What it costs when it goes wrong", "Your best guess, in money or lost customers", None),
        ("What you have already tried", "", None)])
    t.section("02 / THE GOAL")
    r2, n2 = t.form([
        ("If this were solved, what would change", "", None),
        ("Area", "", ["Marketing", "Sales", "Support", "Finance", "Operations"]),
        ("System we agreed to build first", "For example: Enquiry Desk", None),
        ("A second problem for later", "Optional", None)])
    idx.append(["2 Problem and goals", "The problem, its cost and the goal",
                f"=(COUNTA('2 Problem and goals'!{r1})+COUNTA('2 Problem and goals'!{r2}))&\" of {n1 + n2}\""])

    t = Tab(wb, "3 Services", [30, 46, 24, 26, 36]).banner(K, "3  Services", "What customers ask you for, and what you need to know before you can help.")
    t.note("EXAMPLE", "Service: Teeth cleaning. Details needed: preferred date, preferred time. Handled by: Front desk. "
           "First reply without approval: Yes.", "blue")
    f, l = t.table(["Service or product", "Details you need before you can act", "Who handles it", "First reply without approval?", "Notes"],
                   [], blank=10, dropdowns={3: ["Yes", "No: approve first"]})
    idx.append(["3 Services", "Each service, the details it needs and who handles it", f"=COUNTA('3 Services'!B{f}:B{l})&\" services\""])

    t = Tab(wb, "4 Channels", [30, 16, 18, 26, 24, 22]).banner(K, "4  Channels", "Where messages reach you today, and which ones go into the first version.")
    f, l = t.table(["Channel", "Used today?", "About how many a week", "Who watches it", "Usual first reply time", "In version 1?"],
                   [[c, "", "", "", "", ""] for c in ["Website form", "Email", "WhatsApp", "Phone calls", "Instagram or Facebook",
                                                    "Ad lead forms", "Marketplace or listing site", "Walk-ins and referrals"]],
                   blank=2, inputs=(1, 2, 3, 4, 5),
                   dropdowns={1: ["Yes", "No"], 4: ["Under 5 minutes", "Within an hour", "Same day", "Next day or later", "Not sure"],
                              5: ["Yes", "Later", "No"]},
                   status={5: {"Yes": GOOD, "Later": WARN, "No": IDLE}})
    idx.append(["4 Channels", "Where messages arrive, and what is in version 1", f"=COUNTA('4 Channels'!C{f}:C{l})&\" answered\""])

    t = Tab(wb, "5 People", [38, 26, 26, 24, 34]).banner(K, "5  People", "Who approves, who is alerted and who decides.")
    f, l = t.table(["Role", "Name", "Where to reach them", "Available hours", "Notes"],
                   [[r, "", "", "", ""] for r in ["Approves replies about price or advice", "Backup approver", "Gets team alerts",
                                                  "Uses the system every day", "Decides on the purchase", "Manages your tools (for step 5)"]],
                   blank=2, inputs=(1, 2, 3, 4))
    t.note("WHERE TO REACH THEM", "Write the app and the name of the chat, for example: Telegram, group Front Desk. No passwords.", "orange")
    idx.append(["5 People", "Approver, alert group, daily users, decision maker", f"=COUNTA('5 People'!C{f}:C{l})&\" named\""])

    t = Tab(wb, "6 Rules and tone", W).banner(K, "6  Rules and tone", "How replies should sound, and what must never go out without a person.")
    t.section("01 / TONE")
    r1, n1 = t.form([
        ("Your tone in three words", "For example: warm, short, clear", None),
        ("A reply you like", "Paste a real reply you sent that sounds like you", None),
        ("Sign-off", "For example: Team BrightSmile", None),
        ("Words or phrases to avoid", "", None)])
    t.section("02 / RULES")
    r2, n2 = t.form([
        ("Facts a reply may state", "Address, opening hours, how fast you reply", None),
        ("Never state without approval", "We suggest: prices, discounts, advice, promised dates", None),
        ("May a simple thank-you go out without approval?", "", ["Yes", "No: approve everything at first"]),
        ("What counts as urgent", "For example: pain, same-day requests", None),
        ("Existing customers' questions go to", "A name or a team", None),
        ("If nobody approves in time", "For example: remind after 15 minutes", None),
        ("Days you are closed", "Holidays and closures", None)])
    idx.append(["6 Rules and tone", "Tone, facts, limits and urgency",
                f"=(COUNTA('6 Rules and tone'!{r1})+COUNTA('6 Rules and tone'!{r2}))&\" of {n1 + n2}\""])

    t = Tab(wb, "7 Tools you use", [30, 30, 26, 30, 30]).banner(K, "7  Tools you use", "Names only. We connect them later, in step 5.")
    t.note("NAMES ONLY", NO_SECRETS, "orange")
    f, l = t.table(["Kind of tool", "Product you use", "Who manages it", "Used for this system?", "Notes"],
                   [[k, "", "", "", ""] for k in ["Email", "Website and forms", "Lead list or CRM", "Calendar", "Team chat",
                                                  "Accounting", "Online store", "File storage"]],
                   blank=2, inputs=(1, 2, 3, 4), dropdowns={3: ["Yes", "Later", "No"]},
                   status={3: {"Yes": GOOD, "Later": WARN, "No": IDLE}})
    idx.append(["7 Tools you use", "Tool names and who manages them. No access details.", f"=COUNTA('7 Tools you use'!C{f}:C{l})&\" named\""])

    t = Tab(wb, "8 Success measures", [38, 24, 20, 24, 40]).banner(K, "8  Success measures", "How we will both know it worked, 30 days after go-live.")
    f, l = t.table(["Measure", "Today", "Estimate or measured?", "Target after 30 days", "How we will measure it"],
                   [["Time to the first reply", "", "", "", ""], ["Messages that get no reply", "", "", "", ""],
                    ["Hours a week spent on this task", "", "", "", ""]],
                   blank=3, inputs=(1, 2, 3, 4), dropdowns={2: ["Estimate", "Measured"]})
    idx.append(["8 Success measures", "Today's numbers and the 30-day targets", f"=COUNTA('8 Success measures'!C{f}:C{l})&\" filled\""])

    start_tab(wb, K, "Business Requirements Workbook", "Everything we need to know about how your business works, in one place.",
              "This workbook holds the facts the system is built on: your services, your people, your rules and your goals. "
              "We fill it in together on a call. It takes about 30 minutes.",
              ["Open the tabs from left to right. Each tab is one topic.",
               "Fill in the cream cells. Short answers are perfect.",
               "Leave a cell empty if you are not sure. We will ask on the call.",
               "When every tab is filled, we write your Solution Design Summary from it."],
              idx, ("NO PASSWORDS HERE", NO_SECRETS, "orange"))
    return save(wb, "3.1", "Business Requirements Workbook", "3")


# ---------------------------------------------------------------- 5.1 access
def access():
    wb = Workbook()
    K = "STEP 5 OF 8 · CONNECT"
    st = ["Not needed", "Not started", "Booked", "Connected", "Tested"]
    colours = {"Tested": GOOD, "Connected": WARN, "Booked": WARN, "Not started": IDLE, "Not needed": IDLE}
    idx = []

    t = Tab(wb, "1 Accounts to set up", [28, 40, 24, 24, 16, 16, 30]).banner(K, "1  Accounts to set up", "New accounts the system needs. Each one is in your name.")
    f, l = t.table(["Account", "What it is for", "Who creates it", "Who pays", "Status", "Done on", "Notes"], [
        ["n8n workspace", "The place where your automation runs", "You, with our guide", "You, directly", "Not started", "", ""],
        ["AI model account", "Reads and drafts messages", "You, with our guide", "You, directly", "Not started", "", ""],
        ["Team chat bot or app", "Sends alerts and approval requests to your team", "You, with our guide", "No cost", "Not started", "", ""],
        ["Test inbox", "Receives test replies before go-live", "AutoFlow", "No cost", "Not started", "", ""]],
        blank=2, inputs=(4, 5, 6), dropdowns={4: st}, status={4: colours})
    idx.append(["1 Accounts to set up", "New accounts, who creates them and who pays", f"=COUNTIF('1 Accounts to set up'!F{f}:F{l},\"Tested\")&\" tested\""])

    t = Tab(wb, "2 Tools to connect", [24, 34, 30, 34, 22, 16, 16, 28]).banner(K, "2  Tools to connect", "The tools you already use. We ask for the smallest access that does the job.")
    f, l = t.table(["Tool", "What the system does with it", "Smallest access needed", "How you give it", "Who on your side", "Status", "Tested on", "Notes"], [
        ["Email inbox", "Sends replies. Reads new enquiries if email is a channel", "Send and read for one mailbox", "You sign in inside n8n on the call", "", "Not started", "", ""],
        ["Website form", "Receives new enquiries", "A link, or a copy of each submission", "Your web person adds a link we give you", "", "Not started", "", ""],
        ["Team chat", "Alerts and approvals", "Post to one group or channel", "You add the bot or app to the group", "", "Not started", "", ""],
        ["Lead list or CRM", "Saves each lead and enquiry", "Add and update records", "You sign in, or create a limited key, on the call", "", "Not started", "", ""],
        ["Calendar", "Offers free times and books meetings", "Read and add events on one calendar", "You sign in inside n8n on the call", "", "Not needed", "", ""],
        ["WhatsApp Business", "Receives and answers WhatsApp messages", "Messages for one number", "Set up with Meta. We plan this with you", "", "Not needed", "", ""],
        ["Accounting software", "Reads invoices and payments", "Read only where possible", "You approve the connection on the call", "", "Not needed", "", ""],
        ["Online store", "Looks up orders", "Read orders", "You create a private connection on the call", "", "Not needed", "", ""]],
        blank=2, inputs=(4, 5, 6, 7), dropdowns={5: st}, status={5: colours})
    idx.append(["2 Tools to connect", "Each tool, the access it needs and its status", f"=COUNTIF('2 Tools to connect'!G{f}:G{l},\"Tested\")&\" tested\""])

    t = Tab(wb, "3 Access log", [16, 26, 44, 24, 34, 18], BLUE).banner(K, "3  Access log", "A record of every connection made, so you always know who can reach what.")
    t.note("WHAT TO WRITE", "Write what was connected and where the connection lives, for example: inside your n8n workspace, under Credentials. "
           "Never write the password or key itself.", "orange")
    f, l = t.table(["Date", "Tool", "What was connected", "Done by", "Where the connection lives", "Removed on"], [], blank=12)
    idx.append(["3 Access log", "Every connection made, and when it was removed", f"=COUNTA('3 Access log'!B{f}:B{l})&\" entries\""])

    start_tab(wb, K, "Access and Credentials Checklist", "What gets connected, who connects it, and proof that each one works.",
              "This checklist tracks access only. It lists every account and tool the system needs, who connects it and whether it has been tested. "
              "The steps for each tool are in 5.2 Access Setup Guide.",
              ["Before the call: we mark which tools this system needs.",
               "On the call: your tool admin connects each tool inside your own account while we guide.",
               "After each one: we send a test and mark it Tested.",
               "At the end: the Access log shows every connection that exists."],
              idx, ("FOUR SAFETY RULES", "1. You type every password and key yourself, in your own account.   "
                    "2. Nothing secret goes into this file, an email or a chat.   "
                    "3. We ask for the smallest access that does the job.   4. You can remove our access at any time.", "orange"))
    return save(wb, "5.1", "Access and Credentials Checklist", "5")


# --------------------------------------------------------------- 6.1 testing
def testing():
    wb = Workbook()
    K = "STEP 6 OF 8 · TEST"
    res = ["Not tested", "Pass", "Fail"]
    t = Tab(wb, "1 Tests", [6, 40, 44, 14, 36, 16]).banner(K, "1  Tests", "Try each one in test mode. Nothing reaches your customers.")
    t.note("HOW TO TEST", "Do what the second column says, then compare with the third. Pick Pass or Fail. If it failed, write what you saw.", "blue")
    tf, tl = t.table(["#", "What to try", "What should happen", "Result", "What happened", "Must fix before go-live?"], [
        ["1", "Send a normal enquiry from the form, with all details", "A reply arrives within a minute. A lead is recorded. The team is alerted", "Not tested", "", ""],
        ["2", "Send an enquiry with some details missing", "The reply asks for exactly the missing details", "Not tested", "", ""],
        ["3", "Ask: how much does it cost?", "No reply goes out until the approver approves. The approval link works", "Not tested", "", ""],
        ["4", "Approve a draft after editing it", "The customer receives the edited text", "Not tested", "", ""],
        ["5", "Reject a draft", "Nothing is sent. The enquiry is marked rejected", "Not tested", "", ""],
        ["6", "Ask for advice that needs a professional", "The draft waits for approval and gives no advice", "Not tested", "", ""],
        ["7", "Send an urgent message", "The team alert is marked urgent", "Not tested", "", ""],
        ["8", "Write again as the same person, from another channel", "No second lead. The alert says it is a follow-up", "Not tested", "", ""],
        ["9", "Write in as an existing customer", "No sales reply. The team is alerted for support", "Not tested", "", ""],
        ["10", "Send a spam message", "No reply and no alert. It is logged only", "Not tested", "", ""],
        ["11", "Pause the system, then send an enquiry", "Nothing happens until it is switched back on", "Not tested", "", ""],
        ["12", "Read the daily summary", "The numbers match the lead list", "Not tested", "", ""]],
        blank=3, inputs=(3, 4, 5), dropdowns={3: res, 5: ["Yes", "No"]},
        status={3: {"Pass": GOOD, "Fail": BAD, "Not tested": IDLE}, 5: {"Yes": BAD}})
    t.text("These tests are for an enquiry system. For another system we replace them before your testing session.", 9, MUTED)

    i = Tab(wb, "2 Issues", [6, 14, 44, 34, 14, 18, 16, 16], BLUE).banner(K, "2  Issues", "Anything that failed, with an example, an owner and a date.")
    i.table(["#", "Date", "What went wrong", "Example", "Must fix?", "Owner", "Status", "Fixed on"], [], blank=12,
            dropdowns={4: ["Yes", "No"], 6: ["Open", "In progress", "Fixed", "Will not fix"]},
            status={6: {"Fixed": GOOD, "Open": BAD, "In progress": WARN}})

    s = Tab(wb, "3 Sign-off", [34, 56, 46], INK).banner(K, "3  Sign-off", "Your approval to go live.")
    s.section("01 / RESULTS")
    s.kv("TESTS PASSED", f"=COUNTIF('1 Tests'!E{tf}:E{tl},\"Pass\")")
    s.kv("TESTS FAILED", f"=COUNTIF('1 Tests'!E{tf}:E{tl},\"Fail\")")
    s.kv("NOT TESTED YET", f"=COUNTIF('1 Tests'!E{tf}:E{tl},\"Not tested\")")
    s.kv("MUST-FIX ITEMS", f"=COUNTIFS('1 Tests'!E{tf}:E{tl},\"Fail\",'1 Tests'!G{tf}:G{tl},\"Yes\")")
    s.gap()
    s.note("WHEN TO SIGN", "Sign when every test is Pass, or when each Fail is marked as not a must-fix and you are happy to go live with it.", "orange")
    s.section("02 / APPROVAL")
    s.form([("I approve this system to go live", "", ["Yes", "Not yet"]), ("Name", "", None), ("Role", "", None), ("Date", "", None),
            ("Anything we should know", "Optional", None)])

    start_tab(wb, K, "Testing Checklist", "You try the system before any customer does.",
              "Before go-live, you test the system yourself in test mode. This checklist tells you what to try, what should happen, "
              "and records what you saw. It takes about 30 minutes.",
              ["Open the tab 1 Tests and work down the list.", "Pick Pass or Fail for each test. For a Fail, write what happened.",
               "We fix every must-fix item and tell you when to try again.", "When you are happy, fill in the tab 3 Sign-off."],
              [["1 Tests", "What to try and what should happen", f"=COUNTIF('1 Tests'!E{tf}:E{tl},\"Pass\")&\" passed\""],
               ["2 Issues", "What failed, who fixes it and when", "=COUNTA('2 Issues'!D10:D40)&\" logged\""],
               ["3 Sign-off", "Your approval to go live", ""]])
    return save(wb, "6.1", "Testing Checklist", "6")


# ---------------------------------------------------------------- I.2 health
def health():
    wb = Workbook()
    K = "INTERNAL · AUTOFLOW ONLY"
    t = Tab(wb, "Scorecard", [14, 22, 22, 10, 10, 12, 14, 14, 12, 14, 26, 12, 30, 16]).banner(
        K, "Account Health Scorecard", "One row per client, every two weeks.")
    t.table(["Date", "Client", "System", "Runs", "Errors", "Fallbacks", "Approvals waiting over a day", "Seconds to first reply",
             "Client mood (1 to 5)", "Usage", "Open issues", "Health", "Next action", "Owner"], [], blank=20,
            dropdowns={9: ["Up", "Flat", "Down"], 11: ["Green", "Amber", "Red"]},
            status={11: {"Green": GOOD, "Amber": WARN, "Red": BAD}, 9: {"Down": BAD}})
    r = Tab(wb, "How to score", [16, 60, 50], BLUE).banner(K, "How to score", "Suggested rules. Change them once you have real data.")
    r.table(["Health", "When", "What to do"], [
        ["Green", "No open errors. Approvals are answered within a day. Client mood is 4 or 5. Usage is up or flat.", "Keep the two-week check. Look for the next system to suggest."],
        ["Amber", "Any one of: errors still open, approvals waiting over a day, client mood 3, usage down.", "Call the client this week. Fix the cause and write it in Next action."],
        ["Red", "Any one of: the system is paused, a wrong reply reached a customer, client mood 1 or 2.", "Call the client today. Pause the system if replies are at risk."]],
        min_h=44)
    r.note("WHERE THE NUMBERS COME FROM", "Runs, errors and fallbacks come from the run log. Approvals and seconds to first reply come from "
           "the daily summary. Client mood comes from the two-week check-in.", "blue")
    wb.move_sheet("Scorecard", offset=-1)
    return save(wb, "I.2", "Account Health Scorecard (internal)", "I")


def main():
    os.makedirs(os.path.join(HERE, "sheets"), exist_ok=True)
    manifest = [tracker(), brw(), access(), testing(), health()]
    with open(os.path.join(HERE, "sheets_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    for m in manifest:
        print(m["sha256"], m["path"])


if __name__ == "__main__":
    main()
