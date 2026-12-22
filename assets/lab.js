/* Risk Lab: progress kept in this browser only, and the candle chart shared by the hub and Risk Arena.
   XP are learning points: no money value, not transferable, never given for donations, trades or repeats. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Lab = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var KEY = "atai-lab-v1", mem = null;
  var LEVELS = [{ at: 0, name: "Explorer" }, { at: 120, name: "Risk Analyst" }, { at: 360, name: "Disciplined Trader" }, { at: 800, name: "Strategy Researcher" }];
  var XP = { done: 40, good: 20, top: 20, daily: 10, game: 20 };

  function blank() { return { v: 1, xp: {}, arena: {} }; }
  function valid(p) { return p && p.v === 1 && p.xp && typeof p.xp === "object" && p.arena && typeof p.arena === "object"; }
  function clean(p) {            // one damaged entry must not break the page
    Object.keys(p.xp).forEach(function (k) { if (!(p.xp[k] > 0 && p.xp[k] <= 40)) delete p.xp[k]; });
    Object.keys(p.arena).forEach(function (k) { var a = p.arena[k]; if (!a || typeof a !== "object" || !(a.best >= 0 && a.best <= 100) || !(a.costOk >= 0 && a.costOk <= 6)) delete p.arena[k]; });
    return p;
  }
  function load() {
    try { var p = JSON.parse(localStorage.getItem(KEY)); if (valid(p)) return clean(p); } catch (e) { /* storage off or damaged */ }
    return mem || blank();
  }
  function save(p) { mem = p; try { localStorage.setItem(KEY, JSON.stringify(p)); return true; } catch (e) { return false; } }
  function reset() { mem = null; try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } }
  /* Each id pays once, ever. Returns the points added now. */
  function give(p, id, n) { if (Object.prototype.hasOwnProperty.call(p.xp, id)) return 0; p.xp[id] = n; return n; }
  /* True once per browser: starts and finishes of the first run are counted by the same rule,
     so finished / started is the share of people who completed it. */
  function firstStart() { var p = load(); if (p.started || p.arena["first-1"]) return false; p.started = 1; save(p); return true; }
  function award(id) { var p = load(), n = give(p, "game:" + id, XP.game); if (n) save(p); return n; }
  function arenaDone(id, m, clean, daily) {
    var p = load(), a = p.arena[id] || { best: 0, noBreach: false, clean: false, costOk: 0 }, n = 0;
    n += give(p, "arena:" + id, XP.done);
    if (m.total >= 70) n += give(p, "arena:" + id + ":70", XP.good);
    if (m.total >= 90) n += give(p, "arena:" + id + ":90", XP.top);
    if (daily) n += give(p, "daily:" + daily, XP.daily);
    a.best = Math.max(a.best, m.total); a.noBreach = a.noBreach || m.breaches === 0; a.clean = a.clean || !!clean; a.costOk = Math.max(a.costOk, m.costOk);
    p.arena[id] = a; save(p); return n;
  }
  function status(p) {
    p = p || load();
    var xp = 0, k; for (k in p.xp) xp += +p.xp[k] || 0;
    var i = 0; while (i + 1 < LEVELS.length && xp >= LEVELS[i + 1].at) i++;
    var ids = Object.keys(p.arena), count = function (f) { return ids.filter(function (x) { return f(p.arena[x], x); }).length; };
    var cost = ids.reduce(function (s, x) { return s + (p.arena[x].costOk || 0); }, 0), has = function (x) { return p.xp["game:" + x] ? 1 : 0; };
    return {
      xp: xp, level: LEVELS[i].name, from: LEVELS[i].at, next: LEVELS[i + 1] || null, played: ids.length,
      skills: [
        { id: "risk", name: "Risk Control", have: count(function (a) { return a.noBreach; }), need: 3, how: "Finish 3 scenarios without breaking the risk limit" },
        { id: "cost", name: "Cost Awareness", have: cost, need: 15, how: "Answer 15 cost questions correctly" },
        { id: "disc", name: "Discipline", have: count(function (a) { return a.clean; }), need: 3, how: "Finish 3 scenarios with full discipline points" },
        { id: "draw", name: "Drawdown Control", have: count(function (a, x) { return x.indexOf("streak") === 0 && a.noBreach && a.clean; }), need: 2, how: "Get through 2 losing streaks without raising risk" },
        { id: "research", name: "Research Integrity", have: has("realchart") + has("candle"), need: 2, how: "Finish Real or shuffled and Guess the next candle" }
      ]
    };
  }
  /* Level, meter and skills, drawn the same way on the hub and after a scenario. */
  function progress(lvl, skills) {
    var s = status(), w = s.next ? (s.xp - s.from) / (s.next.at - s.from) * 100 : 100;
    lvl.innerHTML = '<p class="lvl">' + s.level + '</p><div class="meter" role="progressbar" aria-label="Progress to the next level" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(w) + '"><b style="width:' + w + '%"></b></div><p class="mut">' +
      s.xp + " XP" + (s.next ? ", " + (s.next.at - s.xp) + " to " + s.next.name : ", top level reached") + "</p>";
    skills.innerHTML = s.skills.map(function (k) {
      var h = Math.min(k.have, k.need), d = ""; if (k.need <= 5) for (var i = 0; i < k.need; i++) d += '<i class="' + (i < h ? "on" : "") + '"></i>';
      return "<li><div><b>" + k.name + "</b><span>" + k.how + '</span></div><div class="dots" role="img" aria-label="' + h + " of " + k.need + '">' + d + h + " / " + k.need + "</div></li>";
    }).join("");
  }
  /* The same scenario for everyone on a given UTC day. The short first run is never the daily one. */
  function daily(ids, now) {
    ids = ids.filter(function (x) { return x.indexOf("first") !== 0; });
    var d = Math.floor((now || Date.now()) / 864e5);
    return { day: new Date(d * 864e5).toISOString().slice(0, 10), id: ids[(d * 5) % ids.length] };
  }

  /* k: candles; base: price shown as 0 %; from: index of the first revealed candle; lines: [{v, color, label, dash}] */
  function chart(el, k, o) {
    var narrow = (el.clientWidth || 800) < 520, W = 800, H = narrow ? 620 : (o.height || 400), fs = narrow ? 24 : 12.5, mr = narrow ? 96 : 60, mt = 16, mb = 14, ml = 4;
    var slots = Math.max(o.slots || 0, k.length), cw = (W - ml - mr) / slots, hi = -1e9, lo = 1e9, s = "";
    k.forEach(function (x) { hi = Math.max(hi, x.h / o.base - 1); lo = Math.min(lo, x.l / o.base - 1); });
    var span0 = hi - lo;
    (o.lines || []).forEach(function (l) { if (l.fit) { hi = Math.max(hi, Math.min(l.v, hi + span0 * 0.35)); lo = Math.min(lo, Math.max(l.v, lo - span0 * 0.35)); } });
    var span = hi - lo || 1, y = function (v) { return mt + (hi - v) / span * (H - mt - mb); }, f = function (v) { return v.toFixed(1); };
    var step = 1; [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1].some(function (v) { step = v; return span / v <= 6; });
    for (var g = Math.ceil(lo / step); g * step <= hi + 1e-9; g++) {
      var v = g * step;
      s += '<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + f(y(v)) + '" y2="' + f(y(v)) + '" stroke="var(--rule)" stroke-width="' + (g === 0 ? 1.8 : 1) + '"/>' +
        '<text x="' + (W - mr + 7) + '" y="' + f(y(v) + fs / 3) + '" style="font-size:' + fs + 'px">' + (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(+(v * 100).toFixed(1)) + " %</text>";
    }
    if (o.from !== undefined && k.length > o.from) s += '<rect x="' + f(ml + cw * o.from) + '" y="' + mt + '" width="' + f(cw * (k.length - o.from)) + '" height="' + (H - mt - mb) + '" fill="var(--pale)" opacity=".7"/>';
    k.forEach(function (x, i) {
      var c = x.c >= x.o ? "var(--pos)" : "var(--neg)", cx = ml + cw * (i + 0.5), bw = Math.max(2, cw * 0.62), a = y(Math.max(x.o, x.c) / o.base - 1), b = y(Math.min(x.o, x.c) / o.base - 1);
      s += '<line x1="' + f(cx) + '" x2="' + f(cx) + '" y1="' + f(y(x.h / o.base - 1)) + '" y2="' + f(y(x.l / o.base - 1)) + '" stroke="' + c + '" stroke-width="' + (narrow ? 3 : 1.6) + '"/>' +
        '<rect x="' + f(cx - bw / 2) + '" y="' + f(a) + '" width="' + f(bw) + '" height="' + f(Math.max(1.6, b - a)) + '" rx="1.5" fill="' + c + '"/>';
    });
    (o.lines || []).forEach(function (l) {
      if (l.v > hi + 1e-9 || l.v < lo - 1e-9) return;
      s += '<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + f(y(l.v)) + '" y2="' + f(y(l.v)) + '" stroke="' + l.color + '" stroke-width="' + (narrow ? 3.4 : 1.8) + '"' + (l.dash ? ' stroke-dasharray="' + l.dash + '"' : "") + "/>";
      if (l.label) s += '<text x="' + (ml + 6) + '" y="' + f(y(l.v) + (l.below && y(l.v) + fs * 1.3 < H ? fs * 1.15 : -6)) + '" style="font-size:' + fs + "px;font-weight:650;fill:" + l.color + ';paint-order:stroke;stroke:var(--paper);stroke-width:' + (narrow ? 7 : 4) + 'px">' + l.label + "</text>";
    });
    el.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + (o.alt || "Daily candle chart") + '">' + s + "</svg>";
  }
  function share(text, url, btn) {
    if (navigator.share) { navigator.share({ title: "Risk Lab", text: text, url: url }).catch(function () { }); return; }
    var old = btn.textContent, ok = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = old; }, 2000); };
    var hand = function () { window.prompt("Copy this text:", text + " " + url); };
    if (navigator.clipboard) navigator.clipboard.writeText(text + " " + url).then(ok, hand); else hand();
  }
  return { load: load, reset: reset, award: award, firstStart: firstStart, arenaDone: arenaDone, status: status, daily: daily, progress: progress, chart: chart, share: share, LEVELS: LEVELS, KEY: KEY };
});
