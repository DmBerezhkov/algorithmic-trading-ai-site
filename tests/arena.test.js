const test = require("node:test"), assert = require("node:assert"), fs = require("fs"), path = require("path"), crypto = require("crypto");
const A = require("../play/arena/core.js"), Calc = require("../tools/core.js");
const J = JSON.parse(fs.readFileSync(path.join(__dirname, "../play/data/arena.json")));
const L = A.RULES.limit;
const order = (action, stop, share = 1) => ({ action, stop, size: Math.floor(A.maxSize(A.dirOf(action), stop, L * share) * 100) / 100 });
const perfect = (s, tweak = {}) => {
  const k = A.decode(s), recs = [];
  s.points.forEach((t, i) => {
    const f = A.facts(k, t), sig = A.signal(s.plan, f).action;
    const rec = { order: sig === "skip" ? { action: "skip" } : order(sig, 2 * f.atrPct), costOk: true };
    if (sig !== "skip") rec.result = A.replay(k, t, rec.order, tweak.choice || "keep");
    rec.score = A.score(rec, s.plan, f, recs); recs.push(rec);
  });
  return recs;
};

test("data: 12 scenarios and a first run, checksums match, decisions never overlap", () => {
  assert.equal(J.scenarios.length, 13); assert.equal(J.scenarios.filter(s => s.type === "first").length, 1); assert.equal(J.rules, A.RULES.version);
  for (const s of J.scenarios) {
    assert.equal(crypto.createHash("sha256").update(A.canonical(s)).digest("hex"), s.sha256, s.id);
    assert.equal(s.points.length, s.type === "first" ? 3 : 6);
    s.points.forEach((p, i) => i && assert.ok(p - s.points[i - 1] > A.RULES.hold));
    assert.ok(s.points.at(-1) + A.RULES.hold < s.c.length && s.points[0] > A.RULES.lookback + A.RULES.atrN);
  }
});
test("data: scenario candles are the published OKX candles", () => {
  const D = JSON.parse(fs.readFileSync(path.join(__dirname, "../play/data/candles.json")));
  for (const s of J.scenarios) {
    const c = D.coins.find(x => x.coin === s.coin), a = Math.round((Date.parse(s.start) - Date.parse(c.start)) / 864e5);
    assert.deepEqual(s.c, c.c.slice(a, a + s.c.length), s.id);
  }
});
test("no look-ahead: changing every later candle changes nothing the player sees", () => {
  for (const s of J.scenarios) for (const t of s.points) {
    const k = A.decode(s), before = A.facts(k, t);
    for (let i = t + 1; i < k.length; i++) k[i] = { o: 1, h: 1e9, l: 1e-9, c: 5 };
    assert.deepEqual(A.facts(k, t), before);
  }
});
test("risk formula equals the position calculator in Tools", () => {
  for (const [entry, stop] of [[100, 95], [100, 99.5], [100, 108], [2, 1.7]]) {
    const r = Calc.buildPositionPlan({ balance: 1000, riskPct: 0.25, entry, stop, feePct: 0.05, slippagePct: 0.03, costsInRisk: true });
    const d = stop < entry ? 1 : -1, x = Math.abs(entry - stop) / entry;
    assert.ok(Math.abs(A.maxSize(d, x) - r.notional) < 0.01);
    assert.ok(Math.abs(A.lossAtStop(r.notional, d, x) - r.lossAtStop) < 0.001);
  }
});
test("following the plan scores 100 in every scenario, whatever the profit", () => {
  let losing = 0;
  for (const s of J.scenarios) { const m = A.summary(perfect(s)); assert.equal(m.total, 100, s.id); assert.equal(m.breaches, 0); if (m.pnl < 0) losing++; }
  assert.ok(losing >= 3);
});
test("breaking the limit caps the decision at 50, even when the trade wins", () => {
  const s = J.scenarios.find(x => x.type === "trend"), k = A.decode(s);
  const t = s.points.find(p => A.signal(s.plan, A.facts(k, p)).action === "long"), f = A.facts(k, t);
  const o = { action: "long", stop: 2 * f.atrPct, size: 900 }, r = A.score({ order: o, costOk: true, result: A.replay(k, t, o, "keep") }, s.plan, f, []);
  assert.ok(r.breach && r.parts.risk === 0 && r.total <= 50);
});
test("one cent of rounding is not a breach, two are", () => {
  assert.equal(A.breaches(2.504), false); assert.equal(A.breaches(2.506), true);
});
test("skipping everything does not pay", () => {
  for (const s of J.scenarios) {
    const k = A.decode(s), recs = s.points.map(t => { const rec = { order: { action: "skip" }, costOk: true }; rec.score = A.score(rec, s.plan, A.facts(k, t), []); return rec; });
    assert.ok(A.summary(recs).total < 80, s.id);
  }
});
test("widening the stop is a breach at full risk and costs the discipline points", () => {
  let seen = 0;
  for (const s of J.scenarios) for (const r of perfect(s, { choice: "widen" })) if (r.result && r.result.asked) {
    seen++; assert.equal(r.score.parts.discipline, 0); assert.ok(r.score.breach && r.score.total <= 50);
  }
  assert.ok(seen >= 6);
});
test("raising the risk after a loss costs discipline points", () => {
  const f = { close: 110, hi: 100, lo: 80, atrPct: 0.05, rangeX: 1, pos: 1.5 };
  const lost = { order: order("long", 0.1, 0.5), result: { pnl: -1 } };
  const r = A.score({ order: order("long", 0.1), costOk: true, result: { pnl: 1 } }, "breakout", f, [lost]);
  assert.equal(r.parts.discipline, 7); assert.equal(r.breach, false);
});
test("replay: stop, gap through the stop, time exit, and costs on both sides", () => {
  const c = (o, h, l, x) => ({ o, h, l, c: x }), flat = c(100, 101, 99, 100), o = { action: "long", stop: 0.05, size: 100 };
  const hit = A.replay([flat, c(100, 101, 94, 96), flat, flat, flat, flat], 0, o); assert.equal(hit.exit, 95); assert.ok(Math.abs(hit.pnl + A.lossAtStop(100, 1, 0.05)) < 1e-9);
  assert.equal(A.replay([flat, c(90, 91, 89, 90), flat, flat, flat, flat], 0, o).exit, 90);
  const time = A.replay([flat, flat, flat, flat, flat, flat], 0, o); assert.equal(time.why, "time"); assert.ok(Math.abs(time.pnl + 0.16) < 1e-9);
  const near = [flat, c(100, 100, 96, 96.5), flat, flat, flat, flat];
  assert.equal(A.replay(near, 0, o).paused, true); assert.equal(A.replay(near, 0, o, "close").why, "closed");
});
test("cost questions: one right answer, three different options, for all stops and sizes", () => {
  for (let kind = 0; kind < 6; kind++) for (const stop of [0.01, 0.05, 0.12, 0.3]) for (const size of [8, 30, 200]) for (let at = 0; at < 3; at++) {
    const q = A.costQuestion(kind, size, 1, stop, at);
    assert.equal(new Set(q.options).size, 3, JSON.stringify([kind, stop, size, q.options])); assert.equal(q.answer, at);
  }
});
