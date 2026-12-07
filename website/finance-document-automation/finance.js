/*
  AutoFlow — Finance & Accounting Automation page
  Vanilla JS only. Loaded with `defer`; every enhancement is progressive.
*/
(function () {
  "use strict";

  /* Footer year with a static fallback in the HTML */
  var yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* Hero entrance fallback (the inline head script starts the animation) */
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.documentElement.classList.add("m-enter-done");
  } else {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        document.documentElement.classList.add("m-enter-done");
      });
    });
  }

  /* Accessible mobile drawer */
  (function () {
    var toggle = document.getElementById("menu-toggle");
    var drawer = document.getElementById("mobile-drawer");
    if (!toggle || !drawer) return;

    function setDrawer(open) {
      drawer.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
      toggle.textContent = open ? "Close" : "Menu";
    }

    toggle.addEventListener("click", function () {
      setDrawer(drawer.hidden);
    });

    drawer.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        setDrawer(false);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !drawer.hidden) {
        setDrawer(false);
        toggle.focus();
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 768 && !drawer.hidden) setDrawer(false);
    });
  })();

  /* Workflow diagram — reuse the existing AutoFlow diagram engine.
     Bowtie: many document sources into one controlled pipeline, then out to
     the approval queue, the ledger draft and the exception log. */
  var diagramEl = document.getElementById("finance-dg");
  if (diagramEl) {
    var FINANCE_SPEC = {
      layout: "bowtie",
      size: "card",
      alt:
        "Finance documents from email, Drive and expense forms enter an n8n finance workflow. The workflow extracts and checks each document, then sends clean items to an approval queue and ledger draft, while exceptions go to a review log.",
      sources: [
        { label: "Invoice inbox", icon: "ui:mail", sub: "Email + PDFs", cap: true },
        { label: "Drive folders", icon: "google-drive", sub: "Bills + statements", cap: true },
        { label: "Expense forms", icon: "ui:file-text", sub: "Receipts + claims", cap: true }
      ],
      core: {
        label: "n8n finance workflow",
        icon: "n8n",
        sub: "Extract + check"
      },
      targets: [
        { label: "Approval queue", icon: "ui:user-check", sub: "Human sign-off", done: true, cap: true },
        { label: "Ledger draft", icon: "quickbooks", sub: "Staged record", done: true, cap: true },
        { label: "Exception log", icon: "ui:inbox", sub: "Flagged for review", done: true, cap: true }
      ]
    };

    function scheduleDiagram() {
      if ("requestIdleCallback" in window) {
        window.requestIdleCallback(mountDiagram, { timeout: 1200 });
      } else {
        window.setTimeout(mountDiagram, 120);
      }
    }

    function mountDiagram() {
      import("/assets/diagrams/diagram.js")
        .then(function (module) {
          var dg = module.default || module;
          if (typeof dg.mount !== "function") return;
          dg.mount(diagramEl, FINANCE_SPEC);
        })
        .catch(function (error) {
          // The diagram is decorative; the surrounding copy carries the meaning.
          console.error("AutoFlow diagram failed to load:", error);
          diagramEl.hidden = true;
          var frame = diagramEl.closest(".dg-frame");
          if (frame) frame.hidden = true;
        });
    }

    /* Keep the diagram's layout work off the critical path: paint the copy first. */
    if (document.readyState === "complete") {
      scheduleDiagram();
    } else {
      window.addEventListener("load", scheduleDiagram, { once: true });
    }
  }
})();

/* Open a folded section when a link or the address bar points at it */
(function () {
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    var el = document.getElementById(id);
    if (!el) return;
    var fold = el.matches("details.fold") ? el : (el.querySelector("details.fold") || el.closest("details.fold"));
    if (fold && !fold.open) {
      fold.open = true;
      el.scrollIntoView();
    }
  }
  window.addEventListener("hashchange", openTarget);
  openTarget();
})();
