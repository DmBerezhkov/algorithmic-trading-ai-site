"""Puts the shared header, footer and site.css on the hand-written pages.
Safe to run again: it replaces the frame it added before."""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from layout import head_assets, header, footer

SITE = pathlib.Path(__file__).resolve().parents[1]
PAGES = {  # path: (prefix to site root, current nav item, main width class)
    "market/index.html": ("../", "market", "wide"),
    "research/index.html": ("../", "research", ""),
    "paper/index.html": ("../", "research", ""),
    "play/index.html": ("../", "play", "hub"),
    "play/arena/index.html": ("../../", "play", "wide"),
    "play/candle/index.html": ("../../", "play", "narrow"),
    "play/quiz/index.html": ("../../", "play", "narrow"),
    "play/puzzles/index.html": ("../../", "play", "narrow"),
    "contact/index.html": ("../", "", "narrow"),
}
# base rules now in assets/site.css; page-specific rules stay
DROP = [r":root\{--bg", r"@media \(prefers-color-scheme:dark\)\{:root\{--bg", r"\*\{box-sizing", r"body\{", r"main\{",
        r"nav\{", r"h1\{", r"\.lead\{", r"\.badge\{display:inline-block;font-size:13px", r"\.card\{", r"ul\{", r"\.mut\{",
        r"\.tw\{", r"table\{", r"th,td\{", r"th\{", r"td\.n\{", r"\.pass\{", r"footer\{", r"\.nav-sup\{", r"\.support\{",
        r":root\{--heart", r"nav a\.nav-sup", r":root\{--s1", r"@media \(prefers-color-scheme:dark\)\{:root\{--s1",
        r"\.ch\{", r"\.ch \.lg\{", r"\.ch \.plot\{", r"\.ch svg text\{", r"\.ch \.tip\{", r"\.ch \.tip b\{"]
KEEP_CHART = """.ch{margin:18px 0 0}.ch figcaption{font-size:15px;margin:0 0 6px;color:var(--ink);font-weight:600}
.ch .lg{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--sub);margin:2px 0 4px}.ch .lg i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-inline-end:6px}
.ch .plot{position:relative}.ch svg{display:block;width:100%;height:auto;overflow:visible;touch-action:pan-y}
.ch svg text{font-size:11px;font-variant-numeric:tabular-nums}
.ch .tip{position:absolute;top:0;pointer-events:none;border:1px solid;border-radius:8px;padding:6px 9px;font-size:13px;line-height:1.45;white-space:nowrap;display:none;font-variant-numeric:tabular-nums}
.ch .tip b{font-weight:600}"""


def clean_style(css):
    out, had_chart = [], False
    for line in css.split("\n"):
        if any(re.match(p, line) for p in DROP):
            had_chart = had_chart or line.startswith(".ch")
            continue
        out.append(line)
    if had_chart:
        out.insert(1, KEEP_CHART)
    return "\n".join(out)


def apply(rel, pre, cur, width):
    p = SITE / rel
    s = p.read_text(encoding="utf-8")
    # head
    s = re.sub(r'<link rel="preload" href="[^"]*inter-latin\.woff2"[^>]*>\n<link rel="stylesheet" href="[^"]*site\.css">\n<script>try\{.*?</script>\n<script defer src="[^"]*site\.js"></script>\n', "", s, flags=re.S)
    m = re.search(r'<link rel="stylesheet"|<style>|<script defer src="[^"]*count\.js"', s)
    s = s[:m.start()] + head_assets(pre) + "\n" + s[m.start():]
    s = s.replace('<meta name="theme-color" content="#0d1117">', '')
    s = re.sub(r"<style>\n?(.*?)</style>", lambda m: "<style>\n" + clean_style(m.group(1)) + "</style>", s, count=1, flags=re.S)
    # header: old top nav, or a frame added earlier
    s = re.sub(r'<a class="skip".*?</header>\n', "", s, count=1, flags=re.S)
    cls = f' class="{width}"' if width else ""
    s = re.sub(r'<main[^>]*>\n(?:<nav[^>]*>.*?</nav>\n)?', header(pre, cur) + f'\n<main id="content" tabindex="-1"{cls}>\n', s, count=1, flags=re.S)
    # footer: keep any page-specific note, move the rest to the shared footer
    def foot(m):
        t = m.group(1)
        t = re.sub(r"©\s*Algorithmic Trading AI\.?", "", t)
        t = re.sub(r'\s*·\s*<a href="[^"]*contact/">Contact and feedback</a>', "", t).strip(" ·")
        return f'<p class="mut small">{t}</p>\n' if t else ""
    s = re.sub(r"<footer>(.*?)</footer>\n?", foot, s, count=1, flags=re.S)
    s = re.sub(r'<footer class="site-foot">.*?</footer>\n?', "", s, flags=re.S)
    s = s.replace("</main>", "</main>\n" + footer(pre), 1)
    p.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    for rel, args in PAGES.items():
        apply(rel, *args)
        print("ok", rel)
