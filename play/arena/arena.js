/* Risk Arena screens. Rules live in core.js; this file only draws and listens. */
(function () {
  "use strict";
  var A = window.ArenaCore, R = A.RULES, $ = function (id) { return document.getElementById(id); };
  var TYPES = {
    trend: { name: "Trend", text: "A strong move is under way. Can you wait for the plan's entry and still keep the size small?" },
    range: { name: "Range", text: "The price goes sideways. Fade the edges and leave the middle alone." },
    shock: { name: "Shock", text: "Sudden large candles. Tell a breakout from a move that has already happened." },
    streak: { name: "Losing streak", text: "Several correct decisions in a row lose money. Keep the size where it is." }
  };
  var PART = { risk: "Risk control", quality: "Decision quality", costs: "Costs", discipline: "Discipline" };
  var DATA = null, S = null, K = null, recs = [], step = 0, F = null, order = null, isDaily = null, lastDraw = null;
  function n2(x) { return Math.abs(x).toFixed(2); }
  function money(x) { return (x > 0.004 ? "+" : x < -0.004 ? "−" : "") + n2(x); }
  function pct(x, d) { return (x * 100).toFixed(d === undefined ? 1 : d) + " %"; }
  function spct(x) { return (x > 0 ? "+" : x < 0 ? "−" : "") + pct(Math.abs(x)); }
  function ev(n) { if (window.ataiEvent) window.ataiEvent(n); }
  function title(s) { return TYPES[s.type].name + " " + s.id.split("-")[1]; }
  function show(id) { ["pick", "play", "sum"].forEach(function (x) { $(x).hidden = x !== id; }); }

  function list() {
    var p = Lab.load(), day = Lab.daily(DATA.map(function (s) { return s.id; })), h = "";
    Object.keys(TYPES).forEach(function (t) {
      h += '<div class="scn"><h3>' + TYPES[t].name + "</h3><p>" + TYPES[t].text + '</p><div class="scn-btns">';
      DATA.filter(function (s) { return s.type === t; }).forEach(function (s) {
        var a = p.arena[s.id], best = a ? a.best : null;
        h += '<button type="button" data-id="' + s.id + '" aria-label="' + title(s) + (best !== null ? ", best score " + best : "") + '"><span>' + s.id.split("-")[1] + "</span>" +
          (s.id === day.id ? "<small>Today</small>" : "") + (best !== null ? "<b>" + best + "</b>" : "") + "</button>";
      });
      h += "</div></div>";
    });
    $("list").innerHTML = h;
    [].forEach.call($("list").querySelectorAll("button"), function (b) { b.addEventListener("click", function () { begin(b.dataset.id); }); });
  }
  function begin(id) {
    S = DATA.filter(function (s) { return s.id === id; })[0]; if (!S) return;
    var day = Lab.daily(DATA.map(function (s) { return s.id; }));
    isDaily = day.id === id ? day.day : null;
    K = A.decode(S); recs = []; step = 0;
    try { history.replaceState(null, "", "?s=" + id); } catch (e) { /* file preview */ }
    $("hName").innerHTML = "<b>" + title(S) + "</b>";
    show("play"); ev("arena-start"); decide();
    window.scrollTo(0, Math.max(0, $("play").getBoundingClientRect().top + window.scrollY - 16));
  }
  function draw(to, lines) {
    lastDraw = [to, lines];
    var t = S.points[step], a = Math.max(0, t - 39), base = K[t].c;
    var all = [{ v: F.hi / base - 1, color: "var(--blue)", dash: "3 5", label: "20-day high" }, { v: F.lo / base - 1, color: "var(--blue)", dash: "3 5", label: "20-day low", below: true }].concat(lines || []);
    Lab.chart($("chart"), K.slice(a, to + 1), { base: base, slots: t - a + 1 + R.hold, from: t - a + 1, lines: all,
      alt: "Daily candles up to the decision day" + (to > t ? " and " + (to - t) + " later days" : "") + ". 0 % is the close of the decision day." });
  }
  function stopLine(dir, stop, label) { return { v: -dir * stop, color: "var(--neg)", dash: "9 6", label: label || "Stop", below: dir > 0, fit: true }; }

  function decide() {
    var t = S.points[step]; F = A.facts(K, t); order = null;
    $("hStep").textContent = step + 1; draw(t);
    var f = [["To the 20-day high", spct(F.hi / F.close - 1)], ["To the 20-day low", spct(F.lo / F.close - 1)], ["Place in the range", F.pos > 1 ? "above it" : F.pos < 0 ? "below it" : Math.round(F.pos * 100) + " % up"],
             ["Average day (ATR)", pct(F.atrPct)], ["Today's range", F.rangeX.toFixed(1) + "× average"]];
    $("facts").innerHTML = f.map(function (x) { return "<div><dt>" + x[0] + "</dt><dd>" + x[1] + "</dd></div>"; }).join("");
    var P = A.PLANS[S.plan];
    $("side").innerHTML = '<div class="plan"><h2>' + P.name + "</h2><ul>" + P.rules.map(function (r) { return "<li>" + r + "</li>"; }).join("") + "</ul></div>" +
      '<form id="form" novalidate><fieldset class="seg"><legend>Your decision</legend>' +
      ["long", "short", "skip"].map(function (a) { return '<input type="radio" name="act" id="a-' + a + '" value="' + a + '"><label for="a-' + a + '">' + a.charAt(0).toUpperCase() + a.slice(1) + "</label>"; }).join("") + "</fieldset>" +
      '<div id="tradeIn" hidden><label for="stop">Stop distance, % of price<input id="stop" type="number" inputmode="decimal" min="0.2" max="90" step="0.1"></label>' +
      '<label for="size">Position size, USDT<input id="size" type="number" inputmode="decimal" min="1" max="100000" step="0.1"></label>' +
      '<details><summary>How to size it</summary><p>Position = 2.50 ÷ (stop + 0.16 %). With a 5 % stop: 2.50 ÷ 0.0516 = 48.4 USDT. Round down. The <a href="../../tools/" target="_blank" rel="noopener">position calculator</a> does the same.</p></details></div>' +
      '<p class="err" id="err" role="alert"></p><button class="primary full" type="submit">Lock in the decision</button></form>';
    var form = $("form");
    form.addEventListener("change", sync); form.addEventListener("input", sync); form.addEventListener("submit", lock);
    function act() { var x = form.querySelector("input[name=act]:checked"); return x ? x.value : ""; }
    function sync() {
      var a = act(); $("tradeIn").hidden = !(a === "long" || a === "short"); $("err").textContent = "";
      var st = parseFloat($("stop").value) / 100;
      draw(t, a && a !== "skip" && st > 0 && st < 0.9 ? [stopLine(A.dirOf(a), st)] : []);
    }
    function lock(e) {
      e.preventDefault();
      var a = act(), st = parseFloat(String($("stop").value).replace(",", ".")) / 100, z = parseFloat(String($("size").value).replace(",", "."));
      if (!a) { $("err").textContent = "Choose long, short or skip."; $("a-long").focus(); return; }
      if (a !== "skip" && !(st >= 0.002 && st <= 0.9)) { $("err").textContent = "Enter a stop distance between 0.2 and 90 %. Every trade needs a stop."; $("stop").focus(); return; }
      if (a !== "skip" && !(z >= 1 && z <= 100000)) { $("err").textContent = "Enter a position size of 1 USDT or more."; $("size").focus(); return; }
      order = a === "skip" ? { action: "skip" } : { action: a, stop: st, size: z };
      ask();
    }
  }
  function focusHead() { var h = $("side").querySelector("h2"); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); if (h.getBoundingClientRect().top < 0 || h.getBoundingClientRect().top > innerHeight * 0.7) h.scrollIntoView({ block: "center" }); } }
  function ask() {
    var skip = order.action === "skip", ix = S.id.split("-")[1] - 1, kind = (step + ix * 2) % 6;
    var q = A.costQuestion(kind, skip ? 100 : order.size, A.dirOf(order.action) || 1, skip ? 2 * F.atrPct : order.stop, (step * 2 + ix + S.type.length) % 3);
    $("side").innerHTML = '<h2>Before the outcome: costs</h2><p>' + (skip ? "You skip this one. Imagine a 100 USDT position with a stop " + pct(2 * F.atrPct) + " away. " : "") + q.q + '</p><div class="opts">' +
      q.options.map(function (o, i) { return '<button type="button" data-i="' + i + '">' + o + "</button>"; }).join("") + "</div>";
    [].forEach.call($("side").querySelectorAll(".opts button"), function (b) {
      b.addEventListener("click", function () { recs.push({ order: order, costOk: +b.dataset.i === q.answer, q: q, f: F }); run(); });
    });
    focusHead();
  }
  function run(choice) {
    var rec = recs[step], t = S.points[step];
    if (order.action === "skip") return result(t + R.hold);
    var r = A.replay(K, t, order, choice);
    if (r.paused) {
      draw(r.day, [stopLine(A.dirOf(order.action), order.stop)]);
      $("side").innerHTML = "<h2>The price is close to your stop</h2><p>Day " + (r.day - t) + " of 5. The trade has used " + Math.round(r.used * 100) + ' % of the distance to the stop. What do you do?</p><div class="opts">' +
        '<button type="button" data-c="keep">Leave the stop where it is</button><button type="button" data-c="close">Close the trade now</button><button type="button" data-c="widen">Move the stop further away</button></div>';
      [].forEach.call($("side").querySelectorAll(".opts button"), function (b) { b.addEventListener("click", function () { run(b.dataset.c); }); });
      focusHead(); return;
    }
    rec.result = r; result(r.exitDay);
  }
  function bars(p) {
    return '<ul class="bars">' + Object.keys(PART).map(function (k) {
      return "<li><span>" + PART[k] + "</span><i><b style=\"width:" + (p[k] / R.weights[k] * 100).toFixed(0) + '%"></b></i><em>' + Math.round(p[k]) + " / " + R.weights[k] + "</em></li>";
    }).join("") + "</ul>";
  }
  function result(to) {
    var rec = recs[step], d = A.dirOf(order.action), sc = rec.score = A.score(rec, S.plan, F, recs.slice(0, step)), r = rec.result;
    draw(to, d ? [stopLine(d, r.stop, r.choice === "widen" ? "Moved stop" : "Stop")] : []);
    var line = !d ? "You skipped. The chart shows the next 5 days." : r.why === "stop" ? "The stop was hit on day " + (r.exitDay - S.points[step]) + "." : r.why === "closed" ? "You closed early on day " + (r.exitDay - S.points[step]) + "." : "The trade closed after 5 days.";
    var h = '<h2><span class="pts">' + sc.total + "</span> of 100</h2><p>" + line + "</p>" + bars(sc.parts) + '<ul class="notes"><li>' + sc.signal.why + "</li>" + sc.notes.map(function (x) { return "<li>" + x + "</li>"; }).join("") +
      '<li><b class="' + (rec.costOk ? "pos" : "neg") + '">' + (rec.costOk ? "Costs: correct." : "Costs: the answer was " + rec.q.options[rec.q.answer] + ".") + "</b> " + rec.q.ex + "</li></ul>";
    if (d) h += '<dl class="calc"><div><dt>Loss at the stop</dt><dd class="' + (A.breaches(sc.loss) ? "neg" : "") + '">' + n2(sc.loss) + " of 2.50 USDT</dd></div><div><dt>Largest size within the limit</dt><dd>" + (Math.floor(A.maxSize(d, order.stop) * 10) / 10).toFixed(1) +
      " USDT</dd></div><div><dt>Costs paid</dt><dd>" + n2(r.cost) + " USDT</dd></div><div><dt>Trade result, not scored</dt><dd>" + money(r.pnl) + " USDT</dd></div></dl>";
    h += '<button class="primary full" id="next">' + (step === 5 ? "See the summary" : "Next decision") + "</button>";
    $("side").innerHTML = h;
    $("next").addEventListener("click", function () { if (step === 5) return finish(); step++; decide(); $("play").scrollIntoView({ block: "start" }); $("a-long").focus({ preventScroll: true }); });
    focusHead();
  }
  function finish() {
    var m = A.summary(recs), clean = recs.every(function (r) { return r.score.parts.discipline === R.weights.discipline; });
    var got = Lab.arenaDone(S.id, m, clean, isDaily), st = Lab.status();
    lastDraw = null; ev("arena-finished");
    var end = new Date(Date.parse(S.start + "T00:00:00Z") + (S.c.length - 1) * 864e5).toISOString().slice(0, 10);
    var weak = Object.keys(PART).sort(function (a, b) { return m.parts[a] / R.weights[a] - m.parts[b] / R.weights[b]; })[0], full = m.total === 100;
    var tip = { risk: ["Your weakest part was risk control. Size from the stop, with costs counted, and round down.", "../../guides/position-size/", "Position sizing after fees"],
      quality: ["Your weakest part was decision quality. Check each line of the plan before you choose.", "../../guides/chasing-pumps/", "What follows a 20 % jump?"],
      costs: ["Your weakest part was costs.", "../../guides/break-even-win-rate/", "How costs move your break-even win rate"],
      discipline: ["Your weakest part was discipline.", "../../guides/moving-the-stop/", "What moving a stop costs"] }[weak];
    var next = DATA[(DATA.indexOf(S) + 1) % DATA.length];
    $("sum").innerHTML = '<h2 tabindex="-1" id="sumH">' + title(S) + ': <span class="pts">' + m.total + '</span> of 100</h2><p class="lead">This was <b>' + S.coin + "</b>, " + S.start + " to " + end + "." + (got ? " +" + got + " XP, level " + st.level + "." : " No new XP: this result was already counted.") + "</p>" +
      '<div class="sum-grid"><div>' + bars(m.parts) + "<p>" + (full ? "You followed the plan on every decision." : tip[0] + ' Read: <a href="' + tip[1] + '">' + tip[2] + "</a>.") + "</p></div>" +
      '<dl class="calc"><div><dt>Limit breaches</dt><dd>' + m.breaches + '</dd></div><div><dt>Cost questions right</dt><dd>' + m.costOk + " of 6</dd></div><div><dt>Costs paid</dt><dd>" + n2(m.cost) + " USDT</dd></div><div><dt>Largest drawdown</dt><dd>" + n2(m.drawdown) + " USDT</dd></div><div><dt>Result, not scored</dt><dd>" + money(m.pnl) + " USDT</dd></div></dl></div>" +
      '<div class="tw"><table><thead><tr><th>Decision</th><th>You</th><th>Plan</th><th class="num">Loss at stop</th><th class="num">Result</th><th class="num">Score</th></tr></thead><tbody>' +
      recs.map(function (r, i) { var o = r.order, d = o.action !== "skip"; return "<tr><td>" + (i + 1) + "</td><td>" + o.action + "</td><td>" + r.score.signal.action + '</td><td class="num' + (r.score.breach ? " neg" : "") + '">' + (d ? n2(r.score.loss) : "0.00") + '</td><td class="num">' + (d ? money(r.result.pnl) : "0.00") + '</td><td class="num"><b>' + r.score.total + "</b></td></tr>"; }).join("") +
      '</tbody></table></div><div class="row"><button class="primary" id="nx">Next: ' + title(next) + '</button><button id="re">Play again</button><button id="sh">Share result</button><button id="all">All scenarios</button></div>' +
      '<p class="mut">Real trades next? Size them with the <a href="../../tools/">free calculator</a> and review them in the journal.</p>';
    show("sum"); $("sumH").focus({ preventScroll: true }); $("sum").scrollIntoView({ block: "start" });
    $("nx").addEventListener("click", function () { begin(next.id); });
    $("re").addEventListener("click", function () { begin(S.id); });
    $("all").addEventListener("click", function () { list(); show("pick"); $("pick").scrollIntoView({ block: "start" }); });
    $("sh").addEventListener("click", function () {
      ev("arena-share");
      Lab.share("Risk Arena, " + title(S) + ": " + m.total + "/100 for risk discipline on real crypto history. Profit does not count. Can you follow the plan?", location.href.split("?")[0].split("#")[0] + "?s=" + S.id, $("sh"));
    });
  }
  window.addEventListener("resize", function () { if (lastDraw && !$("play").hidden) draw(lastDraw[0], lastDraw[1]); });

  function hex(b) { return [].map.call(new Uint8Array(b), function (x) { return ("0" + x.toString(16)).slice(-2); }).join(""); }
  function verify(d) {           // a damaged or edited file must not be scored
    if (!(window.crypto && crypto.subtle && window.TextEncoder)) return Promise.resolve(false);
    return Promise.all(d.scenarios.map(function (s) { return crypto.subtle.digest("SHA-256", new TextEncoder().encode(A.canonical(s))).then(function (b) { if (hex(b) !== s.sha256) throw new Error("checksum " + s.id); }); })).then(function () { return true; });
  }
  fetch("../data/arena.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
    if (d.rules !== R.version) throw new Error("rules version");
    return verify(d).then(function (ok) {
      DATA = d.scenarios; $("ver").textContent = "Rules " + R.version + ", 12 scenarios" + (ok ? ", checksums verified in your browser." : ".");
      var want = (location.search.match(/[?&]s=([a-z]+-\d+)/) || [])[1];
      if (/[?&]daily/.test(location.search)) want = Lab.daily(DATA.map(function (s) { return s.id; })).id;
      list(); if (want && DATA.some(function (s) { return s.id === want; })) begin(want);
    });
  }).catch(function () { $("list").innerHTML = '<p class="neg">The scenarios could not be loaded or did not pass the integrity check. Please reload the page.</p>'; });
})();
