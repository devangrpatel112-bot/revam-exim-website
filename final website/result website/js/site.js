/* REVAM EXIM: mobile menu + enquiry form. No libraries, no network requests.
   The form does NOT send anything by itself: it opens the visitor's email app or WhatsApp
   with the message filled in. A server or form service is needed for direct submission. */
(function () {
  "use strict";
  var EMAIL = "revamexim2026@gmail.com";
  var WA = "918460602111";

  /* ---- Mobile menu ---- */
  var btn = document.querySelector(".menu-btn");
  var nav = document.getElementById("site-nav");
  if (btn && nav) {
    var label = btn.querySelector(".label");
    var setOpen = function (open) {
      nav.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      if (label) label.textContent = open ? "Close" : "Menu";
    };
    btn.addEventListener("click", function () {
      setOpen(btn.getAttribute("aria-expanded") !== "true");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") {
        setOpen(false);
        btn.focus();
      }
    });
    document.addEventListener("click", function (e) {
      if (!e.target.closest(".site-header")) setOpen(false);
    });
  }

  /* ---- Enquiry form ---- */
  var form = document.querySelector("form[data-enquiry]");
  if (!form) return;
  form.setAttribute("novalidate", "");

  var select = form.querySelector("#f-product");
  try {
    var wanted = new URLSearchParams(window.location.search).get("product");
    if (wanted && select && select.querySelector('option[value="' + wanted.replace(/[^a-z0-9-]/g, "") + '"]')) {
      select.value = wanted;
    }
  } catch (err) { /* very old browser: leave the default */ }

  var rules = {
    "f-name": function (v) { return v ? "" : "Please enter your name."; },
    "f-email": function (v) {
      if (!v) return "Please enter your email address.";
      return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? "" : "Please enter a valid email address, for example name@company.com.";
    },
    "f-country": function (v) { return v ? "" : "Please enter the destination country."; },
    "f-product": function (v) { return v ? "" : "Please choose what you would like a quote for."; },
    "f-qty": function (v) { return v ? "" : "Please tell us the quantity you need."; }
  };

  var val = function (id) {
    var el = form.querySelector("#" + id);
    return el ? el.value.trim() : "";
  };

  var check = function (id) {
    var el = form.querySelector("#" + id);
    var msg = rules[id](val(id));
    var out = form.querySelector("#" + id + "-err");
    el.setAttribute("aria-invalid", msg ? "true" : "false");
    if (out) out.textContent = msg;
    return !msg;
  };

  Object.keys(rules).forEach(function (id) {
    var el = form.querySelector("#" + id);
    if (!el) return;
    el.addEventListener("blur", function () { if (el.value.trim() || el.getAttribute("aria-invalid")) check(id); });
    el.addEventListener("input", function () { if (el.getAttribute("aria-invalid") === "true") check(id); });
  });

  var lastVia = "email";
  form.querySelectorAll("button[data-via]").forEach(function (b) {
    b.addEventListener("click", function () { lastVia = b.getAttribute("data-via"); });
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var via = (e.submitter && e.submitter.getAttribute("data-via")) || lastVia;
    var status = form.querySelector(".form-status");
    var firstBad = null;
    Object.keys(rules).forEach(function (id) {
      if (!check(id) && !firstBad) firstBad = form.querySelector("#" + id);
    });
    if (firstBad) {
      if (status) status.textContent = "Please correct the highlighted fields.";
      firstBad.focus();
      return;
    }

    var productName = select ? select.options[select.selectedIndex].text : "";
    var lines = [
      "Name: " + val("f-name"),
      "Company: " + (val("f-company") || "-"),
      "Email: " + val("f-email"),
      "Destination country: " + val("f-country"),
      (form.querySelector('label[for="f-product"]') || {textContent: "Product"}).textContent + ": " + productName,
      "Quantity needed: " + val("f-qty")
    ];
    var msg = val("f-msg");
    if (msg) lines.push("", "Message:", msg);
    var body = lines.join("\n");

    if (via === "whatsapp") {
      var url = "https://wa.me/" + WA + "?text=" + encodeURIComponent("Hello REVAM EXIM, I would like a quote.\n\n" + body);
      var win = window.open(url, "_blank", "noopener");
      if (!win) window.location.href = url;
      if (status) status.textContent = "WhatsApp should now open with your enquiry typed in. Please press send in WhatsApp to deliver it.";
    } else {
      var subject = "Enquiry: " + productName + " (" + (val("f-company") || val("f-name")) + ")";
      window.location.href = "mailto:" + EMAIL + "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
      if (status) status.textContent = "Your email app should now open with your enquiry filled in. Please press send there. If nothing opened, write to " + EMAIL + ".";
    }
  });
})();
