/* Risk Arena screens. Rules live in core.js; this file only draws and listens. */
(function () {
  "use strict";
  var A = window.ArenaCore, R = A.RULES, $ = function (id) { return document.getElementById(id); };
  var TYPES = {
    trend: { name: "Trend", text: "A strong move is under way. Can you wait for the plan's entry and still keep the size small?" },
    range: { name: "Range", text: "The price goes sideways. Fade the edges and leave the middle alone." },
    shock: { name: "Shock", text: "Sudden large candles. Tell a breakout from a move that has already happened." },
    first: { name: "First run", text: "" },
    streak: { name: "Losing streak", text: "Several correct decisions in a row lose money. Keep the size where it is." }
  };
  var PART = { risk: "Risk control", quality: "Decision quality", costs: "Costs", discipline: "Discipline" };
  var DATA = null, S = null, K = null, recs = [], step = 0, F = null, order = null, isDaily = null, lastDraw = null;
  function n2(x) { return Math.abs(x).toFixed(2); }
  function money(x) { return (x > 0.004 ? "+" : x < -0.004 ? "−" : "") + n2(x); }
  function pct(x, d) { return (x * 100).toFixed(d === undefined ? 1 : d) + " %"; }
  function ev(n) { if (window.ataiEvent) window.ataiEvent(n); }
  function title(s) { return s.type === "first" ? "First run" : TYPES[s.type].name + " " + s.id.split("-")[1]; }
  function show(id) { ["pick", "play", "sum"].forEach(function (x) { $(x).hidden = x !== id; }); $("how").hidden = $("sup").hidden = id === "play"; }
  function top() { var y = $("play").getBoundingClientRect().top; if (y < -4 || innerWidth < 921) window.scrollTo(0, Math.max(0, y + window.scrollY - 10)); }

  function list() {
    var p = Lab.load(), day = Lab.daily(DATA.map(function (s) { return s.id; })), h = "";
    Object.keys(TYPES).forEach(function (t) {
      if (t === "first") return;
      h += '<div class="scn"><h3>' + TYPES[t].name + "</h3><p>" + TYPES[t].text + '</p><div class="scn-btns">';
      DATA.filter(function (s) { return s.type === t; }).forEach(function (s) {
        var a = p.arena[s.id], best = a ? a.best : null;
        h += '<button type="button" data-id="' + s.id + '" aria-label="' + title(s) + (best !== null ? ", best score " + best : "") + '"><span>' + s.id.split("-")[1] + "</span>" +
          (s.id === day.id ? "<small>Today</small>" : "") + (best !== null ? "<b>" + best + "</b>" : "") + "</button>";
      });
      h += "</div></div>";
    });
    $("list").innerHTML = h; $("first").hidden = !!p.arena["first-1"];
    [].forEach.call($("list").querySelectorAll("button"), function (b) { b.addEventListener("click", function () { begin(b.dataset.id); }); });
  }
  function begin(id) {
    S = DATA.filter(function (s) { return s.id === id; })[0]; if (!S) return;
    var day = Lab.daily(DATA.map(function (s) { return s.id; }));
    isDaily = day.id === id ? day.day : null;
    K = A.decode(S); recs = []; step = 0; $("hOf").textContent = S.points.length;
    try { history.replaceState(null, "", "?s=" + id); } catch (e) { /* file preview */ }
    $("hName").innerHTML = "<b>" + title(S) + "</b>";
    show("play"); if (id === "first-1" && Lab.firstStart()) ev("first-run-start"); ev("arena-start"); decide();
    window.scrollTo(0, Math.max(0, $("play").getBoundingClientRect().top + window.scrollY - 10));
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
    var t = S.points[step]; F = A.facts(K, t); order = null; $("play").classList.remove("locked");
    $("hStep").textContent = step + 1; draw(t);
    var f = [["Close vs 20-day high", side(F.close / F.hi - 1)], ["Close vs 20-day low", side(F.close / F.lo - 1)], ["Place in the range", F.pos > 1 ? "above it" : F.pos < 0 ? "below it" : Math.round(F.pos * 100) + " % up"],
             ["Average day (ATR)", pct(F.atrPct)], ["Today's range", F.rangeX.toFixed(1) + "× average"]];
    if (S.type === "first") f = [f[0], f[3]];        // the first plan needs only these two
    $("facts").classList.toggle("two", f.length === 2);
    $("facts").innerHTML = f.map(function (x) { return "<div><dt>" + x[0] + "</dt><dd>" + x[1] + "</dd></div>"; }).join("");
    var P = A.PLANS[S.plan], guide = S.type === "first" && step === 0;
    $("side").innerHTML = '<div class="plan"><h2>' + P.name + "</h2><ul>" + P.rules.map(function (r) { return "<li>" + r + "</li>"; }).join("") + "</ul></div>" + (guide ? '<p class="hint">Long bets on a rise, short on a fall, skip means stay out. ATR is the average daily range: here 1 to 3 ATR is a stop of ' + pct(F.atrPct) + " to " + pct(3 * F.atrPct) + ".</p>" : "") +
      '<form id="form" novalidate><fieldset class="seg"><legend>Your decision</legend>' +
      ["long", "short", "skip"].map(function (a) { return '<input type="radio" name="act" id="a-' + a + '" value="' + a + '"><label for="a-' + a + '">' + a.charAt(0).toUpperCase() + a.slice(1) + "</label>"; }).join("") + "</fieldset>" +
      '<div id="tradeIn" hidden><label for="stop">Stop distance, % of price<input id="stop" type="number" inputmode="decimal" min="0.2" max="90" step="0.1"></label>' +
      '<label for="size">Position size, USDT<input id="size" type="number" inputmode="decimal" min="1" max="100000" step="0.1"></label>' +
      '<p class="hint" id="cap" aria-live="polite"></p><details' + (S.type === "first" && step === 2 ? " open" : "") + '><summary>How to size it</summary><p>Position = 2.50 ÷ (stop + 0.16 %), rounded down to 0.1. With a 5 % stop: 2.50 ÷ 0.0516 = 48.4 USDT.<span id="shortF" hidden> For a short, use stop × 1.0008: the exit price is higher, so the exit costs a little more.</span> The <a href="../../tools/" target="_blank" rel="noopener">position calculator</a> does the same.</p></details></div>' +
      '<p class="err" id="err" role="alert"></p><button class="primary full" type="submit">Lock in the decision</button></form>';
    var form = $("form");
    form.addEventListener("change", sync); form.addEventListener("input", sync); form.addEventListener("submit", lock);
    function act() { var x = form.querySelector("input[name=act]:checked"); return x ? x.value : ""; }
    function sync() {
      var a = act(); $("tradeIn").hidden = !(a === "long" || a === "short"); $("err").textContent = ""; $("shortF").hidden = a !== "short";
      var st = parseFloat($("stop").value) / 100;
      if (guide) $("cap").textContent = st >= 0.002 && st < 0.9 ? "With a " + pct(st) + " stop the largest size is " + cap(A.dirOf(a) || 1, st) + " USDT. Next time you work it out yourself." : "";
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
  function cap(dir, st) { return A.sizeDown(dir, st).toFixed(1); }
  function up(x) { return A.shown(x).toFixed(2); }
  function side(x, name) { return pct(Math.abs(x)) + (x >= 0 ? " above" : " below"); }
  /* After a decision the chart and the panel below it are what matters, so the facts fold away on small screens. */
  function focusHead() { $("play").classList.add("locked"); var h = $("side").querySelector("h2"); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } top(); }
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
    var last = step === S.points.length - 1, rec = recs[step], d = A.dirOf(order.action), sc = rec.score = A.score(rec, S.plan, F, recs.slice(0, step)), r = rec.result;
    draw(to, d ? [stopLine(d, r.stop, r.choice === "widen" ? "Moved stop" : "Stop")] : []);
    var line = !d ? "You skipped. The chart shows the next 5 days." : r.why === "stop" ? "The stop was hit on day " + (r.exitDay - S.points[step]) + "." : r.why === "closed" ? "You closed early on day " + (r.exitDay - S.points[step]) + "." : "The trade closed after 5 days.";
    var h = '<h2><span class="pts">' + sc.total + "</span> of 100</h2><p>" + line + "</p>" + bars(sc.parts) + '<ul class="notes"><li>' + sc.signal.why + "</li>" + sc.notes.map(function (x) { return "<li>" + x + "</li>"; }).join("") +
      '<li><b class="' + (rec.costOk ? "pos" : "neg") + '">' + (rec.costOk ? "Costs: correct." : "Costs: the answer was " + rec.q.options[rec.q.answer] + ".") + "</b> " + rec.q.ex + "</li>" + (r && r.why === "stop" && (r.gap || !recs.slice(0, step).some(function (x) { return x.result && x.result.why === "stop"; })) ? "<li>" + (r.gap ? "The day opened beyond the stop, so the actual loss was " + n2(r.pnl) + " USDT against a planned " + up(A.lossAtStop(order.size, d, r.stop)) + ". The score does not change." : "Here the stop was filled at its price. In a real market a gap or a fast move can make the loss larger than planned.") + "</li>" : "") + "</ul>";
    if (d) h += '<dl class="calc"><div><dt>Planned loss at the stop</dt><dd class="' + (A.breaches(sc.loss) ? "neg" : "") + '">' + up(sc.loss) + " of 2.50 USDT</dd></div>" + (S.type === "first" ? "" : "<div><dt>Largest size within the limit</dt><dd>" + cap(d, order.stop) +
      " USDT</dd></div><div><dt>Costs paid</dt><dd>" + n2(r.cost) + " USDT</dd></div>") + "<div><dt>Actual result, not scored</dt><dd>" + money(r.pnl) + " USDT</dd></div></dl>";
    h += '<button class="primary full" id="next">' + (last ? "See the summary" : "Next decision") + "</button>";
    $("side").innerHTML = h;
    $("next").addEventListener("click", function () { if (last) return finish(); step++; decide(); top(); $("a-long").focus({ preventScroll: true }); });
    focusHead();
  }
  /* One lesson: the decision that cost the most, with its numbers. Broken limits come first, cost questions last. */
  function lesson() {
    var i = 0; recs.forEach(function (r, j) { if (r.score.total < recs[i].score.total) i = j; });
    var r = recs[i], sc = r.score, o = r.order, x = sc.signal.action, t, g = "";
    if (sc.total === 100) return '<div class="lesson"><h3>Nothing to correct</h3><p>You followed the plan on every decision, including the ones that lost money.</p></div>';
    if (r.result && r.result.choice === "widen") { t = "You moved the stop, and the planned loss grew to " + up(A.lossAtStop(o.size, A.dirOf(o.action), r.result.stop)) + " USDT. Leave the stop where the plan put it."; g = ["moving-the-stop", "What moving a stop costs"]; }
    else if (sc.breach) { t = "Your planned loss was " + up(sc.loss) + " USDT, and the limit is 2.50. With a " + pct(o.stop) + " stop the largest size was " + cap(A.dirOf(o.action), o.stop) + " USDT."; g = ["position-size", "Position sizing after fees"]; }
    else if (o.action !== x) { t = "You chose " + o.action + ", the plan said " + x + ". " + sc.signal.why; if (x === "skip" && r.f.rangeX > 2) g = ["chasing-pumps", "What follows a 20 % jump?"]; }
    else if (sc.parts.quality < R.weights.quality) { t = "Your stop was " + (o.stop / r.f.atrPct).toFixed(1) + " ATR away, and the plan asks for 1 to 3. Here that is " + pct(r.f.atrPct) + " to " + pct(3 * r.f.atrPct) + "."; }
    else if (sc.parts.discipline < R.weights.discipline) { t = sc.notes[sc.notes.length - 1]; if (t.indexOf("raised") > 0) g = ["revenge-trading", "Why risk grows after a loss"]; }
    else { t = "Your decision was right, the cost question was not. " + r.q.ex; g = ["break-even-win-rate", "How costs move your break-even win rate"]; }
    return '<div class="lesson"><h3>What cost you most: decision ' + (i + 1) + ", " + sc.total + " of 100</h3><p>" + t + (g ? ' <a href="../../guides/' + g[0] + '/">' + g[1] + "</a>" : "") + "</p></div>";
  }
  /* The point of the game, told with the player's own numbers. */
  function notProfit() {
    var lost, won, t = [];
    recs.forEach(function (r, i) {
      if (!r.result) return; var p = r.score.parts, kept = !r.score.breach && p.quality === R.weights.quality && p.discipline === R.weights.discipline;
      if (kept && r.result.pnl < 0 && !lost) lost = [i + 1, r]; if (!kept && r.result.pnl > 0 && !won) won = [i + 1, r];
    });
    if (lost) t.push("Decision " + lost[0] + " lost " + n2(lost[1].result.pnl) + " USDT, yet you followed the plan and kept the planned risk small. That is discipline.");
    if (won) t.push("Decision " + won[0] + " made " + n2(won[1].result.pnl) + " USDT, yet it scored " + won[1].score.total + ". Profit does not repair a broken rule.");
    if (!t.length) t.push("A good decision can lose money and a poor one can make it. The score rates the decision, the result only shows what the market did.");
    return '<div class="notprofit"><h3>Discipline is not profit</h3><p>' + t.join(" ") + "</p></div>";
  }
  /* One optional question after the first run, before the explanation. Only right or wrong is counted, once per browser. */
  function askPoint() {
    var o = ["Low, because it lost money", "High, because the plan was followed", "It depends on the next trade"];
    return '<div class="notprofit" id="point"><h3>One last question</h3><p>A trade followed the plan and the risk limit, then lost money. What score does it deserve?</p><div class="opts">' +
      o.map(function (x, i) { return '<button type="button" data-p="' + i + '">' + x + "</button>"; }).join("") + "</div></div>";
  }
  function answerPoint(right) {
    ev(right ? "first-run-understood" : "first-run-missed");
    $("point").outerHTML = '<div id="point"><p class="notprofit" role="status"><b class="' + (right ? "pos" : "neg") + '">' + (right ? "Right." : "Not quite: it deserves a high score.") + "</b> The score rates the decision. The market decides the result.</p>" + notProfit() + "</div>";
    var h = $("point").querySelector("h3"); h.tabIndex = -1; h.focus({ preventScroll: true });
  }
  function finish() {
    var m = A.summary(recs), clean = recs.every(function (r) { return r.score.parts.discipline === R.weights.discipline; });
    var isFirst = S.type === "first", before = !!Lab.load().arena[S.id];
    var got = Lab.arenaDone(S.id, m, clean, isDaily);
    lastDraw = null; ev("arena-finished"); if (isFirst && !before) ev("first-run-finished");
    var end = new Date(Date.parse(S.start + "T00:00:00Z") + (S.c.length - 1) * 864e5).toISOString().slice(0, 10);
    var next = DATA.filter(function (s) { return s.type !== "first"; })[S.type === "first" ? 0 : (DATA.indexOf(S) + 1) % 12];
    $("sum").innerHTML = '<h2 tabindex="-1" id="sumH">' + title(S) + ': <span class="pts">' + m.total + '</span> of 100</h2><p class="lead">This was <b>' + S.coin + "</b>, " + S.start + " to " + end + ".</p>" + lesson() + (isFirst && !before ? askPoint() : notProfit()) +
      '<div class="sum-grid"><div>' + bars(m.parts) + "</div>" +
      '<dl class="calc"><div><dt>Limit breaches</dt><dd>' + m.breaches + '</dd></div><div><dt>Cost questions right</dt><dd>' + m.costOk + " of " + recs.length + "</dd></div><div><dt>Costs paid</dt><dd>" + n2(m.cost) + " USDT</dd></div><div><dt>Largest drawdown</dt><dd>" + n2(m.drawdown) + " USDT</dd></div><div><dt>Result, not scored</dt><dd>" + money(m.pnl) + " USDT</dd></div></dl></div>" +
      '<h3>Your progress</h3><p class="mut">' + (got ? "+" + got + " XP for this scenario." : "No new XP: this result was already counted.") + '</p><div class="prog"><div id="pLvl"></div><ul class="skills" id="pSk"></ul></div><div class="row"><button class="primary" id="nx">Next: ' + title(next) + '</button><a class="btn" id="calc" href="../../tools/">Size a real trade</a><button id="re">Play again</button><button id="sh">Share result</button><button id="all">All scenarios</button></div>' +
      '<h3>Every decision</h3><div class="tw"><table class="res"><thead><tr><th><span class="vh">Decision</span>#</th><th>You</th><th>Plan</th><th class="num">Planned loss</th><th class="num">Result</th><th class="num">Score</th></tr></thead><tbody>' +
      recs.map(function (r, i) { var o = r.order, d = o.action !== "skip"; return "<tr><td>" + (i + 1) + "</td><td>" + o.action + "</td><td>" + r.score.signal.action + '</td><td class="num' + (r.score.breach ? " neg" : "") + '">' + (d ? up(r.score.loss) : "0.00") + '</td><td class="num">' + (d ? money(r.result.pnl) : "0.00") + '</td><td class="num"><b>' + r.score.total + "</b></td></tr>"; }).join("") +
      '</tbody></table></div>';
    Lab.progress($("pLvl"), $("pSk"));
    show("sum"); $("sumH").focus({ preventScroll: true }); $("sum").scrollIntoView({ block: "start" });
    var from = isFirst ? "first-run" : "arena";
    $("calc").addEventListener("click", function () { ev(from + "-calculator"); });
    [].forEach.call(document.querySelectorAll("#point button"), function (b) { b.addEventListener("click", function () { answerPoint(b.dataset.p === "1"); }); });
    $("nx").addEventListener("click", function () { ev(from + "-next"); begin(next.id); });
    $("re").addEventListener("click", function () { begin(S.id); });
    $("all").addEventListener("click", function () { list(); show("pick"); $("pick").scrollIntoView({ block: "start" }); });
    $("sh").addEventListener("click", function () {
      ev("arena-share");
      Lab.share("Risk Arena, " + title(S) + ": " + m.total + "/100 for discipline on real crypto history. Profit does not count. Can you follow the plan?", location.href.split("?")[0].split("#")[0] + "?s=" + S.id, $("sh"));
    });
  }
  window.addEventListener("resize", function () { if (lastDraw && !$("play").hidden) draw(lastDraw[0], lastDraw[1]); });

  fetch("../data/arena.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
    DATA = A.verify(d);          // throws on a damaged, edited or outdated file: nothing is played or scored then
    $("ver").textContent = "Rules " + R.version + ", 13 scenarios, file structure and checksums verified in your browser.";
    var want = (location.search.match(/[?&]s=([a-z]+-\d+)/) || [])[1];
    if (/[?&]daily/.test(location.search)) want = Lab.daily(DATA.map(function (s) { return s.id; })).id;
    list(); $("goFirst").disabled = false; $("goFirst").addEventListener("click", function () { begin("first-1"); }); if (want && DATA.some(function (s) { return s.id === want; })) begin(want);
  }).catch(function () { $("list").innerHTML = '<p class="neg">The scenarios could not be loaded or did not pass the integrity check. Please reload the page.</p>'; });
})();
