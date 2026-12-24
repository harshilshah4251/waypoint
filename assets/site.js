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
    var syncTheme = function () {
      themeBtn.setAttribute("aria-pressed", String(document.documentElement.getAttribute("data-theme") === "dark"));
    };
    syncTheme();
    themeBtn.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      syncTheme();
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
    if (window.matchMedia) {
      var wide = window.matchMedia("(min-width: 901px)");
      var closeOnWide = function () { if (wide.matches && nav.classList.contains("open")) btn.click(); };
      if (wide.addEventListener) wide.addEventListener("change", closeOnWide); else if (wide.addListener) wide.addListener(closeOnWide);
    }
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
      scoreEl.textContent = done ? right + " of " + qs.length + " right" + (done < qs.length ? ", " + (qs.length - done) + " to go" : "") + ". Your first answer counts." : qs.length + " questions";
      mine.total = qs.length; mine.right = right; mine.done = done;
      store[slug] = mine; save(store);
    }

    function clearMarks(q) {
      q.classList.remove("is-right", "is-wrong");
      Array.prototype.forEach.call(q.querySelectorAll(".choice"), function (c) { c.classList.remove("correct", "picked-wrong"); });
      q.querySelector(".q-feedback").textContent = "";
      q.querySelector(".q-why").hidden = true;
    }
    function mark(q, ok) {
      var answer = q.getAttribute("data-answer");
      q.classList.toggle("is-right", ok);
      q.classList.toggle("is-wrong", !ok);
      Array.prototype.forEach.call(q.querySelectorAll(".choice"), function (c) {
        var inp = c.querySelector("input");
        c.classList.toggle("correct", inp.value === answer);
        c.classList.toggle("picked-wrong", inp.checked && !ok);
      });
      q.querySelector(".q-feedback").textContent = ok ? "Right." : "Not quite. The right answer is marked.";
      q.querySelector(".q-why").hidden = false;
    }

    qs.forEach(function (q, i) {
      var check = q.querySelector(".q-check");
      var retry = q.querySelector(".q-retry");
      var answer = q.getAttribute("data-answer");
      var saved = mine.picked && mine.picked[String(i)];
      if (saved !== undefined && saved !== null) {
        var inp = q.querySelector('input[value="' + saved + '"]');
        if (inp) { inp.checked = true; mark(q, saved === answer); retry.hidden = false; }
      }
      q.addEventListener("change", function () {
        check.disabled = false;
        clearMarks(q);
      });
      check.addEventListener("click", function () {
        var picked = q.querySelector("input:checked");
        if (!picked) return;
        var ok = picked.value === answer;
        mark(q, ok);
        if (!(String(i) in mine.answered)) { mine.answered[String(i)] = ok; }
        mine.picked = mine.picked || {};
        mine.picked[String(i)] = picked.value;
        retry.hidden = false;
        render();
      });
      // Try again clears the marks only. The score keeps the first answer.
      retry.addEventListener("click", function () {
        Array.prototype.forEach.call(q.querySelectorAll("input"), function (x) { x.checked = false; });
        clearMarks(q);
        check.disabled = true;
        retry.hidden = true;
        if (mine.picked) { delete mine.picked[String(i)]; render(); }
      });
    });
    render();
  }

  // Ask Gemini: copy the prompt too, since Gemini may not fill its box from the link.
  function toast(text) {
    var t = document.createElement("div");
    t.className = "toast"; t.setAttribute("role", "status");
    t.textContent = text;
    document.body.appendChild(t);
    setTimeout(function () { t.classList.add("gone"); }, 3200);
    setTimeout(function () { t.remove(); }, 3600);
  }
  Array.prototype.forEach.call(document.querySelectorAll(".ask-copy"), function (a) {
    a.addEventListener("click", function () {
      var prompt = a.getAttribute("data-prompt");
      var fail = function () { toast("Could not copy the prompt. Select the lesson text and paste it into Gemini."); };
      if (!navigator.clipboard) { fail(); return; }
      navigator.clipboard.writeText(prompt).then(function () {
        toast("Prompt copied. If Gemini's box is empty, paste it there.");
      }, fail);
    });
  });

  // My log: notes kept in this browser only.
  Array.prototype.forEach.call(document.querySelectorAll(".my-log textarea"), function (ta) {
    var k = "waypoint.notes.v1/" + ta.getAttribute("data-key");
    try { var v = localStorage.getItem(k); if (v) ta.value = v; } catch (e) { /* storage off */ }
    ta.addEventListener("input", function () {
      try { localStorage.setItem(k, ta.value); } catch (e) { /* storage off */ }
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
      saveDone(done);
      var qd = load();
      Object.keys(qd).forEach(function (k) { if (k.indexOf(c + "/") === 0) delete qd[k]; });
      save(qd);
      try {
        Object.keys(localStorage).forEach(function (k) { if (k.indexOf("waypoint.notes.v1/" + c + "/") === 0) localStorage.removeItem(k); });
      } catch (e) { /* storage off */ }
      paint();
    });
  });
  window.addEventListener("storage", function (e) { if (e.key === PKEY) { done = loadDone(); paint(); } });
  paint();
})();
