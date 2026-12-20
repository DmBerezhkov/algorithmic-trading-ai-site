/* Theme switch and mobile menu, shared by every page. */
(function () {
  "use strict";
  var root = document.documentElement, KEY = "atai-theme";
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function label(t) {
    var b = document.getElementById("themeBtn");
    if (!b) return;
    var s = t === "dark" ? (b.getAttribute("data-to-light") || "Switch to light theme") : (b.getAttribute("data-to-dark") || "Switch to dark theme");
    b.setAttribute("aria-label", s); b.title = s;
  }
  function apply(t, store) {
    root.dataset.theme = t;
    if (store) { try { localStorage.setItem(KEY, t); } catch (e) { /* ignore */ } }
    label(t);
    try { window.dispatchEvent(new CustomEvent("themechange", { detail: t })); } catch (e) { /* ignore */ }
  }
  apply(saved() || root.dataset.theme || (media && media.matches ? "dark" : "light"), false);
  if (media && media.addEventListener) {
    media.addEventListener("change", function (e) { if (!saved()) apply(e.matches ? "dark" : "light", false); });
  }
  var themeBtn = document.getElementById("themeBtn");
  if (themeBtn) themeBtn.addEventListener("click", function () { apply(root.dataset.theme === "dark" ? "light" : "dark", true); });

  var menu = document.getElementById("menuBtn"), nav = document.getElementById("topnav");
  if (menu && nav) {
    var open = function (on) { nav.toggleAttribute("data-open", on); menu.setAttribute("aria-expanded", String(on)); };
    menu.addEventListener("click", function (e) { e.stopPropagation(); open(!nav.hasAttribute("data-open")); });
    document.addEventListener("click", function (e) { if (!nav.contains(e.target)) open(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && nav.hasAttribute("data-open")) { open(false); menu.focus(); } });
  }
})();
