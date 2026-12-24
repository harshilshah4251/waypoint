(function () {
  "use strict";
  var KEY = "waypoint.quiz.v1";

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; }
  }
  function save(data) {
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* private mode: skip */ }
  }

  // Dark or light mode. The head script sets the first value.
  var themeBtn = document.querySelector(".theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("waypoint.theme", next); } catch (e) { /* private mode: skip */ }
    });
  }

  // Narrow-screen sidebar.
  var btn = document.querySelector(".side-toggle");
  var nav = document.getElementById("sidebar");
  if (btn && nav) {
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      btn.textContent = open ? "Menu" : "Close";
      nav.classList.toggle("open", !open);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) { btn.click(); btn.focus(); }
    });
  }

  // Highlight the current section in the outline.
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc a"));
  if (tocLinks.length && "IntersectionObserver" in window) {
    var byId = {};
    tocLinks.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          tocLinks.forEach(function (a) { a.classList.remove("active"); });
          var a = byId[en.target.id]; if (a) a.classList.add("active");
        }
      });
    }, { rootMargin: "-80px 0px -70% 0px" });
    Object.keys(byId).forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
  }

  // Formulas.
  window.addEventListener("load", function () {
    if (window.renderMathInElement) {
      window.renderMathInElement(document.body, {
        delimiters: [{ left: "$$", right: "$$", display: true }, { left: "$", right: "$", display: false }],
        ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code"],
        throwOnError: false
      });
    }
  });

  // Quiz.
  var quiz = document.querySelector(".quiz");
  if (quiz) {
    var slug = quiz.getAttribute("data-module");
    var qs = Array.prototype.slice.call(quiz.querySelectorAll(".q"));
    var scoreEl = quiz.querySelector(".quiz-score");
    var store = load();
    var mine = store[slug] || { answered: {} };

    function render() {
      var done = Object.keys(mine.answered).length;
      var right = Object.keys(mine.answered).filter(function (k) { return mine.answered[k]; }).length;
      scoreEl.textContent = done ? right + " of " + qs.length + " right" + (done < qs.length ? ", " + (qs.length - done) + " to go" : "") : qs.length + " questions";
      mine.total = qs.length; mine.right = right; mine.done = done;
      store[slug] = mine; save(store);
    }

    qs.forEach(function (q, i) {
      var check = q.querySelector(".q-check");
      var fb = q.querySelector(".q-feedback");
      var why = q.querySelector(".q-why");
      var answer = q.getAttribute("data-answer");
      q.addEventListener("change", function () {
        check.disabled = false;
        q.classList.remove("is-right", "is-wrong");
        fb.hidden = true; why.hidden = true;
      });
      check.addEventListener("click", function () {
        var picked = q.querySelector("input:checked");
        if (!picked) return;
        var ok = picked.value === answer;
        q.classList.toggle("is-right", ok);
        q.classList.toggle("is-wrong", !ok);
        Array.prototype.forEach.call(q.querySelectorAll(".choice"), function (c) {
          var inp = c.querySelector("input");
          c.classList.toggle("correct", inp.value === answer);
          c.classList.toggle("picked-wrong", inp.checked && !ok);
        });
        fb.textContent = ok ? "Right." : "Not quite. The right answer is marked.";
        fb.hidden = false; why.hidden = false;
        if (!(String(i) in mine.answered)) { mine.answered[String(i)] = ok; }
        render();
      });
    });
    render();
  }

  // Ask Gemini: copy the prompt too, since Gemini may not fill its box from the link.
  Array.prototype.forEach.call(document.querySelectorAll(".ask-copy"), function (a) {
    a.addEventListener("click", function () {
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(a.getAttribute("data-prompt")).then(function () {
        var t = document.createElement("div");
        t.className = "toast"; t.setAttribute("role", "status");
        t.textContent = "Prompt copied. If Gemini's box is empty, paste it there.";
        document.body.appendChild(t);
        setTimeout(function () { t.classList.add("gone"); }, 3200);
        setTimeout(function () { t.remove(); }, 3600);
      }, function () {});
    });
  });

  // Lesson completion, kept in this browser only (localStorage).
  var PKEY = "waypoint.progress.v1";
  function loadDone() { try { return JSON.parse(localStorage.getItem(PKEY)) || {}; } catch (e) { return {}; } }
  function saveDone(d) { try { localStorage.setItem(PKEY, JSON.stringify(d)); } catch (e) { /* storage off */ } }
  var done = loadDone();

  function countUnder(prefix) {
    var n = 0;
    Object.keys(done).forEach(function (k) { if (k.indexOf(prefix + "/") === 0) n++; });
    return n;
  }
  function paintBar(el, n, total) {
    var bar = el.querySelector(".progress i");
    var txt = el.querySelector(".ptext");
    var pct = total ? Math.round(100 * n / total) : 0;
    if (bar) bar.style.width = pct + "%";
    if (txt) txt.textContent = n ? n + " of " + total + " done" : (txt.getAttribute("data-empty") || txt.textContent);
    el.classList.toggle("is-started", n > 0 && n < total);
    el.classList.toggle("is-done", total > 0 && n >= total);
  }
  function paint() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-lesson]"), function (el) {
      if (el.classList.contains("mark-done")) return;
      el.classList.toggle("is-done", !!done[el.getAttribute("data-lesson")]);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-progress-module]"), function (el) {
      paintBar(el, countUnder(el.getAttribute("data-progress-module")), +el.getAttribute("data-total"));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-progress-course]"), function (el) {
      var n = countUnder(el.getAttribute("data-progress-course")), total = +el.getAttribute("data-total");
      if (el.classList.contains("side-count")) {
        el.textContent = n ? n + " / " + total + " done" : el.getAttribute("data-default");
        return;
      }
      paintBar(el, n, total);
    });
    Array.prototype.forEach.call(document.querySelectorAll(".mark-done"), function (b) {
      var on = !!done[b.getAttribute("data-lesson")];
      b.setAttribute("aria-pressed", String(on));
      b.textContent = on ? "Done \u2713" : "Mark as done";
      b.classList.toggle("is-on", on);
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll(".ptext"), function (t) { t.setAttribute("data-empty", t.textContent); });
  Array.prototype.forEach.call(document.querySelectorAll(".mark-done"), function (b) {
    b.addEventListener("click", function () {
      var k = b.getAttribute("data-lesson");
      if (done[k]) delete done[k]; else done[k] = new Date().toISOString().slice(0, 10);
      saveDone(done); paint();
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll(".progress-reset"), function (b) {
    b.addEventListener("click", function () {
      var c = b.closest("[data-progress-course]").getAttribute("data-progress-course");
      if (!window.confirm("Clear your progress for this course? This only affects this browser.")) return;
      Object.keys(done).forEach(function (k) { if (k.indexOf(c + "/") === 0) delete done[k]; });
      saveDone(done); paint();
    });
  });
  window.addEventListener("storage", function (e) { if (e.key === PKEY) { done = loadDone(); paint(); } });
  paint();
})();
