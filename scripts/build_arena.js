/* Picks Risk Arena scenarios from play/data/candles.json (real OKX daily candles) and writes
   play/data/arena.json with a SHA-256 per scenario. Deterministic: same input, same output.
   Scenarios are chosen to teach (a trend, a range, a shock, a losing streak), so they are not
   evidence for or against any plan. Usage: node scripts/build_arena.js */
const fs = require("fs"), path = require("path"), crypto = require("crypto");
const A = require("../play/arena/core.js");
const root = path.join(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(root, "play/data/candles.json"), "utf8"));
const H = A.RULES.hold, PRE = 45, MIN = PRE;
let seed = 20261223;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const coins = D.coins.map(c => ({ ...c, k: A.decode(c) }));

const TYPES = {
  trend: { plan: "breakout", per: 3 }, range: { plan: "edges", per: 3 },
  shock: { plan: "nochase", per: 3 }, streak: { plan: "breakout", per: 3 },
  first: { plan: "breakout", per: 1, n: 3 }          // short first run: a losing trade, a skip, a winning trade
};
function points(c, t0, plan, N) {          // decision days, never overlapping an open trade
  const pts = []; let t = t0;
  while (pts.length < N) { if (t + H >= c.k.length) return null; pts.push(t); t += H + 1 + Math.floor(rnd() * 5); }
  const f = pts.map(p => A.facts(c.k, p)), s = f.map(x => A.signal(plan, x).action);
  const r = pts.map((p, i) => s[i] === "skip" ? null : A.replay(c.k, p, { action: s[i], stop: 2 * f[i].atrPct, size: 30 }, "keep"));
  return { pts, f, s, r };
}
function rate(type, c, q) {
  const N = q.pts.length;
  const trades = q.s.filter(x => x !== "skip").length;
  if (type !== "first" && (trades < 3 || trades > 4)) return -1;
  // near misses must not hinge on rounding
  if (q.f.some(f => Math.abs(f.close / f.hi - 1) < 0.002 || Math.abs(f.close / f.lo - 1) < 0.002 || Math.abs(f.pos - 0.2) < 0.02 || Math.abs(f.pos - 0.8) < 0.02 || Math.abs(f.rangeX - 2) < 0.08)) return -1;
  const a = c.k[q.pts[0]].c, z = c.k[q.pts[N - 1]].c, move = z / a - 1, res = q.r.map((x, i) => x && x.pnl / A.lossAtStop(30, A.dirOf(q.s[i]), 2 * q.f[i].atrPct)).filter(x => x !== null);   // in R
  const asked = q.r.filter(x => x && x.asked).length;
  if (type === "trend") return move > 0.35 && res.some(x => x < 0) ? move + asked * 0.3 : -1;
  if (type === "range") return Math.abs(move) < 0.08 && q.s.includes("long") && q.s.includes("short") && res.some(x => x < 0) ? 1 - Math.abs(move) + asked * 0.3 : -1;
  if (type === "shock") { const sh = q.f.filter((f, i) => f.rangeX > 2 && (f.close > f.hi || f.close < f.lo)).length; return sh >= 1 ? sh + Math.max(...q.f.map(f => f.rangeX)) / 10 + asked * 0.3 : -1; }
  if (type === "first") return q.s.join() === "long,skip,long" && res[0] < -0.9 && res[1] > 0.5 && q.f[0].rangeX < 1.6 ? 1 + res[1] / 10 + asked * 0.3 : -1;
  let run = 0, best = 0; res.forEach(x => { run = x < -0.35 ? run + 1 : 0; best = Math.max(best, run); });
  return best >= 3 ? best + asked * 0.3 - (res[0] < 0 ? 0 : 0.2) : -1;
}
const found = {}, used = [];
for (const type of Object.keys(TYPES)) {
  const all = [];
  for (let i = 0; i < 60000; i++) {
    const ci = Math.floor(rnd() * coins.length), c = coins[ci], t0 = MIN + Math.floor(rnd() * (c.k.length - MIN - 70));
    const q = points(c, t0, TYPES[type].plan, TYPES[type].n || 6); if (!q) continue;
    const v = rate(type, c, q); if (v > 0) all.push({ v, ci, q });
  }
  all.sort((x, y) => y.v - x.v);
  found[type] = [];
  for (const x of all) {
    const a = x.q.pts[0] - PRE, b = x.q.pts.at(-1) + H;
    if (found[type].some(y => y.ci === x.ci) || used.some(u => u.ci === x.ci && a < u.b && b > u.a)) continue;
    found[type].push(x); used.push({ ci: x.ci, a, b });
    if (found[type].length === TYPES[type].per) break;
  }
  if (found[type].length < TYPES[type].per) throw new Error("not enough scenarios: " + type);
}
const out = [];
for (const type of Object.keys(TYPES)) found[type].forEach((x, i) => {
  const c = coins[x.ci], a = x.q.pts[0] - PRE, b = x.q.pts.at(-1) + H;
  const s = { id: `${type}-${i + 1}`, version: 1, type, plan: TYPES[type].plan, coin: c.coin,
    start: new Date(Date.parse(c.start + "T00:00:00Z") + a * 864e5).toISOString().slice(0, 10),
    first_prev_close: a ? +c.k[a - 1].c.toPrecision(10) : c.first_prev_close, points: x.q.pts.map(p => p - a), c: c.c.slice(a, b + 1) };
  s.sha256 = crypto.createHash("sha256").update(A.canonical(s)).digest("hex");
  out.push(s);
  console.log(s.id, s.coin, s.start, x.q.s.join(","), x.q.r.map(r => r ? r.pnl.toFixed(1) : "-").join(" "), "asked", x.q.r.filter(r => r && r.asked).length);
});
fs.writeFileSync(path.join(root, "play/data/arena.json"), JSON.stringify({
  source: "OKX USDT perpetual swaps, daily candles, UTC days, public data", rules: A.RULES.version,
  format: "each candle: open, high, low, close in basis points of the previous close", scenarios: out }));
