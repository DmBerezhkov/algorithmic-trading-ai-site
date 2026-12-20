# Research journal: language and search checks

English is the source of truth, at /research/. The other six versions use the
same languages as Tools: es, pt-BR, tr, vi, id and ar. Each version has a
crawlable static URL, a self-canonical, a link for every language and a
reciprocal hreflang set (including English as x-default). The sitemap lists
each URL. The journal uses Arabic RTL layout without reversing chart axes.

When publishing a result, update all seven versions together. Preserve the
pre-registered criteria, cost assumptions, caveats and queryable numbers;
only translate display copy and chart labels. Keep linked protocols, result
JSON and source code in their original locations. If a protocol or paper-ledger
page is not translated, label it as English on departure.

Each Research language has a 1200 × 630 PNG in assets/social; the other pages
use art by section. Do not imply a return or qualified strategy in metadata.
After any update run `python3 scripts/check_site_metadata.py` from the repo.
After deploying, check the public locale URLs and sitemap. Search engines and
social crawlers decide when to refresh snippets and cards.
