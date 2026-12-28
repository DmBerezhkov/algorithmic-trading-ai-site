/* Guess the next candle: which charts a game shows, what a challenge link holds, and what chance alone gives.
   A link is "#c=1.<rounds>.<chart number>.<score>.<data mark>". It sits after "#", so browsers never send it to a server.
   The score in it can be edited by hand: fine between friends, never a base for a leaderboard. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Candle = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var WINDOW = 30, LENGTHS = [10, 20];
  /* Correct answers that a coin flip stays within in about 96 % (20 rounds) and 98 % (10 rounds) of games. */
  var LUCK = { 10: { lo: 2, hi: 8, pct: 98, gap: 4 }, 20: { lo: 6, hi: 14, pct: 96, gap: 6 } };

  function random(seed) {                       // mulberry32: the same number always gives the same sequence
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function newSeed() { return Math.floor(Math.random() * 4294967296) >>> 0; }

  /* coins: the coins of candles.json, c = [open, high, low, close] in basis points of the previous close.
     Returns [{i: coin, t: last visible day}]. A day that closed unchanged has no right answer and is skipped;
     two charts of one game never share a day of the same coin. */
  function charts(coins, seed, rounds) {
    var r = random(seed), out = [];
    while (out.length < rounds) {
      var i = Math.floor(r() * coins.length), c = coins[i].c, t = WINDOW - 1 + Math.floor(r() * (c.length - WINDOW));
      if (c[t + 1][3] === 0) continue;
      if (out.some(function (x) { return x.i === i && Math.abs(x.t - t) <= WINDOW; })) continue;
      out.push({ i: i, t: t });
    }
    return out;
  }
  /* A short mark of the data set. If the data file changes, an old link would show other charts: the mark tells. */
  function mark(coins) {
    var h = 2166136261;
    function add(n) { h = Math.imul(h ^ (n & 0xffff), 16777619); }
    coins.forEach(function (x) {
      for (var j = 0; j < x.coin.length; j++) add(x.coin.charCodeAt(j));
      add(x.c.length); x.c.forEach(function (k) { add(k[0]); add(k[1]); add(k[2]); add(k[3]); });
    });
    return (h >>> 0).toString(36);
  }
  function link(g) { return "#c=" + [1, g.rounds, (g.seed >>> 0).toString(36), g.score, g.mark].join("."); }
  /* null: no challenge in the address. {error: true}: there is one, but it is damaged. */
  function read(hash) {
    if (!/^#c=/.test(hash || "")) return null;
    var m = /^#c=1\.(10|20)\.([0-9a-z]{1,7})\.(\d{1,2})\.([0-9a-z]{1,7})$/.exec(hash);
    if (!m) return { error: true };
    var g = { rounds: +m[1], seed: parseInt(m[2], 36), score: +m[3], mark: m[4] };
    return g.score > g.rounds || g.seed > 4294967295 ? { error: true } : g;
  }
  return { WINDOW: WINDOW, LENGTHS: LENGTHS, LUCK: LUCK, newSeed: newSeed, charts: charts, mark: mark, link: link, read: read };
});
