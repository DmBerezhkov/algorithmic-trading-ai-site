"""Rebuilds the generated parts of the site in the right order.
  python3 scripts/build_site.py          pages, tags, translations, sitemap
  python3 scripts/build_site.py --cards  also re-render the social cards (needs playwright and Chrome)"""
import subprocess, sys, pathlib
here = pathlib.Path(__file__).resolve().parent
steps = ["build_guides.py", "apply_layout.py", "seo.py", "build_research_i18n.py"] + (["make_cards.py"] if "--cards" in sys.argv else [])
for s in steps:
    print("==", s)
    subprocess.run([sys.executable, str(here / s)], check=True)
