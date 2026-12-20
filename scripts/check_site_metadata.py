"""Verify indexable pages, Research locales and social cards. No network required."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://dmberezhkov.github.io/algorithmic-trading-ai-site/'
RESEARCH = BASE + 'research/'
LOCALES = {'en': '', 'es': 'es/', 'pt-BR': 'pt-br/', 'tr': 'tr/', 'vi': 'vi/', 'id': 'id/', 'ar': 'ar/'}
ALTERNATES = {key: RESEARCH + value for key, value in LOCALES.items()}
ALTERNATES['x-default'] = RESEARCH

class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.lang, self.direction, self.title = None, None, ''
        self.meta, self.rel, self.urls, self.ids, self.charts = {}, [], [], set(), []
        self.in_title = False
        self.feed(source)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang, self.direction = a.get('lang'), a.get('dir')
        elif tag == 'title':
            self.in_title = True
        elif tag == 'meta' and ('name' in a or 'property' in a):
            k = a.get('property', a.get('name'))
            assert k not in self.meta or k in {'og:locale:alternate', 'theme-color'}, (self.title, k)
            self.meta[k] = a.get('content')
        elif tag == 'link':
            self.rel.append(a)
        if 'id' in a:
            self.ids.add(a['id'])
        if 'data-chart' in a:
            self.charts.append(a['data-chart'])
        for attr in ('href', 'src'):
            if attr in a and a[attr]:
                self.urls.append(a[attr])
    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
    def handle_data(self, text):
        if self.in_title:
            self.title += text

def local_path(url):
    path = urlsplit(url).path.removeprefix(urlsplit(BASE).path)
    return ROOT / (path + 'index.html' if path.endswith('/') or not path else path)

def plot_points(source):
    data = json.loads(re.search(r'var DATA=(.*);', source).group(1))
    return {k: [x['pts'] for x in v['series']] for k, v in data.items()}

sitemap = ET.parse(ROOT / 'sitemap.xml')
urls = [x.text for x in sitemap.getroot().findall('{*}url/{*}loc')]
assert len(urls) == len(set(urls))
assert 'Sitemap: ' + BASE + 'sitemap.xml' in (ROOT / 'robots.txt').read_text()
titles, descriptions = Counter(), Counter()
charts = plot_points(local_path(RESEARCH).read_text())
for url in urls:
    assert url.startswith(BASE), url
    source = local_path(url).read_text()
    p = Page(source)
    assert p.title.strip() and p.meta.get('description'), url
    titles[p.title] += 1
    descriptions[p.meta['description']] += 1
    assert [x['href'] for x in p.rel if x.get('rel') == 'canonical'] == [url], url
    assert p.meta['og:url'] == url, url
    for prop in ('og:title','og:description','og:image:alt','twitter:title','twitter:description','twitter:image:alt'):
        assert p.meta.get(prop), (url, prop)
    assert p.meta['twitter:card'] == 'summary_large_image', url
    assert p.meta['twitter:image'] == p.meta['og:image'], url
    image_url = p.meta['og:image']
    assert image_url.startswith(BASE), image_url
    image = local_path(image_url).read_bytes()
    assert image.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II', image[16:24]) == (1200,630), image_url
    if url not in ALTERNATES.values():
        continue
    assert url == ALTERNATES[p.lang] and p.direction == ('rtl' if p.lang == 'ar' else 'ltr'), url
    assert {x['hreflang']: x['href'] for x in p.rel if x.get('rel') == 'alternate'} == ALTERNATES, url
    assert set(ALTERNATES.values()) <= {urljoin(url, link) for link in p.urls}, url
    assert p.charts == list(charts) and plot_points(source) == charts, url
    for link in p.urls:
        target = urljoin(url, link)
        if target.startswith(BASE):
            assert local_path(target).is_file(), (url, link, target)
            if link.startswith('#') and len(link) > 1:
                assert link[1:] in p.ids, (url, link)
assert set(ALTERNATES.values()) <= set(urls)
assert max(titles.values()) == max(descriptions.values()) == 1
print(f'PASS: {len(urls)} pages, {len(LOCALES)} Research languages, reciprocal hreflang, linked PNG cards and identical chart data')
