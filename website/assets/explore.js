/*
  AutoFlow website. The job explorer on /how-it-works/.
  Vanilla JS, loaded with `defer`. It reads one data file, /assets/data/graph.json,
  which docs/website/build_graph.py makes from the workflow build. No name on the stage
  is typed here: change the build, run the script, and the page follows.

  The focus view: the stage is a window onto one long line. A camera keeps the current node in the
  middle. The node before and every way on stay in view: on the stage when they fit at a size you can
  read, as a chip on its edge when they do not. Nothing is ever shrunk to fit.

  The address keeps the place: #/sal1/main-01/3 is the job SAL-1, its first workflow, moment 3.
  Keys: left and right arrows step, Ctrl K (or Cmd K) searches.
*/
(function () {
  "use strict";

  var root = document.getElementById("explorer");
  if (!root) return;

  var $ = function (id) { return document.getElementById(id); };
  var ui = {
    side: $("xp-side"), sideClose: $("xp-side-close"), backdrop: $("xp-backdrop"), menu: $("xp-menu"),
    total: $("xp-total"), tree: $("xp-tree"),
    progToggle: $("xp-progress-toggle"), progCount: $("xp-progress-count"), progBody: $("xp-progress-body"),
    barFill: $("xp-bar-fill"), progRows: $("xp-progress-rows"),
    main: root.querySelector(".xp-main"), title: $("xp-title"), meta: $("xp-meta"), does: $("xp-does"), status: $("xp-status"),
    show: $("xp-show"), rail: $("xp-rail"), track: $("xp-track"),
    stage: $("xp-stage"), world: $("xp-world"), heads: $("xp-heads"), peeks: $("xp-peeks"),
    now: $("xp-now"), inn: $("xp-in"), out: $("xp-out"), mid: $("xp-mid"),
    part: $("xp-part"), kind: $("xp-kind"), count: $("xp-count"), name: $("xp-name"), stepText: $("xp-step-text"), facts: $("xp-facts"),
    nav: $("xp-nav"), back: $("xp-back"), next: $("xp-next"), nextLabel: $("xp-next-label"),
    search: $("xp-search"), q: $("xp-q"), results: $("xp-results"), searchClose: $("xp-search-close"), resultCount: $("xp-result-count"),
    kbdHint: $("xp-kbd-hint")
  };

  /* The kit: 13 actions, "Work it out" for plumbing that changes the record, and plumbing itself.
     Each has a name and a home. The home picks the colours of its 3D part (see explore.css). */
  var ACTIONS = {
    arrive: ["Arrive", "out"], send: ["Send", "out"],
    safety: ["Safety check", "safe"],
    understand: ["Understand", "af"], decide: ["Decide", "af"], write: ["Write", "af"], time: ["Check the time", "af"],
    many: ["Do many at once", "af"], files: ["Files and links", "af"], other: ["Work it out", "af"],
    memory: ["Look up or save", "rec"], log: ["Write the run log", "rec"],
    person: ["A person approves", "team"], team: ["Tell the team", "team"],
    pass: ["Pass the work on", "safe"]
  };
  /* The sign on top of each part, drawn on a 24 by 24 grid. */
  var SIGNS = {
    arrive: "M7 3h7l4 4v14H7z M14 3v4h4 M10 12h5 M10 16h5",
    send: "M21 3L3 10l7 3l3 7z M10 13l5-5",
    safety: "M12 3l7 3v6c0 4-3 7-7 9c-4-2-7-5-7-9V6z M9 12l2 2l4-4",
    understand: "M12 3l2 6l6 2l-6 2l-2 6l-2-6l-6-2l6-2z",
    decide: "M12 21v-7 M12 14L5 5 M12 14l7-9",
    write: "M4 20l4-1L19 8l-3-3L5 16z M14 7l3 3",
    time: "M12 21a9 9 0 1 0 0-18a9 9 0 0 0 0 18z M12 7v5l3 2",
    many: "M4 7l8-4 8 4-8 4z M4 12l8 4 8-4 M4 17l8 4 8-4",
    files: "M6 3h9l4 4v14H6z M15 3v4h4 M9 13h6 M9 17h4",
    other: "M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8z M12 3v3 M12 18v3 M3 12h3 M18 12h3",
    memory: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3s-3.6 3-8 3s-8-1.3-8-3z M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    log: "M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z M9 9h6 M9 13h6",
    person: "M9 11a4 4 0 1 0 0-8a4 4 0 0 0 0 8z M2 21c0-4 3-6 7-6s7 2 7 6 M16 11l2 2l4-4",
    team: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4z M10 21h4"
  };
  var TABLE_WORDS = { list: "lists rows", find: "finds a row", insert: "adds a row", update: "updates a row", save: "saves a row" };
  var START_WORDS = { form: "a form", clock: "a schedule", message: "a message or a link", mailbox: "a mailbox" };
  /* The plain sentences of "This step uses", and who gets what a step sends. The list is in website/DESIGN.md. */
  var SAY_WORDS = { loads: "It reads nothing. It loads your settings.", settings: "It reads only your settings.", notes: "It reads only the workflow's own notes.", none: "It reads nothing from the record." };
  var SHORT_WORDS = { loads: "loads your settings.", settings: "reads only your settings.", notes: "reads only the workflow's own notes.", none: "reads nothing from the record." };
  var SEND_WORDS = { ai: "the AI model", person: "the person it is for", team: "your team", approver: "the person who approves", pay: "the payment service", "public": "the page it is posted on", speech: "the speech-to-text service" };
  var SEEN_KEY = "af-explored";
  var SVG = "http://www.w3.org/2000/svg";
  var SMALLEST_ZOOM = 0.72;      // the stage never draws a node smaller than this
  var treeAtSide = window.matchMedia("(min-width: 75.0625rem)");
  var stacked = window.matchMedia("(max-width: 60rem)");

  var data = null;
  var jobs = {};             // workflow id -> its journey
  var bySid = {};            // job id -> its journeys, in order
  var order = [];            // job ids in the order of the tree
  var job = null;            // the journey on the stage
  var path = [];             // the way through it that is shown: node numbers
  var at = 0;                // where we are on that way
  var kids = {}, parents = {}, port = {};
  var els = {};
  var bounds = null;
  var drawnFid = null;
  var seen = {};             // workflow id -> true once its last moment was opened
  var allIn = false, allOut = false;
  var told = { order: 0 };   // what analytics was already told on this page view, so nothing is told twice
  var hits = [];
  var activeHit = -1;
  var index = null;

  /* ---------- small helpers ---------- */
  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }
  function draw(tag, attrs) {
    var node = document.createElementNS(SVG, tag);
    for (var key in attrs) node.setAttribute(key, attrs[key]);
    return node;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function icon(name) {
    var node = make("span", "ic");
    node.setAttribute("aria-hidden", "true");
    node.style.setProperty("--ic", "url(/assets/icons/ui-" + name + ".svg)");
    return node;
  }
  function actionOf(node) { return ACTIONS[node.a] || ACTIONS.other; }
  /* A name that ends a sentence: "Draft reply." but "Ask the model?" keeps its own mark. */
  function closed(name) { return /[.?!]$/.test(name) ? name : name + "."; }
  function isMoment(number) { return job.nodes[number].a !== "pass"; }
  function moments() { return path.filter(isMoment); }
  function momentNumber() { return moments().indexOf(path[at]) + 1; }

  /* One 3D part: three flat faces, an outline, and the action's sign lying on the top face. */
  function part(action) {
    var box = draw("svg", { "class": "xp-part xp-part--" + (ACTIONS[action] || ACTIONS.other)[1], viewBox: "0 0 120 110", "aria-hidden": "true", focusable: "false" });
    box.appendChild(draw("path", { "class": "xp-part__b", d: "M8 36 60 66v36L8 72z" }));
    box.appendChild(draw("path", { "class": "xp-part__c", d: "M112 36 60 66v36l52-30z" }));
    box.appendChild(draw("path", { "class": "xp-part__a", d: "M60 6l52 30-52 30L8 36z" }));
    box.appendChild(draw("path", { "class": "xp-part__edge", d: "M60 6l52 30v36l-52 30L8 72V36zM8 36l52 30 52-30M60 66v36" }));
    box.appendChild(draw("path", { "class": "xp-part__sign", d: SIGNS[action] || SIGNS.other, transform: "matrix(1.126 .65 -1.126 .65 60 20.4)" }));
    return box;
  }

  /* ---------- the wires ---------- */
  /* A wire has up to four ways to go. It takes the first one that crosses no other node. */
  function edgeX(node, side) { return node.x + side * (node.a === "pass" ? 11 : 46); }
  function waysToWire(a, b) {
    var ax = edgeX(a, 1), ay = a.y + 40, bx = edgeX(b, -1), by = b.y + 40, top = Math.min(a.y, b.y) - 10;
    if (bx <= ax + 8) return [[[ax, ay], [ax + 14, ay], [ax + 14, top], [bx - 14, top], [bx - 14, by], [bx, by]]];
    var bend = Math.min(40, (bx - ax) / 2), list = [];
    if (ay === by) list.push([[ax, ay], [bx, by]]);
    else {
      list.push([[ax, ay], [ax + bend, ay], [ax + bend, by], [bx, by]]);
      list.push([[ax, ay], [bx - bend, ay], [bx - bend, by], [bx, by]]);
    }
    list.push([[ax, ay], [ax + 16, ay], [ax + 16, b.y - 10], [bx - 16, b.y - 10], [bx - 16, by], [bx, by]]);
    list.push([[ax, ay], [ax + 16, ay], [ax + 16, a.y - 10], [bx - 16, a.y - 10], [bx - 16, by], [bx, by]]);
    return list;
  }
  function crossed(points, from, to) {
    var count = 0;
    job.nodes.forEach(function (node, number) {
      if (number === from || number === to) return;
      var half = node.a === "pass" ? 40 : 56, x0 = node.x - half, x1 = node.x + half;
      var y0 = node.a === "pass" ? node.y + 26 : node.y - 2, y1 = node.y + (node.a === "pass" ? 72 : 104);
      for (var k = 0; k < points.length - 1; k += 1) {
        if (Math.max(points[k][0], points[k + 1][0]) > x0 && Math.min(points[k][0], points[k + 1][0]) < x1 &&
            Math.max(points[k][1], points[k + 1][1]) > y0 && Math.min(points[k][1], points[k + 1][1]) < y1) { count += 1; break; }
      }
    });
    return count;
  }
  function route(wire) {
    var best = null, least = Infinity;
    waysToWire(job.nodes[wire[0]], job.nodes[wire[1]]).forEach(function (points) {
      var hit = crossed(points, wire[0], wire[1]);
      if (hit < least) { least = hit; best = points; }
    });
    var length = 0;
    for (var k = 1; k < best.length; k += 1) length += Math.abs(best[k][0] - best[k - 1][0]) + Math.abs(best[k][1] - best[k - 1][1]);
    return { d: "M" + best.map(function (p) { return p[0] + " " + p[1]; }).join("L"), length: Math.ceil(length) };
  }

  /* ---------- the way through a journey ---------- */
  /* The longest way on from a node: the default at every choice. */
  function longest(number, seenOnWay) {
    seenOnWay = seenOnWay || {};
    var best = [number];
    (kids[number] || []).forEach(function (next) {
      if (seenOnWay[next]) return;
      var mark = {};
      for (var key in seenOnWay) mark[key] = 1;
      mark[number] = 1;
      var candidate = [number].concat(longest(next, mark));
      if (candidate.length > best.length) best = candidate;
    });
    return best;
  }
  /* A node that is not on the shown way was pressed: find a way to it, then carry on from it. */
  function routeThrough(target) {
    var onPath = {};
    path.forEach(function (number, k) { onPath[number] = k; });
    var before = {}, queue = [target], found = -1, visited = {};
    visited[target] = 1;
    while (queue.length && found < 0) {
      var current = queue.shift();
      if (current in onPath) { found = current; break; }
      (parents[current] || []).forEach(function (p) { if (!visited[p]) { visited[p] = 1; before[p] = current; queue.push(p); } });
    }
    var head = found < 0 ? [target] : path.slice(0, onPath[found] + 1), walk = found;
    while (found > -1 && walk !== target && walk in before) { walk = before[walk]; head.push(walk); }
    path = head.concat(longest(target).slice(1));
    return head.length - 1;
  }
  /* A yes or no choice names its two ways. The build wires "yes" to the first output. */
  function wayName(from, to) {
    if (job.nodes[from].q !== "if") return "";
    var output = (port[from] || {})[to];
    return output === 0 ? "Yes: " : output === 1 ? "No: " : "";
  }

  /* ---------- the address ---------- */
  function hashFor(fid, moment) { return "#/" + jobs[fid].sid + "/" + jobs[fid].flow + (moment ? "/" + moment : ""); }
  function parse(hash) {
    var bits = String(hash || "").replace(/^#\/?/, "").split("/").filter(Boolean);
    var sid = bits[0];
    if (!sid || !bySid[sid]) return null;
    var fid = bits[1] && jobs[sid + "-" + bits[1]] ? sid + "-" + bits[1] : bySid[sid][0].fid;
    var number = parseInt(bits[2], 10);
    return { fid: fid, moment: number >= 1 ? number : 1 };
  }
  function startTarget() {
    return parse(window.location.hash) || parse("#/sal1") || { fid: data.jobs[0].fid, moment: 1 };
  }
  function writeAddress(push) {
    var address = hashFor(job.fid, momentNumber());
    try {
      if (push) window.history.pushState(null, "", address);
      else window.history.replaceState(null, "", address);
    } catch (e) { /* an embedded preview may not allow it: the page still works, the address just stays */ }
  }
  /* Open a journey at a moment. An address always means the default way through. */
  function open(target, history) {
    job = jobs[target.fid];
    path = job.path.slice();
    kids = {}; parents = {}; port = {};
    job.edges.forEach(function (wire) {
      if ((kids[wire[0]] = kids[wire[0]] || []).indexOf(wire[1]) < 0) kids[wire[0]].push(wire[1]);
      (parents[wire[1]] = parents[wire[1]] || []).push(wire[0]);
      (port[wire[0]] = port[wire[0]] || {})[wire[1]] = wire[2];
    });
    var list = moments();
    at = path.indexOf(list[Math.min(target.moment, list.length) - 1]);
    allIn = false; allOut = false;
    if (history) writeAddress(history === "push");
    render();
  }
  function show(pathIndex) {
    at = Math.max(0, Math.min(path.length - 1, pathIndex));
    allIn = false; allOut = false;
    writeAddress(false);
    render();
  }
  function goNode(number) {
    var k = path.indexOf(number);
    show(k > -1 ? k : routeThrough(number));
  }
  function stepBy(delta) {
    var list = moments(), k = list.indexOf(path[at]) + delta;
    if (k < 0) return;
    show(path.indexOf(list[k >= list.length ? 0 : k]));
  }
  function nextJourney() {
    var mine = bySid[job.sid], here = mine.indexOf(job);
    if (here < mine.length - 1) return mine[here + 1];
    return bySid[order[(order.indexOf(job.sid) + 1) % order.length]][0];
  }

  /* ---------- what has been stepped through (kept in this browser only) ---------- */
  function loadSeen() {
    try {
      JSON.parse(window.localStorage.getItem(SEEN_KEY) || "[]").forEach(function (fid) { if (jobs[fid]) seen[fid] = true; });
    } catch (e) { /* private mode: the ticks last for this visit only */ }
  }
  function saveSeen() {
    try { window.localStorage.setItem(SEEN_KEY, JSON.stringify(Object.keys(seen))); } catch (e) { /* same */ }
  }
  function jobSeen(sid) { return bySid[sid].some(function (journey) { return seen[journey.fid]; }); }

  /* ---------- left: the tree ---------- */
  function drawTree() {
    clear(ui.tree);
    var groups = [];
    data.jobs.forEach(function (journey) {
      var group = groups.filter(function (g) { return g.id === journey.gid; })[0];
      if (!group) { group = { id: journey.gid, name: journey.g, sids: [] }; groups.push(group); }
      if (group.sids.indexOf(journey.sid) < 0) group.sids.push(journey.sid);
    });
    els.groups = groups;
    groups.forEach(function (group, number) {
      var box = make("div", "xp-folder");
      box.setAttribute("data-group", group.id);
      var head = make("button", "xp-folder__head");
      head.type = "button";
      head.setAttribute("aria-expanded", "false");
      head.setAttribute("aria-controls", "xp-folder-" + group.id);
      var caret = icon("chevron-right"); caret.classList.add("xp-folder__caret");
      var folder = icon("folder"); folder.classList.add("xp-folder__icon");
      head.appendChild(caret);
      head.appendChild(folder);
      head.appendChild(make("span", null, "0" + (number + 1) + ". " + group.name));
      head.appendChild(make("span", "xp-folder__n"));
      var list = make("ul", "xp-folder__list");
      list.id = "xp-folder-" + group.id;
      list.hidden = true;
      group.sids.forEach(function (sid) {
        var item = make("li");
        var link = make("a");
        link.href = "#/" + sid;
        link.setAttribute("data-key", sid);
        link.appendChild(make("span", null, bySid[sid][0].job));
        link.appendChild(icon("check"));
        item.appendChild(link);
        list.appendChild(item);
      });
      head.addEventListener("click", function () { openFolder(list.hidden ? group.id : null); });
      box.appendChild(head);
      box.appendChild(list);
      ui.tree.appendChild(box);
    });
  }
  function openFolder(groupId) {
    ui.tree.querySelectorAll(".xp-folder").forEach(function (box) {
      var isOpen = box.getAttribute("data-group") === groupId;
      box.querySelector(".xp-folder__head").setAttribute("aria-expanded", String(isOpen));
      box.querySelector(".xp-folder__list").hidden = !isOpen;
    });
  }
  function markTree(newJourney) {
    if (newJourney) {
      /* The open job lists its workflows: the ways this job runs. */
      ui.tree.querySelectorAll(".xp-flows").forEach(function (list) { list.parentNode.removeChild(list); });
      var holder = ui.tree.querySelector('a[data-key="' + job.sid + '"]').parentNode;
      var flows = make("ul", "xp-flows");
      bySid[job.sid].forEach(function (journey) {
        var item = make("li");
        var link = make("a");
        link.href = hashFor(journey.fid, 1);
        link.setAttribute("data-flow", journey.fid);
        link.appendChild(make("span", null, journey.name));
        link.appendChild(icon("check"));
        item.appendChild(link);
        flows.appendChild(item);
      });
      holder.appendChild(flows);
      openFolder(job.gid);
    }
    ui.tree.querySelectorAll("a[data-key]").forEach(function (link) {
      var sid = link.getAttribute("data-key");
      if (sid === job.sid) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
      link.classList.toggle("is-seen", jobSeen(sid));
    });
    ui.tree.querySelectorAll("a[data-flow]").forEach(function (link) {
      var fid = link.getAttribute("data-flow");
      if (fid === job.fid) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
      link.classList.toggle("is-seen", !!seen[fid]);
    });
    var total = 0, done = 0;
    clear(ui.progRows);
    els.groups.forEach(function (group) {
      var got = group.sids.filter(jobSeen).length;
      total += group.sids.length;
      done += got;
      ui.tree.querySelector('.xp-folder[data-group="' + group.id + '"] .xp-folder__n').textContent = got + "/" + group.sids.length;
      var row = make("li");
      row.appendChild(make("span", null, group.name));
      row.appendChild(make("span", null, got + "/" + group.sids.length));
      ui.progRows.appendChild(row);
    });
    ui.total.textContent = total + " jobs";
    ui.progCount.textContent = done + " / " + total;
    ui.barFill.style.setProperty("--done", String(total ? done / total : 0));
  }

  /* ---------- the heading ---------- */
  function chip(text, className) {
    var item = make("li", className || null);
    item.appendChild(make("span", null, text));
    return item;
  }
  function drawHead() {
    ui.title.textContent = job.job + ": " + job.name;
    ui.does.textContent = job.does;
    clear(ui.meta);
    if (START_WORDS[job.start]) ui.meta.appendChild(chip("Starts from " + START_WORDS[job.start]));
    if (job.path.some(function (number) { return job.nodes[number].a === "person"; })) ui.meta.appendChild(chip("A person approves", "is-signal"));
    ui.meta.appendChild(chip(job.lanes.length + " steps"));
    if (job.demo) ui.meta.appendChild(chip(job.demo.label, "is-demo"));
    var keys = make("li", "is-keys");
    keys.appendChild(make("kbd", null, "←"));
    keys.appendChild(make("kbd", null, "→"));
    keys.appendChild(make("span", null, "step"));
    ui.meta.appendChild(keys);
  }

  /* ---------- the steps line and the stage ---------- */
  function drawStage() {
    clear(ui.world); clear(ui.heads); clear(ui.track); clear(ui.peeks);
    els.nodes = []; els.wires = []; els.lanes = []; els.heads = []; els.steps = [];
    var ys = job.nodes.map(function (node) { return node.y; });
    bounds = {
      x0: Math.min.apply(null, job.lanes.map(function (lane) { return lane.x0; })),
      x1: Math.max.apply(null, job.lanes.map(function (lane) { return lane.x1; })),
      y0: Math.min.apply(null, ys) - 50, y1: Math.max.apply(null, ys) + 118
    };
    job.lanes.forEach(function (lane, number) {
      var band = make("div", "xp-lane");
      band.style.left = lane.x0 + "px"; band.style.top = bounds.y0 + "px";
      band.style.width = (lane.x1 - lane.x0) + "px"; band.style.height = (bounds.y1 - bounds.y0) + "px";
      ui.world.appendChild(band); els.lanes.push(band);
      var tag = make("p", "xp-headtag");
      tag.appendChild(make("b", null, String(number + 1)));
      tag.appendChild(document.createTextNode(lane.t));
      ui.heads.appendChild(tag); els.heads.push(tag);
      var step = make("button", "xp-step");
      step.type = "button";
      step.setAttribute("data-l", number);
      step.appendChild(make("span", "xp-step__n", String(number + 1)));
      step.appendChild(make("span", "xp-step__t", lane.t));
      var dots = make("span", "xp-step__dots");
      dots.setAttribute("aria-hidden", "true");
      step.appendChild(dots);
      ui.track.appendChild(step); els.steps.push({ button: step, dots: dots });
    });
    var wires = draw("svg", { "class": "xp-wires", width: "1", height: "1", "aria-hidden": "true", focusable: "false" });
    job.edges.forEach(function (wire) {
      var way = route(wire);
      var line = draw("path", { "class": "xp-wire" + (wire[3] ? " is-bridge" : ""), d: way.d, "data-from": wire[0], "data-to": wire[1] });
      line.style.setProperty("--len", String(way.length));
      wires.appendChild(line); els.wires.push(line);
    });
    ui.world.appendChild(wires);
    job.nodes.forEach(function (node, number) {
      var box = make("div", "xp-node" + (node.a === "pass" ? " xp-node--pass" : ""));
      box.style.left = node.x + "px"; box.style.top = node.y + "px";
      box.setAttribute("data-i", number);
      var button = make("button", "xp-node__b");
      button.type = "button";
      button.setAttribute("aria-label", actionOf(node)[0] + ": " + node.n);
      if (node.a === "pass") button.appendChild(make("span", "xp-node__dot")); else button.appendChild(part(node.a));
      box.appendChild(button);
      box.appendChild(make("span", "xp-node__n", node.n));
      ui.world.appendChild(box); els.nodes.push(box);
    });
    els.ring = make("span", "xp-ring");
    ui.world.appendChild(els.ring);
  }
  function centreRail(lane) {
    var wide = ui.rail.clientWidth, button = els.steps[lane].button, inset = ui.track.offsetLeft, shift = 0;
    var room = wide - 2 * inset - ui.track.scrollWidth;
    if (room < -1) shift = Math.max(room, Math.min(0, wide / 2 - (button.offsetLeft + button.offsetWidth / 2)));
    ui.rail.scrollLeft = 0;
    ui.track.style.transform = "translateX(" + shift.toFixed(1) + "px)";
  }
  /* Point the camera. The current node sits in the middle. It zooms out only for neighbours that can
     fit at a size you can read. The rest wait on the edge as chips: far to the left or right on that
     side, above or below in one row along the top or the bottom. */
  function camera() {
    var box = ui.stage.getBoundingClientRect(), here = path[at], node = job.nodes[here], high = bounds.y1 - bounds.y0;
    if (!box.width || !box.height) return;
    var near = (kids[here] || []).concat(at > 0 ? [path[at - 1]] : []), zoom = 1, top = node.y, low = node.y;
    var tall = stacked.matches ? 44 : 36, x, y, zones;
    /* On a narrow stage a chip at the side would cover the current node, so every chip goes to the bottom row. */
    var narrow = box.width < 480;
    /* Take the neighbours nearest first. Each one is kept on the stage only if it still fits, across and
       down, at a size you can read. One that does not fit changes nothing: it will wait as a chip. */
    near.slice().sort(function (a, b) {
      return Math.abs(job.nodes[a].y - node.y) - Math.abs(job.nodes[b].y - node.y) || Math.abs(job.nodes[a].x - node.x) - Math.abs(job.nodes[b].x - node.x);
    }).forEach(function (number) {
      var other = job.nodes[number];
      var across = other.x === node.x ? 1 : (box.width / 2 - 6) / (Math.abs(other.x - node.x) + (other.a === "pass" ? 48 : 68));
      var down = (box.height - 50) / (Math.max(low, other.y) - Math.min(top, other.y) + 118);
      if (Math.min(across, down) < SMALLEST_ZOOM) return;
      zoom = Math.min(zoom, across, down); top = Math.min(top, other.y); low = Math.max(low, other.y);
    });
    /* Where the world sits at a zoom, when a strip at the bottom is kept free for a row of chips. */
    var aim = function (keepFree) {
      var room = box.height - keepFree;
      x = box.width / 2 - node.x * zoom;
      if (high * zoom <= room) y = (room - high * zoom) / 2 - bounds.y0 * zoom;
      else y = Math.max(room - bounds.y1 * zoom - 4, Math.min(4 - bounds.y0 * zoom, (room + 40) / 2 - ((top + low) / 2 + 58) * zoom));
      /* The current node always wins: it is never cut off, whatever its neighbours need. */
      if ((node.y + 124) * zoom + y > room - 4) y -= (node.y + 124) * zoom + y - (room - 4);
      if (node.y * zoom + y < 46) y += 46 - (node.y * zoom + y);
      zones = { left: [], right: [], top: [], bottom: [] };
      near.forEach(function (number) {
        var other = job.nodes[number], cx = other.x * zoom + x, cy = other.y * zoom + y, half = (other.a === "pass" ? 48 : 68) * zoom;
        var chipAt = { number: number, y: cy + 40 * zoom - 18, order: (number === path[at - 1] ? -1e6 : 0) + other.x + other.y / 1000 };
        if (cx - half < 0 || cx + half > box.width) zones[number === path[at - 1] || other.x < node.x ? "left" : "right"].push(chipAt);
        else if (cy < 0) zones.top.push(chipAt);
        else if (cy + 112 * zoom > room) zones.bottom.push(chipAt);
      });
      if (narrow) zones = { left: [], right: [], top: [], bottom: zones.left.concat(zones.top, zones.bottom, zones.right) };
    };
    var chipFor = function (number, className) {
      var button = make("button", "xp-peek " + className);
      button.type = "button";
      button.setAttribute("data-i", number);
      /* On a narrow stage the words "Other way" are left out, so more chips fit in one row. */
      var lead = number === path[at - 1] ? "Before: " : wayName(here, number) || (number === path[at + 1] ? "Next: " : narrow ? "" : "Other way: ");
      if (lead) button.appendChild(make("span", null, lead));
      button.appendChild(document.createTextNode(job.nodes[number].n));
      return button;
    };
    var rowOf = function (side) {
      var row = make("div", "xp-peeks__row xp-peeks__row--" + side);
      zones[side].sort(function (a, b) { return a.order - b.order; }).forEach(function (chipAt) { row.appendChild(chipFor(chipAt.number, "xp-peek--row")); });
      ui.peeks.appendChild(row);
      return row;
    };
    clear(ui.peeks);
    aim(0);
    if (zones.bottom.length) {
      /* A row of chips along the bottom: measure it, then make room for it under the current node. */
      var keepFree = rowOf("bottom").offsetHeight + 12;
      zoom = Math.max(SMALLEST_ZOOM, Math.min(zoom, (box.height - 46 - keepFree) / 124));
      aim(keepFree);
      clear(ui.peeks);
    }
    ui.world.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) scale(" + zoom.toFixed(5) + ")";

    job.lanes.forEach(function (lane, number) {
      var left = lane.x0 * zoom + x, right = lane.x1 * zoom + x, start = Math.max(8, left + 8), room = Math.min(right, box.width) - start - 8, tag = els.heads[number];
      tag.style.opacity = room >= 96 && right > 0 && left < box.width ? "1" : "0";
      tag.style.maxWidth = Math.max(96, room) + "px";
      tag.style.transform = "translateX(" + Math.max(-400, Math.min(box.width + 40, start)).toFixed(1) + "px)";
    });
    /* Only a node that is on the stage is a tab stop: the focus never lands on something out of view. */
    els.nodes.forEach(function (element, number) {
      var cx = job.nodes[number].x * zoom + x, cy = job.nodes[number].y * zoom + y;
      element.firstChild.tabIndex = cx > 20 && cx < box.width - 20 && cy > -40 && cy < box.height - 20 ? 0 : -1;
    });

    /* A chip at the side stops short of the current node. */
    var sideRoom = Math.max(140, box.width / 2 - 94);
    ["left", "right"].forEach(function (side) {
      var list = zones[side].sort(function (a, b) { return a.y - b.y; }), room = box.height - tall - 8 - (zones.bottom.length ? tall + 8 : 0), last = -Infinity;
      list.forEach(function (chipAt) { chipAt.top = Math.max(42, Math.min(room, chipAt.y), last + tall + 4); last = chipAt.top; });
      var over = list.length ? Math.max(0, list[list.length - 1].top - room) : 0;
      list.forEach(function (chipAt) {
        var button = chipFor(chipAt.number, "xp-peek--" + side);
        button.style.top = Math.max(4, chipAt.top - over) + "px";
        button.style.maxWidth = sideRoom + "px";
        ui.peeks.appendChild(button);
      });
    });
    if (zones.top.length) rowOf("top");
    if (zones.bottom.length) rowOf("bottom");
    centreRail(node.l);
  }

  /* ---------- the three panels ---------- */
  function recordBefore(pathIndex) {
    var has = {}, list = [];
    for (var k = 0; k < pathIndex; k += 1) (job.nodes[path[k]].adds || []).forEach(function (field) { if (!has[field]) { has[field] = 1; list.push(field); } });
    return list;
  }
  function fieldRow(field, flag) {
    var row = make("li", flag ? "is-" + flag : null);
    row.appendChild(make("span", null, data.fields[field] || field));
    if (flag) row.appendChild(make("span", "xp-flag", flag));
    var example = job.demo && job.demo.fields[field];
    if (example) { row.appendChild(make("small", null, "Demo: " + example)); row.classList.add("is-wide"); }
    return row;
  }
  function plainRow(child) {
    var row = make("li", "is-wide is-plain");
    row.appendChild(child);
    return row;
  }
  function foldButton(text, onPress) {
    var button = make("button", "xp-more", text);
    button.type = "button";
    button.addEventListener("click", onPress);
    return plainRow(button);
  }
  /* ---------- what a step reads ---------- */
  function plainName(field) { return data.fields[field] || field; }
  function firstThree(labels) { return labels.slice(0, 3).join(", ") + (labels.length > 3 ? " and " + (labels.length - 3) + " more" : ""); }
  function usesAt(pathIndex) {            // the fields this step reads that the record holds by then, oldest first
    var wanted = job.nodes[path[pathIndex]].uses || [];
    return recordBefore(pathIndex).filter(function (field) { return wanted.indexOf(field) >= 0; });
  }
  function sayOf(node) { return node.ask ? "It asks your records: the " + node.ask[0].replace(/_/g, " ") + " table." : SAY_WORDS[node.say] || SAY_WORDS.none; }
  function shortSay(node) { return node.ask ? "asks your records." : SHORT_WORDS[node.say] || SHORT_WORDS.none; }
  function originOf(field, pathIndex) {   // the last step before this one that gave the field
    if (field.indexOf("in:") === 0) return "from the form";
    for (var p = pathIndex - 1; p >= 0; p -= 1) { var giver = job.nodes[path[p]]; if ((giver.adds || []).indexOf(field) >= 0) return "from step " + (giver.l + 1) + ": " + giver.n; }
    return "";
  }
  /* Analytics is told three things about this page: a job was opened, its last moment was reached, and
     (in analytics/posthog.js) "Book a call" was pressed. No cookie, nothing about the visitor. */
  function tell(name, props) { try { if (window.posthog && typeof window.posthog.capture === "function") window.posthog.capture(name, props); } catch (e) { /* analytics never breaks the page */ } }
  function fits(pane) { return window.getComputedStyle(pane).overflowY === "visible" || pane.scrollHeight <= pane.clientHeight + 1; }

  function drawPanels() {
    var here = path[at], node = job.nodes[here], lane = job.lanes[node.l], list = moments(), k = list.indexOf(here);
    var ways = kids[here] || [], action = actionOf(node);

    clear(ui.part); ui.part.appendChild(part(node.a));
    ui.kind.textContent = action[0];
    ui.kind.classList.toggle("is-signal", node.a === "person");
    ui.count.textContent = "Moment " + (k + 1) + " of " + list.length;
    var jobName = job.job + ": " + job.name;
    if (!told["open:" + job.fid]) { told["open:" + job.fid] = 1; told.order += 1; tell("explorer_job_opened", { job: job.fid, job_name: jobName, order: told.order }); }
    if (k === list.length - 1 && !told["end:" + job.fid]) { told["end:" + job.fid] = 1; tell("explorer_job_finished", { job: job.fid, job_name: jobName, moments: list.length }); }
    ui.name.textContent = node.n;
    clear(ui.stepText);
    ui.stepText.appendChild(make("b", null, "Step " + (node.l + 1) + " of " + job.lanes.length + ": " + lane.t + ". "));
    ui.stepText.appendChild(document.createTextNode(lane.w));

    clear(ui.facts);
    var fact = function (lead, text) {
      var line = make("p");
      line.appendChild(make("b", null, lead + " "));
      line.appendChild(document.createTextNode(text));
      ui.facts.appendChild(line);
      return line;
    };
    if (node.sub) fact("Uses the shared step:", closed(node.sub));
    if (node.ask) fact("In your records:", "the " + node.ask[0].replace(/_/g, " ") + " table" + (TABLE_WORDS[node.ask[1]] ? " (" + TABLE_WORDS[node.ask[1]] + ")." : "."));
    if (ways.length > 1) {
      fact(ways.length + " ways on from here:", "");
      var buttons = make("div", "xp-ways");
      ways.forEach(function (number) {
        var button = make("button", path[at + 1] === number ? "is-taken" : null);
        button.type = "button";
        button.setAttribute("data-i", number);
        if (path[at + 1] === number) button.setAttribute("aria-pressed", "true");
        var lead = wayName(here, number);
        if (lead) button.appendChild(make("span", null, lead));
        button.appendChild(document.createTextNode(job.nodes[number].n));
        buttons.appendChild(button);
      });
      ui.facts.appendChild(buttons);
    }
    fact("Workflow:", (lane.c ? lane.c + ", " : "") + closed(lane.f));
    if (node.sends) {                      // information leaves the workflow here: say what, and to whom
      var sentNow = recordBefore(at).filter(function (field) { return node.sends[1].indexOf(field) >= 0; }).map(plainName);
      fact(/\?$/.test(node.sends[0]) ? "Can send:" : "Sends:", (sentNow.length ? firstThree(sentNow) + ", to " : "to ") + SEND_WORDS[node.sends[0].replace("?", "")] + ".").className = "xp-sends";
    }
    ui.next.title = "";
    if (k < list.length - 1) {             // say ahead of time what the next step will use
      var nextNode = job.nodes[list[k + 1]], nextUses = usesAt(path.indexOf(list[k + 1])).map(plainName);
      fact(nextUses.length ? "Next step uses:" : "Next step:", nextUses.length ? firstThree(nextUses) : shortSay(nextNode)).className = "xp-nextuses";
      ui.next.title = "Next: " + nextNode.n + ". " + (nextUses.length ? "It uses: " + firstThree(nextUses) : "It " + shortSay(nextNode));
    }
    if (k === list.length - 1) {
      var then = nextJourney(), line = fact("Then see:", ""), link = make("a", "xp-then", then.sid === job.sid ? then.name : then.job + ": " + then.name);
      link.href = hashFor(then.fid, 1);
      line.appendChild(link);
    }

    /* This step uses and Goes out fold their extra rows, so a panel never needs its own scroll bar. */
    var before = recordBefore(at), had = {}, adds = node.adds || [];
    before.forEach(function (field) { had[field] = 1; });
    var rest = before.filter(function (field) { return adds.indexOf(field) < 0; });
    /* "This step uses": the fields this step reads, each with where it came from. Everything else the record
       holds is one line ("carried along"), so the 30th step does not list the 29 before it. */
    var uses = usesAt(at);
    var drawIn = function (cap) {
      clear(ui.inn);
      if (!k) { ui.inn.appendChild(plainRow(make("span", null, "Nothing yet. This is where the work arrives."))); return; }
      if (allIn) { before.forEach(function (field) { ui.inn.appendChild(fieldRow(field, uses.indexOf(field) >= 0 ? "used" : null)); }); return; }
      var shown = uses.slice(0, cap), hidden = uses.length - shown.length, carried = before.length - uses.length, parts = [];
      if (!uses.length) ui.inn.appendChild(plainRow(make("span", null, sayOf(node))));
      shown.forEach(function (field) {
        var row = fieldRow(field, null), from = originOf(field, at);
        if (from) row.appendChild(make("small", "xp-from", from));
        row.classList.add("is-wide");
        ui.inn.appendChild(row);
      });
      if (hidden) parts.push(shown.length ? hidden + " more it uses" : "It uses " + hidden);
      if (carried) parts.push(carried + " carried along");
      if (parts.length) ui.inn.appendChild(foldButton((shown.length || !uses.length ? "and " : "") + parts.join(", "), function () { allIn = true; drawPanels(); $("xp-in-title").focus({ preventScroll: true }); }));
    };
    for (var cap = allIn ? 999 : stacked.matches ? 6 : 4; cap >= 0; cap -= 1) { drawIn(cap); if (allIn || fits(ui.inn.parentNode)) break; }
    var drawOut = function (cap) {
      clear(ui.out);
      if (!adds.length) {
        ui.out.appendChild(plainRow(make("span", null, ways.length > 1 && path[at + 1] != null ? "The record is the same. This moment only chooses the way: " + closed(job.nodes[path[at + 1]].n)
          : node.ask ? "The record is the same. This moment only asks your records." : "The record is the same. This moment checks or passes the work on.")));
      }
      adds.slice(0, cap).forEach(function (field) { ui.out.appendChild(fieldRow(field, had[field] ? "changed" : "new")); });
      var hidden = adds.length - Math.min(cap, adds.length), parts = [];
      if (hidden) parts.push(hidden + " more new");
      if (rest.length && !allOut) parts.push(rest.length + " from before, unchanged");
      if (allOut) rest.forEach(function (field) { ui.out.appendChild(fieldRow(field, null)); });
      else if (parts.length) ui.out.appendChild(foldButton("and " + parts.join(", "), function () { allOut = true; drawPanels(); $("xp-out-title").focus({ preventScroll: true }); }));
    };
    for (var capOut = 99; capOut >= 1; capOut = Math.min(capOut, adds.length) - 1) { drawOut(allOut ? 99 : capOut); if (allOut || fits(ui.out.parentNode)) break; }

    /* The middle panel gives up its step text, then its picture, before it would ever need to scroll. */
    ui.mid.classList.remove("is-tight", "is-tighter", "is-tightest");
    ["is-tight", "is-tighter", "is-tightest"].some(function (name) { if (fits(ui.mid)) return true; ui.mid.classList.add(name); return false; });

    /* Back switches itself off at the first moment. If the focus was on it, Next takes the focus. */
    var backHadFocus = document.activeElement === ui.back;
    ui.back.disabled = k <= 0;
    if (backHadFocus && ui.back.disabled) ui.next.focus({ preventScroll: true });
    ui.nextLabel.textContent = k < list.length - 1 ? "Next: " + job.nodes[list[k + 1]].n : "Start again";
  }

  /* ---------- one pass over everything ---------- */
  function render() {
    var newJourney = drawnFid !== job.fid, here = path[at], node = job.nodes[here], list = moments(), onPath = {};
    ui.status.hidden = true;
    ui.show.hidden = false; ui.stage.hidden = false; ui.now.hidden = false;
    if (newJourney) { drawHead(); drawStage(); }
    if (here === list[list.length - 1] && !seen[job.fid]) { seen[job.fid] = true; saveSeen(); }
    markTree(newJourney);
    drawnFid = job.fid;

    path.forEach(function (number, k) { onPath[number] = k; });
    var ways = kids[here] || [];
    els.nodes.forEach(function (element, number) {
      element.classList.toggle("is-now", number === here);
      element.classList.toggle("is-ahead", number in onPath && onPath[number] > at);
      element.classList.toggle("is-off", !(number in onPath));
      element.classList.toggle("is-near", number === path[at - 1] || ways.indexOf(number) > -1);
      if (number === here) element.firstChild.setAttribute("aria-current", "true"); else element.firstChild.removeAttribute("aria-current");
    });
    job.edges.forEach(function (wire, k) {
      var a = onPath[wire[0]], b = onPath[wire[1]], taken = a != null && b != null && b === a + 1;
      els.wires[k].classList.toggle("is-done", taken && b <= at);
      els.wires[k].classList.toggle("is-live", taken && b === at);
    });
    els.lanes.forEach(function (band, number) {
      band.classList.toggle("is-now", number === node.l);
      els.heads[number].classList.toggle("is-now", number === node.l);
    });
    els.steps.forEach(function (step, number) {
      var mine = list.filter(function (p) { return job.nodes[p].l === number; });
      step.button.className = "xp-step" + (!mine.length ? " is-off" : number < node.l ? " is-done" : number === node.l ? " is-now" : "");
      if (number === node.l) step.button.setAttribute("aria-current", "step"); else step.button.removeAttribute("aria-current");
      step.button.setAttribute("aria-label", "Step " + (number + 1) + ": " + job.lanes[number].t + (mine.length ? "" : " (not on this way)"));
      clear(step.dots);
      mine.forEach(function (p) { step.dots.appendChild(make("i", onPath[p] < at ? "is-done" : p === here ? "is-now" : null)); });
    });
    els.ring.style.left = node.x + "px"; els.ring.style.top = node.y + "px";
    els.ring.style.animation = "none"; void els.ring.offsetWidth; els.ring.style.animation = "";

    drawPanels();
    camera();
    dock();
  }

  /* ---------- the drawer (when the tree is not at the side) ---------- */
  var sideTimer = 0;
  function setSide(wantOpen) {
    var drawer = !treeAtSide.matches;
    var showIt = drawer && wantOpen;
    window.clearTimeout(sideTimer);
    if (!drawer) {
      ui.side.hidden = false;
      ui.side.classList.remove("is-open");
    } else if (showIt) {
      ui.side.hidden = false;
      void ui.side.offsetWidth;
      ui.side.classList.add("is-open");
    } else if (ui.side.classList.contains("is-open")) {
      ui.side.classList.remove("is-open");
      var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      sideTimer = window.setTimeout(function () { ui.side.hidden = true; }, calm ? 0 : 440);
    } else {
      ui.side.hidden = true;
    }
    ui.backdrop.hidden = !showIt;
    ui.menu.setAttribute("aria-expanded", String(showIt));
    ui.main.inert = showIt;
    document.documentElement.style.overflow = showIt ? "hidden" : "";
    if (showIt) ui.sideClose.focus();
  }
  function sideIsOpen() { return ui.side.classList.contains("is-open"); }

  /* On small screens Back and Next stay at the bottom while the tool is on the screen. */
  function dock() {
    var box = root.getBoundingClientRect();
    var on = stacked.matches && box.top < window.innerHeight - 200 && box.bottom > window.innerHeight + 8;
    ui.nav.classList.toggle("is-docked", on);
  }

  /* ---------- search ---------- */
  function buildIndex() {
    var jobList = [], stepList = [], had = {};
    order.forEach(function (sid) {
      var first = bySid[sid][0];
      jobList.push({ title: first.job, sub: first.g, line: first.does, href: "#/" + sid });
    });
    data.jobs.forEach(function (journey) {
      var list = journey.path.filter(function (number) { return journey.nodes[number].a !== "pass"; });
      journey.lanes.forEach(function (lane, number) {
        var key = journey.sid + "|" + lane.f + "|" + lane.t, first = -1;
        if (had[key]) return;
        list.some(function (p, k) { if (journey.nodes[p].l === number) { first = k; return true; } return false; });
        if (first < 0) return;
        had[key] = 1;
        stepList.push({ title: lane.t, sub: journey.job + ", " + lane.f, line: lane.w, href: hashFor(journey.fid, first + 1), n: number + 1 });
      });
    });
    [jobList, stepList].forEach(function (list) {
      list.forEach(function (entry) { entry.hay = (entry.title + " " + entry.sub + " " + entry.line).toLowerCase(); entry.head = entry.title.toLowerCase(); });
    });
    index = { jobs: jobList, steps: stepList };
  }
  function marked(text, words) {
    var node = document.createDocumentFragment();
    if (!words.length) { node.appendChild(document.createTextNode(text)); return node; }
    var pattern = new RegExp("(" + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|") + ")", "ig");
    text.split(pattern).forEach(function (piece, i) {
      if (!piece) return;
      if (i % 2) node.appendChild(make("mark", null, piece));
      else node.appendChild(document.createTextNode(piece));
    });
    return node;
  }
  function find(list, words, limit) {
    var found = list.filter(function (entry) { return words.every(function (w) { return entry.hay.indexOf(w) > -1; }); });
    found.sort(function (a, b) {
      var inA = words.some(function (w) { return a.head.indexOf(w) > -1; }) ? 0 : 1;
      var inB = words.some(function (w) { return b.head.indexOf(w) > -1; }) ? 0 : 1;
      return inA - inB;
    });
    return { all: found.length, top: found.slice(0, limit) };
  }
  function drawResults() {
    if (!index) buildIndex();
    var words = ui.q.value.toLowerCase().split(/\s+/).filter(Boolean);
    clear(ui.results);
    hits = [];
    activeHit = -1;
    var jobHits = words.length ? find(index.jobs, words, 8) : { all: index.jobs.length, top: index.jobs };
    var stepHits = words.length ? find(index.steps, words, 20) : { all: index.steps.length, top: [] };
    var add = function (label, group, isStep) {
      if (!group.top.length) return;
      var head = make("h4");
      head.appendChild(make("span", null, label));
      head.appendChild(make("span", null, group.top.length < group.all ? "top " + group.top.length + " of " + group.all : String(group.all)));
      ui.results.appendChild(head);
      group.top.forEach(function (entry) {
        var link = make("a", "xp-hit");
        link.href = entry.href;
        link.id = "xp-hit-" + hits.length;
        link.setAttribute("role", "option");
        link.setAttribute("aria-selected", "false");
        link.tabIndex = -1;
        var badge = make("span", "xp-hit__n", isStep ? String(entry.n) : null);
        if (!isStep) badge.appendChild(icon("file-text"));
        link.appendChild(badge);
        var text = make("span");
        var title = make("b");
        title.appendChild(marked(entry.title, words));
        title.appendChild(make("small", null, entry.sub));
        text.appendChild(title);
        var line = make("span", "xp-hit__line");
        line.appendChild(marked(entry.line, words));
        text.appendChild(line);
        link.appendChild(text);
        link.appendChild(make("em", null, isStep ? "Step" : "Job"));
        ui.results.appendChild(link);
        hits.push(link);
      });
    };
    add("Jobs", jobHits, false);
    add("Steps", stepHits, true);
    if (!hits.length) ui.results.appendChild(make("p", null, "Nothing matches. Try a plainer word, such as invoice, reply or booking."));
    ui.resultCount.textContent = words.length ? (jobHits.all + stepHits.all) + " results" : index.jobs.length + " jobs, " + index.steps.length + " steps";
    setActive(hits.length ? 0 : -1);
  }
  function setActive(number) {
    hits.forEach(function (link, i) {
      link.classList.toggle("is-active", i === number);
      link.setAttribute("aria-selected", String(i === number));
    });
    activeHit = number;
    if (number > -1) {
      ui.q.setAttribute("aria-activedescendant", hits[number].id);
      hits[number].scrollIntoView({ block: "nearest" });
    } else {
      ui.q.removeAttribute("aria-activedescendant");
    }
  }
  function openSearch() {
    if (ui.search.open) return;
    if (sideIsOpen()) setSide(false);
    ui.q.value = "";
    drawResults();
    if (ui.search.showModal) ui.search.showModal();
    else ui.search.setAttribute("open", "");
    ui.q.focus();
  }
  function closeSearch() {
    if (ui.search.close) ui.search.close();
    else ui.search.removeAttribute("open");
  }

  /* ---------- wiring ---------- */
  function follow(link) {
    var target = parse(link.getAttribute("href"));
    if (!target) return false;
    var sameJourney = target.fid === job.fid;
    var fromTree = ui.tree.contains(link);
    open(target, sameJourney ? "replace" : "push");
    if (fromTree && sideIsOpen()) setSide(false);
    /* A link that led to another workflow may be gone after the redraw. In the tree at the side the focus
       goes to the workflow that is now open. Anywhere else it goes to the heading. */
    if (fromTree && treeAtSide.matches) {
      var now = ui.tree.querySelector('a[data-flow="' + job.fid + '"]');
      if (now && !root.contains(link)) now.focus({ preventScroll: true });
    } else if (!sameJourney) {
      ui.title.focus({ preventScroll: treeAtSide.matches && !stacked.matches });
    }
    return true;
  }
  function pressed(event, selector, attribute) {
    var element = event.target.closest ? event.target.closest(selector) : null;
    return element && root.contains(element) ? parseInt(element.getAttribute(attribute), 10) : null;
  }
  function listen() {
    root.addEventListener("click", function (event) {
      var number = pressed(event, ".xp-node", "data-i");
      if (number != null) { goNode(number); return; }
      number = pressed(event, ".xp-peek", "data-i");
      if (number == null) number = pressed(event, ".xp-ways button", "data-i");
      /* The chip or the way button is redrawn by the move, so the focus goes to the name of the new moment. */
      if (number != null) { goNode(number); ui.name.focus({ preventScroll: true }); return; }
      var lane = pressed(event, ".xp-step", "data-l");
      if (lane != null) {
        var mine = moments().filter(function (p) { return job.nodes[p].l === lane; });
        if (mine.length) { show(path.indexOf(mine[0])); return; }
        var first = -1;
        job.nodes.forEach(function (node, i) { if (node.l === lane && node.a !== "pass" && (first < 0 || node.x < job.nodes[first].x)) first = i; });
        if (first > -1) goNode(first);
        return;
      }
      var link = event.target.closest ? event.target.closest('a[href^="#/"]') : null;
      if (link && root.contains(link) && follow(link)) event.preventDefault();
    });
    ui.back.addEventListener("click", function () { stepBy(-1); });
    ui.next.addEventListener("click", function () { stepBy(1); });
    ui.progToggle.addEventListener("click", function () {
      var wasHidden = ui.progBody.hidden;
      ui.progBody.hidden = !wasHidden;
      ui.progToggle.setAttribute("aria-expanded", String(wasHidden));
    });
    ui.menu.addEventListener("click", function () { setSide(true); });
    ui.sideClose.addEventListener("click", function () { setSide(false); ui.menu.focus(); });
    ui.backdrop.addEventListener("click", function () { setSide(false); });
    document.querySelectorAll("[data-search-open]").forEach(function (button) { button.addEventListener("click", openSearch); });
    ui.searchClose.addEventListener("click", closeSearch);
    ui.search.addEventListener("click", function (event) {
      if (event.target === ui.search) { closeSearch(); return; }
      var link = event.target.closest ? event.target.closest("a.xp-hit") : null;
      if (!link) return;
      event.preventDefault();
      closeSearch();
      var target = parse(link.getAttribute("href"));
      if (target) { open(target, "push"); ui.title.focus({ preventScroll: !stacked.matches }); }
    });
    ui.q.addEventListener("input", drawResults);
    ui.q.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        if (!hits.length) return;
        setActive((activeHit + (event.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length);
      } else if (event.key === "Enter" && activeHit > -1) {
        event.preventDefault();
        hits[activeHit].click();
      }
    });
    document.addEventListener("keydown", function (event) {
      if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === "k") { event.preventDefault(); openSearch(); return; }
      if (ui.search.open || event.altKey || event.ctrlKey || event.metaKey) return;
      var tag = event.target && event.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (event.key === "Escape" && sideIsOpen()) { setSide(false); ui.menu.focus(); return; }
      if (sideIsOpen() || event.shiftKey) return;
      if (event.key === "ArrowRight") { event.preventDefault(); stepBy(1); }
      else if (event.key === "ArrowLeft") { event.preventDefault(); stepBy(-1); }
    });
    var fromAddress = function () { open(startTarget(), null); };
    window.addEventListener("popstate", fromAddress);
    window.addEventListener("hashchange", fromAddress);
    window.addEventListener("scroll", dock, { passive: true });
    /* The steps line and the stage never scroll by themselves, even when the focus moves inside them. */
    ui.stage.addEventListener("scroll", function () { ui.stage.scrollLeft = 0; ui.stage.scrollTop = 0; });
    ui.rail.addEventListener("scroll", function () { ui.rail.scrollLeft = 0; });
    ui.track.addEventListener("focusin", function (event) {
      var lane = pressed(event, ".xp-step", "data-l");
      if (lane != null) centreRail(lane);
    });
    ui.track.addEventListener("focusout", function () { centreRail(job.nodes[path[at]].l); });
    /* When the room changes, the folds and the camera are worked out again. */
    var waiting = 0;
    var again = function () {
      window.cancelAnimationFrame(waiting);
      waiting = window.requestAnimationFrame(function () { drawPanels(); camera(); dock(); });
    };
    [treeAtSide, stacked].forEach(function (query) {
      var relayout = function () { setSide(false); again(); };
      if (query.addEventListener) query.addEventListener("change", relayout);
      else if (query.addListener) query.addListener(relayout);
    });
    if (window.ResizeObserver) {
      var watch = new ResizeObserver(again);
      watch.observe(ui.stage);
      watch.observe(ui.now);
    } else {
      window.addEventListener("resize", again);
    }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
  }

  function start(json) {
    data = json;
    data.jobs.forEach(function (journey) {
      jobs[journey.fid] = journey;
      if (!bySid[journey.sid]) { bySid[journey.sid] = []; order.push(journey.sid); }
      bySid[journey.sid].push(journey);
    });
    loadSeen();
    if (ui.kbdHint && /Mac|iPhone|iPad/.test(window.navigator.platform || "")) ui.kbdHint.textContent = "Cmd K";
    drawTree();
    setSide(false);
    listen();
    open(startTarget(), null);
  }
  function fail(error) {
    if (window.console && error) window.console.error(error);
    ui.title.textContent = "The jobs did not load";
    ui.status.hidden = false;
    ui.status.className = "xp-status xp-status--error";
    ui.status.textContent = "The list of jobs could not be loaded. Reload the page to try again.";
  }

  fetch(root.getAttribute("data-src"), { credentials: "same-origin" })
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(start)
    .catch(fail);
})();
