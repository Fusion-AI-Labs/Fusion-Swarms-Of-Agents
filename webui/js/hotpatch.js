(function(){
  var sheets = document.querySelectorAll('link[rel="stylesheet"]');
  for (var i = 0; i < sheets.length; i++) {
    var h = sheets[i].getAttribute("href");
    if (h) {
      var u = new URL(h, location);
      u.searchParams.set("_hp", Date.now());
      sheets[i].href = u.toString();
    }
  }

  var f = 0;
  var steps = document.querySelectorAll(".process-step-detail-content");
  for (var si = 0; si < steps.length; si++) {
    var step = steps[si];

    var args = step.querySelectorAll(".tool-arg-value:not(.tool-arg-code-block)");
    for (var ai = 0; ai < args.length; ai++) {
      var v = args[ai];
      var t = v.textContent || "";
      if (t.indexOf("\n") !== -1 && t.length > 200) {
        v.classList.add("tool-arg-code-block");
        v.style.cssText = "grid-column:1/-1;margin-top:4px;opacity:1";
        var p = document.createElement("pre");
        p.className = "lp-neon-code tool-args-code";
        p.style.cssText = "max-height:70vh;overflow-y:auto;border-radius:6px;font-size:0.78rem;line-height:1.5";
        var c = document.createElement("code");
        c.textContent = t;
        p.appendChild(c);
        v.textContent = "";
        v.appendChild(p);
        f++;
      }
    }

    var kvps = step.querySelectorAll(".step-kvp-value");
    for (var ki = 0; ki < kvps.length; ki++) {
      var kv = kvps[ki];
      var kt = kv.textContent || "";
      if (kt.indexOf("\n") !== -1 && kt.length > 120 && !kv.querySelector("pre") && !kv.classList.contains("step-kvp-value-rich")) {
        kv.classList.add("step-kvp-value-rich");
        kv.style.cssText = "grid-column:1/-1;white-space:normal;opacity:1;font-size:0.8rem;line-height:1.6;padding:4px 0";
        var rendered = kt.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        rendered = rendered.replace(/\n/g, "<br>");
        kv.innerHTML = rendered;
        f++;
      }
    }

    var terms = step.querySelectorAll(".terminal-output:not(.lp-neon-code)");
    for (var ti = 0; ti < terms.length; ti++) {
      var tp = terms[ti];
      if (tp.textContent && tp.textContent.length > 80) {
        tp.classList.add("lp-neon-code");
        tp.style.lineHeight = "1.5";
        tp.style.fontSize = "0.78rem";
        f++;
      }
    }
  }

  var oldkvps = document.querySelectorAll(".kvps-val pre span");
  for (var oi = 0; oi < oldkvps.length; oi++) {
    var os = oldkvps[oi];
    var ot = os.textContent || "";
    if (ot.indexOf("\n") !== -1 && ot.length > 200 && !os.querySelector("code")) {
      os.parentElement.classList.add("lp-neon-code");
      os.parentElement.style.cssText = "max-height:60vh;overflow-y:auto;border-radius:6px;font-size:0.78rem;line-height:1.5;white-space:pre-wrap";
      f++;
    }
  }

  if (window._fusionSocket && !window._hotPatchRegistered) {
    window._fusionSocket.on("hot_patch", function(d) {
      if (d.css !== false) {
        var ls = document.querySelectorAll('link[rel="stylesheet"]');
        for (var li = 0; li < ls.length; li++) {
          var lh = ls[li].getAttribute("href");
          if (lh) { var lu = new URL(lh, location); lu.searchParams.set("_hp", Date.now()); ls[li].href = lu.toString(); }
        }
      }
      if (d.js) { try { new Function(d.js)(); } catch(e) { console.error(e); } }
    });
    window._hotPatchRegistered = true;
  }

  console.log("[HOT_PATCH] Done: " + f + " elements fixed, CSS reloaded");
})();
