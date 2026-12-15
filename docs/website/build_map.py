#!/usr/bin/env python3
"""
build_map.py - writes the systems map into the home page.

The map shows the five pillars with their 25 jobs, and under them the shared Core blocks.
Nothing in it is typed by hand:
  - the pillars and the job names come from the five pillar pages (site_names.py),
  - the Core blocks and every number come from the workflow build (autoflow_blueprint/).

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
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_graph import called_workflow, load_workflows    # noqa: E402
from build_story import sentence_case_name                 # noqa: E402
from site_names import read_pillars                        # noqa: E402

MAP_START = "<!-- map:start (made by docs/website/build_map.py from the build. Do not edit by hand.) -->"
MAP_END = "<!-- map:end -->"

# A Core block shows its number when this many jobs or more use it.
SHOW_COUNT_FROM = 10

INDENT = "      "


def core_blocks(build_dir):
    """[(plain name, number of jobs that use it), ...], the most used first.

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
        blocks.append((sentence_case_name(" ".join(words[3:])), len(used_by[key]), key))
    blocks.sort(key=lambda block: (-block[1], block[2]))
    return [(name, count) for name, count, _key in blocks]


def make(build_dir, website_dir):
    """The map as HTML, from the first marker to the last."""
    pillars = read_pillars(website_dir)
    jobs = sum(len(job_list) for _id, _name, _folder, job_list in pillars)
    blocks = core_blocks(build_dir)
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
    add(1, "<h3>Under the jobs: %d shared blocks</h3>" % len(blocks))
    add(1, "<p>The %d jobs run on %d workflows. %d of them are shared blocks, built once and used by any job that needs "
           "them, like asking you to approve or writing the run log. A number shows in how many of the %d jobs a block "
           "is used.</p>" % (jobs, workflows, len(blocks), jobs))
    add(1, "<ul>")
    for name, count in blocks:
        number = ' <span class="sysmap-core__n">%d of %d</span>' % (count, jobs) if count >= SHOW_COUNT_FROM else ""
        add(2, '<li class="sysmap-core__block">%s%s</li>' % (text(name), number))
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
