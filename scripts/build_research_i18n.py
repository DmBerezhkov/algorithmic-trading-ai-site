"""Builds the translated copies of the research log from the English page.

research/index.html is the master. Every block of text on it (headings, paragraphs, list items, table cells,
captions) is a segment. scripts/i18n/research/en.json maps segment ids to the English text; one file per
language maps the same ids to the translation. Numbers-only cells follow per-language patterns.

  python3 scripts/build_research_i18n.py --extract   add new English segments to en.json
  python3 scripts/build_research_i18n.py             build research/<lang>/index.html, list missing segments
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from layout import header, footer

SITE = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://dmberezhkov.github.io/algorithmic-trading-ai-site/"
DIR = SITE / "scripts" / "i18n" / "research"
MASTER = SITE / "research" / "index.html"
# path segment, hreflang, html lang, name in its own language
LANGS = [("", "en", "en", "English"), ("es", "es", "es", "Español"), ("pt-br", "pt-BR", "pt-BR", "Português"),
         ("tr", "tr", "tr", "Türkçe"), ("vi", "vi", "vi", "Tiếng Việt"), ("id", "id", "id", "Bahasa Indonesia"),
         ("ar", "ar", "ar", "العربية")]
BLOCK = re.compile(r'<(h1|h2|h3|p|li|td|th|figcaption|summary|dt|dd)((?:\s[^>]*)?)>(.*?)</\1>|<span class="badge">(.*?)</span>', re.S)
GLOBE = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
         '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3Z"/></svg>')


def has_words(t):
    return re.search(r"[A-Za-z]{2,}", re.sub(r"<[^>]+>", "", t)) is not None


def main_part(s):
    a = s.index("<main"); b = s.index("</main>")
    return a, b


def segments(s):
    a, b = main_part(s)
    out = []
    for m in BLOCK.finditer(s, a, b):
        inner = m.group(3) if m.group(3) is not None else m.group(4)
        t = inner.strip()
        if t and has_words(t):
            out.append(t)
    return list(dict.fromkeys(out))


def chart_strings(s):
    js = s[s.index("var DATA="):]
    js = js[:js.index("};") + 2]
    return list(dict.fromkeys(re.findall(r'"(?:title|name)":"([^"]+)"', js)))


def load(name):
    """en.json is the generated master. Translations are plain text, one entry per line:
    '@key value' for titles and interface words (@meta.title, @ui.nav.home, @pat.pct_year, @card.title ...),
    'sNNN text' for segments. Lines starting with # are comments."""
    j = DIR / f"{name}.json"
    if j.exists():
        return json.loads(j.read_text(encoding="utf-8"))
    t = DIR / f"{name}.txt"
    if not t.exists():
        return {}
    out = {"seg": {}, "meta": {"card": {}}, "ui": {}, "patterns": {}}
    for line in t.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, _, val = line.partition(" ")
        val = val.strip()
        if key.startswith("@meta."):
            out["meta"][key[6:]] = val
        elif key.startswith("@card."):
            out["meta"]["card"][key[6:]] = val
        elif key.startswith("@ui."):
            out["ui"][key[4:]] = val
        elif key.startswith("@pat."):
            out["patterns"][key[5:]] = val
        elif re.fullmatch(r"s\d{3}", key):
            out["seg"][key] = val
    return out


def extract():
    DIR.mkdir(parents=True, exist_ok=True)
    s = MASTER.read_text(encoding="utf-8")
    en = load("en")
    seg = en.setdefault("seg", {}); known = {v: k for k, v in seg.items()}
    n = max([int(k[1:]) for k in seg] or [0])
    for t in segments(s) + chart_strings(s):
        if t in known or pattern_only(t):
            continue
        n += 1; seg[f"s{n:03d}"] = t; known[t] = f"s{n:03d}"
    (DIR / "en.json").write_text(json.dumps(en, ensure_ascii=False, indent=1), encoding="utf-8")
    print("segments:", len(seg))


