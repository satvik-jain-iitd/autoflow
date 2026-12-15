/*
  AutoFlow /experience/ — Interactive SVG Workflow Graph Explorer.
  Reads exclusively from window.AUTOFLOW_WORKFLOW_GRAPH (generated from 149 workflow JSONs + registry.json).
  Vanilla JS, strict CSP compliant, zero external requests, zero cookies/localStorage.
*/
(function () {
  "use strict";

  var DATA = window.AUTOFLOW_WORKFLOW_GRAPH;
  if (!DATA || !DATA.pillars || !DATA.systems || !DATA.workflows) return;

  var PILLARS = DATA.pillars;
  var SYSTEMS = DATA.systems;
  var CORE_KEYS = DATA.coreWorkflows || [];
  var WORKFLOWS = DATA.workflows;

  var SVG_NS = "http://www.w3.org/2000/svg";
  var NODE_W = 198;
  var NODE_H = 76;
  var COL_STEP = 262;
  var ROW_STEP = 118;
  var PAD_X = 44;
  var PAD_Y = 48;

  var pillarById = {};
  PILLARS.forEach(function (p) { pillarById[p.id] = p; });

  var state = {
    pillarId: "marketing",
    systemId: "MKT-1",
    workflowKey: "MKT1_MAIN_01",
    selectedNodeId: null,
    entryNodeId: null,
    branchChoices: {},
    callStack: [],
    activePath: [],
    activeEdges: [],
    autoTimer: null,
    expandedPillars: { marketing: true, sales: false, support: false, finance: false, operations: false, core: false },
    filterText: "",
    view: { x: 20, y: 20, scale: 1, minScale: 0.1, maxScale: 2.0 }
  };

  /* DOM references */
  var sidebarEl = document.getElementById("exp-sidebar");
  var sidebarBackdropEl = document.getElementById("sidebar-backdrop");
  var sidebarToggleBtn = document.getElementById("sidebar-toggle");
  var sidebarCloseBtn = document.getElementById("sidebar-close");
  var sidebarFilterInput = document.getElementById("sidebar-filter");
  var sidebarTreeEl = document.getElementById("sidebar-tree");

  var stageEl = document.getElementById("workflow-stage");
  var stackBarEl = document.getElementById("stack-bar");
  var returnParentBtn = document.getElementById("return-parent");
  var stackTrailEl = document.getElementById("stack-trail");

  var wfKindBadgeEl = document.getElementById("wf-kind-badge");
  var wfSystemBadgeEl = document.getElementById("wf-system-badge");
  var wfTitleEl = document.getElementById("wf-title");
  var wfPillarLinkEl = document.getElementById("wf-pillar-link");
  var wfDescEl = document.getElementById("wf-desc");
  var wfSwitcherEl = document.getElementById("wf-switcher");
  var wfSwitcherLabelEl = document.getElementById("wf-switcher-label");
  var wfTabsEl = document.getElementById("wf-tabs");

  var branchBarEl = document.getElementById("branch-bar");
  var branchControlsEl = document.getElementById("branch-controls");

  var zoomOutBtn = document.getElementById("zoom-out");
  var zoomFitBtn = document.getElementById("zoom-fit");
  var zoomInBtn = document.getElementById("zoom-in");
  var fullscreenBtn = document.getElementById("fullscreen-btn");

  var canvasViewportEl = document.getElementById("canvas-viewport");
  var workflowSvgEl = document.getElementById("workflow-svg");
  var svgViewportG = document.getElementById("svg-viewport");
  var svgGroupsG = document.getElementById("svg-groups");
  var svgEdgesG = document.getElementById("svg-edges");
  var svgNodesG = document.getElementById("svg-nodes");

  var stepPrevBtn = document.getElementById("step-prev");
  var stepNextBtn = document.getElementById("step-next");
  var stepCounterEl = document.getElementById("step-counter");
  var timelinePathNoteEl = document.getElementById("timeline-path-note");
  var stepPlayBtn = document.getElementById("step-play");
  var timelineStepsEl = document.getElementById("timeline-steps");

  var inspKickerEl = document.getElementById("insp-kicker");
  var inspStepBadgeEl = document.getElementById("insp-step-badge");
  var inspNodeTitleEl = document.getElementById("insp-node-title");
  var inspTypeLabelEl = document.getElementById("insp-type-label");
  var inspRawTypeEl = document.getElementById("insp-raw-type");
  var inspRoleEl = document.getElementById("insp-role");
  var inspDisabledBadgeEl = document.getElementById("insp-disabled-badge");
  var inspWhatEl = document.getElementById("insp-what");
  var inspWhyEl = document.getElementById("insp-why");
  var inspGateCardEl = document.getElementById("insp-gate-card");
  var inspGateTitleEl = document.getElementById("insp-gate-title");
  var inspGateTextEl = document.getElementById("insp-gate-text");
  var inspSubCardEl = document.getElementById("insp-sub-card");
  var inspSubNameEl = document.getElementById("insp-sub-name");
  var inspSubDescEl = document.getElementById("insp-sub-desc");
  var inspOpenSubBtn = document.getElementById("insp-open-sub");
  var inspBranchesBoxEl = document.getElementById("insp-branches-box");
  var inspBranchesListEl = document.getElementById("insp-branches-list");
  var inspInputSummaryEl = document.getElementById("insp-input-summary");
  var inspIncomingEl = document.getElementById("insp-incoming");
  var inspOutputSummaryEl = document.getElementById("insp-output-summary");
  var inspOutgoingEl = document.getElementById("insp-outgoing");
  var metaTablesEl = document.getElementById("meta-tables");
  var metaCallsEl = document.getElementById("meta-calls");
  var metaCredsEl = document.getElementById("meta-creds");

  var reducedMotionQuery = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
  function prefersReducedMotion() {
    return Boolean(reducedMotionQuery && reducedMotionQuery.matches);
  }

  function safeTrack(eventName, props) {
    try {
      if (window.posthog && typeof window.posthog.capture === "function") {
        window.posthog.capture(eventName, props || {});
      }
    } catch (_) {}
  }

  function clearEl(el) {
    while (el && el.firstChild) el.removeChild(el.firstChild);
  }

  function svgEl(tag, attrs) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        el.setAttribute(k, String(attrs[k]));
      });
    }
    return el;
  }

  function cloneObj(obj) {
    var out = {};
    Object.keys(obj || {}).forEach(function (k) { out[k] = obj[k]; });
    return out;
  }

  function formatWorkflowShort(key) {
    return key.replace(/_/g, " ");
  }

  function stopReplay() {
    if (state.autoTimer) {
      window.clearInterval(state.autoTimer);
      state.autoTimer = null;
    }
    if (stepPlayBtn) {
      stepPlayBtn.setAttribute("aria-pressed", "false");
      stepPlayBtn.textContent = "Replay";
    }
  }

  function syncReplayAvailability() {
    if (!stepPlayBtn) return;
    if (prefersReducedMotion()) {
      stopReplay();
      stepPlayBtn.hidden = true;
    } else {
      stepPlayBtn.hidden = false;
    }
  }

  /* Graph helpers */
  function buildGraphIndex(wf) {
    var nodeById = {};
    var incoming = {};
    var outgoing = {};
    (wf.nodes || []).forEach(function (n) {
      nodeById[n.id] = n;
      incoming[n.id] = [];
      outgoing[n.id] = [];
    });
    (wf.edges || []).forEach(function (e, idx) {
      var edge = { from: e.from, to: e.to, port: e.port || 0, label: e.label || "", idx: idx };
      if (outgoing[e.from]) outgoing[e.from].push(edge);
      if (incoming[e.to]) incoming[e.to].push(edge);
    });
    Object.keys(outgoing).forEach(function (id) {
      outgoing[id].sort(function (a, b) { return a.port - b.port; });
    });

    var roots = (wf.nodes || []).filter(function (n) {
      return incoming[n.id].length === 0;
    });
    if (!roots.length && wf.nodes && wf.nodes.length) {
      roots = [wf.nodes[0]];
    }
    roots.sort(function (a, b) {
      var aTest = /test webhook/i.test(a.id) ? 1 : 0;
      var bTest = /test webhook/i.test(b.id) ? 1 : 0;
      if (aTest !== bTest) return aTest - bTest;
      if (a.col !== b.col) return a.col - b.col;
      return a.row - b.row;
    });

    return { nodeById: nodeById, incoming: incoming, outgoing: outgoing, roots: roots };
  }

  function defaultBranchIndex(node, outs, nodeById) {
    if (!outs || outs.length <= 1) return 0;
    var i;
    /* For safety checks like Kill switch on? or Skip this alert?, default to the working non-stop path */
    if (/kill switch|skip|cancel|duplicate|already|stop/i.test(node.id)) {
      for (i = 0; i < outs.length; i++) {
        var tgt = nodeById[outs[i].to];
        if (/no \(false\)/i.test(outs[i].label) && (!tgt || tgt.role !== "stop")) return i;
      }
      for (i = 0; i < outs.length; i++) {
        var t2 = nodeById[outs[i].to];
        if (t2 && t2.role !== "stop" && !/^stopped|^skip/i.test(t2.id)) return i;
      }
    }
    /* For Test mode? default to No (False) so visitors see real human approval / live flow */
    if (/test mode/i.test(node.id)) {
      for (i = 0; i < outs.length; i++) {
        if (/no \(false\)/i.test(outs[i].label)) return i;
      }
    }
    /* Prefer MAIN non-disabled branches over disabled ALT stubs */
    for (i = 0; i < outs.length; i++) {
      var targetNode = nodeById[outs[i].to];
      if (targetNode && !targetNode.disabled && !/^ALT:/i.test(targetNode.id)) return i;
    }
    return 0;
  }

  function ensureBranchDefaults(wf, index) {
    if (!state.entryNodeId || !index.nodeById[state.entryNodeId]) {
      state.entryNodeId = index.roots[0] ? index.roots[0].id : null;
    }
    (wf.nodes || []).forEach(function (n) {
      var outs = index.outgoing[n.id] || [];
      if (outs.length > 1) {
        var cur = state.branchChoices[n.id];
        if (typeof cur !== "number" || cur < 0 || cur >= outs.length) {
          state.branchChoices[n.id] = defaultBranchIndex(n, outs, index.nodeById);
        }
      }
    });
  }

  function computeActivePath(wf, index) {
    var pathNodes = [];
    var pathEdges = [];
    var visited = {};
    var cur = state.entryNodeId;

    while (cur && index.nodeById[cur] && !visited[cur]) {
      visited[cur] = true;
      pathNodes.push(cur);
      var outs = index.outgoing[cur] || [];
      if (!outs.length) break;
      var pickIdx = 0;
      if (outs.length > 1) {
        pickIdx = typeof state.branchChoices[cur] === "number" ? state.branchChoices[cur] : 0;
        if (pickIdx < 0 || pickIdx >= outs.length) pickIdx = 0;
      }
      var chosen = outs[pickIdx];
      pathEdges.push(chosen);
      cur = chosen.to;
    }

    return { pathNodes: pathNodes, pathEdges: pathEdges };
  }

  function nodeCoords(node) {
    return {
      x: PAD_X + (node.col || 0) * COL_STEP,
      y: PAD_Y + (node.row || 0) * ROW_STEP
    };
  }

  function isGateNode(node) {
    return node.role === "gate" || node.target === "CORE_SUB_55";
  }

  function isSafetyNode(node) {
    return isGateNode(node) || /kill switch|dry.?run|test mode|send for real|blocked|opt.?out/i.test(node.id);
  }

  /* Sidebar Drawer (Mobile/Tablet) */
  function openSidebarDrawer() {
    if (!sidebarEl) return;
    sidebarEl.classList.add("is-open");
    if (sidebarBackdropEl) sidebarBackdropEl.hidden = false;
    if (sidebarToggleBtn) sidebarToggleBtn.setAttribute("aria-expanded", "true");
    if (sidebarCloseBtn) sidebarCloseBtn.focus();
  }

  function closeSidebarDrawer() {
    if (!sidebarEl) return;
    sidebarEl.classList.remove("is-open");
    if (sidebarBackdropEl) sidebarBackdropEl.hidden = true;
    if (sidebarToggleBtn) sidebarToggleBtn.setAttribute("aria-expanded", "false");
  }

  /* Render Left Sidebar Tree (5 Pillars + 25 Systems + 22 Shared CORE) */
  function renderSidebar() {
    clearEl(sidebarTreeEl);
    var query = (state.filterText || "").trim().toLowerCase();

    PILLARS.forEach(function (pillar) {
      var matchingSystems = pillar.systems.filter(function (sid) {
        if (!query) return true;
        var sys = SYSTEMS[sid];
        var hay = (sid + " " + sys.title + " " + sys.outcome + " " + pillar.name).toLowerCase();
        return hay.indexOf(query) !== -1;
      });
      if (query && !matchingSystems.length) return;

      var isExpanded = query ? true : Boolean(state.expandedPillars[pillar.id]);
      var group = document.createElement("div");
      group.className = "pillar-group";
      group.setAttribute("data-pillar", pillar.id);

      var headerBtn = document.createElement("button");
      headerBtn.type = "button";
      headerBtn.className = "pillar-group__btn";
      headerBtn.setAttribute("aria-expanded", String(isExpanded));

      var num = document.createElement("span");
      num.className = "pillar-group__num num";
      num.textContent = String(pillar.num);

      var lbl = document.createElement("span");
      lbl.className = "pillar-group__label";
      lbl.textContent = pillar.name;

      var range = document.createElement("span");
      range.className = "pillar-group__range";
      range.textContent = pillar.systems[0].replace("-1", "-1..5");

      headerBtn.appendChild(num);
      headerBtn.appendChild(lbl);
      headerBtn.appendChild(range);

      var list = document.createElement("div");
      list.className = "pillar-group__list";
      if (!isExpanded) list.hidden = true;

      headerBtn.addEventListener("click", function () {
        var next = !state.expandedPillars[pillar.id];
        state.expandedPillars[pillar.id] = next;
        headerBtn.setAttribute("aria-expanded", String(next));
        list.hidden = !next;
      });

      matchingSystems.forEach(function (sid) {
        var sys = SYSTEMS[sid];
        var active = state.systemId === sid;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "tree-sys-btn" + (active ? " is-active" : "");
        btn.setAttribute("data-system", sid);
        if (active) btn.setAttribute("aria-current", "true");

        var code = document.createElement("span");
        code.className = "tree-sys-btn__code";
        code.textContent = sid;

        var name = document.createElement("span");
        name.className = "tree-sys-btn__name";
        name.textContent = sys.title;

        btn.appendChild(code);
        btn.appendChild(name);
        btn.addEventListener("click", function () {
          selectSystem(sid, true);
          closeSidebarDrawer();
        });
        list.appendChild(btn);
      });

      group.appendChild(headerBtn);
      group.appendChild(list);
      sidebarTreeEl.appendChild(group);
    });

    /* Shared CORE Workflows group */
    var matchingCore = CORE_KEYS.filter(function (ck) {
      if (!query) return true;
      var wf = WORKFLOWS[ck];
      var hay = (ck + " " + (wf ? wf.name + " " + wf.description : "") + " core").toLowerCase();
      return hay.indexOf(query) !== -1;
    });

    if (!query || matchingCore.length) {
      var coreExpanded = query ? true : Boolean(state.expandedPillars.core);
      var coreGroup = document.createElement("div");
      coreGroup.className = "pillar-group";
      coreGroup.setAttribute("data-pillar", "core");

      var coreBtn = document.createElement("button");
      coreBtn.type = "button";
      coreBtn.className = "pillar-group__btn";
      coreBtn.setAttribute("aria-expanded", String(coreExpanded));

      var coreNum = document.createElement("span");
      coreNum.className = "pillar-group__num pillar-group__num--core num";
      coreNum.textContent = "C";

      var coreLbl = document.createElement("span");
      coreLbl.className = "pillar-group__label";
      coreLbl.textContent = "Shared Core";

      var coreRange = document.createElement("span");
      coreRange.className = "pillar-group__range num";
      coreRange.textContent = String(CORE_KEYS.length);

      coreBtn.appendChild(coreNum);
      coreBtn.appendChild(coreLbl);
      coreBtn.appendChild(coreRange);

      var coreList = document.createElement("div");
      coreList.className = "pillar-group__list";
      if (!coreExpanded) coreList.hidden = true;

      coreBtn.addEventListener("click", function () {
        var next = !state.expandedPillars.core;
        state.expandedPillars.core = next;
        coreBtn.setAttribute("aria-expanded", String(next));
        coreList.hidden = !next;
      });

      matchingCore.forEach(function (ck) {
        var wf = WORKFLOWS[ck];
        if (!wf) return;
        var active = state.workflowKey === ck && state.systemId === "CORE";
        var item = document.createElement("button");
        item.type = "button";
        item.className = "tree-sys-btn" + (active ? " is-active" : "");
        item.setAttribute("data-core-wf", ck);
        if (active) item.setAttribute("aria-current", "true");

        var code = document.createElement("span");
        code.className = "tree-sys-btn__code";
        code.textContent = ck.replace("CORE_", "").replace("_", " ");

        var name = document.createElement("span");
        name.className = "tree-sys-btn__name";
        name.textContent = wf.name.replace(/^CORE (MAIN|SUB) \d+ /, "");

        item.appendChild(code);
        item.appendChild(name);
        item.addEventListener("click", function () {
          selectCoreWorkflow(ck, true);
          closeSidebarDrawer();
        });
        coreList.appendChild(item);
      });

      coreGroup.appendChild(coreBtn);
      coreGroup.appendChild(coreList);
      sidebarTreeEl.appendChild(coreGroup);
    }
  }

  /* Render Stage Header, Breadcrumb Return-to-Parent & System MAIN/SUB Switcher */
  function renderStageHeader(wf) {
    if (state.callStack.length > 0) {
      stackBarEl.hidden = false;
      var parent = state.callStack[state.callStack.length - 1];
      returnParentBtn.textContent = "\u2190 Return to " + formatWorkflowShort(parent.workflowKey);

      clearEl(stackTrailEl);
      state.callStack.forEach(function (frame, idx) {
        var li = document.createElement("li");
        var btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = formatWorkflowShort(frame.workflowKey);
        btn.addEventListener("click", function () {
          unwindStackTo(idx);
        });
        li.appendChild(btn);
        stackTrailEl.appendChild(li);
      });
      var curLi = document.createElement("li");
      var curBtn = document.createElement("button");
      curBtn.type = "button";
      curBtn.setAttribute("aria-current", "location");
      curBtn.textContent = formatWorkflowShort(wf.key);
      curLi.appendChild(curBtn);
      stackTrailEl.appendChild(curLi);
    } else {
      stackBarEl.hidden = true;
    }

    wfKindBadgeEl.textContent = wf.kind;
    wfKindBadgeEl.className = "wf-kind-pill" +
      (wf.system === "CORE" ? " wf-kind-pill--core" : (wf.kind === "SUB" ? " wf-kind-pill--sub" : ""));

    wfSystemBadgeEl.textContent = wf.system;
    wfTitleEl.textContent = wf.name;
    wfDescEl.textContent = wf.description;

    var sys = SYSTEMS[wf.system];
    var pillar = sys ? pillarById[sys.pillar] : null;
    if (pillar) {
      wfPillarLinkEl.hidden = false;
      wfPillarLinkEl.setAttribute("href", pillar.pillarPage);
      wfPillarLinkEl.textContent = pillar.shortName + " pillar";
    } else {
      wfPillarLinkEl.hidden = true;
    }

    /* Switcher tabs for the active system's MAIN + SUB workflows */
    clearEl(wfTabsEl);
    if (sys) {
      wfSwitcherEl.hidden = false;
      wfSwitcherLabelEl.textContent = "Workflows in " + sys.id + ":";
      var keys = (sys.mains || []).concat(sys.subs || []);
      keys.forEach(function (wk) {
        var targetWf = WORKFLOWS[wk];
        if (!targetWf) return;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "wf-tab-btn" +
          (targetWf.kind === "SUB" ? " wf-tab-btn--sub" : "") +
          (wk === wf.key ? " is-active" : "");
        btn.setAttribute("data-wf-key", wk);
        btn.textContent = targetWf.name.replace(/^[A-Z]+\d+\s+/, "");
        btn.addEventListener("click", function () {
          loadWorkflow(wk, { resetStack: false, updateHash: true });
        });
        wfTabsEl.appendChild(btn);
      });
    } else if (wf.system === "CORE") {
      wfSwitcherEl.hidden = false;
      wfSwitcherLabelEl.textContent = "Shared Core:";
      var pill = document.createElement("span");
      pill.className = "wf-tab-btn is-active";
      pill.textContent = wf.name;
      wfTabsEl.appendChild(pill);
    } else {
      wfSwitcherEl.hidden = true;
    }
  }

  /* Render Branch & Entrypoint Controls */
  function renderBranchControls(wf, index) {
    clearEl(branchControlsEl);
    var hasControls = false;

    if (index.roots.length > 1) {
      hasControls = true;
      var entryGrp = document.createElement("div");
      entryGrp.className = "branch-group";
      var entryLbl = document.createElement("span");
      entryLbl.className = "branch-group__name";
      entryLbl.textContent = "Entrypoint:";
      entryGrp.appendChild(entryLbl);

      index.roots.forEach(function (r) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "branch-pill" + (state.entryNodeId === r.id ? " is-active" : "");
        btn.setAttribute("data-entry-node", r.id);
        btn.textContent = r.id;
        btn.addEventListener("click", function () {
          stopReplay();
          state.entryNodeId = r.id;
          state.selectedNodeId = r.id;
          refreshGraphAndViews();
        });
        entryGrp.appendChild(btn);
      });
      branchControlsEl.appendChild(entryGrp);
    }

    /* Show decision controls for decision nodes on or reachable from current path */
    var onPathSet = {};
    state.activePath.forEach(function (id) { onPathSet[id] = true; });

    (wf.nodes || []).forEach(function (n) {
      var outs = index.outgoing[n.id] || [];
      if (outs.length <= 1) return;
      if (!onPathSet[n.id] && state.selectedNodeId !== n.id) return;

      hasControls = true;
      var grp = document.createElement("div");
      grp.className = "branch-group";

      var lbl = document.createElement("span");
      lbl.className = "branch-group__name";
      lbl.textContent = n.id + ":";
      grp.appendChild(lbl);

      outs.forEach(function (edge, idx) {
        var bBtn = document.createElement("button");
        bBtn.type = "button";
        bBtn.className = "branch-pill" + (state.branchChoices[n.id] === idx ? " is-active" : "");
        bBtn.setAttribute("data-branch-node", n.id);
        bBtn.setAttribute("data-branch-idx", String(idx));
        bBtn.textContent = edge.label || edge.to;
        bBtn.addEventListener("click", function () {
          stopReplay();
          state.branchChoices[n.id] = idx;
          state.selectedNodeId = edge.to;
          refreshGraphAndViews();
          safeTrack("experience_branch_selected", {
            workflow_key: wf.key,
            node_id: n.id,
            branch: edge.label || edge.to
          });
        });
        grp.appendChild(bBtn);
      });

      branchControlsEl.appendChild(grp);
    });

    branchBarEl.hidden = !hasControls;
  }

  /* SVG Rendering */
  function wrapLines(text, maxChars) {
    var words = String(text || "").split(/\s+/);
    var lines = [];
    var cur = "";
    words.forEach(function (w) {
      if (!cur) {
        cur = w;
      } else if ((cur + " " + w).length <= maxChars) {
        cur += " " + w;
      } else {
        lines.push(cur);
        cur = w;
      }
    });
    if (cur) lines.push(cur);
    if (lines.length > 2) {
      lines = [lines[0], lines[1].slice(0, maxChars - 1) + "\u2026"];
    }
    return lines;
  }

  function applyViewportTransform() {
    if (!svgViewportG) return;
    svgViewportG.setAttribute(
      "transform",
      "translate(" + state.view.x.toFixed(1) + " " + state.view.y.toFixed(1) + ") scale(" + state.view.scale.toFixed(3) + ")"
    );
    if (zoomFitBtn) {
      zoomFitBtn.textContent = Math.round(state.view.scale * 100) + "%";
    }
  }

  function getGraphBounds(wf) {
    var maxX = NODE_W + PAD_X * 2;
    var maxY = NODE_H + PAD_Y * 2;
    (wf.nodes || []).forEach(function (n) {
      var p = nodeCoords(n);
      maxX = Math.max(maxX, p.x + NODE_W + PAD_X);
      maxY = Math.max(maxY, p.y + NODE_H + PAD_Y);
    });
    return { width: maxX, height: maxY };
  }

  function fitGraphToViewport() {
    var wf = WORKFLOWS[state.workflowKey];
    if (!wf || !canvasViewportEl) return;
    var rect = canvasViewportEl.getBoundingClientRect();
    var vw = rect.width || 720;
    var vh = rect.height || 420;
    var bounds = getGraphBounds(wf);
    var scale = Math.min((vw - 24) / bounds.width, (vh - 44) / bounds.height, 1.05);
    scale = Math.max(state.view.minScale, Math.min(state.view.maxScale, scale));
    state.view.scale = scale;
    state.view.x = Math.max(8, (vw - bounds.width * scale) / 2);
    state.view.y = Math.max(8, (vh - bounds.height * scale) / 2 - 10);
    applyViewportTransform();
  }

  function ensureNodeVisible(node) {
    if (!node || !canvasViewportEl) return;
    var rect = canvasViewportEl.getBoundingClientRect();
    var vw = rect.width || 720;
    var vh = rect.height || 420;
    var p = nodeCoords(node);
    var nx1 = state.view.x + p.x * state.view.scale;
    var ny1 = state.view.y + p.y * state.view.scale;
    var nx2 = nx1 + NODE_W * state.view.scale;
    var ny2 = ny1 + NODE_H * state.view.scale;
    var pad = 28;
    if (nx1 < pad || nx2 > vw - pad || ny1 < pad || ny2 > vh - pad) {
      state.view.x = vw / 2 - (p.x + NODE_W / 2) * state.view.scale;
      state.view.y = vh / 2 - (p.y + NODE_H / 2) * state.view.scale;
      applyViewportTransform();
    }
  }

  function renderSvgGraph(wf, index) {
    clearEl(svgGroupsG);
    clearEl(svgEdgesG);
    clearEl(svgNodesG);

    var pathStepById = {};
    state.activePath.forEach(function (nid, i) { pathStepById[nid] = i + 1; });

    var activeEdgeSet = {};
    state.activeEdges.forEach(function (e) { activeEdgeSet[e.idx] = true; });

    /* 1. Group lane boxes */
    var groups = {};
    (wf.nodes || []).forEach(function (n) {
      if (!n.group) return;
      var p = nodeCoords(n);
      if (!groups[n.group]) {
        groups[n.group] = { name: n.group, minX: p.x, minY: p.y, maxX: p.x + NODE_W, maxY: p.y + NODE_H };
      } else {
        groups[n.group].minX = Math.min(groups[n.group].minX, p.x);
        groups[n.group].minY = Math.min(groups[n.group].minY, p.y);
        groups[n.group].maxX = Math.max(groups[n.group].maxX, p.x + NODE_W);
        groups[n.group].maxY = Math.max(groups[n.group].maxY, p.y + NODE_H);
      }
    });

    Object.keys(groups).forEach(function (gName) {
      var g = groups[gName];
      var gx = g.minX - 12;
      var gy = g.minY - 24;
      var gw = g.maxX - g.minX + 24;
      var gh = g.maxY - g.minY + 36;
      svgGroupsG.appendChild(svgEl("rect", { x: gx, y: gy, width: gw, height: gh, class: "svg-group-box" }));
      var lbl = svgEl("text", { x: gx + 10, y: gy + 15, class: "svg-group-label" });
      lbl.textContent = gName;
      svgGroupsG.appendChild(lbl);
    });

    /* 2. Directional Edges */
    (wf.edges || []).forEach(function (e, idx) {
      var fromNode = index.nodeById[e.from];
      var toNode = index.nodeById[e.to];
      if (!fromNode || !toNode) return;

      var fp = nodeCoords(fromNode);
      var tp = nodeCoords(toNode);
      var outList = index.outgoing[e.from] || [];
      var outIdx = 0;
      outList.forEach(function (oe, k) { if (oe.idx === idx) outIdx = k; });
      var fanOffset = outList.length > 1 ? (outIdx - (outList.length - 1) / 2) * 10 : 0;

      var x1 = fp.x + NODE_W;
      var y1 = fp.y + NODE_H / 2 + fanOffset;
      var x2 = tp.x - 2;
      var y2 = tp.y + NODE_H / 2;

      var d;
      var lx, ly;
      if (x2 >= x1 + 12) {
        var dx = x2 - x1;
        var c1x = x1 + Math.max(36, dx * 0.45);
        var c2x = x2 - Math.max(36, dx * 0.45);
        d = "M " + x1 + " " + y1 + " C " + c1x + " " + y1 + ", " + c2x + " " + y2 + ", " + x2 + " " + y2;
        lx = x1 + dx * 0.45;
        ly = y1 + (y2 - y1) * 0.45;
      } else {
        var archY = Math.min(fp.y, tp.y) - 28;
        d = "M " + x1 + " " + y1 + " C " + (x1 + 40) + " " + archY + ", " + (x2 - 40) + " " + archY + ", " + x2 + " " + y2;
        lx = (x1 + x2) / 2;
        ly = archY + 8;
      }

      var isActive = Boolean(activeEdgeSet[idx]);
      var isConnectedToSelected = state.selectedNodeId && (e.from === state.selectedNodeId || e.to === state.selectedNodeId);
      var edgeCls = "svg-edge-path" +
        (isActive ? " is-active" : (isConnectedToSelected ? " is-connected" : " is-dim"));
      var marker = isActive ? "url(#arrow-active)" : (isConnectedToSelected ? "url(#arrow-default)" : "url(#arrow-dim)");

      var pathEl = svgEl("path", {
        d: d,
        class: edgeCls,
        "marker-end": marker
      });
      svgEdgesG.appendChild(pathEl);

      if (e.label) {
        var lblW = Math.max(40, e.label.length * 6.2 + 12);
        var bg = svgEl("rect", {
          x: lx - lblW / 2,
          y: ly - 10,
          width: lblW,
          height: 20,
          class: "svg-edge-label-bg" + (isActive ? " is-active" : "")
        });
        var txt = svgEl("text", {
          x: lx,
          y: ly,
          class: "svg-edge-label" + (isActive ? " is-active" : (isConnectedToSelected ? "" : " is-dim"))
        });
        txt.textContent = e.label;
        svgEdgesG.appendChild(bg);
        svgEdgesG.appendChild(txt);
      }
    });

    /* 3. Interactive Nodes */
    (wf.nodes || []).forEach(function (n) {
      var p = nodeCoords(n);
      var onPath = Boolean(pathStepById[n.id]);
      var isSelected = state.selectedNodeId === n.id;
      var gate = isGateNode(n);
      var cls = "svg-node" +
        (gate ? " svg-node--gate" : " svg-node--" + n.role) +
        (n.disabled ? " svg-node--disabled" : "") +
        (onPath ? " is-on-path" : " is-dim") +
        (isSelected ? " is-selected" : "");

      var g = svgEl("g", {
        class: cls,
        transform: "translate(" + p.x + " " + p.y + ")",
        tabindex: "0",
        role: "button",
        "aria-label": n.id + " (" + n.typeLabel + ")",
        "data-node-id": n.id
      });

      g.appendChild(svgEl("rect", { width: NODE_W, height: NODE_H, class: "svg-node__rect" }));

      var badgeText = gate ? "You approve" : (n.disabled ? "Optional ALT (off)" : n.typeLabel);
      var badge = svgEl("text", { x: 12, y: 20, class: "svg-node__badge" });
      badge.textContent = badgeText.slice(0, 24);
      g.appendChild(badge);

      if (onPath) {
        var stepNum = pathStepById[n.id];
        g.appendChild(svgEl("circle", { cx: NODE_W - 18, cy: 17, r: 10, class: "svg-node__step-circle" }));
        var st = svgEl("text", { x: NODE_W - 18, y: 17, class: "svg-node__step-num" });
        st.textContent = String(stepNum);
        g.appendChild(st);
      }

      var titleLines = wrapLines(n.id, 23);
      titleLines.forEach(function (line, li) {
        var tEl = svgEl("text", { x: 12, y: 39 + li * 15, class: "svg-node__title" });
        tEl.textContent = line;
        g.appendChild(tEl);
      });

      if (n.target) {
        var subEl = svgEl("text", { x: 12, y: 67, class: "svg-node__sub" });
        subEl.textContent = "\u2192 " + formatWorkflowShort(n.target);
        g.appendChild(subEl);
      } else if (n.group && titleLines.length === 1) {
        var grpEl = svgEl("text", { x: 12, y: 65, class: "svg-node__badge" });
        grpEl.textContent = n.group.slice(0, 26);
        g.appendChild(grpEl);
      }

      g.addEventListener("click", function (ev) {
        ev.stopPropagation();
        stopReplay();
        selectNode(n.id);
      });
      g.addEventListener("dblclick", function (ev) {
        ev.stopPropagation();
        if (n.target && WORKFLOWS[n.target]) {
          drillIntoSubworkflow(n.target);
        }
      });
      g.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          stopReplay();
          selectNode(n.id);
        }
      });

      svgNodesG.appendChild(g);
    });

    applyViewportTransform();
  }

  /* Bottom Numbered Timeline (Strictly from computed activePath) */
  function renderTimeline(wf, index) {
    var path = state.activePath;
    var total = path.length;
    var activeIdx = path.indexOf(state.selectedNodeId);

    if (activeIdx >= 0) {
      stepCounterEl.textContent = "Step " + (activeIdx + 1) + " of " + total;
      stepPrevBtn.disabled = activeIdx === 0;
      stepNextBtn.disabled = activeIdx >= total - 1;
    } else {
      stepCounterEl.textContent = "Off-path node (" + total + " steps on active branch)";
      stepPrevBtn.disabled = false;
      stepNextBtn.disabled = total === 0;
    }

    if (total > 0) {
      timelinePathNoteEl.textContent = path[0] + " \u2192 " + path[total - 1];
    } else {
      timelinePathNoteEl.textContent = "";
    }

    clearEl(timelineStepsEl);
    path.forEach(function (nid, i) {
      var n = index.nodeById[nid];
      if (!n) return;
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "timeline-step-btn" +
        (isGateNode(n) ? " timeline-step-btn--gate" : "") +
        (nid === state.selectedNodeId ? " is-active" : "");
      btn.setAttribute("data-step-node", nid);
      if (nid === state.selectedNodeId) btn.setAttribute("aria-current", "step");

      var num = document.createElement("span");
      num.className = "timeline-step-btn__num num";
      num.textContent = String(i + 1);

      var lbl = document.createElement("span");
      lbl.textContent = nid;

      btn.appendChild(num);
      btn.appendChild(lbl);
      btn.addEventListener("click", function () {
        stopReplay();
        selectNode(nid);
      });
      timelineStepsEl.appendChild(btn);
    });
  }

  /* Contextual Right Node Inspector (Node-specific, grounded, never generic) */
  function buildWhyText(wf, node, incoming, outgoing) {
    var parts = [];
    var phase = node.group ? "in the " + node.group + " stage of " + wf.name : "inside " + wf.name;

    if (incoming.length === 0) {
      if (node.type === "executeWorkflowTrigger") {
        parts.push("Acts as the subworkflow entrypoint " + phase + ", receiving the parent workflow's context object.");
      } else if (node.type === "errorTrigger") {
        parts.push("Acts as the global failure catcher " + phase + ", firing only when an attached MAIN workflow throws an unhandled error.");
      } else {
        parts.push("Serves as an entrypoint trigger " + phase + ", starting execution when external input or a schedule fires.");
      }
    } else {
      var fromList = incoming.map(function (e) {
        return e.label ? e.from + " (" + e.label + ")" : e.from;
      }).join(" or ");
      parts.push("Runs " + phase + " immediately after " + fromList + ".");
    }

    if (node.role === "decision" && outgoing.length > 1) {
      var branchSummary = outgoing.map(function (e) {
        return (e.label ? "'" + e.label + "'" : "default") + " \u2192 " + e.to;
      }).join("; ");
      parts.push("Branches execution based on runtime conditions (" + branchSummary + ") so downstream steps only run when valid.");
    } else if (isGateNode(node)) {
      parts.push("Enforces human sign-off before any customer-facing or irreversible action proceeds.");
    } else if (node.target && WORKFLOWS[node.target]) {
      parts.push("Delegates specialized work to " + formatWorkflowShort(node.target) + " (" + WORKFLOWS[node.target].name + ") rather than duplicating logic inside " + wf.key + ".");
    } else if (outgoing.length > 0) {
      var toList = outgoing.map(function (e) { return e.to; }).join(", ");
      parts.push("Prepares or verifies state needed before handing off to " + toList + ".");
    } else {
      parts.push("Concludes this branch of " + wf.key + " cleanly.");
    }

    return parts.join(" ");
  }

  function renderInspector(wf, index) {
    var node = index.nodeById[state.selectedNodeId] || wf.nodes[0];
    if (!node) return;

    var incoming = index.incoming[node.id] || [];
    var outgoing = index.outgoing[node.id] || [];
    var stepPos = state.activePath.indexOf(node.id);

    inspKickerEl.textContent = formatWorkflowShort(wf.key) + (node.group ? " \u00b7 " + node.group : "");
    inspStepBadgeEl.textContent = stepPos >= 0
      ? "Path step " + (stepPos + 1) + " of " + state.activePath.length
      : "Alternate branch";
    inspNodeTitleEl.textContent = node.id;

    inspTypeLabelEl.textContent = node.typeLabel;
    inspRawTypeEl.textContent = "n8n: " + node.type;
    inspRoleEl.textContent = node.role;
    inspDisabledBadgeEl.hidden = !node.disabled;

    /* What this node does */
    var whatText = node.note || "No note recorded in blueprint JSON.";
    if (node.disabled) {
      whatText += " (Disabled by default in the MAIN build; enable and attach credentials to activate this optional ALT path.)";
    }
    inspWhatEl.textContent = whatText;

    /* Why it is needed */
    inspWhyEl.textContent = buildWhyText(wf, node, incoming, outgoing);

    /* Safety / Human Approval Card */
    if (isSafetyNode(node)) {
      inspGateCardEl.hidden = false;
      if (isGateNode(node)) {
        inspGateTitleEl.textContent = "Human approval boundary";
        inspGateTextEl.textContent = node.target === "CORE_SUB_55"
          ? "Calls CORE SUB 55 Approve: pauses execution at an n8n Wait form and waits for a named person to click Approve, Edit or Reject."
          : "Holds the workflow at an n8n Wait form until the approver responds.";
      } else {
        inspGateTitleEl.textContent = "Safety switch / guard";
        inspGateTextEl.textContent = "Deterministic check inside " + wf.key + " preventing unapproved, duplicate, or test/dry-run live side effects.";
      }
    } else {
      inspGateCardEl.hidden = true;
    }

    /* Subworkflow Drill-Down Card */
    if (node.target && WORKFLOWS[node.target]) {
      var targetWf = WORKFLOWS[node.target];
      inspSubCardEl.hidden = false;
      inspSubNameEl.textContent = targetWf.name;
      inspSubDescEl.textContent = targetWf.description;
      inspOpenSubBtn.textContent = "Open " + formatWorkflowShort(node.target) + " \u2192";
      inspOpenSubBtn.onclick = function () {
        drillIntoSubworkflow(node.target);
      };
    } else {
      inspSubCardEl.hidden = true;
      inspOpenSubBtn.onclick = null;
    }

    /* Conditions & Branch Outputs */
    if (outgoing.length > 1 || (node.branches && node.branches.length > 1)) {
      inspBranchesBoxEl.hidden = false;
      clearEl(inspBranchesListEl);
      outgoing.forEach(function (edge, idx) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "branch-pill" + (state.branchChoices[node.id] === idx ? " is-active" : "");
        btn.textContent = (edge.label || "Port " + edge.port) + " \u2192 " + edge.to;
        btn.addEventListener("click", function () {
          stopReplay();
          state.branchChoices[node.id] = idx;
          state.selectedNodeId = edge.to;
          refreshGraphAndViews();
        });
        inspBranchesListEl.appendChild(btn);
      });
    } else {
      inspBranchesBoxEl.hidden = true;
    }

    /* Inputs & Incoming Connections */
    clearEl(inspIncomingEl);
    if (incoming.length === 0) {
      inspInputSummaryEl.textContent = node.type === "executeWorkflowTrigger"
        ? "Receives the caller's context object (ctx) when invoked by a parent workflow."
        : "Entrypoint trigger — no upstream node connections inside this graph.";
      var inEmpty = document.createElement("span");
      inEmpty.className = "conn-empty";
      inEmpty.textContent = "No incoming graph edges.";
      inspIncomingEl.appendChild(inEmpty);
    } else {
      inspInputSummaryEl.textContent = "Receives execution from " + incoming.length + " upstream node" + (incoming.length > 1 ? "s" : "") + (wf.tables && wf.tables.length ? " (workflow tables: " + wf.tables.join(", ") + ")" : "") + ".";
      incoming.forEach(function (edge) {
        var pill = document.createElement("button");
        pill.type = "button";
        pill.className = "conn-pill";
        pill.textContent = "\u2190 " + edge.from;
        if (edge.label) {
          var tag = document.createElement("span");
          tag.className = "conn-pill__tag";
          tag.textContent = edge.label;
          pill.appendChild(tag);
        }
        pill.addEventListener("click", function () {
          stopReplay();
          selectNode(edge.from);
        });
        inspIncomingEl.appendChild(pill);
      });
    }

    /* Outputs & Outgoing Connections */
    clearEl(inspOutgoingEl);
    if (outgoing.length === 0) {
      inspOutputSummaryEl.textContent = node.target
        ? "Hands execution to subworkflow " + formatWorkflowShort(node.target) + "; no further nodes follow in " + wf.key + "."
        : "Terminal node in this workflow — no outgoing edges in this graph.";
      var outEmpty = document.createElement("span");
      outEmpty.className = "conn-empty";
      outEmpty.textContent = "No outgoing graph edges.";
      inspOutgoingEl.appendChild(outEmpty);
    } else {
      inspOutputSummaryEl.textContent = "Connects forward to " + outgoing.length + " downstream path" + (outgoing.length > 1 ? "s" : "") + (node.target ? " after calling " + formatWorkflowShort(node.target) : "") + ".";
      outgoing.forEach(function (edge) {
        var pill = document.createElement("button");
        pill.type = "button";
        pill.className = "conn-pill";
        if (edge.label) {
          var tag = document.createElement("span");
          tag.className = "conn-pill__tag";
          tag.textContent = edge.label;
          pill.appendChild(tag);
        }
        pill.appendChild(document.createTextNode(edge.to + " \u2192"));
        pill.addEventListener("click", function () {
          stopReplay();
          selectNode(edge.to);
        });
        inspOutgoingEl.appendChild(pill);
      });
    }

    /* Workflow Metadata Accordion */
    metaTablesEl.textContent = (wf.tables && wf.tables.length) ? wf.tables.join(", ") : "None recorded";
    clearEl(metaCallsEl);
    if (wf.calls && wf.calls.length) {
      wf.calls.forEach(function (ck) {
        if (!WORKFLOWS[ck]) {
          metaCallsEl.appendChild(document.createTextNode(ck + " "));
          return;
        }
        var cBtn = document.createElement("button");
        cBtn.type = "button";
        cBtn.className = "meta-call-link";
        cBtn.textContent = formatWorkflowShort(ck) + " \u2192";
        cBtn.addEventListener("click", function () {
          drillIntoSubworkflow(ck);
        });
        metaCallsEl.appendChild(cBtn);
      });
    } else {
      metaCallsEl.textContent = "None";
    }
    metaCredsEl.textContent = (wf.credentials && wf.credentials.length) ? wf.credentials.join(" \u00b7 ") : "None required";
  }

  /* Orchestration & State Transitions */
  function refreshGraphAndViews(fitView) {
    var wf = WORKFLOWS[state.workflowKey];
    if (!wf) return;
    var index = buildGraphIndex(wf);
    ensureBranchDefaults(wf, index);
    var traced = computeActivePath(wf, index);
    state.activePath = traced.pathNodes;
    state.activeEdges = traced.pathEdges;

    if (!state.selectedNodeId || !index.nodeById[state.selectedNodeId]) {
      state.selectedNodeId = state.activePath[0] || (wf.nodes[0] && wf.nodes[0].id) || null;
    }

    renderSidebar();
    renderStageHeader(wf);
    renderBranchControls(wf, index);
    renderSvgGraph(wf, index);
    renderTimeline(wf, index);
    renderInspector(wf, index);

    if (fitView) {
      fitGraphToViewport();
    }
  }

  function selectNode(nodeId) {
    var wf = WORKFLOWS[state.workflowKey];
    if (!wf) return;
    state.selectedNodeId = nodeId;
    var index = buildGraphIndex(wf);
    ensureNodeVisible(index.nodeById[nodeId]);
    renderBranchControls(wf, index);
    renderSvgGraph(wf, index);
    renderTimeline(wf, index);
    renderInspector(wf, index);
  }

  function loadWorkflow(workflowKey, opts) {
    var wf = WORKFLOWS[workflowKey];
    if (!wf) return;
    opts = opts || {};
    stopReplay();
    if (opts.resetStack) {
      state.callStack = [];
    }
    state.workflowKey = wf.key;
    if (wf.system === "CORE") {
      state.systemId = "CORE";
      state.expandedPillars.core = true;
    } else if (SYSTEMS[wf.system]) {
      state.systemId = wf.system;
      state.pillarId = SYSTEMS[wf.system].pillar;
      state.expandedPillars[state.pillarId] = true;
    }
    state.entryNodeId = null;
    state.branchChoices = {};
    state.selectedNodeId = null;

    refreshGraphAndViews(true);

    if (opts.updateHash && window.history && typeof window.history.replaceState === "function") {
      try {
        window.history.replaceState(null, "", "#" + wf.key);
      } catch (_) {}
    }
  }

  function selectSystem(systemId, updateHash) {
    var sys = SYSTEMS[systemId];
    if (!sys) return;
    state.callStack = [];
    state.pillarId = sys.pillar;
    state.systemId = sys.id;
    state.expandedPillars[sys.pillar] = true;
    loadWorkflow(sys.primaryMain, { resetStack: true, updateHash: false });

    if (updateHash && window.history && typeof window.history.replaceState === "function") {
      try {
        window.history.replaceState(null, "", "#" + sys.id);
      } catch (_) {}
    }

    safeTrack("experience_system_selected", {
      pillar_id: sys.pillar,
      system_id: sys.id,
      workflow_key: sys.primaryMain
    });
  }

  function selectCoreWorkflow(coreKey, updateHash) {
    if (!WORKFLOWS[coreKey]) return;
    state.callStack = [];
    state.systemId = "CORE";
    state.expandedPillars.core = true;
    loadWorkflow(coreKey, { resetStack: true, updateHash: updateHash });
    safeTrack("experience_core_selected", { workflow_key: coreKey });
  }

  function drillIntoSubworkflow(targetKey) {
    if (!WORKFLOWS[targetKey]) return;
    stopReplay();
    state.callStack.push({
      workflowKey: state.workflowKey,
      selectedNodeId: state.selectedNodeId,
      entryNodeId: state.entryNodeId,
      branchChoices: cloneObj(state.branchChoices),
      systemId: state.systemId
    });
    state.workflowKey = targetKey;
    state.entryNodeId = null;
    state.branchChoices = {};
    state.selectedNodeId = null;
    refreshGraphAndViews(true);
    safeTrack("experience_subworkflow_open", { target_workflow: targetKey, depth: state.callStack.length });
  }

  function returnToParent() {
    if (!state.callStack.length) return;
    stopReplay();
    var prev = state.callStack.pop();
    state.workflowKey = prev.workflowKey;
    state.systemId = prev.systemId;
    state.entryNodeId = prev.entryNodeId;
    state.branchChoices = prev.branchChoices || {};
    state.selectedNodeId = prev.selectedNodeId;
    refreshGraphAndViews(true);
  }

  function unwindStackTo(targetIdx) {
    if (targetIdx < 0 || targetIdx >= state.callStack.length) return;
    stopReplay();
    var frame = state.callStack[targetIdx];
    state.callStack = state.callStack.slice(0, targetIdx);
    state.workflowKey = frame.workflowKey;
    state.systemId = frame.systemId;
    state.entryNodeId = frame.entryNodeId;
    state.branchChoices = frame.branchChoices || {};
    state.selectedNodeId = frame.selectedNodeId;
    refreshGraphAndViews(true);
  }

  function stepRelative(delta) {
    var path = state.activePath;
    if (!path.length) return;
    var curIdx = path.indexOf(state.selectedNodeId);
    if (curIdx < 0) {
      selectNode(delta > 0 ? path[0] : path[path.length - 1]);
      return;
    }
    var nextIdx = Math.max(0, Math.min(path.length - 1, curIdx + delta));
    selectNode(path[nextIdx]);
  }

  /* Pan & Zoom interactions */
  function zoomBy(factor) {
    if (!canvasViewportEl) return;
    var rect = canvasViewportEl.getBoundingClientRect();
    var cx = rect.width / 2;
    var cy = rect.height / 2;
    var oldScale = state.view.scale;
    var newScale = Math.max(state.view.minScale, Math.min(state.view.maxScale, oldScale * factor));
    if (newScale === oldScale) return;
    state.view.x = cx - ((cx - state.view.x) / oldScale) * newScale;
    state.view.y = cy - ((cy - state.view.y) / oldScale) * newScale;
    state.view.scale = newScale;
    applyViewportTransform();
  }

  if (canvasViewportEl) {
    var panState = null;
    canvasViewportEl.addEventListener("pointerdown", function (ev) {
      if (ev.button !== 0) return;
      if (ev.target && ev.target.closest && ev.target.closest(".svg-node")) return;
      panState = {
        id: ev.pointerId,
        startX: ev.clientX,
        startY: ev.clientY,
        origX: state.view.x,
        origY: state.view.y,
        moved: false
      };
      canvasViewportEl.classList.add("is-panning");
      if (canvasViewportEl.setPointerCapture) {
        try { canvasViewportEl.setPointerCapture(ev.pointerId); } catch (_) {}
      }
    });

    canvasViewportEl.addEventListener("pointermove", function (ev) {
      if (!panState || ev.pointerId !== panState.id) return;
      var dx = ev.clientX - panState.startX;
      var dy = ev.clientY - panState.startY;
      if (Math.abs(dx) > 3 || Math.abs(dy) > 3) panState.moved = true;
      state.view.x = panState.origX + dx;
      state.view.y = panState.origY + dy;
      applyViewportTransform();
    });

    function endPan(ev) {
      if (!panState || ev.pointerId !== panState.id) return;
      panState = null;
      canvasViewportEl.classList.remove("is-panning");
    }
    canvasViewportEl.addEventListener("pointerup", endPan);
    canvasViewportEl.addEventListener("pointercancel", endPan);

    canvasViewportEl.addEventListener("wheel", function (ev) {
      ev.preventDefault();
      var factor = ev.deltaY < 0 ? 1.1 : 0.9;
      zoomBy(factor);
    }, { passive: false });
  }

  /* Controls & Listeners */
  if (sidebarToggleBtn) sidebarToggleBtn.addEventListener("click", openSidebarDrawer);
  if (sidebarCloseBtn) sidebarCloseBtn.addEventListener("click", closeSidebarDrawer);
  if (sidebarBackdropEl) sidebarBackdropEl.addEventListener("click", closeSidebarDrawer);

  if (sidebarFilterInput) {
    sidebarFilterInput.addEventListener("input", function () {
      state.filterText = sidebarFilterInput.value || "";
      renderSidebar();
    });
  }

  if (returnParentBtn) returnParentBtn.addEventListener("click", returnToParent);
  if (zoomInBtn) zoomInBtn.addEventListener("click", function () { zoomBy(1.2); });
  if (zoomOutBtn) zoomOutBtn.addEventListener("click", function () { zoomBy(0.82); });
  if (zoomFitBtn) zoomFitBtn.addEventListener("click", fitGraphToViewport);

  if (fullscreenBtn && stageEl) {
    fullscreenBtn.addEventListener("click", function () {
      var next = !stageEl.classList.contains("is-fullscreen");
      stageEl.classList.toggle("is-fullscreen", next);
      fullscreenBtn.setAttribute("aria-pressed", String(next));
      fullscreenBtn.textContent = next ? "Exit fullscreen" : "Fullscreen";
      fitGraphToViewport();
    });
  }

  if (stepPrevBtn) {
    stepPrevBtn.addEventListener("click", function () {
      stopReplay();
      stepRelative(-1);
    });
  }
  if (stepNextBtn) {
    stepNextBtn.addEventListener("click", function () {
      stopReplay();
      stepRelative(1);
    });
  }

  if (stepPlayBtn) {
    stepPlayBtn.addEventListener("click", function () {
      if (prefersReducedMotion()) return;
      if (state.autoTimer) {
        stopReplay();
        return;
      }
      var path = state.activePath;
      if (!path.length) return;
      var curIdx = path.indexOf(state.selectedNodeId);
      if (curIdx < 0 || curIdx >= path.length - 1) {
        selectNode(path[0]);
      }
      stepPlayBtn.setAttribute("aria-pressed", "true");
      stepPlayBtn.textContent = "Pause";
      state.autoTimer = window.setInterval(function () {
        var p = state.activePath;
        var idx = p.indexOf(state.selectedNodeId);
        if (idx >= p.length - 1) {
          stopReplay();
        } else {
          selectNode(p[idx + 1]);
        }
      }, 1600);
    });
  }

  if (stageEl) {
    stageEl.addEventListener("keydown", function (ev) {
      if (ev.target && ev.target.closest && ev.target.closest("input, textarea")) return;
      if (ev.key === "ArrowRight") {
        ev.preventDefault();
        stopReplay();
        stepRelative(1);
      } else if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        stopReplay();
        stepRelative(-1);
      } else if (ev.key === "Escape" && stageEl.classList.contains("is-fullscreen")) {
        stageEl.classList.remove("is-fullscreen");
        if (fullscreenBtn) {
          fullscreenBtn.setAttribute("aria-pressed", "false");
          fullscreenBtn.textContent = "Fullscreen";
        }
        fitGraphToViewport();
      }
    });
  }

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      if (sidebarEl && sidebarEl.classList.contains("is-open")) closeSidebarDrawer();
      if (stageEl && stageEl.classList.contains("is-fullscreen")) {
        stageEl.classList.remove("is-fullscreen");
        if (fullscreenBtn) {
          fullscreenBtn.setAttribute("aria-pressed", "false");
          fullscreenBtn.textContent = "Fullscreen";
        }
        fitGraphToViewport();
      }
    }
  });

  /* Directory jump links */
  function jumpExplorerIntoView() {
    var explorerEl = document.getElementById("explorer");
    if (explorerEl && typeof explorerEl.scrollIntoView === "function") {
      explorerEl.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
    }
  }

  document.querySelectorAll("[data-jump-sys]").forEach(function (link) {
    link.addEventListener("click", function (ev) {
      var sid = link.getAttribute("data-jump-sys");
      if (sid && SYSTEMS[sid]) {
        ev.preventDefault();
        selectSystem(sid, true);
        jumpExplorerIntoView();
      }
    });
  });

  document.querySelectorAll("[data-jump-wf]").forEach(function (link) {
    link.addEventListener("click", function (ev) {
      var wk = link.getAttribute("data-jump-wf");
      if (wk && WORKFLOWS[wk]) {
        ev.preventDefault();
        if (WORKFLOWS[wk].system === "CORE") {
          selectCoreWorkflow(wk, true);
        } else {
          loadWorkflow(wk, { resetStack: true, updateHash: true });
        }
        jumpExplorerIntoView();
      }
    });
  });

  /* Resize refit */
  var resizeTimer = null;
  window.addEventListener("resize", function () {
    if (resizeTimer) window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(fitGraphToViewport, 120);
  });

  /* Reduced motion listener */
  syncReplayAvailability();
  if (reducedMotionQuery && typeof reducedMotionQuery.addEventListener === "function") {
    reducedMotionQuery.addEventListener("change", syncReplayAvailability);
  }

  /* Initial load from hash or query */
  function initFromLocation() {
    var hash = (window.location.hash || "").replace(/^#/, "").toUpperCase();
    var search = window.location.search || "";
    var sysMatch = search.match(/[?&]system=([A-Za-z0-9-]+)/);
    var wfMatch = search.match(/[?&]workflow=([A-Za-z0-9_]+)/);

    if (wfMatch && WORKFLOWS[wfMatch[1].toUpperCase()]) {
      var wk = wfMatch[1].toUpperCase();
      if (WORKFLOWS[wk].system === "CORE") selectCoreWorkflow(wk, false);
      else loadWorkflow(wk, { resetStack: true, updateHash: false });
      return;
    }
    if (sysMatch && SYSTEMS[sysMatch[1].toUpperCase()]) {
      selectSystem(sysMatch[1].toUpperCase(), false);
      return;
    }
    if (hash && SYSTEMS[hash]) {
      selectSystem(hash, false);
      return;
    }
    if (hash && WORKFLOWS[hash]) {
      if (WORKFLOWS[hash].system === "CORE") selectCoreWorkflow(hash, false);
      else loadWorkflow(hash, { resetStack: true, updateHash: false });
      return;
    }
    selectSystem("MKT-1", false);
  }

  initFromLocation();
})();
