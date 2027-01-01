const test = require("node:test"), assert = require("node:assert"), fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "../play/storm-run"), D = require("../play/storm-run/data.js");
const read = f => fs.readFileSync(path.join(dir, f), "utf8"), game = read("game.js"), page = read("index.html");
const run = f => { let e = 1000; for (let i = 1; i < D.c.length; i++) { e *= 1 + f * (D.c[i] / D.c[i - 1] - 1); if (e <= 500) return { wreck: i }; } return { e }; };

test("data: six episodes, and each joins to its published first and last price", () => {
  assert.equal(D.m.length, 7); assert.equal(D.p.length, 6); assert.equal(D.m[0], 0); assert.equal(D.m[6], D.c.length - 1);
  D.p.forEach(([a, b], i) => assert.ok(Math.abs(D.c[D.m[i + 1]] / D.c[D.m[i]] - b / a) < 2e-4, "episode " + i));
  for (let i = 1; i < D.c.length; i++) assert.ok(Math.abs(D.c[i] / D.c[i - 1] - 1) < 0.08);
});
test("leverage: buying and waiting survives at 1×, sinks at 20×", () => {
  assert.ok(run(1).e > 900); assert.ok(run(20).wreck > 0);
});
test("the sea level uses past prices only", () => {
  // the same smoothing line as in game.js, checked to be there word for word
  assert.ok(game.includes("e+=(v-e)*.42;prof[i]=e"));
  const level = c => { let e = 0; return c.map(x => e += (Math.log(x / c[0]) - e) * 0.42); };
  const a = level(D.c), cut = 500, b = level(D.c.map((x, i) => i > cut ? 99 : x));
  assert.deepEqual(a.slice(0, cut + 1), b.slice(0, cut + 1));
  assert.ok(game.includes("if(dd>0.)return base+sl*15.*(1.-exp(-dd/15.));"), "ahead of the boat only the trend goes on");
});
test("the page is self-contained, says what it is and leads to the calculator", () => {
  assert.ok(!/<(script|link)[^>]+(src|href)="https?:\/\/(?!dmberezhkov\.github\.io)/.test(page.replace(/<link rel="canonical"[^>]*>/, "")));
  for (const m of page.matchAll(/<script (?:defer )?src="([^"]+)"/g)) assert.ok(fs.existsSync(path.join(dir, m[1])), m[1]);
  assert.match(page, /no real money, no orders, no prizes/); assert.match(page, /not investment advice/);
  assert.ok(game.includes('href="../../tools/"'));
  for (const f of ["index.html", "game.js", "yacht.js", "land.js", "skipper.js"]) assert.ok(!/RiskSail/i.test(read(f)), f);
});
