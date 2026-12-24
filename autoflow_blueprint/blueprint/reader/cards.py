"""
cards.py - fills the data cards from the records of the demo cases.

A card line is written next to its step in the builder, for example
    "Kind: {out.classification.intent|words}. Still missing: {out.classification.missing_fields|list}."
Each {name} is a fact from the run of the demo case (blueprint/reader/snapshot.js). It is looked up here and shown in
bold on the card, so a reader can see which words came from the run. A name that is not in the record stops the build:
a card can never show a typed or stale fact.

Names start at the step's record:  in.  (the data that came into the box)   out.  (the data after the box)
    rows_added.0.row.name   rows_updated.0.changed.status   would_send.0.text   out_items
Filters, after a "|":
    first        first word                         words       new_enquiry -> new enquiry
    list         a list as "a, b and c"             count       how many
    values       the values of a named set, as a list (then |list)
    given        the same, without the empty ones
    yesno        true -> yes, false -> no           when        a time as "2 Dec at 2:28 pm"
    day          a date as "2 Dec 2026"
    line:N       line N of a text (from 1; -1 = the last)          clip:N      the first N letters
    sentence     the first sentence                 plain       no HTML tags
    title        pune -> Pune                        table:NAME  of rows_added or rows_updated, only the rows of one table
    say:a=text;b=text;*=text     picks the words by the value ("*" = any other value)
"""
import datetime
import re

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class CardError(Exception):
    pass


def lookup(view, path):
    cur = view
    for part in path.split("."):
        if isinstance(cur, list):
            if not re.fullmatch(r"-?\d+", part) or not (-len(cur) <= int(part) < len(cur)):
                raise CardError(f"no fact {path!r} in the record (stopped at {part!r})")
            cur = cur[int(part)]
        elif isinstance(cur, dict):
            if part not in cur:
                raise CardError(f"no fact {path!r} in the record (stopped at {part!r})")
            cur = cur[part]
        else:
            raise CardError(f"no fact {path!r} in the record (stopped at {part!r})")
    return cur


def _day(v):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", str(v))
    if not m:
        raise CardError(f"{v!r} is not a day")
    return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def _when(v):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)(?::\d\d(?:\.\d+)?)?(Z|[+-]\d\d:?\d\d)?", str(v))
    if not m:
        raise CardError(f"{v!r} is not a time")
    y, mo, d, h, mi = (int(m.group(i)) for i in range(1, 6))
    t = datetime.datetime(y, mo, d, h, mi)
    zone = m.group(6)
    if zone:  # shown in India time, the demo business's time zone
        off = 0 if zone == "Z" else (1 if zone[0] == "+" else -1) * (int(zone[1:3]) * 60 + int(zone[-2:]))
        t = t - datetime.timedelta(minutes=off) + datetime.timedelta(minutes=330)
    hour = t.hour % 12 or 12
    return f"{t.day} {MONTHS[t.month - 1]} at {hour}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'}"


def _list(v):
    if not isinstance(v, (list, tuple)):
        raise CardError(f"{v!r} is not a list")
    items = [str(x).replace("_", " ") for x in v]
    if not items:
        return "nothing"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def apply(value, flt):
    name, _, arg = flt.partition(":")
    if name == "first":
        return str(value).strip().split(" ")[0]
    if name == "words":
        return str(value).replace("_", " ")
    if name == "list":
        return _list(value)
    if name == "given":  # the values that are not empty
        vals = list(value.values()) if isinstance(value, dict) else list(value)
        return [v for v in vals if v not in (None, "", [])]
    if name == "values":
        if not isinstance(value, dict):
            raise CardError(f"{value!r} has no named values")
        return list(value.values())
    if name == "title":
        return str(value).title()
    if name == "table":
        return [x for x in value if x.get("table") == arg]
    if name == "count":
        return str(len(value))
    if name == "yesno":
        return "yes" if value in (True, "true", "yes", "high") else "no"
    if name == "when":
        return _when(value)
    if name == "day":
        return _day(value)
    if name == "line":
        lines = [x for x in str(value).split("\n") if x.strip()]
        if abs(int(arg)) > len(lines) or int(arg) == 0:
            raise CardError(f"the text has no line {arg}")
        return lines[int(arg) - 1 if int(arg) > 0 else int(arg)].strip()
    if name == "clip":
        t = " ".join(str(value).split())
        return t if len(t) <= int(arg) else t[:int(arg)].rsplit(" ", 1)[0] + " ..."
    if name == "sentence":
        return re.split(r"(?<=[.!?])\s+", " ".join(str(value).split()))[0]
    if name == "plain":
        return re.sub(r"<[^>]+>", "", str(value))
    if name == "say":
        table = dict(x.split("=", 1) for x in arg.split(";"))
        key = str(value).lower() if isinstance(value, bool) else str(value)
        if key in table:
            return table[key]
        if "*" in table:
            return table["*"]
        raise CardError(f"say: no words for the value {value!r}")
    raise CardError(f"unknown filter {name!r}")


def fill(line, view):
    """Returns the line with every {fact} filled in and shown in bold, and the list of facts used."""
    used = []

    def one(m):
        path, *filters = [x.strip() for x in m.group(1).split("|")]
        value = lookup(view, path)
        for f in filters:
            value = apply(value, f)
        if isinstance(value, bool):
            value = "yes" if value else "no"
        if isinstance(value, (dict, list)):
            raise CardError(f"{path!r} is not one fact; add a filter such as |list or |count")
        text = " ".join(str(value).replace("*", "").split())
        if text == "":
            raise CardError(f"{path!r} is empty in the record")
        used.append(path)
        # A whole phrase picked by |say reads as a sentence, so it is not bold. Short facts are.
        if any(f.startswith("say:") for f in filters) and len(text.split()) > 3:
            return text
        return f"**{text}**"

    return re.sub(r"\{([^{}]+)\}", one, line), used


def make_cards(wf, run, case=None):
    """wf = the WF object, run = its run in the full record, case = {"started": the case's clock}.
    Returns {step index: {"comes_in": [...], "after": [...]}}. A card line can use every fact of its own step box
    (in, out, rows_added, rows_updated, would_send) and the facts of the case ({case.started})."""
    cards = {}
    if len(run["steps"]) != len(wf.steps):
        raise CardError(f"{wf.key}: the record has {len(run['steps'])} step boxes, the builder has {len(wf.steps)}")
    for i, (st, rec) in enumerate(zip(wf.steps, run["steps"])):
        rec = dict(rec, case=case or {})
        spec = st["card_spec"]
        try:
            if not rec["ran"]:
                why = st.get("card_skipped") or ""
                cards[i] = {"comes_in": [], "after": [("This box did not run for our example. " + why).strip()]}
                continue
            if not spec["after"]:
                raise CardError("the box ran in the demo case but has no card lines (card=[...])")
            after = [fill(x, rec)[0] for x in spec["after"]]
            notes = []
            for s in rec.get("stand_ins", []):
                if s.get("card") and s["card"] not in notes:
                    notes.append(s["card"])
            cards[i] = {"comes_in": [fill(x, rec)[0] for x in spec["comes_in"]] if i == 0 else [], "after": after + notes}
            if i == 0 and not cards[i]["comes_in"]:
                raise CardError("the first box needs comes_in=[...] (what comes in)")
        except CardError as e:
            raise CardError(f"{wf.key}, step {i + 1} ({st['title']}): {e}") from None
    return cards
