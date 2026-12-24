/* Code editor: a textarea laid over a syntax-highlighted copy, with line numbers. */
(function () {
  "use strict";
  function highlight(src) {
    if (window.hljs) return window.hljs.highlight(src, { language: "python", ignoreIllegals: true }).value;
    return src.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  }

  function setup(cell) {
    var t = cell.querySelector("textarea");
    var code = cell.querySelector(".ed-hl code");
    var gutter = cell.querySelector(".ed-gutter");
    var state = cell.querySelector(".ed-state");
    var original = t.value;
    var lines = -1;

    function sync() {
      // A trailing newline needs a character after it, or the copy is one line short.
      code.innerHTML = highlight(t.value) + (t.value.slice(-1) === "\n" ? " " : "");
      var n = t.value.split("\n").length;
      if (n !== lines) {
        var html = "";
        for (var k = 1; k <= n; k++) html += "<span>" + k + "</span>";
        gutter.innerHTML = html;
        lines = n;
      }
      var edited = t.value !== original;
      cell.classList.toggle("is-edited", edited);
      state.textContent = edited ? "Edited" : "Original";
    }

    t.addEventListener("input", sync);
    cell.querySelector(".cell-reset").addEventListener("click", function () {
      t.value = original;
      t.dispatchEvent(new Event("input"));
      t.focus();
    });
    var copy = cell.querySelector(".cell-copy");
    copy.addEventListener("click", function () {
      var done = function () { copy.classList.add("copied"); setTimeout(function () { copy.classList.remove("copied"); }, 1200); };
      if (navigator.clipboard) navigator.clipboard.writeText(t.value).then(done, function () {});
    });
    cell._sync = sync;
    sync();
  }

  function init() { Array.prototype.forEach.call(document.querySelectorAll(".cell"), setup); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
