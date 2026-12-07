/*
  AutoFlow brief builder (the /brief/ page).
  Validates the form, builds a plain-text brief, copies it or opens an email draft.
  Nothing is sent to a server from this page.
*/
(function () {
  "use strict";

  var form = document.getElementById("contact-form");
  if (!form) return;
  var nameInput = document.getElementById("f-name");
  var emailInput = document.getElementById("f-email");
  var companyInput = document.getElementById("f-company");
  var verticalInput = document.getElementById("f-vertical");
  var challengeInput = document.getElementById("f-challenge");
  var statusText = document.querySelector("#form-status span:last-child") || document.getElementById("form-status");
  var previewBox = document.getElementById("brief-preview");
  var previewText = document.getElementById("brief-text");
  var emailDraftBtn = document.getElementById("email-draft-btn");
  var copyAgainBtn = document.getElementById("copy-again-btn");
  var mailtoLink = document.getElementById("mailto-link");

  /* Pre-select the area when a page links here with ?area=Sales */
  try {
    var area = new URLSearchParams(window.location.search).get("area");
    if (area && verticalInput) {
      Array.prototype.forEach.call(verticalInput.options, function (option) {
        if (option.value.toLowerCase() === area.toLowerCase()) verticalInput.value = option.value;
      });
    }
  } catch (_) {
    /* Older browsers: the visitor picks the area by hand. */
  }

  function setError(input, errId, msg) {
    var errEl = document.getElementById(errId);
    if (errEl) errEl.textContent = msg;
    input.setAttribute("aria-invalid", msg ? "true" : "false");
  }

  /* moveFocus is true on submit, false while the visitor is typing a correction */
  function validateForm(moveFocus) {
    var valid = true;
    var nameVal = nameInput.value.trim();
    var emailVal = emailInput.value.trim();
    var challengeVal = challengeInput.value.trim();

    if (!nameVal) {
      setError(nameInput, "err-name", "Enter your name so we know who to reply to.");
      valid = false;
    } else {
      setError(nameInput, "err-name", "");
    }

    if (!emailVal || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailVal)) {
      setError(emailInput, "err-email", "Enter a valid work email address, for example name@company.com.");
      valid = false;
    } else {
      setError(emailInput, "err-email", "");
    }

    if (!challengeVal) {
      setError(challengeInput, "err-challenge", "Describe the job or the tools you want to connect before creating the brief.");
      valid = false;
    } else {
      setError(challengeInput, "err-challenge", "");
    }

    if (!valid && moveFocus) {
      var firstBad = form.querySelector('[aria-invalid="true"]');
      if (firstBad) firstBad.focus();
    }
    return valid;
  }

  function buildBrief() {
    return [
      "AUTOFLOW PROJECT BRIEF",
      "Name: " + nameInput.value.trim(),
      "Work email: " + emailInput.value.trim(),
      "Company / team: " + (companyInput.value.trim() || "Not provided"),
      "Focus area: " + (verticalInput.value || "General workflow automation"),
      "Workflow details:",
      challengeInput.value.trim()
    ].join("\n");
  }

  function syncPreview(brief) {
    previewText.textContent = brief;
    previewBox.hidden = false;
    var subject = encodeURIComponent("AutoFlow Project Brief - " + (companyInput.value.trim() || nameInput.value.trim()));
    var body = encodeURIComponent(brief);
    mailtoLink.href = "mailto:?subject=" + subject + "&body=" + body;
  }

  async function copyBrief(brief) {
    try {
      await navigator.clipboard.writeText(brief);
      statusText.textContent = "Project brief copied to your clipboard. Paste it into an email or message to AutoFlow.";
      return true;
    } catch (_) {
      statusText.textContent = "Automatic copying was blocked by your browser. Use Launch email app or copy the brief shown below.";
      return false;
    }
  }

  [nameInput, emailInput, challengeInput].forEach(function (el) {
    el.addEventListener("input", function () {
      if (el.getAttribute("aria-invalid") === "true") validateForm(false);
    });
  });

  function getInvalidFieldNames() {
    var invalid = [];
    if (nameInput.getAttribute("aria-invalid") === "true") invalid.push("name");
    if (emailInput.getAttribute("aria-invalid") === "true") invalid.push("email");
    if (challengeInput.getAttribute("aria-invalid") === "true") invalid.push("challenge");
    return invalid;
  }

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    if (!validateForm(true)) {
      window.dispatchEvent(new CustomEvent("autoflow:brief-validation-failed", {
        detail: { attemptedAction: "clipboard", invalidFields: getInvalidFieldNames() }
      }));
      return;
    }
    var brief = buildBrief();
    syncPreview(brief);
    var copied = await copyBrief(brief);
    window.dispatchEvent(new CustomEvent("autoflow:brief-completed", {
      detail: {
        deliveryMethod: "clipboard",
        focusArea: verticalInput.value || "not_selected",
        clipboardCopied: copied
      }
    }));
  });

  emailDraftBtn.addEventListener("click", function () {
    if (!validateForm(true)) {
      window.dispatchEvent(new CustomEvent("autoflow:brief-validation-failed", {
        detail: { attemptedAction: "email_draft", invalidFields: getInvalidFieldNames() }
      }));
      return;
    }
    var brief = buildBrief();
    syncPreview(brief);
    statusText.textContent = "Email draft ready. Review the brief in your email app before sending.";
    window.dispatchEvent(new CustomEvent("autoflow:brief-completed", {
      detail: {
        deliveryMethod: "email_draft",
        focusArea: verticalInput.value || "not_selected",
        clipboardCopied: false
      }
    }));
    window.location.href = mailtoLink.href;
  });

  copyAgainBtn.addEventListener("click", async function () {
    var brief = previewText.textContent;
    if (!brief) return;
    var ok = await copyBrief(brief);
    window.dispatchEvent(new CustomEvent("autoflow:brief-followup", {
      detail: {
        action: "copy_again",
        focusArea: verticalInput.value || "not_selected",
        clipboardCopied: ok
      }
    }));
    if (ok) {
      copyAgainBtn.textContent = "Copied";
      setTimeout(function () { copyAgainBtn.textContent = "Copy brief again"; }, 1800);
    }
  });

  mailtoLink.addEventListener("click", function () {
    window.dispatchEvent(new CustomEvent("autoflow:brief-followup", {
      detail: {
        action: "launch_email_app",
        focusArea: verticalInput.value || "not_selected"
      }
    }));
  });
})();
