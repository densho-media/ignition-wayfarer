"""What a visitor may read: the last pass over every built page, and the check that fails the site build (issues 55 and 58 of the 2026-12-24
visitor review).

Outside a Source fold (`story_fold.fold(..., basis=True)`) a page carries plain words and the five public marks only. `settle` rewrites
the built pages, `leaks` names what is still left, and `broken_pictures` names every SVG file a browser could not open.
"""
import html
import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import marks
import plain_words

WORKING_WORDS = r'HOLD|BLOCKED|CANDIDATE|PROTOTYPE|WORKING|LOCKED|DERIVED|BASELINE'
LEAKS = {
    'code name': re.compile(r'\b(?:[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?:\.[a-z0-9_]+)*|[a-z][a-z0-9]*(?:\.[a-z0-9]+)*\.[a-z0-9]+(?:_[a-z0-9]+)+)\b'),
    'record number': re.compile(r'\b(?:ENG|WL|SR|SP|OD|FT|FD|FX|DPA|DUST|EC|XA|FTL|RAD|HAB|VTX|BT|WSI|MAT2|ISM|WF|GFX|OPS?|STN|FG|FDP)-[A-Z0-9][\w-]*|\bP(?:0\d|1[01])\b|\bS&E\b'),
    'canon': re.compile(r'\bcanon\w*', re.I),
    'owner': re.compile(r'\bowner\w*', re.I),
    'working status': re.compile(rf'\b(?:{WORKING_WORDS})\b'),
    'capital G': re.compile(r'\d\s?G\b(?!\.?U)'),
}
LEGEND = 'labels/index.html'
UNSEEN = re.compile(r'<(script|style|template)\b.*?</\1>|<!--.*?-->', re.S)
LABEL = re.compile(r'<(span|b|i|em)\b([^>]*?)\bclass="((?:st st-|cls |cl cl-|bt bt-ev-)([A-Z_]+))"([^>]*)>([^<]*)</\1>')


def _public_mark(label):
    word = label.group(4)
    key = marks.MARK_OF.get(word)
    if not key:
        return label.group(0)
    glyph, name, *_ = marks.MARKS[key]
    return f'<span class="ev ev-{key}" title="{html.escape(marks.FINE[key][word], quote=True)}">{glyph} {name}</span>'


def _pages(site):
    return [p for p in sorted(Path(site).rglob('*.html')) if not {'vendor', 'play'} & set(p.relative_to(site).parts)]


def settle(site):
    for page in _pages(site):
        if page.relative_to(site).as_posix() == LEGEND:
            continue
        before = page.read_text()
        after = ''.join(LABEL.sub(_public_mark, visible) + basis for visible, basis in plain_words.outside_basis(plain_words.page_text(before)))
        if after != before:
            page.write_text(after)


def visible_text(markup):
    shown = ' '.join(visible for visible, _ in plain_words.outside_basis(UNSEEN.sub('', markup)))
    return html.unescape(re.sub(r'<[^>]*>', '\n', shown))


def leaks(site):
    found = []
    for page in _pages(site):
        name = page.relative_to(site).as_posix()
        if name == LEGEND:
            continue
        text = visible_text(page.read_text())
        found += [f'{name}: {kind} {word!r} outside a Source fold' for kind, pattern in LEAKS.items() for word in sorted(set(pattern.findall(text)))]
    return found


def broken_pictures(site):
    found = []
    for picture in sorted(Path(site).rglob('*.svg')):
        try:
            ElementTree.parse(picture)
        except ElementTree.ParseError as error:
            found.append(f'{picture.relative_to(site).as_posix()}: not a readable SVG ({error})')
    return found
