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
test("the limit is checked before rounding, sizes are rounded down, an excess is never displayed as 2.50", () => {
  assert.equal(A.breaches(2.5), false); assert.equal(A.breaches(2.5001), true); assert.equal(A.breaches(2.504), true);
  assert.equal(A.sizeDown(1, 0.1), 24.6); assert.equal(A.sizeDown(-1, 0.1), 24.5);          // reviewer's figures
  assert.equal(A.breaches(A.lossAtStop(24.6, -1, 0.1)), true); assert.equal(A.shown(2.5001), 2.51); assert.equal(A.shown(2.4902), 2.49); assert.equal(A.shown(7.2902), 7.29);
  for (const d of [1, -1]) for (let bp = 20; bp <= 9000; bp++) {
    const st = bp / 1e4, z = A.sizeDown(d, st);
    assert.equal(A.breaches(A.lossAtStop(z, d, st)), false, `${d} ${st}`); assert.equal(A.breaches(A.lossAtStop(z + 0.1, d, st)), true, `${d} ${st}`);
  }
});
test("the sizing formula shown to the player never leads to a breach", () => {
  for (const d of [1, -1]) for (let bp = 20; bp <= 9000; bp++) {
    const st = bp / 1e4, z = Math.floor(2.5 / (st * (d < 0 ? 1.0008 : 1) + 0.0016) * 10 + 1e-9) / 10;
    assert.equal(A.breaches(A.lossAtStop(z, d, st)), false, `${d} ${st}`);
  }
});
test("a gap through the stop: actual loss above the plan, flagged, score unchanged", () => {
  const c = (o, h, l, x) => ({ o, h, l, c: x }), flat = c(100, 101, 99, 100), o = { action: "long", stop: 0.05, size: 40 };
  const f = { close: 110, hi: 100, lo: 80, atrPct: 0.05, rangeX: 1, pos: 1.5 };
  const gap = A.replay([flat, c(90, 91, 89, 90), flat, flat, flat, flat], 0, o), clean = A.replay([flat, c(100, 101, 94, 96), flat, flat, flat, flat], 0, o);
  assert.equal(gap.gap, true); assert.equal(clean.gap, false); assert.ok(-gap.pnl > 1.9 * A.lossAtStop(40, 1, 0.05));
  const s = r => A.score({ order: o, costOk: true, result: r }, "breakout", f, []); assert.equal(s(gap).total, 100); assert.deepEqual(s(gap), s(clean));
});
test("built-in SHA-256 equals Node's, with no browser crypto needed", () => {
  for (const t of ["", "abc", "a".repeat(55), "b".repeat(56), "c".repeat(64), "Δ€".repeat(500), JSON.stringify(J)]) assert.equal(A.sha256(t), crypto.createHash("sha256").update(t).digest("hex"));
});
test("verify() accepts the shipped file and refuses every kind of damage", () => {
  assert.equal(A.verify(J).length, 13);
  const copy = () => JSON.parse(JSON.stringify(J)), sign = s => { s.sha256 = A.sha256(A.canonical(s)); };
  const bad = { "changed candle": d => { d.scenarios[0].c[50][3] += 1; }, "changed point": d => { d.scenarios[0].points[1] += 1; }, "no checksum": d => { delete d.scenarios[3].sha256; },
    "old rules": d => { d.rules = "1.0.0"; }, "missing scenario": d => { d.scenarios.pop(); }, "scenario list is not a list": d => { d.scenarios = {}; },
    // these carry a valid checksum, so only the structure check can catch them
    "signed: impossible candle": d => { const s = d.scenarios[0]; s.c[50][1] = s.c[50][2] - 1; sign(s); }, "signed: text in a candle": d => { const s = d.scenarios[0]; s.c[50][0] = "1"; sign(s); },
    "signed: markup in the coin name": d => { const s = d.scenarios[0]; s.coin = "<img src=x>"; sign(s); }, "signed: overlapping decisions": d => { const s = d.scenarios[0]; s.points[1] = s.points[0] + 2; sign(s); },
    "signed: decision past the end": d => { const s = d.scenarios[0]; s.points[5] = s.c.length - 1; sign(s); }, "signed: duplicate id": d => { d.scenarios[1] = d.scenarios[0]; }, "signed: wrong plan": d => { const s = d.scenarios[0]; s.plan = "edges"; sign(s); } };
  for (const [name, f] of Object.entries(bad)) { const d = copy(); f(d); assert.throws(() => A.verify(d), /arena data/, name); }
  for (const d of [null, [], "x", {}, 5]) assert.throws(() => A.verify(d));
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
  for (let kind = 0; kind < 6; kind++) for (const stop of [0.002, 0.003, 0.005, 0.01, 0.05, 0.12, 0.3, 0.6, 0.9]) for (const size of [1, 1.01, 1.5, 2, 3, 5, 8, 24.6, 30, 200, 999.99, 12345, 100000]) for (const dir of [1, -1]) for (let at = 0; at < 3; at++) {
    const q = A.costQuestion(kind, size, dir, stop, at), tag = JSON.stringify([kind, stop, size, dir, q.options]);
    assert.equal(new Set(q.options).size, 3, tag); assert.equal(q.answer, at);
    for (const o of q.options) assert.ok(parseFloat(o) > 0, "an option reads as zero: " + tag);
    if (kind === 0) assert.ok(Math.abs(parseFloat(q.options[at]) / (size * 0.0016) - 1) < 0.05, tag);
  }
});
