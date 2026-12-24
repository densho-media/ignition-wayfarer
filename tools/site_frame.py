"""What every page of the site shares outside its body: the one title ending, the link preview, the sitemap, the news page with its feed,
and the label legend. tools/wos.py bakes them into the built site."""
import html
import json
import re
from datetime import date
from pathlib import Path

import marks

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://densho-media.github.io/ignition-wayfarer/'
TITLE_ENDING = 'G.U. Wayfarer 001'
SHARE_PICTURE = ('share.jpg', 1200, 630, 'G.U. Wayfarer 001 from the side: engines, radiators, two habitat rings, fuel tanks and bow shield')
NOT_LISTED = ('404.html', 'play/')


def esc(text):
    return html.escape(str(text), quote=True)


def page_title(name):
    """The browser-tab title of a page: its own name, then the ship."""
    return f'{name.split(" · ")[0].strip()} · {TITLE_ENDING}'


def page_url(rel):
    return BASE_URL + re.sub(r'(^|/)index\.html$', r'\1', rel)


def prefix(rel):
    """The path from a page to the site root. The error page answers at any address, so it names the root in full."""
    return BASE_URL if rel == '404.html' else '../' * rel.count('/')


def preview_tags(text, rel):
    """The page with the tags a chat or a search engine reads to show a link: title, description, picture."""
    if 'property="og:image"' in text:
        return text
    title = re.search(r'<title>(.*?)</title>', text, re.S)
    description = re.search(r'<meta name="description" content="([^"]*)">', text)
    picture, width, height, alt = SHARE_PICTURE
    tags = [('property', 'og:type', 'website'), ('property', 'og:site_name', TITLE_ENDING), ('property', 'og:url', page_url(rel)),
            ('property', 'og:title', title.group(1) if title else TITLE_ENDING),
            *([('property', 'og:description', description.group(1))] if description else []),
            ('property', 'og:image', BASE_URL + picture), ('property', 'og:image:width', width), ('property', 'og:image:height', height),
            ('property', 'og:image:alt', alt), ('name', 'twitter:card', 'summary_large_image')]
    lines = '\n'.join(f'<meta {kind}="{key}" content="{value}">' for kind, key, value in tags)
    feed = f'<link rel="alternate" type="application/atom+xml" title="Wayfarer news" href="{prefix(rel)}feed.xml">'
    return text.replace('</head>', f'{lines}\n{feed}\n</head>', 1)


def news():
    return json.loads((ROOT / 'web/news/news.json').read_text())


def news_list(prefix):
    items = ''.join(f'<li><time datetime="{n["date"]}">{date.fromisoformat(n["date"]):%-d %B %Y}</time><h2>{esc(n["title"])}</h2>'
                    f'<p>{esc(n["text"])} <a href="{prefix}{n["href"]}">{esc(n["link"])}</a></p></li>' for n in news())
    return f'<ol class="wos-news">{items}</ol>'


def feed():
    """The news as an Atom feed."""
    entries = ''.join(
        f'<entry><title>{esc(n["title"])}</title><link href="{BASE_URL}{n["href"]}"/>'
        f'<id>{BASE_URL}news/#{n["date"]}-{re.sub("[^a-z0-9]+", "-", n["title"].lower()).strip("-")}</id>'
        f'<updated>{n["date"]}T12:00:00Z</updated><summary>{esc(n["text"])}</summary></entry>\n' for n in news())
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n<title>{TITLE_ENDING} news</title>\n'
            f'<link href="{BASE_URL}news/"/><link rel="self" href="{BASE_URL}feed.xml"/>\n<id>{BASE_URL}</id>\n'
            f'<updated>{news()[0]["date"]}T12:00:00Z</updated>\n<author><name>Densho</name></author>\n{entries}</feed>\n')


def labels():
    """The legend: the five marks, the finer words that can follow each, and the labels that are not claims."""
    marks_html = []
    for key, (glyph, name, meaning, *_) in marks.MARKS.items():
        same_meaning = {}
        for word, plain in marks.FINE[key].items():
            same_meaning.setdefault(plain, []).append(word.replace('_', ' ').lower())
        rows = ''.join(f'<dt>{esc(", ".join(words))}</dt><dd>{esc(plain)}</dd>' for plain, words in same_meaning.items())
        marks_html.append(f'<section id="{key}" class="panel"><h2>{marks.mark(key)} {esc(meaning)}</h2>'
                          f'<details><summary>Finer words under this mark</summary><dl class="wos-gloss">{rows}</dl></details></section>')
    plain_list = lambda table: ''.join(f'<dt>{esc(word)}</dt><dd>{esc(plain)}</dd>' for word, plain in table.items())
    return (f'{"".join(marks_html)}<section id="records"><h2>Labels on records</h2><p class="note">These say where a piece of work stands. '
            f'They are not claims about the ship.</p><dl class="wos-gloss">{plain_list(marks.RECORD_STATES)}</dl></section>'
            f'<section id="pictures"><h2>Labels on pictures</h2><dl class="wos-gloss">{plain_list(marks.PICTURES)}</dl></section>')


def write_site_files(site, pages):
    """sitemap.xml and feed.xml."""
    urls = ''.join(f'<url><loc>{page_url(rel)}</loc></url>\n' for rel in sorted(pages) if not rel.startswith(NOT_LISTED))
    (Path(site) / 'sitemap.xml').write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    (Path(site) / 'feed.xml').write_text(feed())
