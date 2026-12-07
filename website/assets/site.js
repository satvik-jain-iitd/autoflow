/*
  AutoFlow website. Shared behaviour for every page.
  Vanilla JS, loaded with `defer`. Every page works with this file switched off.
*/
(function () {
  "use strict";

  /* Where "Chat with us" links go. Leave empty until the WhatsApp or Telegram
     bot has a public link; the links stay hidden while this is empty. */
  var CHAT_URL = "";

  document.documentElement.classList.add("js");

  /* Footer year, with a static fallback in the HTML */
  var yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* Mobile menu */
  var toggle = document.getElementById("menu-toggle");
  var drawer = document.getElementById("mobile-drawer");
  if (toggle && drawer) {
    var setDrawer = function (open) {
      drawer.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
      toggle.textContent = open ? "Close" : "Menu";
    };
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
      if (window.innerWidth > 960 && !drawer.hidden) setDrawer(false);
    });
  }

  /* Pillar pages: bring the current stop into view on a narrow screen */
  var current = document.querySelector('.stops-nav a[aria-current="page"]');
  if (current) {
    var rail = current.closest("ol");
    if (rail && rail.scrollWidth > rail.clientWidth) {
      var box = current.getBoundingClientRect();
      var railBox = rail.getBoundingClientRect();
      rail.scrollLeft += box.left - railBox.left - (railBox.width - box.width) / 2;
    }
  }

  /* Chat links appear only once a real link exists */
  if (CHAT_URL) {
    document.querySelectorAll("[data-chat-link]").forEach(function (link) {
      link.setAttribute("href", CHAT_URL);
      link.hidden = false;
    });
  }
})();