PATTERNS = {  # id: regex on the English cell text
    "trades_per": r"([\d,]+) trades, ([+\-−]?[\d.]+R) / trade",
    "range_per": r"([+\-−]?[\d.]+R) to ([+\-−]?[\d.]+R) / trade",
    "pct_year": r"([+\-−]?[\d.]+) % a year",
    "pct_trade": r"([+\-−]?[\d.]+) % per trade",
    "pct_day": r"([+\-−]?[\d.]+) % per day",
    "k_of": r"(\d+) of (\d+)",
    "v_long": r"([A-Za-z]=[\d.]+) long only",
    "v_ls": r"([A-Za-z]=[\d.]+) long\+short",
    "v_lsl": r"([A-Za-z]=[\d.]+) long/short",
    "v_daily": r"([A-Za-z]=[\d.]+) daily",
    "v_weekly": r"([A-Za-z]=[\d.]+) weekly",
    "keep": r"(L=\d+ BTC>SMA\d+)",
}
DEFAULT_PATTERNS = {"keep": "{0}"}


def pattern_only(t):
    return any(re.fullmatch(p, t) for p in PATTERNS.values())


def translate_block(t, tr, pats, missing):
    for pid, p in PATTERNS.items():
        m = re.fullmatch(p, t)
        if m:
            tpl = pats.get(pid, DEFAULT_PATTERNS.get(pid))
            return tpl.format(*m.groups()) if tpl else (missing.append(t) or t)
    key = tr["_rev"].get(t)
    if key and key in tr["seg"]:
        return tr["seg"][key]
    missing.append(t)
    return t


def rel(url, depth):
    if re.match(r"(?:[a-z]+:|#|/)", url):
        return url
    return "../" * depth + url


def lang_nav(cur_seg, label):
    links = []
    for seg, hl, hlang, name in LANGS:
        if seg == cur_seg:
            links.append(f'<a href="./" lang="{hlang}" aria-current="true">{name}</a>')
            continue
        href = (f"{seg}/" if seg else "./") if not cur_seg else (f"../{seg}/" if seg else "../")
        links.append(f'<a href="{href}" lang="{hlang}" hreflang="{hl}">{name}</a>')
    return f'<!--LANGS--><nav class="langs" aria-label="{label}">{GLOBE}{"".join(links)}</nav><!--/LANGS-->'


def alternates():
    out = [f'<link rel="alternate" hreflang="{hl}" href="{BASE}research/{seg + "/" if seg else ""}">' for seg, hl, _, _ in LANGS]
    out.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}research/">')
    return "<!--ALT-->" + "\n".join(out) + "<!--/ALT-->"


def frame(s, seg_path, hlang, t, depth):
    """Head links, language links, translated header and footer."""
    s = re.sub(r"<!--ALT-->.*?<!--/ALT-->\n?", "", s, flags=re.S)
    s = s.replace('<link rel="canonical"', alternates() + '\n<link rel="canonical"', 1)
    s = re.sub(r"<!--LANGS-->.*?<!--/LANGS-->", "", s, flags=re.S)
    s = re.sub(r"(<main[^>]*>\n)", lambda m: m.group(1) + lang_nav(seg_path, t.get("langs", "Language")) + "\n", s, count=1)
    pre = "../" * depth
    s = re.sub(r'<a class="skip".*?</header>', lambda m: header(pre, "research", t), s, count=1, flags=re.S)
    s = re.sub(r'<footer class="site-foot">.*?</footer>', lambda m: footer(pre, t=t), s, count=1, flags=re.S)
    if depth == 2:
        s = s.replace(f'href="{pre}research/" aria-current="page"', 'href="./" aria-current="page"')
    return s


