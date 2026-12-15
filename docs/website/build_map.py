#!/usr/bin/env python3
"""
build_map.py - writes the systems map into the home page.

The map shows the five pillars with their 25 jobs, and under them the shared Core blocks,
sorted by the kind of work they do (Understand, Write, Your records ...).
Where its facts come from:
  - the pillars and the job names: the five pillar pages (site_names.py),
  - the Core blocks and every number: the workflow build (autoflow_blueprint/),
  - the kind of work of a block: the action the job explorer already gives that block
    (SHARED_STEP_ACTION in build_graph.py), and the explorer's own names and signs (assets/explore.js).
    So the map and /how-it-works/ use the same words for the same work.

The map is plain HTML between two markers in website/index.html. It needs no JavaScript and no
data file. Run this script again whenever the build or a job name changes, then run test_site.py.

The idea of this map and its first form are Bhavya's (branch feature/experience-page).

usage: build_map.py <build folder> <website folder>            writes the map into the home page
       build_map.py <build folder> <website folder> --check    only says if the page is up to date
"""
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_graph import SHARED_STEP_ACTION, called_workflow, load_workflows    # noqa: E402
from build_story import sentence_case_name                 # noqa: E402
from site_names import read_pillars                        # noqa: E402

MAP_START = "<!-- map:start (made by docs/website/build_map.py from the build. Do not edit by hand.) -->"
MAP_END = "<!-- map:end -->"

INDENT = "      "

# The kinds of work the shared blocks do: (name on the map, the explorer's actions it holds, the sign it shows).
# This is the explorer's kit (docs/website/DESIGN.md, "The kit"). An action of the home "AutoFlow" is a kind of
# its own, under the explorer's name for it. The actions of the homes "Outside", "Your records" and "Your team"
# stand together. Satvik asked for this on 15 Dec 2026: sort the 22 blocks by what they do, not by pillar.
KINDS_OF_WORK = [
    ("Take in and send out", ("arrive", "send"), "send"),
    ("Understand", ("understand",), "understand"),
    ("Write", ("write",), "write"),
    ("Check the time", ("time",), "time"),
    ("Files and links", ("files",), "files"),
    ("Your records", ("memory", "log"), "memory"),
    ("Your team", ("person", "team"), "person"),
]
# CORE MAIN 01 is no step of a job, so the explorer gives it no action. It runs when a workflow fails and
# hands over to "Alert team". That is telling the team.
NO_STEP_ACTION = "team"


def core_use(build_dir):
    """[(plain name, file name, the jobs that use the block), ...] for every Core workflow file.

    A job uses a block when one of its workflows calls it, or calls another Core block that
    calls it. The error alert is used by a job when one of its workflows names it as the
    workflow to run on an error.
    """
    workflows = load_workflows(build_dir)
    system_of = {}
    for path in glob.glob(os.path.join(build_dir, "workflows", "**", "*.json"), recursive=True):
        relative = os.path.relpath(path, os.path.join(build_dir, "workflows"))
        system_of[os.path.basename(path)[:-5]] = relative.split(os.sep)[0]
    core = sorted(key for key, system in system_of.items() if system == "core")

    def direct_calls(key):
        workflow = workflows[key]
        calls = {called_workflow(node) for node in workflow["nodes"] if node["type"].endswith("executeWorkflow")}
        on_error = json.dumps((workflow.get("settings") or {}).get("errorWorkflow", ""))
        calls |= {name for name in core if "@@WF:%s@@" % name in on_error}
        return {call for call in calls if call in core}

    used_by = {key: set() for key in core}
    for key, system in system_of.items():
        if system == "core":
            continue
        reached, todo = set(), list(direct_calls(key))
        while todo:
            block = todo.pop()
            if block in reached:
                continue
            reached.add(block)
            todo.extend(direct_calls(block))
        for block in reached:
            used_by[block].add(system)

    blocks = []
    for key in core:
        words = workflows[key]["name"].split()          # 'CORE SUB 50 LLM Call'
        blocks.append((sentence_case_name(" ".join(words[3:])), key, used_by[key]))
    return blocks


def explorer_signs(website_dir):
    """{action: the path of its sign}, read from the explorer's own script, so the two pages show one drawing."""
    with open(os.path.join(website_dir, "assets", "explore.js"), encoding="utf-8") as handle:
        script = handle.read()
    part = script[script.find("var SIGNS"):script.find("var TABLE_WORDS")]
    return dict(re.findall(r'(\w+): "(M[^"]+)"', part))


