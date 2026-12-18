// Motion intro, once per browser session: the header X mark turns and settles on the
// first page a visitor opens, and never again while they move around the docs.
// The keyframes start and end at the resting X, so the late-loading script cannot cause a flash.
// It is skipped (without using up the session) when the tab is hidden or the script arrives
// late, so the mark never moves after the reader has started on the page.
// A temporary <style> element is used because the app rewrites <html>'s class list on hydration.
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (document.visibilityState !== "visible") return;
  if (window.performance && performance.now() > 1200) return;
  try {
    if (sessionStorage.getItem("ox-intro-played")) return;
    sessionStorage.setItem("ox-intro-played", "1");
  } catch (e) {
    return;
  }
  var style = document.createElement("style");
  style.id = "ox-intro";
  style.textContent =
    '[data-layout-item="page-header"]::after{animation:ox-x-settle 700ms cubic-bezier(0.16,1,0.3,1)}';
  document.head.appendChild(style);
  setTimeout(function () { style.remove(); }, 1800);
})();
