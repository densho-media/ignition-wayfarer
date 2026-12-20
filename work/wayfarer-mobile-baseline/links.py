#!/usr/bin/env python3
"""Every internal link of a built Wayfarer site (#157): the page it is on, its target file, query and fragment, and whether the file
and a static fragment exist. Fragments with '=' are script state (bookmarks), checked by their pages, not here.

    python3 work/wayfarer-mobile-baseline/links.py <site dir> --out <dir>
"""
import argparse
import functools
import html.parser
import json
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlsplit

SITE_ROOT_URL = 'https://site/ignition-wayfarer/'
SCRIPT_ROUTED_PAGES = ('engineering/compare/', 'engineering/breakthrough-lab/', 'engineering/build/', 'engineering/burn/',
                       'engineering/fiji-drive/', 'engineering/fusion/', 'engineering/human-g/', 'engineering/dust/',
                       'engineering/ignition/', 'viewer/', 'explore/', 'play/')
PLAY_EXPORT_FILES = ('play/GODOT_LICENSE.txt', 'play/GODOT_COPYRIGHT.txt')


class Anchors(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'a' and a.get('href'):
            self.hrefs.append(a['href'])


@functools.cache
def anchors(path):
    parser = Anchors()
    parser.feed(path.read_text(errors='replace'))
    return parser


def target_of(url):
    rel = unquote(urlsplit(url).path[len(urlsplit(SITE_ROOT_URL).path):])
    return rel + 'index.html' if rel == '' or rel.endswith('/') else rel


def inventory(site):
    pages = sorted(str(p.relative_to(site)) for p in site.rglob('index.html') if 'vendor' not in p.parts)
    links = []
    for rel in pages:
        for href in anchors(site / rel).hrefs:
            url, fragment = urldefrag(urljoin(SITE_ROOT_URL + rel, href))
            if not url.startswith(SITE_ROOT_URL):
                continue
            target = target_of(url)
            path = site / target
            entry = {'from': rel, 'href': href, 'target': target, 'query': urlsplit(url).query or None, 'fragment': fragment or None,
                     'exists': path.is_file()}
            if fragment and '=' not in fragment and path.suffix == '.html' and path.is_file():
                entry['fragment_static'] = fragment in anchors(path).ids
                entry['script_routed'] = target.startswith(SCRIPT_ROUTED_PAGES)
            links.append(entry)
    return pages, links


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('site', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    pages, links = inventory(args.site.resolve())
    targets = Counter(l['target'] for l in links)
    summary = {
        'pages': len(pages), 'links': len(links), 'distinct_targets': len(targets),
        'with_fragment': sum(1 for l in links if l['fragment']), 'with_query': sum(1 for l in links if l['query']),
        'missing_file': [l for l in links if not l['exists'] and l['target'] not in PLAY_EXPORT_FILES],
        'play_export_only': sorted({l['target'] for l in links if not l['exists'] and l['target'] in PLAY_EXPORT_FILES}),
        'script_routed_fragments': sum(1 for l in links if l.get('fragment_static') is False and l['script_routed']),
        'missing_static_fragment': [l for l in links if l.get('fragment_static') is False and not l['script_routed']],
        'fragments': sorted({f'{l["target"]}#{l["fragment"]}' for l in links if l['fragment']}),
        'pages_never_linked': sorted(set(pages) - set(targets)),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'links.json').write_text(json.dumps({'summary': summary, 'links': links}, indent=1) + '\n')
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()}))


if __name__ == '__main__':
    main()