def build():
    s0 = MASTER.read_text(encoding="utf-8")
    # English master gets the language links and alternates too
    MASTER.write_text(frame(s0, "", "en", {}, 1), encoding="utf-8")
    s0 = MASTER.read_text(encoding="utf-8")
    en = load("en")["seg"]
    report = {}
    for seg_path, hl, hlang, name in LANGS[1:]:
        tr = load(seg_path)
        if not tr:
            print("no translation file:", seg_path); continue
        tr["_rev"] = {v: k for k, v in en.items()}
        tr.setdefault("seg", {})
        pats, meta, ui = tr.get("patterns", {}), tr["meta"], tr.get("ui", {})
        missing = []
        s = s0
        a, b = main_part(s)
        body = BLOCK.sub(lambda m: (f'<{m.group(1)}{m.group(2)}>{translate_block(m.group(3).strip(), tr, pats, missing)}</{m.group(1)}>'
                                    if m.group(3) is not None and m.group(3).strip() and has_words(m.group(3))
                                    else (f'<span class="badge">{translate_block(m.group(4).strip(), tr, pats, missing)}</span>'
                                          if m.group(4) is not None else m.group(0))), s[a:b])
        if hlang == "ar":  # keep signed numbers such as +0.10R or −35 % readable inside right-to-left text
            body = "".join(part if part.startswith("<") else
                           re.sub(r"(?<![\w\u2066])([+\-−]\d[\d.]*(?:R| ?%)?)", "\u2066\\1\u2069", part)
                           for part in re.split(r"(<[^>]+>)", body))
        if hlang == "tr":  # Turkish writes the sign before the percent sign: −%21.8
            body = re.sub(r"%([+\-−])(\d)", r"\1%\2", body)
        s = s[:a] + body + s[b:]
        # chart titles and series names
        def js(m):
            key = tr["_rev"].get(m.group(2))
            return f'"{m.group(1)}":"{tr["seg"].get(key, m.group(2))}"' if key else m.group(0)
        i = s.index("var DATA="); j = s.index("};", i)
        s = s[:i] + re.sub(r'"(title|name)":"([^"]+)"', js, s[i:j]) + s[j:]
        # head
        url = f"{BASE}research/{seg_path}/"
        s = re.sub(r'<html lang="[^"]*"[^>]*>', f'<html lang="{hlang}"' + (' dir="rtl"' if hlang == "ar" else '') + '>', s, count=1)
        s = re.sub(r"<title>.*?</title>", f"<title>{meta['title']}</title>", s, count=1)
        for prop in ("description", "og:description", "twitter:description"):
            s = re.sub(rf'(<meta (?:name|property)="{prop}" content=")[^"]*', lambda m: m.group(1) + meta["description"], s)
        for prop in ("og:title", "twitter:title"):
            s = re.sub(rf'(<meta (?:name|property)="{prop}" content=")[^"]*', lambda m: m.group(1) + meta["og_title"], s)
        s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, s)
        s = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, s)
        s = re.sub(r'(<meta property="og:locale" content=")[^"]*', lambda m: m.group(1) + meta["locale"], s)
        s = s.replace("assets/cards/research.png", f"assets/cards/research-{seg_path}.png")
        s = re.sub(r'(<meta property="og:image:alt" content=")[^"]*', lambda m: m.group(1) + meta["og_title"], s)
        s = s.replace('"inLanguage": "en"', f'"inLanguage": "{hlang}"')
        from seo import PAGES as SEO_PAGES
        en_title, en_desc = SEO_PAGES["research/"][0], SEO_PAGES["research/"][1]
        s = s.replace(f'"name": "{en_title}", "description": "{en_desc}", "url": "{BASE}research/"',
                      f'"name": "{meta["title"]}", "description": "{meta["description"]}", "url": "{url}"')
        # relative links one level deeper
        s = re.sub(r'((?:href|src)=")([^"]*)"', lambda m: f'{m.group(1)}{rel(m.group(2), 1)}"', s)
        s = frame(s, seg_path, hlang, ui, 2)
        out = SITE / "research" / seg_path / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(s, encoding="utf-8")
        report[seg_path] = sorted(set(missing))
    for k, v in report.items():
        print(f"{k}: {len(v)} missing" + ("".join(f"\n   - {x[:90]}" for x in v[:12]) if v else ""))


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else build()
