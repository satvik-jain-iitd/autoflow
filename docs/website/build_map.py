#!/usr/bin/env python3
"""
build_map.py - writes the systems map into the home page.

The map shows the five pillars with their 25 jobs, and under them the shared Core blocks:
one band for the blocks that all five pillars use, and two small tables that show, with a dot,
which pillars use each of the other blocks.
Nothing in it is typed by hand:
  - the pillars and the job names come from the five pillar pages (site_names.py),
  - the Core blocks, every number and every dot come from the workflow build (autoflow_blueprint/).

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

INDENT = "      "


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


def by_pillar(build_dir, pillars):
    """One entry per Core block: its name, and how many jobs of each pillar use it.

    Returns three lists, each sorted the way the map shows it:
      in_all   blocks that all pillars use (most used first),
      in_some  blocks that two or more pillars use, but not all,
      the_rest blocks that one pillar uses, then blocks that no job uses yet.
    """
    jobs_of = [[job_id for job_id, _name in job_list] for _id, _name, _folder, job_list in pillars]
    blocks = []
    for name, key, used in core_use(build_dir):
        counts = [sum(1 for job_id in job_ids if job_id in used) for job_ids in jobs_of]
        where = [index for index, count in enumerate(counts) if count]
        blocks.append({"name": name, "key": key, "counts": counts, "jobs": sum(counts), "where": where})
    order = lambda block: (-len(block["where"]), block["where"], block["key"])
    in_all = sorted((block for block in blocks if len(block["where"]) == len(pillars)), key=lambda block: (-block["jobs"], block["key"]))
    in_some = sorted((block for block in blocks if 2 <= len(block["where"]) < len(pillars)), key=order)
    the_rest = sorted((block for block in blocks if len(block["where"]) <= 1), key=order)
    return in_all, in_some, the_rest


def make(build_dir, website_dir):
    """The map as HTML, from the first marker to the last."""
    pillars = read_pillars(website_dir)
    jobs = sum(len(job_list) for _id, _name, _folder, job_list in pillars)
    in_all, in_some, the_rest = by_pillar(build_dir, pillars)
    blocks = len(in_all) + len(in_some) + len(the_rest)
    in_one = [block for block in the_rest if block["where"]]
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
           "them. %d are used in every pillar. The tables show which pillars use the other %d.</p>"
           % (jobs, workflows, blocks, len(in_all), blocks - len(in_all)))
    add(1, '<h4>In all five pillars <span class="sysmap-core__count">%d</span></h4>' % len(in_all))
    add(1, '<ul class="sysmap-core__all">')
    for block in in_all:
        add(2, '<li class="sysmap-core__block">%s <span class="sysmap-core__n">%d of %d</span></li>' % (text(block["name"]), block["jobs"], jobs))
    add(1, "</ul>")
    # On a narrow screen the column heads are the pillar numbers. This line says which number is which pillar.
    add(1, '<p class="sysmap-use__key" aria-hidden="true">%s</p>'
           % "".join("<span><b>%d</b> %s</span>" % (number, text(name)) for number, (_id, name, _folder, _jobs) in enumerate(pillars, 1)))
    add(1, '<div class="sysmap-use-pair">')
    no_job = len(the_rest) - len(in_one)
    also = '<span class="sysmap-use__also">, and %d with no job yet</span>' % no_job if no_job else ""
    tables = [("In two to four pillars", len(in_some), "", in_some), ("In one pillar", len(in_one), also, the_rest)]
    for caption, count, more, rows in tables:
        add(2, '<table class="sysmap-use">')
        add(3, '<caption>%s <span class="sysmap-core__count">%d</span>%s</caption>' % (caption, count, more))
        add(3, "<thead>")
        add(4, "<tr>")
        add(5, '<th scope="col" class="sysmap-use__block"><span class="visually-hidden">Shared block</span></th>')
        for number, (_id, name, _folder, _jobs) in enumerate(pillars, 1):
            add(5, '<th scope="col" class="sysmap-use__pillar"><span class="sysmap-use__num" aria-hidden="true">%d</span>'
                   '<span class="sysmap-use__name">%s</span></th>' % (number, text(name)))
        add(4, "</tr>")
        add(3, "</thead>")
        add(3, "<tbody>")
        for block in rows:
            add(4, '<tr class="sysmap-use__row">')
            add(5, '<th scope="row">%s</th>' % text(block["name"]))
            if not block["where"]:
                add(5, '<td colspan="%d" class="sysmap-use__none">no job uses it yet</td>' % len(pillars))
            else:
                for index, count in enumerate(block["counts"]):
                    if count:
                        add(5, '<td><span class="sysmap-use__dot" aria-hidden="true"></span><span class="visually-hidden">%d of %d %s jobs</span></td>'
                               % (count, len(pillars[index][3]), text(pillars[index][1])))
                    else:
                        add(5, '<td><span class="sysmap-use__gap" aria-hidden="true"></span><span class="visually-hidden">not used</span></td>')
            add(4, "</tr>")
        add(3, "</tbody>")
        add(2, "</table>")
    add(1, "</div>")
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
