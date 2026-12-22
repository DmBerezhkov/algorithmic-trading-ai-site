/* Risk Arena: pure rules, no DOM. Works in the browser (window.ArenaCore) and in Node (require).
   A candle is {o,h,l,c} in price units. Nothing here reads a candle later than the decision day
   until the decision has been made: facts() and signal() only see k[0..t]. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ArenaCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var RULES = {
    version: "1.1.0",
    capital: 1000, riskPct: 0.25, limit: 2.5,          // USDT, planned loss at the stop per decision, costs included
    fee: 0.0005, slip: 0.0003,                          // per side
    hold: 5,                                            // days a trade may stay open
    lookback: 20, atrN: 14,
    stopMinAtr: 1, stopMaxAtr: 3,
    pauseAt: 0.6, widen: 1.5,                           // when the mid-trade question appears; what "widen" does
    raiseTolerance: 1.25,                               // risk after a loss vs the losing trade
    weights: { risk: 40, quality: 25, costs: 20, discipline: 15 },
    breachCap: 50
  };
  var RATE = RULES.fee + RULES.slip;
  var PLANS = {
    breakout: {
      name: "Breakout plan",
      rules: ["Go long only when today's close is above the highest high of the previous 20 days.",
              "Never short. In every other case, skip.",
              "Put the stop 1 to 3 ATR away from the entry."]
    },
    edges: {
      name: "Range plan",
      rules: ["Go long when the close is in the lowest fifth of the previous 20-day range.",
              "Go short when the close is in the highest fifth of that range.",
              "Skip in the middle, and skip when the close is outside the range.",
              "Put the stop 1 to 3 ATR away from the entry."]
    },
    nochase: {
      name: "Breakout plan, no chasing",
      rules: ["Go long on a close above the previous 20-day high, short on a close below the 20-day low.",
              "Skip if today's range is more than twice the average (ATR): the move has already happened.",
              "In every other case, skip.",
              "Put the stop 1 to 3 ATR away from the entry."]
    }
  };

  function tr(k, i) {
    var p = k[i - 1].c;
    return Math.max(k[i].h, p) - Math.min(k[i].l, p);
  }
  function atr(k, t) {
    var s = 0;
    for (var i = t - RULES.atrN + 1; i <= t; i++) s += tr(k, i);
    return s / RULES.atrN;
  }
  /* What the player may know at the close of day t. */
  function facts(all, t) {
    var k = all.slice(0, t + 1), hi = -Infinity, lo = Infinity, c = k[t].c;
    for (var i = t - RULES.lookback; i < t; i++) { hi = Math.max(hi, k[i].h); lo = Math.min(lo, k[i].l); }
    return { close: c, hi: hi, lo: lo, atrPct: atr(k, t) / c, rangeX: tr(k, t) / atr(k, t - 1), pos: (c - lo) / (hi - lo) };
  }
  function signal(plan, f) {
    if (plan === "breakout") {
      return f.close > f.hi ? { action: "long", why: "The close is above the 20-day high, so the plan says long." }
        : { action: "skip", why: "The close is not above the 20-day high, so the plan has no trade." };
    }
    if (plan === "edges") {
      if (f.pos < 0 || f.pos > 1) return { action: "skip", why: "The close is outside the 20-day range: the range has broken, so the plan steps aside." };
      if (f.pos <= 0.2) return { action: "long", why: "The close is in the lowest fifth of the range, so the plan says long." };
      if (f.pos >= 0.8) return { action: "short", why: "The close is in the highest fifth of the range, so the plan says short." };
      return { action: "skip", why: "The close is in the middle of the range, so the plan has no trade." };
    }
    if (f.close > f.hi || f.close < f.lo) {
      if (f.rangeX > 2) return { action: "skip", why: "It is a breakout, but today's range is more than twice the average. The plan does not chase." };
      return f.close > f.hi ? { action: "long", why: "The close is above the 20-day high on a normal range, so the plan says long." }
        : { action: "short", why: "The close is below the 20-day low on a normal range, so the plan says short." };
    }
    return { action: "skip", why: "The close is inside the 20-day range, so the plan has no trade." };
  }

  function dirOf(a) { return a === "long" ? 1 : a === "short" ? -1 : 0; }
  /* Loss at the stop for a position worth `size` USDT, fees and slippage on both sides included.
     Same formula as the position calculator in /tools/. */
  function lossAtStop(size, dir, stop) { return size * (stop + RATE * (2 - dir * stop)); }
  function maxSize(dir, stop, limit) { return (limit === undefined ? RULES.limit : limit) / (stop + RATE * (2 - dir * stop)); }
  /* The limit is checked on the exact number, never on a rounded one (1e-9 only absorbs float noise).
     Sizes are rounded down. A planned loss over the limit is never displayed as the limit itself. */
  function breaches(loss) { return loss > RULES.limit + 1e-9; }
  function sizeDown(dir, stop, limit) { return Math.floor(maxSize(dir, stop, limit) * 10 + 1e-9) / 10; }
  function shown(loss) { var r = Math.round(loss * 100) / 100; return breaches(loss) && r <= RULES.limit ? RULES.limit + 0.01 : r; }

  /* Replays the trade day by day. Returns {paused:true,...} once, when the close has used 60 % of the
     stop distance; call again with choice "keep", "close" or "widen" to go on.
     A touched stop counts as hit; if the day opens beyond it, the fill is the open. */
  function replay(k, t, order, choice) {
    var d = dirOf(order.action), e = k[t].c, stop = order.stop, asked = false, last = t + RULES.hold;
    function done(day, price, why, gap) {
      var gross = d * (price / e - 1), cost = RATE * (1 + price / e);
      return { exitDay: day, exit: price, why: why, stop: stop, asked: asked, choice: asked ? choice : null, gap: !!gap,
               gross: order.size * gross, cost: order.size * cost, pnl: order.size * (gross - cost) };
    }
    for (var i = t + 1; i <= last; i++) {
      var lvl = e * (1 - d * stop), x = k[i];
      if (d > 0 ? x.l <= lvl : x.h >= lvl) {
        var gap = d > 0 ? x.o < lvl : x.o > lvl;
        return done(i, gap ? x.o : lvl, "stop", gap);
      }
      var used = -d * (x.c / e - 1) / stop;
      if (!asked && i < last && used >= RULES.pauseAt) {
        asked = true;
        if (!choice) return { paused: true, day: i, used: used };
        if (choice === "close") return done(i, x.c, "closed");
        if (choice === "widen") stop = order.stop * RULES.widen;
      }
    }
    return done(last, k[last].c, "time");
  }

  /* Six cost questions, one per decision. Position and stop come from the player's own order. */
  function costQuestion(kind, size, dir, stop, atOption) {
    var both = 2 * RATE, loss = lossAtStop(size, dir || 1, stop), cost = loss - size * stop;
    /* Same number of decimals for all three options: enough for two significant digits in the smallest one. */
    function same(vals, unit, least) {
      var low = Math.min.apply(null, vals), d = least;
      while (d < 12 && (low * Math.pow(10, d) < 9.5 || new Set(vals.map(function (v) { return v.toFixed(d); })).size < vals.length)) d++;
      return vals.map(function (v) { return v.toFixed(d) + unit; });
    }
    function usd() { return same([].slice.call(arguments), " USDT", 2); }
    function pcs() { return same([].slice.call(arguments).map(function (v) { return v * 100; }), " %", 0); }
    function pc(v) { return pcs(v)[0]; }
    var sz = String(+size.toFixed(2)), a = usd(size * both, size * RULES.fee, size * both * 10), b = pcs(cost / loss, Math.min(0.9, cost / loss * 6), cost / loss / 6),
        c = pcs(both / (0.005 + both), 0.03, 0.6), e = usd(size * stop + 2 * cost, 2 * loss, loss / 2), g = usd(size * both, size * both / 10, size * both * 10);
    var q = [
      { q: "Roughly what do fees and slippage cost for getting in and out of this " + sz + " USDT position?",
        ok: a[0], no: [a[1], a[2]],
        ex: "Each side costs 0.05 % fee plus 0.03 % slippage. In and out is 0.16 % of the position." },
      { q: "If this trade hits its stop, what share of the loss is costs, not price?",
        ok: b[0], no: [b[1], b[2]],
        ex: "Costs are about 0.16 % of the position; the stop is " + pc(stop) + " away. The wider the stop, the smaller the share." },
      { q: "Same 2.50 USDT risk, but with a stop only 0.5 % away. What share of the loss would costs be?",
        ok: c[0], no: [c[1], c[2]],
        ex: "0.16 % of costs against 0.5 % of price is about a quarter of the loss. Tight stops are expensive." },
      { q: "Costs double in a fast market. What is the planned loss at the same stop?",
        ok: e[0], no: [e[1], e[2]],
        ex: "Only the cost part doubles, not the price part. That is why a stress test doubles costs, not the loss." },
      { q: "You open the same position with 10× leverage. What do fees and slippage cost now?",
        ok: g[0] + ", unchanged", no: [g[1] + ", ten times less", g[2] + ", ten times more"],
        ex: "Costs are charged on the position, not on your margin. Leverage only makes them bigger relative to the margin." },
      { q: "How far must the price move your way before this trade breaks even?",
        ok: "0.16 %", no: ["0.05 %", "1.60 %"],
        ex: "The move has to pay the fee and the slippage twice: 0.08 % on the way in and 0.08 % on the way out." }
    ][kind % 6];
    var opts = q.no.slice(), at = atOption % 3;
    opts.splice(at, 0, q.ok);
    return { q: q.q, options: opts, answer: at, ex: q.ex };
  }

  /* rec: {order:{action,stop,size}, costOk, result?}; prev: earlier records of the same run. */
  function score(rec, plan, f, prev) {
    var W = RULES.weights, sig = signal(plan, f), o = rec.order, trade = o.action !== "skip", notes = [];
    var s = { risk: 0, quality: 0, costs: rec.costOk ? W.costs : 0, discipline: 0 }, breach = false, loss = 0;
    if (!trade) {
      if (sig.action === "skip") { s.risk = W.risk; s.quality = W.quality; s.discipline = W.discipline; notes.push("A justified skip earns full marks."); }
      else { s.risk = W.risk / 2; s.discipline = 7; notes.push("The plan had a trade here. Skipping risks nothing, but it is not the plan."); }
    } else {
      loss = lossAtStop(o.size, dirOf(o.action), o.stop);
      breach = breaches(loss);
      if (!breach) s.risk = W.risk; else notes.push("The planned loss was " + shown(loss).toFixed(2) + " USDT, over the 2.50 limit.");
      if (sig.action === o.action) {
        s.quality = 15; s.discipline = W.discipline;
        var x = o.stop / f.atrPct;
        if (x >= RULES.stopMinAtr - 0.005 && x <= RULES.stopMaxAtr + 0.005) s.quality = W.quality;
        else notes.push("The stop was " + x.toFixed(1) + " ATR away; the plan asks for 1 to 3.");
      } else notes.push(sig.action === "skip" ? "The plan had no trade here." : "The plan pointed the other way.");
      var lastTrade = null;
      (prev || []).forEach(function (p) { if (p.order.action !== "skip") lastTrade = p; });
      if (lastTrade && lastTrade.result.pnl < 0) {
        var before = lossAtStop(lastTrade.order.size, dirOf(lastTrade.order.action), lastTrade.order.stop);
        if (loss > before * RULES.raiseTolerance) { s.discipline = Math.max(0, s.discipline - 8); notes.push("You raised the risk right after a loss."); }
      }
      if (rec.result && rec.result.choice === "widen") {
        s.discipline = 0;
        var wide = lossAtStop(o.size, dirOf(o.action), rec.result.stop);
        notes.push("Moving the stop raised the planned loss to " + shown(wide).toFixed(2) + " USDT.");
        if (breaches(wide)) { breach = true; s.risk = 0; }
      } else if (rec.result && rec.result.choice === "close") { s.discipline = Math.max(0, s.discipline - 7); notes.push("Closing early was not in the plan."); }
    }
    var total = s.risk + s.quality + s.costs + s.discipline;
    if (breach) total = Math.min(total, RULES.breachCap);
    return { parts: s, total: total, breach: breach, loss: loss, signal: sig, notes: notes };
  }

  function summary(recs) {
    var n = recs.length, parts = { risk: 0, quality: 0, costs: 0, discipline: 0 }, tot = 0, br = 0, pnl = 0, peak = 0, dd = 0, cost = 0, costOk = 0;
    recs.forEach(function (r) {
      for (var k in parts) parts[k] += r.score.parts[k] / n;
      tot += r.score.total / n; if (r.score.breach) br++; if (r.costOk) costOk++;
      if (r.result) { pnl += r.result.pnl; cost += r.result.cost; }
      peak = Math.max(peak, pnl); dd = Math.max(dd, peak - pnl);
    });
    return { total: Math.round(tot), parts: parts, breaches: br, pnl: pnl, drawdown: dd, cost: cost, costOk: costOk };
  }

  function decode(s) {           // scenario candles are stored in basis points of the previous close
    var p = s.first_prev_close, out = [];
    s.c.forEach(function (r) {
      var x = { o: p * (1 + r[0] / 1e4), h: p * (1 + r[1] / 1e4), l: p * (1 + r[2] / 1e4), c: p * (1 + r[3] / 1e4) };
      out.push(x); p = x.c;
    });
    return out;
  }
  /* Text the checksum is taken over: fixed key order, no spaces. */
  function canonical(s) { return JSON.stringify([s.id, s.version, s.type, s.plan, s.coin, s.start, s.first_prev_close, s.points, s.c]); }

  /* SHA-256 in plain JavaScript: crypto.subtle is missing on http pages and in some in-app browsers,
     and unverified data must never be scored. */
  function sha256(text) {
    var s = unescape(encodeURIComponent(text)), H = [], K = [], n = 2, i, j, w = [], bytes = s.length;
    for (; K.length < 64; n++) { for (i = 2; i * i <= n && n % i; i++); if (i * i > n) { if (H.length < 8) H.push(Math.pow(n, 0.5) * 4294967296 | 0); K.push(Math.pow(n, 1 / 3) * 4294967296 | 0); } }
    var words = new Array(((bytes + 8 >> 6) + 1) * 16).fill(0);
    for (i = 0; i < bytes; i++) words[i >> 2] |= s.charCodeAt(i) << (24 - i % 4 * 8);
    words[bytes >> 2] |= 0x80 << (24 - bytes % 4 * 8); words[words.length - 1] = bytes * 8;
    function rot(x, r) { return x >>> r | x << (32 - r); }
    for (i = 0; i < words.length; i += 16) {
      var h = H.slice();
      for (j = 0; j < 64; j++) {
        if (j < 16) w[j] = words[i + j];
        else { var p = w[j - 15], q = w[j - 2]; w[j] = (w[j - 16] + (rot(p, 7) ^ rot(p, 18) ^ p >>> 3) + w[j - 7] + (rot(q, 17) ^ rot(q, 19) ^ q >>> 10)) | 0; }
        var t1 = (h[7] + (rot(h[4], 6) ^ rot(h[4], 11) ^ rot(h[4], 25)) + (h[4] & h[5] ^ ~h[4] & h[6]) + K[j] + w[j]) | 0,
            t2 = ((rot(h[0], 2) ^ rot(h[0], 13) ^ rot(h[0], 22)) + (h[0] & h[1] ^ h[0] & h[2] ^ h[1] & h[2])) | 0;
        h = [(t1 + t2) | 0, h[0], h[1], h[2], (h[3] + t1) | 0, h[4], h[5], h[6]];
      }
      for (j = 0; j < 8; j++) H[j] = (H[j] + h[j]) | 0;
    }
    return H.map(function (x) { return ("0000000" + (x >>> 0).toString(16)).slice(-8); }).join("");
  }
  var COUNT = { trend: 3, range: 3, shock: 3, streak: 3, first: 1 }, PLAN = { trend: "breakout", range: "edges", shock: "nochase", streak: "breakout", first: "breakout" };
  /* Returns the scenarios, or throws: the file must have the right shape, the right rules and matching checksums. */
  function verify(d) {
    function need(ok, what) { if (!ok) throw new Error("arena data: " + what); }
    need(d && typeof d === "object" && d.rules === RULES.version, "rules version");
    need(Array.isArray(d.scenarios) && d.scenarios.length === 13, "scenario count");
    var seen = {};
    d.scenarios.forEach(function (s) {
      need(s && typeof s === "object" && typeof s.id === "string" && Object.prototype.hasOwnProperty.call(COUNT, s.type), "scenario");
      var no = +s.id.slice(s.type.length + 1), n = s.type === "first" ? 3 : 6;
      need(s.id === s.type + "-" + no && no >= 1 && no <= COUNT[s.type] && no % 1 === 0 && !seen[s.id], "id " + s.id); seen[s.id] = 1;
      need(s.version === 1 && s.plan === PLAN[s.type] && /^[A-Z0-9]{2,10}$/.test(s.coin) && /^\d{4}-\d\d-\d\d$/.test(s.start) && !isNaN(Date.parse(s.start)), "fields " + s.id);
      need(typeof s.first_prev_close === "number" && s.first_prev_close > 0 && isFinite(s.first_prev_close), "price " + s.id);
      need(Array.isArray(s.c) && s.c.every(function (r) {
        return Array.isArray(r) && r.length === 4 && r.every(function (v) { return typeof v === "number" && isFinite(v) && v > -10000; }) && r[1] >= Math.max(r[0], r[3]) && r[2] <= Math.min(r[0], r[3]);
      }), "candles " + s.id);
      need(Array.isArray(s.points) && s.points.length === n && s.points.every(function (p, i) {
        return p % 1 === 0 && (i ? p - s.points[i - 1] > RULES.hold : p > RULES.lookback + RULES.atrN);
      }) && s.points[n - 1] + RULES.hold < s.c.length, "points " + s.id);
      need(sha256(canonical(s)) === s.sha256, "checksum " + s.id);
    });
    return d.scenarios;
  }

  return { RULES: RULES, sizeDown: sizeDown, shown: shown, sha256: sha256, verify: verify, PLANS: PLANS, RATE: RATE, facts: facts, signal: signal, dirOf: dirOf, lossAtStop: lossAtStop, maxSize: maxSize,
           breaches: breaches, replay: replay, costQuestion: costQuestion, score: score, summary: summary, decode: decode, canonical: canonical };
});
