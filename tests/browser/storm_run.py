"""Storm Run in a real browser: start, trade, look around, wreck, calculator link. Needs playwright.
Usage: python3 tests/browser/storm_run.py"""
import functools, http.server, pathlib, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-proxy-server"])
    g = b.new_page(viewport={"width": 420, "height": 700}); bad = []
    g.on("pageerror", lambda e: bad.append(str(e)))
    g.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    g.on("request", lambda r: bad.append("outside request " + r.url) if "127.0.0.1" not in r.url and not r.url.startswith(("data:", "blob:")) else None)
    g.add_init_script("window.PAUSE=1;window.EV=[]")
    g.goto(f"http://127.0.0.1:{srv.server_port}/play/storm-run/"); g.wait_for_timeout(1500)
    g.evaluate("()=>{window.ataiEvent=n=>{EV.push(n)}}")
    step = lambda n: g.evaluate("n=>{for(let i=0;i<n;i++)STORM.tick(1/60);return {s:STORM.G.s,e:STORM.G.e,t:STORM.G.t,mode:STORM.mode}}", n)
    g.click("#go"); step(5)
    x = g.locator("#buy").bounding_box(); g.mouse.move(x["x"] + 20, x["y"] + 20); g.mouse.down()
    assert abs(step(60)["s"] - 5) < .01; g.mouse.up(); assert step(60)["s"] == 0
    g.click("#look"); a = step(60); assert step(60)["t"] == a["t"]; g.click("#back")
    g.click("#cam"); assert g.inner_text("#cam") == "At the wheel"; g.click("#cam")
    g.evaluate("STORM.lev=20;STORM.hold=1")
    for _ in range(40):
        if step(300)["mode"] == "wreck": break
    step(400); assert g.inner_text("#res h2").startswith("Wrecked after"), g.inner_text("#res h2")
    assert g.get_attribute("#calc", "href") == "../../tools/"
    assert g.evaluate("EV") == ["storm-start", "storm-wreck"], g.evaluate("EV")
    g.click("#again"); assert step(2)["mode"] == "play"
    assert not bad, bad
    b.close()
print("ok")
