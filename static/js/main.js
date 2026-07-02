(function () {
  "use strict";

  // --- Theme toggle -------------------------------------------------------
  var root = document.documentElement;
  var stored = null;
  try { stored = window.localStorage.getItem("peershare-theme"); } catch (e) { /* storage unavailable */ }
  var prefersLight = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches;
  var initialTheme = stored || (prefersLight ? "light" : "dark");
  root.setAttribute("data-theme", initialTheme);

  function syncThemeIcons(theme) {
    var sun = document.getElementById("icon-sun");
    var moon = document.getElementById("icon-moon");
    if (!sun || !moon) return;
    sun.style.display = theme === "dark" ? "" : "none";
    moon.style.display = theme === "dark" ? "none" : "";
  }
  syncThemeIcons(initialTheme);

  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var current = root.getAttribute("data-theme");
      var next = current === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      syncThemeIcons(next);
      try { window.localStorage.setItem("peershare-theme", next); } catch (e) { /* ignore */ }
    });
  }

  // --- Mobile nav -----------------------------------------------------------
  var navToggle = document.getElementById("nav-toggle");
  var mobileNav = document.getElementById("site-nav-mobile");
  if (navToggle && mobileNav) {
    navToggle.addEventListener("click", function () {
      var isOpen = mobileNav.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // --- Dropzone ---------------------------------------------------------------
  window.initDropzone = function (dropzone, input, labelEl) {
    if (!dropzone || !input) return;

    function setLabel(text) {
      if (labelEl) labelEl.textContent = text;
    }

    input.addEventListener("change", function () {
      if (input.files && input.files.length) {
        setLabel(input.files[0].name);
      }
    });

    ["dragenter", "dragover"].forEach(function (evt) {
      dropzone.addEventListener(evt, function (e) {
        e.preventDefault();
        dropzone.classList.add("is-dragover");
      });
    });

    ["dragleave", "drop"].forEach(function (evt) {
      dropzone.addEventListener(evt, function (e) {
        e.preventDefault();
        dropzone.classList.remove("is-dragover");
      });
    });

    dropzone.addEventListener("drop", function (e) {
      var files = e.dataTransfer && e.dataTransfer.files;
      if (files && files.length) {
        input.files = files;
        setLabel(files[0].name);
      }
    });
  };

  // --- Submit spinner -----------------------------------------------------------
  window.initSubmitSpinner = function (form, button) {
    if (!form || !button) return;
    form.addEventListener("submit", function () {
      if (!form.checkValidity()) return;
      button.setAttribute("disabled", "disabled");
      var spinner = button.querySelector(".spinner");
      if (spinner) spinner.hidden = false;
    });
  };
})();
