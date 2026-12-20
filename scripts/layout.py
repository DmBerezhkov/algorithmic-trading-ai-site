"""Shared page frame: head assets, header with navigation and theme switch, footer.
Used by build_guides.py and apply_layout.py so every page has the same chrome."""
import re

NAV = [("", "nav.home"), ("tools/", "nav.tools"), ("play/", "nav.play"), ("guides/", "nav.guides"),
       ("market/", "nav.market"), ("research/", "nav.research")]
EN = {"nav.home": "Overview", "nav.tools": "Free tools", "nav.play": "Play", "nav.guides": "Guides", "nav.market": "Market",
      "nav.research": "Research log", "support": "Support", "support.long": "Support the project", "skip": "Skip to content",
      "menu": "Menu", "nav.main": "Main", "nav.footer": "Footer", "theme.dark": "Switch to dark theme",
      "theme.light": "Switch to light theme", "contact": "Contact and feedback", "privacy": "What we count",
      "disclaimer": "Education only, not investment advice. Trading crypto derivatives involves a high risk of loss."}

LOGO = ('<svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#154ecc"/>'
        '<path d="M6 23 L13 15 L18 19 L26 9" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
ICON = dict(
    moon='<svg class="i-moon" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M20.8 14a8.95 8.95 0 0 1-10.9-11A9 9 0 1 0 20.8 14Z"/></svg>',
    sun='<svg class="i-sun" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg>',
    menu='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>',
    heart='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M20.3 5.5c-2.3-2.3-6-1.9-8.3.9-2.3-2.8-6-3.2-8.3-.9-2.5 2.6-2 6 .5 8.5L12 21l7.8-7c2.5-2.5 3-5.9.5-8.5Z"/></svg>',
)

THEME_INIT = ('<script>try{var t=localStorage.getItem("atai-theme");document.documentElement.dataset.theme='
              't||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light")}catch(e){}</script>')


def head_assets(pre):
    return (f'<link rel="preload" href="{pre}assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="stylesheet" href="{pre}assets/site.css">\n{THEME_INIT}\n'
            f'<script defer src="{pre}assets/site.js"></script>')


def header(pre, current, t=None):
    t = {**EN, **(t or {})}
    links = "".join(f'<a href="{pre}{href}"' + (' aria-current="page"' if key_of(href) == current else '') + f'>{t[key]}</a>'
                    for href, key in NAV)
    return (f'<a class="skip" href="#content">{t["skip"]}</a>\n'
            f'<header class="site"><div class="site-bar">\n'
            f'<a class="brand" href="{pre}" dir="ltr">{LOGO}<span>Algorithmic Trading <b>AI</b></span></a>\n'
            f'<nav class="topnav" id="topnav" aria-label="{t["nav.main"]}">{links}</nav>\n'
            f'<div class="controls"><a class="give" href="{pre}#support">{ICON["heart"]}<span>{t["support"]}</span></a>'
            f'<button type="button" id="themeBtn" data-to-dark="{t["theme.dark"]}" data-to-light="{t["theme.light"]}" aria-label="{t["theme.dark"]}" title="{t["theme.dark"]}">{ICON["moon"]}{ICON["sun"]}</button>'
            f'<button type="button" class="menu" id="menuBtn" aria-controls="topnav" aria-expanded="false" aria-label="{t["menu"]}">{ICON["menu"]}</button></div>\n'
            f'</div></header>')


def key_of(href):
    return href.strip("/") or "home"


def footer(pre, extra="", t=None):
    t = {**EN, **(t or {})}
    extra = f'<p>{extra}</p>' if extra else ""
    return (f'<footer class="site-foot"><div class="in">{extra}'
            f'<p>{t["disclaimer"]}</p>'
            f'<nav aria-label="{t["nav.footer"]}"><span dir="ltr">© Algorithmic Trading AI</span><a href="{pre}contact/">{t["contact"]}</a>'
            f'<a href="{pre}contact/#privacy">{t["privacy"]}</a><a href="{pre}#support">{t["support.long"]}</a></nav>'
            f'</div></footer>')


def support_line(pre, text="Free to read. No ads, no sign-up, no cookies."):
    return (f'<aside class="support-line" aria-label="Support"><p>{text}</p>'
            f'<a href="{pre}#support">{ICON["heart"]}Support the project</a></aside>')