def by_kind(build_dir, jobs_on_site):
    """[(name of the kind, action of its sign, its blocks), ...] in the order of KINDS_OF_WORK.

    A block is (plain name, number of jobs that use it). Inside a kind the most used block comes first.
    """
    kinds = [(name, sign, []) for name, _actions, sign in KINDS_OF_WORK]
    place = {action: index for index, (_name, actions, _sign) in enumerate(KINDS_OF_WORK) for action in actions}
    for name, key, used in core_use(build_dir):
        action = SHARED_STEP_ACTION.get(key.split("_")[-1]) if key.split("_")[1] == "SUB" else NO_STEP_ACTION
        if action not in place:
            sys.exit("the Core block %s has the action %r, which is in no kind of work. Add it to KINDS_OF_WORK." % (key, action))
        kinds[place[action]][2].append((name, len(used & jobs_on_site), key))
    return [(name, sign, [(block, jobs) for block, jobs, _key in sorted(blocks, key=lambda block: (-block[1], block[2]))])
            for name, sign, blocks in kinds]


def make(build_dir, website_dir):
    """The map as HTML, from the first marker to the last."""
    pillars = read_pillars(website_dir)
    jobs = sum(len(job_list) for _id, _name, _folder, job_list in pillars)
    kinds = by_kind(build_dir, {job_id for _id, _name, _folder, job_list in pillars for job_id, _job_name in job_list})
    signs = explorer_signs(website_dir)
    blocks = sum(len(kind_blocks) for _name, _sign, kind_blocks in kinds)
    workflows = len(glob.glob(os.path.join(build_dir, "workflows", "**", "*.json"), recursive=True))
    text = html.escape

    lines = [MAP_START]
    add = lambda depth, line: lines.append(INDENT + "  " * depth + line)
    add(0, '<div class="head head--split">')
    add(1, '<h2 id="map-title">All %d jobs on one map</h2>' % jobs)
    add(1, '<p class="lead">Pick a job to see its steps, one by one.</p>')
    add(0, "</div>")
    add(0, '<ol class="sysmap">')
    for number, (_id, name, folder, job_list) in enumerate(pillars, 1):
        add(1, '<li class="sysmap__col">')
        add(2, '<h3><span class="sysmap__n" aria-hidden="true">%d</span><a href="/%s/">%s</a></h3>' % (number, folder, text(name)))
        add(2, "<ul>")
        for job_id, job_name in job_list:
            add(3, '<li><a href="/how-it-works/#/%s">%s</a></li>' % (job_id, text(job_name)))
        add(2, "</ul>")
        add(1, "</li>")
    add(0, "</ol>")

    add(0, '<div class="sysmap-core">')
    add(1, "<h3>Under the jobs: %d shared blocks</h3>" % blocks)
    add(1, "<p>The %d jobs run on %d workflows. %d of them are shared blocks, built once and used by any job that needs "
           "them. They do %d kinds of work. The number beside a block says how many of the %d jobs use it.</p>"
           % (jobs, workflows, blocks, len(kinds), jobs))
    add(1, '<ul class="sysmap-kinds">')
    for name, sign, kind_blocks in kinds:
        add(2, '<li class="sysmap-kind">')
        add(3, '<h4><svg class="sysmap-kind__sign" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="%s"/></svg>'
               '%s <span class="sysmap-core__count">%d</span></h4>' % (signs[sign], text(name), len(kind_blocks)))
        add(3, "<ul>")
        for block, used in kind_blocks:
            number = '<span class="sysmap-core__n">%d of %d</span>' % (used, jobs) if used else '<span class="sysmap-core__n sysmap-core__n--none">no job yet</span>'
            add(4, '<li class="sysmap-core__block"><span class="sysmap-core__name">%s</span> %s</li>' % (text(block), number))
        add(3, "</ul>")
        add(2, "</li>")
    add(1, "</ul>")
    add(0, "</div>")
    lines.append(INDENT + MAP_END)
    return "\n".join(lines)


def main(build_dir, website_dir, check_only):
    home_path = os.path.join(website_dir, "index.html")
    with open(home_path, encoding="utf-8") as handle:
        home = handle.read()
    start, end = home.find("<!-- map:start"), home.find(MAP_END)
    if start < 0 or end < start:
        sys.exit("the home page has no map markers. Put '<!-- map:start -->' and '%s' where the map goes." % MAP_END)
    made = make(build_dir, website_dir)
    if home[start:end + len(MAP_END)] == made:
        print("the map on the home page is up to date")
        return
    if check_only:
        sys.exit("the map on the home page is OUT OF DATE. Run build_map.py without --check.")
    with open(home_path, "w", encoding="utf-8") as handle:
        handle.write(home[:start] + made + home[end + len(MAP_END):])
    print("wrote the map into", home_path)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] != "--check"):
        sys.exit("usage: build_map.py <build folder> <website folder> [--check]")
    main(sys.argv[1], sys.argv[2], len(sys.argv) == 4)
