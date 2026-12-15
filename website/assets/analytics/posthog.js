/*
  AutoFlow — Shared PostHog Web Analytics & Privacy-Safe Event Tracking
  Vanilla JS only. Loaded with `defer` on all pages.
  Never captures form text, names, emails, company names, or brief contents.
*/
(function () {
  "use strict";

  if (window.__AUTOFLOW_POSTHOG_INIT__) return;
  window.__AUTOFLOW_POSTHOG_INIT__ = true;

  var POSTHOG_KEY = "phc_vhwsRpbPooQDS8d4BR4hw3w6SQVeZ4Zwoo4KPBUMyZbG";
  var POSTHOG_HOST = "https://us.i.posthog.com";
  var POSTHOG_UI_HOST = "https://us.posthog.com";

  function getPageContext() {
    var metaType = document.querySelector('meta[name="page-type"]');
    var content = metaType ? metaType.getAttribute("content") : "";
    var path = window.location.pathname || "/";
    var slug = path.replace(/^\/+|\/+$/g, "") || null;
    var pageType = content === "service" ? "service_page" : (content === "experience" ? "experience_page" : "homepage");
    return {
      page_type: pageType,
      service_slug: slug
    };
  }

  function safeTrack(eventName, props) {
    try {
      if (!window.posthog || typeof window.posthog.capture !== "function") return;
      window.posthog.capture(eventName, props || {});
    } catch (_) {
      /* Analytics errors must never interrupt site functionality. */
    }
  }

  /* 1. Official PostHog Web SDK snippet with fail-safe guards */
  try {
    (function (t, e) {
      var o, n, p, r;
      if (e.__SV) return;
      window.posthog = e;
      e._i = [];
      e.init = function (i, s, a) {
        function g(target, method) {
          var parts = method.split(".");
          if (parts.length === 2) {
            target = target[parts[0]];
            method = parts[1];
          }
          target[method] = function () {
            target.push([method].concat(Array.prototype.slice.call(arguments, 0)));
          };
        }
        p = t.createElement("script");
        p.type = "text/javascript";
        p.crossOrigin = "anonymous";
        p.async = true;
        p.src = s.api_host.replace(".i.posthog.com", "-assets.i.posthog.com") + "/static/array.js";
        p.onerror = function () {};
        r = t.getElementsByTagName("script")[0];
        r.parentNode.insertBefore(p, r);

        var u = e;
        if (typeof a !== "undefined") {
          u = e[a] = [];
        } else {
          a = "posthog";
        }
        u.people = u.people || [];
        u.toString = function (noStub) {
          var name = "posthog";
          if (a !== "posthog") name += "." + a;
          if (!noStub) name += " (stub)";
          return name;
        };
        u.people.toString = function () {
          return u.toString(1) + ".people (stub)";
        };
        o = (
          "init capture register register_once register_for_session unregister " +
          "opt_out_capturing has_opted_out_capturing opt_in_capturing reset " +
          "isFeatureEnabled onFeatureFlags getFeatureFlag getFeatureFlagPayload " +
          "reloadFeatureFlags group updateEarlyAccessFeatureEnrollment " +
          "getEarlyAccessFeatures getActiveMatchingSurveys getSurveys " +
          "getNextSurveyStep onSessionId setPersonProperties"
        ).split(" ");
        for (n = 0; n < o.length; n++) {
          g(u, o[n]);
        }
        e._i.push([i, s, a]);
      };
      e.__SV = 1;
    })(document, window.posthog || []);

    if (!(window.posthog && window.posthog.__loaded)) {
      window.posthog.init(POSTHOG_KEY, {
        api_host: POSTHOG_HOST,
        ui_host: POSTHOG_UI_HOST,
        person_profiles: "identified_only",
        capture_pageview: true,
        autocapture: false,
        disable_session_recording: true,
        enable_heatmaps: false,
        respect_dnt: true,
        persistence: "memory"
      });
      window.posthog.register(getPageContext());
    }
  } catch (_) {
    /* Fail silently if browser policies block analytics setup. */
  }

  /* 2. CTA click tracking (single delegated listener prevents duplicates) */
  var CTA_RULES = [
    { selector: ".desktop-nav .nav-cta", id: "header_nav_cta" },
    { selector: ".mobile-actions .nav-cta", id: "mobile_header_cta" },
    { selector: ".mobile-drawer .drawer-cta", id: "mobile_drawer_cta" },
    { selector: ".hero-actions .button", id: "hero_primary_cta" },
    { selector: ".hero-actions .inline-link", id: "hero_secondary_cta" },
    { selector: ".route a", id: "hero_route_stop" },
    { selector: ".stop__link", id: "vertical_service_page_link" },
    { selector: ".stops-nav a", id: "pillar_stepper_link" },
    { selector: ".plan .inline-link", id: "pricing_plan_link" },
    { selector: ".related-card", id: "related_service_card" },
    { selector: ".cta-band .button", id: "bottom_cta_primary" },
    { selector: ".cta-band .inline-link", id: "bottom_cta_secondary" },
    { selector: "footer .footer-cta", id: "footer_contact_cta" }
  ];

  function matchCta(target) {
    if (!target || typeof target.closest !== "function") return null;
    for (var i = 0; i < CTA_RULES.length; i++) {
      var el = target.closest(CTA_RULES[i].selector);
      if (el) return { el: el, id: CTA_RULES[i].id };
    }
    return null;
  }

  function cleanText(str) {
    return String(str || "").replace(/[↗↓]/g, "").replace(/\s+/g, " ").trim();
  }

  function isBlockedCtaHref(href) {
    var trimmed = String(href || "").trim();
    return /^(mailto|tel|sms|javascript|data):/i.test(trimmed);
  }

  function sanitizeDestinationHref(href) {
    var trimmed = String(href || "").trim();
    if (!trimmed || isBlockedCtaHref(trimmed)) return "";
    /* Preserve path and #anchor while stripping any query string parameters. */
    var hashIdx = trimmed.indexOf("#");
    var hash = hashIdx >= 0 ? trimmed.slice(hashIdx) : "";
    var base = hashIdx >= 0 ? trimmed.slice(0, hashIdx) : trimmed;
    var queryIdx = base.indexOf("?");
    if (queryIdx >= 0) base = base.slice(0, queryIdx);
    return base + hash;
  }

  document.addEventListener("click", function (event) {
    var clickedAnchor = event.target && event.target.closest ? event.target.closest("a") : null;
    if (clickedAnchor && (clickedAnchor.id === "mailto-link" || isBlockedCtaHref(clickedAnchor.getAttribute("href")))) {
      return;
    }

    var hit = matchCta(event.target);
    if (!hit) return;

    var el = hit.el;
    var rawHref = el.getAttribute("href") || "";
    if (el.id === "mailto-link" || isBlockedCtaHref(rawHref)) return;

    var textEl = hit.id === "related_service_card" ? el.querySelector("b") : el;
    var props = {
      source_page: window.location.pathname || "/",
      cta_id: hit.id,
      cta_text: cleanText(textEl ? textEl.textContent : el.textContent),
      destination_href: sanitizeDestinationHref(rawHref)
    };

    if (el.hasAttribute("data-prefill")) {
      var prefill = el.getAttribute("data-prefill");
      if (prefill) props.prefill_vertical = prefill;
    }

    safeTrack("cta_clicked", props);
  });

  /* 3. Homepage 3-vertical tab selection */
  window.addEventListener("autoflow:vertical-change", function (event) {
    var detail = (event && event.detail) || {};
    if (!detail.panelId) return;
    var props = {
      vertical_id: detail.panelId,
      interaction_type: detail.interactionType || "click"
    };
    if (detail.verticalLabel) props.vertical_label = detail.verticalLabel;
    safeTrack("vertical_tab_selected", props);
  });

  /* 4. Brief builder interaction & outcomes (no PII ever collected) */
  var form = document.getElementById("contact-form");
  if (form) {
    var briefStarted = false;
    var verticalSelect = document.getElementById("f-vertical");

    function handleFirstInteraction(event) {
      if (briefStarted) return;
      var field = event.target;
      if (!field || !field.matches || !field.matches("input, select, textarea")) return;
      briefStarted = true;

      var props = {
        first_field: field.getAttribute("name") || field.id
      };
      if (verticalSelect && verticalSelect.value) {
        props.prefilled_vertical = verticalSelect.value;
      }
      safeTrack("brief_builder_started", props);

      form.removeEventListener("pointerdown", handleFirstInteraction);
      form.removeEventListener("keydown", handleFirstInteraction);
      form.removeEventListener("input", handleFirstInteraction);
      form.removeEventListener("change", handleFirstInteraction);
    }

    form.addEventListener("pointerdown", handleFirstInteraction);
    form.addEventListener("keydown", handleFirstInteraction);
    form.addEventListener("input", handleFirstInteraction);
    form.addEventListener("change", handleFirstInteraction);

    window.addEventListener("autoflow:brief-validation-failed", function (event) {
      var detail = (event && event.detail) || {};
      safeTrack("brief_builder_validation_failed", {
        attempted_action: detail.attemptedAction || "unknown",
        invalid_fields: Array.isArray(detail.invalidFields) ? detail.invalidFields : []
      });
    });

    window.addEventListener("autoflow:brief-completed", function (event) {
      var detail = (event && event.detail) || {};
      safeTrack("brief_builder_completed", {
        delivery_method: detail.deliveryMethod || "clipboard",
        focus_area: detail.focusArea || "not_selected",
        clipboard_copied: Boolean(detail.clipboardCopied)
      });
    });

    window.addEventListener("autoflow:brief-followup", function (event) {
      var detail = (event && event.detail) || {};
      var props = {
        action: detail.action || "unknown",
        focus_area: detail.focusArea || "not_selected"
      };
      if (typeof detail.clipboardCopied === "boolean") {
        props.clipboard_copied = detail.clipboardCopied;
      }
      safeTrack("brief_follow_up_action", props);
    });
  }
})();
