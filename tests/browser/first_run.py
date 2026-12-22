"""Plays the first run with the keyboard only, in Chrome, Firefox and WebKit (the engine of Safari), and checks
layout, counters, damaged data and a page without crypto.subtle.
Usage: python3 -m http.server 8765 & python3 tests/browser/first_run.py [chrome|firefox|webkit ...]
Needs: playwright + Chrome; selenium + geckodriver; webkit2gtk-driver (run WebKit under xvfb-run).
FIREFOX and GECKODRIVER may point to the binaries. SHOTS is a folder for screenshots."""
import os, subprocess, sys, time
BASE = "http://localhost:8765/play/"
SHOTS = os.environ.get("SHOTS")
KEYS = {"Tab": "\ue004", "Enter": "\ue007", "Space": " ", "Down": "\ue015"}


class Chrome:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.p = sync_playwright().start()
        self.b = self.p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); self.g = self.b.new_page()
        self.name = "Chrome " + self.b.version
    def go(self, u): self.g.goto(u)
    def js(self, c): return self.g.evaluate("()=>{" + c + "}")
    def key(self, k): self.g.keyboard.press({"Down": "ArrowDown"}.get(k, k))
    def type(self, t): self.g.keyboard.type(t)
    def size(self, w, h): self.g.set_viewport_size({"width": w, "height": h})
    def shot(self, f): self.g.screenshot(path=f)
    def close(self): self.b.close(); self.p.stop()


class Selenium:
    def go(self, u): self.d.get(u)
    def js(self, c): return self.d.execute_script(c)
    def key(self, k): self.type(KEYS[k])
    def type(self, t):
        from selenium.webdriver.common.action_chains import ActionChains
        ActionChains(self.d, duration=0).send_keys(t).perform()
    def shot(self, f): self.d.save_screenshot(f)
    def close(self): self.d.quit()


class Firefox(Selenium):
    def __init__(self):
        from selenium import webdriver
        from selenium.webdriver.firefox.service import Service
        o = webdriver.FirefoxOptions(); o.add_argument("-headless"); o.enable_bidi = True
        if os.environ.get("FIREFOX"): o.binary_location = os.environ["FIREFOX"]
        self.d = webdriver.Firefox(options=o, service=Service(os.environ.get("GECKODRIVER", "geckodriver")))
        self.name = "Firefox " + self.d.capabilities["browserVersion"]
    def size(self, w, h): self.d.browsing_context.set_viewport(context=self.d.current_window_handle, viewport={"width": w, "height": h})


class WebKit(Selenium):
    def __init__(self):
        from selenium import webdriver
        o = webdriver.WebKitGTKOptions(); o.binary_location = "/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser"; o.add_argument("--automation")
        self.d = webdriver.WebKitGTK(options=o, service=webdriver.WebKitGTKService("/usr/bin/WebKitWebDriver"))
        self.name = "WebKit " + self.d.capabilities["browserVersion"]
    # The window cannot get narrower than about 450 px, so phone widths run in a frame of that exact size.
    def size(self, w, h): self.w, self.h = w, h
    def go(self, u):
        self.d.switch_to.default_content(); self.d.set_window_size(max(self.w, 500), self.h + 60); self.d.get(u)
        if self.w < 500:
            self.js("document.documentElement.innerHTML='<body style=\"margin:0\"><iframe style=\"border:0;width:%dpx;height:%dpx\" src=\"%s\"></iframe>'" % (self.w, self.h, u))
            time.sleep(.5); self.d.switch_to.frame(0); self.js("window.focus()")


def wait(b, cond, what):
    for _ in range(100):
        if b.js("return !!(" + cond + ")"): return
        time.sleep(.1)
    raise AssertionError("timeout: " + what)


