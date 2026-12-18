// Adds a notice to the API playground ("Try it"): its Send button calls the live API with the key
// the reader enters, so a test send reaches a real recipient. Mintlify loads every .js file in the
// repo root on every page.
(function () {
  var TEXT =
    "<strong>Send calls the live API.</strong> The request uses the key you enter here, so a message, " +
    "PIN or campaign you send reaches the real recipient. Use your own number while you try things out.";

  function isPlayground(dialog) {
    if (dialog.classList.contains("oxf")) return false; // the feedback panel
    return Array.prototype.some.call(dialog.querySelectorAll("button"), function (b) {
      return b.textContent.trim() === "Send";
    });
  }

  function addNotice(dialog) {
    if (dialog.querySelector(".ox-live-notice") || !isPlayground(dialog)) return;
    var send = Array.prototype.find.call(dialog.querySelectorAll("button"), function (b) {
      return b.textContent.trim() === "Send";
    });
    // Put the notice directly under the bar that holds the URL and the Send button.
    var bar = send.parentElement;
    while (bar.parentElement && bar.parentElement !== dialog && bar.parentElement.children.length < 2) {
      bar = bar.parentElement;
    }
    var note = document.createElement("p");
    note.className = "ox-live-notice";
    note.setAttribute("role", "note");
    note.innerHTML = TEXT;
    bar.insertAdjacentElement("afterend", note);
  }

  function scan() {
    document.querySelectorAll('[role="dialog"]').forEach(addNotice);
  }

  new MutationObserver(scan).observe(document.documentElement, { childList: true, subtree: true });
  scan();
})();
