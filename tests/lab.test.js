const test = require("node:test"), assert = require("node:assert");
const store = {}; global.localStorage = { getItem: k => k in store ? store[k] : null, setItem: (k, v) => { store[k] = v; }, removeItem: k => { delete store[k]; } };
const Lab = require("../assets/lab.js");
const m = (total, breaches = 0, costOk = 6) => ({ total, breaches, costOk });
test("XP is paid once per result, replays pay nothing", () => {
  Lab.reset(); assert.equal(Lab.arenaDone("trend-1", m(60), false, null), 40); assert.equal(Lab.arenaDone("trend-1", m(60), false, null), 0);
  assert.equal(Lab.arenaDone("trend-1", m(95), true, null), 40); assert.equal(Lab.arenaDone("trend-1", m(100), true, null), 0);
  assert.equal(Lab.arenaDone("trend-1", m(100), true, "2026-12-23"), 10); assert.equal(Lab.arenaDone("trend-1", m(100), true, "2026-12-23"), 0);
  assert.equal(Lab.award("candle"), 20); assert.equal(Lab.award("candle"), 0); assert.equal(Lab.status().xp, 110);
});
test("a worse replay never lowers the record", () => { Lab.arenaDone("trend-1", m(10, 6, 0), false, null); const a = Lab.load().arena["trend-1"]; assert.deepEqual([a.best, a.noBreach, a.clean, a.costOk], [100, true, true, 6]); });
test("damaged or blocked storage starts clean and does not throw", () => {
  store[Lab.KEY] = "{broken"; Lab.reset(); store[Lab.KEY] = "{broken"; assert.equal(Lab.status().xp, 0);
  store[Lab.KEY] = '{"v":9}'; assert.equal(Lab.status().xp, 0);
  store[Lab.KEY] = JSON.stringify({ v: 1, xp: { "game:quiz": 20, a: "x", b: 1e9 }, arena: { "trend-1": null, "trend-2": { best: 500 } } });
  assert.equal(Lab.status().xp, 20); assert.equal(Lab.status().played, 0);
  const s = localStorage.setItem; localStorage.setItem = () => { throw new Error("full"); }; Lab.reset(); assert.equal(Lab.award("quiz"), 20); assert.equal(Lab.status().xp, 20); localStorage.setItem = s; Lab.reset();
});
test("levels and the top level are reachable without daily tasks", () => {
  Lab.reset(); assert.equal(Lab.status().level, "Explorer");
  ["trend", "range", "shock", "streak"].forEach(t => [1, 2, 3].forEach(i => Lab.arenaDone(t + "-" + i, m(100), true, null)));
  const s = Lab.status(); assert.equal(s.level, "Strategy Researcher"); assert.ok(s.skills.slice(0, 4).every(x => x.have >= x.need)); Lab.reset();
});
test("daily task: same for a whole UTC day, all 12 scenarios within 12 days", () => {
  const ids = [...Array(12).keys()].map(String), d = Date.UTC(2026, 11, 23);
  assert.equal(Lab.daily(ids, d).id, Lab.daily(ids, d + 864e5 - 1).id); assert.equal(Lab.daily(ids, d).day, "2026-12-23");
  assert.equal(new Set([...Array(12).keys()].map(i => Lab.daily(ids, d + i * 864e5).id)).size, 12);
});
test("the first run is counted as started once per browser, and never after it was finished", () => {
  Lab.reset(); assert.equal(Lab.firstStart(), true); assert.equal(Lab.firstStart(), false); assert.equal(Lab.status().xp, 0);
  Lab.arenaDone("trend-1", m(60), false, null); assert.equal(Lab.firstStart(), false);
  Lab.reset(); Lab.arenaDone("first-1", m(93, 0, 2), true, null); assert.equal(Lab.firstStart(), false); Lab.reset();
});