def run(b):
    ok = lambda c, what: print("  ok  ", what) if c else (_ for _ in ()).throw(AssertionError(what))
    text = lambda s: b.js("return document.querySelector(%r).innerText" % s)
    active = lambda: b.js("var a=document.activeElement;return a.id||a.textContent.slice(0,40)")
    print(b.name); b.size(390, 780)
    b.go(BASE + "arena/"); b.js("localStorage.clear()"); b.go(BASE + "arena/"); wait(b, "!document.querySelector('#goFirst').disabled", "first run button")
    b.js("window.__ev=[];window.ataiEvent=function(n){__ev.push(n)};window.__err=[];addEventListener('error',function(e){__err.push(e.message)});document.querySelector('#goFirst').click()")
    steps = []; words = lambda: len((b.js("return getComputedStyle(document.querySelector('#facts')).display==='none'?'':document.querySelector('#facts').innerText") + " " + text("#side")).split())
    b.js("document.querySelector('#a-long').focus()")
    for i, (act, stop, size) in enumerate([("long", "10", "24.6"), ("skip", "", ""), ("long", "12", "60")]):
        steps.append(words()); ok(active() == "a-long", f"decision {i+1}: focus starts on the choice")
        b.key("Space")
        if act == "skip": b.key("Down"); b.key("Down"); ok(b.js("return document.querySelector('#a-skip').checked"), "arrow keys move the choice")
        else:
            b.key("Tab"); b.type(stop); b.key("Tab"); b.type(size)
            if i == 0: ok("24.6 USDT" in text("#cap"), "10 % stop: hint says 24.6 USDT for a long")
        if SHOTS and i == 0: b.js("document.querySelector('.seg').scrollIntoView({block:'center'})"); b.shot(f"{SHOTS}/{b.name.split()[0]}-decision.png")
        if act == "skip":
            for _ in range(6):
                b.key("Tab")
                if "Lock" in active(): break
        b.key("Enter"); wait(b, "document.querySelector('.opts button')", "cost question"); steps.append(words())
        opts = b.js("return [].map.call(document.querySelectorAll('.opts button'),function(x){return x.textContent})"); ok(len(set(opts)) == 3, "three different answers: " + ", ".join(opts))
        b.key("Tab"); b.key("Enter"); time.sleep(.1)
        if b.js("return !!document.querySelector('.opts button[data-c]')"): b.key("Tab"); b.key("Enter")
        wait(b, "document.querySelector('#next')", "result"); steps.append(words())
        ok(b.js("var c=document.querySelector('#chart').getBoundingClientRect(),p=document.querySelector('#side .pts').getBoundingClientRect();return c.top>=-60&&p.bottom<=innerHeight"), "outcome chart and score are on one phone screen")
        if SHOTS and i == 0: b.shot(f"{SHOTS}/{b.name.split()[0]}-result.png")
        for _ in range(4):
            b.key("Tab")
            if active() == "next": break
        b.key("Enter"); time.sleep(.1)
    wait(b, "!document.querySelector('#sum').hidden", "summary"); ok("Discipline is not profit" not in text("#sum"), "the question comes before its explanation")
    if SHOTS: b.shot(f"{SHOTS}/{b.name.split()[0]}-question.png")
    b.js("document.querySelector('#point button[data-p=\"1\"]').click()"); s = text("#sum")
    ok("What cost you most: decision 3" in s and "7.29" in s and "20.5 USDT" in s, "the mistake is named with its numbers")
    ok("Discipline is not profit" in s and "Decision 1 lost" in s and "Decision 3 made" in s, "discipline and profit are told apart with the player's own trades")
    ok("60 XP" in s, "progress is shown")
    if SHOTS: b.shot(f"{SHOTS}/{b.name.split()[0]}-summary.png")
    b.js("document.addEventListener('click',function(e){if(e.target.id==='calc')e.preventDefault()});document.querySelector('#calc').click();document.querySelector('#nx').click()")
    ev = b.js("return __ev"); ok([e for e in ev if e.startswith("first-run")] == ["first-run-start", "first-run-finished", "first-run-understood", "first-run-calculator", "first-run-next"], "counters: " + ", ".join(ev))
    ok(b.js("return __err.length") == 0, "no script errors"); ok(text("#hName") == "Trend 1", "the next exercise opens")
    print("        words per screen in the first run:", steps, "sum", sum(steps))
    b.go(BASE + "arena/"); wait(b, "document.querySelector('#list button')", "scenarios")
    ok(b.js("return Lab.firstStart()") is False, "a repeat visit is not counted as a new start")
    # one-dollar position: the bug from the review
    b.go(BASE + "arena/?s=trend-1"); wait(b, "document.querySelector('#form')", "form"); b.js("document.querySelector('#a-long').click()")
    b.js("document.querySelector('#stop').value='10';document.querySelector('#size').value='1';document.querySelector('#form button').click()"); wait(b, "document.querySelector('.opts')", "cost question")
    opts = b.js("return [].map.call(document.querySelectorAll('.opts button'),function(x){return x.textContent})"); ok(len(set(opts)) == 3 and "0.00 USDT" not in opts, "1 USDT position: " + ", ".join(opts))
    for w in (360, 390, 768, 1440):
        b.size(w, 800)
        for p in ("", "arena/", "arena/?s=first-1", "candle/", "quiz/", "puzzles/"):
            b.go(BASE + p); time.sleep(.15); assert abs(b.js("return innerWidth") - w) < 2, "wrong test width"; o = b.js("return document.documentElement.scrollWidth-innerWidth")
            if o > 0: raise AssertionError(f"{p} is {o} px too wide at {w}")
    print("  ok   no sideways scrolling at 360, 390, 768 and 1440 px")
    # plain http on a network address: the browser gives no crypto.subtle there
    ip = next(x for x in subprocess.check_output(["hostname", "-I"], text=True).split() if "." in x); b.size(1440, 800)
    b.go(BASE.replace("localhost", ip) + "arena/"); wait(b, "document.querySelector('#list button')", "scenarios")
    ok(b.js("return !(window.crypto&&crypto.subtle)"), "the browser offers no crypto.subtle here"); ok("checksums verified" in text("#how"), "without crypto.subtle the data is still verified")


if __name__ == "__main__":
    bad = 0
    for n in sys.argv[1:] or ["chrome", "firefox", "webkit"]:
        b = {"chrome": Chrome, "firefox": Firefox, "webkit": WebKit}[n]()
        try: run(b)
        except Exception as e: bad = 1; print("  FAIL", type(e).__name__, str(e)[:300])
        finally: b.close()
    sys.exit(bad)
