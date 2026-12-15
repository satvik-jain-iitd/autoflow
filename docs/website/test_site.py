#!/usr/bin/env python3
"""
test_site.py - checks the rules that hold across the whole site:
the systems map on the home page, one name per job, and the menu.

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

# ---------- pass marks ----------
PILLAR_COUNT = 5
JOBS = 25
JOBS_PER_PILLAR = 5
CORE = 22              # Core workflow files in the build on 15 Dec 2026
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
    blocks = re.findall(r'<li class="sysmap-core__block"[^>]*>(.*?)</li>', the_map, re.S)
    check(len(blocks) == len(core_files), "the map names every Core workflow of the build, once", len(blocks))
    counts = [int(number) for number in re.findall(r'<span class="sysmap-core__n">(\d+)', the_map)]
    check(all(1 <= number <= JOBS for number in counts), "every number in the Core row is between 1 and %d" % JOBS, counts)
    stated = re.search(r"(\d+) shared blocks", text_of(the_map))
    check(bool(stated) and int(stated.group(1)) == len(core_files), "the map says how many shared blocks there are, and the number is right",
          stated.group(0) if stated else None)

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
