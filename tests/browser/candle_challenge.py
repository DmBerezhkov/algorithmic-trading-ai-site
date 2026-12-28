"""Guess the next candle in a real browser: normal game, both friends of a challenge, damaged links, keyboard, records.
Usage: python3 tests/browser/candle_challenge.py [folder for screenshots]   (needs playwright and Chromium)"""
import functools, http.server, pathlib, re, sys, threading
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2]
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/play/candle/"
INIT = """window.EV=[];Object.defineProperty(window,'ataiEvent',{get(){return n=>EV.push(n)},set(){}});
Object.defineProperty(navigator,'share',{value:window.name==='share'?x=>{window.SHARED=x;return Promise.resolve()}:undefined,configurable:true});"""
errors = []


def page(b, **k):
    c = b.new_context(**k)
    c.add_init_script(INIT)
    p = c.new_page()
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    return p


def go(p, url=URL):
    p.goto("about:blank"); p.goto(url); p.wait_for_selector("#up:not([disabled])")


def shot(p, name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True); p.screenshot(path=str(SHOTS / f"{name}.png"), full_page=True)


def play(p, up=lambda i: True, keys=False):
    """Plays to the end; returns what each chart turned out to be, without Right / Wrong."""
    out, i = [], 0
    while True:
        p.wait_for_selector("#up:not([disabled])")
        p.keyboard.press("ArrowUp" if up(i) else "ArrowDown") if keys else p.click("#up" if up(i) else "#down")
        out.append(re.sub(r"^(Right|Wrong)\. ", "", p.inner_text("#verdict"))); i += 1
        last = "result" in p.inner_text("#next")
        p.keyboard.press("Enter") if keys else p.click("#next")
        if last:
            return out


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in (10, 20):
        a = page(b, viewport={"width": 1000, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
        go(a); shot(a, "start")
        a.evaluate("localStorage.setItem('candle_best','19')"); go(a)
        assert a.inner_text("#rounds") == "20", "20 rounds stay the default"
        a.click(f'.len button[data-n="{n}"]')
        first = play(a, keys=True)                                   # keyboard only
        assert len(first) == n
        score = int(a.inner_text("#final").split("/")[0])
        assert a.evaluate("localStorage.candle_best") == "19", "the old 20-round record is kept"
        assert (a.evaluate("localStorage.candle_best_10") == str(score)) == (n == 10)
        assert ("about 98 % of" if n == 10 else "about 96 % of") in a.inner_text("#bandNote")
        shot(a, f"end-{n}")
        a.click("#share"); a.wait_for_function("document.getElementById('share').textContent==='Link copied'")
        text = a.evaluate("navigator.clipboard.readText()"); link = text.split(" ")[-1]
        assert re.search(rf"#c=1\.{n}\.[0-9a-z]+\.{score}\.[0-9a-z]+$", link)
        coins = {x.split(" ")[0] for x in first}
        assert not any(c in link for c in coins), "the link must not name a coin"
        assert a.is_visible("#share")
        go(a, link); assert "already seen" in a.inner_text("#duelText")
        assert play(a) == first and a.inner_text("#versus").startswith("Practice run")
        assert not a.is_visible("#share") and "cannot be sent" in a.inner_text("#shareNote"), "a score with known answers cannot be sent"

        f = page(b, viewport={"width": 360, "height": 740}, color_scheme="dark", device_scale_factor=2)
        go(f, link); shot(f, f"friend-{n}")
        assert f.inner_text("#duelText").startswith(f"Your friend says: {score} of {n} correct.") and not f.is_visible("#len")
        f.click("#up"); one = re.sub(r"^(Right|Wrong)\. ", "", f.inner_text("#verdict")); got = f.inner_text("#correct")
        go(f, link)                                                  # closed after the first answer: goes on from the second chart
        assert f.inner_text("#round") == "2" and f.inner_text("#correct") == got and "back where you stopped" in f.inner_text("#duelText")
        assert [one] + play(f, lambda i: i % 3 > 0) == first, "same charts in the same order"
        assert f"to {score}." in f.inner_text("#versus"); shot(f, f"friend-end-{n}")
        assert f.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scrolling"
        assert f.evaluate("EV").count("candle-challenge-opened") == 1 and "candle-challenge-finished" in f.evaluate("EV")
        f.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})"); f.click("#share")
        assert "#c=1." in f.input_value("#linkBox")
        f.click("#again"); f.wait_for_selector("#up:not([disabled])")
        assert "#" not in f.url and not f.is_visible("#duel") and f.is_visible("#len")

    z = page(b, viewport={"width": 360, "height": 740})               # the balance hits zero before the last round
    for t in range(60):
        go(z); z.click('.lev button[data-lev="50"]')
        if len(play(z)) < 20:
            break
    else:
        raise AssertionError("no early end in 60 games")
    assert not z.is_visible("#share") and "ended before the last round" in z.inner_text("#shareNote")
    z.click("#again"); z.wait_for_selector("#up:not([disabled])")
    z.evaluate("localStorage.setItem('candle_run','{\"seed\":1,\"rounds\":20,\"st\":{\"round\":\"<b>\"}}')")
    go(z, URL + "#c=1.20.1.9." + link.split(".")[-1]); assert z.inner_text("#round") == "1", "a damaged saved run is ignored"
    for t in range(60):
        z.evaluate("localStorage.clear()"); go(z, URL + f"#c=1.20.{t + 1}.9." + link.split(".")[-1]); z.click('.lev button[data-lev="50"]')
        if len(play(z)) < 20:
            assert "stands" in z.inner_text("#versus") and not z.is_visible("#share"); break
    p = page(b, viewport={"width": 360, "height": 740})
    mark = link.split(".")[-1]
    for h, say in ((f"#c=1.20.abc.99.{mark}", "damaged"), ("#c=1.20.abc.9.zzz", "updated"), ("#c=<img src=x onerror=alert(1)>", "damaged"),
                   ("#c=1.20.abc.9.x%22%3E%3Cb%3Ehello", "damaged"), ("#c=1.20.abc.<b>9</b>.x", "damaged")):
        go(p, URL + h); t = p.inner_text("#duel")
        assert say in t and "hello" not in t and p.locator("#duel img, #duel b").count() == 0, (h, t)
        assert p.inner_text("#rounds") == "20"
    s = page(b, viewport={"width": 390, "height": 800}); s.goto(URL); s.evaluate("window.name='share'"); s.reload()
    s.click('.len button[data-n="10"]'); play(s); s.click("#share")
    assert "Same charts for you" in s.evaluate("SHARED.text") and "#c=1.10." in s.evaluate("SHARED.url")
    b.close()
assert not errors, errors
print("ok")
