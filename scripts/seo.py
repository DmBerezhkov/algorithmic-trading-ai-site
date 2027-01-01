"""Search and social tags for every page, structured data where missing, and the sitemap.
Each page gets one managed block in <head> between <!--SEO--> and <!--/SEO-->."""
import html, json, pathlib, re

SITE = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://dmberezhkov.github.io/algorithmic-trading-ai-site/"
TODAY = "2026-12-21"
CHANGED = {"play/": "2027-01-01", "play/storm-run/": "2027-01-01", "play/arena/": "2026-12-23", "play/candle/": "2026-12-28",
           "guides/": "2026-12-26", "guides/particle-filter/": "2026-12-26",
           "guides/particle-filter/zh/": "2026-12-26"}  # pages edited since TODAY

# path: title, description, social title, card: (kicker, card title, line, stat value, stat label), type
PAGES = {
 "": ("Algorithmic Trading AI: free crypto risk tools and research",
      "Size crypto trades with fees and slippage counted, keep a private trade journal and see every strategy we tested, failures included. No signals, no sign-up.",
      "Plan crypto trades with the real costs counted",
      ("Free tools · Open research log", "Plan crypto trades with the real costs counted", "Position sizing with fees, a private journal, every test published", "10.00", "USDT lost at the stop, costs included"), "website"),
 "play/": ("Risk Lab: trading challenges on real crypto charts",
      "Free trading simulations on real OKX history: size positions, place stops and stay disciplined. No sign-up, no prizes, no real orders.",
      "Risk Lab: trading challenges and simulations",
      ("Risk Lab", "Trading challenges on real history", "Practise sizing, stops and patience before real money is involved", "12", "scenarios scored on discipline"), "website"),
 "play/arena/": ("Risk Arena: a risk management simulator on real charts",
      "Six decisions on real crypto history with 2.50 USDT of planned risk. Long, short or skip: you are scored on discipline, costs and sizing, never on profit.",
      "Risk Arena: can you follow the plan?",
      ("Risk Lab", "Risk Arena", "Plan the risk, follow the plan. Scored on discipline", "2.50", "USDT of planned risk per decision"), "website"),
 "play/storm-run/": ("Storm Run: a 3D sailing game about crypto leverage",
      "Steer a yacht across a sea made of real Bitcoin prices. Hold Buy or Sell, choose 2× to 20× and see what sinks the boat. Free, no sign-up, no real money.",
      "Storm Run: the sea is a real Bitcoin chart", None, "website"),  # card: a picture of the game, kept by hand
 "play/candle/": ("Guess the next candle: a crypto chart game on real data",
      "Thirty real daily candles of a hidden coin: higher or lower tomorrow? Play 10 or 20 rounds, then challenge a friend on the same charts. Can you beat a coin?",
      "Guess the next candle on a real crypto chart",
      ("Play", "Guess the next candle", "30 real candles of a hidden coin. Higher or lower tomorrow?", "10", "or 20 rounds against a coin flip"), "website"),
 "play/quiz/": ("Trader or gambler? A 10-question quiz on trading habits",
      "Ten everyday trading situations, from a losing streak to a coin up 40 %. See which way your habits lean and why, with the numbers behind each answer.",
      "Trader or gambler? Ten questions about your habits",
      ("Play · Quiz", "Trader or gambler?", "Ten everyday situations. Which way do your habits lean?", "10", "questions, two minutes"), "website"),
 "play/puzzles/": ("Trading puzzles: real chart or shuffled, and risk riddles",
      "Spot the real chart next to a shuffled one, solve five risk riddles and test the 1 % a day myth. Short puzzles built on real OKX price data.",
      "Real chart or shuffled? Trading puzzles",
      ("Play · Puzzles", "Real chart or shuffled?", "Five risk riddles and the 1 % a day myth", "1 %", "a day: what it really adds up to"), "website"),
 "guides/": ("Trading guides: risk, costs and psychology | Algorithmic Trading AI",
      "Practical guides for crypto traders: position sizing with fees, break-even win rate, R-multiples, backtests, losing streaks, moving stops and FOMO.",
      "Guides for traders: risk, costs and psychology",
      ("Guides", "Guides for traders", "Risk, costs and testing · Trading psychology", "9", "guides, every number worked out"), "website"),
 "guides/position-size/": ("How to size a crypto position when fees and slippage count",
      "Size a crypto position from your risk and stop, then see how fees and slippage turn a planned 10 USDT loss into 13.19 USDT on a tight stop.",
      "How to size a crypto position when fees count",
      ("Guide · Risk and costs", "Position sizing after fees", "Why a tight stop makes the real loss bigger than planned", "13.19", "USDT lost on a 10 USDT plan"), "article"),
 "guides/break-even-win-rate/": ("Break-even win rate: how fees and tight stops move it",
      "What win rate does a 2:1 trade need once fees and slippage are paid? The formula, worked examples and why a tight stop pushes it from 33 % to 44 %.",
      "Break-even win rate: how fees and tight stops move it",
      ("Guide · Risk and costs", "Your break-even win rate", "The same 2:1 plan before and after costs", "44 %", "needed with a 0.5 % stop, not 33 %"), "article"),
 "guides/r-multiples/": ("R-multiples, and why 30 trades is the minimum",
      "Measure every trade in units of risk, read the average R after costs, and see why fewer than 30 trades cannot show whether a strategy has an edge.",
      "R-multiples, and why 30 trades is the minimum",
      ("Guide · Testing", "How to read results in R", "Average R after costs, and when a result is still noise", "30", "trades before any verdict"), "article"),
 "guides/reading-backtests/": ("How to read a trading backtest without being fooled",
      "Six questions to ask before trusting a backtest: costs, out-of-sample data, trade count, lucky coins, doubled costs and drawdowns. Real examples.",
      "How to read a trading backtest without being fooled",
      ("Guide · Testing", "Six questions to ask about a backtest", "Each with a real example from our research log", "6", "questions every backtest must answer"), "article"),
 "guides/losing-streaks/": ("Losing streaks: how long they get when nothing is wrong",
      "How long losing streaks get by chance, with a simulator: a strategy that wins 40 % of trades loses 8 in a row about half the time over 100 trades.",
      "Losing streaks: how long they get when nothing is wrong",
      ("Guide · Psychology", "How long can a losing streak last?", "Try the simulator with your own win rate", "49 %", "chance of 8+ losses in a row at a 40 % win rate"), "article"),
 "guides/revenge-trading/": ("Doubling up after losses: why winning it back loses more",
      "Doubling the stake after each loss in a 50/50 game: the typical account ends up 12 %, yet 44 % of traders lose everything within 200 trades.",
      "Doubling up after losses: why winning it back loses more",
      ("Guide · Psychology", "The cost of doubling up", "Many small wins, then one total loss", "44 %", "lost the whole account in 200 trades"), "article"),
 "guides/moving-the-stop/": ("Moving your stop: why it feels right and what it costs",
      "A plan earning +0.20R per trade drops to −0.10R when one losing trade in four is allowed to reach 3R. Why traders move stops and how to check yourself.",
      "Moving your stop: why it feels right and what it costs",
      ("Guide · Psychology", "What moving a stop costs", "Same entries, same win rate, a few bigger losses", "−0.10R", "per trade instead of +0.20R"), "article"),
 "guides/winning-streaks/": ("After a winning streak: confidence is not an edge",
      "Winning streaks appear in random sequences too. How to review a good run before you raise your position size, and why feeling sure is not an edge.",
      "After a winning streak: confidence is not an edge",
      ("Guide · Psychology", "After a winning streak", "Review the run before you raise the size", "5", "wins in a row happen by chance too"), "article"),
 "guides/chasing-pumps/": ("Buying after a big green day: what happened next on 63 coins",
      "After a +20 % day the typical coin was 3.7 % lower a week later. What happened next on 63 OKX coins, and how to size a trade if you still want in.",
      "Buying after a big green day: what happened next",
      ("Guide · Psychology", "What follows a 20 % jump?", "63 OKX coins, a week after a sharp rise", "−3.7 %", "typical move in the next 7 days"), "article"),
 "guides/particle-filter/": ("We tested a viral quant model on 63 coins. A simple one matched it",
      "A particle filter forecast next-day crypto volatility better than ATR, EWMA and GARCH. Then a plain regression matched it. All rules were set before the test.",
      "We tested a viral quant model. A simple one matched it",
      ("Guide · Testing", "We tested a viral quant model", "It beat ATR, EWMA and GARCH. Then a simple regression matched it", "63", "coins, judged once on 2024 to 2026"), "article"),
 "guides/particle-filter/zh/": ("我们用 63 个币种测试了一个爆火的量化模型，简单模型与它打成平手",
      "粒子滤波预测加密货币次日波动率，2024 至 2026 年优于 ATR、EWMA 和 GARCH，但一个只有四个参数的普通回归与它不相上下。测试规则事先写定。",
      "我们测试了一个爆火的量化模型，简单模型与它打成平手",
      ("量化测试", "我们测试了一个爆火的量化模型", "它胜过 ATR、EWMA 和 GARCH，却没能甩开一个简单回归", "63", "个币种，2024 至 2026 年只评判一次"), "article"),
 "market/": ("Crypto volatility, stop distances and funding rates today",
      "How far Bitcoin and 11 more coins may move in the next 24 hours, with a public record of every forecast. Plus stop distances, costs and funding rates.",
      "Crypto volatility, stop distances and funding today",
      ("Market conditions", "Volatility, stop distances and funding", "12 OKX perpetual swaps, refreshed every 4 hours", "12", "coins: BTC, ETH, SOL and more"), "website"),
 "research/": ("Crypto strategy research log: every test, with costs",
      "Out-of-sample results with fees, slippage and funding for every strategy we tested on OKX perpetual swaps, failures included. None has passed yet.",
      "Every crypto strategy we tested, with costs",
      ("Research log", "Every strategy we tested, with costs", "Out-of-sample results, failures included", "+153R → −2.7R", "a breakout once costs were doubled"), "website"),
 "paper/": ("Live paper record of two crypto strategy candidates",
      "Every hypothetical trade of the two closest strategy candidates on live OKX prices, with fees and slippage, losses included. Updated daily since 19 Dec 2026.",
      "Live paper record of two crypto strategy candidates",
      ("Paper record", "Live paper record", "Two candidates tracked forward on new prices, with costs", "180", "trades needed before a verdict"), "website"),
 "contact/": ("Contact and feedback | Algorithmic Trading AI",
      "Report a bug, suggest a tool or a game, or ask about our research. We read every message.",
      "Contact and feedback",
      ("Contact", "Tell us what to build next", "Bugs, ideas and questions about the research", "", ""), "website"),
}
EXTRA_SITEMAP = ["tools/"]  # Tools keeps its own tags (managed in trading_bot_saas)


