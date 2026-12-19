// Keyboard users: a "Skip to content" link as the first focusable element on every page.
(function () {
  function add() {
    if (document.getElementById("ox-skip-link")) return;
    var target = document.getElementById("content-area") || document.getElementById("content");
    if (!target) return;
    if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
    var a = document.createElement("a");
    a.id = "ox-skip-link";
    a.href = "#" + target.id;
    a.textContent = "Skip to content";
    a.addEventListener("click", function (e) {
      e.preventDefault();
      var t = document.getElementById("content-area") || document.getElementById("content");
      if (t) { t.setAttribute("tabindex", "-1"); t.focus(); t.scrollIntoView(); }
    });
    document.body.insertBefore(a, document.body.firstChild);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", add); else add();
  new MutationObserver(add).observe(document.documentElement, { childList: true, subtree: true });
})();
