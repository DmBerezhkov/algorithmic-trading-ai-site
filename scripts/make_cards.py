"""Renders the 1200x630 social cards in assets/cards/ with headless Chrome (needs playwright and Chrome)."""
import asyncio, html, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from seo import PAGES, card_name
from build_research_i18n import LANGS, load

SITE = pathlib.Path(__file__).resolve().parents[1]
OUT = SITE / "assets" / "cards"
FONT = (SITE / "assets" / "fonts" / "inter-latin.woff2").as_uri()

TPL = """<!doctype html><html lang="{lang}" dir="{dir}"><head><meta charset="utf-8"><style>
@font-face{{font-family:InterW;src:url({font}) format("woff2");font-weight:100 900}}
*{{box-sizing:border-box;margin:0}}
html,body{{width:1200px;height:630px}}
body{{font-family:{family};color:#111e37;background:#fff;-webkit-font-smoothing:antialiased;overflow:hidden}}
.c{{position:relative;width:1200px;height:630px;padding:56px 64px 48px;display:grid;grid-template-rows:auto 1fr auto}}
.c:before{{content:"";position:absolute;inset:0;background-image:radial-gradient(#afc7ff 1.3px,transparent 1.4px);background-size:22px 22px;
 -webkit-mask-image:linear-gradient({maskdir},rgba(0,0,0,.55),transparent 62%);mask-image:linear-gradient({maskdir},rgba(0,0,0,.55),transparent 62%)}}
.top{{display:flex;align-items:center;gap:16px;font-weight:720;font-size:30px;letter-spacing:-.03em;position:relative;font-family:InterW,Inter,sans-serif}}
.top b{{color:#154ecc}}
.mid{{display:grid;grid-template-columns:{cols};gap:48px;align-items:center;position:relative}}
.k{{color:#154ecc;font-weight:650;font-size:26px;margin-bottom:18px}}
h1{{font-size:{h1}px;line-height:1.08;letter-spacing:{ls2};font-weight:740;color:#111e37}}
.l{{font-size:28px;line-height:1.35;color:#465873;margin-top:22px;font-weight:450}}
.s{{background:#edf3ff;border-radius:22px;padding:34px 30px;border-inline-start:8px solid #154ecc}}
.s b{{display:block;font-size:{statsize}px;line-height:1;font-weight:780;color:#154ecc;letter-spacing:-.03em;white-space:nowrap;direction:ltr;unicode-bidi:isolate;font-family:InterW,Inter,sans-serif;text-align:start}}
.s span{{display:block;font-size:24px;line-height:1.3;color:#25344e;margin-top:14px;font-weight:500}}
.f span[dir=ltr]{{font-family:InterW,Inter,sans-serif}}
.f{{display:flex;justify-content:space-between;align-items:center;font-size:22px;color:#536681;border-top:2px solid #e4e9f1;padding-top:22px;position:relative}}
.f i{{font-style:normal;color:#154ecc;font-weight:620}}
</style></head><body><div class="c">
<div class="top" dir="ltr"><svg width="54" height="54" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#154ecc"/><path d="M6 23 L13 15 L18 19 L26 9" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Algorithmic Trading <b>AI</b></span></div>
<div class="mid"><div><p class="k">{kicker}</p><h1>{title}</h1><p class="l">{line}</p></div>{stat}</div>
<div class="f"><span dir="ltr">dmberezhkov.github.io/algorithmic-trading-ai-site</span><i>{free}</i></div>
</div></body></html>"""


def page(kicker, title, line, value, label, lang="en", free="Free · No ads · No sign-up"):
    e = html.escape
    stat = f'<div class="s"><b>{e(value)}</b><span>{e(label)}</span></div>' if value else ""
    long_v = len(value) > 7
    family = {"ar": '"DejaVu Sans",InterW,sans-serif', "zh": 'InterW,"Noto Sans CJK SC",sans-serif', "vi": 'Inter,"DejaVu Sans",sans-serif'}.get(lang, 'InterW,Inter,"DejaVu Sans",sans-serif')
    rtl = lang == "ar"
    return TPL.format(lang=lang, dir="rtl" if rtl else "ltr", font=FONT, family=family, kicker=e(kicker), title=e(title), line=e(line),
                      stat=stat, free=e(free), cols="1fr 400px" if value else "1fr", h1=60 if len(title) > 34 else 68,
                      statsize=(44 if len(value) > 10 else 54) if long_v else 92, ls1="0" if rtl else "-.03em", ls2="0" if rtl else "-.035em",
                      maskdir="to right" if rtl else "to left")


async def render(jobs):
    from playwright.async_api import async_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        tmp = OUT / "_card.html"
        for name, doc in jobs:
            tmp.write_text(doc, encoding="utf-8")
            await pg.goto(tmp.as_uri()); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(OUT / f"{name}.png"))
        tmp.unlink()
        await b.close()


def jobs():
    out = [(card_name(path), page(*v[3], **({"lang": "zh", "free": "免费 · 无广告 · 无需注册"} if path.endswith("/zh/") else {}))) for path, v in PAGES.items() if v[3]]
    # Tools page lives in trading_bot_saas; its card is made here
    out.append(("tools", page("Free tools", "Position size calculator with fees counted", "A private trade journal and honest statistics", "7", "languages, no sign-up, no exchange keys")))
    for seg, hl, hlang, name in LANGS[1:]:
        tr = load(seg)
        if tr:
            c = tr["meta"]["card"]
            out.append((f"research-{seg}", page(c["kicker"], c["title"], c["line"], c["value"], c["label"], hlang, c["free"])))
    return out


if __name__ == "__main__":
    only = sys.argv[1:]
    asyncio.run(render([j for j in jobs() if not only or j[0] in only]))
    print("cards:", len(list(OUT.glob("*.png"))))
