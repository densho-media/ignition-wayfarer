"""Closed folds for the Engineering pages: a page opens with its short top, its records wait one click away (docs/WOS.md section 6).

`records` folds whole sections of a page body, `subheads` folds the parts below each h3 of one section. web/engineering/folds.js opens
the fold a link points into and forwards an anchor that moved to a page of its own.
"""
import html
import re

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
TAG = re.compile(r'<!--.*?-->|<(/?)([a-zA-Z][\w-]*)((?:[^<>"\']|"[^"]*"|\'[^\']*\')*)>', re.S)
RAW = ('script', 'style')
FOR_THE_TEAM = '<span class="fold-team">For the team</span>'
ASSETS = ('\n<link rel="stylesheet" href="{up}engineering/folds.css">', '\n<script src="{up}engineering/folds.js" defer></script>')


def children(markup):
    """The top-level nodes of a fragment as (tag, text): elements whole, the text between them as tag None."""
    out, depth, start, tag, raw = [], 0, 0, None, None
    for m in TAG.finditer(markup):
        closing, name = m.group(1), (m.group(2) or '').lower()
        if not name or (raw and not (closing and name == raw)):
            continue
        single = name in VOID or m.group(3).rstrip().endswith('/')
        if not closing:
            if depth == 0:
                if markup[start:m.start()].strip():
                    out.append((None, markup[start:m.start()]))
                start, tag = m.start(), name
            if not single:
                depth += 1
                raw = name if name in RAW else None
        else:
            depth -= 1
            raw = None
        if depth == 0 and (closing or single):
            out.append((tag, markup[start:m.end()]))
            start = m.end()
    if depth:
        raise ValueError(f'unbalanced markup: {depth} elements still open after {markup[start:start + 80]!r}')
    if markup[start:].strip():
        out.append((None, markup[start:]))
    return out


def inner(element):
    """An element's opening tag and its content."""
    opening = TAG.match(element.lstrip())
    text = element.lstrip()
    return opening.group(0), text[opening.end():text.rindex('</')]


def plain(markup):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', markup)).strip()


def fold(title, content, anchor='', basis=False, heading='h3'):
    """One closed fold. `basis` marks a source record, which keeps the engineering codes that the open page leaves out."""
    mark = f' id="{html.escape(anchor, quote=True)}"' if anchor else ''
    return (f'<details class="fold{" basis" if basis else ""}"{mark}><summary><{heading}>{title}</{heading}>{FOR_THE_TEAM if basis else ""}</summary>'
            f'<div class="fold-body">{content}</div></details>')


def records(body, keep=(), basis=(), rename=None):
    """Fold every top-level section of a page body that has an h2, except the titles in `keep` and the simulation stage itself."""
    rename, out = rename or {}, []
    for tag, text in children(body):
        stage = text.startswith('<section class="ign')
        nodes = children(inner(text)[1]) if tag == 'section' and not stage else []
        if not nodes or nodes[0][0] != 'h2' or plain(nodes[0][1]) in keep:
            out.append(text)
            continue
        title = inner(nodes[0][1])[1]
        opening = inner(text)[0]
        out.append(f'{opening}{fold(rename.get(plain(title), title), "".join(t for _, t in nodes[1:]), basis=plain(title) in basis, heading="h2")}</section>')
    return '\n'.join(out)


def subheads(section, open_groups=0, basis=False):
    """Fold the parts of one section below each h3, and any table that stands before the first h3."""
    opening, content = inner(section)
    lead, groups = [], []
    for tag, text in children(content):
        if tag == 'h3':
            groups.append([inner(text)[1], []])
        elif groups:
            groups[-1][1].append(text)
        elif tag == 'div' and '<table' in text and 'panel' not in text[:80]:
            columns = [plain(c) for c in re.findall(r'<th\b[^>]*>(.*?)</th>', text, re.S)[:3]]
            lead.append(fold('The table' + (f': {", ".join(c.lower() for c in columns if c)}' if any(columns) else ''), text, basis=basis))
        else:
            lead.append(text)
    parts = [f'<h3>{t}</h3>{"".join(c)}' if i < open_groups else fold(t, ''.join(c), basis=basis) for i, (t, c) in enumerate(groups)]
    return f'{opening}{"".join(lead + parts)}</section>'


def anchors(markup):
    return re.findall(r'\sid="([^"]+)"', markup)


def assets(markup, up):
    """The stylesheet and the script of the folds, for a page that has any."""
    used = any(mark in markup for mark in ('class="fold', 'class="go"', 'class="keynums', 'data-anchors='))
    return tuple(a.format(up=up) if used else '' for a in ASSETS)