def card_name(path):
    return (path.strip("/").replace("/", "-") or "home")


def block(path, title, desc, social, kind, locale="en_US", card=None):
    url = BASE + path
    img = f"{BASE}assets/cards/{card or card_name(path)}.png"
    e = html.escape
    return "\n".join([
        "<!--SEO-->",
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{url}">',
        '<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">',
        '<meta name="theme-color" content="#101725" media="(prefers-color-scheme: dark)">',
        f'<meta property="og:type" content="{kind}">',
        '<meta property="og:site_name" content="Algorithmic Trading AI">',
        f'<meta property="og:locale" content="{locale}">',
        f'<meta property="og:title" content="{e(social)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{e(social)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(social)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{img}">',
        "<!--/SEO-->"])


STRIP = [r"<!--SEO-->.*?<!--/SEO-->\n?", r"<title>.*?</title>\n?", r'<meta name="description"[^>]*>\n?', r'<link rel="canonical"[^>]*>\n?',
         r'<meta name="theme-color"[^>]*>\n?', r'<meta property="og:[^>]*>\n?', r'<meta name="twitter:[^>]*>\n?']


def jsonld(path, title, desc, kind):
    url = BASE + path
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Algorithmic Trading AI", "item": BASE}]
    parts = [p for p in path.strip("/").split("/") if p]
    for i in range(len(parts)):
        sub = "/".join(parts[:i + 1]) + "/"
        crumbs.append({"@type": "ListItem", "position": i + 2, "name": PAGES.get(sub, (sub,))[2] if sub in PAGES else sub, "item": BASE + sub})
    page = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": url, "inLanguage": "en",
            "isPartOf": {"@type": "WebSite", "name": "Algorithmic Trading AI", "url": BASE}}
    if path.startswith("play/") and path != "play/":
        page["@type"] = "WebPage"; page["about"] = {"@type": "Game", "name": PAGES[path][2]}
    data = [page]
    if len(crumbs) > 1:
        data.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs})
    return '<script type="application/ld+json" data-seo>' + json.dumps(data, ensure_ascii=False) + "</script>"


