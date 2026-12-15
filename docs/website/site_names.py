#!/usr/bin/env python3
"""
site_names.py - the names the website uses for its five pillars and its 25 jobs.

The five pillar pages are the one place where a job gets its name. The systems map on the home
page (build_map.py) and the explorer at /how-it-works/ (build_graph.py) both read the names from
here. So a job has one name everywhere on the site.

A job is a link to /how-it-works/#/<job id> on a pillar page. Its name is the heading above it.
"""
import html
import os
import re

# The site's fixed pillar order: (id in the data, name in the menu, folder of its page).
PILLARS = [
    ("marketing", "Marketing", "social-media-automation"),
    ("sales", "Sales", "sales-automation"),
    ("support", "Support", "customer-support-automation"),
    ("finance", "Finance", "finance-document-automation"),
    ("operations", "Operations", "operations-automation"),
]

JOB_LINK = re.compile(r'href="/how-it-works/#/([a-z]+\d)"')
HEADING = re.compile(r"<h3[^>]*>(.*?)</h3>", re.S)


def text_of(markup):
    """The words of a piece of HTML, without its tags."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", markup))).strip()


def read_pillars(website_dir):
    """[(pillar id, pillar name, page folder, [(job id, job name), ...]), ...] in the site's order."""
    found = []
    for pillar_id, name, folder in PILLARS:
        with open(os.path.join(website_dir, folder, "index.html"), encoding="utf-8") as handle:
            page = handle.read()
        jobs, seen = [], set()
        for link in JOB_LINK.finditer(page):
            job_id = link.group(1)
            if job_id in seen:
                continue
            seen.add(job_id)
            headings = HEADING.findall(page[:link.start()])
            jobs.append((job_id, text_of(headings[-1]) if headings else ""))
        found.append((pillar_id, name, folder, jobs))
    return found


def job_names(website_dir):
    """{job id: the name on its pillar page}."""
    return {job_id: name for _id, _name, _folder, jobs in read_pillars(website_dir) for job_id, name in jobs}
