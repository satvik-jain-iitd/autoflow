#!/usr/bin/env python3
"""
test_site.py - checks the rules that hold across the whole site:
the systems map on the home page (the jobs by pillar, the shared blocks by kind of work),
one name per job, and the menu.

Run it after build_map.py. It must end with "all checks passed".

The pass marks below were fixed on 15 Dec 2026, before the map was built.
Change a mark only after Satvik has agreed to the new count.

usage: test_site.py <build folder> <website folder>
       (the build folder is autoflow_blueprint/ in this repo)
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_names import PILLARS, read_pillars, job_names, text_of   # noqa: E402
from build_story import sentence_case_name                         # noqa: E402  (plain names of the Core workflows)
from build_graph import SHARED_STEP_ACTION                         # noqa: E402  (the explorer's action for each shared step)

# ---------- pass marks ----------
PILLAR_COUNT = 5
JOBS = 25
JOBS_PER_PILLAR = 5
CORE = 22              # Core workflow files in the build on 15 Dec 2026
# The shared blocks, sorted by the kind of work they do. Satvik's word on 15 Dec 2026: sort the 22 by what
# they do, not by pillar. The kinds are the explorer's own kit (docs/website/DESIGN.md, "The kit"): an action
# of the home "AutoFlow" is a kind of its own, and the actions of the homes "Outside", "Your records" and
# "Your team" stand together. Fixed before the panel was rebuilt: the name, the explorer's actions, the count.
KINDS_OF_WORK = [("Take in and send out", ("arrive", "send"), 3), ("Understand", ("understand",), 4),
                 ("Write", ("write",), 3), ("Check the time", ("time",), 2), ("Files and links", ("files",), 2),
                 ("Your records", ("memory", "log"), 5), ("Your team", ("person", "team"), 3)]
ALERT_TEAM = "CORE_SUB_61"     # a Core workflow that is no step of a job must hand over to this block
PAGES = ["index.html", "social-media-automation/index.html", "sales-automation/index.html",
         "customer-support-automation/index.html", "finance-document-automation/index.html",
         "operations-automation/index.html", "how-it-works/index.html", "pilot/index.html",
         "brief/index.html", "404.html"]
MENU = ["What we automate", "How it works", "Pricing", "Questions"]

MAP_START = "<!-- map:start"
MAP_END = "<!-- map:end -->"

# Text that must never be in the map.
FORBIDDEN = {
    "outside web address": r"https?://|www\.",
    "email address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
    "IP address": r"\b\d{1,3}(?:\.\d{1,3}){3}\b",
    "webhook path": r"/webhook|/form/|/rest/",
    "build token": r"@@",
    "secret word": r"api[_-]?key|password|passwd|secret|bearer|authorization|credential",
    "file name of the build": r"\b[A-Z]{3,4}\d?_(?:MAIN|SUB)_\d+\b",
    "workflow code": r"\b[A-Z]{3,4}\d? (?:MAIN|SUB) \d+\b",
    # some shared blocks are used by one job only, and the approve block by 18 of the 25
    "claim that every job uses every shared block": r"under every job|many jobs share|every job (?:uses|asks|shares)",
}

failed = 0


def check(ok, what, got=None):
    global failed
    if not ok:
        failed += 1
    print(("PASS " if ok else "FAIL ") + what + ("" if ok or got is None else "  -> " + str(got)[:300]))


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def pillar_use(build_dir, pillars):
    """{Core file name: [number of jobs per pillar that use the block]}, in the site's pillar order.

    This is the test's own count, made a different way than build_map.py: it reads each workflow file as
    plain text and looks for the build's "@@WF:CORE_...@@" marks. A job uses a block when one of its files
    names it, or names another Core file that names it.
    """
    mark = re.compile(r"@@WF:(CORE_[A-Z]+_\d+)@@")
    root = os.path.join(build_dir, "workflows")
    named_by_job, named_by_core = {}, {}
    for path in glob.glob(os.path.join(root, "**", "*.json"), recursive=True):
        folder = os.path.relpath(path, root).split(os.sep)[0]
        found = set(mark.findall(read(path)))
        if folder == "core":
            key = os.path.basename(path)[:-5]
            named_by_core[key] = found - {key}
        else:
            named_by_job.setdefault(folder, set()).update(found)
    use = {key: [0] * len(pillars) for key in named_by_core}
    for index, (_id, _name, _folder, job_list) in enumerate(pillars):
        for job_id, _job_name in job_list:
            reached, todo = set(), list(named_by_job.get(job_id, ()))
            while todo:
                key = todo.pop()
                if key in reached or key not in named_by_core:
                    continue
                reached.add(key)
                todo.extend(named_by_core[key])
            for key in reached:
                use[key][index] += 1
    return use, named_by_core


def main(build_dir, website_dir):
    pillars = read_pillars(website_dir)
    names = job_names(website_dir)

    # ---------- 1. one name per job ----------
    check(len(pillars) == PILLAR_COUNT, "the site has %d pillar pages" % PILLAR_COUNT, len(pillars))
    check(all(len(jobs) == JOBS_PER_PILLAR for _i, _n, _f, jobs in pillars),
          "every pillar page names %d jobs" % JOBS_PER_PILLAR, [len(jobs) for _i, _n, _f, jobs in pillars])
    check(len(names) == JOBS and all(names.values()), "the pillar pages name %d different jobs" % JOBS, len(names))

    graph = json.loads(read(os.path.join(website_dir, "assets", "data", "graph.json")))
    explorer = {}
    for job in graph["jobs"]:
        explorer.setdefault(job["sid"], job["job"])
    check(set(explorer) == set(names), "the explorer and the pillar pages hold the same %d jobs" % JOBS,
          sorted(set(explorer) ^ set(names)))
    other = sorted((job_id, names.get(job_id), explorer.get(job_id)) for job_id in names if names[job_id] != explorer.get(job_id))
    check(not other, "every job has the same name on its pillar page and in the explorer", other)

    # ---------- 2. the map on the home page ----------
    home = read(os.path.join(website_dir, "index.html"))
    has_map = home.count(MAP_START) == 1 and home.count(MAP_END) == 1 and home.find(MAP_START) < home.find(MAP_END)
    check(has_map, "the home page holds the map once, between its two markers")
    the_map = home[home.find(MAP_START):home.find(MAP_END) + len(MAP_END)] if has_map else ""

    try:
        import build_map
        made = build_map.make(build_dir, website_dir)
    except Exception as problem:          # the builder is missing or broken
        made = None
        check(False, "build_map.py makes the map", repr(problem))
    if made is not None:
        check(the_map == made, "the map on the page is exactly what build_map.py makes from the build",
              "run: python3 docs/website/build_map.py %s %s" % (build_dir, website_dir))

    columns = re.findall(r'<li class="sysmap__col">(.*?)</li>\s*(?=<li class="sysmap__col">|</ol>)', the_map, re.S)
    check(len(columns) == PILLAR_COUNT, "the map has %d pillar columns" % PILLAR_COUNT, len(columns))
    links = re.findall(r'<a href="/how-it-works/#/([a-z]+\d)">(.*?)</a>', the_map, re.S)
    check(len(links) == JOBS and len({job_id for job_id, _t in links}) == JOBS, "the map has %d job links, each once" % JOBS, len(links))
    check(all(len(re.findall(r'href="/how-it-works/#/', column)) == JOBS_PER_PILLAR for column in columns) and bool(columns),
          "every column has %d job links" % JOBS_PER_PILLAR)
    wrong = [(job_id, text_of(text), names.get(job_id)) for job_id, text in links if text_of(text) != names.get(job_id)]
    check(bool(links) and not wrong, "every job on the map has the name of its pillar page", wrong)
    heads = re.findall(r'<a href="/([a-z-]+)/">(.*?)</a>', the_map, re.S)
    want = [(folder, name) for _i, name, folder, _j in pillars]
    check([(folder, text_of(text)) for folder, text in heads] == want, "the column heads are the five pillars, in the site's order, each a link to its page",
          [(folder, text_of(text)) for folder, text in heads])

    core_files = glob.glob(os.path.join(build_dir, "workflows", "core", "*.json"))
    check(len(core_files) == CORE, "the build has %d Core workflow files" % CORE, len(core_files))
    shown = re.findall(r'<li class="sysmap-core__block"><span class="sysmap-core__name">(.*?)</span>\s*<span class="sysmap-core__n[^"]*">(.*?)</span></li>', the_map, re.S)
    on_map = [text_of(name) for name, _number in shown]
    plain = {}
    for path in core_files:
        words = json.loads(read(path))["name"].split()          # 'CORE SUB 50 LLM Call'
        plain[os.path.basename(path)[:-5]] = sentence_case_name(" ".join(words[3:]))
    check(len(on_map) == len(core_files) and sorted(on_map) == sorted(plain.values()),
          "the map names every Core workflow of the build, once", sorted(set(plain.values()) ^ set(on_map)) or len(on_map))
    counts = [int(number) for number in re.findall(r'<span class="sysmap-core__n">(\d+)', the_map)]
    check(all(1 <= number <= JOBS for number in counts), "every number in the Core row is between 1 and %d" % JOBS, counts)
    stated = re.search(r"(\d+) shared blocks", text_of(the_map))
    check(bool(stated) and int(stated.group(1)) == len(core_files), "the map says how many shared blocks there are, and the number is right",
          stated.group(0) if stated else None)

    # ---------- 2b. the shared blocks, sorted by the kind of work they do ----------
    use, named_by_core = pillar_use(build_dir, pillars)
    key_of = {name: key for key, name in plain.items()}
    check(set(use) == set(plain), "the test's own count covers every Core workflow file", sorted(set(use) ^ set(plain)))

    kinds = re.findall(r'<li class="sysmap-kind">(.*?)</li>\s*(?=<li class="sysmap-kind">|</ul>\s*</div>)', the_map, re.S)
    heads = [re.search(r"<h4>(.*?)</h4>", kind, re.S) for kind in kinds]
    kind_names = [text_of(re.sub(r"<svg.*?</svg>|<span.*?</span>", "", head.group(1), flags=re.S)) if head else "" for head in heads]
    said_counts = [int(found.group(1)) if found else -1 for found in (re.search(r'<span class="sysmap-core__count">(\d+)</span>', kind) for kind in kinds)]
    in_kind = [[text_of(name) for name in re.findall(r'<span class="sysmap-core__name">(.*?)</span>', kind, re.S)] for kind in kinds]
    check(kind_names == [name for name, _actions, _count in KINDS_OF_WORK],
          "the panel sorts the shared blocks into %d kinds of work, with the agreed names, in the agreed order" % len(KINDS_OF_WORK), kind_names)
    check([len(names_in) for names_in in in_kind] == [count for _n, _a, count in KINDS_OF_WORK] and said_counts == [len(names_in) for names_in in in_kind],
          "every kind holds the agreed number of blocks %s, and its head says that number" % [count for _n, _a, count in KINDS_OF_WORK],
          [[len(names_in) for names_in in in_kind], said_counts])
    check(sorted(name for names_in in in_kind for name in names_in) == sorted(plain.values()), "every block stands under one kind, and only one")

    # the kind must fit the action the explorer gives the block
    action_of = {key: SHARED_STEP_ACTION.get(key.split("_")[-1]) for key in plain if key.split("_")[1] == "SUB"}
    wrong_kind = []
    for (kind_name, actions, _count), names_in in zip(KINDS_OF_WORK, in_kind):
        for name in names_in:
            key = key_of.get(name)
            action = action_of.get(key)
            if action is not None:
                if action not in actions:
                    wrong_kind.append((name, "the explorer says: " + action, "the map says: " + kind_name))
            elif kind_name != "Your team" or ALERT_TEAM not in named_by_core.get(key, ()):
                # no step of a job: it may only stand under "Your team", and only if it hands over to "Alert team"
                wrong_kind.append((name, "no action in the explorer", "the map says: " + kind_name))
    check(bool(kinds) and not wrong_kind, "every block stands under the kind of work the explorer's kit gives it", wrong_kind)

    wrong_numbers = []
    for name, number in shown:
        name, number = text_of(name), text_of(number)
        jobs_using = sum(use.get(key_of.get(name), []))
        want = "%d of %d" % (jobs_using, JOBS) if jobs_using else "no job yet"
        if number != want:
            wrong_numbers.append((name, number, "want: " + want))
    check(bool(shown) and not wrong_numbers, "every block shows in how many of the %d jobs it is used, and the number is right" % JOBS, wrong_numbers)
    most_used_first = all([key_of[name] for name in names_in] == sorted((key_of[name] for name in names_in), key=lambda key: (-sum(use[key]), key))
                          for names_in in in_kind if all(name in key_of for name in names_in))
    check(bool(in_kind) and most_used_first, "inside a kind the most used block comes first")

    # the words and the signs are the explorer's own
    explorer = read(os.path.join(website_dir, "assets", "explore.js"))
    action_name = dict(re.findall(r'(\w+): \["([^"]+)", "\w+"\]', explorer[explorer.find("var ACTIONS"):explorer.find("var SIGNS")]))
    sign_of = dict(re.findall(r'(\w+): "(M[^"]+)"', explorer[explorer.find("var SIGNS"):explorer.find("var TABLE_WORDS")]))
    one_action = [(kind_name, actions[0]) for kind_name, actions, _count in KINDS_OF_WORK if len(actions) == 1]
    check(bool(action_name) and all(action_name.get(action) == kind_name for kind_name, action in one_action),
          "a kind that is one action has the name the explorer gives that action", [(kind_name, action_name.get(action)) for kind_name, action in one_action])
    signs = [re.search(r'<svg class="sysmap-kind__sign"[^>]*aria-hidden="true"[^>]*><path d="([^"]+)"', kind) for kind in kinds]
    check(bool(kinds) and bool(sign_of) and all(found and found.group(1) in [sign_of.get(action) for action in actions]
                                             for found, (_n, actions, _c) in zip(signs, KINDS_OF_WORK)),
          "every kind shows the explorer's sign for one of its actions, as decoration only")

    panel = the_map[the_map.find('<div class="sysmap-core">'):]
    words_only = re.sub(r'<span class="sysmap-core__n[^"]*">.*?</span>', " ", panel, flags=re.S)
    numbers = sorted(int(number) for number in re.findall(r"\d+", text_of(re.sub(r"<svg.*?</svg>", " ", words_only, flags=re.S))))
    workflow_files = len(glob.glob(os.path.join(build_dir, "workflows", "**", "*.json"), recursive=True))
    want_numbers = sorted([len(core_files),                                                             # the heading
                           JOBS, workflow_files, len(core_files), len(KINDS_OF_WORK), JOBS]            # the sentences
                          + [count for _n, _a, count in KINDS_OF_WORK])                                 # the head of each kind
    check(numbers == want_numbers, "every number in the panel's words is counted from the build: %s" % want_numbers, numbers)

    words = text_of(the_map)
    for label, pattern in FORBIDDEN.items():
        found = re.findall(pattern, the_map if label == "outside web address" else words, re.I)
        check(not found, "the map holds no " + label, found[:3])

    # ---------- 3. the menu ----------
    menus, how = {}, {}
    for page in PAGES:
        text = read(os.path.join(website_dir, page))
        header = text[text.find("<header"):text.find("</header>")]
        nav = re.search(r'<nav class="desktop-nav"[^>]*>(.*?)</nav>', header, re.S)
        items = re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', nav.group(1) if nav else "", re.S)
        menus[page] = [text_of(label) for _href, label in items if text_of(label) in MENU]
        # every link with these words, in the header and in the phone menu
        how[page] = sorted({href for href, label in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', text, re.S) if text_of(label) == "How it works"})
    check(all(menu == MENU for menu in menus.values()), "every page has the same menu", {p: m for p, m in menus.items() if m != MENU})
    wrong_how = {page: hrefs for page, hrefs in how.items() if hrefs != ["/how-it-works/"]}
    check(not wrong_how, 'on every page the menu item "How it works" opens /how-it-works/', wrong_how)

    print()
    if failed:
        sys.exit("%d check(s) FAILED" % failed)
    print("all checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: test_site.py <build folder> <website folder>")
    main(sys.argv[1], sys.argv[2])
