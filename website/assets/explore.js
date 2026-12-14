/*
  AutoFlow website. The job explorer on /how-it-works/.
  Vanilla JS, loaded with `defer`. It reads one data file, /assets/data/story.json,
  which docs/website/build_story.py makes from the workflow build. No sentence on the page
  is typed here: change the build, run the script, and the page follows.

  The address keeps the place: #/sal1/main-01/3 is the job SAL-1, its first workflow, step 3.
  Keys: left and right arrows step, R replays, Space pauses, Ctrl K (or Cmd K) searches.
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
    stage: $("xp-stage"), tiles: $("xp-tiles"), replay: $("xp-replay"), pause: $("xp-pause"), pauseIc: $("xp-pause-ic"),
    view: $("xp-view"), world: $("xp-world"), legend: root.querySelector(".xp-legend"),
    stepper: $("xp-stepper"), count: $("xp-count"), steps: $("xp-steps"), stepsNow: $("xp-steps-now"),
    aside: $("xp-aside"), card: $("xp-card"), cardScroll: $("xp-step-body-el"), n: $("xp-n"), kind: $("xp-kind"), live: $("xp-live"),
    stepTitle: $("xp-step-title"), stepText: $("xp-step-text"),
    callout: $("xp-callout"), calloutTitle: $("xp-callout-title"), calloutText: $("xp-callout-text"),
    parts: $("xp-parts"), flow: $("xp-flow"),
    nav: $("xp-nav"), back: $("xp-back"), next: $("xp-next"), nextLabel: $("xp-next-label"),
    ways: root.querySelector(".xp-ways"), waysTitle: $("xp-ways-title"), waysList: $("xp-ways"),
    search: $("xp-search"), q: $("xp-q"), results: $("xp-results"), searchClose: $("xp-search-close"), resultCount: $("xp-result-count"),
    kbdHint: $("xp-kbd-hint")
  };

  /* The stage is drawn on a grid: a station is SW by SH, GX apart, and a row sits PITCH below the last. */
  var SW = 168, SH = 68, GX = 48, PITCH = 132;
  var perRow = 3;            // stations on one row of the stage: 3, or 2 on a small screen
  var START_WORDS = { form: "a form", clock: "a schedule", message: "a message or a link", mailbox: "a mailbox", error: "a failure in another job" };
  var START_SHORT = { form: "Form", clock: "Schedule", message: "Message", mailbox: "Mailbox", error: "Failure" };
  var SEEN_KEY = "af-explored";
  var SVG = "http://www.w3.org/2000/svg";
  var treeAtSide = window.matchMedia("(min-width: 75.0625rem)");
  var stacked = window.matchMedia("(max-width: 60rem)");
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");

  var data = null;
  var state = null;          // { sys, flow, step } with step counted from 0
  var core = null;           // the id of the system that holds the shared steps
  var approveId = null;      // the shared step where a person approves
  var usedBy = {};           // shared step id -> the jobs that use it
  var journeys = {};
  var seen = {};             // workflow id -> true once its last step was opened
  var drawn = { flow: null, unit: null, step: -1 };
  var stage = { stations: [], wires: [], lanes: [], dot: null };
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
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function icon(name) {
    var node = make("span", "ic");
    node.setAttribute("aria-hidden", "true");
    node.style.setProperty("--ic", "url(/assets/icons/ui-" + name + ".svg)");
    return node;
  }
  function restart(node, className) {
    node.classList.remove(className);
    void node.offsetWidth;
    node.classList.add(className);
  }
  function shortId(fid) { return fid.slice(data.flows[fid].sys.length + 1); }
  function hashFor(fid, stepNumber) {
    return "#/" + data.flows[fid].sys + "/" + shortId(fid) + (stepNumber ? "/" + stepNumber : "");
  }
  function plainText(text) { return String(text).replace(/\[\[[^|\]]+\|([^\]]+)\]\]/g, "$1"); }
  function firstSentence(text) {
    var plain = plainText(text);
    var cut = plain.search(/[.!?](\s|$)/);
    return cut > -1 ? plain.slice(0, cut + 1) : plain;
  }
  /* A sentence from the data may name another workflow as [[id|name]]. Draw it as a link. */
  function fill(node, text) {
    clear(node);
    var pattern = /\[\[([^|\]]+)\|([^\]]+)\]\]/g;
    var last = 0;
    var match;
    while ((match = pattern.exec(text))) {
      if (match.index > last) node.appendChild(document.createTextNode(text.slice(last, match.index)));
      if (data.flows[match[1]]) {
        var link = make("a", null, match[2]);
        link.href = hashFor(match[1]);
        node.appendChild(link);
      } else {
        node.appendChild(document.createTextNode(match[2]));
      }
      last = pattern.lastIndex;
    }
    if (last < text.length) node.appendChild(document.createTextNode(text.slice(last)));
  }
  function groupOf(sid) {
    return data.groups.filter(function (g) { return g.id === data.systems[sid].group; })[0];
  }
  function flowsOf(sid) { return data.systems[sid].mains.concat(data.systems[sid].helpers); }
  function firstFlow(sid) { return data.systems[sid].mains[0] || data.systems[sid].helpers[0]; }
  /* A unit is what the tree lists: a job, or one shared step. */
  function unitKey(st) { return st.sys === core ? st.flow : st.sys; }
  function unitName(st) { return st.sys === core ? data.flows[st.flow].name : data.systems[st.sys].name; }
  function jobSeen(sid) { return data.systems[sid].mains.some(function (fid) { return seen[fid]; }); }

  /* ---------- the walk through one workflow ---------- */
  function segmentLabel(fid, segments, at) {
    var flow = data.flows[fid];
    var owner = segments[at][0];
    var before = segments.slice(0, at).some(function (s) { return s[0] === owner; });
    if (owner === fid && flow.kind === "main") return at === 0 ? "How it starts" : "To finish";
    return data.flows[owner].name + (before ? ", continued" : "");
  }
  function journey(fid) {
    if (journeys[fid]) return journeys[fid];
    var flow = data.flows[fid];
    var steps = [];
    var row = -1;
    var col = 0;
    flow.path.forEach(function (segment, at) {
      segment[1].forEach(function (stepIndex, k) {
        if (k === 0 || col >= perRow) { row += 1; col = 0; }
        var step = data.flows[segment[0]].steps[stepIndex];
        steps.push({
          flow: segment[0], seg: at, step: step, laneStart: k === 0, label: k === 0 ? segmentLabel(fid, flow.path, at) : "",
          x: col * (SW + GX), y: row * PITCH, row: row,
          approve: segment[0] === approveId || (step.u || []).indexOf(approveId) > -1
        });
        col += 1;
      });
    });
    journeys[fid] = steps;
    return steps;
  }
  function wirePath(a, b) {
    if (!a) return "M" + (b.x - 40) + " " + (b.y + SH / 2) + "H" + (b.x - 4);
    if (a.y === b.y) return "M" + (a.x + SW) + " " + (a.y + SH / 2) + "H" + (b.x - 4);
    return "M" + (a.x + SW / 2) + " " + (a.y + SH) + "V" + (a.y + SH + 20) + "H" + (b.x - 28) + "V" + (b.y + SH / 2) + "H" + (b.x - 4);
  }

  /* ---------- the address ---------- */
  function parse(hash) {
    var bits = String(hash || "").replace(/^#\/?/, "").split("/").filter(Boolean);
    var sid = bits[0];
    if (!sid || !data.systems[sid]) return null;
    var fid = bits[1] ? sid + "-" + bits[1] : firstFlow(sid);
    if (!data.flows[fid]) fid = firstFlow(sid);
    var total = journey(fid).length;
    var n = parseInt(bits[2], 10);
    if (!(n >= 1)) n = 1;
    if (n > total) n = total;
    return { sys: sid, flow: fid, step: n - 1 };
  }
  function startState() {
    return parse(window.location.hash) || parse("#/sal1") || parse("#/" + data.groups[0].systems[0]);
  }
  function go(next, replace) {
    var address = hashFor(next.flow, next.step + 1);
    try {
      if (replace) window.history.replaceState(null, "", address);
      else window.history.pushState(null, "", address);
    } catch (e) { /* an embedded preview may not allow it: the page still works, the address just stays */ }
    state = next;
    render();
  }
  function nextUnit() {
    var list = state.sys === core ? flowsOf(core) : data.systems[state.sys].mains;
    var at = list.indexOf(state.flow);
    if (at > -1 && at < list.length - 1) return { sys: state.sys, flow: list[at + 1], step: 0 };
    var order = [];
    data.groups.forEach(function (g) { order = order.concat(g.systems); });
    var sid = order[(order.indexOf(state.sys) + 1) % order.length];
    return { sys: sid, flow: firstFlow(sid), step: 0 };
  }
  function step(delta) {
    var total = journey(state.flow).length;
    var target = state.step + delta;
    if (target < 0) return;
    if (target >= total) { go(nextUnit(), false); return; }
    go({ sys: state.sys, flow: state.flow, step: target }, true);
  }

  /* ---------- what has been stepped through (kept in this browser only) ---------- */
  function loadSeen() {
    try {
      JSON.parse(window.localStorage.getItem(SEEN_KEY) || "[]").forEach(function (fid) { if (data.flows[fid]) seen[fid] = true; });
    } catch (e) { /* private mode: the ticks last for this visit only */ }
  }
  function saveSeen() {
    try { window.localStorage.setItem(SEEN_KEY, JSON.stringify(Object.keys(seen))); } catch (e) { /* same */ }
  }

  /* ---------- left: the tree ---------- */
  function drawTree() {
    clear(ui.tree);
    data.groups.forEach(function (group, at) {
      var shared = group.id === "core";
      var keys = shared ? flowsOf(group.systems[0]) : group.systems;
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
      head.appendChild(make("span", null, (at < 9 ? "0" : "") + (at + 1) + ". " + (shared ? "Shared steps" : group.name)));
      head.appendChild(make("span", "xp-folder__n"));
      var list = make("ul", "xp-folder__list");
      list.id = "xp-folder-" + group.id;
      list.hidden = true;
      keys.forEach(function (key) {
        var item = make("li");
        var link = make("a");
        link.href = shared ? hashFor(key) : "#/" + key;
        link.setAttribute("data-key", key);
        link.appendChild(make("span", null, shared ? data.flows[key].name : data.systems[key].name));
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
      var open = box.getAttribute("data-group") === groupId;
      box.querySelector(".xp-folder__head").setAttribute("aria-expanded", String(open));
      box.querySelector(".xp-folder__list").hidden = !open;
    });
  }
  function markTree() {
    var key = unitKey(state);
    ui.tree.querySelectorAll("a[data-key]").forEach(function (link) {
      var k = link.getAttribute("data-key");
      if (k === key) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
      link.classList.toggle("is-seen", data.systems[k] ? jobSeen(k) : !!seen[k]);
    });
    if (drawn.unit !== key) openFolder(data.systems[state.sys].group);
    var jobs = 0;
    var done = 0;
    clear(ui.progRows);
    data.groups.forEach(function (group) {
      var shared = group.id === "core";
      var label = ui.tree.querySelector('.xp-folder[data-group="' + group.id + '"] .xp-folder__n');
      if (shared) { label.textContent = String(flowsOf(group.systems[0]).length); return; }
      var got = group.systems.filter(jobSeen).length;
      jobs += group.systems.length;
      done += got;
      label.textContent = got + "/" + group.systems.length;
      var row = make("li");
      row.appendChild(make("span", null, group.name));
      row.appendChild(make("span", null, got + "/" + group.systems.length));
      ui.progRows.appendChild(row);
    });
    ui.total.textContent = jobs + " jobs";
    ui.progCount.textContent = done + " / " + jobs;
    ui.barFill.style.setProperty("--done", String(jobs ? done / jobs : 0));
  }

  /* ---------- middle: the heading ---------- */
  function chip(text, signal, iconName) {
    var node = make("li", signal ? "is-signal" : null);
    if (iconName) node.appendChild(icon(iconName));
    node.appendChild(document.createTextNode(text));
    return node;
  }
  function drawHead(walk) {
    var flow = data.flows[state.flow];
    var name = unitName(state);
    ui.title.textContent = name;
    document.title = name + ": how it runs, step by step | AutoFlow";
    fill(ui.does, flow.does);
    clear(ui.meta);
    if (state.sys === core) {
      ui.meta.appendChild(chip("Shared step"));
      var users = usedBy[state.flow] || [];
      if (users.length) ui.meta.appendChild(chip("Used by " + users.length + (users.length === 1 ? " job" : " jobs")));
    } else {
      var group = groupOf(state.sys);
      ui.meta.appendChild(chip(group.name + ", job " + (group.systems.indexOf(state.sys) + 1) + " of " + group.systems.length));
      if (flow.starts && flow.starts.length) {
        ui.meta.appendChild(chip("Starts from " + flow.starts.map(function (k) { return START_WORDS[k] || k; }).join(" or ")));
      }
    }
    ui.meta.appendChild(chip(walk.length + (walk.length === 1 ? " step" : " steps")));
    if (walk.some(function (s) { return s.approve; })) ui.meta.appendChild(chip("You approve", true, "shield-check"));
  }

  /* ---------- middle: the stage ---------- */
  function drawStage(walk) {
    clear(ui.world);
    stage = { stations: [], wires: [], lanes: [], dot: null };
    var wires = document.createElementNS(SVG, "svg");
    wires.setAttribute("class", "xp-wires");
    wires.setAttribute("width", "1");
    wires.setAttribute("height", "1");
    ui.world.appendChild(wires);
    walk.forEach(function (s, i) {
      var wire = document.createElementNS(SVG, "path");
      wire.setAttribute("class", "xp-wire is-ahead");
      wire.setAttribute("pathLength", "1");
      s.wire = wirePath(i ? walk[i - 1] : null, s);
      wire.setAttribute("d", s.wire);
      wires.appendChild(wire);
      stage.wires.push(wire);
      if (s.laneStart) {
        var lane = make("span", "xp-lane is-ahead", s.label);
        lane.style.left = s.x + "px";
        lane.style.top = (s.y - 22) + "px";
        lane.setAttribute("data-from", String(i));
        ui.world.appendChild(lane);
        stage.lanes.push(lane);
      }
      var station = make("button", "xp-st is-ahead");
      station.type = "button";
      station.tabIndex = -1;
      station.setAttribute("data-go", String(i));
      station.style.left = s.x + "px";
      station.style.top = s.y + "px";
      station.style.width = SW + "px";
      station.style.height = SH + "px";
      station.appendChild(make("span", "xp-st__n", String(i + 1)));
      station.appendChild(make("span", "xp-st__t", s.step.t));
      if (s.approve) {
        var ok = make("span", "xp-st__ok");
        ok.appendChild(icon("shield-check"));
        station.appendChild(ok);
      }
      ui.world.appendChild(station);
      stage.stations.push(station);
    });
    stage.dot = make("span", "xp-dot");
    ui.world.appendChild(stage.dot);
  }
  function markStage(walk, forward) {
    var at = state.step;
    stage.stations.forEach(function (station, i) {
      station.classList.toggle("is-done", i < at);
      station.classList.toggle("is-now", i === at);
      station.classList.toggle("is-ahead", i > at);
      station.classList.remove("is-new");
    });
    if (forward) restart(stage.stations[at], "is-new");
    stage.wires.forEach(function (wire, i) {
      wire.classList.toggle("is-ahead", i > at);
      wire.classList.toggle("is-live", i === at);
    });
    stage.lanes.forEach(function (lane) {
      lane.classList.toggle("is-ahead", parseInt(lane.getAttribute("data-from"), 10) > at);
    });
    stage.dot.style.offsetPath = 'path("' + walk[at].wire + '")';
    playAgain();
    fit(walk);
  }
  /* Move and scale the drawing so that the stations reached so far are in view.
     When a long job would make the text too small, the oldest rows leave at the top. */
  function measure(walk, firstRow, box) {
    var minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (var i = 0; i <= state.step; i += 1) {
      if (walk[i].row < firstRow) continue;
      minX = Math.min(minX, walk[i].x - 44);
      maxX = Math.max(maxX, walk[i].x + SW + 12);
      minY = Math.min(minY, walk[i].y - 28);
      maxY = Math.max(maxY, walk[i].y + SH + 10);
    }
    var side = 8;
    var top = 8;
    var roomW = Math.max(40, box.width - side * 2);
    var roomH = Math.max(40, box.height - top * 2);
    var scale = Math.min(1, roomW / (maxX - minX), roomH / (maxY - minY));
    return {
      scale: scale,
      x: side + (roomW - (maxX - minX) * scale) / 2 - minX * scale,
      y: top + (roomH - (maxY - minY) * scale) / 2 - minY * scale
    };
  }
  function fit(walk) {
    var box = ui.view.getBoundingClientRect();
    if (!box.width || !box.height) return;
    var nowRow = walk[state.step].row;
    var smallest = stacked.matches ? 0.6 : 0.74;
    var first = 0;
    var m = measure(walk, first, box);
    while (m.scale < smallest && first < nowRow) { first += 1; m = measure(walk, first, box); }
    walk.forEach(function (s, i) {
      stage.stations[i].classList.toggle("is-off", s.row < first);
      stage.wires[i].classList.toggle("is-off", s.row < first);
    });
    stage.lanes.forEach(function (lane) {
      lane.classList.toggle("is-off", walk[parseInt(lane.getAttribute("data-from"), 10)].row < first);
    });
    ui.world.style.transform = "translate(" + m.x.toFixed(1) + "px, " + m.y.toFixed(1) + "px) scale(" + m.scale.toFixed(3) + ")";
  }
  function playAgain() {
    if (!stage.dot) return;
    stage.dot.style.animation = "none";
    void stage.dot.offsetWidth;
    stage.dot.style.animation = "";
  }
  function setPaused(paused) {
    ui.stage.classList.toggle("is-paused", paused);
    ui.pause.setAttribute("aria-pressed", String(paused));
    ui.pause.lastElementChild.textContent = paused ? "Play" : "Pause";
    ui.pauseIc.style.setProperty("--ic", "url(/assets/icons/ui-" + (paused ? "play" : "pause") + ".svg)");
  }
  /* With motion switched off on the device there is nothing to replay or pause. */
  function syncMotion() {
    [ui.replay, ui.pause].forEach(function (button) {
      button.disabled = calm.matches;
      if (calm.matches) button.title = "Motion is switched off on this device";
      else button.removeAttribute("title");
    });
  }
  function drawTiles(walk, flash) {
    var flows = {}, sharedSteps = {}, approvals = 0, actions = 0;
    for (var i = 0; i <= state.step; i += 1) {
      var s = walk[i];
      flows[s.flow] = true;
      if (data.flows[s.flow].sys === core) sharedSteps[s.flow] = true;
      (s.step.u || []).forEach(function (fid) { if (data.flows[fid].sys === core) sharedSteps[fid] = true; });
      if (s.approve) approvals += 1;
      actions += s.step.p.length;
    }
    var values = [["Workflows", Object.keys(flows).length], ["Shared steps", Object.keys(sharedSteps).length], ["Approvals", approvals], ["Actions", actions]];
    values.forEach(function (pair, at) {
      var tile = ui.tiles.children[at];
      if (!tile) {
        tile = make("li", "xp-tile");
        tile.appendChild(make("span", null, pair[0]));
        tile.appendChild(make("b", null, ""));
        ui.tiles.appendChild(tile);
      }
      var value = String(pair[1]);
      var changed = tile.lastChild.textContent !== value;
      tile.lastChild.textContent = value;
      tile.classList.remove("is-new");
      if (flash && changed) restart(tile, "is-new");
    });
  }

  /* ---------- middle: the stepper ---------- */
  function drawStepper(walk) {
    clear(ui.steps);
    walk.forEach(function (s, i) {
      var item = make("li");
      var link = make("a");
      link.href = hashFor(state.flow, i + 1);
      link.setAttribute("data-step", String(i + 1));
      link.appendChild(make("span", "xp-steps__n", String(i + 1)));
      link.appendChild(make("span", "xp-steps__t", s.step.t));
      item.appendChild(link);
      ui.steps.appendChild(item);
    });
  }
  function markStepper(walk) {
    Array.prototype.forEach.call(ui.steps.children, function (item, i) {
      item.classList.toggle("is-done", i < state.step);
      item.classList.toggle("is-now", i === state.step);
      if (i === state.step) item.firstChild.setAttribute("aria-current", "step");
      else item.firstChild.removeAttribute("aria-current");
    });
    ui.count.textContent = "Step " + (state.step + 1) + " of " + walk.length;
    ui.stepsNow.textContent = (state.step + 1) + ". " + walk[state.step].step.t;
    sizeStepper(walk);
  }
  function sizeStepper(walk) {
    var each = ui.steps.clientWidth / walk.length;
    ui.steps.setAttribute("data-labels", each >= 88 ? "all" : "now");
  }

  /* ---------- right: the step you are on ---------- */
  function kindOf(walk, at) {
    var s = walk[at];
    if (s.approve) return ["You approve", true];
    if (at === 0 && data.flows[state.flow].starts && s.flow === state.flow) return ["Start", false];
    if (s.step.t === "Safety check") return ["Safety", false];
    if (data.flows[s.flow].sys === core && state.sys !== core) return ["Shared step", false];
    if (at === walk.length - 1) return ["Finish", false];
    return ["", false];
  }
  function drawCard(walk, moved) {
    var at = state.step;
    var s = walk[at];
    var owner = data.flows[s.flow];
    var kind = kindOf(walk, at);
    ui.n.textContent = "Step " + (at + 1) + " / " + walk.length;
    ui.kind.textContent = kind[0];
    ui.kind.classList.toggle("is-signal", kind[1]);
    ui.stepTitle.textContent = s.step.t;
    fill(ui.stepText, s.step.w);
    if (moved) { restart(ui.live, "is-new"); ui.cardScroll.scrollTop = 0; }

    var uses = (s.step.u || []).filter(function (fid) { return data.flows[fid]; });
    ui.callout.hidden = uses.length === 0;
    if (uses.length) {
      var first = data.flows[uses[0]];
      clear(ui.calloutTitle);
      ui.calloutTitle.appendChild(document.createTextNode(first.sys === core ? "Uses the shared step " : "Hands over to "));
      uses.forEach(function (fid, i) {
        if (i) ui.calloutTitle.appendChild(document.createTextNode(", "));
        var link = make("a", null, data.flows[fid].name);
        link.href = hashFor(fid);
        ui.calloutTitle.appendChild(link);
      });
      ui.calloutText.textContent = firstSentence(first.does);
    }
    clear(ui.parts);
    s.step.p.forEach(function (name) { ui.parts.appendChild(make("li", null, name)); });
    ui.flow.textContent = "Workflow: " + owner.code + ", " + owner.name + ".";

    var backHadFocus = document.activeElement === ui.back;
    ui.back.disabled = at === 0;
    if (backHadFocus && ui.back.disabled) ui.next.focus({ preventScroll: true });
    var after;
    if (at < walk.length - 1) {
      after = walk[at + 1].step.t;
    } else {
      var target = nextUnit();
      after = target.sys === state.sys && state.sys !== core ? data.flows[target.flow].name : unitName(target);
    }
    ui.nextLabel.textContent = "Next: " + after;
  }
  function drawWays() {
    clear(ui.waysList);
    var rows = [];
    if (state.sys === core) {
      ui.waysTitle.textContent = "Jobs that use this step";
      (usedBy[state.flow] || []).forEach(function (sid) {
        rows.push({ href: "#/" + sid, name: data.systems[sid].name, note: groupOf(sid).name, seen: jobSeen(sid), now: false });
      });
    } else {
      ui.waysTitle.textContent = "Ways this job runs";
      var list = data.systems[state.sys].mains.slice();
      if (list.indexOf(state.flow) === -1) list.push(state.flow);
      list.forEach(function (fid) {
        var flow = data.flows[fid];
        var note = flow.starts && flow.starts.length ? flow.starts.map(function (k) { return START_SHORT[k] || k; }).join(", ") : "Helper";
        rows.push({ href: hashFor(fid), name: flow.name, note: note, seen: !!seen[fid], now: fid === state.flow });
      });
    }
    ui.ways.hidden = rows.length === 0;
    rows.forEach(function (row) {
      var item = make("li");
      var link = make("a", row.seen ? "is-seen" : null);
      link.href = row.href;
      if (row.now) link.setAttribute("aria-current", "true");
      var box = make("span", "xp-ways__box");
      box.appendChild(icon("check"));
      link.appendChild(box);
      link.appendChild(make("span", null, row.name));
      link.appendChild(make("small", null, row.note));
      if (row.seen) link.appendChild(make("span", "visually-hidden", ", seen"));
      item.appendChild(link);
      ui.waysList.appendChild(item);
    });
  }

  /* ---------- one pass over everything ---------- */
  function render() {
    var walk = journey(state.flow);
    var newFlow = drawn.flow !== state.flow;
    var forward = !newFlow && state.step > drawn.step;
    var moved = newFlow || state.step !== drawn.step;
    ui.status.hidden = true;
    ui.stage.hidden = false;
    ui.stepper.hidden = false;
    ui.aside.hidden = false;
    if (state.step === walk.length - 1 && !seen[state.flow]) { seen[state.flow] = true; saveSeen(); }
    markTree();
    if (newFlow) { drawHead(walk); drawStage(walk); drawStepper(walk); }
    drawTiles(walk, !newFlow && moved);
    markStage(walk, forward || newFlow);
    markStepper(walk);
    drawCard(walk, moved);
    drawWays();
    drawn = { flow: state.flow, unit: unitKey(state), step: state.step };
    dock();
  }

  /* ---------- the drawer (when the tree is not at the side) ---------- */
  var sideTimer = 0;
  function setSide(open) {
    var drawer = !treeAtSide.matches;
    var show = drawer && open;
    window.clearTimeout(sideTimer);
    if (!drawer) {
      ui.side.hidden = false;
      ui.side.classList.remove("is-open");
    } else if (show) {
      ui.side.hidden = false;
      void ui.side.offsetWidth;
      ui.side.classList.add("is-open");
    } else if (ui.side.classList.contains("is-open")) {
      ui.side.classList.remove("is-open");
      sideTimer = window.setTimeout(function () { ui.side.hidden = true; }, calm.matches ? 0 : 440);
    } else {
      ui.side.hidden = true;
    }
    ui.backdrop.hidden = !show;
    ui.menu.setAttribute("aria-expanded", String(show));
    ui.main.inert = show;
    ui.aside.inert = show;
    document.documentElement.style.overflow = show ? "hidden" : "";
    if (show) ui.sideClose.focus();
  }
  function sideIsOpen() { return ui.side.classList.contains("is-open"); }

  /* On small screens Back and Next stay at the bottom while the tool is on the screen. */
  function dock() {
    var box = root.getBoundingClientRect();
    var on = stacked.matches && box.top < window.innerHeight - 200 && box.bottom > window.innerHeight + 8;
    if (on === ui.nav.classList.contains("is-docked")) return;
    ui.card.style.paddingBottom = on ? ui.nav.offsetHeight + "px" : "";
    ui.nav.classList.toggle("is-docked", on);
  }

  /* ---------- search ---------- */
  function buildIndex() {
    var jobs = [];
    var steps = [];
    data.groups.forEach(function (group) {
      group.systems.forEach(function (sid) {
        if (sid === core) return;
        var first = data.flows[firstFlow(sid)];
        jobs.push({ title: data.systems[sid].name, sub: group.name, line: plainText(first.does), href: "#/" + sid });
      });
    });
    Object.keys(data.flows).forEach(function (fid) {
      var flow = data.flows[fid];
      var where = flow.sys === core ? "Shared step" : data.systems[flow.sys].name;
      if (flow.sys === core) jobs.push({ title: flow.name, sub: "Shared step", line: plainText(flow.does), href: hashFor(fid) });
      var walk = journey(fid);
      walk.forEach(function (s, i) {
        if (s.flow !== fid) return;
        steps.push({ title: s.step.t, sub: where + (flow.sys === core ? "" : ", " + flow.name), line: plainText(s.step.w), href: hashFor(fid, i + 1), n: i + 1 });
      });
    });
    [jobs, steps].forEach(function (list) {
      list.forEach(function (entry) { entry.hay = (entry.title + " " + entry.sub + " " + entry.line).toLowerCase(); entry.head = entry.title.toLowerCase(); });
    });
    index = { jobs: jobs, steps: steps };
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
    var jobs = words.length ? find(index.jobs, words, 8) : { all: index.jobs.length, top: index.jobs.filter(function (j) { return j.sub !== "Shared step"; }) };
    var steps = words.length ? find(index.steps, words, 20) : { all: index.steps.length, top: [] };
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
        link.appendChild(make("em", null, isStep ? "Step" : entry.sub === "Shared step" ? "Shared step" : "Job"));
        ui.results.appendChild(link);
        hits.push(link);
      });
    };
    add("Jobs and shared steps", jobs, false);
    add("Steps", steps, true);
    if (!hits.length) ui.results.appendChild(make("p", null, "Nothing matches. Try a plainer word, such as invoice, reply or booking."));
    ui.resultCount.textContent = words.length ? (jobs.all + steps.all) + " results" : index.jobs.length + " entries, " + index.steps.length + " steps";
    setActive(hits.length ? 0 : -1);
  }
  function setActive(at) {
    hits.forEach(function (link, i) {
      link.classList.toggle("is-active", i === at);
      link.setAttribute("aria-selected", String(i === at));
    });
    activeHit = at;
    if (at > -1) {
      ui.q.setAttribute("aria-activedescendant", hits[at].id);
      hits[at].scrollIntoView({ block: "nearest" });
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
    var next = parse(link.getAttribute("href"));
    if (!next) return false;
    var sameFlow = next.flow === state.flow;
    var fromTree = ui.tree.contains(link);
    var fromWays = ui.waysList.contains(link);
    var keepFocus = ui.steps.contains(link) || fromWays || (fromTree && treeAtSide.matches);
    go(next, sameFlow);
    if (fromTree && sideIsOpen()) setSide(false);
    if (fromWays) {
      var now = ui.waysList.querySelector('[aria-current="true"]');
      if (now) now.focus({ preventScroll: true });
    }
    // A link that led to another workflow may be gone after the redraw: put the focus on the heading.
    if (!sameFlow && !keepFocus) ui.title.focus({ preventScroll: treeAtSide.matches && !stacked.matches });
    return true;
  }
  function listen() {
    root.addEventListener("click", function (event) {
      var station = event.target.closest ? event.target.closest("[data-go]") : null;
      if (station) { go({ sys: state.sys, flow: state.flow, step: parseInt(station.getAttribute("data-go"), 10) }, true); return; }
      var link = event.target.closest ? event.target.closest('a[href^="#/"]') : null;
      if (link && root.contains(link) && follow(link)) event.preventDefault();
    });
    ui.back.addEventListener("click", function () { step(-1); });
    ui.next.addEventListener("click", function () { step(1); });
    ui.replay.addEventListener("click", function () {
      setPaused(false);
      restart(stage.stations[state.step], "is-new");
      playAgain();
    });
    ui.pause.addEventListener("click", function () { setPaused(!ui.stage.classList.contains("is-paused")); });
    ui.progToggle.addEventListener("click", function () {
      var open = ui.progBody.hidden;
      ui.progBody.hidden = !open;
      ui.progToggle.setAttribute("aria-expanded", String(open));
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
      var next = parse(link.getAttribute("href"));
      if (next) { go(next, false); ui.title.focus({ preventScroll: !stacked.matches }); }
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
      if (event.key === "ArrowRight") { event.preventDefault(); step(1); }
      else if (event.key === "ArrowLeft") { event.preventDefault(); step(-1); }
      else if (calm.matches) return;
      else if (event.key === "r" || event.key === "R") { ui.replay.click(); }
      else if (event.key === " " && !stacked.matches && tag !== "BUTTON" && tag !== "A" && tag !== "SUMMARY") { event.preventDefault(); ui.pause.click(); }
    });
    window.addEventListener("popstate", function () { state = startState(); render(); });
    window.addEventListener("hashchange", function () { state = startState(); render(); });
    window.addEventListener("scroll", dock, { passive: true });
    var relayout = function () {
      var wanted = stacked.matches ? 2 : 3;
      if (wanted !== perRow) { perRow = wanted; journeys = {}; drawn.flow = null; render(); }
      setSide(false);
      fit(journey(state.flow));
      sizeStepper(journey(state.flow));
      dock();
    };
    if (calm.addEventListener) calm.addEventListener("change", syncMotion);
    [treeAtSide, stacked].forEach(function (query) {
      if (query.addEventListener) query.addEventListener("change", relayout);
      else if (query.addListener) query.addListener(relayout);
    });
    if (window.ResizeObserver) {
      new ResizeObserver(function () { fit(journey(state.flow)); sizeStepper(journey(state.flow)); }).observe(ui.view);
    } else {
      window.addEventListener("resize", relayout);
    }
  }

  function start(json) {
    data = json;
    core = data.groups.filter(function (g) { return g.id === "core"; })[0].systems[0];
    approveId = Object.keys(data.flows).filter(function (fid) { return data.flows[fid].code === "CORE SUB 55"; })[0] || null;
    Object.keys(data.flows).forEach(function (fid) {
      var flow = data.flows[fid];
      if (flow.sys === core) return;
      var note = function (target) {
        if (!data.flows[target] || data.flows[target].sys !== core) return;
        usedBy[target] = usedBy[target] || [];
        if (usedBy[target].indexOf(flow.sys) === -1) usedBy[target].push(flow.sys);
      };
      flow.steps.forEach(function (s) { (s.u || []).forEach(note); });
    });
    loadSeen();
    perRow = stacked.matches ? 2 : 3;
    if (ui.kbdHint && /Mac|iPhone|iPad/.test(window.navigator.platform || "")) ui.kbdHint.textContent = "Cmd K";
    ui.title.tabIndex = -1;
    drawTree();
    state = startState();
    setSide(false);
    syncMotion();
    listen();
    render();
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
