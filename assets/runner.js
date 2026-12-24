/* Runs a lesson's code cells in the page with Pyodide (Python compiled to WebAssembly). */
(function () {
  "use strict";
  var PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
  var PYODIDE_SRI = "sha384-90so5tCKvl0xs9agU29IMKlAVzhfzFX7QO//YxQkRhJG58bBZrFN+2ZTRB026X5X";
  var cells = Array.prototype.slice.call(document.querySelectorAll(".cell"));
  var cfgEl = document.getElementById("py-config");
  if (!cells.length || !cfgEl) return;
  var cfg = JSON.parse(cfgEl.textContent);

  var statusEl = document.querySelector(".py-status");
  var runAllBtn = document.querySelector(".run-all");
  var resetBtn = document.querySelector(".py-reset");
  var ran = cells.map(function () { return false; });
  var py = null, loading = null, busy = false;

  var HELPER = [
    "import io, os, sys, types, base64, traceback, contextlib",
    "import matplotlib",
    "matplotlib.use('agg')",
    "import matplotlib.pyplot as plt",
    "# A small stand-in for IPython.display, which does not exist in the browser.",
    "_ipy = types.ModuleType('IPython'); _ipd = types.ModuleType('IPython.display')",
    "_ipd.display = lambda *a, **k: [print(x) for x in a]",
    "_ipd.HTML = _ipd.Markdown = _ipd.Image = lambda *a, **k: a[0] if a else ''",
    "_ipy.display = _ipd; _ipy.get_ipython = lambda: None",
    "sys.modules.setdefault('IPython', _ipy); sys.modules.setdefault('IPython.display', _ipd)",
    "# The browser build of numpy is 32-bit, so bincount refuses int64 input; cast it as desktop numpy would.",
    "try:",
    "    import numpy as _np",
    "    _wp_bincount = _np.bincount",
    "    def _wp_safe_bincount(x, weights=None, minlength=0):",
    "        return _wp_bincount(_np.asarray(x).astype(_np.intp), weights, minlength)",
    "    _np.bincount = _wp_safe_bincount",
    "except ImportError:",
    "    pass",
    "def _wp_new():",
    "    global _wp_ns",
    "    plt.close('all')",
    "    _wp_ns = {'__name__': '__main__'}",
    "_wp_new()",
    "def _wp_run(src):",
    "    out, figs, err = io.StringIO(), [], None",
    "    def _show(*a, **k):",
    "        for n in plt.get_fignums():",
    "            buf = io.BytesIO()",
    "            plt.figure(n).savefig(buf, format='png', dpi=100, bbox_inches='tight', facecolor='white')",
    "            figs.append(base64.b64encode(buf.getvalue()).decode())",
    "        plt.close('all')",
    "    plt.show = _show",
    "    plt.pause = lambda *a, **k: None",
    "    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):",
    "        try:",
    "            exec(compile(src, '<cell>', 'exec'), _wp_ns)",
    "            if plt.get_fignums():",
    "                _show()",
    "        except Exception:",
    "            et, ev, tb = sys.exc_info()",
    "            err = ''.join(traceback.format_exception(et, ev, tb.tb_next))",
    "    return [out.getvalue(), figs, err]",
    "def _wp_write(path, text=None, b64=None):",
    "    os.makedirs(os.path.dirname(path), exist_ok=True)",
    "    if b64 is not None:",
    "        open(path, 'wb').write(base64.b64decode(b64))",
    "    else:",
    "        open(path, 'w').write(text)"
  ].join("\n");

  function setStatus(text, state) { statusEl.textContent = text; statusEl.setAttribute("data-state", state); }

  function loadScript(src, integrity) {
    return new Promise(function (ok, fail) {
      var s = document.createElement("script");
      if (integrity) { s.integrity = integrity; s.crossOrigin = "anonymous"; }
      s.src = src; s.onload = ok; s.onerror = function () { fail(new Error("could not load " + src)); };
      document.head.appendChild(s);
    });
  }

  function runSource(src) {
    var fn = py.globals.get("_wp_run");
    var res = fn(src);
    var js = res.toJs();
    res.destroy(); fn.destroy();
    return { out: js[0], figs: js[1], err: js[2] };
  }

  function startState() {
    if (cfg.setup) {
      var r = runSource(cfg.setup);
      if (r.err) throw new Error("setup failed: " + r.err.trim().split("\n").pop());
    }
    (cfg.prelude || []).forEach(function (src) { runSource(src); });  // earlier lessons; errors there are not fatal
  }

  function ensurePython() {
    if (py) return Promise.resolve(py);
    if (loading) return loading;
    setStatus("Loading Python and " + cfg.packages.join(", ") + ". The first time takes about 15 seconds.", "loading");
    loading = loadScript(PYODIDE + "pyodide.js", PYODIDE_SRI)
      .then(function () { return window.loadPyodide({ indexURL: PYODIDE }); })
      .then(function (p) { py = p; return p.loadPackage(cfg.packages.concat(cfg.micropip && cfg.micropip.length ? ["micropip"] : [])); })
      .then(function () {
        if (!cfg.micropip || !cfg.micropip.length) return;
        return py.pyimport("micropip").install(cfg.micropip);
      })
      .then(function () { return py.runPythonAsync(HELPER); })
      .then(function () {
        if (!cfg.vendor) return;
        setStatus("Loading the sample code this lesson imports.", "loading");
        return fetch(cfg.vendor).then(function (r) { return r.json(); }).then(function (files) {
          var w = py.globals.get("_wp_write");
          Object.keys(files).forEach(function (rel) {
            var f = files[rel];
            w.callKwargs(cfg.mount + "/" + rel, { text: f.text === undefined ? null : f.text, b64: f.b64 === undefined ? null : f.b64 });
          });
          w.destroy();
        });
      })
      .then(function () {
        if (cfg.prelude && cfg.prelude.length) setStatus("Running the setup from earlier lessons.", "loading");
        return new Promise(function (ok) { setTimeout(ok, 30); });
      })
      .then(function () { startState(); setStatus("Python is ready. It runs on your computer.", "ready"); return py; })
      .catch(function (e) {
        loading = null;
        setStatus("Python did not load: " + e.message + ". Check your connection and try again.", "error");
        throw e;
      });
    return loading;
  }

  function render(cell, r) {
    var pane = cell.querySelector(".cell-output");
    var label = cell.querySelector(".out-label");
    var body = cell.querySelector(".out-body");
    body.textContent = "";
    if (r.out) {
      var pre = document.createElement("pre");
      pre.className = "out-text";
      pre.textContent = r.out.replace(/\s+$/, "");
      body.appendChild(pre);
    }
    var alts = (cell.getAttribute("data-alts") || "").split("\u241e");
    r.figs.forEach(function (b64, i) {
      var img = document.createElement("img");
      img.src = "data:image/png;base64," + b64;
      img.alt = alts[i] || "Plot drawn by this cell";
      body.appendChild(img);
    });
    if (r.err) {
      var e = document.createElement("pre");
      e.className = "out-error";
      e.textContent = r.err.replace(/\s+$/, "");
      body.appendChild(e);
    }
    if (!r.out && !r.figs.length && !r.err) {
      var p = document.createElement("p");
      p.className = "out-empty";
      p.textContent = "Ran with no output.";
      body.appendChild(p);
    }
    label.textContent = r.err ? "Your run: error" : "Your run";
    pane.classList.toggle("has-error", !!r.err);
    pane.classList.add("is-live");
  }

  function setBusy(cell, on) {
    var b = cell.querySelector(".cell-run");
    if (!b) return;
    b.disabled = on;
    b.textContent = on ? "Running" : "Run";
    cell.classList.toggle("is-running", on);
  }

  function runnable(cell) { return !cell.classList.contains("local-only"); }

  function runUpTo(index) {
    if (busy) return Promise.resolve();
    busy = true;
    var target = cells[index];
    setBusy(target, true);
    return ensurePython().then(function () {
      var chain = Promise.resolve();
      cells.forEach(function (cell, i) {
        if (i > index || !runnable(cell)) return;
        if (i < index && ran[i]) return;
        chain = chain.then(function () {
          setBusy(cell, true);
          return new Promise(function (ok) { setTimeout(ok, 20); }).then(function () {
            var r = runSource(cell.querySelector("textarea").value);
            render(cell, r);
            ran[i] = !r.err;
            setBusy(cell, false);
          });
        });
      });
      return chain;
    }).catch(function () { /* the status line shows the error */ })
      .then(function () { setBusy(target, false); busy = false; });
  }

  cells.forEach(function (cell, i) {
    var t = cell.querySelector("textarea");
    t.addEventListener("input", function () {
      for (var k = i; k < ran.length; k++) ran[k] = false;   // later cells may depend on this one
    });
    t.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && (e.shiftKey || e.ctrlKey || e.metaKey)) { e.preventDefault(); if (runnable(cell)) runUpTo(i); }
      else if (e.key === "Tab" && !e.shiftKey && !t.dataset.tabOut) {
        e.preventDefault();
        // execCommand keeps the browser's undo stack; setRangeText is the fallback.
        if (!(document.execCommand && document.execCommand("insertText", false, "    "))) {
          t.setRangeText("    ", t.selectionStart, t.selectionEnd, "end");
          t.dispatchEvent(new Event("input"));
        }
      } else if (e.key === "Escape") { t.dataset.tabOut = "1"; }
    });
    t.addEventListener("blur", function () { delete t.dataset.tabOut; });
    var run = cell.querySelector(".cell-run");
    if (run) run.addEventListener("click", function () { runUpTo(i); });
  });

  function lastLessonCell() {
    for (var i = cells.length - 1; i >= 0; i--) if (!cells[i].classList.contains("cell-scratch") && runnable(cells[i])) return i;
    return -1;
  }
  if (runAllBtn) runAllBtn.addEventListener("click", function () { var i = lastLessonCell(); if (i >= 0) runUpTo(i); });
  if (resetBtn) resetBtn.addEventListener("click", function () {
    if (!py) return;
    py.runPython("_wp_new()");
    try { startState(); } catch (e) { setStatus("Python restart failed: " + e.message, "error"); return; }
    ran = ran.map(function () { return false; });
    setStatus("Python was restarted. Variables are cleared.", "ready");
  });
})();