def apply():
    for path, (title, desc, social, card, kind) in PAGES.items():
        p = SITE / path / "index.html"
        s = p.read_text(encoding="utf-8")
        head_end = s.index("</head>")
        head = s[:head_end]
        for r in STRIP:
            head = re.sub(r, "", head, flags=re.S)
        head = re.sub(r'(<meta name="viewport"[^>]*>\n)', lambda m: m.group(1) + block(path, title, desc, social, kind, "zh_CN" if path.endswith("/zh/") else "en_US") + "\n", head, count=1)
        head = re.sub(r'<script type="application/ld\+json" data-seo>.*?</script>\n?', "", head, flags=re.S)
        rest = re.sub(r'<script type="application/ld\+json" data-seo>.*?</script>', "", s, flags=re.S)
        if "application/ld+json" not in rest:
            head += jsonld(path, title, desc, kind) + "\n"
        s = head + s[head_end:]
        p.write_text(s, encoding="utf-8")
        assert len(title) <= 70, (path, len(title))
        assert len(desc) <= 160, (path, len(desc))


def sitemap(research_langs):
    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{hl}" href="{BASE}research/{seg + "/" if seg else ""}"/>' for seg, hl in research_langs)
    alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}research/"/>'
    rows = []
    for path in list(PAGES) + EXTRA_SITEMAP:
        rows.append(f"  <url><loc>{BASE}{path}</loc><lastmod>{CHANGED.get(path, TODAY)}</lastmod>" + (alts if path == "research/" else "") + "</url>")
    for seg, hl in research_langs:
        if seg:
            rows.append(f"  <url><loc>{BASE}research/{seg}/</loc><lastmod>{TODAY}</lastmod>{alts}</url>")
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(rows) + "\n</urlset>\n", encoding="utf-8")


if __name__ == "__main__":
    apply()
    from build_research_i18n import LANGS
    sitemap([(seg, hl) for seg, hl, _, _ in LANGS])
    print("ok", len(PAGES), "pages")
