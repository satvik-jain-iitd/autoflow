#!/usr/bin/env python3
"""test_tools.py - proves that the build refuses a logo that is not true (blueprint/tools.py).  python3 blueprint/reader/test_tools.py"""
import copy, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core, sal1, systems, tools
from settings import BASE_SETTINGS

total = failed = 0


def test(name, ok, got=None):
    global total, failed
    total += 1
    if not ok:
        failed += 1
        print("FAIL ", name, " got:", got)


wfs = core.build_core(BASE_SETTINGS) + sal1.build_sal1(BASE_SETTINGS) + systems.build_all(BASE_SETTINGS)
by = {w.key: w for w in wfs}
mains = [w for w in wfs if w.kind == "MAIN"]
test("the tools on the canvas today are all true", tools.check(wfs, BASE_SETTINGS) == [], tools.check(wfs, BASE_SETTINGS))
test("every MAIN has a table", len(mains) == 62 and all(tools.need(w, wfs) for w in mains), [w.key for w in mains if not tools.need(w, wfs)])


def bad(key, rows, word, name, settings=BASE_SETTINGS):
    keep = tools.ROWS[key]
    tools.ROWS[key] = rows(keep)
    try:
        got = tools.check(wfs, settings)
    except SystemExit as e:
        got = [str(e)]
    tools.ROWS[key] = keep
    test(f"{key}: {name}", any(word in g for g in got), got)


add = lambda *line: (lambda rows: rows + [line])
drop = lambda name: (lambda rows: [r for r in rows if r[0] != name])
bad("SAL1_MAIN_01", add("Calendly", "books the visit."), "not a tool AutoFlow can use", "a tool that is not built is refused")
bad("SAL1_MAIN_01", add("Razorpay", "takes the payment."), "no step here or in a helper talks to it", "a tool that this workflow does not use is refused")
bad("SAL3_MAIN_01", add("Groq AI", "writes the reminder."), "no step here or in a helper talks to it", "a letter with fixed words asks for no AI")
bad("FIN1_MAIN_01", drop("UPI"), "uses UPI, but the table does not name it", "a tool in use cannot be left out")
bad("SUP1_MAIN_01", drop("Your help desk tool"), "uses own tool", "a workflow that only another tool can start must say so")
bad("OPS4_MAIN_01", drop("WhatsApp"), "uses WhatsApp", "WhatsApp cannot be left out where a person without an email gets a message")
bad("SAL5_MAIN_03", lambda rows: [], "no lines for the table", "a MAIN without lines is refused")
slack = copy.deepcopy(BASE_SETTINGS)
slack["alert"]["channel"] = "slack"
bad("SAL1_MAIN_03", lambda rows: rows, "the settings pick another tool", "Telegram is refused when the settings pick Slack", slack)
rows = lambda key, server=False: [l.split("**")[1].replace("&nbsp;", " ") for l in tools.need(by[key], wfs, server).split("\n") if l.startswith("|") and "**" in l]
test("the table of the scorecard asks for no AI and no mail app", rows("SAL1_MAIN_03") == ["n8n", "Telegram", "n8n tables"], rows("SAL1_MAIN_03"))
test("the table of the email door names five tools", rows("SAL1_MAIN_02") == ["n8n", "Groq AI", "Gmail", "Telegram", "n8n tables"], rows("SAL1_MAIN_02"))
test("a helper gets no table", tools.need(by["SAL1_SUB_10"], wfs) == "")
test("the bills inbox gets the page on reading mail, not the one on sending", "imap/gmail" in tools.need(by["FIN2_MAIN_02"], wfs) and "send-email/" not in tools.need(by["FIN2_MAIN_02"], wfs))
test("Google Drive is no choice where the next step reads the file again", "Google Drive" not in tools.need(by["FIN2_MAIN_01"], wfs) and "Google Drive" in tools.need(by["SUP4_MAIN_02"], wfs))
test("WhatsApp has the same row on the server copy, since n8n's own step runs there too", tools.need(by["SAL1_MAIN_04"], wfs, server=True) == tools.need(by["SAL1_MAIN_04"], wfs))
test("the server copy does not promise the posts that are sent by hand", tools.need(by["MKT2_MAIN_01"], wfs, server=True).count("not on this one") == 2)
pictures = {m for w in mains for m in re.findall(r"!\[([^\]]*)\]", tools.need(w, wfs))}
test("a logo only for brands that allow it", pictures <= {"WhatsApp", "Telegram", "Supabase"}, pictures)
tools.NEED["Telegram"]["other"].append(("Teams", None, None))
tools.WAY_OF["Teams"] = ["ALT: Post to Teams"]
try:
    tools.need(by["SAL1_MAIN_01"], wfs)
    test("a tool with no finished way is refused as a choice", False)
except SystemExit as e:
    test("a tool with no finished way is refused as a choice", "Teams" in str(e), e)
print(f"{total - failed} of {total} tool checks passed" + (" - FAILED" if failed else ""))
sys.exit(1 if failed else 0)
