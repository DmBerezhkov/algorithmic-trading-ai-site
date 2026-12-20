"""Shared page frame: head assets, header with navigation and theme switch, footer.
Used by build_guides.py and apply_layout.py so every page has the same chrome."""
import re

NAV = [("", "Overview"), ("tools/", "Free tools"), ("play/", "Play"), ("guides/", "Guides"),
       ("market/", "Market"), ("research/", "Research log")]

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


def header(pre, current):
    links = "".join(f'<a href="{pre}{href}"' + (' aria-current="page"' if key_of(href) == current else '') + f'>{label}</a>'
                    for href, label in NAV)
    return (f'<a class="skip" href="#content">Skip to content</a>\n'
            f'<header class="site"><div class="site-bar">\n'
            f'<a class="brand" href="{pre}">{LOGO}<span>Algorithmic Trading <b>AI</b></span></a>\n'
            f'<nav class="topnav" id="topnav" aria-label="Main">{links}</nav>\n'
            f'<div class="controls"><a class="give" href="{pre}#support">{ICON["heart"]}<span>Support</span></a>'
            f'<button type="button" id="themeBtn" aria-label="Switch theme" title="Switch theme">{ICON["moon"]}{ICON["sun"]}</button>'
            f'<button type="button" class="menu" id="menuBtn" aria-controls="topnav" aria-expanded="false" aria-label="Menu">{ICON["menu"]}</button></div>\n'
            f'</div></header>')


def key_of(href):
    return href.strip("/") or "home"


def footer(pre, extra=""):
    extra = f'<p>{extra}</p>' if extra else ""
    return (f'<footer class="site-foot"><div class="in">{extra}'
            f'<p>Education only, not investment advice. Trading crypto derivatives involves a high risk of loss.</p>'
            f'<nav aria-label="Footer"><span>© Algorithmic Trading AI</span><a href="{pre}contact/">Contact and feedback</a>'
            f'<a href="{pre}contact/#privacy">What we count</a><a href="{pre}#support">Support the project</a></nav>'
            f'</div></footer>')


def support_line(pre, text="Free to read. No ads, no sign-up, no cookies."):
    return (f'<aside class="support-line" aria-label="Support"><p>{text}</p>'
            f'<a href="{pre}#support">{ICON["heart"]}Support the project</a></aside>')
