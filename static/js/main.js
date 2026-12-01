/* Campus Event & Workshop Portal — lightweight UI behaviour (no dependencies besides Bootstrap). */
(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Sticky nav shadow ---------- */
  var nav = document.getElementById("siteNav");
  if (nav) {
    var onScroll = function () { nav.classList.toggle("scrolled", window.scrollY > 16); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* ---------- Scroll reveal ---------- */
  var revealEls = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); revealObserver.unobserve(entry.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    revealEls.forEach(function (el) { revealObserver.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---------- Animated counters ---------- */
  function animateCount(el) {
    var target = parseInt(el.getAttribute("data-count"), 10) || 0;
    if (reduceMotion || target === 0) { el.textContent = target.toLocaleString(); return; }
    var duration = 1300, start = null;
    function step(ts) {
      if (start === null) start = ts;
      var progress = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = Math.round(target * eased).toLocaleString();
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  var counters = document.querySelectorAll("[data-count]");
  if ("IntersectionObserver" in window) {
    var counterObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { animateCount(entry.target); counterObserver.unobserve(entry.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (el) { counterObserver.observe(el); });
  } else {
    counters.forEach(animateCount);
  }

  /* ---------- Countdown to next session ---------- */
  document.querySelectorAll("[data-countdown]").forEach(function (box) {
    var target = new Date(box.getAttribute("data-countdown")).getTime();
    if (isNaN(target)) return;
    function set(unit, value) { var n = box.querySelector('[data-unit="' + unit + '"]'); if (n) n.textContent = value; }
    function tick() {
      var diff = Math.max(0, target - Date.now());
      set("d", Math.floor(diff / 86400000));
      set("h", Math.floor(diff % 86400000 / 3600000));
      set("m", Math.floor(diff % 3600000 / 60000));
      set("s", Math.floor(diff % 60000 / 1000));
    }
    tick();
    setInterval(tick, 1000);
  });

  /* ---------- Toasts ---------- */
  document.querySelectorAll(".portal-toast").forEach(function (el) {
    if (window.bootstrap && bootstrap.Toast) { new bootstrap.Toast(el).show(); } else { el.classList.add("show"); }
  });

  /* ---------- Top progress bar on navigation ---------- */
  var topbar = document.getElementById("topbar");
  function startProgress() { if (topbar && !reduceMotion) { topbar.classList.add("run"); } }
  document.addEventListener("click", function (event) {
    var link = event.target.closest("a[href]");
    if (!link || link.target === "_blank" || event.metaKey || event.ctrlKey) return;
    var href = link.getAttribute("href");
    if (href && href.charAt(0) !== "#" && link.origin === window.location.origin) startProgress();
  });
  window.addEventListener("pageshow", function () {
    if (topbar) topbar.classList.remove("run");
    document.querySelectorAll(".btn.is-loading").forEach(resetButton);
  });

  /* ---------- Client-side form validation ---------- */
  var MESSAGES = {
    valueMissing: "This field is required.",
    typeMismatch: "Please enter a valid value.",
    tooShort: "This is too short.",
    rangeUnderflow: "This value is too small.",
    rangeOverflow: "This value is too large.",
    patternMismatch: "Please match the requested format."
  };

  function feedbackFor(input) {
    var wrapper = input.closest(".mb-3") || input.parentElement;
    return wrapper.querySelector(".invalid-feedback");
  }

  function customCheck(input) {
    input.setCustomValidity("");
    var value = input.value;

    if (input.type === "email" && value && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value)) {
      return "Enter a valid email address, like name@example.com.";
    }
    if (input.type === "number" && value !== "") {
      var n = Number(value);
      if (!Number.isInteger(n) || n < 1) return "Enter a positive whole number.";
    }
    if (input.type === "date" && value) {
      var min = input.getAttribute("min");
      if (isNaN(Date.parse(value))) return "Enter a valid date.";
      if (min && value < min) return "Choose a date on or after " + min + ".";
    }
    var after = input.getAttribute("data-after");
    if (after && value) {
      var startInput = document.getElementById(after);
      if (startInput && startInput.value && value <= startInput.value) return "End time must be later than start time.";
    }
    var match = input.getAttribute("data-match");
    if (match && value) {
      var other = document.getElementById(match);
      if (other && other.value !== value) return "The two passwords do not match.";
    }
    if (input.type === "file" && input.files && input.files.length) {
      var file = input.files[0];
      var allowed = (input.getAttribute("data-allowed") || "").split(",");
      var ext = file.name.split(".").pop().toLowerCase();
      if (allowed[0] && allowed.indexOf(ext) === -1) return "Unsupported file type. Use JPG, JPEG, PNG or WEBP.";
      var max = parseInt(input.getAttribute("data-max-size"), 10);
      if (max && file.size > max) return "This image is larger than 2 MB. Choose a smaller one.";
    }
    if (input.hasAttribute("minlength") && value && value.trim().length < parseInt(input.getAttribute("minlength"), 10)) {
      return "Please enter at least " + input.getAttribute("minlength") + " characters.";
    }
    return "";
  }

  function validateField(input, showValid) {
    if (input.type === "hidden" || input.disabled) return true;
    var custom = customCheck(input);
    if (custom) input.setCustomValidity(custom);
    var ok = input.checkValidity();
    var fb = feedbackFor(input);
    input.classList.toggle("is-invalid", !ok);
    input.classList.toggle("is-valid", ok && showValid && input.value !== "");
    if (!ok && fb) {
      var message = custom || input.validationMessage;
      for (var key in MESSAGES) { if (input.validity[key] && !custom && key !== "customError") { message = (key === "valueMissing" || key === "typeMismatch") ? MESSAGES[key] : input.validationMessage; break; } }
      fb.textContent = message;
    }
    return ok;
  }

  document.querySelectorAll("form.needs-validation").forEach(function (form) {
    var fields = form.querySelectorAll("input, select, textarea");
    fields.forEach(function (input) {
      var evt = input.type === "file" || input.tagName === "SELECT" ? "change" : "input";
      input.addEventListener(evt, function () {
        if (input.classList.contains("is-invalid") || input.value !== "") validateField(input, true);
        // re-check dependent fields
        fields.forEach(function (other) {
          if (other !== input && (other.getAttribute("data-after") === input.id || other.getAttribute("data-match") === input.id) && other.value) validateField(other, true);
        });
      });
      input.addEventListener("blur", function () { if (input.value !== "") validateField(input, true); });
    });

    form.addEventListener("submit", function (event) {
      var firstBad = null;
      fields.forEach(function (input) { if (!validateField(input, false) && !firstBad) firstBad = input; });
      if (firstBad) {
        event.preventDefault();
        event.stopImmediatePropagation();
        firstBad.focus({ preventScroll: false });
        firstBad.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
        form.classList.remove("shake"); void form.offsetWidth; if (!reduceMotion) form.classList.add("shake");
      }
    }, true);
  });

  /* ---------- Photo preview ---------- */
  var photoInput = document.querySelector('input[type="file"][name="photo"]');
  var preview = document.getElementById("photoPreview");
  if (photoInput && preview) {
    photoInput.addEventListener("change", function () {
      var file = photoInput.files && photoInput.files[0];
      if (file && photoInput.checkValidity() && /^image\//.test(file.type)) {
        preview.src = URL.createObjectURL(file);
        preview.classList.remove("d-none");
        var current = document.querySelector(".photo-current .avatar:not(#photoPreview)");
        if (current) current.classList.add("d-none");
      } else {
        preview.classList.add("d-none");
        var cur = document.querySelector(".photo-current .avatar:not(#photoPreview)");
        if (cur) cur.classList.remove("d-none");
      }
    });
  }

  /* ---------- Loading state on submit ---------- */
  function resetButton(btn) {
    btn.classList.remove("is-loading");
    btn.disabled = false;
    var spinner = btn.querySelector(".spinner-border");
    if (spinner) spinner.remove();
  }
  document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (event.defaultPrevented) return;
      var btn = form.querySelector('button[type="submit"]');
      if (!btn) return;
      startProgress();
      // Delay disabling so the browser still includes the form in the submission.
      setTimeout(function () {
        btn.classList.add("is-loading");
        btn.disabled = true;
        var spinner = document.createElement("span");
        spinner.className = "spinner-border spinner-border-sm";
        spinner.setAttribute("role", "status");
        spinner.setAttribute("aria-hidden", "true");
        btn.insertBefore(spinner, btn.firstChild);
      }, 0);
    });
  });
})();
