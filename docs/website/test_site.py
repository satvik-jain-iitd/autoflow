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
from build_story import sentence_case_name                         # noqa: E402  (plain names of the Core workflows)

# ---------- pass marks ----------
PILLAR_COUNT = 5
JOBS = 25
JOBS_PER_PILLAR = 5
CORE = 22              # Core workflow files in the build on 15 Dec 2026
# Which pillars use the shared blocks, counted from the build on 15 Dec 2026 before the tables were built.
CORE_IN_ALL_PILLARS = 7        # blocks used in all five pillars
CORE_IN_SOME_PILLARS = 8       # blocks used in two to four pillars
CORE_IN_ONE_PILLAR = 6         # blocks used in one pillar
CORE_IN_NO_JOB = 1             # blocks no job uses yet
BLOCKS_PER_PILLAR = [10, 15, 12, 13, 12]   # Marketing, Sales, Support, Finance, Operations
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
    return use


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
    chips = re.findall(r'<li class="sysmap-core__block"[^>]*>(.*?)</li>', the_map, re.S)
    rows = re.findall(r'<tr class="sysmap-use__row">\s*<th scope="row">(.*?)</th>(.*?)</tr>', the_map, re.S)
    chip_names = [text_of(re.sub(r'<span class="sysmap-core__n">.*?</span>', "", chip)) for chip in chips]
    row_names = [text_of(name) for name, _cells in rows]
    on_map = chip_names + row_names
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

    # ---------- 2b. which pillars use each shared block ----------
    use = pillar_use(build_dir, pillars)
    key_of = {name: key for key, name in plain.items()}
    pillar_names = [name for _i, name, _f, _j in pillars]
    reach = {key: sum(1 for count in counts if count) for key, counts in use.items()}
    groups = [sum(1 for n in reach.values() if n == 5), sum(1 for n in reach.values() if 2 <= n <= 4),
              sum(1 for n in reach.values() if n == 1), sum(1 for n in reach.values() if n == 0)]
    check(set(use) == set(plain), "the test's own count covers every Core workflow file", sorted(set(use) ^ set(plain)))
    check(groups == [CORE_IN_ALL_PILLARS, CORE_IN_SOME_PILLARS, CORE_IN_ONE_PILLAR, CORE_IN_NO_JOB],
          "in the build %d blocks are used in all five pillars, %d in two to four, %d in one and %d by no job"
          % (CORE_IN_ALL_PILLARS, CORE_IN_SOME_PILLARS, CORE_IN_ONE_PILLAR, CORE_IN_NO_JOB), groups)
    per_pillar = [sum(1 for counts in use.values() if counts[index]) for index in range(len(pillars))]
    check(per_pillar == BLOCKS_PER_PILLAR, "blocks used per pillar in the build: %s" % BLOCKS_PER_PILLAR, per_pillar)

    want_band = sorted(name for name, key in key_of.items() if reach.get(key) == 5)
    check(bool(chip_names) and sorted(chip_names) == want_band,
          'the band "in all five pillars" holds exactly the blocks that all five pillars use', sorted(set(chip_names) ^ set(want_band)))
    band_numbers = {text_of(re.sub(r'<span class="sysmap-core__n">.*?</span>', "", chip)): re.search(r'<span class="sysmap-core__n">(\d+) of (\d+)</span>', chip)
                    for chip in chips}
    wrong_numbers = [(name, found.groups() if found else None, sum(use[key_of[name]])) for name, found in band_numbers.items()
                     if name in key_of and (not found or int(found.group(1)) != sum(use[key_of[name]]) or int(found.group(2)) != JOBS)]
    check(bool(band_numbers) and not wrong_numbers, "every block in the band shows in how many of the %d jobs it is used, and the number is right" % JOBS, wrong_numbers)

    tables = re.findall(r'<table class="sysmap-use">(.*?)</table>', the_map, re.S)
    check(len(tables) == 2, "the panel has two tables: blocks used in some pillars, and blocks used in one", len(tables))
    heads_ok = all([text_of(head) for head in re.findall(r'<th scope="col" class="sysmap-use__pillar">.*?<span class="sysmap-use__name">(.*?)</span>', table, re.S)] == pillar_names
                   for table in tables) and bool(tables)
    check(heads_ok, "every table has the five pillars as its column heads, in the site's order")
    wrong_rows, in_table = [], [[], []]
    for number, table in enumerate(tables[:2]):
        for name, cells in re.findall(r'<tr class="sysmap-use__row">\s*<th scope="row">(.*?)</th>(.*?)</tr>', table, re.S):
            name = text_of(name)
            in_table[number].append(name)
            counts = use.get(key_of.get(name), None)
            if counts is None:
                wrong_rows.append((name, "not a Core block"))
                continue
            tds = re.findall(r"<td[^>]*>(.*?)</td>", cells, re.S)
            if not any(counts):                       # no job uses it: one cell of words, no dot
                if len(tds) != 1 or "sysmap-use__dot" in cells or "no job uses it yet" not in text_of(cells).lower():
                    wrong_rows.append((name, "must say 'no job uses it yet' and show no dot"))
                continue
            if len(tds) != len(pillars):
                wrong_rows.append((name, "%d cells" % len(tds)))
                continue
            for index, cell in enumerate(tds):
                dot, said = "sysmap-use__dot" in cell, text_of(cell)
                want = "%d of %d %s jobs" % (counts[index], len(pillars[index][3]), pillar_names[index]) if counts[index] else "not used"
                if dot != bool(counts[index]) or said != want:
                    wrong_rows.append((name, pillar_names[index], said, "want: " + want))
    check(bool(rows) and not wrong_rows, "every row shows a dot under exactly the pillars that use its block, with the count in words", wrong_rows)
    want_some = sorted(name for name, key in key_of.items() if 2 <= reach.get(key, 0) <= 4)
    want_rest = sorted(name for name, key in key_of.items() if reach.get(key, 0) <= 1)
    check(sorted(in_table[0]) == want_some and sorted(in_table[1]) == want_rest,
          "the first table holds the blocks used in two to four pillars, the second the blocks used in one pillar or by no job",
          [sorted(set(in_table[0]) ^ set(want_some)), sorted(set(in_table[1]) ^ set(want_rest))])
    order = lambda name: (-reach[key_of[name]], [index for index, count in enumerate(use[key_of[name]]) if count], key_of[name])
    check(all(names_in == sorted(names_in, key=order) for names_in in in_table if all(name in key_of for name in names_in)) and any(in_table),
          "rows are in order: more pillars first, then by pillar, then by the build's file name")

    panel = the_map[the_map.find('<div class="sysmap-core">'):]
    # the words: the heading, the sentence, the label of the band and the two captions.
    # Left out: the chips, the rows of the tables, and the line that only names the pillars 1 to 5.
    words_only = panel
    for part in (r'<ul class="sysmap-core__all">.*?</ul>', r"<thead>.*?</thead>", r"<tbody>.*?</tbody>", r'<p class="sysmap-use__key".*?</p>'):
        words_only = re.sub(part, " ", words_only, flags=re.S)
    numbers = sorted(int(number) for number in re.findall(r"\d+", text_of(words_only)))
    workflow_files = len(glob.glob(os.path.join(build_dir, "workflows", "**", "*.json"), recursive=True))
    want_numbers = sorted([len(core_files),                                                               # the heading
                           JOBS, workflow_files, len(core_files), groups[0], len(core_files) - groups[0],  # the sentence
                           groups[0], groups[1], groups[2]]                                               # the band and the two tables
                          + ([groups[3]] if groups[3] else []))                                           # "and 1 with no job yet"
    second_caption = text_of(re.search(r"<caption>(.*?)</caption>", tables[1], re.S).group(1)) if len(tables) == 2 else ""
    check(not groups[3] or "with no job yet" in second_caption,
          "the second table says in its title that it also holds the blocks with no job yet", second_caption)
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
