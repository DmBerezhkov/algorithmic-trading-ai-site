const test = require("node:test"), assert = require("node:assert");
const C = require("../play/candle/core.js"), coins = require("../play/data/candles.json").coins, MARK = C.mark(coins);
test("the same link always gives the same charts; another number gives others", () => {
  assert.deepEqual(C.charts(coins, 123456, 20), C.charts(coins, 123456, 20));
  assert.notDeepEqual(C.charts(coins, 123456, 20), C.charts(coins, 123457, 20));
  assert.deepEqual(C.charts(coins, 1, 10).map(x => coins[x.i].coin + ":" + x.t), ["AVAX:35","LINK:2345","TRX:692","AVAX:1647","ADA:2377","ADA:1183","ETH:982","SOL:357","ADA:188","DOGE:1809"]);
});
test("every chart has 30 past days and a next day that moved; no overlap inside a game", () => {
  for (let s = 0; s < 3000; s++) {
    const g = C.charts(coins, s * 1431655, 20); assert.equal(g.length, 20);
    g.forEach((x, n) => {
      const c = coins[x.i].c; assert.ok(x.t >= C.WINDOW - 1 && x.t + 1 < c.length); assert.notEqual(c[x.t + 1][3], 0);
      g.slice(0, n).forEach(y => assert.ok(y.i !== x.i || Math.abs(y.t - x.t) > C.WINDOW));
    });
  }
});
test("the last day of the data can be asked too", () => {
  const seen = new Set(); for (let s = 0; s < 40000; s++) C.charts(coins, s, 10).forEach(x => { if (x.t + 2 === coins[x.i].c.length) seen.add(x.i); });
  assert.ok(seen.size > 0);
});
test("a link survives the round trip", () => {
  for (const g of [{ rounds: 10, seed: 0, score: 0, mark: MARK }, { rounds: 20, seed: 4294967295, score: 20, mark: MARK }]) assert.deepEqual(C.read(C.link(g)), g);
});
test("no challenge, and damaged or edited links", () => {
  assert.equal(C.read(""), null); assert.equal(C.read("#content"), null);
  for (const h of ["#c=", "#c=1.20.abc.21." + MARK, "#c=1.15.abc.5." + MARK, "#c=1.20.zzzzzzz.5." + MARK, "#c=2.20.abc.5." + MARK, "#c=1.20.abc.5", "#c=1.20.abc.5.x<b>", "#c=1.20.abc.-5." + MARK, "#c=1.10.abc.5." + MARK + "%20hello"]) assert.deepEqual(C.read(h), { error: true }, h);
});
test("the data mark changes with one candle", () => {
  const copy = JSON.parse(JSON.stringify(coins)); copy[3].c[100][3] += 1; assert.notEqual(C.mark(copy), MARK);
});
test("coin-flip ranges and gaps are what the binomial distribution gives", () => {
  const choose = (n, k) => { let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return r; };
  const inside = (n, lo, hi) => { let s = 0; for (let k = lo; k <= hi; k++) s += choose(n, k); return s / 2 ** n; };
  for (const n of C.LENGTHS) { const K = C.LUCK[n];
    assert.equal(Math.round(100 * inside(n, K.lo, K.hi)), K.pct);
    assert.ok(inside(2 * n, n - K.gap, n + K.gap) >= 0.95 && inside(2 * n, n - K.gap + 1, n + K.gap - 1) < 0.95); }
});
