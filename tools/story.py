"""Wayfarer website, Engineering section: the engineering story for outside engineers, generated from the repository.

Writes <site>/engineering/:
  index.html                  the story: the goal, the constraints, the ship today, what we tried, the open problems, how to follow
  problems/                   the open problems, one question each, with their numbers behind a fold
  vertex/, vertex/<part>/     the engine history and one page per engine study (VERTEX_PARTS)
  <kind>/<name>/index.html    one page per lab/ entry (variant, study, problem map): its header, summary, figures and working notes
  <kind>/<name>/fig/          the entry's committed figures (SVG, or PNG where no SVG of the same name exists)
  compare/                    per open problem, today's ship beside what the problem needs, in 3D at one scale: compare.json from the
                              problem map's `site.py --compare`, drawn by web/engineering/compare.js over the Explore Ship model
  build/                      the assembly sequence: the approved ship put together step by step, from the spine to first ignition,
                              from the assembly-sequence study's `site.py --json`, drawn by web/engineering/build.js over the Explore Ship model
  fusion/                     the Fusion engine explainer: where a D-3He burn's energy goes (thrust, neutrons, X-rays, heat), from the
                              selective-fusion study's `site.py --json`, drawn by web/engineering/fusion.js (2D canvas, no model file)
  fiji-drive/                 the Fiji Drive journey step (tools/story_fiji.py, #42): one engine's parts and flows, the four-engine crown and its
                              pair trip, thrust against reaction mass, from data/architecture/fiji_crown.json (SVG, no model file)
  mission/                    the 0.016 c mission replay (tools/story_mission.py, DPA-4 #49): one leg from rest to rest on one clock, with the
                              protective modes and the dust, from the mission-replay study's `site.py --json`, drawn by web/engineering/mission.js
  dust/                       the dust-impacts training simulation: one grain on the Bow Shield stack at any speed, the Vertex research trip
                              through the T02 dust and the visitor's stand-offs, from the dust-impacts study's `site.py --json`, drawn
                              by web/engineering/dust.js (procedural, no model file)
  parts/                      how the parts work that no experiment explains (tools/story_parts.py), with the side sheet's drawings
  protection/                 the Dust Protection System (tools/story_protection.py, DUST-6 #67): the hazard, the layered passive protection
                              through every flight state and what still gets through, from the whole-ship-dust-protection variant's
                              `site.py --json`, drawn by web/engineering/protection.js (2-D canvas, no model file)
  ignition/                   the ignition-failures training simulation: the Vertex cluster as budgeted beside the measured physics, from the
                              ignition-failures study's `site.py --json`, drawn by web/engineering/ignition.js over the engine inspection parts
  baseline/ weakest-links/    Engineering 2.0 (tools/story_lab.py): the scientific reference, the ranked bottlenecks, the Breakthrough
  breakthrough-lab/           Lab over the precomputed scenario grid and true-scale envelopes, from the Breakthrough Lab study's
  evolution/                  `site.py --json` (lab/studies/breakthrough-lab), which validates its registries and stops the build on error

Every number comes from the inputs at build time: data/wayfarer_3d.toml through the pure modules (spec, operating_point,
first_ignition), the lab entries' NOTES.md, REPORT.md and result JSON, and a problem map's own `site.py --json` and `--compare` (run as a separate
process, so lab code never runs inside the site build). The text around the numbers is written here. This is the one place outside
lab/ that reads lab/ (AGENTS.md "Where things go"); it reads, never writes, and nothing in the model build depends on it.

    python3 tools/story.py --out runs/story          # the Engineering pages alone, no Blender or assets needed
    python3 tools/workflow.py web ...                # the whole site; calls build() after copying web/
"""
import argparse
import html
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib

import marks
import plain_words
import science_values
import shield_terms
import site_frame
import story_certainty
import story_engine
import story_fold
import story_how
import story_parts
import story_records
import story_related
import story_question
import visitor_words
import web_identity
from wos import NEXT_SIM, SIM_BY_TITLE, SIM_NAME, THUMB_CLASS, THUMBS, thumb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))

REPO = 'https://github.com/densho-media/ignition-wayfarer'
ENGINE_RECORD = ROOT / 'lab/studies/fusion-ignition/results/fusion_ignition.json'
FIGURE_LIMIT = 1_500_000          # a committed figure larger than this is linked, not copied
KINDS = {'variants': 'Variant', 'studies': 'Study', 'problems': 'Problem map'}
C = 299792458.0
G0 = 9.80665


# ---------------------------------------------------------------------------------------------------------------- markdown
INLINE = [
    (re.compile(r'`([^`]+)`'), lambda m: f'<code>{m.group(1)}</code>'),
    (re.compile(r'\*\*(.+?)\*\*'), lambda m: f'<strong>{m.group(1)}</strong>'),
    (re.compile(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])'), lambda m: f'<em>{m.group(1)}</em>'),
]
LINK = re.compile(r'\[([^\]]+)\]\(([^)\s]+)\)')


class Markdown:
    """The Markdown the repository's notes use: headings, paragraphs, nested lists, tables, fences, code, bold, italics, links.
    A relative link is resolved against the source file and points at that file on GitHub at the built commit."""

    def __init__(self, revision, base, shift=1):
        self.revision, self.base, self.shift = revision, base, shift

    def link(self, target):
        if re.match(r'^[a-z]+:', target) or target.startswith('#'):
            return target
        path, _, frag = target.partition('#')
        resolved = (self.base / path).resolve()
        try:
            rel = resolved.relative_to(ROOT).as_posix()
        except ValueError:
            return '#'
        kind = 'tree' if resolved.is_dir() else 'blob'
        return f'{REPO}/{kind}/{self.revision}/{rel}' + (f'#{frag}' if frag else '')

    def inline(self, text):
        out, last = [], 0
        for m in LINK.finditer(text):
            out.append(self._span(text[last:m.start()]))
            out.append(f'<a href="{html.escape(self.link(m.group(2)))}" rel="noopener">{self._span(m.group(1))}</a>')
            last = m.end()
        out.append(self._span(text[last:]))
        return ''.join(out)

    @staticmethod
    def _span(text):
        parts = re.split(r'(`[^`]+`)', text)
        out = []
        for part in parts:
            if part.startswith('`') and part.endswith('`') and len(part) > 1:
                out.append(f'<code>{html.escape(part[1:-1])}</code>')
                continue
            s = html.escape(part, quote=False)
            for rx, fn in INLINE[1:]:
                s = rx.sub(fn, s)
            out.append(s)
        return ''.join(out)

    def render(self, text):
        text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
        lines = text.split('\n')
        out, i = [], 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            if line.startswith('```'):
                j = i + 1
                while j < len(lines) and not lines[j].startswith('```'):
                    j += 1
                out.append('<pre><code>' + html.escape('\n'.join(lines[i + 1:j])) + '</code></pre>')
                i = j + 1
                continue
            m = re.match(r'^(#{1,6})\s+(.*)', line)
            if m:
                level = min(6, len(m.group(1)) + self.shift)
                out.append(f'<h{level}>{self.inline(m.group(2).strip())}</h{level}>')
                i += 1
                continue
            if line.lstrip().startswith('|'):
                j = i
                while j < len(lines) and lines[j].lstrip().startswith('|'):
                    j += 1
                out.append(self.table(lines[i:j]))
                i = j
                continue
            if re.match(r'^\s*([-*]|\d+\.)\s+', line):
                j = i
                while j < len(lines) and (re.match(r'^\s*([-*]|\d+\.)\s+', lines[j]) or (lines[j].startswith('  ') and lines[j].strip())):
                    j += 1
                out.append(self.list(lines[i:j]))
                i = j
                continue
            j = i
            while j < len(lines) and lines[j].strip() and not re.match(r'^(#{1,6}\s|```|\s*\||\s*([-*]|\d+\.)\s)', lines[j]):
                j += 1
            j = max(j, i + 1)
            out.append('<p>' + self.inline(' '.join(x.strip() for x in lines[i:j])) + '</p>')
            i = j
        return '\n'.join(out)

    def table(self, rows):
        cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
        if len(cells) > 1 and all(re.match(r'^:?-{2,}:?$', c) for c in cells[1] if c):
            head, body = cells[0], cells[2:]
        else:
            head, body = None, cells
        out = ['<div class="scroll" tabindex="0"><table>']
        if head and any(head):
            out.append('<thead><tr>' + ''.join(f'<th>{self.inline(c)}</th>' for c in head) + '</tr></thead>')
        out.append('<tbody>' + ''.join('<tr>' + ''.join(f'<td>{self.inline(c)}</td>' for c in r) + '</tr>' for r in body) + '</tbody>')
        return ''.join(out) + '</table></div>'

    def list(self, lines):
        items = []                      # (indent, ordered, text)
        for line in lines:
            m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)', line)
            if m:
                items.append([len(m.group(1)), m.group(2)[0].isdigit(), m.group(3)])
            elif items:
                items[-1][2] += ' ' + line.strip()
        out, stack = [], []
        for indent, ordered, text in items:
            while stack and indent < stack[-1][0]:
                out.append('</li></%s>' % stack.pop()[1])
            if not stack or indent > stack[-1][0]:
                tag = 'ol' if ordered else 'ul'
                stack.append((indent, tag))
                out.append(f'<{tag}><li>')
            else:
                out.append('</li><li>')
            out.append(self.inline(text))
        while stack:
            out.append('</li></%s>' % stack.pop()[1])
        return ''.join(out)


def sections(text):
    """Split Markdown into (heading, body) by its level-2 headings; the text before the first one has heading None."""
    parts, head, buf = [], None, []
    for line in text.split('\n'):
        m = re.match(r'^##\s+(.*)', line)
        if m:
            parts.append((head, '\n'.join(buf)))
            head, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    parts.append((head, '\n'.join(buf)))
    return parts


# ---------------------------------------------------------------------------------------------------------------- inputs
def git(*args):
    try:
        return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


def lab_entries():
    """The lab/README.md index rows, with each entry's NOTES.md header table."""
    index = (ROOT / 'lab/README.md').read_text()
    entries, dropped = [], []
    part = None
    for line in index.split('\n'):
        if line.startswith('## '):
            part = line[3:].strip()
        if not line.startswith('|') or re.match(r'^\|\s*-', line):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if part == 'Entries' and cells[0] != 'Entry':
            m = LINK.match(cells[0])
            if not m:
                continue
            folder = (ROOT / 'lab' / m.group(2)).parent
            entries.append({'name': m.group(1), 'folder': folder, 'kind_dir': folder.parent.name, 'kind': cells[1], 'status': cells[2],
                            'question': cells[3], 'base': cells[4], 'owner_question': cells[5], 'header': notes_header(folder / 'NOTES.md')})
        elif part == 'Dropped' and cells[0] != 'Work':
            dropped.append(cells)
    return entries, dropped


def notes_header(path):
    text = path.read_text()
    rows = {}
    for line in text.split('\n')[:20]:
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(cells) == 2 and cells[0] not in ('Lab entry', '---') and not cells[0].startswith('-'):
            rows[cells[0]] = cells[1]
    return rows


def notes_body(path):
    """NOTES.md without the header table."""
    text = re.sub(r'<!--.*?-->', '', path.read_text(), flags=re.S).lstrip()
    lines = text.split('\n')
    i = 0
    while i < len(lines) and (lines[i].startswith('|') or not lines[i].strip()):
        i += 1
    return '\n'.join(lines[i:])


def figures(folder):
    """Committed figures of an entry, the lightest form of each: SVG, else WebP (tools/thumbs.py figures), else PNG; small enough to copy."""
    order = ('.svg', '.webp', '.png')
    found = {}
    for p in sorted(folder.rglob('*')):
        if p.suffix.lower() not in order or not p.is_file():
            continue
        key = p.with_suffix('').relative_to(folder).as_posix()
        if key in found and order.index(found[key].suffix.lower()) < order.index(p.suffix.lower()):
            continue
        found[key] = p
    return [p for p in found.values() if p.stat().st_size <= FIGURE_LIMIT]


def open_in_canon(spec):
    """Every `known = false` entry of the parameters, by top-level area."""
    out = {}

    def walk(node, path):
        if isinstance(node, dict):
            if node.get('known') is False:
                out.setdefault(path.split('.')[0], []).append((path, node.get('canon_status', ''),
                                                                shield_terms.viewer(node.get('reason') or node.get('note') or '')))
            for k, v in node.items():
                walk(v, f'{path}.{k}' if path else k)
    walk(spec, '')
    return out


def status_counts(spec):
    counts = {}

    def walk(node):
        if isinstance(node, dict):
            st = node.get('canon_status')
            if isinstance(st, str):
                counts[st] = counts.get(st, 0) + 1
            for v in node.values():
                walk(v)
    walk(spec)
    return counts


def stale_operating_points(folder, current=None):
    """Result JSON of a lab entry that records the ship operating point it was computed on (`operating_point_fingerprint`) but no longer
    matches the current one: a changed WSI ledger, propellant or thrust would otherwise publish an old spacecraft point."""
    if current is None:
        import study_inputs
        current = study_inputs.fingerprint()
    stale = []
    for f in sorted((Path(folder) / 'results').glob('*.json')) if (Path(folder) / 'results').is_dir() else []:
        try:
            fp = json.loads(f.read_text()).get('operating_point_fingerprint')
        except (ValueError, AttributeError):
            continue
        if fp is not None and fp != current:
            stale.append(f.name)
    return stale


def lab_story(folder, flag='--json'):
    """A lab entry's own site data (site.py --json, or --compare for the 3D comparison), run as its own process with the entry
    folder first on its path."""
    script = folder / 'site.py'
    if not script.exists():
        return None
    run = subprocess.run([sys.executable, '-I', str(script), flag], cwd=ROOT, capture_output=True, text=True, timeout=300)
    if run.returncode:
        raise RuntimeError(f'{script.relative_to(ROOT)} failed: {run.stderr[-800:]}')
    return json.loads(run.stdout)


def ship_numbers(spec):
    import first_ignition
    import habitat_ring
    import operating_point
    op = operating_point.report(spec)
    fi = first_ignition.result(spec)
    burn = op['operating_point']
    mission = op['mission']
    return {'op': op, 'fi': fi, 'burn': burn, 'mission': mission, 'spin_g': habitat_ring.floor_gravity_g(spec), 'floor_r': habitat_ring.floor(spec),
            'dv_m_s': burn['delta_v_m_s'], 've_m_s': burn['exhaust_velocity_m_s']}


# ---------------------------------------------------------------------------------------------------------------- formatting
def t(kg):
    return f'{kg / 1000:,.0f} t'


def esc(s):
    return html.escape(str(s), quote=True)


def tag(status):
    s = re.sub(r'[^A-Z_]', '', str(status).split()[0].upper()) if status else ''
    return f'<span class="st st-{s or "NONE"}">{esc(status)}</span>'


def guide_strip(key, what, tryit, more=None):
    """The WOS guidance strip (docs/WOS.md section 7): what this shows, what to try, a link to the detail; dismissed per browser."""
    link = f' <a href="{more[1]}">{esc(more[0])}</a>' if more else ''
    return (f'<aside class="wos-guide" data-guide="{key}" aria-label="What this shows">'
            '<svg class="wos-i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.8v.1"/></svg>'
            f'<p><b>What this shows:</b> {esc(what)}<br><b>Try this:</b> {esc(tryit)}{link}</p>'
            '<button type="button" class="secondary" data-wos-dismiss>Hide</button></aside>')


def page(title, description, body, depth, revision, built, head='', kind='record', crumb=('Engineering', 'engineering/'), guide=None):
    up = '../' * depth
    fold_css, fold_js = story_fold.assets(body, up)
    name = title.split(' · ')[0]
    breadcrumb = '' if name == crumb[0] else (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{up}{crumb[1]}">{crumb[0]}</a> › '
                                             f'<span aria-current="page">{esc(name)}</span></nav>\n')
    simulation = SIM_BY_TITLE[name] if crumb[0] == 'Simulations' else None
    body = body.replace('</header>', marks.key_line(up) + '\n</header>', 1)
    slug = simulation['href'].split('/')[1] if simulation else None
    if simulation and (ROOT / f'web/engineering/questions/{slug}.js').exists():
        breadcrumb = ''
        head = f'''
<link rel="stylesheet" href="{up}engineering/question.css">
<link rel="stylesheet" href="{up}engineering/view-bar.css">
<link rel="stylesheet" href="{up}engineering/sim.css">{head}
<script type="module" src="{up}engineering/questions/{slug}.js"></script>'''
        body = story_question.arrange(body, simulation, NEXT_SIM.get(name), up)
    elif guide:
        body = body.replace('</header>', '</header>\n' + guide_strip(*guide), 1) if '</header>' in body else guide_strip(*guide) + body
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(site_frame.page_title(title))}</title>
<meta name="description" content="{esc(description)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='3' fill='%231B2633'/%3E%3Ccircle cx='8' cy='8' r='4.6' fill='%238C83C5'/%3E%3Ccircle cx='8' cy='8' r='3' fill='%23D99AC9'/%3E%3Ccircle cx='8' cy='8' r='1.3' fill='%23D8EAFF'/%3E%3C/svg%3E">
<meta name="theme-color" content="#0A0F15">
<link rel="stylesheet" href="{up}site.css">
<link rel="stylesheet" href="{up}engineering/story.css">{fold_css}{head}
</head>
<body class="scene-quiet wos" data-kind="{kind}">
<!--wos:bar-->
<main class="wrap story" id="wos-work">
{breadcrumb}{body}
<footer>
  <span>Generated from <a href="{REPO}/tree/{revision}" rel="noopener"><code>{revision[:7]}</code></a> · {built}</span>
  <a href="{up}viewer/">Ship 3D</a>
  <a href="{up}simulations/">Questions and experiments</a>
  <a href="{up}status/">Ship state</a>
  <a href="{REPO}" rel="noopener">Source</a>
</footer>
</main>
<script src="{up}wos.js" defer></script>{fold_js}
</body>
</html>
'''


def elevation_svg(p):
    """P11 side elevation (half-section, bow right): every part's radial extent along the ship, classified against the shield
    shadow for the aligned stream. Generated from the problem map's own protection model."""
    el = p['elevation']
    cells = el['cells']
    cx, cr = el['cell_m']
    xs = [c[0] for c in cells]
    x0, x1 = min(xs) - 10, max(max(xs), p['shield_x_m']) + 20
    rmax = el['r_clip_m']
    W, H, L, B, T = 960, 360, 56, 40, 24
    sx = (W - L - 16) / (x1 - x0)
    sy = (H - B - T) / rmax
    X = lambda x: L + (x - x0) * sx
    Y = lambda r: H - B - r * sy
    colour = {'shield': 'var(--accent)', 'part_covered': 'var(--good)', 'part_outside': 'var(--bad)',
              'radiator_covered': '#4f8fbf', 'radiator_outside': '#b07cd8'}
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="elev-t" class="figure-svg">',
           '<title id="elev-t">Side elevation: the forward shield shadow against the FDP-1 hardware</title>',
           f'<rect x="{X(x0):.1f}" y="{Y(p["shield_radius_m"]):.1f}" width="{X(p["shield_x_m"]) - X(x0):.1f}" '
           f'height="{Y(0) - Y(p["shield_radius_m"]):.1f}" fill="var(--good)" opacity="0.07"/>']
    for x, r, kind in cells:
        out.append(f'<rect x="{X(x - cx / 2):.1f}" y="{Y(r + cr / 2):.1f}" width="{max(cx * sx, 1):.1f}" height="{max(cr * sy, 1):.1f}" '
                   f'fill="{colour[kind]}"/>')
    sr = p['shield_radius_m']
    out += [f'<line x1="{X(x0):.1f}" y1="{Y(sr):.1f}" x2="{X(p["shield_x_m"]):.1f}" y2="{Y(sr):.1f}" stroke="var(--good)" stroke-dasharray="6 4"/>',
            f'<text x="{X(x0) + 6:.1f}" y="{Y(sr) - 6:.1f}" class="lbl">shield shadow, r {sr:.0f} m (aligned stream)</text>']
    er = p['engine']['max_radius_m']
    out += [f'<line x1="{X(x0):.1f}" y1="{Y(er):.1f}" x2="{X(x1):.1f}" y2="{Y(er):.1f}" stroke="var(--bad)" stroke-dasharray="2 4"/>',
            f'<text x="{X(x0) + 6:.1f}" y="{Y(er) - 6:.1f}" class="lbl">FDP-1 engine hardware to r {er:.1f} m</text>']
    if el['wings_max_r_m'] > rmax:
        out.append(f'<text x="{W - 16}" y="{T - 6}" text-anchor="end" class="lbl">radiator wings continue to r {el["wings_max_r_m"]:,.0f} m ↑</text>')
    out.append(f'<line x1="{L}" y1="{Y(0):.1f}" x2="{W - 16}" y2="{Y(0):.1f}" stroke="var(--muted)"/>')
    step = 50
    for v in range(int(math.ceil(x0 / step)) * step, int(x1) + 1, step):
        out.append(f'<line x1="{X(v):.1f}" y1="{Y(0):.1f}" x2="{X(v):.1f}" y2="{Y(0) + 5:.1f}" stroke="var(--muted)"/>'
                   f'<text x="{X(v):.1f}" y="{Y(0) + 18:.1f}" text-anchor="middle" class="ax">{v}</text>')
    for v in range(0, int(rmax) + 1, 25):
        out.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{v}</text>')
    out.append(f'<text x="{W - 16}" y="{H - 6}" text-anchor="end" class="ax">x along the ship (m), bow → right</text>'
               f'<text x="12" y="{T - 6}" class="ax">r (m)</text></svg>')
    legend = ''.join(f'<span><i style="background:{c}"></i>{n}</span>' for n, c in (
        ('forward shield', colour['shield']), ('critical part inside the shadow', colour['part_covered']),
        ('critical part outside', colour['part_outside']), ('radiator inside', colour['radiator_covered']),
        ('radiator outside', colour['radiator_outside'])))
    return '\n'.join(out) + f'<p class="legend">{legend}</p>'


# ---------------------------------------------------------------------------------------------------------------- pages
def register_table(reg, link=None, compare=None):
    rows = []
    for r in reg:
        title = f'<a href="{link}#{r["id"]}">{esc(r["title"])}</a>' if link else esc(r['title'])
        three = f'<td><a href="{compare}#{r["id"]}">3D</a></td>' if compare else ''
        rows.append(f'<tr><td><code>{r["id"]}</code></td><td>{title}</td><td>{web_identity.topic_chip(r["id"])}</td><td>{tag(r["status"])}</td>'
                    f'<td>{esc(r["gap"])}</td>{three}</tr>')
    return ('<div class="scroll" tabindex="0"><table class="register"><thead><tr><th>ID</th><th>Problem</th><th>System</th><th>Status</th><th>Gap</th>'
            f'{"<th>Compare</th>" if compare else ""}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def register_cards(reg, compare=None):
    out = []
    for r in reg:
        cur = ''.join(f'<li>{esc(c)}</li>' for c in r['current'])
        unres = ''.join(f'<li>{esc(u)}</li>' for u in r.get('unresolved', []))
        cls = ' · '.join(esc(c) for c in r['classification'])
        dep = ', '.join(f'<a href="#{d}">{d}</a>' for d in r['depends'])
        out.append(f'''<article class="problem topic {(web_identity.topic(r["id"]) or ("",))[0]}" id="{r["id"]}">
  <h3><code>{r["id"]}</code> {esc(r["title"])} {tag(r["status"])} {web_identity.topic_chip(r["id"])}</h3>
  <p>{esc(r["description"])}</p>
  <dl>
    <dt>Now</dt><dd><ul class="plain">{cur}</ul></dd>
    <dt>Needed</dt><dd>{esc(r["target"])}</dd>
    <dt>Gap</dt><dd>{esc(r["gap"])}</dd>
    {f'<dt>Unresolved</dt><dd><ul class="plain">{unres}</ul></dd>' if unres else ''}
    <dt>Kind</dt><dd>{cls}{f" · depends on {dep}" if dep else ""}</dd>
  </dl>
  {f'<p class="compare-link"><a href="{compare}#{r["id"]}">Compare in 3D: what Wayfarer has, what it needs</a></p>' if compare else ''}
</article>''')
    return '\n'.join(out)


def record_title(e):
    """A lab entry's public name (tools/story_records.py), else its NOTES.md heading without working-note wording or its folder name."""
    public = story_records.record(e)
    if public:
        return public[0]
    notes = e['folder'] / 'NOTES.md'
    heading = next((line[2:].strip() for line in notes.read_text().splitlines() if line.startswith('# ')), '') if notes.exists() else ''
    heading = re.sub(r'^NOTES:\s*|:?\s*notes$', '', heading, flags=re.I)
    heading = re.sub(r'\s*\((?:[^()]*\d{4}-\d{2}-\d{2}[^()]*|archive|variant)\)', '', heading).strip()
    heading = heading or e['name']
    slug = re.match(r'[a-z0-9]+(?:[_-][a-z0-9]+)*(?=$|[ :])', heading)
    if slug:
        words = slug.group(0).replace('-', ' ').replace('_', ' ')
        heading = words[0].upper() + words[1:] + heading[slug.end():]
    return heading


def record_summary(e):
    public = story_records.record(e)
    return public[1] if public else re.sub(r'[`*]', '', e['question'])


def record_picture(e):
    name = story_records.picture(e)
    sizes = '(min-width: 900px) 760px, 100vw'
    if (ROOT / f'web/thumbs/{name}-480.webp').exists():
        shown = thumb('../../../', name, sizes=sizes, eager=True)
    elif (ROOT / f'web/thumbs/{name}-1920.webp').exists():
        shown = thumb('../../../', name, sizes=sizes, band=True, eager=True)
    else:
        chip, alt = THUMBS[name]
        shown = (f'<span class="wos-thumb"><img src="../../../thumbs/{name}-600.webp" width="600" height="675" alt="{esc(alt)}" decoding="async">'
                 f'<span class="wos-tc tc-{chip}">{THUMB_CLASS[chip]}</span></span>')
    return f'<figure class="record-picture">{shown}</figure>'


def entry_page(e, out_dir, revision, built, data):
    folder = e['folder']
    rel = folder.relative_to(ROOT).as_posix()
    md = Markdown(revision, folder)
    head = e['header']
    about_site = folder.name in story_records.SITE
    body = [f'<header><p class="eyebrow">{"About this site" if about_site else "Engineering"} · {esc(e["kind"].lower())}</p><h1>{esc(record_title(e))}</h1>',
            f'<p class="lead">{esc(record_summary(e))}</p></header>', record_picture(e)]
    report = folder / 'REPORT.md'
    summary = None
    if report.exists():
        summary = next((b for h, b in sections(report.read_text()) if h and h.lower().startswith('summary')), None)
    if summary is None:
        summary = next((b for h, b in sections(notes_body(folder / 'NOTES.md')) if h and h.lower().startswith('findings')), None)
    rendered = Markdown(revision, report.parent if report.exists() else folder).render(summary) if summary else ''
    registers = ''
    if data and 'protection' in data:
        p = data['protection']
        body.append(f'''<section id="p11"><h2>Where the shield shadow ends</h2>
<p>The forward shield protects only what lies in its shadow. With the single-nozzle drive behind it, {p["critical_outside"]} of {p["critical_parts"]} critical parts
lie partly or wholly outside, the farthest by {p["max_protrusion_m"]:.1f} m, and {100 * p["radiator_outside_fraction"]:.1f} % of the radiator
area is outside. Being in the shadow is necessary, but it does not yet mean the shield stops the dust.</p>
<div class="figure">{elevation_svg(p)}</div></section>''')
        registers = (f'''<h3>Protection questions</h3><div class="scroll" tabindex="0"><table><thead><tr><th>Protection question</th><th>State</th></tr></thead><tbody>
{"".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in p["unresolved"])}</tbody></table></div>
<h3>Problem register</h3><p class="note">Values are filled from the FDP-1 record by the map's own model
({data["checks"]["passed"]}/{data["checks"]["total"]} of its checks pass). TBD marks a value with no adequate source.</p>'''
                     + register_cards(data["register"], "../../compare/" if data.get("compare") else None))
    figs = figures(folder)
    if figs:
        (out_dir / 'fig').mkdir(parents=True, exist_ok=True)
        cards = []
        for f in figs:
            name = f.relative_to(folder).as_posix().replace('/', '__')
            shutil.copy2(f, out_dir / 'fig' / name)
            caption = f.stem.replace('_', ' ')
            cards.append(f'<figure><a href="fig/{esc(name)}"><img src="fig/{esc(name)}" alt="{esc(caption)}" loading="lazy"></a>'
                         f'<figcaption>{esc(caption)}</figcaption></figure>')
        body.append(f'<section><h2>Figures</h2><div class="gallery">{"".join(cards)}</div></section>')
    rows = ''.join(f'<tr><th>{esc(k)}</th><td>{md.inline(v)}</td></tr>' for k, v in head.items() if k != 'Review')
    full_report = (f'<p class="note">Full report: <a href="{REPO}/blob/{revision}/{rel}/REPORT.md" rel="noopener"><code>{rel}/REPORT.md</code></a></p>'
                   if report.exists() else '')
    source = (f'<p class="note">The working record, in the project\'s own shorthand.</p>'
              f'<table class="meta"><tr><th>In detail</th><td>{md.inline(e["question"])}</td></tr>{rows}'
              f'<tr><th>Files</th><td><a href="{REPO}/tree/{revision}/{rel}" rel="noopener"><code>{rel}/</code></a></td></tr></table>{full_report}{registers}'
              f'<details><summary>Working notes</summary><div class="notes">{md.render(notes_body(folder / "NOTES.md"))}</div></details>')
    standing = '' if about_site else '<p class="note">A what-if, not part of the official design.</p>'
    findings = story_fold.fold("The study's own summary", rendered, 'summary', basis=True) if rendered else ''
    body.append(f'<section>{standing}{findings}{story_fold.fold("Source", source, "source", basis=True)}</section>')
    (out_dir / 'index.html').write_text(page(f'{record_title(e)} · Wayfarer engineering', record_summary(e), '\n'.join(body), 3, revision, built))


COMPARE_HEAD = '''
<link rel="stylesheet" href="../compare.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../compare.js"></script>'''


def compare_page(e, data, out_dir, revision, built):
    """engineering/compare/: per problem, today's ship (the Explore Ship GLB, the problem's subsystems solid) beside what the problem
    needs (the problem map's blockout, its groups solid), at one scale (web/engineering/compare.js). False if the map has no pairs."""
    cmp = lab_story(e['folder'], '--compare')
    if not cmp or not cmp.get('pairs'):
        return False
    reg = {r['id']: r for r in data['register']}
    cmp['problems'] = {i: {k: reg[i][k] for k in ('title', 'status', 'current', 'target', 'gap')} for i in reg}
    cmp['questions'] = {key: question for key, (question, _) in PROBLEMS.items()}
    cmp['source'] = {'map': e['name'], 'link': f'../{e["kind_dir"]}/{e["folder"].name}/'}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'compare.json').write_text(json.dumps(cmp, separators=(',', ':')))
    tabs = ''.join(f'<button role="tab" data-pair="{p["id"]}" class="{(web_identity.topic(p["id"]) or ("",))[0]}" title="{esc(reg[p["id"]]["title"])}'
                   f' · {esc((web_identity.topic(p["id"]) or ("", "", ""))[1])}"><i aria-hidden="true"></i>{esc(PROBLEMS[p["id"]][0])}</button>' for p in cmp['pairs'])
    body = f'''<header><p class="eyebrow">Simulations · what we have, what we need</p><h1>{SIM_NAME["compare"]}</h1>
<p class="lead">For each open problem: on the left the ship as it is built today, on the right what the problem needs. Both sides share
one camera and one scale, so a size difference is a real size difference.</p></header>
<section class="compare">
  <div class="pairs" role="tablist" aria-label="Problem">{tabs}</div>
  <div class="stage" id="stage">
    <canvas id="compare-view" aria-label="Side-by-side 3D comparison"></canvas>
    <div class="side-label left" data-q-keep><b>Today</b><span id="label-left"></span></div>
    <div class="side-label right" data-q-keep><b>Needed</b><span id="label-right"></span></div>
    <div class="gate" id="gate"><button id="load" class="primary">Load the 3D comparison</button>
      <span class="meta">Loads the 3D ship, a few MB.</span></div>
    <div class="cstatus" id="cstatus" hidden></div>
  </div>
  <div class="ctools"><span class="views" role="toolbar" aria-label="Camera"><button data-view="threequarter">3/4</button>
    <button data-view="side">Side</button><button data-view="top">Top</button><button data-view="front">Bow</button></span>
    <label><input type="checkbox" id="fit"> Fit each side (sizes no longer comparable)</label>
    <span class="meta" id="scale"></span></div>
  <article class="caption" id="caption"></article>
  <p class="note">Left: the approved model on <code>main</code>, as Explore Ship shows it; the problem's subsystems are solid and the rest is
    a ghost. Right: the <a href="{cmp["source"]["link"]}">{esc(e["name"])}</a> blockout, built at 1 m from the FDP-1 record on an
    earlier baseline of the ship. It shows what the problem needs, not a design: nothing on the right is canon.</p>
</section>'''
    (out_dir / 'index.html').write_text(page(SIM_NAME['compare'],
                                             'Per open problem, the ship as built beside what the problem needs, in 3D at one scale.',
                                             body, 2, revision, built, COMPARE_HEAD, crumb=('Simulations', 'simulations/'),
                                             guide=('compare', 'What the design has, next to what each open problem needs, at one scale.', 'Pick a problem in the list, then load the 3D view.')))
    return True


BUILD_HEAD = '''
<link rel="stylesheet" href="../build.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../build.js"></script>'''


BUILD_ORIGINS = {'local': 'made at Luna Yard from lunar stock delivered through Luna Harbor',
                 'import': 'a finished module made elsewhere and fitted at the yard',
                 'mixed': 'yard-made structure carrying delivered modules',
                 'open': 'no source decided',
                 'both': 'lunar freight and imported modules both pass here'}


# The visit's controls (#180); web/engineering/build-yard.js fills the captions, the scan, the stops and the trainee's route, with or without the 3D view.
BUILD_VISIT = '''<div class="visit" id="visit" hidden>
    <div class="vtools" role="toolbar" aria-label="The visit"><button type="button" id="vprev" aria-label="Previous stop">◀</button>
      <button type="button" id="vplay" aria-pressed="false">▶ Play</button><button type="button" id="vnext" aria-label="Next stop">▶</button>
      <input type="range" id="vscrub" min="0" max="1000" value="0" aria-label="Place in the visit"></div>
    <div id="vroute" hidden></div>
    <div class="vscan" id="vscan" hidden></div>
    <article class="caption" id="vcaption" aria-live="polite">Loading the visit…</article>
    <div id="vengineer"></div>
    <div class="vtools"><button type="button" id="vfollow" aria-pressed="false">Follow the part</button>
      <button type="button" id="vreset">Start over</button><button type="button" id="vleave">Leave the visit</button></div>
    <p class="note vhint">Drag or pinch the picture to look around on your own at any stop.</p>
    <details class="fold"><summary>All stops</summary><ol class="vstops" id="vstops"></ol></details>
  </div>'''


def build_trace(seq):
    """WF-8 (#92): one part followed from lunar freight through Luna Harbor and Luna Yard to its installation and its inspection in
    service (lab/studies/assembly-sequence [trace], the ISM-30 chain). Written into the page so it reads without WebGL or script;
    web/engineering/build.js shows each stage on the same Explore Ship geometry."""
    tr = seq.get('trace')
    if not tr:
        return ''
    step = next(s for s in seq['steps'] if s['id'] == tr['step'])
    cards = []
    for i, sg in enumerate(tr['stage'], 1):
        opens = ''.join(f'<li>{tag("OPEN")} {esc(o)}</li>' for o in sg.get('open', []))
        part = esc(sg['part'])
        if sg['id'] == 'install':
            part += f' <a href="#{step["id"]}">Step {step["n"]}, {esc(step["title"])}</a>.'
        link = f' <a href="{sg["link"][0]}">{esc(sg["link"][1])}</a>.' if sg.get('link') else ''
        og = sg.get('origin', '')
        cards.append(f'<li class="tstage" id="trace-{sg["id"]}" data-stage="{sg["id"]}">'
                     f'<button type="button" aria-controls="build-view"><b>{i}</b><span class="t">{esc(sg["name"])}</span>'
                     f'<span class="og og-{og}" title="{esc(BUILD_ORIGINS.get(og, ""))}">{esc(og)}</span></button>'
                     f'<p>{part}{link}</p>'
                     f'<details class="fold basis"><summary>Source{story_fold.FOR_THE_TEAM}</summary><p>{tag(sg["status"])} {esc(sg["ref"])}</p><p>{esc(sg["chain"])}</p>'
                     + (f'<ul class="plain">{opens}</ul>' if opens else '') + '</details></li>')
    sup = seq.get('supply', {})
    legend = ' '.join(f'<span class="og og-{k}">{k}</span> {esc(v)}.' for k, v in BUILD_ORIGINS.items() if k != 'both')
    return f'''<section class="trace" id="trace" aria-labelledby="trace-h">
    <h2 id="trace-h">From freight to service: follow {esc(tr["name"])}</h2>
    <p>{esc(re.sub(r' [(]WF-[0-9]+[)]', '', tr["why"]))} Every stage shows the same part of the 3D model.</p>
    <div class="tnav" role="toolbar" aria-label="Stage"><button id="tprev" aria-label="Previous stage">◀</button>
      <button id="tnext">Follow ▶</button><button id="texit" hidden>Back to the sequence</button></div>
    <ol class="tstages" id="tstages">{"".join(cards)}</ol>
    <details class="fold basis meta"><summary>Where each step's hardware comes from</summary><p>{legend}</p>
      <p>{tag(sup.get("status", "INFERRED"))} {esc(sup.get("note", ""))} The chain stages paraphrase IGNITION Technology 43 (ISM-29 to
      ISM-37); canon leaves the yard's position, distances and throughput open, and none are given here.</p></details>
  </section>'''


def build_page(e, seq, out_dir, revision, built):
    """engineering/build/: the assembly sequence, step by step on the Explore Ship model (web/engineering/build.js). The step list
    is written into the page, so it reads without WebGL; the 3D view adds the parts of each step to the ship built so far."""
    out_dir.mkdir(parents=True, exist_ok=True)
    seq = shield_terms.apply(seq)                  # step text under the current shield names (#77); part ids unchanged
    (out_dir / 'sequence.json').write_text(json.dumps(seq, separators=(',', ':')))
    phases = {p['id']: p for p in seq['phases']}
    led = seq['ledger']
    if led.get('architecture'):
        mass_note = (f'Mass comes from the WSI-1.0 architecture ledger, the ship\'s one mass authority: {led["dry_t"]:,.0f} t of hardware, '
                     f'structure and stores plus {led["propellant_t"]:,.0f} t of propellant is the departure mass of {led["total_t"]:,.0f} t, '
                     f'the {led["circulation_t"]:,.0f} t ring corridors included.')
    else:
        mass_note = (f'Mass comes from the placed mass model and the operating point: {led["dry_t"]:,.0f} t of hardware and stores plus '
                     f'{led["propellant_t"]:,.0f} t of propellant is {led["total_t"]:,.0f} t, the departure mass of {led["departure_t"]:,.0f} t '
                     f'plus the {led["circulation_t"]:,.0f} t ring corridors the operating point does not carry yet.')
    items, last = [], None
    for st in seq['steps']:
        if st['phase'] != last:
            if last:
                items.append('</ol></li>')
            ph = phases[st['phase']]
            items.append(f'<li class="phase" data-phase="{ph["id"]}"><h3><span>{ph["id"][1:]}</span> {esc(ph["name"])}</h3>'
                         f'<p class="note">{esc(ph["note"])}</p><ol class="steps">')
            last = st['phase']
        m = st['mass']
        mass = f'+{m["added_t"]:,.0f} t' if m['added_t'] >= 0.5 else ''
        og = st.get('supply', ['', ''])[0]
        origin = f' <span class="og og-{og}" title="{esc(BUILD_ORIGINS.get(og, ""))}">{esc(og)}</span>' if og else ''
        items.append(f'<li class="step" id="{st["id"]}" data-step="{st["id"]}"><button type="button" aria-controls="build-view">'
                     f'<b>{st["n"]}</b><span class="t">{esc(st["title"])}{origin}</span><span class="m">{mass}</span></button></li>')
    items.append('</ol></li>')
    n = len(seq['steps'])
    body = f'''<header><p class="eyebrow">Simulations · how Wayfarer is built</p><h1>{SIM_NAME["build"]}</h1>
<p class="lead">Follow one part from the Moon to the ship at Luna Yard, or put the whole ship together in {n} steps.</p></header>
<section class="build">
  <div class="modes" role="group" aria-label="What to see"><button type="button" data-mode="visit" aria-pressed="false">Visit Luna Yard</button>
    <button type="button" data-mode="steps" aria-pressed="true">Build step by step</button></div>
  <div class="stage" id="stage">
    <canvas id="build-view" aria-label="The ship as built up to the selected step"></canvas>
    <div class="veil" id="veil"></div>
    <div class="partmark" id="partmark" hidden></div>
    <div class="step-label" id="step-label"></div>
    <button type="button" class="vback" id="vback" hidden>Back to the route</button>
    <div class="gate" id="gate"><button id="vload" class="primary">Visit Luna Yard in 3D</button>
      <button id="load" class="secondary">Load the 3D build sequence</button>
      <span class="meta">Loads the 3D ship, a few MB.</span></div>
    <div class="cstatus" id="cstatus" hidden></div>
  </div>
  {BUILD_VISIT}
  <div class="seqview" id="seqview">
  <div class="btools">
    <span class="nav" role="toolbar" aria-label="Step"><button id="prev" aria-label="Previous step">◀</button>
      <button id="play" aria-label="Play the sequence">▶ Play</button><button id="next" aria-label="Next step">▶</button></span>
    <input type="range" id="scrub" min="1" max="{n}" value="1" aria-label="Step">
    <label><input type="checkbox" id="ghost" checked> Show what comes later as a ghost</label>
    <span class="views" role="toolbar" aria-label="Camera"><button data-view="auto" aria-pressed="true">Step</button><button data-view="threequarter">3/4</button>
      <button data-view="side">Side</button><button data-view="top">Top</button><button data-view="front">Bow</button><button data-view="aft">Aft</button></span>
  </div>
  <div class="massbar" id="massbar" aria-hidden="true"></div>
  <div class="bgrid">
    <ol class="phases" id="steps">{"".join(items)}</ol>
    <article class="caption" id="caption" aria-live="polite"></article>
  </div>
  <p class="note">The ship is put together in microgravity in the order its load paths allow: first the spine everything hangs from, then the
    drive at the open aft end, the radiators, the habitat rings, the tank farm and the shield that closes the bow, and last the insides and the
    propellant, in {len(seq["phases"])} phases.</p>
  </div>
  {build_trace(seq)}
  <p class="note">The order is a {tag(seq["status"])} judgment from the model's load paths, not part of the official design: no workbook owns an assembly
    sequence yet. {mass_note} The sequence will gain detail as the ship does;
    the reasoning is in the <a href="../{e["kind_dir"]}/{e["folder"].name}/">assembly-sequence study</a>.</p>
</section>'''
    (out_dir / 'index.html').write_text(page(SIM_NAME['build'],
                                             'The assembly sequence of G.U. Wayfarer 001, step by step from the spine to first ignition.',
                                             body, 2, revision, built, BUILD_HEAD, crumb=('Simulations', 'simulations/'),
                                             guide=('build', 'How the ship would be assembled at Luna Yard, step by step, and where its parts come from.', 'Visit Luna Yard and press Play, or load the build sequence and step through it with Next or the slider.')))
    return True

IGNITION_HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../ignition.js"></script>'''


SOURCE_TITLE = {'How the simulation works': 'Source and basis: how the simulation works', 'The numbers': 'All the numbers and where they come from'}


def runaway_section():
    """What a drive that runs away would do to the ship shown today (lab/studies/first-ignition-d ship.py; the flow case from fortress-flight)."""
    ship = json.loads((ROOT / 'lab/studies/first-ignition-d/results/ship.json').read_text())
    run, stop, heat, planned = ship['runaway'], ship['latest_stop'], ship['heat'], ship['plant']
    flow = json.loads((ROOT / 'lab/studies/fortress-flight/results/flight.json').read_text())['first_ignition']['flow_rows']
    rows = ''.join(f'<tr><td class="num">{r["g"]:g} g</td><td class="num">{r["ve_km_s"]:,.0f} km/s</td><td class="num">{r["flow_t_s"]:.2f} t/s</td>'
                   f'<td class="num">{r["propellant_gone_min"]:,.0f} min</td><td class="num">{r["wsi_structure_use"]:.1f}×</td></tr>' for r in flow)
    return f'''<section id="first-ignition"><h2>What if the drive runs away?</h2>
<p>A drive that heats itself does not explode; it pushes harder than planned and does not stop. On today's ship it would settle at
  {ship["k_sat"]:.2f} times the planned power: {run["g_start"]:.2f} g instead of {planned["planned_g"][0]:.2f} g at the start, {run["g_end"]:.2f} g when the
  tank is empty. After about {stop["day"]:.0f} days it could no longer brake to a stop.</p>
<p><a class="go" href="../first-ignition/">Try to stop it: First Ignition</a></p>
<h3>The other way to run away: more flow</h3>
<p>If the exhaust slows down at the same power, the push becomes hard, but the whole tank is gone within hours.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Load</th><th>Exhaust speed</th><th>Flow</th><th>Tank empty in</th><th>Load on the ship's frame</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">The radiators would have to run at {heat["T_K"]:,.0f} K, above their design but below the {heat["ceiling_K"]:,.0f} K they may reach.
  1× is what today's frame is sized for.</p></section>'''


def without_study_refs(value):
    """The simulation's sentences without the engine-study numbers they were taken from; the ledger on the page keeps the sources."""
    if isinstance(value, dict):
        return {k: without_study_refs(v) for k, v in value.items()}
    if isinstance(value, list):
        return [without_study_refs(v) for v in value]
    if not isinstance(value, str):
        return value
    value = re.sub(r'[\d,]+x more heat arrives', 'Far more heat arrives', value)
    value = re.sub(r'\s*\(1\.\d[AB]?(?:[ ,][^()]*)?\)', '', value).replace(' 4e-5 to be', ' 0.004 % to be')
    return re.sub(r'(?<=\d)x(?=[ ,.])', '×', value)


def ignition_page(e, d, out_dir, revision, built):
    """engineering/ignition/: the ignition-failures training simulation (web/engineering/ignition.js). Today's Vertex cluster as the
    budget assumes it beside the same ignition with the measured physics: Overload (energy), Meltdown (heat) and the visitor's own levers.
    Every number is written into the page from the study's result, so it reads without WebGL; the 3D view loads only the Explore Ship
    engine-part file (build.engine_file, about 0.4 MB), never the ship GLB."""
    out_dir.mkdir(parents=True, exist_ok=True)
    d = {**d, **{part: without_study_refs(d[part]) for part in ('levers', 'scenarios')}}
    keep = ('study', 'evidence', 'canon', 'imports', 'provenance', 'sources', 'constants', 'coils', 'proto', 'levers', 'reference', 'scenarios',
            'checks', 'parts', 'today', 'canon_absorbed_fraction', 'requirement', 'hybrid_with_driver', 'contract')
    (out_dir / 'ignition.json').write_text(json.dumps({k: d[k] for k in keep if k in d}, separators=(',', ':')))
    K, r, rq = d['constants'], d['reference'], d['requirement']
    sci = lambda v: f'{v:,.2g}'
    tw = lambda w: f'{w / 1e12:,.2f} TW' if w >= 1e11 else (f'{w / 1e9:,.2f} GW' if w >= 1e8 else f'{w / 1e6:,.1f} MW')
    ms = lambda t: f'{t * 1e3:,.2g} ms' if t < 1 else f'{t:,.2f} s'
    src = d['sources']; pv = d['provenance']
    srcl = lambda k: f'<span class="meta">{esc(src[k])}</span>'
    events = ''.join(
        f'<li class="ev" data-scn="{sc["id"]}" data-ev="{ev["id"]}" data-t="{ev["t"]}"><b>{esc(ms(ev["t"]) if ev["t"] else "0 s")}</b> '
        f'<span><strong>{esc(ev["title"])}.</strong> {esc(ev["text"])}</span></li>' for sc in d['scenarios'] for ev in sc['events'])
    modes = ''.join(f'<button role="tab" data-mode="{sc["id"]}" aria-selected="{"true" if i == 0 else "false"}"><b>{esc(sc["title"])}</b>'
                    f'<span>{esc(sc["subtitle"])}</span></button>' for i, sc in enumerate(d['scenarios']))
    modes += '<button role="tab" data-mode="design" aria-selected="false"><b>Your design</b><span>Pull the levers, see what fails first</span></button>'
    assumes = ''.join(f'<p class="assumes" data-scn="{sc["id"]}"><b>Isolated:</b> {esc(sc["assumes"])}</p>' for sc in d['scenarios'])
    levers = ''.join(f'''<div class="lever" data-lever="{l["id"]}"><label for="lv-{l["id"]}">{esc(l["label"])} <output id="lo-{l["id"]}"></output></label>
  <input type="range" id="lv-{l["id"]}" min="0" max="1000" step="1" aria-describedby="lw-{l["id"]}">
  <span class="meta" id="lw-{l["id"]}">{esc(l["what"])}</span></div>''' for l in d['levers'])
    ledger = ''.join(f'<tr><td>{a}</td><td class="num">{b}</td><td>{c}</td></tr>' for a, b, c in (
        ('Fusion power per engine the engine was studied at', f'{tw(K["Pf"])} (today\'s ship asks for {tw(d["today"]["P_W"])})', srcl('ledger')),
        ('Photons and neutrons absorbed behind the drawn shadow shield', f'{tw(K["PN"])} ({tw(K["PN_unshielded"])} without it)', srcl('ledger')),
        ('Charged plasma reaching the hardware', f'{tw(K["L"])} ({100 * K["leak0"]:.1f} % of the stream)', srcl('leak')),
        ('Radiator share per engine (canon: 75 % of 14.4 GW, four engines)', tw(K['cap']), srcl('power')),
        ('Heat over radiator, from the burn', f'<b>{r["burn_ratio"]:,.0f}×</b>', srcl('ledger')),
        ('Driver power for the targets (gain 100, 50 % efficient), never budgeted', f'{tw(r["driver_W"])}, {r["bank_ratio"]:,.0f}× the 50 MW pulse bank', srcl('ledger')),
        ('Heat over radiator, with the driver', f'<b>{r["ratio"]:,.0f}×</b> (1.7 hybrid: {d["hybrid_with_driver"]:,.0f}×)', srcl('ledger')),
        ('Engine heat capacity for +1000 K (1,244 t, cp 500 J/kg K)', f'{K["E1000"] / 1e12:.2f} TJ: used up in {ms(r["melt_s"])}', '<span class="meta">Vertex 1.5 (main), vertex_radiation.json treg.T3</span>'),
        (f'Nearest superconductor ({r["coil"]}), unshielded neutron life', f'{ms(r["coil_life_s"])}; four burns need {sci(r["run_s"] / r["coil_life_s"])}× attenuation', srcl('neutrons')),
        ('Coil shields for four engines (1.6B sizing)', f'{sum(c["shield_kg"] for c in d["coils"]) * 4 / 1e6:,.1f} kt against a {K["margin_kg"] / 1e3:.0f} t margin', srcl('neutrons')),
        ('Stored field energy released by a quench', f'{K["quench_J"] / 1e9:.1f} GJ per engine (about {K["quench_J"] / 4.184e9:.1f} t TNT)', srcl('quench')),
    ))
    checks = ''.join(f'<tr><td>{esc(c["label"])}</td><td class="num">{c["ratio"]:,.4g}×</td><td>{", ".join(c["fails"]) or "<b>holds</b>"}</td></tr>'
                     for c in d['checks'])
    proto = ''.join(f'<li><code>{esc(k)}</code> {esc(json.dumps(v))}</li>' for k, v in d['proto'].items())
    certainty = story_certainty.section(
        'Think of a kitchen pot on a volcano: whether the volcano is a little hotter or cooler does not matter. The heat is thousands of times too much, so even a large error in it leaves the answer the same.',
        f'Open <a href="#stage" data-preset="drawn">Your design</a> and press "Today\'s power". The heat falls from {r["ratio"]:,.0f}× to {d["today"]["ratio"]:,.0f}×, and the same three checks still fail. '
        'Then press "What holding takes" and look at how far each lever had to go.',
        story_certainty.ignition_rows(d))
    body = f'''<header><p class="eyebrow">Simulation · open problem</p><h1>{SIM_NAME["ignition"]}</h1>
<p class="lead">Switch on four compact fusion engines twice at once: on the left as the design hopes, on the right with the physics we know.
The right side takes far more heat than its radiators can carry.</p></header>
<ul class="keynums" aria-label="The heat problem in one number"><li>{science_values.heat_on_todays_ship()}</li></ul>
<details class="fold"><summary>Why other numbers for the heat appear</summary><p>The engine in this simulation is an earlier design, studied at {tw(K["Pf"])} of fusion power. It takes
{r["burn_ratio"]:,.0f} times more heat than its radiators carry, and {d["today"]["burn_ratio"]:,.0f} times at the {tw(d["today"]["P_W"])} today's ship asks for. The <a href="../fiji-drive/">Fiji Drive</a>
of today's ship hides most of its parts from the burn.</p></details>
<section class="ign">
  <div class="ign-modes" role="tablist" aria-label="Scenario">{modes}</div>
  <div class="stage" id="stage">
    <canvas id="ign-view" aria-label="The Vertex cluster at ignition: as budgeted and as measured"></canvas>
    <div class="side side-a" id="side-a">As the budget assumes<small>{100 * d["canon_absorbed_fraction"]:.3g} % of the fusion power absorbed</small></div><div class="side side-b" id="side-b">As the physics measures</div>
    <div class="gate" id="gate"><button id="load" class="primary">Start the simulation</button>
      <span class="meta">0.4 MB download</span></div>
    <div class="cstatus" id="cstatus" hidden></div>
  </div>
  {assumes}<p class="assumes" data-scn="design"><b>Everything together:</b> each failure is shown at its own time, as if the earlier ones had not
    stopped the burn.</p>
  <div class="itools">
    <span class="nav" role="toolbar" aria-label="Playback"><button id="play" aria-label="Pause">❚❚</button><button id="restart" aria-label="Restart">↺</button></span>
    <input type="range" id="scrub" min="0" max="1000" value="0" aria-label="Physical time">
    <span class="clock" id="clock">t = 0 s</span>
    <span class="views" role="toolbar" aria-label="View"><button data-split="split" aria-pressed="true">Side by side</button><button data-split="b" aria-pressed="false">Failure only</button></span>
  </div>
  <div class="stage-data"><div class="evcap" id="evcap" aria-live="polite"></div><div class="hud" id="hud" hidden></div></div>
  <div class="ign-side" role="region" aria-label="Simulation events, controls and results">
  <ol class="events" id="events">{events}</ol>
  <div class="design" id="design">
    <div class="levers">{levers}
      <p class="presets"><button data-preset="drawn">As drawn</button><button data-preset="today">Today's power</button><button data-preset="best">Best the studies found</button>
        <button data-preset="breakthrough">What holding takes</button><button id="share">Copy a link to this design</button></p></div>
    <div class="readouts" id="readouts" aria-live="polite"></div>
  </div>
  </div>
</section>
<section><h2>The question for you</h2>
<p>How would you manage the energy and the heat? The levers trade radiator area, shielding, plasma capture, a cleaner burn, target gain and a
  gentler burn against each other. Every lever helps somewhere, and none of them is enough. A working engine would need a burn about
  {rq["source_reduction"]:,.0f} times quieter in X-rays and neutrons and a nozzle that catches almost all of the plasma. If you find a design
  that holds, the link button keeps your levers in the address.</p></section>
{certainty}
{story_fold.subheads(runaway_section())}
<section><h2>The numbers</h2>
<div class="scroll" tabindex="0"><table><thead><tr><th>Quantity (per engine)</th><th>Value</th><th>Source</th></tr></thead><tbody>{ledger}</tbody></table></div>
<p class="meta">From the <a href="../{e["kind_dir"]}/{e["folder"].name}/">study behind this page</a> and the <a href="../vertex/">engine history</a>. The engine-study records are copied once into the study's imports from <code>{esc(pv["branch"])}</code> at
  <code>{esc(pv["commit"])}</code>, unchanged.</p></section>
<section><h2>How the simulation works</h2>
<p>The page does not run a physics code. It plays the recorded ledger: one lever model, written in the study's <code>model.py</code> and mirrored
  in the page script (the site check compares the two), scales the recorded powers, lives and energies with your levers. Where the heat lands
  comes from the 1.5 three-dimensional exposure trace of the engine's own meshes. Each part's share inside its group follows its area over the
  distance squared to the burn point. Each part warms at its share divided by its drawn mass, and it glows in the colour of a black body at its
  temperature. The clock shows physical time on a log scale. Motion after a failure is slowed down so that it can be seen.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Lever setting</th><th>Heat / radiator</th><th>Fails</th></tr></thead><tbody>{checks}</tbody></table></div>
<details><summary>Display choices (PROTOTYPE)</summary><ul class="plain meta">{proto}</ul></details>
<p class="note">Rendering: the four engines are one instanced mesh of the 264 inspection parts, and their temperatures, melting and fragments
  live in a small data texture. Each side of the split view takes a handful of draw calls, and nothing is drawn while the view is paused and
  still. The engine geometry is Explore Ship's inspection file, so this page adds no model download.</p></section>'''
    body = story_fold.records(body, keep=('The question for you', 'What if the drive runs away?', story_certainty.TITLE), basis=('The numbers', 'How the simulation works'), rename=SOURCE_TITLE)
    (out_dir / 'index.html').write_text(page(SIM_NAME['ignition'],
                                             'A training simulation of the open problem: the Vertex cluster at ignition, as budgeted and as measured.',
                                             body, 2, revision, built, IGNITION_HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('ignition', 'The drive switched on as budgeted, next to what measured physics allows.', 'Start, let it run to Overload, then open Your design and pull one lever.', ('Open problems', '../problems/'))))
    return True


DUST_HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../dust.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../dust.js"></script>'''


def burns_today():
    days = [f'{v:.0f}' for v in json.loads(ENGINE_RECORD.read_text())['need']['burn_days']]
    return f'{", ".join(days[:-1])} and {days[-1]} days'


def dust_page(e, d, out_dir, revision, built):
    """engineering/dust/: the dust-impacts training simulation (web/engineering/dust.js). One grain on the Bow Shield stack at 7 km/s beside the
    visitor's speed, the Vertex research trip through the T02 dust, and the visitor's stand-offs and attitude. Every number is written into
    the page from the study's result, so it reads without WebGL; the 3D view is procedural and loads no model file."""
    out_dir.mkdir(parents=True, exist_ok=True)
    d = shield_terms.apply(d)                      # lab sentences under the current shield names (#77)
    front = science_values.front()
    d = {**d, **{k: front[k] for k in ('stack', 'largest_stopped_kg', 'checks')},
         'headline': {**d['headline'], 'brow_breaches': front['grains_per_trip']['NOMINAL'], 'brow_breaches_per_trip': front['grains_per_trip']}}
    keep = ('study', 'provenance', 'constants', 'stack', 'regimes', 'regime_sources', 'speeds', 'masses', 'largest_stopped_kg', 'trip',
            'trip_items', 'levers', 'headline', 'vertex_2_6', 'cases', 'case_labels', 'checks', 'proto', 'contract')
    (out_dir / 'dust.json').write_text(json.dumps({k: d[k] for k in keep if k in d}, separators=(',', ':')))
    K, h, st, pv = d['constants'], d['headline'], d['stack'], d['provenance']
    vc = K['v_cruise']
    sig = lambda v, p=3: f'{float(f"{v:.{p}g}"):,}'.rstrip('0').rstrip('.') if abs(v) < 1e6 else f'{v:.{p}g}'
    kg = lambda m: (f'{sig(m * 1e3)} g' if m >= 1e-3 else f'{sig(m * 1e6)} mg' if m >= 1e-6 else f'{sig(m * 1e9)} µg' if m >= 1e-9
                    else f'{sig(m * 1e12)} ng' if m >= 1e-12 else f'{m:.1e} kg')
    cnt = lambda v: f'{v:,.0f}' if v >= 10 else f'{v:.2g}'
    ls = d['largest_stopped_kg']
    lsk = lambda v: ls[min(ls, key=lambda k: abs(float(k) - v))]
    speeds = ''.join(f'<button data-speed="{i}" aria-pressed="false" title="{esc(n)}">{esc(l)}</button>' for i, (l, v, n) in enumerate(d['speeds']))
    masses = ''.join(f'<button data-mass="{i}" aria-pressed="false">{esc(l)}</button>' for i, (l, m) in enumerate(d['masses']))
    nom = d['trip']['NOMINAL']
    listed_burns = burns_today()
    phases = ''.join(f'<li data-i="{i}"><b>{esc(p["name"])}</b> <span>{esc(p["text"])}</span></li>' for i, p in enumerate(nom['phases']))
    regimes = ''.join(f'<tr><td class="num">{"from " + sig(r[0]) + " km/s" if r[0] else "below 3 km/s"}</td><td><b>{esc(r[1])}</b></td><td>{esc(r[2])}</td></tr>'
                      for r in d['regimes'])
    ladder = ''
    for l, v, n in d['speeds']:
        e1 = 0.5 * 1e-9 * v * v
        ladder += (f'<tr><td>{esc(l)}</td><td class="num">{sig(v / 1e3)} km/s</td><td class="num">{sig(e1)} J</td>'
                   f'<td class="num">{sig(0.5 * K["amu"] * v * v / K["ev"])} eV</td><td>{esc(n)}</td></tr>')
    lv = d['levers']['NOMINAL']
    cases = ''.join(f'<tr><td>{esc(d["case_labels"][c][0])}</td><td class="num">{cnt(front["grains_per_trip"][c])}</td><td class="num">{cnt(d["levers"][c]["engines"][0])}</td>'
                    f'<td class="num">{cnt(d["levers"][c]["att_items"]["blades"][d["levers"][c]["att"].index(0.2)])}</td>'
                    f'<td class="num">{cnt(d["levers"][c]["att_items"]["rings"][d["levers"][c]["att"].index(0.2)])}</td></tr>'
                    for c in d['cases'])
    proto = ''.join(f'<li><code>{esc(k)}</code> {esc(json.dumps(v))}</li>' for k, v in d['proto'].items())
    meta = nom['meta']
    cl = d['case_labels']
    case_btns = ''.join(f'<button data-case="{c}" aria-pressed="{str(c == "NOMINAL").lower()}" title="{esc(cl[c][1])}"'
                        f'{" class=stress" if c == "HIGH" else ""}>{esc(cl[c][0])}</button>' for c in d['cases'])
    case_rows = ''.join(f'<tr><td><b>{esc(cl[c][0])}</b></td><td>{esc(cl[c][1])}.</td></tr>' for c in d['cases'])
    leg = science_values.leg_grains()
    certainty = story_certainty.section(
        'Double the speed and a grain hits with four times the energy. That part is certain. What the hit does to a shield at this speed is worked out from tests at a few km/s, and nobody has tested faster.',
        'Move Impact speed from 7 km/s to cruise and watch Energy: that number is exact. Then open The trip and switch the dust from Low to Stress test. The same shield lets through almost nothing or thousands of grains. '
        'That spread is how little is known about large grains far from the Sun.',
        story_certainty.dust_rows())
    body = f'''<header><p class="eyebrow">Simulation · open problem</p><h1>{SIM_NAME["dust"]}</h1>
<p class="lead">At {sig(vc / 1e3, 4)} km/s a grain of fine sand carries the energy of {sig(0.5e-9 * vc * vc / K["tnt"] * 1e3, 3)} g of TNT. In our model the same
shield stops grains of about {kg(float(f'{lsk(7e3):.1g}'))} at the speed of shield tests, but only about {kg(float(f'{lsk(vc):.1g}'))} at cruise. {marks.mark("model")}
Today's front layer flies {front["standoff_m"]:.0f} m ahead of the shield on the <a href="../protection/">Dust Lances</a>, so a broken grain has room to spread.</p></header>
<ul class="keynums" aria-label="Dust in three numbers">
  <li><b>{cnt(h["brow_breaches"])}</b>grains through the front layer in one trip of an earlier flight plan</li>
  <li><b>{cnt(h["engine_breaches"])}</b>breaches of the engine fronts while braking</li>
  <li><b>{K["target_events"]}</b>is what a safe design allows</li></ul>
<section class="ign" data-mode="grain">
  <div class="ign-modes" role="tablist" aria-label="View">
    <button role="tab" data-mode="grain" aria-selected="true"><b>One grain</b><span>The same grain at 7 km/s and at your speed</span></button>
    <button role="tab" data-mode="trip" aria-selected="false"><b>The trip</b><span>Every grain the ship meets, phase by phase</span></button>
    <button role="tab" data-mode="shield" aria-selected="false"><b>Your shield</b><span>Move the layers, steer better, see what holds</span></button></div>
  <p class="cases" role="group" aria-label="Dust environment">Dust: {case_btns}</p>
  <div class="stage" id="stage" data-view="grain">
    <canvas id="dust-view" aria-label="A dust grain striking the Bow Shield stack, or the ship flying through the dust"></canvas>
    <div class="side side-a" id="side-a">At 7 km/s, a speed at which shields are tested<small></small></div><div class="side side-b" id="side-b">At your speed<small></small></div>
    <div class="gate" id="gate"><button id="load" class="primary">Start the simulation</button>
      <span class="meta">Starts at once, no model to download</span></div>
    <div class="cstatus" id="cstatus" hidden></div>
  </div>
  <p class="assumes case-note" id="case-note"></p>
  <p class="assumes trip-note">This trip was calculated for an earlier flight plan with four burns of {nom["meta"]["burn_d"]:.0f} days. Today's ship burns for
    {listed_burns}, so its own count differs: about {cnt(leg["expected"])} grains through the front layer on each one-way leg, or one grain in about {1 / leg["expected"]:.0f} legs.</p>
  <p class="assumes trip-note">{science_values.shield_doubt()}</p>
  <div class="itools">
    <span class="nav" role="toolbar" aria-label="Playback"><button id="play" aria-label="Pause">❚❚</button><button id="restart" aria-label="Replay">↺</button></span>
    <input type="range" id="scrub" min="0" max="1000" value="0" aria-label="Time">
    <span class="clock" id="clock"></span>
    <span class="views" role="toolbar" aria-label="View"><button data-split="split" aria-pressed="true">Side by side</button><button data-split="b" aria-pressed="false">Your speed only</button></span>
  </div>
  <div class="stage-data"><div class="evcap" id="evcap" aria-live="polite"></div><div class="hud" id="hud" hidden></div></div>
  <div class="ign-side" role="region" aria-label="Simulation controls and results">
  <div class="grain-ctl">
    <div class="lever"><label for="g-speed">Impact speed <output id="g-speed-o"></output></label>
      <input type="range" id="g-speed" min="0" max="1000" step="1"><p class="presets">{speeds}</p></div>
    <div class="lever"><label for="g-mass">Grain mass <output id="g-mass-o"></output></label>
      <input type="range" id="g-mass" min="0" max="1000" step="1"><p class="presets">{masses}</p></div>
    <div class="readouts" id="g-read" aria-live="polite" tabindex="0"></div>
  </div>
  <ol class="phases" id="phases">{phases}</ol>
  <div class="design" id="design">
    <div class="levers">
      <div class="lever"><label for="lv-brow">Bow Shield layer stand-off <output id="lo-brow"></output></label>
        <input type="range" id="lv-brow" min="0" max="1000" step="1"><span class="meta">How far the sacrificial layer sits ahead of the Bow Shield. Farther
        spreads each grain's cloud over more skin.</span></div>
      <div class="lever"><label for="lv-eng">Engine-front bumper <output id="lo-eng"></output></label>
        <input type="range" id="lv-eng" min="0" max="1000" step="1"><span class="meta">A layer ahead of the four engine fronts for the braking burns.
        Where it would sit, the exhaust leaves the engines.</span></div>
      <div class="lever"><label for="lv-att">Attitude accuracy <output id="lo-att"></output></label>
        <input type="range" id="lv-att" min="0" max="1000" step="1"><span class="meta">How far the ship's axis may stray from the dust's direction. The
        radiator blades sit only 2° inside the Bow Shield's shadow.</span></div>
      <p class="presets"><button data-preset="drawn">As drawn</button><button data-preset="near">The earlier 2 m layer</button>
        <button data-preset="all">Everything at its limit</button><button id="share">Copy a link to this design</button></p></div>
    <div class="readouts" id="s-read" aria-live="polite"></div>
  </div>
  </div>
</section>
<section><h2>The question for you</h2>
<p>How would you protect a ship that meets every grain at {sig(vc / 1e3, 4)} km/s? Fields cannot push neutral dust aside, a warning comes
  milliseconds before the strike, and the exhaust vaporises only the finest smoke. What is left is mass, distance and aim: thicker layers,
  layers farther ahead, a ship that never turns its side or its engines into the dust, or a route through thinner dust. Each costs mass, length or
  time. Try the levers above; the link button keeps your design in the address.</p></section>
{certainty}
<section><h2>The numbers</h2>
<h3>Speed changes everything</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Impact</th><th>Speed</th><th>Energy of a 1 µg grain</th><th>Per nucleon</th><th></th></tr></thead>
<tbody>{ladder}</tbody></table></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Impact speed</th><th>The grain</th><th></th></tr></thead><tbody>{regimes}</tbody></table></div>
<p class="meta">{esc(d["regime_sources"])}.</p>
<h3>The trip</h3>
<p>The Vertex research mission: four burns of {sig(meta["burn_d"])} days, {sig(meta["burn_AU"])} AU each, to a turn-around {sig(meta["destination_AU"])} AU
  from the Sun and home, {sig(h["trip_days"])} days in all. The ship accelerates bow first and brakes engine first, and turns twice at full speed.
  Expected events over one trip:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Dust case</th><th>What it assumes</th></tr></thead><tbody>{case_rows}</tbody></table></div>
<p class="meta">Cases are envelopes of the published measurements, not probabilities. The justified envelope is the Engine thread's Vertex 2.7
  proposal (<code>{esc(pv["justified_commit"])}</code>); its owner decision is open. The stress test stays a conditional safety gate.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Dust</th><th>Through the front layer</th><th>Engine-front breaches</th><th>Blade punctures</th>
  <th>Ring breaches</th></tr></thead><tbody>{cases}</tbody></table></div>
<p class="meta">Design rule: at most {K["target_events"]} expected critical events per trip. One correction to the Vertex 2.6 path: a braking
  burn covers more distance than the accelerating burn of the same length, and Vertex 2.6 started both braking burns too late, so its home braking
  ran through the Sun ({sig(d["vertex_2_6"]["min_r_AU"])} AU). Corrected, the engine-front breaches fall from {cnt(d["vertex_2_6"]["engine_breaches"])}
  to {cnt(h["engine_breaches"])}; the Bow Shield's numbers are unchanged. Copied unchanged from <code>{esc(pv["branch"])}</code> at
  <code>{esc(pv["commit"])}</code>: {", ".join(f"<code>{esc(f)}</code>" for f in pv["files"])}.</p></section>
<section><h2>How the simulation works</h2>
<p>From the <a href="../{e["kind_dir"]}/{e["folder"].name}/">study behind this page</a>. The page does not run a physics code. One grain: the energy, size and energy per nucleon are exact; the outcome follows the order-of-magnitude
  rules of the Vertex studies. A layer at least a quarter of the grain's diameter thick turns it into a cloud that spreads in a cone over the
  stand-off, and the skin fails when the cloud lays more than its allowed energy per square metre. Without a layer, the crater volume grows with
  the energy. The page script mirrors the study's <code>model.py</code>, and the site check compares the two. Nothing has been tested above
  about 100 km/s, so everything above that is an extrapolation. The trip: the dust model integrates the published dust densities along the
  path. Sparks stand for many grains each; red sparks for breaches; the counters are the model's numbers. The ship is a schematic of the
  Explore Ship proportions.</p>
<details><summary>Display choices (PROTOTYPE)</summary><ul class="plain meta">{proto}</ul></details>
{shield_terms.legend_html(esc)}</section>'''
    body = story_fold.records(body, keep=('The question for you', story_certainty.TITLE), basis=('The numbers', 'How the simulation works'), rename=SOURCE_TITLE)
    (out_dir / 'index.html').write_text(page(SIM_NAME['dust'],
                                             'A training simulation of the open problem: what dust does to Wayfarer at speeds up to 0.016 c.',
                                             body, 2, revision, built, DUST_HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('dust', 'One grain of dust hitting the shield at test speed (left) and at cruise speed (right).', 'Start, then move Impact speed and watch the right side.', ('Open problems', '../problems/'))))
    return True


FUSION_HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../fusion.css">
<script type="module" src="../fusion.js"></script>'''

CLASS_CHIP = {'ESTABLISHED': ('KNOWN', 'established'), 'MODEL-BASED': ('CALCULATED', 'model-based'), 'SPECULATIVE': ('SPECULATIVE', 'speculative'),
              'ASSUMED': ('ASSUMED', 'assumed'), 'ENGINEERING': ('WORKING', 'engineering')}


def chip(cls):
    c, w = CLASS_CHIP[cls]
    return f'<span class="st st-{c}">{esc(w)}</span>'


def fusion_page(e, d, out_dir, revision, built):
    """engineering/fusion/: the Fusion engine explainer (web/engineering/fusion.js), from the selective-fusion study. Where a D-3He
    burn's energy goes: charged products for thrust, neutrons, X-rays, heat in hardware, over fuel mix, temperature, hot-ion mode,
    spin polarisation and how much radiation the hardware sees. The page reads values from fusion.json (model.py) and does the same
    linear ledger; the numbers below are written in from the study so the page reads without JavaScript."""
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = ('contract', 'canon', 'axes', 'fields', 'grid', 'reference', 'reference_ledger', 'constants', 'checks')
    (out_dir / 'fusion.json').write_text(json.dumps({k: d[k] for k in keep if k in d}, separators=(',', ':')))
    K, L, C = d['canon'], d['reference_ledger'], d['constants']
    E = C['energies_MeV']
    pc = lambda v: f'{100 * v:.1f} %' if v >= 0.001 else f'{100 * v:.2f} %'
    budget = K['hot_radiator_W'] * K['hot_share']
    pol_btns = ''.join(f'<button data-pol="{k}" aria-pressed="{str(k == "none").lower()}">{esc(v["label"])} {chip(v["cls"])}</button>'
                       for k, v in d['axes']['pol'].items())
    rows = [('thrust', 'Useful for thrust', 'Charged products the magnetic nozzle aims backwards', L['thrust']),
            ('spread', 'Leaves the nozzle sideways', 'Charged exhaust that is not aimed: no thrust, but no heat in the ship', L['spread']),
            ('photon', 'X-rays (bremsstrahlung)', 'Hot electrons radiate; fields cannot hold light', L['photon']),
            ('neutron', 'Neutrons', 'No charge: they cross every field and stop only in matter', L['neutron']),
            ('loss', 'Injector losses', 'Hot-ion mode only: heat in the injectors that keep the ions hotter', L['injector_loss'])]
    ledger_rows = ''.join(f'<tr data-k="{k}"><th scope="row"><i class="sw sw-{k}"></i>{esc(a)}<small>{esc(b)}</small></th><td class="num">{pc(v)}</td>'
                          f'<td><span class="fbar"><i style="width:{min(100, 100 * v):.1f}%"></i></span></td></tr>' for k, a, b, v in rows)
    lever_rows = ''.join(f'<tr><td><b>{esc(a)}</b></td><td>{esc(b)}</td><td>{chip(c)}</td></tr>' for a, b, c in (
        ('Selective fuelling (D-lean)', 'Less deuterium, more helium-3: fewer D-D collisions, so fewer neutrons. It costs reaction rate, so the X-ray share grows.', 'ESTABLISHED'),
        ('Hot-ion mode', 'Heat the ions and keep the electrons cooler: fewer X-rays per fusion. It costs injector power to hold the gap.', 'MODEL-BASED'),
        ('Spin-polarised D and ³He', 'Aligned nuclear spins raise the D-³He rate up to 1.5 times. Never shown inside a burning plasma.', 'MODEL-BASED'),
        ('D-D suppression by polarisation', 'Aligned deuterons might fuse with each other less often. Theory disagrees and nothing is measured yet.', 'SPECULATIVE'),
        ('Less radiation on hardware', 'Keep coils and structure out of the burn\'s view, so X-rays escape to space instead of heating the ship.', 'ENGINEERING'),
        ('AI-assisted control', 'Fast control of the plasma\'s collective modes, injectors and fields. It steers populations of particles, never single nuclei.', 'ENGINEERING')))
    checks = len(d['checks'])
    neutrons = lambda key: pc(dict(zip(d['fields'], d['grid'][key]))['neutron'])
    certainty = story_certainty.section(
        'Think of a fire that glows, sparks and pushes a piston at once. Which reactions happen is known from the laboratory. How the energy splits in a real engine is our calculation, and nobody has kept this fire burning.',
        f'Open Energy budget and raise the temperature from 100 to 200 keV at 50 % deuterium. The neutron share climbs from {neutrons("none|thermal|100|0.50")} to {neutrons("none|thermal|200|0.50")}. '
        f'Now lower the deuterium share to 20 %: it drops to {neutrons("none|thermal|200|0.20")}, but the X-rays grow. Every gain has a price.',
        story_certainty.fusion_rows(d))
    body = f'''<header><p class="eyebrow">Simulations · concept explainer</p><h1>{SIM_NAME["fusion"]}</h1>
<p class="lead">Making deuterium and helium-3 fuse is half the job. The other half is getting the energy into exhaust that a magnetic nozzle can aim,
and not into neutrons, X-rays and heat inside the ship. Change the fuel and see where the energy goes.</p></header>
<ul class="keynums" aria-label="The burn in three numbers">
  <li><b>{pc(L["thrust"])}</b>of the energy becomes thrust</li>
  <li><b>{pc(L["photon"])}</b>leaves as X-rays</li>
  <li>{science_values.heat_on_todays_ship()}</li></ul>
<details class="fold"><summary>Why other numbers for the heat appear</summary><p>{L["radiator_multiple"]:,.0f}× is a plain burn in an earlier engine, whose own parts
stand in the light. The <a href="../fiji-drive/">Fiji Drive</a> of today's ship hides most of its parts and still takes {science_values.fiji_radiation_gap():,.0f}× what it is allowed.</p></details>
<section class="ign fus" data-mode="reaction">
  <div class="ign-modes" role="tablist" aria-label="View">
    <button role="tab" data-mode="reaction" aria-selected="true"><b>Reactions</b><span>Which nuclei fuse, and what comes out</span></button>
    <button role="tab" data-mode="engine" aria-selected="false"><b>Engine</b><span>Where each product goes in the engine</span></button>
    <button role="tab" data-mode="budget" aria-selected="false"><b>Energy budget</b><span>Every watt, from fusion to thrust or heat</span></button></div>
  <div class="stage live" id="stage">
    <canvas id="fusion-view" role="img" aria-label="Animated diagram of the fusion engine; the same numbers are in the readouts beside it"></canvas>
  </div>
  <div class="itools">
    <span class="nav" role="toolbar" aria-label="Playback"><button id="play" aria-label="Pause">❚❚</button></span>
    <span class="meta">Moving dots are a picture of the shares, not individual nuclei.</span>
  </div>
  <div class="stage-data"><div class="evcap" id="evcap"></div></div>
  <div class="ign-side" role="region" aria-label="Controls and results">
    <div class="levers">
      <div class="lever"><label for="c-d">Fuel mix: deuterium share <output id="o-d">50 %</output></label>
        <input type="range" id="c-d" min="0" max="{len(d["axes"]["d_share"]) - 1}" step="1" value="{d["axes"]["d_share"].index(d["reference"]["d_share"])}">
        <span class="meta">Share of the fuel nuclei that are deuterium; the rest is helium-3. 50 % is the usual 1:1 mix.</span></div>
      <div class="lever"><label for="c-t">Ion temperature <output id="o-t">100 keV</output></label>
        <input type="range" id="c-t" min="0" max="{len(d["axes"]["Ti"]) - 1}" step="1" value="{d["axes"]["Ti"].index(d["reference"]["Ti"])}">
        <span class="meta">How hot the fuel nuclei are. 100 keV is about 1.2 billion degrees.</span></div>
      <p class="presets" role="group" aria-label="Operating mode"><button data-modeop="thermal" aria-pressed="true">Thermal: electrons as hot as ions</button>
        <button data-modeop="hot-ion" aria-pressed="false">Hot-ion: electrons at 70 % {chip("MODEL-BASED")}</button></p>
      <p class="presets" role="group" aria-label="Spin polarisation">{pol_btns}</p>
      <div class="lever"><label for="c-x">X-rays that hit the ship <output id="o-x">{round(100 * C["photon_exposure_ref"])} %</output></label>
        <input type="range" id="c-x" min="0" max="100" step="1" value="{round(100 * C["photon_exposure_ref"])}"><span class="meta">Share of the
        X-rays that strike coils, shield and structure. {round(100 * C["photon_exposure_ref"])} % is what the parts of our research engine intercept.
        Neutrons: {round(100 * C["neutron_absorbed"])} % are absorbed by the engine and shield.</span></div>
      <p class="presets"><button id="ref">Reset to the reference point</button><button id="share">Copy a link to this setting</button></p>
    </div>
    <div class="readouts" id="read">
      <p class="first" id="verdict" aria-live="polite"><b>Reference point</b>: 1:1 fuel, 100 keV, thermal, no polarisation.</p>
      <table class="fled"><caption>Where 100 % of the fusion power goes</caption><tbody id="ledger">{ledger_rows}</tbody></table>
      <table class="fsum"><tbody>
        <tr><th scope="row"><i class="sw sw-heat"></i>Becomes heat in the ship</th><td class="num" id="r-heat">{pc(L["heat"])}</td></tr>
        <tr><th scope="row"><i class="sw sw-escape"></i>Radiation that escapes to space</th><td class="num" id="r-escape">{pc(L["escape"])}</td></tr>
        <tr><th scope="row">Reactions by count: D–³He / D–D / T–D</th><td class="num" id="r-mix">–</td></tr>
        <tr><th scope="row">Fusion power at the same plasma pressure</th><td class="num" id="r-rel">–</td></tr>
      </tbody></table>
      <p class="scale" id="r-scale">At the Wayfarer's operating point ({K["jet_W"] / 1e12:.0f} TW of jet): heat in the ship about
        {L["heat_W"] / 1e9:,.0f} GW, against {budget / 1e9:.1f} GW of radiator for the drive: <b class="bad">{L["radiator_multiple"]:,.0f}×</b> too much.</p>
    </div>
  </div>
</section>
{certainty}
<section><h2>The reaction we want</h2>
<div class="fcards">
  <div class="fcard good"><p class="eq">D + ³He → ⁴He + p</p><p>{E["dhe3"]} MeV, all of it in two charged particles: an alpha particle
    ({E["alpha"]} MeV) and a proton ({E["proton"]} MeV). Magnetic fields can hold, steer and aim charged particles, so this energy can become
    exhaust. That is why D–³He is the fuel of the Fiji Drive.</p></div>
  <div class="fcard"><p class="eq">Why it is hard</p><p>D and ³He repel each other. They fuse well only at around a billion degrees, and even
    then most close encounters just bounce. At those temperatures the electrons radiate X-rays, and some deuterons meet other deuterons.</p></div>
</div></section>
<section><h2>What causes problems</h2>
<div class="fcards">
  <div class="fcard bad"><p class="eq">D + D → ³He + n</p><p>Half of all D–D reactions. The {E["ddn_n"]} MeV neutron has no charge: it passes
    every field, then heats and damages the structure it stops in, and it makes the shield heavy.</p></div>
  <div class="fcard warn"><p class="eq">D + D → T + p</p><p>The other half: both products are charged and useful, but the tritium (T) can later
    meet a deuteron.</p></div>
  <div class="fcard bad"><p class="eq">T + D → ⁴He + n</p><p>A follow-up reaction: its {E["dt_n"]} MeV neutron is the most damaging of all. The
    model assumes {round(100 * C["t_burn"])} % of the tritium burns before it leaves.</p></div>
  <div class="fcard warn"><p class="eq">X-rays (bremsstrahlung)</p><p>Hot electrons swerving past nuclei give off X-rays. Light ignores magnetic
    fields, so whatever share of the sky the hardware fills, it absorbs that share as heat.</p></div>
  <div class="fcard bad"><p class="eq">Waste heat</p><p>A spacecraft can only lose heat by radiating it. Every watt that lands in the hardware
    needs radiator area, and the Wayfarer's drive budget allows about {K["absorbed_fraction"] * 1e5:g} watts per 100,000 watts of fusion.</p></div>
</div></section>
<section><h2>What Wayfarer is trying to improve</h2>
<p>Selective Fusion Engineering is the name for the set of methods that could make the burn cleaner without breaking physics. Each one has a
  cost. None of them closes the heat budget alone. Future technology can improve control within physics, but not the physics itself.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Lever</th><th>What it does</th><th>How sure</th></tr></thead><tbody>{lever_rows}</tbody></table></div>
<p class="meta"><b>established</b>: textbook physics · <b>model-based</b>: expected from theory, not shown in a burning plasma ·
  <b>speculative</b>: physically motivated, unmeasured · <b>engineering</b>: depends on the design, not on new physics.</p></section>
<section><h2>How the simulation works</h2>
<p>The page does not run a plasma code. A small model (<code>model.py</code> of the <a href="../{e["kind_dir"]}/{e["folder"].name}/">study behind this page</a>) splits one watt of fusion power at each setting:
  Bosch–Hale reaction rates for D–³He and both D–D branches (measured cross sections above 100 keV; D–³He held at its 190 keV value), the relativistic bremsstrahlung formula and the standard electron–ion heat
  exchange, the same code as the Vertex engine studies. The page reads those splits from <code>fusion.json</code> and adds the linear part:
  how much radiation hits the ship, the canon nozzle efficiency of {K["directed_efficiency"]:g}, and the Wayfarer's operating point. The site
  check compares the page with the model at {checks} points.</p>
<details><summary>Assumptions and simplifications</summary><ul class="plain">
  <li>A uniform plasma with electrons as hot as the ions (thermal), or at {round(100 * C["te_over_ti_hot"])} % of them (hot-ion). Hot-ion mode
    costs the power that flows from hot ions to cooler electrons; the injectors that replace it are assumed to be {round(100 * C["injector_eff"])} %
    efficient (advanced technology), and their losses are heat.</li>
  <li>Polarised fuel: full polarisation, D–³He rate ×1.5 (nuclear theory, supported by low-energy measurements, never shown in a plasma). The
    D–D suppression option assumes ×0.25: one 1999 analysis predicts about 0.22 at 90 keV, fits to D–D data predict no suppression, and the
    experiment designed to measure it has not reported a value.</li>
  <li>{round(100 * C["t_burn"])} % of the D–D tritium burns (assumed). Not modelled: synchrotron radiation, energy transport, burn dynamics,
    helium-3 made by D–D, loss of polarisation. Each of these would change the numbers, mostly for the worse.</li>
  <li>"Fusion power at the same plasma pressure" compares how hard each setting is to run: magnets hold a pressure, not a reaction rate.</li>
  <li>The Wayfarer numbers ({K["jet_W"] / 1e12:.0f} TW of jet, a {K["hot_radiator_W"] / 1e9:.1f} GW hot radiator of which the drive may use
    {round(100 * K["hot_share"])} %, the absorbed-fraction target {K["absorbed_fraction"]:g}) come from the ship's parameters. The reference point
    is a simple thermal burn, not the Vertex engine's own pulsed model, whose studies found at least 854× too much heat.</li>
</ul></details>
<p class="meta">Data classes: the ship numbers are specification (SPEC); everything the controls change is simulation state (SIM) and never
  changes the ship. Why not an accelerator engine instead? See the <a href="../studies/accelerator-fusion/">accelerator-fusion study</a>:
  a grounded negative result.</p></section>'''
    body = story_fold.records(body, keep=(story_certainty.TITLE,), basis=('How the simulation works',), rename=SOURCE_TITLE)
    (out_dir / 'index.html').write_text(page(SIM_NAME['fusion'],
                                             'An interactive explainer of a D-3He fusion engine concept: which reactions help, which hurt, and where the energy goes.',
                                             body, 2, revision, built, FUSION_HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('fusion', 'Where the energy of a D-3He fusion burn goes: thrust, neutrons, X-rays or heat in the ship.',
                                                    'Open Energy budget, then move the fuel mix and switch on polarisation.', ('Open problems', '../problems/'))))
    return True


def vertex_page(spec, engine, out_dir, revision, built):
    """engineering/vertex/: the propulsion lineage, Vertex Research Demonstrator -> Compact Vertex Engine -> Propulsion Cluster,
    with every number from the pure modules (vertex_engine, vertex_cluster) and each row's evidence class."""
    import vertex_cluster as vc
    import vertex_engine as ve
    import vertex_structure as vs
    if not vc.active(spec):
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    r, eng, cl = spec['vertex_research'], spec['vertex_engine'], spec['propulsion_cluster']
    fit, chk, rad = ve.fit_screen(spec), vc.check(spec), vc.radiation(spec)
    env, mass, mag, gaps = fit['envelope'], ve.mass_estimate(spec), chk['magnetics'], chk['gaps']
    num = lambda v: '—' if v is None else f'{v:,.4g}'
    calc_rows = ''.join(
        f'<tr><td><code>{c["id"]}</code> {esc(c["quantity"])}</td>'
        f'<td class="num">{num(c["research"])}</td>'
        f'<td class="num">{num(c["compact"])}</td><td>{esc(c["unit"])}</td><td>{tag(c["evidence"])}</td>'
        f'<td>{esc(c["formula"])}<br><span class="meta">{esc(c["validity"])}</span></td></tr>' for c in ve.calculations(spec))
    spec_rows = ''.join(
        f'<tr><td><code>{esc(x["id"])}</code> {esc(x["name"])}</td><td>{tag("SPECULATIVE")}</td><td>{esc(x["effect"])}</td>'
        f'<td>' + ', '.join(f'<a href="../breakthrough-lab/#{b.strip()}"><code>{b.strip()}</code></a>' for b in x['extends'].split(',')) + '</td></tr>'
        for x in eng['speculative']['items'])
    mass_rows = ''.join(f'<tr><td>{esc(k.replace("_", " ").lower())}</td><td class="num">{v / 1e3:,.0f} t</td></tr>'
                        for k, v in sorted(mass['by_category'].items(), key=lambda kv: -kv[1]) if v >= 500)
    figs = ''.join(f'<figure><img src="../{f}" alt="{esc(a)}" loading="lazy"><figcaption>{esc(a)}</figcaption></figure>'
                   for f, a in (('vertex_engine.jpg', 'The Compact Vertex Engine, cut away: cartridge, collar, shield, closure coils, four nozzle loops'),
                                ('vertex_cluster.jpg', 'The four-engine cluster at the aft end of the ship, seen from behind the ship'))
                   if (ROOT / 'web/engineering' / f).exists())
    if spec['propulsion_representation']['active'] == 'DISTRIBUTED_FIJI_CROWN':
        lead = (f'<p class="lead">Today the ship shows the Fiji Drive: four self-contained engines at the stern, in the shadow of the '
                f'{spec["forward_shield"]["diameter"]["value"]:.0f} m shield. They grew out of the Vertex engine on this page, which is their history.</p>')
    else:
        lead = (f'<p class="lead">The ship now shows a {tag(spec["propulsion_representation"]["status"])} drive: four copies of one reusable Compact Vertex Engine, '
                f'linked from a single source into a Propulsion Cluster behind the {spec["forward_shield"]["diameter"]["value"]:.0f} m shield. It is a working representation, '
                'not part of the official design: the official Fiji Drive and every mission number stay as they are, and the research demonstrator it comes from stays BLOCKED.</p>')
    parts = {'structure': structure_section(spec, vs), 'magnet': magnet_section(spec), 'plasma': plasma_section(spec),
             'radiation': radiation_section(spec), 'fiji': fiji_section(spec), 'fiji-a': fiji_a_section(spec), 'source': source_section(spec),
             'dynamic': dynamic_section(spec), 'adaptive': adaptive_section(spec)}
    pages = [engine_page(engine, out_dir / 'anatomy', revision, built), *(vertex_part_page(key, section, out_dir, revision, built) for key, section in parts.items())]
    cards = (f'<a class="card" href="anatomy/" data-anchors="anatomy {" ".join(g["slug"] for g in engine["groups"])}"><strong>{story_engine.TITLES["parts"]}</strong>'
             '<span>Ten groups of parts, labelled on the engine the ship carries today.</span></a>')
    cards += ''.join(f'<a class="card" href="{VERTEX_PARTS[key][0]}/" data-anchors="{" ".join(story_fold.anchors(section))}">'
                    f'<strong>{esc(VERTEX_PARTS[key][1])}</strong><span>{esc(VERTEX_PARTS[key][2])}</span></a>' for key, section in parts.items())
    lineage = f"""<div class="grid2">
 <div class="panel"><h3>A · {esc(r["name"])} <code>{esc(r["id"])}</code> {esc(r["version"])}</h3>
  <p>{tag(r["gate2_verdict"])} {esc(r["gate2_reason"])}</p>
  <p class="meta">{r["module_length_m"]:.0f} m module, r {r["module_radius_m"]:.1f} m, burn point {-r["burn_x_local_m"]:.0f} m aft,
   {r["yield_t_TNT"]:.1f} t TNT at {r["pulse_rate_Hz"]:.0f} Hz, {r["fusion_TW"]:.1f} TW, {r["thrust_MN"]:.2f} MN. Kept unchanged as asset
   <code>WF_VERTEX_RESEARCH</code>.</p></div>
 <div class="panel"><h3>B · {esc(eng["name"])} <code>{esc(eng["id"])}</code> {esc(eng["version"])}</h3>
  <p>{env["length"]:.1f} m long, r {env["max_radius"]:.2f} m (limit {fit["max_radius_limit"]:.1f} m), {fit["parts"]} parts in
   {len(ve.CATEGORIES)} functional categories, about {mass["total_kg"] / 1e3:,.0f} t {tag(mass["evidence"])}. One asset,
   <code>{esc(eng["asset"])}</code>; the cluster links it, never copies it.</p></div>
 <div class="panel"><h3>C · {esc(cl["name"])} <code>{esc(cl["id"])}</code> {esc(cl["version"])}</h3>
  <p>{cl["engine_count"]} engines on a {cl["pitch_radius_m"]:.0f} m pitch circle, canted {cl["cant_deg"]:.0f}°, {esc(cl["order"])}.
   Neighbour gap {gaps["adjacent_gap_m"]:.1f} m, central opening {gaps["central_opening_m"]:.1f} m, outer radius {gaps["outer_radius_m"]:.1f} m
   ({chk["visual_ratio"]:.2f} of the shield radius), overall hardware length {chk["overall_hardware_length_m"]:.1f} m.</p></div>
</div>
<h3>What changed on the way</h3>
<ul class="plain">
 <li><b>Retained:</b> the Vertex architecture (target cartridge and launcher, X-ray shield, closure coils, a four-loop magnetic nozzle) and the
  research armour fluence, so the compact yield follows from the stand-off by the inverse-square law.</li>
 <li><b>Redesigned:</b> the 104 m stand-off became {fit["stations"]["shield_aft"] - fit["stations"]["burn"]:.0f} m; the loops are re-proportioned,
  not scaled (the loop-radius to stand-off ratios spread by more than 1.5×); the frame hands the thrust to the twelve aft thrust-ring nodes clear of
  the antenna sweeps.</li>
 <li><b>Miniaturized:</b> one engine is about a hundredth of the research yield per pulse and runs a quarter of the design power.</li>
 <li><b>Speculative:</b> the five items below. Each extends a Breakthrough Lab entry and stays speculative until that entry is resolved.</li>
 <li><b>Unresolved:</b> the coil and inter-engine field forces (<a href="structure/">structure study</a>: up to {max(abs(c["Fz_N"]) for c in vs.coil_forces(spec, "NOMINAL")) / 1e6:.0f} MN on one loop
  and {abs(vs.inter_engine(spec)[0]["radial_N"]) / 1e6:.1f} MN pulling each engine toward the axis, against {mag["thrust_per_engine_MN"]:.2f} MN thrust per engine),
  the radiator line of sight to the burn points ({100 * rad["radiator_fraction"]:.1f} %), and the heat flux at
  the design point, {next(c["compact"] for c in ve.calculations(spec) if c["id"] == "C-05"):.0f}× the research load.</li>
</ul>"""
    numbers = f"""<p>Research values are the V4 demonstrator; compact values follow from the drawn geometry. {tag("CALCULATED")} rows are formulas on sourced or drawn
  inputs, {tag("ENGINEERING_PROTOTYPE")} rows are our unsourced choices, {tag("SPECULATIVE")} rows need a breakthrough.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Quantity</th><th>Research</th><th>Compact</th><th>Unit</th><th>Evidence</th><th>Formula</th></tr></thead>
<tbody>{calc_rows}</tbody></table></div>
<div class="grid2"><div class="panel"><h3>Engine mass by function</h3><table>{mass_rows}</table><p class="meta">{esc(mass["basis"])}</p></div>
<div class="panel"><h3>Cluster screens</h3><table>
 <tr><td>Layouts screened</td><td class="num">{chk["study"]["candidates"]} ({chk["study"]["passing"]} pass)</td></tr>
 <tr><td>Neighbour exhaust seen by an engine</td><td class="num">{100 * rad["neighbour_loop_fraction"]:.2f} %</td></tr>
 <tr><td>Radiator area seeing a burn point</td><td class="num">{100 * rad["radiator_fraction"]:.1f} %</td></tr>
 <tr><td>Six engines instead of four</td><td class="num">pitch {chk["six_engine"]["passing_pitch_m"]:.0f} m, outer r {chk["six_engine"]["passing_outer_radius_m"]:.1f} m</td></tr>
 <tr><td>Net magnetic torque</td><td>{esc(mag["net_torque"])}</td></tr></table>
 <p class="meta">{esc(mag["note"])}</p></div></div>"""
    speculative = f"""<div class="scroll" tabindex="0"><table><thead><tr><th>Item</th><th>Status</th><th>What it assumes</th><th>Breakthrough Lab</th></tr></thead>
<tbody>{spec_rows}</tbody></table></div>
<p class="note">{esc(spec["propulsion_representation"]["authority"])}</p>"""
    crown = story_fold.inner(fiji_crown_section(spec))[1]
    crown = ''.join(t for tag_name, t in story_fold.children(crown) if tag_name != 'h2')
    body = f"""<header><p class="eyebrow">Engineering · propulsion</p><h1>How the drive became four engines</h1>
{lead}
  <p><a class="go" href="../../viewer/#drive=SUSTAINED">See the engines firing in 3D</a> · <a href="../ignition/">{SIM_NAME["ignition"]}</a> ·
  <a href="../breakthrough-lab/">Breakthrough Lab</a></p></header>
{f'<section class="figs">{figs}</section>' if figs else ''}
<section id="numbers"><h2>The compact engine in three numbers</h2><ul class="keynums">
 <li><b>{env["length"]:.0f} m</b>long, one of {cl["engine_count"]} engines behind the {spec["forward_shield"]["diameter"]["value"]:.0f} m shield</li>
 <li><b>{mass["total_kg"] / 1e3:,.0f} t</b>estimated mass of one engine, from the drawn parts</li>
 <li><b>{mag["thrust_per_engine_MN"]:.2f} MN</b>thrust of one engine if the drive worked as designed</li></ul></section>
<section id="studies"><h2>One question at a time</h2>
<p>Each study asked one question of this engine. Most answers were no, and those answers are why the drive changed.</p>
<div class="cards">{cards}</div></section>
<section id="records"><h2>Source and basis</h2>
{story_fold.fold("From the research demonstrator to the cluster", lineage, "lineage", basis=True)}
{story_fold.fold("The engine's numbers, with their formulas", numbers, basis=True)}
{story_fold.fold("What the engine assumes that nobody can build yet", speculative, basis=True)}
{story_fold.fold("The Distributed Fiji Crown that followed", crown, "fiji-crown", basis=True)}</section>"""
    (out_dir / 'index.html').write_text(page('Vertex engine history · Wayfarer engineering',
                                             'How the Vertex research demonstrator became the compact engine and the four-engine cluster, one study at a time.',
                                             body, 2, revision, built))
    return ['engineering/vertex/index.html'] + pages


VERTEX_PARTS = {       # section id: (folder, title, the answer in one sentence)
    'structure': ('structure', 'Can its frame carry the load?', 'On paper yes, once the cage and the cluster frame grow heavier than first drawn.'),
    'magnet': ('magnets', 'Can its magnets hold the burn?', 'Not yet: no set of currents inside the drawn engine passes every requirement.'),
    'plasma': ('plasma', 'Does the plasma push the ship?', 'Not shown: too much of each pulse strikes the shield, and a clean exit from the nozzle is unproven.'),
    'radiation': ('heat', 'Can it get rid of the heat?', 'No: the engine absorbs hundreds of times more radiation than its radiators can reject.'),
    'fiji': ('fiji-lattice', 'Would the Fiji lattice help?', 'It helps, but the best case still needs many times the radiator the ship has.'),
    'fiji-a': ('fiji-materials', 'How strong could the lattice be?', 'Its shape matters more than its strength, and nothing in sight of the burn survives.'),
    'source': ('source', 'Can the burn be cleaner?', 'Somewhat: the best fuel choices bring the X-rays down to about a tenth of the energy, still far too much.'),
    'dynamic': ('moving-parts', 'Would moving parts help?', 'Only locally: they protect single parts, the heat balance hardly changes.'),
    'adaptive': ('adaptive', 'An engine that unfolds before ignition', 'Rings that slide into place and align themselves are worth building in; folding coils are not.'),
}


def engine_page(engine, out_dir, revision, built):
    title, answer = story_engine.TITLES['parts'], 'Ten groups of parts work together. Pick a label, or turn the engine in 3D.'
    body = f"""<header><p class="eyebrow">Engineering · {esc(SIM_NAME["fiji-drive"])}</p><h1>{esc(title)}</h1>
<p class="lead">{esc(answer)}</p></header>
{story_engine.anatomy_page(engine)}
<p><a class="go" href="../../fiji-drive/">See the {esc(SIM_NAME["fiji-drive"])} fire</a> · <a href="../">How the drive became four engines</a></p>"""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'index.html').write_text(page(f'{title} · Wayfarer engineering', answer, body, 3, revision, built, story_engine.HEAD))
    return 'engineering/vertex/anatomy/index.html'


def vertex_part_page(key, section, out_dir, revision, built):
    """One study of the Vertex engine as its own page: the question, the answer, the figures, and its tables in closed folds."""
    folder, title, answer = VERTEX_PARTS[key]
    own = set(story_fold.anchors(section))
    section = re.sub(r'\b(href|src)="\.\./', r'\1="../../', section)
    section = re.sub(r'href="#([^"]+)"', lambda m: m.group(0) if m.group(1) in own else f'href="../#{m.group(1)}"', section)
    opening, content = story_fold.inner(section)
    nodes = [(t, x) for t, x in story_fold.children(content) if t != 'h2']
    summary = next((i for i, (t, _) in enumerate(nodes) if t == 'p'), None)
    basis = [nodes.pop(summary)[1]] if summary is not None else []
    study = story_fold.subheads(f'{opening}{"".join(x for _, x in nodes)}</section>', basis=True)
    body = f"""<header><p class="eyebrow"><a href="../">Vertex engine history</a> · one study</p><h1>{esc(title)}</h1>
<p class="lead">{esc(answer)}</p></header>
{study}
<section>{story_fold.fold("The study's own summary", "".join(basis), basis=True)}
<p><a class="go" href="../">Back to all engine studies</a></p></section>"""
    target = out_dir / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / 'index.html').write_text(page(f'{title} · Wayfarer engineering', answer, body, 3, revision, built))
    return f'engineering/vertex/{folder}/index.html'


def structure_section(spec, vs):
    """Section 5 of engineering/vertex/: Engine 1.2 structural validation, every number from vertex_structure.report."""
    R = vs.report(spec); sz = R['sizing']; cases = spec['vertex_engine']['structure']['current_cases']; old = vs.ENGINE_1_1
    f = lambda v, d=1: '—' if v is None else f'{v:,.{d}f}'
    lc_rows = ''.join(f'<tr><td><code>{x["id"]}</code> {esc(x["title"])}</td><td>{tag(x["evidence"])}</td>'
                      f'<td>{"; ".join(f"{esc(a)} {v:,.4g} {esc(u)}" for a, v, u in x["size"])}</td><td>{esc(x["note"])}</td></tr>' for x in R['load_cases'])
    coil_rows = ''.join(f'<tr><td>{c["name"]}</td><td class="num">{c["current_At"] / 1e6:,.2f}</td><td class="num">{c["Fz_N"] / 1e6:,.1f}</td>'
                        f'<td class="num">{c["hoop_N"] / 1e6:,.1f}</td><td class="num">{c["case_stress_Pa"] / 1e6:,.0f}</td>'
                        f'<td class="num">{k["case_stress_Pa"] / 1e6:,.0f}</td></tr>'
                        for c, k in zip(vs.coil_forces(spec, 'NOMINAL'), vs.coil_forces(spec, 'CONSERVATIVE')))
    g = spec['vertex_engine']['geometry']
    mem_rows = ''.join(f'<tr><td>{esc(vs.GROUP_TITLES[k])}</td><td class="num">{old[key]:.2f} → {g[key]:.2f}</td>'
                       + ''.join(f'<td class="num">{sz["engine"][c][k]["u"]:.2f}</td>' for c in cases)
                       + f'<td>{esc(max(sz["engine"]["NOMINAL"][k]["rows"], key=lambda r: r["u"]).get("governs", ""))}</td><td>{tag(vs.GROUP_STATUS[k])}</td></tr>'
                       for k, key in vs.ENGINE_KEYS.items())
    mem_rows += (f'<tr><td>Coil windings (case)</td><td class="num">—</td>' + ''.join(f'<td class="num">{sz["engine"][c]["winding"]["u"]:.2f}</td>' for c in cases)
                 + f'<td>hoop stress</td><td>{tag("CONDITIONALLY_SIZED")}</td></tr>')
    cl = sz['cluster']; groups = ('spoke', 'chord', 'flank_tie', 'engine_thrust_strut', 'hub_thrust_strut')
    cl_rows = ''.join(f'<tr><td>{esc(n.replace("_", " "))}</td>' + ''.join(f'<td class="num">{c["groups"][k]["u"]:.2f}</td>' for k in groups) + '</tr>'
                      for n, c in cl['cases'].items())
    ie = vs.inter_engine(spec); dip = R['dipole']; ti = sz['target']; li = sz['lithium']; el = sz['electrical']; dy = sz['dynamics']; th = sz['thermal']
    m = R['mass']
    counts = {}
    for p in R['parts']:
        counts[p['status']] = counts.get(p['status'], 0)+1
    conv = ''.join(f'<tr><td class="num">{c["grid_deg"]}°</td><td class="num">{c["elements"]}</td><td class="num">{c["ring_peak_M"] / 1e6:.3f}</td>'
                   f'<td class="num">{c["tie_N"] / 1e6:.3f}</td></tr>' for c in R['ring_convergence'])
    status_rows = ''.join(f'<tr><td>{tag(k)}</td><td>{esc(vs.STATUS_STYLE[k][0])}</td><td class="num">{counts.get(k, 0)}</td></tr>' for k in vs.STATUSES)
    return f"""<section id="structure"><h2>5 · Structure (Engine {esc(R["version"])})</h2>
<p class="lead">What the drawn engine has to carry if the drive worked, and how large its members must be to carry it. This is a screening
  calculation on PMDS material data, not a certified stress analysis, and it is not propulsion evidence: the drive stays {tag("SPECULATIVE")} and the
  research demonstrator's Gate 2 stays {tag("BLOCKED")}. <a href="../../viewer/#view=aft&amp;eng=N1&amp;ov=eng">See the sizing status in Explore Ship</a>.</p>
<h3>Load cases</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Evidence</th><th>Size</th><th>Treatment</th></tr></thead><tbody>{lc_rows}</tbody></table></div>
<p>The six coils' forces on each other are steady whenever the coils are energised and dwarf the thrust: the closure coils push the first loop aft
  with {abs(vs.coil_forces(spec, "NOMINAL")[2]["Fz_N"]) / 1e6:,.0f} MN while one engine's thrust is {sz["cluster"]["magnetics"]["thrust_N"] / 1e6:.2f} MN.
  Three current sets bound them: NOMINAL (the C-07 stopping field at the burn point and a null at the shield face), CONSERVATIVE (each loop alone
  gives that field at its own centre) and EXTREME (conservative currents with plasma flux compression).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Coil</th><th>MA-turns</th><th>Axial force MN</th><th>Hoop tension MN</th><th>Case stress MPa</th>
<th>Conservative MPa</th></tr></thead><tbody>{coil_rows}</tbody></table></div>
<p class="meta">Exact circular-loop fields (elliptic integrals). Case stress: hoop tension over the steel share of the winding pack
  ({spec["vertex_engine"]["structure"]["coil_case_fraction"]:.0%}); allowable {R["case_allowable"]["allowable"] / 1e6:,.0f} MPa (two thirds of 316LN's 4.2 K proof stress,
  {esc(R["case_allowable"]["source"])}). Negative: the closure coils are crushed inward.</p>
<h3>Engine members</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Member</th><th>Radius 1.1 → 1.2 (m)</th>{"".join(f"<th>{c}</th>" for c in cases)}<th>Governs</th><th>Status</th></tr></thead>
<tbody>{mem_rows}</tbody></table></div>
<p>Utilisation 1 is the allowable (Ti-6Al-4V yield / {spec["vertex_engine"]["structure"]["yield_safety_factor"]}, buckling with a factor
  {spec["vertex_engine"]["structure"]["buckling_safety_factor"]}). Members are sized for NOMINAL; CONSERVATIVE and EXTREME are reported, and no member of this
  envelope survives them. The loop seats now lean {", ".join(f'{l["name"]} {l.get("seat_offset_m", 0):g} m' for l in g["loops"])} forward to their hoops, so
  they carry the loop forces as struts; radial seats would have carried them in bending at up to 75 times their allowable.</p>
<h3>Cluster frame</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Load set</th>{"".join(f"<th>{k.replace('_', ' ')}</th>" for k in groups)}</tr></thead><tbody>{cl_rows}</tbody></table></div>
<p>Exact coil-set forces between the engines: each is pulled {abs(ie[0]["radial_N"]) / 1e6:.1f} MN toward the axis (NOMINAL) and turned by
  {max(abs(v) for v in ie[0]["torque_Nm"]) / 1e6:.0f} MN·m about its collar, because side-by-side neighbours of opposite polarity attract. The 1.1 cluster
  note called this repulsion and a pulse transient; it is attraction and steady. A point-dipole pair estimate gives {dip["adjacent_N"] / 1e6:.1f} MN.
  The frame is one FE model of every member, hub and engines rigid: lowest engine mount modes {", ".join(f"{k} {v:.1f} Hz" for k, v in cl["frequency_Hz"].items())},
  far below the {dy["pulse_Hz"]:,.0f} Hz pulse rate, so the mount passes about {dy["transmissibility"]:.1e} of the pulse ripple. The frame is
  {cl["magnetic_margin"]:,.0f} times stiffer than the field's pull grows as an engine moves in. One engine firing alone turns the ship with
  {sz["cluster"]["magnetics"]["thrust_N"] * spec["propulsion_cluster"]["pitch_radius_m"] / 1e6:.1f} MN·m; diagonal pairs cancel it.</p>
<h3>Other components</h3>
<ul class="plain">
 <li><b>Electrical (ME-03):</b> {el["energy_J"] / 1e9:.1f} GJ stored per engine; {el["lead_current_A"] / 1e3:.0f} kA leads (ITER class); dump voltage up to
  {max(r["dump_voltage_V"] for r in el["rows"]) / 1e3:.1f} kV for a {spec["vertex_engine"]["structure"]["quench_dump_time_s"]:.0f} s dump; lead pairs clamped against
  {el["rows"][0]["pair_force_N_m"] / 1e3:.1f} kN/m. {tag("CONDITIONALLY_SIZED")}</li>
 <li><b>Lithium (ME-04):</b> at {li["temperature_K"]:.0f} K no catalogue alloy is rated (Nb-1Zr stops near 1,400 K; TZM and Mo-Re are OPEN); one drawn line carries
  {li["capacity_W"] / 1e6:,.0f} MW, {100 * li["capacity_fraction"]:.4f} % of an engine's fusion power. {tag("BLOCKED")}</li>
 <li><b>Target injection (ME-05):</b> {ti["speed_m_s"] / 1e3:.1f} km/s over {ti["flight_m"]:.1f} m in {ti["time_of_flight_s"] * 1e3:.2f} ms; holding a
  {spec["vertex_engine"]["structure"]["target_miss_tolerance_m"] * 1e3:.0f} mm miss needs {ti["pointing_rad"] * 1e6:.0f} µrad pointing. The bore shutter as a tungsten chopper
  would see {ti["shutter_rim_stress_W_Pa"] / 1e9:.1f} GPa at its rim. {tag("BLOCKED")}</li>
 <li><b>Thermal (LC-05):</b> the L4 cold mass shrinks {th["coil_contraction_m"]["L4"] * 1e3:.0f} mm in radius on cooldown; LiH grows
  {th["shield_vs_titanium_per_100K_m"] * 1e3:.0f} mm more than titanium per 100 K at the shield rim; hot headers grow by tens of millimetres. All need sliding seats.</li>
 <li><b>Fatigue (LC-04):</b> {dy["cycles_per_hour"]:,.0f} pulses per firing hour, beyond measured S-N data for every catalogue alloy; the windings take the pulse
  field change directly. OPEN.</li>
</ul>
<div class="grid2"><div class="panel"><h3>Mass</h3><table>
 <tr><td>One engine</td><td class="num">{m["engine_1_1_kg"] / 1e3:,.0f} t → {m["engine_1_2_kg"] / 1e3:,.0f} t</td></tr>
 <tr><td>Cluster frame</td><td class="num">{m["frame_1_1_kg"] / 1e3:,.0f} t → {m["frame_1_2_kg"] / 1e3:,.0f} t</td></tr>
 <tr><td>Four engines and frame</td><td class="num">+{(4 * (m["engine_1_2_kg"] - m["engine_1_1_kg"]) + m["frame_1_2_kg"] - m["frame_1_1_kg"]) / 1e3:,.0f} t</td></tr></table>
 <p class="meta">{tag("ENGINEERING_PROTOTYPE")} estimates from the drawn volumes. The ship's mass budget and mission numbers do not read them and are unchanged.</p></div>
<div class="panel"><h3>Status of the 264 parts</h3><table>{status_rows}</table></div></div>
<h3>Method</h3>
<p class="meta">Members are thin-walled Ti-6Al-4V tubes with the mass model's solid fraction. The reaction ring and the cluster frame are frame FE models
  (3D beams, rigid hubs, skyline Cholesky), checked against a cantilever and the closed-form ring under equal radial loads; the ring model converges:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Grid</th><th>Elements</th><th>Peak ring moment MN·m</th><th>Tie-rod force MN</th></tr></thead><tbody>{conv}</tbody></table></div>
</section>"""


def field_svg(R, cid, title):
    """Inline figure: one configuration's computed vacuum field lines in the engine's (x, r) half-plane, mirrored, with the coil cryostats,
    the shadow shield and the burn point (engine frame, aft to the left). Drawn from the evidence file's overlay lines."""
    import vertex_engine as ve
    row = next(r for r in R['candidates'] if r['id'] == cid); ov = R['overlay'].get(cid)
    if not ov:
        return ''
    x0, x1, h = -46.0, -9.0, 15.0; W, H = 560, 2*h*560/(x1-x0)
    X = lambda x: (x-x0)/(x1-x0)*W; Y = lambda r: H/2-r*(H/2)/h
    paths = []
    for line in ov['lines']:
        pts = list(zip(line[0::2], line[1::2]))
        for sg in (1, -1):
            paths.append('M' + ' L'.join(f'{X(x):.1f},{Y(sg*r):.1f}' for x, r in pts))
    coils = ''.join(f'<circle class="coil" cx="{X(c["x"]):.1f}" cy="{Y(sg*c["r"]):.1f}" r="{c["cryostat"]*(W/(x1-x0)):.1f}"/>'
                    for c in row['coils'] for sg in (1, -1))
    st = R['stations']
    shield = (f'<polygon class="shield" points="{X(st["shield_fwd"]):.1f},{Y(4.4):.1f} {X(st["shield_aft"]):.1f},{Y(5.4):.1f} '
              f'{X(st["shield_aft"]):.1f},{Y(-5.4):.1f} {X(st["shield_fwd"]):.1f},{Y(-4.4):.1f}"/>')
    burn = f'<circle class="burn" cx="{X(st["burn"]):.1f}" cy="{Y(0):.1f}" r="4"/>'
    return (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H:.0f}" role="img" aria-label="{esc(title)}">'
            f'<rect class="bg" width="{W}" height="{H:.0f}"/><line class="axis" x1="0" y1="{Y(0):.1f}" x2="{W}" y2="{Y(0):.1f}"/>'
            f'<path class="fl" d="{" ".join(paths)}"/>{shield}{coils}{burn}'
            f'<text class="ax" x="6" y="14">aft (exit)</text><text class="ax" x="{W-70}" y="14">shield</text></svg>'
            f'<figcaption>{esc(title)}. Burn point (dot), coil cryostats (circles), shield (grey). Computed vacuum field lines, '
            f'B at the burn point {ov["B_burn_T"]:+.2f} T. A diagram, not light or plasma.</figcaption></figure>')


def magnet_section(spec):
    """Section 6 of engineering/vertex/: Engine 1.3 magnetic design closure, read from references/evidence/vertex_magnet.json (written by
    `python3 src/wayfarer/vertex_magnet.py --evidence`; tests/test_vertex_magnet.py fails when it is stale against the inputs)."""
    import json
    p = ROOT / 'references/evidence/vertex_magnet.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); mc = spec['vertex_engine']['magnet']
    f = lambda v, d=2: '—' if v is None else f'{v:,.{d}f}'
    rows = R['candidates']; ok = lambda r: all(c['passed'] for c in r['checks'].values())
    def topo(e):
        return 'cusp (null at the shield)' if abs(e['B_shield_T']) < 0.05 else ('forward mirror' if e['B_shield_T']*e['B_burn_T'] > 0 else 'reversed')
    head = ('<tr><th>Candidate</th><th>Status</th><th>Topology</th><th>Capture margin</th><th>Peak coil force MN</th><th>Stored GJ</th>'
            '<th>Conductor T</th><th>Case u</th><th>Members u (design / upper)</th><th>Inter-engine MN</th><th>Particles to shield</th>'
            '<th>Exhaust axial share</th><th>Hard requirements</th></tr>')
    body = ''
    for r in rows:
        e, s_ = r['eval'], r.get('structure', {}); pa = e.get('particles', {}); d = pa.get('D_debris', {})
        fails = [k for k, c in r['checks'].items() if not c['passed']]
        body += (f'<tr><td><code>{esc(r["id"])}</code> {esc(r["name"])}</td><td>{tag(r["status"])}</td><td>{esc(topo(e))}</td>'
                 f'<td class="num">{f(e["capture"]["worst"])}</td><td class="num">{e["peak_force_N"]/1e6:,.0f}</td><td class="num">{e["energy_J"]/1e9:,.1f}</td>'
                 f'<td class="num">{e["peak_conductor_T"]:.1f}</td><td class="num">{e["peak_case_u"]:.2f}</td>'
                 f'<td class="num">{f(s_.get("peak_u_design"))} / {f(s_.get("peak_u_upper"))}</td><td class="num">{f(s_.get("inter_engine_N", 0)/1e6, 1)}</td>'
                 f'<td class="num">{f(100*d.get("hits", {}).get("SHIELD", 0), 0)} %</td><td class="num">{f(d.get("axial_fraction"))}</td>'
                 f'<td>{"all pass" if not fails else "fails: " + esc("; ".join(fails))}</td></tr>')
    par = ''.join(f'<tr><td class="num">{p_["margin_required"]:.2f}</td><td class="num">{f(p_["margin"])}</td><td class="num">{p_["peak_force_MN"]:,.0f}</td>'
                  f'<td class="num">{p_["energy_GJ"]:.1f}</td><td class="num">{p_["case_u"]:.2f}</td><td class="num">{p_["conductor_T"]:.1f}</td></tr>'
                  for p_ in (R.get('pareto') or []))
    sp = ''.join(f'<tr><td>{esc(x["name"])}</td><td class="num">{x["speed_m_s"]/1e3:,.0f}</td><td class="num">{x["larmor_at_burn_m"]:.2f}</td></tr>' for x in R['species'])
    pz = R['plasma']; nom = rows[0]; best = max(rows[3:], key=lambda r: (ok(r), r['eval']['capture']['worst'] or 0))
    dt = nom['detachment']; fc = nom['flux_compression']; me = best['magnet']
    deg = ''.join(f'<tr><td>{esc(x["off"])} off</td><td class="num">{f(x["margin"])}</td><td class="num">{x["peak_force_N"]/1e6:,.0f}</td>'
                  f'<td class="num">{x["max_change_N"]/1e6:,.0f}</td></tr>' for x in best['degraded'])
    sens = min(min(x['up'] or 0, x['down'] or 0) for x in best['sensitivity'])
    figs = field_svg(R, nom['id'], f'{nom["id"]}: the 1.2 NOMINAL currents') + field_svg(R, best['id'], f'{best["id"]}: {best["name"]}')
    verdict = mc['verdict']
    return f"""<section id="magnet"><h2>6 · Magnetic design (Engine {esc(R["version"])})</h2>
<p class="lead">What the six coils have to do, whether any current set or coil geometry inside the drawn engine does it, and what that costs.
  Verdict: {tag(verdict)}. Active configuration <code>{esc(R["selected"])}</code>: no candidate is made the engine unless it passes every hard
  requirement, and the propulsion stays {tag("SPECULATIVE")} with the research Gate 2 {tag("BLOCKED")}. See also
  <a href="#anatomy">Anatomy</a>, <a href="#structure">Structure</a>, <a href="../weakest-links/">Weakest Links</a> and
  <a href="../breakthrough-lab/">Breakthrough Lab</a>; <a href="../../viewer/#view=aft&amp;eng=N1&amp;fl={esc(best["id"])}">field lines in Explore Ship</a>.</p>
<h3>Evidence levels</h3>
<ul class="plain">
 <li>{tag("VACUUM_FIELD_SOLVED")} Exact loop fields, finite windings near conductors, forces checked against the energy gradient; validated against the
  axis formula, superposition, symmetry and zero divergence.</li>
 <li>{tag("REDUCED_PLASMA_MODEL")} Energy-balance stopping of the expanding pulse in every direction, and a flux-conserving coil response to the
  diamagnetic pulse. Isotropic pulse energy; no favourable distribution assumed.</li>
 <li>{tag("PARTICLE_TRAJECTORY_SCREENED")} Test particles in the prescribed vacuum field (Boris pusher, energy conserved to 1e-9). They show where
  late, low-density plasma goes along the field; they have no self-consistent response.</li>
 <li>{tag("PLASMA_COUPLING_OPEN")} {tag("DETACHMENT_OPEN")} {tag("PROPULSION_FEASIBILITY_BLOCKED")} What none of these can establish: the high-beta
  bubble's own dynamics, instabilities, detachment and therefore any nozzle efficiency or thrust.</li></ul>
<h3>Audit of the 1.2 cases</h3>
<ul class="plain">
 <li><b>NOMINAL</b> sets two conditions (C-07 at the burn point, zero on the shield face) and so makes a cusp: the field is zero where plasma heads
  for the shield and the bore. Under the energy-balance screen it cannot stop forward plasma before the shield or C1 (margin {f(nom["eval"]["capture"]["worst"])}).
  It is structurally convenient, not magnetically closed.</li>
 <li><b>CONSERVATIVE</b> doubles the currents with the same null; it is a load bound, not a better field (margin {f(rows[1]["eval"]["capture"]["worst"])},
  winding case at {rows[1]["eval"]["peak_case_u"]:.1f}× allowable).</li>
 <li><b>EXTREME</b> multiplied forces by a fixed flux-compression factor. 1.3 replaces that with a model: the pulse as a diamagnetic bubble of
  {fc["radius_m"]:.1f} m at the burn point. For NOMINAL that bubble reaches within {fc["nearest_cryostat_m"]:.1f} m of a cryostat, so the coils sit inside the
  compressed field and the point-dipole response is {"valid" if fc["valid"] else "not valid"}: only a coupled plasma model can give their pulse load.
  For the mirror candidates the flux-conserving bound is {100*best["magnet"]["pulse"]["max_current_swing"]:.0f} % of a coil's current per pulse, which the cryostat walls screen.</li>
 <li>Labels kept, history kept: the three cases stay reproducible as <code>M0</code>.</li></ul>
<h3>Requirements</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Id</th><th>Function</th><th>Screen</th></tr></thead><tbody>
<tr><td>MF-01</td><td>Capture the pulse</td><td>Stopping distance in every direction against the hardware, margin ≥ {mc["capture_margin"]}; pulse {pz["energy_J"]["design"]/1e9:.2f} GJ
  charged ({100*pz["charged_share"]:.0f} % of {pz["yield_J"]/1e9:.2f} GJ), about {pz["mass_kg"]*1e6:.1f} mg at {pz["exhaust_m_s"]/1e3:,.0f} km/s.</td></tr>
<tr><td>MF-02</td><td>Protect shield face, coils, cage</td><td>Strict: shield, cryostats and cage; relaxed: the burn face as armour. Fields do not deflect X-rays or
  neutrons: the shield and VTX-S3 still carry those.</td></tr>
<tr><td>MF-03</td><td>Redirect aft</td><td>Test particles: share that leaves aft, share that reaches hardware.</td></tr>
<tr><td>MF-04</td><td>Collimate</td><td>Axial momentum share and 90th-percentile divergence of the aft particles; no efficiency claimed.</td></tr>
<tr><td>MF-05</td><td>Detach</td><td>Ion demagnetisation and Alfvén Mach number at the exit: {tag(dt["verdict"])}.</td></tr>
<tr><td>MF-06</td><td>Stable and tolerant</td><td>Nulls, ±5 % current sensitivity, each coil off in turn.</td></tr>
<tr><td>MF-07</td><td>Within the hardware</td><td>Winding case ≤ allowable, ≤ {mc["conductor_field_limit_T"]:.0f} T at the conductor and ≤ {mc["winding_current_density_A_m2"]/1e6:.0f} A/mm² (SPARC TFMC demonstrated
  envelope, {tag(mc["conductor_status"])}; REBCO critical current stays OPEN), four engines' coupled field.</td></tr>
</tbody></table></div>
<h3>Candidates</h3>
<div class="scroll" tabindex="0"><table><thead>{head}</thead><tbody>{body}</tbody></table></div>
<p class="meta">Capture margin: obstacle distance over stopping distance in the worst protected direction. Members: the 1.2 engine members at their 1.2
  sizes under the candidate's design currents (charged energy) and upper currents (the whole yield as plasma). Particles: deuterons, {R["candidates"][0]["eval"]["particles"]["D_debris"]["n"]} directions;
  the four species give the same shares within a few per cent because every one of them is magnetised (Larmor radius ≪ field scale), so pitch angle alone decides.</p>
<div class="grid2">{figs}</div>
<h3>Margin against cost</h3>
<p>The currents-only optimum on the 1.2 coils for each required margin (Nelder–Mead, deterministic starts, every constraint as a penalty):</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Required</th><th>Reached</th><th>Peak force MN</th><th>Stored GJ</th><th>Case u</th><th>Conductor T</th></tr></thead><tbody>{par}</tbody></table></div>
<h3>Plasma</h3>
<div class="grid2"><div class="panel"><table><thead><tr><th>Species</th><th>Speed km/s</th><th>Larmor radius at C-07 m</th></tr></thead><tbody>{sp}</tbody></table></div>
<div class="panel"><p>At the exit plane of NOMINAL the field is {dt["B_exit_T"]:.2f} T; the pulse spread over the nozzle has β ≈ {dt["beta_exit"]:,.1f} and
  Alfvén Mach number {dt["alfven_mach"]:,.1f}. Electrons stay magnetised (Larmor radius {dt["electron_larmor_exit_m"]*1e3:.2f} mm), so whether the
  plasma leaves the field lines is {tag("DETACHMENT_OPEN")}: no nozzle efficiency or thrust follows from these fields.</p></div></div>
<h3>Magnet engineering ({esc(best["id"])})</h3>
<ul class="plain">
 <li>{me["energy_J"]/1e9:.1f} GJ stored per engine; at {me["lead_current_A"]/1e3:.0f} kA leads the coils need {", ".join(f'{x["name"]} {x["turns"]:.0f}' for x in me["rows"])} turns;
  dump voltage up to {max(x["dump_voltage_V"] for x in me["rows"])/1e3:.1f} kV; charging at {me["ramp_supply_V"]:.0f} V takes up to {max(x["ramp_s"] for x in me["rows"])/60:.0f} min.
  The magnets are steady; only the ramps, a dump and the pulse ripple change them.</li>
 <li>Pulse train at {me["pulse"]["rate_Hz"]:,.0f} Hz: the cryostat wall's skin depth is {me["pulse"]["skin_depth_m"]*1e3:.1f} mm against a {me["pulse"]["wall_m"]*1e3:.0f} mm wall, so the windings
  see little of it; the walls take it as eddy heat instead. Every 0.1 % of the {me["pulse"]["charged_power_W"]/1e12:.1f} TW charged power that couples into them is
  {me["pulse"]["heat_per_permille_W"]/1e9:.1f} GW per engine, far beyond any cryoplant: a weakest link, not a solved interface.</li>
 <li>Degraded modes and sensitivity: worst margin with one coil 5 % off {f(sens)}; one coil off:</li></ul>
<div class="scroll" tabindex="0"><table><thead><tr><th>Mode</th><th>Capture margin</th><th>Peak force MN</th><th>Largest force change MN</th></tr></thead><tbody>{deg}</tbody></table></div>
<p class="meta">Evidence file <code>references/evidence/vertex_magnet.json</code> (input hash <code>{esc(R["input_hash"])}</code>), written by
  <code>python3 src/wayfarer/vertex_magnet.py --evidence</code>; the stored candidates are re-optimised by <code>--optimise</code>.</p>
</section>"""


def cavity_svg(M, P, cid, title):
    """Inline figure: the coupled cavity at the end of its first pass (engine (x, r) half-plane, mirrored, aft to the left): the sheet
    through the surface markers, each marker coloured by its outcome, with the coil cryostats, shield and burn point. From the evidence."""
    cv = P['coupled'].get(cid); row = next((r for r in M['candidates'] if r['id'] == cid), None)
    if not cv or not cv.get('markers') or not row:
        return ''
    x0, x1, h = -46.0, -9.0, 15.0; W, H = 560, 2*h*560/(x1-x0)
    X = lambda x: (x-x0)/(x1-x0)*W; Y = lambda r: H/2-r*(H/2)/h
    mk = cv['markers']; cls = {'STOPPED': 'c-st', 'AFT': 'c-af', 'OUT': 'c-af'}
    line = lambda sg: 'M' + ' L'.join(f'{X(min(max(q["x"], x0), x1)):.1f},{Y(sg*min(q["rho"], h)):.1f}' for q in mk)
    dots = ''.join(f'<circle class="{cls.get(q["outcome"], "c-hw")}" cx="{X(min(max(q["x"], x0), x1)):.1f}" cy="{Y(sg*min(q["rho"], h)):.1f}" r="2.6"/>'
                   for q in mk for sg in (1, -1))
    coils = ''.join(f'<circle class="coil" cx="{X(c["x"]):.1f}" cy="{Y(sg*c["r"]):.1f}" r="{c["cryostat"]*(W/(x1-x0)):.1f}"/>'
                    for c in row['coils'] for sg in (1, -1))
    st = M['stations']
    shield = (f'<polygon class="shield" points="{X(st["shield_fwd"]):.1f},{Y(4.4):.1f} {X(st["shield_aft"]):.1f},{Y(5.4):.1f} '
              f'{X(st["shield_aft"]):.1f},{Y(-5.4):.1f} {X(st["shield_fwd"]):.1f},{Y(-4.4):.1f}"/>')
    burn = f'<circle class="burn" cx="{X(st["burn"] + cv["burn_shift_m"]):.1f}" cy="{Y(0):.1f}" r="4"/>'
    return (f'<figure><svg class="figure-svg field cavity" viewBox="0 0 {W} {H:.0f}" role="img" aria-label="{esc(title)}">'
            f'<rect class="bg" width="{W}" height="{H:.0f}"/><line class="axis" x1="0" y1="{Y(0):.1f}" x2="{W}" y2="{Y(0):.1f}"/>'
            f'<path class="sheet" d="{line(1)} {line(-1)}"/>{shield}{coils}{burn}{dots}'
            f'<text class="ax" x="6" y="14">aft (exit)</text><text class="ax" x="{W-70}" y="14">shield</text></svg>'
            f'<figcaption>{esc(title)}. The cavity sheet at the end of its first pass: blue markers stagnated in the field, green left aft, '
            f'red reached hardware. Coil cryostats (circles), shield (grey), burn point (dot). A model diagram, not light or plasma.</figcaption></figure>')


def plasma_section(spec):
    """Section 7 of engineering/vertex/: Engine 1.4 coupled plasma and the architecture decision, read from
    references/evidence/vertex_plasma.json (written by `python3 src/wayfarer/vertex_plasma.py --evidence`; tests/test_vertex_plasma.py
    fails when it is stale against the inputs)."""
    import json
    p = ROOT / 'references/evidence/vertex_plasma.json'; pm = ROOT / 'references/evidence/vertex_magnet.json'
    if not p.exists() or not pm.exists():
        return ''
    P = json.loads(p.read_text()); M = json.loads(pm.read_text()); pc = spec['vertex_engine']['plasma']
    f = lambda v, d=2: '—' if v is None else f'{v:,.{d}f}'
    pct = lambda v, d=1: '—' if v is None else f'{100*v:,.{d}f} %'
    ids = list(P['coupled'])
    base = ''.join(f'<tr><td><code>{esc(k)}</code></td><td class="num">{f(b["capture_margin"])}</td><td class="num">{pct(b["shield_particles"])}</td>'
                   f'<td class="num">{b["peak_force_N"]/1e6:,.0f}</td><td class="num">{b["stored_energy_J"]/1e9:.1f}</td><td class="num">{f(b["axial_fraction"])}</td>'
                   f'<td class="num">{f(b["divergence_p90_deg"], 0)}°</td></tr>' for k, b in P['baseline_1_3'].items())
    aud = ''
    for k in ids:
        a = P['audit']['candidates'][k]; w = a['weights']; mid = str(pc['fast_product_share'][1])
        conv = ', '.join(f'{x["n"]}: {pct(x["shield"])}' for x in a['convergence']['D_debris'])
        aud += (f'<tr><td><code>{esc(k)}</code></td><td>{esc(conv)}</td><td class="num">{pct(a["count_weighted"])} ± {pct(a["uncertainty"])}</td>'
                f'<td class="num">{pct(w[mid]["energy"])}</td><td class="num">{pct(w[mid]["momentum"])}</td><td class="num">{pct(a["mirror"]["forward_loss"])}</td>'
                f'<td class="num">{f(a["mirror"]["mirror_ratio"])}</td><td class="num">{pct(a["best"]["D_debris"]["shield_returned"], 0)}</td></tr>')
    reg = P['regime']['M2']
    models = ''.join(f'<tr><td><code>{esc(m["id"])}</code></td><td>{"fits" if m["fits"] else "does not fit"}{" · selected" if m["id"] == reg["selected"] else ""}</td>'
                     f'<td>{esc(m["why"])}</td></tr>' for m in reg['models'])
    hc = P['hybrid_cost']
    coup = ''
    for k in ids:
        cv = P['coupled'][k]; fp = cv['first_pass']
        hard = sum(v for q, v in fp.items() if q not in ('AFT', 'OUT', 'STOPPED'))
        for q, l in cv['ledger'].items():
            coup += (f'<tr><td><code>{esc(k)}</code></td><td>{esc(q)}</td><td class="num">{pct(l["shield"])}</td><td class="num">{pct(l["hardware"])}</td>'
                     f'<td class="num">{pct(l["aft"])}</td><td class="num">{l["impulse_Ns"]:,.0f}</td></tr>')
    led = ''.join(f'<tr><td><code>{esc(k)}</code></td><td class="num">{pct(sum(v for q, v in P["coupled"][k]["first_pass"].items() if q not in ("AFT", "OUT", "STOPPED")))}</td>'
                  f'<td class="num">{pct(P["coupled"][k]["first_pass"].get("STOPPED", 0))}</td><td class="num">{P["coupled"][k]["energy_error"]:+.2%}</td>'
                  f'<td class="num">{P["coupled"][k]["momentum_error"]:.1%}</td><td class="num">{max(P["coupled"][k]["dI_rel"], key=abs):+.0%}</td>'
                  f'<td class="num">{max(P["coupled"][k]["F_peak_N"])/1e6:,.0f}</td><td class="num">{P["coupled"][k]["conductor_peak_T"]:.1f}</td>'
                  f'<td>{esc(P["coupled"][k]["coil_contact"]["coil"]) + " cryostat touched" if P["coupled"][k]["coil_contact"] else "none"}</td></tr>' for k in ids)
    cvr = ''.join(f'<tr><td><code>{esc(k)}</code></td>' + ''.join(f'<td class="num">{x["n"]}/{x["ds_m"]:.2f}: {pct(x["shield_first"])} ({pct(x["hardware_first"])})</td>' for x in P['convergence'][k]['rows'])
                  + '</tr>' for k in ids)
    d2 = P['detachment']['M2']
    ext = ''.join(f'<tr><td class="num">{x["downstream_m"]:.0f}</td><td class="num">{pct(x["aft_first_pass"])}</td><td class="num">{pct(x["stopped"])}</td></tr>' for x in d2['domain_extension'])
    plume = ''.join(f'<tr><td class="num">{x["downstream_m"]:.0f}</td><td class="num">{x["B_axis_T"]:.3f}</td><td class="num">{x["field_energy_J"]/1e9:.2f}</td>'
                    f'<td class="num">{f(x["interaction"]["isotropic"])} – {f(x["interaction"]["aft"])}</td></tr>' for x in d2['plume'])
    th = P['thermal']['M2']; e = th['eddy']; tr = P['treg']; alt = P['alternatives']
    dep = ''.join(f'<tr><td>{esc(q)}</td><td class="num">{pct(th["ledger"][q]["shield"])}</td><td class="num">{th["shield_heat_flux_W_m2"][q]/1e6:,.0f}</td></tr>' for q in th['ledger'])
    gates = ''.join(f'<tr><td><code>{esc(g["id"])}</code></td><td>{esc(g["name"])}</td><td>{tag(g["status"])}</td><td>{esc(g["value"])}</td><td class="meta">{esc(g["note"])}</td></tr>'
                    for g in P['gates'])
    a3 = ''.join(f'<tr><td>{esc(r["name"])}</td><td class="num">{r["exhaust_m_s"]/1e3:,.0f}</td><td>{esc(r["maturity"])}</td><td>{esc(r["nozzle"])}</td><td>{esc(r["mission"])}</td></tr>'
                 for r in alt['A3']['rows'])
    a2 = ''.join(f'<tr><td>{esc(k)}</td><td class="num">{v["burn_shift_m"]:+.0f}</td><td class="num">{v["energy_J"]/1e9:.2f}</td>'
                 f'<td class="num">{pct(min(v["shield"].values()))} – {pct(max(v["shield"].values()))}</td></tr>' for k, v in alt['A2']['runs'].items())
    plate = ''.join(f'<tr><td class="num">{x["mass_ratio"]:.0f}×</td><td class="num">{x["exhaust_m_s"]/1e3:,.0f}</td><td class="num">{x["mass_ratio_mission"]:,.1f}</td></tr>'
                    for x in alt['A2']['plate'])
    figs = cavity_svg(M, P, 'M0-NOMINAL', 'M0: the 1.2 cusp') + cavity_svg(M, P, 'M2', 'M2: the 1.3 mirror')
    m2 = P['coupled']['M2']; lim = spec['vertex_engine']['magnet']['particle_hit_limit']
    lo = min(x['shield'] for x in m2['ledger'].values()); hi = max(x['shield'] for x in m2['ledger'].values())
    return f"""<section id="plasma"><h2>7 · Plasma coupling and propulsion feasibility (Engine {esc(P["version"])})</h2>
<p class="lead">Does the plasma's own response rescue the magnetic nozzle, and if not, what is the smallest defensible change? Outcome
  {tag(P["decision"]["outcome"])}: no feasible architecture demonstrated. Verdict {tag(P["decision"]["verdict"])}, {tag(P["decision"]["thrust"])},
  {tag(P["decision"]["detachment"])}. Active configuration <code>{esc(P["decision"]["selected"])}</code>, unchanged. See also
  <a href="#anatomy">Anatomy</a>, <a href="#structure">Structure</a>, <a href="#magnet">Magnetic design</a>, <a href="../weakest-links/">Weakest Links</a>
  and <a href="../breakthrough-lab/">Breakthrough Lab</a>.</p>
<h3>Why the 1.3 designs failed, and what the particle model really measured</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>1.3 reference</th><th>Capture margin</th><th>Particles to shield</th><th>Peak force MN</th><th>Stored GJ</th>
<th>Axial share</th><th>Divergence p90</th></tr></thead><tbody>{base}</tbody></table></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Audit</th><th>Shield share by directions (deuterons)</th><th>Count-weighted ± uncertainty</th>
<th>Energy-weighted</th><th>Momentum-weighted</th><th>Mirror loss cone</th><th>Mirror ratio</th><th>Shield hits that first went aft</th></tr></thead><tbody>{aud}</tbody></table></div>
<p>The 1.3 number is converged and robust to timestep, target position and speed, and it is the same for all four species because it is the
  adiabatic mirror loss cone: an isotropic source between {f(P["audit"]["candidates"]["M2"]["mirror"]["mirror_ratio"])}× mirrors loses
  {pct(P["audit"]["candidates"]["M2"]["mirror"]["forward_loss"])} forward whatever its rigidity. Weighting by energy or momentum does not change it.
  It describes a plasma too thin to push the field. The real pulse is not that.</p>
<h3>Which plasma model applies</h3>
<p>At the burn point the pulse has β ≈ {reg["beta_burn"]:,.0f}: it pushes the field out of its way. It is collisionless (mean free path
  {reg["mfp_m"]:.1e} m), its ion skin depth is {reg["ion_skin_m"]:.2f} m and its debris Larmor radius {reg["larmor_m"]["D_debris"]:.2f} m against a cavity of about
  {reg["radius_m"]:.1f} m. Electrons are strongly magnetised (r<sub>Le</sub> {reg["electron_larmor_m"]*1e3:.2f} mm).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Model</th><th>Fit</th><th>Why</th></tr></thead><tbody>{models}</tbody></table></div>
<p class="meta">A hybrid-PIC run that resolves the skin depth would need about {hc["2D"]["core_hours"]:,.0f} core-hours in 2D and
  {hc["3D"]["core_hours"]:,.0f} core-hours ({hc["3D"]["memory_GB"]:,.0f} GB) in 3D ({esc(hc["assumptions"])}). Not executed: it needs separate approval.</p>
<h3>The coupled cavity (D21-B)</h3>
<p>{tag("COUPLED_CAVITY_MODEL")} The pulse as a perfectly diamagnetic sharp boundary: no field inside, the sheet current and all six
  flux-conserving coils solved together every step, Lagrangian surface markers pushed by the magnetic pressure. Validated on a diamagnetic sphere in a
  uniform field (surface field within {pct(P["validation"]["sphere"]["max_error"], 2)} of 1.5 B<sub>0</sub> sin θ). Each candidate's energy closes
  to within 2 %, and Newton's third law between the sheet and the coils holds to within the error shown.</p>
<div class="grid2">{figs}</div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Candidate</th><th>Hardware, first pass</th><th>Stagnated</th><th>Energy error</th><th>Momentum error</th>
<th>Largest coil current change</th><th>Peak coil force MN</th><th>Conductor T</th><th>Contact</th></tr></thead><tbody>{led}</tbody></table></div>
<p>Most of the pulse stagnates in the compressed field. Where it goes next is outside a sharp-boundary model, so three closures bracket it:
  <b>aft</b> (the nozzle sends all of it aft), <b>isotropic</b> (it re-expands like the first pass) and <b>channelled</b> (it streams along the
  surface the way it was moving at stagnation).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Candidate</th><th>Closure</th><th>Shield (energy)</th><th>All hardware</th><th>Aft</th><th>Impulse N s / pulse</th></tr></thead>
<tbody>{coup}</tbody></table></div>
<p class="meta">Convergence of the first-pass shield share, all hardware in brackets (markers / step m). Each marker carries a fixed
  solid angle, so a share moves in steps of one marker; M2 holds within {pct(P["convergence"]["M2"]["spread"])}, M0's shield share does not converge
  (its hardware share changes {pct(P["convergence"]["M0-NOMINAL"]["finest_change"])} between the two finest counts).</p>
<div class="scroll" tabindex="0"><table><tbody>{cvr}</tbody></table></div>
<p><b>Result.</b> Coupling does not rescue M0: its cusp puts plasma on the shield and on the C1/C2 cryostats. For M2 it removes most of the
  test-particle loss cone on the first pass, but the stagnated plasma decides the outcome: the shield's energy share is {pct(lo)}–{pct(hi)}
  across closures, against a {pct(lim, 0)} screening limit. The forward pole of the cavity is topological, so the leak can be moved but not closed (A1).</p>
<h3>Detachment and thrust</h3>
<p>{esc(d2["reading"])}</p>
<div class="grid2"><div class="panel scroll" tabindex="0"><table><thead><tr><th>Escape plane m past exit</th><th>Aft, first pass</th><th>Stagnated</th></tr></thead><tbody>{ext}</tbody></table></div>
<div class="panel scroll" tabindex="0"><table><thead><tr><th>m past exit</th><th>B on axis T</th><th>Field energy aft GJ</th><th>Plume / field energy</th></tr></thead><tbody>{plume}</tbody></table></div></div>
<p>Impulse per pulse follows from momentum conservation: the ship gains what leaves aft. For M2 that is
  {min(x["impulse_Ns"] for x in m2["ledger"].values()):,.0f}–{max(x["impulse_Ns"] for x in m2["ledger"].values()):,.0f} N s against the
  {m2["mass_kg"]*m2["speed_m_s"]:,.0f} N s the C-10 thrust assumes, before any divergence loss. {tag("THRUST_UNPROVEN")}</p>
<h3>Where the rest of the energy goes</h3>
<div class="grid2"><div class="panel"><table><thead><tr><th>M2 closure</th><th>Shield share</th><th>Shield face MW/m²</th></tr></thead><tbody>{dep}</tbody></table>
<p class="meta">Tungsten plasma-facing class: {pc["pfc_heat_flux_W_m2"][0]/1e6:.0f}–{pc["pfc_heat_flux_W_m2"][1]/1e6:.0f} MW/m² (ITER divertor targets). Even the
  optimistic closure is far above it: a 5 % particle limit says nothing about survival.</p></div>
<div class="panel"><ul class="plain">
 <li>X-rays and neutrons are not deflected by any field. The hardware covers {pct(th["hardware_sky"])} of the sky from the burn point, so it absorbs about
  {th["xray_absorbed_W"]/1e9:,.0f} GW of X-rays per engine; on the shield face that is {th["xray_shield_flux_W_m2"]/1e6:,.0f} MW/m². The ship's 1800 K radiators reject
  about {th["ship_radiator_W"]/1e9:.0f} GW in total.</li>
 <li>The cryostat walls screen the pulse: their diffusion time ({e["wall_diffusion_s"]*1e3:.1f} ms) is longer than the pulse period, so the windings see a
  steady field and the walls take {e["power_W"][0]/1e9:,.1f}–{e["power_W"][1]/1e9:,.0f} GW of eddy heat at 20 K per engine
  ({e["refrigeration_W"][0]/1e12:,.1f}–{e["refrigeration_W"][1]/1e12:,.0f} TW of refrigeration input).</li></ul></div></div>
<h3>Regenerative cooling (T-REG)</h3>
<ul class="plain">
 <li><b>T0</b> radiators: the absorbed {tr["absorbed_W"]/1e9:,.0f} GW per engine needs {tr["T0"]["radiator_m2"]/1e6:,.2f} km² at 1800 K,
  {tr["T0"]["ratio"]:,.0f}× the ship's radiator area.</li>
 <li><b>T1</b> hydrogen heated by the lithium loop and expelled: {tr["T1"]["hydrogen_kg_s"]:,.0f} kg/s at {tr["T1"]["exhaust_m_s"]/1e3:.1f} km/s, against the engine's
  {tr["T1"]["engine_propellant_kg_s"]*1e3:.0f} g/s at {P["coupled"]["M2"]["speed_m_s"]/1e3:,.0f} km/s. {esc(tr["T1"]["verdict"])}</li>
 <li><b>T2</b> Brayton conversion: {tr["T2"]["electric_W"]/1e9:,.0f} GW electric, but {tr["T2"]["radiator_m2"]/1e6:,.1f} km² of radiator at {tr["T2"]["cold_side_K"]:.0f} K. {esc(tr["T2"]["verdict"])}</li>
 <li>Verdict {tag(tr["verdict"])}. Unchanged: {esc(", ".join(tr["blocked_unchanged"]))}.</li></ul>
<h3>Alternative architectures</h3>
<div class="grid2"><div class="panel"><h4>A1 · {esc(alt["A1"]["name"])} {tag(alt["A1"]["status"])}</h4><p>{esc(alt["A1"]["topology"])}</p>
 <p>{esc(alt["A1"]["result"])}. {esc(alt["A1"]["cost"])}</p></div>
<div class="panel scroll" tabindex="0"><h4>A2 · {esc(alt["A2"]["name"])}</h4><table><thead><tr><th>Run</th><th>Burn shift m</th><th>Pulse GJ</th><th>Shield share</th></tr></thead><tbody>{a2}</tbody></table>
 <table><thead><tr><th>Inert loading</th><th>Exhaust km/s</th><th>Mission mass ratio</th></tr></thead><tbody>{plate}</tbody></table><p class="meta">{esc(alt["A2"]["reading"])}</p></div></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>A3 family</th><th>Exhaust km/s</th><th>Maturity</th><th>Nozzle interface</th><th>Mission</th></tr></thead><tbody>{a3}</tbody></table></div>
<p class="meta">{esc(alt["A3"]["reading"])}</p>
<p><b>A4</b> {tag(alt["A4"]["status"])} {esc(alt["A4"]["proposal"])}</p>
<h3>Gates and decision</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Gate</th><th></th><th>Status</th><th>Result</th><th>Limit</th></tr></thead><tbody>{gates}</tbody></table></div>
<p><b>Direction:</b> {esc(P["decision"]["direction"])}</p>
<p class="meta">Evidence file <code>references/evidence/vertex_plasma.json</code> (input hash <code>{esc(P["input_hash"])}</code>), written by
  <code>python3 src/wayfarer/vertex_plasma.py --evidence</code>.</p>
</section>"""


def radiation_section(spec):
    """Section 8 of engineering/vertex/: Engine 1.5 radiation physics, 3D exposure and thermal feasibility, read from
    references/evidence/vertex_radiation.json (written by `python3 src/wayfarer/vertex_radiation.py --evidence`;
    tests/test_vertex_radiation.py fails when it is stale against the inputs)."""
    import json
    p = ROOT / 'references/evidence/vertex_radiation.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); A = R['audit']; S = R['sources']; G = R['geometry']; T = R['thermal']
    pct = lambda v, d=1: '—' if v is None else f'{100*v:,.{d}f} %'
    gw = lambda v: '—' if v is None else (f'{v/1e12:,.1f} TW' if v >= 1e12 else f'{v/1e9:,.1f} GW')
    sci = lambda v: '—' if v is None else f'{v:.2g}'
    cases = S['cases']; ids = list(cases)
    led = ''.join(f'<tr><td><code>{esc(k)}</code> {esc(v["model"])}</td><td class="num">{pct(v["photon_share"])}</td><td class="num">{pct(v["neutron_share"], 2)}</td>'
                  f'<td class="num">{pct(v["ledger"]["gamma_J"]/v["ledger"]["total_J"], 3)}</td><td class="num">{pct(v["ledger"]["charged_J"]/v["ledger"]["total_J"])}</td>'
                  f'<td class="num">{pct(v["ledger"]["jet_J"]/v["ledger"]["total_J"])}</td><td>{"yes" if v["ledger"]["jet_fits"] else "<b>no</b>"}</td>'
                  f'<td class="num">{pct(v["neutron_lines"]["DD_2_45MeV"], 2)} / {pct(v["neutron_lines"]["DT_14_1MeV"], 2)}</td><td class="meta">{esc(v["note"])}</td></tr>'
                  for k, v in cases.items())
    edges = [(b['lo_keV'], b['hi_keV']) for b in cases[ids[0]]['spectrum']]
    spec_rows = ''.join(f'<tr><td class="num">{lo:g}–{hi:g}</td>' + ''.join(f'<td class="num">{pct(cases[k]["spectrum"][j]["share"])}</td>' for k in ids) + '</tr>'
                        for j, (lo, hi) in enumerate(edges))
    sens = ''.join(f'<tr><td>{esc(r["param"])}</td><td class="num">{r["value"]}</td><td class="num">{pct(r["photon_share"])}</td><td class="num">{pct(r["burn_fraction"])}</td>'
                   f'<td class="num">{r["fusion_J"]/1e9:.2f}</td><td class="num">{r["Ti_peak_keV"]:.0f}</td></tr>' for r in R['sensitivity'] if r['model'] == 'R2-B')
    scan = [r for r in R['sensitivity'] if r['model'] == 'R2-A']; tis = sorted({r['value'][0] for r in scan}); rat = sorted({r['value'][1] for r in scan})
    scan_rows = ''.join(f'<tr><td class="num">{ti:g}</td>' + ''.join(f'<td class="num">{pct(next(r["photon_share"] for r in scan if r["value"] == [ti, q]))}</td>' for q in rat) + '</tr>' for ti in tis)
    lad = G['ladder']; ns = sorted(lad, key=int); best = lad[ns[-1]]
    ladder = ''.join(f'<tr><td class="num">{int(n):,}</td><td class="num">{pct(lad[n]["intercepted"], 2)}</td><td class="num">± {pct(lad[n]["stat_error"], 2)}</td></tr>' for n in ns)
    mr = G['mesh_refinement']
    diff = ''.join(f'<tr><td>{esc(d["obstacle"])}</td><td class="num">{pct(d["axisymmetric_1_4"])}</td><td class="num">{pct(d["traced_3d"])}</td></tr>' for d in G['difference'])
    comp = R['components']; ms = R['materials']
    order = sorted(comp, key=lambda g: -comp[g]['sky'])
    crow = ''
    for g in order:
        v = comp[g]
        if v['sky'] <= 0 and not v.get('charged_W'):
            continue
        m = ms.get(g, {}); low = m.get('cases', {}).get('LOW', {})
        ch = v.get('charged_W')
        crow += (f'<tr><td>{esc(g.replace("_", " ").capitalize())}{" · 20 K" if v["cold"] else ""}</td><td class="num">{pct(v["sky"], 2)}</td>'
                 f'<td class="num">{gw(v["photon"]["LOW"]["low"])} – {gw(v["photon"]["LOW"]["high"])}</td>'
                 f'<td class="num">{gw(v["photon"]["NOMINAL"]["low"])} – {gw(v["photon"]["NOMINAL"]["high"])}</td>'
                 f'<td class="num">{gw(v["neutron_upper"]["NOMINAL"])}</td><td class="num">{(gw(ch["low"]) + " – " + gw(ch["high"])) if ch else "—"}</td>'
                 f'<td class="num">{sci(low.get("avg_flux_W_m2"))}</td><td class="num">{sci(low.get("pulse_fluence_J_m2"))}</td>'
                 f'<td>{esc(m.get("pmds") or "—")} {tag(m.get("status", "MATERIAL_LIMIT_OPEN"))}</td></tr>')
    cl = R['cluster']
    clrow = ''.join(f'<tr><td>{esc(k.replace("_", " ").capitalize())}</td><td class="num">{pct(v, 2)}</td><td class="num">{pct(cl["behind_first"].get(k), 2)}</td></tr>' for k, v in cl['first_hit'].items())
    throws = ''
    for cid in ids:
        r = T['cases'][cid]
        throws += (f'<tr><td><code>{esc(cid)}</code></td>' + ''.join(f'<td class="num">{gw(r[k]["four_W"])}<br><span class="meta">{r[k]["ratio"]:,.0f}×</span></td>'
                   for k in ('RADIATION_low', 'RADIATION_high', 'ALL_low', 'ALL_high')) + '</tr>')
    tr = R['treg']
    cand = ''.join(f'<tr><td>{esc(r["name"])}</td><td class="num">{pct(r["intercepted"])}</td><td class="num">{pct(r["absorbed"][0])} – {pct(r["absorbed"][1])}</td>'
                   f'<td class="num">{r["vs_capacity"][0]:,.0f}× – {r["vs_capacity"][1]:,.0f}×</td><td class="num">{r["cold_shielded_vs_capacity"][0]:,.0f}× – {r["cold_shielded_vs_capacity"][1]:,.0f}×</td>'
                   f'<td class="meta">{esc(r["magnetic"])}</td><td class="meta">{esc(r["structural"])}</td><td>{tag("FAIL")}</td></tr>' for r in R['pareto'])
    pl = R['pulse_loading']['NOMINAL']['RADIATION']; sd = R['standoff']
    stand = ''.join(f'<tr><td><code>{esc(k)}</code></td><td class="num">{pct(v["max_shield_fraction"], 3)}</td><td class="num">{v["max_half_angle_deg"]:.1f}°</td>'
                    + ''.join(f'<td class="num">{d:,.0f} m</td>' for d in v['standoff_m'].values()) + '</tr>' for k, v in sd.items())
    alts = ''.join(f'<tr><td><code>{esc(a["id"])}</code> {esc(a["name"])}</td><td>{esc(a["changes"])}</td><td>{esc(a["physics"])}</td><td>{esc(a["maturity"])}</td>'
                   f'<td>{esc(a["verdict"])}</td></tr>' for a in R['alternatives'])
    srs = ''.join(f'<tr><td><code>{esc(x["id"])}</code> {esc(x["quantity"])}</td><td>{esc(x["required"])}</td><td>{esc(x["current"])}</td>'
                  f'<td class="num">{" – ".join(f"{v:,.0f}×" for v in x["factor"])}</td><td>{esc(x["energy"])}; momentum: {esc(x["momentum"])}</td>'
                  f'<td>{esc(x["machinery"])}</td><td>{esc(x["harder"])}</td><td>{esc(x["lore"])}</td></tr>' for x in R['speculative'])
    gates = ''.join(f'<tr><td><code>{esc(g["id"])}</code></td><td>{esc(g["name"])}</td><td>{tag(g["status"])}</td><td>{esc(g["value"])}</td></tr>' for g in R['gates'])
    gp = R['gap']; cs = gp['cold_shielded']; cb = R['combined']; nom = cases['NOMINAL']
    return f"""<section id="radiation"><h2>8 · Radiation and thermal feasibility (Engine {esc(R["version"])})</h2>
<p class="lead">Can the engine keep the radiation its own hardware absorbs within what its materials, cooling and radiators can take, without giving up the
  fusion exhaust? Outcome {tag("OUTCOME_" + R["outcome"])}: no conventional architecture closes; the missing capability is quantified below. Verdict
  {tag(R["verdict"])}, {tag(R["thermal_verdict"])}. The active engine stays <code>M0-NOMINAL</code> with the Engine 1.2 geometry. See also
  <a href="#anatomy">Engine anatomy</a>, <a href="#structure">Structural validation</a>, <a href="#magnet">Magnetic design</a>, <a href="#plasma">Plasma coupling</a>,
  <a href="../weakest-links/">Weakest Links</a> and <a href="../breakthrough-lab/">Breakthrough Lab</a>.</p>
<h3>What Engine 1.4 assumed</h3>
<ul class="plain">{''.join(f'<li>{esc(x)}</li>' for x in A["findings"])}</ul>
<p>So 1.4 booked {pct(A["xray_share"])} of the yield as X-rays ({gw(A["xray_J"]*A["pulse_Hz"])} per engine) and put {pct(A["hardware_sky"])} of it into the hardware.</p>
<h3>Where the fusion energy goes</h3>
<p>The ledger is E<sub>total</sub> = E<sub>charged</sub> + E<sub>photons</sub> + E<sub>gamma</sub> + E<sub>neutrons</sub>, with nothing left unassigned. Photons are
  bremsstrahlung (relativistic, Z<sub>eff</sub> of the fuel); gammas are the 16.4 MeV D-³He branch; neutrons come from D-D side reactions and the tritium they
  breed. {tag("ANALYTIC")} R2-A holds a burn at fixed temperature; {tag("REDUCED_MODEL")} R2-B burns a uniform expanding sphere sized to the demonstrator yield
  (ρR {S["rhoR_solved"]:.0f} g/cm², burn fraction {pct(cases["CONSERVATIVE"]["burn"]["burn_fraction"], 0)}), with ion and electron temperatures, Spitzer
  equilibration and fast-product heating; it runs away to Ti ≈ {cases["CONSERVATIVE"]["burn"]["Ti_peak_keV"]:.0f} keV, where bremsstrahlung wins.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Photons</th><th>Neutrons</th><th>Gamma</th><th>Charged</th><th>Design jet</th><th>Jet fits</th>
<th>n 2.45 / 14.1 MeV</th><th>Basis</th></tr></thead><tbody>{led}</tbody></table></div>
<p>The 1.4 share sits inside the bracket ({esc(S["verdict_1_4"])}), but the brackets say something sharper: the jet's {pct(A["jet_share"], 0)} leaves room for at most
  {pct(S["photon_room_for_jet"])} photons. Only the idealised hot-ion case fits; a thermal or self-consistent burn radiates more than the design jet allows.
  Literature agrees (thermal D-³He bremsstrahlung is a fifth or more of the fusion power near its optimum).</p>
<div class="grid2"><div class="panel"><h4>Photon spectrum (keV)</h4><table><thead><tr><th>Band</th>{''.join(f"<th>{esc(k)}</th>" for k in ids)}</tr></thead><tbody>{spec_rows}</tbody></table>
 <p class="meta">Mostly 30–1000 keV: hard X-rays that cross centimetres of steel. Neutrons: 2.45 MeV (D-D) and 14.1 MeV (bred D-T); a transport code is needed
 for their deposition, so the neutron rows below are an upper bound (all intercepted energy stays in the first part) with their own geometry, not the photon sky.</p></div>
<div class="panel"><h4>R2-A photon / fusion power</h4><table><thead><tr><th>Ti keV</th>{''.join(f"<th>Te/Ti {q:g}</th>" for q in rat)}</tr></thead><tbody>{scan_rows}</tbody></table></div></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>R2-B change</th><th>Value</th><th>Photons</th><th>Burn fraction</th><th>Yield GJ</th><th>Peak Ti keV</th></tr></thead><tbody>{sens}</tbody></table></div>
<p class="meta">A photon share above 100 % means the target did not ignite: the radiation carries off the heat it started with. The design yield needs the
  ρR the R2-B case solves for; at lower ρR the yield falls with it.</p>
<h3>True 3D exposure</h3>
<p>{tag("RAY_TRACED")} Rays from the burn point through the engine's own {G["parts"]} part meshes ({G["triangles"]:,} triangles, the ones Blender builds),
  every crossing recorded: closed solids pair into entry and exit, open shells count their thickness. Validated on a sphere, a torus band, a slab, an open
  shell and a translated scene (tests). {pct(best["intercepted"])} of the sky meets hardware, against {pct(G["legacy_hardware"])} in 1.4: the eight cage longerons
  are bars, not a surface of revolution. Doubling every mesh's facets changes it by {mr["difference"]:+.2%}.</p>
<div class="grid2"><div class="panel"><table><thead><tr><th>Rays</th><th>Intercepted</th><th>Statistical</th></tr></thead><tbody>{ladder}</tbody></table></div>
<div class="panel"><table><thead><tr><th>1.4 obstacle</th><th>1.4 axisymmetric</th><th>1.5 traced</th></tr></thead><tbody>{diff}</tbody></table></div></div>
<p>Across the four-engine cluster (engine N1's burn point, ship frame, radiator blades on their planes):</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>First owner hit</th><th>Share of sky</th><th>Reached next, behind the first</th></tr></thead><tbody>{clrow}</tbody></table></div>
<h3>Absorption, by energy</h3>
<p>{tag("BRACKETED")} Interception is not deposition. The low bound keeps only Compton (Klein-Nishina) energy transfer and lets scattered photons leave;
  the high bound puts every intercepted photon's energy in the first part (the photoelectric limit, 1.4's rule). For the NOMINAL spectrum the engine absorbs
  {pct(R["transport"]["nominal"]["low"])} – {pct(R["transport"]["nominal"]["high"])} of the photon energy; {pct(R["transport"]["nominal"]["scattered"])} scatters
  and {pct(R["transport"]["nominal"]["transmitted"])} passes through. Photoelectric and pair cross sections need reference data this build could not load
  (xraylib not installed, NIST XCOM not reachable); Geant4 and OpenMC are free and named as the next step, not run.</p>
<h3>Component loads (per engine)</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Group</th><th>Sky</th><th>Photons LOW</th><th>Photons NOMINAL</th><th>Neutrons ≤</th><th>Charged (1.4)</th>
<th>Peak W/m² (LOW)</th><th>J/m² per pulse</th><th>Material</th></tr></thead><tbody>{crow}</tbody></table></div>
<p class="meta">Pulse versus steady load: per-pulse fluence is the average flux divided by {A["pulse_Hz"]:.0f} Hz. A tungsten plasma-facing component takes about
  10 MW/m² steady; the burn armour's peak is several hundred times that even at the LOW source.</p>
<h3>Heat rejection, four engines</h3>
<p>The installed hot radiator rejects {gw(T["capacity_W"])} at 1800 K (both faces, view factor 0.9), with nothing reserved for the ship's own hot loads. Cold
  heat at 20 K costs {1/T["cop"]:,.0f} W of radiator per watt lifted (30 % of Carnot). Radiation only, then with 1.4's charged-plasma and eddy heat:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Source</th><th>Radiation, low</th><th>Radiation, high</th><th>All, low</th><th>All, high</th></tr></thead><tbody>{throws}</tbody></table></div>
<ul class="plain">
 <li><b>T0</b> radiators alone: {tr["T0"]["ratio"]:,.0f}× the ship's whole radiator area for one engine's most favourable load.</li>
 <li><b>T1</b> heat out with hydrogen: {esc(tr["T1"]["verdict"])}</li>
 <li><b>T2</b> conversion: {esc(tr["T2"]["verdict"])}</li>
 <li><b>T3</b> storage: the whole engine heated by {tr["T3"]["dT_K"]:.0f} K holds {tr["T3"]["seconds"]*1e3:.1f} ms of that heat. Storage is not closure.</li></ul>
<h3>Radiation-aware candidates</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Candidate</th><th>Intercepted</th><th>Absorbed</th><th>Radiator ×</th><th>Coils shielded ×</th><th>Magnetic</th>
<th>Structure</th><th>Verdict</th></tr></thead><tbody>{cand}</tbody></table></div>
<p>NOMINAL photons only, neutrons and charged heat left out, which favours every row. A5 (less power): at the installed radiator the engines could run at
  {pct(pl["power_factor"][1], 2)} of design power with the most favourable bracket; thrust falls and burn time grows {1/pl["power_factor"][1]:,.0f}×.</p>
<h3>Other architectures</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Alternative</th><th>Changes</th><th>Physics</th><th>Maturity</th><th>Verdict</th></tr></thead><tbody>{alts}</tbody></table></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Pusher standoff</th><th>Shield sky share allowed</th><th>Half angle</th><th>D for r 37 m</th><th>D for r 6.5 m</th></tr></thead><tbody>{stand}</tbody></table></div>
<h3>The speculative gap</h3>
<p>For four engines to fit the radiators even with neutrons and charged heat at zero and the most favourable transport bound, photons may be at most
  {pct(cs["photon_share_needed"], 2)} of the yield (cold parts behind a perfect warm shield; {pct(gp["as_drawn"]["photon_share_needed"], 3)} as drawn). The source
  bracket is {cs["factor_low"]:,.0f}–{cs["factor_high"]:,.0f}× above it, and the lowest point of the plasma scan (Ti {gp["scan_min"]["Ti_keV"]:g} keV, Te/Ti
  {gp["scan_min"]["Te_over_Ti"]:g}) is still {gp["scan_min"]["factor"]:.0f}× above. The best conventional combination (no structure, burn point 6 m aft, coils
  shielded) needs {cb["vs_capacity"][0]:,.0f}× the radiator.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Requirement</th><th>Needed</th><th>Now</th><th>Gap</th><th>Energy and momentum</th><th>Machinery</th><th>Harder</th><th>Lore</th></tr></thead>
<tbody>{srs}</tbody></table></div>
<p class="meta">Recorded as requirements for the <a href="../breakthrough-lab/">Breakthrough Lab</a>; none is canon, and none is assigned to Fiji technology.</p>
<h3>Gates and decision</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Gate</th><th></th><th>Status</th><th>Result</th></tr></thead><tbody>{gates}</tbody></table></div>
<p class="meta">Evidence file <code>references/evidence/vertex_radiation.json</code> (input hash <code>{esc(R["input_hash"])}</code>), written by
  <code>python3 src/wayfarer/vertex_radiation.py --evidence</code> in {R["cost"]["wall_s"]:.0f} s ({R["cost"]["workers"]} workers, peak {R["cost"]["peak_rss_MB"]:.0f} MB).</p>
</section>"""




def dynamic_svgs(R):
    """Two inline figures for Section 12: the timescales on one log axis, and a half-section of the engine with the kept mechanisms."""
    T = R['timescales']; W = 560
    items = [('Photon to L2', T['transit_s']['photon']['L2'], 'bad'), ('14.7 MeV proton to L2', T['transit_s']['proton_14_7']['L2'], 'warn'),
             ('Exhaust to L2', T['transit_s']['exhaust']['L2'], 'warn'), ('Power switch (nominal)', T['switch_s'][1], 'good'),
             ('Pulse period, mission', T['pulse_period_s']['mission'], 'info'), ('Pulse period, demonstrator', T['pulse_period_s']['demonstrator'], 'info'),
             ('Crown segment pass, 700 m/s', 1/T['mechanical'][1]['modulation_Hz'], 'accent'), ('Crown turn, 700 m/s', 1/T['mechanical'][1]['rotation_Hz'], 'accent'),
             ('Petal deployment', R['petals']['deploy_time_s'], 'violet'), ('Coil ramp from the bus', max(r['ramp_s'] for r in R['audit']['field']['rows']), 'violet')]
    lo, hi = -9.0, 3.0; x0 = 190; bw = W-x0-12; bh = 16; H = 20+len(items)*(bh+6)+26
    lx = lambda v: x0+(min(max(math.log10(v), lo), hi)-lo)/(hi-lo)*bw
    bars = ''.join(f'<text class="ax" x="4" y="{20+i*(bh+6)+12}">{esc(n)}</text><rect class="sv-{c if c in ("bad", "warn", "good", "info") else "info"}" x="{x0}" '
                   f'y="{20+i*(bh+6)}" width="{lx(v)-x0:.1f}" height="{bh}"><title>{esc(n)}: {v:.2g} s</title></rect>' for i, (n, v, c) in enumerate(items))
    grid = ''.join(f'<line class="axis" x1="{lx(10**e):.1f}" x2="{lx(10**e):.1f}" y1="14" y2="{H-24}"/><text class="ax" x="{lx(10**e)-10:.1f}" y="{H-8}">'
                   f'{"1 s" if e == 0 else f"1e{e}"}</text>' for e in range(-9, 4, 3))
    f1 = (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H}" role="img" aria-label="Timescales of the plasma, the pulses and the machinery">'
          f'<rect class="bg" width="{W}" height="{H}"/>{grid}{bars}</svg><figcaption>Seconds, log scale. The plasma crosses the nozzle in a few hundred '
          f'nanoseconds and the mission pulses repeat every {T["pulse_period_s"]["mission"]*1e6:.0f} µs; the fastest machinery moves on milliseconds to minutes. '
          f'Motion can only set the geometry between burns, never shape a pulse.</figcaption></figure>')
    g = R['audit']['geometry']; k = R['petals']['best']['k']; H2 = 250; sx = lambda x: 30+(g['shield_aft_x']+3.0-x)*13.0; sy = lambda r: H2-24-r*9.0
    burn = f'<circle class="burn" cx="{sx(g["burn_x"]):.1f}" cy="{sy(0):.1f}" r="5"/><text class="lbl" x="{sx(g["burn_x"])-12:.1f}" y="{sy(0)+16:.1f}">burn</text>'
    shield = f'<rect class="shield" x="{sx(g["shield_aft_x"]+2.2):.1f}" y="{sy(g["shield_aft_radius_m"]):.1f}" width="{2.2*13:.1f}" height="{g["shield_aft_radius_m"]*9:.1f}"/>'
    coils = ''
    for c in g['coils']:
        dz = c['dz_burn']; kk = k if c['group'] == 'loop' else 1.0
        coils += f'<circle class="coil" cx="{sx(g["burn_x"]+dz*kk):.1f}" cy="{sy(c["r"]*kk):.1f}" r="{c["cryostat"]*9:.1f}"><title>{esc(c["name"])} deployed</title></circle>'
        if c['group'] == 'loop':
            coils += (f'<circle cx="{sx(g["burn_x"]+dz):.1f}" cy="{sy(c["r"]):.1f}" r="{c["cryostat"]*9:.1f}" fill="none" stroke="currentColor" stroke-dasharray="3 3" '
                      f'opacity="0.5"><title>{esc(c["name"])} folded</title></circle>')
        if c['name'] in {q['name'] for q in R['tread']['coils']}:
            coils += f'<circle cx="{sx(g["burn_x"]+dz*kk):.1f}" cy="{sy(c["r"]*kk):.1f}" r="{c["cryostat"]*9+4:.1f}" fill="none" class="sl sv-l-good" stroke-dasharray="6 3"/>'
    hinge = sx(g['shield_aft_x']+1.1); petal = ''.join(f'<line class="sl sv-l-violet" x1="{hinge:.1f}" y1="{sy(g["shield_aft_radius_m"]+0.4):.1f}" '
                                                     f'x2="{sx(g["burn_x"]+c["dz_burn"]*k):.1f}" y2="{sy(c["r"]*k+c["cryostat"]+0.5):.1f}"/>'
                                                     for c in g['coils'] if c['group'] == 'loop')
    axis = f'<line class="axis" x1="20" x2="{W-10}" y1="{sy(0):.1f}" y2="{sy(0):.1f}"/>'
    leg = (f'<text class="ax" x="{W-250}" y="16">grey dashed: folded · filled: deployed (k {k:.2f})</text>'
           f'<text class="ax sv-t-good" x="{W-250}" y="30">green ring: armour tread</text><text class="ax sv-t-violet" x="{W-250}" y="44">violet: petal arms from the collar hinge</text>')
    f2 = (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H2}" role="img" aria-label="Half-section of the engine with deployed petals and treads">'
          f'<rect class="bg" width="{W}" height="{H2}"/>{axis}{shield}{petal}{coils}{burn}{leg}</svg><figcaption>Half-section (axis at the bottom, exhaust to the '
          f'right). The nozzle loops L1–L4 and their cage ride on petals hinged at the collar and swing out for the burn; C2, L1 and L2 carry circulating '
          f'armour treads. Schematic scaling, not a field solution.</figcaption></figure>')
    return f1+f2


def dynamic_section(spec):
    """Section 12 of engineering/vertex/: Engine 1.7 dynamic lattice drive mechanism, read from references/evidence/vertex_dynamic.json
    (written by `python3 src/wayfarer/vertex_dynamic.py --evidence`; tests/test_vertex_dynamic.py fails when it is stale). Research only."""
    import json
    p = ROOT / 'references/evidence/vertex_dynamic.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); A = R['audit']; V = R['verdict']; BU = R['budget']; T = R['timescales']; DY = R['dynamo']; PT = R['petals']; TR = R['tread']
    pw = lambda v: '—' if v is None else (f'{v/1e12:,.1f} TW' if abs(v) >= 1e12 else f'{v/1e9:,.2f} GW' if abs(v) >= 1e9 else f'{v/1e6:,.1f} MW' if abs(v) >= 1e6 else f'{v/1e3:,.1f} kW')
    x = lambda v: '—' if v is None else (f'{v:,.0f}×' if abs(v) >= 10 else f'{v:,.2f}×')
    t_ = lambda v: f'{v/1e3:,.0f} t'
    cmp_ = ''.join(f'<tr><td><code>{esc(r["id"])}</code> {esc(r["title"])}</td><td>{tag(r["keep"].split()[0])}</td><td class="num">{x(r["ratio"])}</td>'
                   f'<td class="num">{r["improvement"]:.3f}×</td><td class="num">+{t_(r["added_four_kg"])}</td><td>{esc(r["radiation"])}</td><td>{esc(r["heat"])}</td>'
                   f'<td>{esc(r["magnetic"])}</td><td>{esc(r["complexity"])}</td><td>{esc(r["visual"])}</td></tr>' for r in R['compare'])
    bud = ''.join(f'<tr><td>{esc(r["candidate"])}</td><td>{esc(r["bracket"])}</td><td>{"liner" if r["shield"] else "open"}</td><td class="num">{pw(r["photon_neutron_W"])}</td>'
                  f'<td class="num">{pw(r["leak_W"])}</td><td class="num">{x(r["ratio"])}</td><td class="num">{r["improvement"]:.3f}×</td></tr>'
                  for r in BU['rows'] if r['candidate'] in ('static', 'C3', 'C4', 'HYBRID'))
    sp = ''.join(f'<tr><td><code>{esc(s["id"])}</code> {esc(s["name"])}</td><td>{esc(s["supplies"])}</td><td>{esc(s["precedent"])}</td><td>{tag(s["status"])}</td>'
                 f'<td class="meta">{esc(s["note"])}</td></tr>' for s in V['speculative'])
    dur = lambda v: '—' if v is None else (f'{v/3600:,.0f} h' if v >= 7200 else f'{v:,.0f} s')
    seq = ''.join(f'<tr><td>{i+1} · {esc(s["state"].replace("_", " ").lower())}</td><td>{esc(s["description"])}</td><td class="num">{dur(s["duration_s"])}</td>'
                  + ''.join(f'<td class="num">{s["values"][kk]:g}</td>' for kk in ('bloom', 'tread', 'dynamo', 'field', 'fiji', 'burn')) + '</tr>'
                  for i, s in enumerate(R['sequence']))
    fl = ''.join(f'<tr><td><code>{esc(f["id"])}</code></td><td>{esc(f["mechanism"])}</td><td>{esc(f["cause"])}</td><td>{esc(f["consequence"])}</td>'
                 f'<td class="meta">{esc(f["visible"])}</td></tr>' for f in R['failures'])
    asm = ''.join(f'<tr><td><code>{esc(a["id"])}</code></td><td>{esc(a["parts"])}</td><td>{esc(a["motion"])}</td><td>{esc(a["material"])}</td></tr>' for a in R['integration']['assemblies'])
    ans = ''.join(f'<tr><td>{esc(a["q"])}</td><td>{esc(a["a"])}</td></tr>' for a in R['answers'])
    st = DY['startup'][1]; rc = DY['recirculating']; sw = DY['switched']; best = PT['best']; rq = BU['requirement']; dr = BU['driver']
    led = ''.join(f'<tr><td><code>{esc(r["id"])}</code></td><td class="num">' + (f'{x(r["ratio"][0])}–{x(r["ratio"][1])}' if isinstance(r['ratio'], list) else x(r['ratio']))
                  + f'</td><td>{esc(r["configuration"])}</td><td>{esc(r["capacity"])}</td></tr>' for r in A['ledger'])
    return f"""<section id="dynamic"><h2>12 · Dynamic lattice drive mechanism (Engine {esc(R["version"])})</h2>
<p class="lead">Could moving machinery — rotating field crowns, flywheels and induction, petals that change the nozzle, a moving Fiji lattice — make the engine
  better, not just busier? Four candidates were costed on the Section 11 mission budget. The machinery that survives makes the engine open, circulate and
  charge itself in a visible sequence, and it helps locally: coil sky ×{best["coil_factor"]:.2f}, coil fluence ×{best["fluence_factor"]:.2f}, peak armour flux ÷π.
  The radiator ratio barely moves ({x(BU["reference"]["ratio"])} → {x(BU["hybrid"]["ratio"])}). {tag(V["label"])} {tag("RESEARCH")} Nothing here is canon;
  the engine, its geometry and Sections 8–11 are unchanged.</p>
{dynamic_svgs(R)}
<h3>Why motion cannot reach the plasma</h3>
<p>{esc(T["verdict"]["statement"])} Plasma current drive by a rotating field (used on FRC experiments) needs rotation between the ion and electron cyclotron
  frequencies, {T["rmf"]["gap"]:,.0f} times faster than the fastest rim. An axisymmetric crown turned about its own axis makes exactly the field it made at rest.</p>
<h3>The candidates against the static engine</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Candidate</th><th>Verdict</th><th>Radiator ×</th><th>Better by</th><th>Mass, 4 engines</th><th>Radiation</th>
<th>Heat</th><th>Magnetics</th><th>Complexity</th><th>Visible</th></tr></thead><tbody>{cmp_}</tbody></table></div>
<ul class="plain">
 <li><b>Rotary Field Crown (rejected):</b> {esc(R["crown"]["field_change"])}. A tungsten-laden crown on a CFRP band is limited to {R["crown"]["v_max_m_s"]:.0f} m/s;
  a Fiji crown is pulled toward its coil with up to {R["crown"]["fiji_pull_N"]["3.5"]/1e6:.0f} MN.</li>
 <li><b>Pulsed Lattice Dynamo (two small parts kept):</b> one second of mission power would need {DY["sustained_flywheel_kg"]["1"]/1e6:,.0f} kt of flywheel. A switched pulse
  coil exchanging the pulse energy {x(A["pulse"]["rate_mission_Hz"])} per second would have to recover {100*sw["required_recovery"]:.3f} % of it; the best pulsed power
  recovers {100*max(sw["literature"]):.0f} %. Kept: a flywheel bootstrap for the first ignition pulses ({t_(st["mass_kg"]["flywheel"])} nominal) and leadless persistent coils
  (HTS dynamo or retractable leads, −{pw(DY["leads"][1]["radiator_W"])} of radiator duty).</li>
 <li><b>Variable Geometry Flux Nozzle (kept):</b> petals deployed to k {best["k"]:.2f} (the cluster spacing allows {PT["k_max"]:.2f}) keep the field energy, divide the loop
  forces by {1/best["loop_force_factor"]:.2f} and multiply the pull between engines by {best["inter_engine_factor"]:.1f}; +{t_(best["added_kg"][1])} per engine.</li>
 <li><b>Armour Tread (added, kept):</b> tiles circulate round C2, L1 and L2; the peak flux falls by π (VTX-S3 {TR["vtx_s3_static"]:.0f}× → {TR["vtx_s3_tread"]:.1f}×), the shadow
  side radiates {pw(TR["sinks"][1]["W"])} per engine; +{t_(TR["added_kg"])} per engine.</li>
 <li><b>Dynamic Fiji:</b> a field-following lattice turned with a crown aligns to the field whatever its angle; a thermomagnetic Fiji cycle converts at most
  {100*DY["fiji_cycle"][0]["efficiency"]:.1f} % of its heat, and Fiji works below the radiator temperature. Fiji's role stays a temperature-scheduled one, not a moving one.</li></ul>
<h3>Mission-point budget</h3>
<p>{esc(BU["note"])} The static rows reproduce Section 11 exactly.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Candidate</th><th>Source</th><th>Cold parts</th><th>Photon + neutron heat</th><th>Leakage heat</th><th>Radiator ×</th><th>Better by</th></tr></thead><tbody>{bud}</tbody></table></div>
<p><b>A channel the earlier budgets left out:</b> the driver. At a target gain of 100 and a 50 % driver, recirculating {100*rc[0]["share"]:.0f} % of the fusion power
  rejects {x(dr["ratio"])} the drive share by itself; at the nominal gain 30 and a 30 % driver, {x(rc[1]["ratio_to_drive_share"])}. With it the hybrid stands at
  {x(dr["hybrid_with_driver"])}.</p>
<h3>What the fiction would have to supply</h3>
<p>Even with no leakage at all the best source leaves {x(rq["perfect_capture_ratio"])}; the source would have to be {x(rq["source_reduction"])} quieter, and the driver gain
  would have to approach {dr["gain_to_fit"]:,.0f}. Proposed for the author's decision, none applied:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Principle</th><th>Supplies</th><th>Nearest precedent</th><th>Status</th><th></th></tr></thead><tbody>{sp}</tbody></table></div>
<h3>The ignition sequence of the recommended hybrid</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>State</th><th>What happens</th><th>Takes</th><th>Bloom</th><th>Tread</th><th>Dynamo</th><th>Field</th><th>Fiji K</th><th>Burn</th></tr></thead><tbody>{seq}</tbody></table></div>
<h3>Failure modes</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th></th><th>Mechanism</th><th>Cause</th><th>Consequence</th><th>Visible</th></tr></thead><tbody>{fl}</tbody></table></div>
<h3>Integration plan (not built)</h3>
<p>{esc(R["integration"]["phase_f"])} {esc(R["integration"]["render"]["note"])}</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Assembly</th><th>Parts</th><th>Motion</th><th>Materials</th></tr></thead><tbody>{asm}</tbody></table></div>
<h3>The earlier ratios</h3>
<p>The audit keeps them apart: they answer different questions (source, geometry, thermal convention, capacity).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Study</th><th>Radiator ×</th><th>Configuration</th><th>Capacity</th></tr></thead><tbody>{led}</tbody></table></div>
<h3>Answers</h3>
<div class="scroll" tabindex="0"><table><tbody>{ans}</tbody></table></div>
<p class="meta">Audit: the engine and frame estimate ({A["mass"]["engines_and_frame_kg"]/1e6:.1f} kt) is not in the ship mass budget ({A["mass"]["protected_ship_kg"]/1e6:.1f} kt
  protected ship); the drawn pulse pods hold {st["pods_hold_pulses"]:.2f} nominal driver pulses. Evidence <code>references/evidence/vertex_dynamic.json</code>, input
  {esc(R["input_hash"])}.</p></section>"""


def adaptive_svgs(R):
    """Figure for Section 13: half-section of one engine with the canon field lines, the L4 carriage (canon and stowed) and the straightened rails."""
    A = R['audit']; C = R['carriages']; W = 560; H = 250
    sx = lambda x: 24+(-8.0-x)*13.6; sy = lambda r: H-26-r*15.0
    axis = f'<line class="axis" x1="16" x2="{W-8}" y1="{sy(0):.1f}" y2="{sy(0):.1f}"/>'
    sh = A['shield']; shield = f'<rect class="shield" x="{sx(sh["aft_x"]+2.2):.1f}" y="{sy(sh["radius_m"]):.1f}" width="{2.2*13.6:.1f}" height="{sh["radius_m"]*15:.1f}"/>'
    lines = ''.join('<polyline class="sl sv-l-info" fill="none" opacity="0.75" points="' + ' '.join(f'{sx(x):.1f},{sy(r):.1f}' for x, r in L[::3]) + '"/>'
                    for L in R['field_lines']['canon'])
    lon = A['cage']['longeron']; cage = '<polyline class="sl" fill="none" stroke="currentColor" opacity="0.55" points="' + ' '.join(f'{sx(x):.1f},{sy(r):.1f}' for x, r in lon) + '"/>'
    rl = C['rail']; rail = (f'<line class="sl sv-l-violet" stroke-width="3" x1="{sx(rl["from_x"]):.1f}" x2="{sx(rl["to_x"]):.1f}" y1="{sy(rl["radius_m"]):.1f}" '
                            f'y2="{sy(rl["radius_m"]):.1f}"><title>straightened rail at r {rl["radius_m"]:.2f} m</title></line>')
    coils = ''
    for c in A['coils']:
        coils += f'<circle class="coil" cx="{sx(c["x"]):.1f}" cy="{sy(c["r"]):.1f}" r="{c["cryostat"]*15:.1f}"><title>{esc(c["name"])}</title></circle>'
        coils += f'<text class="lbl" x="{sx(c["x"])-6:.1f}" y="{sy(c["r"]+c["cryostat"])-4:.1f}">{esc(c["name"])}</text>'
        if c['name'] in C['stow_stroke_m']:
            xs = c['x']+C['stow_stroke_m'][c['name']]
            coils += (f'<circle cx="{sx(xs):.1f}" cy="{sy(c["r"]):.1f}" r="{c["cryostat"]*15:.1f}" fill="none" stroke="currentColor" stroke-dasharray="3 3" opacity="0.6">'
                      f'<title>{esc(c["name"])} stowed</title></circle>'
                      f'<line class="sl sv-l-violet" x1="{sx(c["x"])-10:.1f}" x2="{sx(xs)+10:.1f}" y1="{sy(c["r"])+16:.1f}" y2="{sy(c["r"])+16:.1f}" marker-end="url(#ad-arrow)"/>')
    burn = f'<circle class="burn" cx="{sx(A["burn_x"]):.1f}" cy="{sy(0):.1f}" r="5"/><text class="lbl" x="{sx(A["burn_x"])-12:.1f}" y="{sy(0)+16:.1f}">burn</text>'
    leg = (f'<text class="ax sv-t-info" x="{W-236}" y="16">blue: field lines at the canon currents</text>'
           f'<text class="ax sv-t-violet" x="{W-236}" y="30">violet: L4 rail and its {C["stow_stroke_m"]["L4"]:.1f} m stow stroke</text>'
           f'<text class="ax" x="{W-236}" y="44">dashed: L4 stowed (cold, field down)</text>')
    defs = '<defs><marker id="ad-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor"/></marker></defs>'
    return (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H}" role="img" aria-label="Half-section of the engine with field lines and the L4 carriage">{defs}'
            f'<rect class="bg" width="{W}" height="{H}"/>{axis}{lines}{shield}{cage}{rail}{coils}{burn}{leg}</svg><figcaption>Half-section of one engine (axis at the bottom, '
            f'exhaust to the right). Field lines are traced from the coil currents (thin filaments); they are an engineering view, not objects. '
            f'The L4 loop slides forward on the straightened rail when the engine is cold and returns to its canon station before the field forms.</figcaption></figure>')


def adaptive_section(spec):
    """Section 13 of engineering/vertex/: Engine 1.8 adaptive architecture and 3D integration study, read from
    references/evidence/vertex_adaptive.json (`python3 src/wayfarer/vertex_adaptive.py --evidence`). Research and design only."""
    import json
    p = ROOT / 'references/evidence/vertex_adaptive.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); A = R['audit']; C = R['carriages']; AL = R['alignment']; PE = R['petals']; CO = R['concepts']; V = R['verdict']
    t_ = lambda v: f'{v/1e3:,.0f} t'
    pw = lambda v: f'{v/1e6:,.1f} MW' if abs(v) >= 1e6 else f'{v/1e3:,.1f} kW'
    dur = lambda v: '—' if v is None else (f'{v/86400:,.0f} d' if v >= 2*86400 else f'{v/3600:,.0f} h' if v >= 7200 else f'{v:,.0f} s')
    fam = ''.join(f'<tr><td><code>{esc(f["object"])}</code></td><td class="num">{f["parts"]}</td><td class="num">{f["tris"]:,}</td><td>{tag(f["status"])}</td>'
                  f'<td>{esc(", ".join(f["moves_with"]) or "—")}</td></tr>' for f in A['families'] if f['status'] != 'STATIC')
    car = ''.join(f'<tr><td>{esc(r["case"].replace("_", " ").lower())}</td><td class="num">{r["length_m"]:.1f} m</td><td class="num">{r["current_factor"]:.2f}×</td>'
                  f'<td class="num">{r["stored_moved_factor"]:.2f}×</td><td class="num">{r["coil_sky_factor"]:.3f}×</td><td class="num">{r["B_exit_T"]:.2f} T</td></tr>' for r in C['rows'])
    al = ''.join(f'<tr><td>{esc(r["name"])}</td><td class="num">{r["B_perp_T_per_mm"]*1e3:.3f} mT</td>'
                 + ''.join(f'<td class="num">{t*1e3:.3f} mrad · {f/1e3:,.2f} kN</td>' for t, f in zip(r['tilt_rad'], r['side_force_N'])) + '</tr>' for r in AL['rows'])
    pe = ''.join(f'<tr><td>{esc(r["case"].replace("_", " "))}</td><td class="num">{r["coil_sky_factor"]:.3f}×</td><td class="num">{r["current_factor"]:.2f}×</td>'
                 f'<td class="num">{r["joints"]:,.0f}</td>' + ''.join(f'<td class="num">{pw(j["radiator_W"])} · {dur(j["tau_s"])}</td>' for j in r['joint_rows'])
                 + f'<td class="num">{r["joint_ohm_needed"]:.1e} Ω</td></tr>' for r in PE['rows'])
    co = ''.join(f'<tr><td><code>{esc(r["id"])}</code> {esc(r["title"])}</td><td>{esc("; ".join(r["parts"]))}</td><td class="num">+{t_(r["added_kg"])}</td>'
                 f'<td class="num">+{t_(r["added_four_kg"])}</td><td class="num">{r["coil_sky_factor"]:.3f}×</td><td class="num">{r["joints"]:,.0f}</td>'
                 f'<td class="num">{r["moving_objects"]}</td><td>{esc(", ".join(r["speculative"]) or "none")}</td><td>{esc(r["visual"])}</td></tr>' for r in CO['rows'])
    SC = R['scores']
    sc = ''.join(f'<tr><td>{esc(c.replace("_", " "))}</td>' + ''.join(f'<td class="num">{SC["scores"][k][i]}</td>' for k in ('A', 'B', 'C', 'A_PLUS')) + '</tr>'
                 for i, c in enumerate(SC['criteria'])) + '<tr><td><b>total</b></td>' + ''.join(f'<td class="num"><b>{SC["totals"][k]}</b></td>' for k in ('A', 'B', 'C', 'A_PLUS')) + '</tr>'
    sq = ''.join(f'<tr><td>{s["n"]} · {esc(s["state"].replace("_", " ").lower())}</td><td><code>{esc(s["maps_to"])}</code></td><td class="num">{dur(s["duration_s"])}</td>'
                 f'<td>{esc(s["description"])}</td></tr>' for s in R['sequence']['states'])
    fa = ''.join(f'<tr><td><code>{esc(f["code"])}</code></td><td>{esc(f["subsystem"])}</td><td>{esc(f["cue"])}</td><td>{esc(f["response"])}</td></tr>' for f in R['sequence']['faults'])
    cs = ''.join(f'<tr><td>{esc(c["mechanism"])}</td><td>{esc(c["purpose"])}</td><td>{esc(c["problem"])}</td><td>{esc(c["benefit"])}</td><td>{esc(c["mass"])}</td>'
                 f'<td>{esc(c["when"])}</td><td>{esc(c["failures"])}</td></tr>' for c in R['consistency'])
    br = ''.join(f'<tr><td><code>{esc(b["id"])}</code></td><td class="num">{b["moving_objects_per_engine"]}</td><td class="num">+{b["draw_calls_added"]}</td>'
                 f'<td class="num">{b["pose_table_bytes"]/1e3:,.0f} kB</td></tr>' for b in R['browser']['rows'])
    pr = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(v)}</td></tr>' for k, v in R['sequence']['proposed_properties'].items())
    rm = ''.join(f'<tr><td class="num">{s["step"]}</td><td>{esc(s["what"])}</td><td class="meta">{esc("; ".join(s["files"]))}</td></tr>' for s in R['roadmap']['steps'])
    sp = V['speculative'][0]; B = next(r for r in PE['rows'] if r['case'] == 'B_INNER'); jB = B['joint_rows'][1]
    return f"""<section id="adaptive"><h2>13 · Adaptive engine architecture (Engine {esc(R["version"])}, 3D integration study)</h2>
<p class="lead">How could the engines visibly wake up before ignition, with every movement doing an engineering job? This study audits the built engine
  and costs four ways to make it mechanically adaptive. Recommended: <b>{esc(next(r["title"] for r in CO["rows"] if r["id"] == V["recommended"]))}</b>.
  {tag("RESEARCH")} Nothing is built or canon; the engine, its geometry and Sections 8–12 are unchanged.</p>
{adaptive_svgs(R)}
<h3>What the built engine allows today</h3>
<p>The engine is {A["parts"]} parts in {A["objects"]} objects ({A["tris"]:,} triangles), placed four times as linked collection instances, so anything inside it
  shows the same pose on every engine; per-engine motion needs per-engine objects in the cluster, as the {A["effects"]["objects"]} effect objects already are.
  {A["status_counts"]["NEEDS_SPLIT"]} merged object families hold parts that would move and must be split; none can move as it is. {esc(A["winding_note"])}.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Object family</th><th>Parts</th><th>Triangles</th><th>Status</th><th>Moves with</th></tr></thead><tbody>{fam}</tbody></table></div>
<h3>The L4 carriage</h3>
<p>{esc(C["rails"])}. Stowed, the engine is {next(r for r in C["rows"] if r["case"] == "STOWED")["length_m"]:.1f} m long instead of {A["envelope"]["length_m"]:.1f} m and the L4
  cantilever arm shrinks to {C["bending_arm_factor"]["L4"]:.0%}; the envelope radius does not change. Moving L4 aft of its canon station only costs current
  and stored energy, so the carriage has two stations: stowed (cold, field down) and canon.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>L4 position</th><th>Engine length</th><th>L4 current for the canon stop field</th><th>L4 stored energy</th><th>Coil sky</th><th>Field at L4</th></tr></thead><tbody>{car}</tbody></table></div>
<h3>Why alignment is a real job</h3>
<p>{esc(AL["note"])} Transverse field at the burn per millimetre of sideways offset, and the field tilt and side force (on {AL["thrust_N"]/1e6:.2f} MN per engine) for the three
  survey states:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Coil</th><th>per mm</th><th>{AL["offsets_m"][0]*1e3:g} mm</th><th>{AL["offsets_m"][1]*1e3:g} mm</th><th>{AL["offsets_m"][2]*1e3:g} mm</th></tr></thead><tbody>{al}</tbody></table></div>
<h3>Field petals need superconducting joints</h3>
<p>{esc(PE["note"])} Each turn needs a demountable joint at every petal boundary; at 10 nΩ the inner-loop petals alone would put {pw(jB["radiator_W"])} on the radiators
  and lose persistent current with a {dur(jB["tau_s"])} time constant. Persistent operation through a ten-day burn needs below {B["joint_ohm_needed"]:.1e} Ω per joint
  (<code>{esc(sp["id"])}</code>, proposed for the author's decision).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Petal case</th><th>Coil sky</th><th>Current</th><th>Joints</th><th>1 nΩ: radiator · decay</th><th>10 nΩ</th><th>100 nΩ</th><th>Persistent needs</th></tr></thead><tbody>{pe}</tbody></table></div>
<h3>Fiji</h3>
<p>{esc(R["fiji"]["rule"])} {esc(R["fiji"]["display"])}</p>
<h3>Four concepts</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Concept</th><th>Parts</th><th>Per engine</th><th>Four engines</th><th>Coil sky</th><th>SC joints</th><th>Moving objects per engine</th><th>Needs</th><th>Visual</th></tr></thead><tbody>{co}</tbody></table></div>
<p class="meta">{esc(CO["note"])} Margin {t_(A["mass"]["margin_kg"])} for four engines: A and A+ fit only without the ignition flywheel.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Criterion (1–5)</th><th>A</th><th>B</th><th>C</th><th>A+</th></tr></thead><tbody>{sc}</tbody></table></div>
<p class="meta">{esc(SC["basis"])}</p>
<h3>Nine states</h3>
<p>{esc(R["sequence"]["display_time"])}</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>State</th><th>Existing state</th><th>Takes</th><th>What happens</th></tr></thead><tbody>{sq}</tbody></table></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Fault</th><th>Subsystem</th><th>Visible cue</th><th>Response</th></tr></thead><tbody>{fa}</tbody></table></div>
<h3>Proposed controller properties</h3>
<p>Added beside the existing DRIVE_MANIFOLD_CTRL properties ({esc(", ".join(A["control"]["properties"]))}), which keep their meaning.</p>
<div class="scroll" tabindex="0"><table><tbody>{pr}</tbody></table></div>
<h3>Engineering consistency</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Mechanism</th><th>Purpose</th><th>Problem it addresses</th><th>Benefit</th><th>Mass</th><th>When it moves</th><th>Failures</th></tr></thead><tbody>{cs}</tbody></table></div>
<h3>Browser cost (estimates, measured only in Phase F)</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Concept</th><th>Moving objects per engine</th><th>Draw calls, four engines</th><th>Pose table</th></tr></thead><tbody>{br}</tbody></table></div>
<p class="meta">{esc(R["browser"]["caution"])} Field lines for one engine: {R["browser"]["field_line_bytes"]/1e3:.0f} kB. Viewer headroom {R["browser"]["viewer_headroom_bytes"]/1e3:,.0f} kB.</p>
<h3>Roadmap (needs the owner's go)</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th></th><th>Step</th><th>Files</th></tr></thead><tbody>{rm}</tbody></table></div>
<p class="meta">{esc(V["statement"])} Evidence <code>references/evidence/vertex_adaptive.json</code>, input {esc(R["input_hash"])}.</p></section>"""

def source_svgs(R):
    """Two inline figures for Section 11: per-case energy destinations (bars) and the photon share against ion temperature (lines),
    both read from the evidence."""
    cs = R['cases']; W = 560
    seg = [('photon_share', 'bad', 'photons'), ('neutron_share', 'warn', 'neutrons'), ('useful_share', 'good', 'useful exhaust'),
           ('rest', 'info', 'lost / recirculated')]
    rows = [(cid, c['brackets']['nominal']['best'] or c['brackets']['optimistic']['best'], 'nominal' if c['brackets']['nominal']['best'] else 'optimistic')
            for cid, c in cs.items()]
    rows = [r for r in rows if r[1]]
    bh = 22; H = 24+len(rows)*(bh+8)+28; x0 = 70; bw = W-x0-10; bars = ''
    for i, (cid, b, bn) in enumerate(rows):
        y = 20+i*(bh+8); x = x0; vals = dict(photon_share=b['photon_share'], neutron_share=b['neutron_share'], useful_share=max(b['useful_share'], 0.0))
        vals['rest'] = max(0.0, 1.0-sum(vals.values()))
        bars += f'<text class="ax" x="4" y="{y+15}">{esc(cid)}{"*" if bn == "optimistic" else ""}</text>'
        for k, cl, label in seg:
            w = vals[k]*bw
            bars += f'<rect class="sv-{cl}" x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bh}"><title>{esc(cid)} {esc(label)} {100*vals[k]:.1f} %</title></rect>'
            x += w
    leg = ''.join(f'<rect class="sv-{cl}" x="{x0+i*130}" y="{H-18}" width="10" height="10"/><text class="ax" x="{x0+i*130+14}" y="{H-9}">{esc(lab)}</text>'
                  for i, (_, cl, lab) in enumerate(seg))
    f1 = (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H}" role="img" aria-label="Where each source case\'s fusion energy goes">'
          f'<rect class="bg" width="{W}" height="{H}"/>{bars}{leg}</svg><figcaption>Where the fusion energy of each source case goes, as a share of fusion '
          f'power (best valid state, nominal bracket; * optimistic where no nominal state is valid). Neutron and photon heat land in the engine; the rest '
          f'is exhaust that the nozzle loses or the plant recirculates.</figcaption></figure>')
    Ts = sorted({r['Ti_keV'] for cid, c in cs.items() if cid != 'S0' for r in c['brackets']['optimistic']['scan']})
    if len(Ts) < 2:
        return f1
    H2 = 220; px0, px1, py0, py1 = 46, W-10, 10, H2-28
    lx = lambda T: px0+(math.log(T)-math.log(Ts[0]))/(math.log(Ts[-1])-math.log(Ts[0]))*(px1-px0)
    ly = lambda p: py1-(min(p, 0.6)/0.6)*(py1-py0)
    lines = ''; cols = ['info', 'good', 'accent', 'warn', 'bad', 'violet', 'radiator', 'muted']
    for i, (cid, c) in enumerate((k, v) for k, v in cs.items() if k != 'S0'):
        for bn, dash in (('optimistic', '4 3'), ('nominal', '')):
            pts = []
            for T in Ts:
                v = [r['photon_share'] for r in c['brackets'][bn]['scan'] if r['Ti_keV'] == T and r['valid']]
                if v:
                    pts.append((lx(T), ly(min(v))))
            if len(pts) > 1:
                lines += (f'<polyline class="sl sv-l-{cols[i % len(cols)]}" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"'
                          f'{f" stroke-dasharray=\"{dash}\"" if dash else ""}><title>{esc(cid)} {bn}</title></polyline>')
        lines += f'<text class="ax sv-t-{cols[i % len(cols)]}" x="{px1-40}" y="{py0+12+i*13}">{esc(cid)}</text>'
    grid = ''.join(f'<line class="axis" x1="{px0}" x2="{px1}" y1="{ly(p):.1f}" y2="{ly(p):.1f}"/><text class="ax" x="4" y="{ly(p)+4:.1f}">{100*p:.0f} %</text>'
                   for p in (0.0, 0.1, 0.2, 0.4, 0.6))
    tick = ''.join(f'<text class="ax" x="{lx(T)-10:.1f}" y="{H2-10}">{T:g}</text>' for T in Ts)
    f2 = (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H2}" role="img" aria-label="Photon share against ion temperature per case">'
          f'<rect class="bg" width="{W}" height="{H2}"/>{grid}{tick}{lines}</svg><figcaption>Least photon share of a valid state against ion temperature (keV, log '
          f'scale) per case; solid nominal, dashed optimistic. The SR-1 requirement at the mission point is below the bottom of the chart.</figcaption></figure>')
    return f1+f2


def source_section(spec):
    """Section 11 of engineering/vertex/: Engine 1.6B fusion radiation source and plasma-hardware interface, read from
    references/evidence/vertex_source.json (written by `python3 src/wayfarer/vertex_source.py --evidence`; tests/test_vertex_source.py fails when
    it is stale). Research only: the engine, its geometry and Sections 8-10 are unchanged."""
    import json
    p = ROOT / 'references/evidence/vertex_source.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); cs = R['cases']
    pct = lambda v, d=1: '—' if v is None else f'{100*v:,.{d}f} %'
    sci = lambda v: '—' if v is None else f'{v:.2g}'
    pw = lambda v: '—' if v is None else (f'{v/1e12:,.1f} TW' if abs(v) >= 1e12 else f'{v/1e9:,.2f} GW' if abs(v) >= 1e9 else f'{v/1e6:,.1f} MW')
    x = lambda v: '—' if v is None else (f'{v:,.0f}×' if abs(v) >= 10 else f'{v:,.2f}×')
    led = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(r["id"])}</code></td><td class="num">'
                  + (f'{x(r["ratio"][0])}–{x(r["ratio"][1])}' if isinstance(r['ratio'], list) else x(r['ratio']))
                  + (f'<br><span class="meta">recomputed {x(r["recomputed"])}</span>' if r.get('recomputed') else '')
                  + f'</td><td>{esc(r["configuration"])}</td><td>{esc(r["source"])}</td><td>{esc(r["geometry"])}</td><td>{esc(r["thermal"])}</td></tr>' for r in R['ledger']['rows'])
    def cell(b):
        if not b:
            return '<td class="meta">no valid state</td>'
        return (f'<td class="num">{pct(b["photon_share"])}<br><span class="meta">n {pct(b["neutron_share"])} · Ti {b["Ti_keV"]:g} / Te {b["Te_keV"]:.0f} keV'
                f' · aux {pct(b["aux_share"], 0)} · useful {pct(b["useful_share"], 0)} · {esc(b["mode"].lower())}</span></td>')
    src = ''.join(f'<tr><td><code>{esc(cid)}</code></td><td>{esc(c["name"])}</td>{cell(c["brackets"]["optimistic"]["best"])}{cell(c["brackets"]["nominal"]["best"])}'
                  f'<td class="num">{pct((c["brackets"]["nominal"]["radiative"] or c["brackets"]["optimistic"]["radiative"] or {}).get("photon_share"))}</td></tr>'
                  for cid, c in cs.items())
    fa = R['floor_audit']; ne = R['nonequilibrium']; trp = ne['trapping']; tg = ne['target']
    neq = ''.join(f'<tr><td><code>{esc(r["case"])}</code></td><td>{tag(r["state"])}</td><td class="num">{r["Te_over_Ti"]:.2f}</td>'
                  f'<td class="num">{sci(r["ntau_ei_m3s"])}</td><td class="num">{sci(r["ntau_E_m3s"]) if r["ntau_E_m3s"] is not None and r["ntau_E_m3s"] < 1e40 else "∞"}</td>'
                  f'<td class="num">{pct(r["aux_share"], 0)}</td><td class="meta">{esc(r["note"])}</td></tr>' for r in ne['rows'])
    I = R['interface']; G = R['geometry']; A = R['allocation']
    cap = ''.join(f'<tr><td>{esc(k)}</td><td class="num">{pct(v["aft"])}</td><td class="num">{pct(v["hardware"])}</td><td class="num">{pct(v["shield"])}</td></tr>'
                  for k, v in I['capture'].items())
    allow = ''.join(f'<tr><td>{esc(a["cls"].replace("_", " ").lower())}</td><td class="num">{a["T_K"]:,.0f} K</td><td class="num">{x(a["cost"])}</td>'
                    f'<td class="num">{pw(a["mission"]["allowed_W"])}</td><td class="num">{sci(a["demonstrator"]["allowed_share"])}</td>'
                    f'<td class="num">{sci(a["mission"]["allowed_share"])}</td></tr>' for a in I['allowable'])
    geo = ''.join(f'<tr><td class="num">{r["shift_m"]:+.0f} m</td><td class="num">{pct(r["coil_sky"])}</td><td class="num">{x(r["current_factor_L2"])}</td></tr>' for r in G['shifts'])
    comb = [r for r in R['combined']['rows'] if r.get('point') == 'mission' and r.get('shield') and r.get('bracket') in ('optimistic', 'nominal')]
    cb = ''.join(f'<tr><td><code>{esc(r["case"])}</code></td><td>{esc(r["bracket"])}</td><td class="num">{pw(r["Pf_W"])}</td><td class="num">{x(r["ratio"])}</td>'
                 f'<td class="num">{x(r["nonphoton_ratio"])}</td><td class="num">{x(r["neutron_alone_ratio"])}</td><td class="num">{sci(r["sr1_photon_only"])}</td>'
                 f'<td>{tag(r["sr1_status"])}</td></tr>' for r in comb)
    FE = R['feasibility']; th = FE['thresholds']
    counts = ''.join(f'<tr><td>{esc(p)}</td>' + ''.join(f'<td class="num">{v[1]:,} / {v[0]:,}</td>' for v in FE['counts'][p].values()) + '</tr>' for p in FE['counts'])
    N = R['neutrons']
    nr = ''.join(f'<tr><td><code>{esc(r["case"])}</code></td><td class="num">{sci(r["neutrons_per_s"])}</td><td class="num">{min(c["life_unshielded_s"] for c in r["coils"]):,.2f} s</td>'
                 f'<td class="num">{sci(max(c["attenuation_needed"] for c in r["coils"]))}</td><td class="num">{r["shield_mass_four_kg"]/1e3:,.0f} t</td>'
                 f'<td class="num">{r["mass_margin_kg"]/1e3:,.0f} t</td><td class="num">{x(r["shield_ratio"])}</td><td>{tag(r["status"])}</td></tr>' for r in N['rows'])
    MI = R['mission']; o = MI['operating_point']
    mr = ''.join(f'<tr><td><code>{esc(r["case"])}</code></td><td class="num">{pct(r.get("useful_share"), 0)}</td><td class="num">{pw(r.get("fusion_four_W"))}</td>'
                 f'<td class="num">{pw(r.get("wall_W"))}</td><td class="num">{(r.get("fuel_dhe3_kg") or 0)/1e3:,.0f} t</td>'
                 f'<td class="num">{sci(r.get("radiator_added_m2"))} m²</td><td>{tag(r["status"])}</td></tr>' for r in MI['rows'])
    se = ''.join(f'<tr><td>{esc(r["param"])}</td><td class="num">{sci(r["current"])}</td><td class="num">{sci(r["best_defensible"])}</td>'
                 f'<td class="num">{sci(r["required_alone"])}</td><td class="num">{x(r["gap_alone"]) if r["gap_alone"] else "—"}</td><td>{esc(r["literature"])}</td>'
                 f'<td>{esc(r["mechanisms"])}</td><td class="meta">{esc(r["confidence"])}</td></tr>' for r in R['sensitivity']['rows'])
    fu = ''.join(f'<tr><td>{esc(f["fuel"])}</td><td class="num">{pct(f["charged_share"])}</td><td class="num">{pct(f["neutron_share"])}</td>'
                 f'<td class="num">{pct(f["photon_over_fusion"]) if f["photon_over_fusion"] is not None else "—"}</td><td>{tag(f["evidence"])}</td>'
                 f'<td>{esc(f["availability"])}</td><td class="meta">{esc(f["note"])}</td></tr>' for f in R['fuels'])
    gates = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(g["id"])}</code></td><td>{esc(g["name"])}</td><td>{tag(g["status"])}</td>'
                    f'<td class="meta">{esc(g["note"])}</td></tr>' for g in R['gates'])
    ans = ''.join(f'<tr><td class="num">{a["q"]}</td><td>{esc(a["question"])}</td><td>{esc(a["answer"])}</td></tr>' for a in R['answers'])
    val = ''.join(f'<tr><td>{esc(v["case"])}</td><td class="num">{sci(v["rel_error"])}</td><td>{tag("INFO" if v["passes"] is None else "PASS" if v["passes"] else "FAIL")}</td>'
                  f'<td class="meta">{esc(v["note"])}</td></tr>' for v in R['validation']['rows'])
    bestN = th['photon']['nominal']; bestO = th['photon']['optimistic']
    sl = json.dumps(dict(axes=FE['axes'], slices=FE['slices']), separators=(',', ':'))
    vd = R['verdict']
    return f"""<section id="source"><h2>11 · Fusion radiation source and plasma–hardware interface (Engine {esc(R["version"])})</h2>
<p class="lead">Sections 8 to 10 found the engines need hundreds of times the radiator. Can a smarter D–³He burn shed less light, and can the nozzle keep the rest off the
  hardware? Seven source models, from spin-polarized fuel to hot ions and prompt product escape, bring the photon share down to {pct(bestN)} at best (nominal;
  {pct(bestO)} optimistic). At the mission's power the engines may put {pw(A["per_engine_W"])} each into their hardware. The neutrons alone are hundreds of times that,
  and the nozzle leaks thousands of times its allowance. {tag(vd["label"])} {tag("RESEARCH")} The visible engine, its geometry, the four independent engines
  and Sections 8–10 are unchanged; nothing here is canon.</p>
{source_svgs(R)}
<h3>What the earlier ratios measure</h3>
<p>{esc(R["ledger"]["note"])}</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Study</th><th>Radiator ×</th><th>Configuration</th><th>Source</th><th>Geometry</th><th>Thermal</th></tr></thead><tbody>{led}</tbody></table></div>
<h3>The source: seven models</h3>
<p>Every channel is separate: fusion by reaction, the charged products' share to ions and to electrons, channelled or escaping promptly, bremsstrahlung (with
  electron–electron and impurity terms), cyclotron emission in magnetized cases, prompt gammas, D–D and bred D–T neutrons, electron–ion and ion–ion exchange and
  auxiliary heating. The electron temperature comes from its own energy balance, or lower when the electrons lose the rest by transport. A state counts only if it
  still delivers {pct(spec["vertex_source"]["useful_floor"], 0)} of fusion power as useful exhaust.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Model</th><th>Optimistic</th><th>Nominal</th><th>Radiative only</th></tr></thead><tbody>{src}</tbody></table></div>
<ul class="plain">
 <li><b>The 1.6 floor revisited:</b> Engine 1.6's {pct(fa["released_1_6"])} counted four electrons per D–³He pair instead of three, which inflates
  bremsstrahlung by about a third. With the same levers it is {pct(fa["composition_fixed"])}. The Section 9 record stays as published.</li>
 <li><b>Reactivity:</b> above 100 keV the 1.5 and 1.6 models held D–D at its fit limit; integrated from the cross sections it is about twice as high at 200 keV,
  so hot burns make more neutrons than those sections showed.</li>
 <li><b>Hot ions cost power:</b> keeping Ti above Te means paying the exchange with auxiliary heating, which the plant must make from the exhaust. That is
  Rider's limit: the nominal brackets of S2–S6 have no valid state.</li>
 <li><b>Spin polarization</b> raises fusion by at most 1.5× at the same electron heating (S1); the D–D suppression it may bring is disputed.</li></ul>
<h3>Equilibrium and burn time</h3>
<p>In the dense target ({sci(tg["ne_m3"])} electrons per m³) electrons and ions trade energy in {pct(tg["ratio"])} of the {tg["burn_s"]*1e12:.0f} ps burn, so a hot-ion
  start relaxes at once. The coupled 1.6 burns, which include this, never fell below {pct(ne["coupled_min"])}. The target is also opaque to its own light (Compton depth
  {trp["compton_depth0"]:.0f}): trapped photons could hand at most {1/trp["photon_kept_lower"]:.1f}× of their energy back to the expanding plasma, while Comptonization
  (y ≈ {trp["kompaneets_y"]:,.0f}) pushes the other way. Which wins needs radiation hydrodynamics.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>State</th><th>Te/Ti</th><th>n τ<sub>ei</sub> (s/m³)</th><th>n τ<sub>E</sub> (s/m³)</th><th>Aux</th><th></th></tr></thead><tbody>{neq}</tbody></table></div>
<h3>The interface</h3>
<p>Engine 1.4's capture ledger (charged energy per closure), unchanged:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Closure</th><th>Leaves aft</th><th>Strikes hardware</th><th>Of which shield</th></tr></thead><tbody>{cap}</tbody></table></div>
<p>Working backwards: canon gives the drive {pct(spec["physics"]["operating_point"]["hot_share"], 0)} of the {pw(A["installed_W"])} radiator ({pw(A["drive_W"])}, {pw(A["per_engine_W"])}
  per engine); the rest carries EYE, Crown and the ship's machinery. With photons and neutrons at zero, the charged leakage each hardware class could take:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Class</th><th>Temperature</th><th>Radiator W per W</th><th>Allowed per engine</th><th>Share, demonstrator</th><th>Share, mission</th></tr></thead><tbody>{allow}</tbody></table></div>
<p>Engine 1.4's best closure leaks {pct(I["best_computed_leak"])}. No published experiment or model has measured a fusion-product plume leaking at these
  levels; laboratory magnetic nozzles detach within metres and run well below unit efficiency.</p>
<p>Light is harder still. The magnets that surround the burn take {pct(G["coil_sky"])} of its sky by themselves, and shading them puts the shade in the same sky.
  Moving the burn aft lowers that share, but the coil current for the same field rises fast:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Burn shift</th><th>Coil sky</th><th>L2 current ×</th></tr></thead><tbody>{geo}</tbody></table></div>
<h3>Combined budget at the mission point</h3>
<p>Each case runs at the fusion power that gives the B01 jet ({pw(o["jet_W"])}, {o["thrust_N"]/1e6:.1f} MN, v<sub>e</sub> {o["ve_m_s"]/1e3:,.0f} km/s, {o["duration_d"]:.1f} days per
  burn): less useful energy means more fusion power, not less thrust. Cold parts are shaded behind a 1300 K tungsten liner.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Bracket</th><th>Fusion / engine</th><th>Radiator ×</th><th>Without photons</th><th>Neutrons alone</th><th>SR-1 (photons only)</th><th>SR-1</th></tr></thead><tbody>{cb}</tbody></table></div>
<h3>Closure map</h3>
<p>Every combination of photon share, neutron share, photon deposition, leakage, cryogenic share, radiator capacity and power level, classed by the weakest evidence
  behind it. Closing combinations / all combinations:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Power</th>{"".join(f"<th>{esc(c.replace('_', ' ').lower())}</th>" for c in FE["counts"]["mission"])}</tr></thead><tbody>{counts}</tbody></table></div>
<div class="panel" id="src-map"><h4>Explore a slice</h4>
 <p class="meta">Radiator multiple of the drive share for photon share (rows) × photon deposition in hardware (columns). Green closes.</p>
 <p><label>Power <select data-k="0"><option>mission</option><option>demonstrator</option></select></label>
  <label>Neutrons <select data-k="2"><option value="0.01">1 %</option><option value="0.0001">0.01 %</option></select></label>
  <label>Leakage <select data-k="4"><option value="0.183">18.3 % (1.4)</option><option value="0.01">1 %</option><option value="0.0001">0.01 %</option><option value="1e-06">0.0001 %</option></select></label>
  <label>Cryogenic share <select data-k="5"><option value="0.2">20 %</option><option value="0">0</option></select></label>
  <label>Radiator <select data-k="6"><option value="1">as built</option><option value="10">10× (not permitted)</option></select></label></p>
 <div class="scroll" tabindex="0"><table class="srcmap"><tbody></tbody></table></div></div>
<script type="application/json" id="src-map-data">{sl.replace("</", "<\\/")}</script>
<script>(function(){{var d=JSON.parse(document.getElementById('src-map-data').textContent),box=document.getElementById('src-map'),tb=box.querySelector('tbody'),
sel=box.querySelectorAll('select');function f(v){{return v>=100?Math.round(v).toLocaleString('en')+'×':v>=1?v.toFixed(1)+'×':v.toFixed(2)+'×';}}
function p(v){{return v>=0.01?(100*v).toFixed(0)+' %':(100*v).toPrecision(1)+' %';}}
function draw(){{var k={{}};sel.forEach(function(s){{k[s.dataset.k]=s.value;}});var cols=d.axes.deposition,h='<tr><th>photons ↓ / deposition →</th>'+cols.map(function(c){{return '<th>'+p(c)+'</th>';}}).join('')+'</tr>';
d.axes.photon.forEach(function(ph){{h+='<tr><th>'+p(ph)+'</th>';cols.forEach(function(dp){{var r=d.slices.find(function(s){{return s[0]===k[0]&&s[1]===ph&&s[3]===dp&&String(s[2])===String(Number(k[2]))&&String(s[4])===String(Number(k[4]))&&String(s[5])===String(Number(k[5]))&&String(s[6])===String(Number(k[6]));}});
h+=r?'<td class="num '+(r[7]<=1?'ok':'no')+'" title="'+r[8]+'">'+f(r[7])+'</td>':'<td>—</td>';}});h+='</tr>';}});tb.innerHTML=h;}}
sel.forEach(function(s){{s.addEventListener('change',draw);}});draw();}})();</script>
<h3>Neutrons</h3>
<p>{esc(N["note"])} Over the mission's four burns:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Neutrons/s (4 engines)</th><th>Nearest REBCO life, unshielded</th><th>Attenuation needed</th><th>Wrap shields</th><th>Mass margin</th><th>Shield heat ×</th><th></th></tr></thead><tbody>{nr}</tbody></table></div>
<h3>Mission check</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Useful share</th><th>Fusion, 4 engines</th><th>Recirculating</th><th>D–³He, 4 burns</th><th>Radiator to add</th><th></th></tr></thead><tbody>{mr}</tbody></table></div>
<p class="meta">{esc(MI["note"])}</p>
<h3>Sensitivity</h3>
<p>The value each parameter would need if every other load were zero, against the best defensible value:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Parameter</th><th>Now</th><th>Best defensible</th><th>Needed alone</th><th>Gap</th><th>Literature</th><th>Mechanisms</th><th>Confidence</th></tr></thead><tbody>{se}</tbody></table></div>
<h3>Other fuels (comparison only)</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Fuel</th><th>Charged</th><th>Neutrons</th><th>Photons / fusion</th><th>Evidence</th><th>Availability</th><th></th></tr></thead><tbody>{fu}</tbody></table></div>
<p class="meta">D–³He stays the working fuel; the others are not authorized replacements.</p>
<h3>Validation</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Check</th><th>Error</th><th></th><th></th></tr></thead><tbody>{val}</tbody></table></div>
<h3>Gates and verdict</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Gate</th><th></th><th>Status</th><th>Result</th></tr></thead><tbody>{gates}</tbody></table></div>
<h3>The owner's ten questions</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>#</th><th>Question</th><th>Answer</th></tr></thead><tbody>{ans}</tbody></table></div>
<p class="meta">Evidence file <code>references/evidence/vertex_source.json</code> (input hash <code>{esc(R["input_hash"])}</code>, baseline {esc(R["baseline_commit"])}), written by
  <code>python3 src/wayfarer/vertex_source.py --evidence</code> in {R["cost"]["seconds"]:.1f} s.</p>
</section>"""


def fiji_a_svg(R, spec):
    """Inline figure: the FG-0..FG-5 Fiji cells in the engine's (x, r) half-plane with the coil cryostats, shield and burn point."""
    import vertex_engine as ve
    import vertex_structure as vs
    st = ve.stations(spec); cs = vs.coils(spec)
    x0, x1, h = -34.0, -8.0, 12.0; W = 560; H = h*W/(x1-x0)
    X = lambda x: (x-x0)/(x1-x0)*W; Y = lambda r: H-8-r*(H-8)/h
    cells = ''; lab = ''
    for k, g in R['geometries'].items():
        cl = f'fiji g{k[-1]}'
        cells += ''.join(f'<rect class="{cl}" x="{X(q["x0"]):.1f}" y="{Y(q["r1"]):.1f}" width="{X(q["x1"])-X(q["x0"]):.1f}" height="{Y(q["r0"])-Y(q["r1"]):.1f}"/>'
                         for q in g['cells'])
        if k == 'FG-0':
            continue
        c = max(g['cells'], key=lambda q: q['r1'])
        lab += f'<text class="lbl" x="{X(c["x0"]):.1f}" y="{Y(c["r1"])-3:.1f}">{esc("FG-0/1" if k == "FG-1" else k)}</text>'
    coils = ''.join(f'<circle class="coil" cx="{X(c["x"]):.1f}" cy="{Y(c["r"]):.1f}" r="{c["cryostat"]*W/(x1-x0):.1f}"/>' for c in cs)
    shield = (f'<polygon class="shield" points="{X(st["shield_fwd"]):.1f},{Y(4.4):.1f} {X(st["shield_aft"]):.1f},{Y(5.4):.1f} '
              f'{X(st["shield_aft"]):.1f},{Y(0):.1f} {X(st["shield_fwd"]):.1f},{Y(0):.1f}"/>')
    return (f'<figure><svg class="figure-svg field" viewBox="0 0 {W} {H:.0f}" role="img" aria-label="Fiji geometries FG-0 to FG-5">'
            f'<rect class="bg" width="{W}" height="{H:.0f}"/>{shield}{coils}{cells}{lab}'
            f'<circle class="burn" cx="{X(st["burn"]):.1f}" cy="{Y(0):.1f}" r="4"/>'
            f'<text class="ax" x="6" y="14">aft (exit)</text><text class="ax" x="{W-60}" y="14">shield</text></svg>'
            f'<figcaption>The six Fiji geometries in one engine\'s (x, r) half-plane, axis at the bottom, burn point (dot), coil cryostats (circles), '
            f'shadow shield (grey). Each rectangle is one ring cell of the solver. FG-0 (0.2 m) and FG-1 (0.5 m) sit inboard of every coil; FG-3 '
            f'blocks take the places of C1 and C2, which FG-3 removes. Research geometry only: '
            f'the visible engine is unchanged.</figcaption></figure>')


def fiji_a_section(spec):
    """Section 10 of engineering/vertex/: Engine 1.6A Fiji material limits and magnetic architecture, read from
    references/evidence/vertex_fiji_a.json (written by `python3 src/wayfarer/vertex_fiji_a.py --evidence`; tests/test_vertex_fiji_a.py fails
    when it is stale). Research only: the engine, its geometry and the Section 9 record are unchanged."""
    import json
    p = ROOT / 'references/evidence/vertex_fiji_a.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); c = spec['vertex_fiji_a']; A = R['answers']; rec = R['reconciliation']; by = {r['id']: r for r in R['matrix']}
    pct = lambda v, d=1: '—' if v is None else f'{100*v:,.{d}f} %'
    gw = lambda v: '—' if v is None else (f'{v/1e12:,.2f} TW' if abs(v) >= 1e12 else f'{v/1e9:,.1f} GW' if abs(v) >= 1e9 else f'{v/1e6:,.1f} MW')
    sci = lambda v: '—' if v is None else f'{v:.2g}'
    x = lambda v: f'{v:,.0f}×' if abs(v) >= 10 else f'{v:,.2f}×' if abs(v) >= 0.01 else f'{v:.1e}×'
    aud = ''.join(f'<tr><td class="num">{a["q"]}</td><td>{esc(a["question"])}</td><td>{esc(a["answer"])}</td><td>{tag(a["evidence"])}</td></tr>' for a in R['audit'])
    mats = ''.join(f'<tr><td><code>{esc(m["id"])}</code></td><td class="num">{m["mu0_Ms_T"]:g} T</td><td class="num">{m["bohr_per_atom"]:.1f}</td>'
                   f'<td>{tag(m["status"])}</td><td>{esc(m["note"])}</td></tr>' for m in R['materials']['rows'])
    val = ''.join(f'<tr><td>{esc(v["case"])}</td><td class="num">{sci(v["rel_error"])}</td><td>{tag("PASS" if v["passes"] else "FAIL")}</td>'
                  f'<td class="meta">{esc(v["note"])}</td></tr>' for v in R['validation']['rows'])
    conv = ''.join(f'<tr><td>{esc(k)}</td>' + ''.join(f'<td class="num">{r["G"]:.4f}<br><span class="meta">{r["n_cells"]} cells</span></td>' for r in rows) + '</tr>'
                   for k, rows in R['convergence'].items())
    geo = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(g["name"])}</td><td class="num">{g["volume_m3"]:,.0f} m³</td><td class="num">{g["mass_kg"]/1e3:,.0f} t</td>'
                  f'<td class="num">{g["nearest_m"]:.1f} m</td><td>{"yes" if g["line_of_sight"] else "no"}</td></tr>' for k, g in R['geometries'].items())
    mx = ''
    for r in R['matrix']:
        gt = r['gates']
        mx += (f'<tr><td style="white-space:nowrap"><code>{esc(r["id"])}</code></td><td class="num">{r["B_fiji_burn_T"]*1e3:+,.0f} mT<br><span class="meta">{pct(r["share_of_stop"])}</span></td>'
               f'<td class="num">{max(r["reverse_field_T"], 0):.1f} T</td><td class="num">{r["stress_max_Pa"]/1e6:,.0f} MPa</td><td class="num">{pct(r["collapse"]["dI_share"])}</td>'
               f'<td class="num">{r["mass_four_kg"]/1e3:,.0f} t</td><td class="num">{x(r["ratio_low"])}</td>'
               f'<td>{tag(gt["magnetic"])}</td><td>{tag(gt["radiation_survival"])}</td><td>{tag(gt["thermal_closure"])}</td><td>{tag(gt["mission"])}</td></tr>')
    ex = ''.join(f'<tr><td><code>{esc(k)}</code></td><td class="num">{pct(e["fiji_sky"])}</td><td class="num">{pct(e["new_sky"])}</td>'
                 f'<td class="num">{gw(e["brackets"]["low"]["fiji_photon_W"])}</td><td class="num">{sci(e["peak_photon_W_m2"])}</td>'
                 f'<td class="num">{x(e["face_shortfall"]) if e["face_shortfall"] else "—"}</td><td class="num">{x(e["volumetric_shortfall"]) if e["volumetric_shortfall"] else "—"}</td>'
                 f'<td class="num">{x(e["brackets"]["low"]["ratio"])} / {x(e["brackets"]["low"]["ratio_armour"])}</td><td class="num">{x(e["brackets"]["high"]["ratio"])}</td></tr>'
                 for k, e in R['exposure'].items())
    req = ''.join(f'<tr><td><code>{esc(k)}</code></td><td class="num">{v["T_per_T"]:.4f}</td><td class="num">{v["mu0Ms_useful_T"]:,.1f} T</td>'
                  f'<td class="num">{v["mu0Ms_equal_T"]:,.0f} T</td><td class="num">{v["mu0Ms_canon_T"]:,.0f} T</td></tr>' for k, v in A['required'].items())
    nn = R['neutrons']
    nr = ''.join(f'<tr><td>{esc(r["coil"])}</td><td class="num">{r["distance_m"]:.2f}</td><td class="num">{sci(r["flux_n_m2s"])}</td>'
                 f'<td class="num">{sci(min(r["burn_fluence_n_m2"]))}–{sci(max(r["burn_fluence_n_m2"]))}</td><td class="num">{min(r["dpa"]):,.0f}–{max(r["dpa"]):,.0f}</td>'
                 f'<td class="num">{min(r["lifetime_s"]):,.0f}–{max(r["lifetime_s"]):,.0f} s</td></tr>' for r in nn['rows'])
    mit = ''.join(f'<li>{esc(m["measure"])}' + (f' for {esc(m["coil"])}' if m.get('coil') and 'thickness_m' in m else '') +
                  (f': λ {m["removal_length_m"]:g} m → {m["thickness_m"]:.1f} m, {m["mass_kg"]/1e3:,.0f} t, {gw(m["heat_W"])} into the shield, coil current ×{m["current_factor"]:.2f}' if 'thickness_m' in m else
                   f': flux ×{m["flux_factor"]:.2f} ({esc(m["note"])})' if 'flux_factor' in m else f': {esc(m.get("note", ""))}' if m.get('note') else '') + '</li>'
                  for m in nn['mitigations'])
    gates = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(g["id"])}</code></td><td>{esc(g["name"])}</td><td>{tag(g["status"])}</td>'
                    + (f'<td class="meta">{len(g["passing"])} of {len(R["matrix"])} rows' + (f' ({esc(", ".join(g["passing"][:4]))}{"…" if len(g["passing"]) > 4 else ""})' if g['passing'] else '')
                       if g['id'] in ('G-MAG', 'G-SURV', 'G-THERM', 'G-MISSION') else f'<td class="meta">{esc(g.get("note", "whole study"))}') + '</td></tr>' for g in R['gates'])
    interp = ''.join(f'<tr><td><code>{esc(i["id"])}</code></td><td>{esc(i["reading"])}</td><td>{esc(i["verdict"])}</td></tr>' for i in rec['interpretations'])
    recs = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(r["id"])}</code></td><td>{tag(r["decision"])}</td><td>{esc(r["action"])}</td>'
                   f'<td class="meta">{esc(r.get("finding", "") or "; ".join(ch["range"] for ch in r.get("changes", [])))}</td></tr>' for r in R['rec'])
    f3 = R['fg3']; fg0 = by['FG-0/FM-2/ORIENTED']; fg2 = by['FG-2/FM-2/ORIENTED']; fg2s = by['FG-2/FM-2/SEEDED']; fg5 = by['FG-5/FM-2/ORIENTED']
    return f"""<section id="fiji-a"><h2>10 · Fiji material limits and magnetic architecture (Engine {esc(R["version"])})</h2>
<p class="lead">Section 9 held Fiji at about 3.5 T in thin liners and found it adds millitesla. Was that the material or the geometry? Here a validated field solver
  tries six Fiji geometries with four polarizations, from today's best magnet (2.45 T) to an extreme speculative 10 T. The answer: geometry dominated. An open shell
  close to the burn gives {x(A["fg2_over_fg0"])} the liner's field, and at 3.5 T it adds {pct(fg2["share_of_stop"], 0)} of the field that stops the plasma.
  But it only works with a fixed orientation the one Fiji property does not provide, and nothing in sight of the burn survives its light.
  {tag("RESEARCH")} The visible engine, its geometry, the four independent engines and the Section 9 record are unchanged; nothing here is canon.</p>
{fiji_a_svg(R, spec)}
<h3>Audit of Engine 1.6</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>#</th><th>Question</th><th>Answer</th><th>Evidence</th></tr></thead><tbody>{aud}</tbody></table></div>
<h3>Material cases</h3>
<p>Every case keeps the canon temperature shape (activation {spec["vertex_fiji"]["T_activation_K"]:g} K, saturation {spec["vertex_fiji"]["T_saturation_K"]:g} K, collapse
  {spec["vertex_fiji"]["T_quench_K"]:g} K); only the size of the magnetization changes. At Fiji's iron-like density one Bohr magneton per atom is
  {R["materials"]["tesla_per_bohr"]:.2f} T. Aligning every electron would give {R["materials"]["formal_bound_T"]:.0f} T, which atomic structure forbids.
  No case is claimed to exist and none is proposed as canon.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>μ₀M<sub>s</sub></th><th>μ<sub>B</sub> per atom</th><th>Status</th><th>Where it stands</th></tr></thead><tbody>{mats}</tbody></table></div>
<h3>What the canon law can mean</h3>
<p>The Fiji workbook's B<sub>eff</sub> = B<sub>seed</sub>·A<sub>B</sub>(T) gives {rec["canon_B_T"]:.0f} T at 1000 K ({rec["canon_max_T"]:.0f} T at saturation). Three readings:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Reading</th><th>Meaning</th><th>Verdict</th></tr></thead><tbody>{interp}</tbody></table></div>
<p>{tag("REDUCED_MODEL")} Successor law, kept beside the canon law rather than replacing it: <code>{esc(rec["successor"]["law"])}</code>. {esc(rec["successor"]["A_sys"])}.
  {esc(rec["status_150T"]["verdict"])}</p>
<h3>Solver and validation</h3>
<p>{esc(R["solver"]["chosen"])} Tools evaluated first: {esc("; ".join(f'{t["tool"]} ({t["status"]})' for t in R["solver"]["evaluated"]))}.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Relative error</th><th>Result</th><th>Note</th></tr></thead><tbody>{val}</tbody></table></div>
<p class="meta">Convergence (geometry factor G at the burn, tesla per tesla of μ₀M<sub>s</sub>) at 0.5, 0.25 and 0.125 m cells:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Geometry</th><th>0.5 m</th><th>0.25 m</th><th>0.125 m</th></tr></thead><tbody>{conv}</tbody></table></div>
<h3>Geometries</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>ID</th><th>Geometry</th><th>Volume / engine</th><th>Mass / engine</th><th>Nearest to burn</th><th>In sight of burn</th></tr></thead><tbody>{geo}</tbody></table></div>
<p>Two constitutive modes. <b>Seeded</b>: Fiji magnetizes along the local field, as its one property says. Placed beside the axis it pulls flux away from the
  burn ({fg2s["B_fiji_burn_T"]*1e3:+,.0f} mT for FG-2 at 3.5 T), because a dipole seen from more than 54.7° off its axis opposes the field there. Only the cones
  toward the shield and the nozzle, which must stay open, would help. <b>Oriented</b>: a fixed easy axis, which adds field
  ({fg2["B_fiji_burn_T"]*1e3:+,.0f} mT for FG-2 at 3.5 T) but sees reverse fields up to {fg2["reverse_field_T"]:.1f} T from the coils and its own
  demagnetization. Holding that needs coercivity at 1000 K, and no known hard magnet keeps any there: Nd₂Fe₁₄B, FePt and SmCo₅ lose their order near 590, 750 and 1020 K.
  That would be a second extraordinary property, so oriented rows are marked {tag("SPECULATIVE")}.</p>
<p>FG-3 (Fiji replaces the closure coils C1 and C2, loops scaled to ×{f3["alpha"]:.2f}) needs μ₀M = {f3["mu0M_T"]:.1f} T in its 1.0 and 1.5 m blocks to give the stop field
  and the shield null. That is more than every case at 1000 K, so FG-3 does not close. Seeded FG-3 cannot make the null at all.</p>
<p class="meta">Matrix: Fiji field at the burn (share of the {by["FG-0/FM-1/SEEDED"]["B_coil_burn_T"]:.2f} T stop field), the reverse field an oriented magnet must resist,
  peak stress, coil-current jump if Fiji collapses (flux conservation), added mass for four engines, radiator ratio (low bracket; 1.5: 854×) and the gates.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Row</th><th>Fiji at burn</th><th>Reverse field</th><th>Stress</th><th>Collapse ΔI</th><th>Mass ×4</th><th>Radiator</th><th>Magnetic</th><th>Survival</th><th>Thermal</th><th>Mission</th></tr></thead><tbody>{mx}</tbody></table></div>
<p>The μ₀M<sub>s</sub> each oriented geometry would need for a useful 10 % of the stop field, for an equal field, and for the canon field:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Geometry</th><th>T per T</th><th>Useful (10 %)</th><th>Equal</th><th>Canon</th></tr></thead><tbody>{req}</tbody></table></div>
<h3>Heat and radiation</h3>
<p>{tag("REDUCED_MODEL")} A ray screen from the burn on the 1.5 hardware. Fiji in sight of the burn absorbs every photon that reaches it, at 1000 K, lifted to the
  1800 K radiator. It shades cold coils, which helps in the full-absorption bracket, but its own heat dominates the low bracket. Tungsten in front (1300 K) costs less than
  Fiji at 1000 K, so 1.6's finding holds. The face flux is thousands of times what a cooled face can carry. Only FG-5, hidden in the shield's shadow, survives, and it
  adds {pct(fg5["share_of_stop"])} at 3.5 T (oriented).</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Geometry</th><th>Sky taken</th><th>New sky</th><th>Photon heat / engine</th><th>Face W/m²</th><th>Face vs limit</th><th>Neutron heat vs cooling</th><th>Radiator low / with W</th><th>Radiator high</th></tr></thead><tbody>{ex}</tbody></table></div>
<p class="meta">Thermal feedback: photon and neutron heat do not depend on M, so the only loop is hysteresis loss rising with M; its gain is below
  {max(r["feedback"]["loop_gain"] for r in R["matrix"]):.3f} in every row, with no runaway. Heating from 1000 K to saturation raises the field by
  {pct(fg0["feedback"]["field_gain_to_saturation"], 0)}. After a cool-down the cooling branch keeps it {pct(fg0["feedback"]["cooling_branch_ratio"]-1, 0)} higher (hysteresis).
  A collapse (quench or strain) hands the flux back to the coils within {fg0["feedback"]["response_s"]:g} s.</p>
<h3>REBCO neutron damage {tag("OPEN")}</h3>
<p>{tag("LITERATURE_RANGE")} {esc(nn["spectrum"])}: {sci(nn["neutrons_per_s"])} neutrons/s per engine. {esc(nn["limits"]["note"])} {esc(nn["separation"])}.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Coil</th><th>Distance (m)</th><th>n/m²/s</th><th>Burn fluence</th><th>dpa (estimate)</th><th>To limit</th></tr></thead><tbody>{nr}</tbody></table></div>
<ul>{mit}</ul>
<h3>Gates</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Gate</th><th>Question</th><th>Status</th><th>Rows passing</th></tr></thead><tbody>{gates}</tbody></table></div>
<h3>Owner decisions applied</h3>
<p class="meta">Prepared workbook changes are listed in the evidence file with their cells and current contents. None has been written.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Item</th><th>Decision</th><th>Action</th><th>Finding / cells</th></tr></thead><tbody>{recs}</tbody></table></div>
</section>"""

def fiji_crown_section(spec):
    """engineering/vertex/ section 0 when the Distributed Fiji Crown is linked (FDA Phase VI): the five layers, the three configurations, the
    gaps and the FDA history, every number from data/architecture/fiji_crown.json (the one mass owner)."""
    import json
    if spec.get('propulsion_representation', {}).get('active') != 'DISTRIBUTED_FIJI_CROWN':
        return ''
    D = json.loads((ROOT / spec['fiji_crown']['configurations']).read_text()); C = D['configurations']; R = D['radiation']
    t = lambda v: '—' if v is None else f'{v:,.0f} t'
    rows = ''.join(f'<tr><td>{esc(c["label"] if "label" in c else n)}</td><td>{tag(c["track"])}</td><td class="num">{t(c["district_t"])}</td>'
                   f'<td class="num">{t(c["ship"]["departure_t"])}</td><td class="num">{t(c["ship"]["fortress_t"])}</td><td class="num">{c["design_accel_g"]:g} g</td>'
                   f'<td class="num">{c["ship"]["thrust_MN"]:,.1f} MN</td><td class="num">{c["verdicts"]["four_burn_v_c"]:.4f} c</td>'
                   f'<td class="num">{c["ship"]["hot_T_needed_K"]:,.0f} K</td></tr>' for n, c in C.items())
    trs = ''.join(f'<tr><td><code>{esc(r["id"])}</code> {esc(r["name"])}</td><td>{esc(r["research"])}</td><td>{esc(r["fictional"])}</td><td>{esc(r["register"])}</td></tr>'
                  for r in D['technology_requirements'])
    regs = ''.join(f'<li><code>{esc(r["id"])}</code> {esc(r["action"])}: {esc(r.get("text") or r.get("reason", ""))}</li>' for r in D['register_revisions'])
    fp = C['FICTIONAL_PRODUCTION']; need = fp['needed']
    hist = [('I', 'Acceleration costs on WSI-1.1, 0.136-1.5 g'), ('II', '61 kt / 764 m full-closure ship (research, not selected)'),
            ('III', 'Compact concepts A Crown Core, B Integrated Barrel, C Open Lattice Crown'), ('IV', 'Concept D Distributed Fiji Crown'),
            ('V', 'D2 open technological treatment, hub, maintenance route, blade roots R1-R3'),
            ('VI', 'D2 + R3 production candidate in the pipeline (this page)')]
    hl = ''.join(f'<li><b>Phase {p}</b> {esc(x)}</li>' for p, x in hist)
    return f"""<section id="fiji-crown"><h2>0 · Distributed Fiji Crown (FDA Phase VI candidate)</h2>
<p>Four self-contained Fiji engines in the cluster positions, one hub, no plasma manifold. {tag("PROTOTYPE")} geometry, Track F, waiting
 for owner approval; the released WSI-1.1 ledger is unchanged.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Configuration</th><th>Track</th><th>District</th><th>Departure</th><th>FORTRESS</th>
<th>Design</th><th>Thrust</th><th>Four burns</th><th>HOT needed</th></tr></thead><tbody>{rows}</tbody></table></div>
<details><summary>Five layers: science, research, gap, IGNITION technology, Wayfarer</summary>
<ol><li><b>Scientific foundation.</b> D-He3 fusion, P = F·ve/2, the rocket equation, σT⁴, the virial bound on field cages; photons and neutrons stop only in matter.</li>
<li><b>Engineering research.</b> The calculated district is {t(C["ENGINEERING_REFERENCE"]["district_t"])}; with it the ship reaches {C["ENGINEERING_REFERENCE"]["verdicts"]["four_burn_v_c"]:.4f} c on four burns.</li>
<li><b>Technological gap.</b> 0.016 c four-burn full return does not close at fixed tanks: {fp["verdicts"]["four_burn_v_c"]:.4f} c at 1,100 t. Closing needs
 FORTRESS ≤ {need["fortress_at_wsi_t"]:,.0f} t at WSI-1.1 or ve {need["ve_Mm_s"]:.2f} Mm/s. Radiation reaching machinery is 1,843× the budget.
 The curtain's {R["intercepted_TW"]:.2f} TW leaves as exhaust ({R["replenishment_kg_s"]:.2f} kg/s, {100*R["curtain_share_of_exhaust_flow"]:.0f} % of the flow), but its energy must
 leave the layer ~10⁶× faster than its mass, and its gas pressure ({R["gas_pressure_GPa_at_1eV"]:.0f} GPa) exceeds the magnetic pressure ({R["magnetic_pressure_GPa"]:.1f} GPa).</li>
<li><b>IGNITION technology.</b> The declared advances, each a named requirement:</li></ol>
<div class="scroll" tabindex="0"><table><thead><tr><th>Requirement</th><th>Research</th><th>Fictional</th><th>Register</th></tr></thead><tbody>{trs}</tbody></table></div>
<ol start="5"><li><b>Wayfarer implementation.</b> <code>WF_FIJI_ENGINE</code> ×4 in <code>WF_PROPULSION_CLUSTER</code>, hub banks, cradles, MRU rail extension and the R3 25 m chamfer
 of each HOT blade (92.7 % of the cell area kept; not globally fail-safe).</li></ol></details>
<details><summary>Proposed register revisions (not applied)</summary><ul>{regs}</ul></details>
<details><summary>FDA history</summary><ul>{hl}</ul><p class="meta">Concepts A, B, C and the Phase II ship stay research in lab/studies/fiji-drive-architecture.</p></details></section>"""


def fiji_section(spec):
    """Section 9 of engineering/vertex/: Engine 1.6 Fiji-assisted advanced fusion and nanomaterials, read from
    references/evidence/vertex_fiji.json (written by `python3 src/wayfarer/vertex_fiji.py --evidence`; tests/test_vertex_fiji.py fails when
    it is stale against the inputs). Research only: nothing here changes the engine."""
    import json
    p = ROOT / 'references/evidence/vertex_fiji.json'
    if not p.exists():
        return ''
    R = json.loads(p.read_text()); F = R['field']; A = R['assembly']; B = R['rebco']; U = R['fusion']; c = spec['vertex_fiji']
    pct = lambda v, d=1: '—' if v is None else f'{100*v:,.{d}f} %'
    gw = lambda v: '—' if v is None else (f'{v/1e12:,.2f} TW' if abs(v) >= 1e12 else f'{v/1e9:,.1f} GW' if abs(v) >= 1e9 else f'{v/1e6:,.1f} MW')
    sci = lambda v: '—' if v is None else f'{v:.2g}'
    x = lambda v: f'{v:,.0f}×' if v >= 10 else f'{v:,.1f}×'
    cur = ''.join(f'<tr><td class="num">{r["T_K"]}</td><td class="num">{r["heating_mu0M_T"]:.2f}</td><td class="num">{r["cooling_mu0M_T"]:.2f}</td>'
                  f'<td>{esc(r["state"].lower())}</td><td class="num">{r["canon_A_B"]:.1f}</td></tr>' for r in R['model']['curve'] if r['T_K'] % 100 == 0)
    th = R['model']['thermodynamics'][1]
    tg = ''
    for name, t in F['targets'].items():
        for sec, v in t['cases'].items():
            tg += (f'<tr><td>{esc(name)}</td><td class="num">{abs(t["B_coil_T"]):.2f} T</td><td>liners {esc(sec)} m</td><td class="num">{v["G_optimal"]:.4f}</td>'
                   f'<td class="num">{v["G_axial"]:+.4f}</td><td class="num">{1e3*v["B_fiji_T"][2]:.1f}–{1e3*v["B_fiji_T"][0]:.1f} mT</td><td class="num">{v["mu0Ms_for_canon_T"]:,.0f} T</td></tr>')
        for ro, v in t['shell'].items():
            tg += (f'<tr><td>{esc(name)}</td><td class="num">{abs(t["B_coil_T"]):.2f} T</td><td>solid shell {c["bound_inner_m"]:g}–{esc(ro)} m (bound)</td><td class="num">{v["G"]:.2f}</td>'
                   f'<td class="num">—</td><td class="num">{v["B_fiji_T"]:.1f} T</td><td class="num">{v["mu0Ms_for_canon_T"]:,.0f} T</td></tr>')
    ln = ''.join(f'<tr><td>{esc(k)}</td><td class="num">{v["R_m"]:.2f}</td><td class="num">{v["mass_kg"]/1e3:,.1f} t</td><td class="num">{v["force_x_N"]/1e6:+.2f}</td>'
                 f'<td class="num">{v["force_r_N"]/1e6:+.2f}</td><td class="num">{v["hoop_stress_Pa"]/1e6:.1f}</td><td class="num">{v["interaction_J"]/1e6:+.1f}</td></tr>' for k, v in F['liners'].items())
    rb = ''.join(f'<tr><td>{esc(r["coil"])}</td><td class="num">{r["B_peak_T"]:.1f}</td><td class="num">{r["J_op_A_m2"]/1e6:.1f}</td>'
                 f'<td class="num">{min(r["margin"]):.1f}–{max(r["margin"]):.1f}×</td><td class="num">{min(r["apc_margin"]):.0f}–{max(r["apc_margin"]):.0f}×</td>'
                 f'<td class="num">{r["fiji_dB_T"]*1e3:.0f} mT</td><td class="num">{sci(r["fluence_rate_n_m2s"])}</td>'
                 f'<td class="num">{min(r["lifetime_s"]):.0f}–{max(r["lifetime_s"]):.0f} s</td></tr>' for r in B['rows'])
    pol = ''.join(f'<tr><td>{["optimistic", "nominal", "pessimistic"][r["k"]]}</td><td class="num">×{r["factor"]:.3f}</td><td class="num">{r["dd"]:g}</td>'
                  f'<td class="num">{pct(r["photon_share"])}</td><td class="num">{pct(r["neutron_share"], 2)}</td></tr>' for r in U['polarization'])
    etas = list(U['floor']); tis = [r['Ti_keV'] for r in U['floor'][etas[0]]]
    fl = ''.join(f'<tr><td class="num">{ti:g}</td>' + ''.join(f'<td class="num">{pct(U["floor"][e][i]["photon_share"])}<br><span class="meta">Te/Ti {U["floor"][e][i]["Te_over_Ti"]:.2f}</span></td>' for e in etas)
                 + f'<td class="num">{pct(U["floor_polarized"][i]["photon_share"])}</td></tr>' for i, ti in enumerate(tis))
    cp = ''.join(f'<tr><td><code>{esc(r["case"])}</code></td><td class="num">×{r["pol"]:.2f}</td><td class="num">{r["dd"]:g}</td><td class="num">{r["channel"]:g}</td>'
                 f'<td class="num">{r["rhoR_g_cm2"]:.0f}</td><td class="num">{pct(r["photon_share"])}</td><td class="num">{r["Te_peak_keV"]:.0f}</td><td class="num">{r["Ti_peak_keV"]:.0f}</td></tr>' for r in U['coupled'])
    mats = ''.join(f'<tr><td>{esc(m["material"])}</td><td>{esc(m["use"])}</td><td>{esc(m.get("level", ""))}</td>' + ''.join(
        f'<td class="num">{esc(m[k] if isinstance(m[k], str) else (f"{m[k][0]:g}–{m[k][1]:g}" if isinstance(m[k], list) else f"{m[k]:g}"))}</td>'
        for k in ('max_service_temperature', 'thermal_conductivity', 'yield_strength', 'density')) + '</tr>' for m in R['materials'])
    var = ''
    for v in R['variants']:
        e = v['per_engine']; need = v['sr1_photon_share_needed']
        var += (f'<tr><td><code>{esc(v["id"])}</code> {esc(v["name"])}</td><td class="num">{pct(v["photon_share"])}</td><td class="num">{pct(v["neutron_share"], 2)}</td>'
                f'<td class="num">{gw(e["exhaust_W"])}<br><span class="meta">{e["thrust_N"]/1e6:.3f} MN</span></td><td class="num">{gw(e["hardware_W"])}</td>'
                f'<td class="num">{gw(e["refrigeration_W"])}</td><td class="num">{gw(e["hot_radiator_W"])}</td>'
                f'<td class="num">{x(v["ratio"][0])} – {x(v["ratio"][1])}</td><td class="num">{pct(need, 3) if need else "none: fixed loads exceed"}</td>'
                f'<td>{tag("FAIL") if not v["closes"] else tag("PASS")}</td></tr>')
    h2 = R['hydrogen']; hy = ''.join(f'<li>{c_["enthalpy_J_kg"]/1e6:.0f} MJ/kg: {c_["mdot_kg_s"]:,.0f} kg/s, {c_["mass_kg"]/1e9:,.1f} Mt over the four burns, exhaust '
                                      f'{c_["v_exhaust_m_s"]/1e3:.1f} km/s</li>' for c_ in h2['cases'])
    rec = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(r["id"])}</code></td><td>{esc(r["canon"])}</td><td>{esc(r["proposal"])}</td><td class="meta">{esc(r["destination"])}</td></tr>' for r in R['reconciliation'])
    gates = ''.join(f'<tr><td style="white-space:nowrap"><code>{esc(g["id"])}</code></td><td>{esc(g["name"])}</td><td>{tag(g["status"])}</td><td>{esc(g["value"])}</td></tr>' for g in R['gates'])
    ar = R['armour']; sh = R['shielding']['rows']; ins = R['insulation']
    f0 = next(v for v in R['variants'] if v['id'] == 'F0'); f6 = next(v for v in R['variants'] if v['id'] == 'F6')
    return f"""<section id="fiji"><h2>9 · Fiji-assisted advanced fusion and nanomaterials (Engine {esc(R["version"])})</h2>
<p class="lead">Can Fiji's one extraordinary property, magnetization that rises with temperature, together with nanoengineered materials and advanced fusion
  physics, close the radiation and heat balance that Engine 1.5 failed? Outcome {tag(R["outcome"])}: no configuration closes. The four independent engines stay,
  the released engine and its geometry are unchanged, and nothing on this page is canon. The best integrated case still needs {x(f6["ratio"][0])} the radiator
  (Engine 1.5: {x(f0["ratio"][0])}). See also <a href="#radiation">Radiation and thermal feasibility</a> and <a href="../breakthrough-lab/">Breakthrough Lab</a>.</p>
<h3>Fiji as a material</h3>
<p>{tag("CANON_WORKING")} The temperature shape is the Fiji workbook's lattice law: activation {c["T_activation_K"]:g} K, saturation {c["T_saturation_K"]:g} K,
  release on cooling {c["T_release_K"]:g} K, quench {c["T_quench_K"]:g} K, A<sub>max</sub> {c["A_max"]:g}. Here A is the ratio of hot to cold magnetization, not a
  field multiplier. M = M<sub>s</sub>(T, S) tanh(B<sub>seed</sub>/B<sub>align</sub>): bounded, zero without a seed field, hysteretic, collapsing at quench and
  beyond a {pct(c["strain_limit"], 1)} strain. {tag("PROTOTYPE")} μ<sub>0</sub>M<sub>s</sub> is held at or below about {c["mu0_Ms_T"][0]:g} T, the atomic-moment bound of ordinary
  matter, because a larger value would be a second extraordinary property. The Maxwell relation makes Fiji inversely magnetocaloric: switching on the seed field absorbs
  {th["isothermal_heat_J_m3"]/1e6:,.1f} MJ/m³ at 1000 K, and the seed circuit supplies {th["seed_work_J_m3"]/1e6:,.1f} MJ/m³ of work, which comes back on collapse.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>T (K)</th><th>μ₀M heating (T)</th><th>μ₀M cooling (T)</th><th>State</th><th>Canon A_B</th></tr></thead><tbody>{cur}</tbody></table></div>
<h3>Field from currents plus magnetization</h3>
<p>{tag("ANALYTIC")} The field a magnetized volume adds at a point is the exact dipole-kernel integral. With every cell oriented the best possible way (a ceiling for
  nanofabricated orientation, here at {pct(F["efficiency"], 0)} for texture and {c["orientation_segments"]} segments), B = μ<sub>0</sub>M<sub>s</sub>·G. A solid spherical
  shell gives G = 1.38 ln(r<sub>o</sub>/r<sub>i</sub>); a uniformly axial liner gives almost nothing, because geometry, not the material, sets the field. The canon law
  ({c["canon_seed_T"]:g} T × {F["canon_A_B"]:.1f} = {F["canon_field"]["B_T"]:.0f} T) would need the magnetization in the last column.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Target</th><th>Coil field</th><th>Fiji volume</th><th>G optimal</th><th>G axial</th><th>Fiji adds</th><th>μ₀M<sub>s</sub> for canon</th></tr></thead><tbody>{tg}</tbody></table></div>
<p>Liner forces at the atomic bound (per engine, nominal {A["liner_section_m"]:g} m liners), reacted through warm struts:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Liner</th><th>R (m)</th><th>Mass</th><th>F<sub>x</sub> (MN)</th><th>F<sub>r</sub> (MN)</th><th>Hoop (MPa)</th><th>Interaction (MJ)</th></tr></thead><tbody>{ln}</tbody></table></div>
<p class="meta">At the canon field the throat region would hold {F["canon_field"]["energy_J"]/1e9:,.0f} GJ at {F["canon_field"]["pressure_Pa"]/1e9:.1f} GPa, which takes at least
  {F["canon_field"]["virial_mass_kg"]/1e3:,.0f} t of titanium structure (virial bound).</p>
<h3>The lattice assembly</h3>
<p>The isolation stack between the {c["T_operating_K"]:g} K liner and the 20 K windings works: {c["foil_layers"]} refractory foils pass {A["radiative_W_m2"]:.0f} W/m²
  to a {c["intermediate_K"]:g} K shield, MLI the rest. What does not work is the liner's own heat. Field ripple at the pulse rate costs {gw(A["hysteresis_W"])} of hysteresis
  per engine, and in the line of sight of the burn the inboard face takes {sci(A["inboard_flux_W_m2"][0])}–{sci(A["inboard_flux_W_m2"][1])} W/m², which is
  {A["vs_armour"][0]:.0f}–{A["vs_armour"][1]:.0f}× what a cooled 5 mm tungsten face carries. The lattice would pass quench and collapse.</p>
<h3>REBCO</h3>
<p>{tag("LITERATURE_RANGE")} Critical current is not the limit. Scaled from the demonstrated 20 T, 20 K point, each coil runs with several times margin, and APC tape
  (PMDS Level B) adds more. Fast neutrons are the limit: with only the drawn cryostat, the closure coils reach a typical REBCO fluence limit within seconds of a
  {c["burn_time_s"]/86400:.1f}-day burn. That needs about {B["attenuation_needed"]:.0e} attenuation (≈ {B["shield_m"]:.1f} m of shield) inside a cryostat about half a metre thick.
  Stored energy {B["stored_J"]/1e9:.2f} GJ per engine.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Coil</th><th>B peak (T)</th><th>J (A/mm²)</th><th>Jc margin</th><th>APC margin</th><th>Fiji adds</th><th>n/m²/s</th><th>To fluence limit</th></tr></thead><tbody>{rb}</tbody></table></div>
<h3>Advanced fusion</h3>
<p>{tag("THEORETICAL")} Spin polarization raises σ(D-³He) by at most 1.5× for fully parallel spins that survive to burn. Fiji does not preserve polarization.
  Polarizing the fuel costs about {gw(U["polarization_power_W"])} per engine, which is small.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Polarization</th><th>σ factor</th><th>D-D factor</th><th>Photons</th><th>Neutrons</th></tr></thead><tbody>{pol}</tbody></table></div>
<p>{tag("ANALYTIC")} Hot ions and cool electrons cannot be held by choice. Electron-ion exchange heats the electrons faster the colder they are, so a burn at
  T<sub>i</sub> has a floor where exchange plus product heating equals bremsstrahlung. Energy channeling (sending the products' electron share to ions) lowers the floor
  but cannot remove exchange. The best sustained floor is {pct(U["best_floor_polarized"]["photon_share"])} of the yield (polarized, channelled). That is above
  Engine 1.5's LOW case ({pct(U["reference"]["photon_share"])}), which holds T<sub>e</sub>/T<sub>i</sub> 0.5 by assumption. The channeling drive itself
  costs {gw(U["channel_cost_W"][0])}–{gw(U["channel_cost_W"][2])} per engine.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Ti keV</th>{''.join(f"<th>channel {esc(e)}</th>" for e in etas)}<th>polarized + 0.9</th></tr></thead><tbody>{fl}</tbody></table></div>
<p>{tag("REDUCED_MODEL")} The 1.5 R2-B burn with the levers inside it. It is a pulse, not a held state: the electrons heat up and the photon share is time-integrated.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Burn</th><th>σ</th><th>D-D</th><th>Channel</th><th>ρR g/cm²</th><th>Photons</th><th>Te peak keV</th><th>Ti peak keV</th></tr></thead><tbody>{cp}</tbody></table></div>
<h3>Materials</h3>
<p>PMDS values only. Speculative (Level C) data never feeds a number; Level B variants carry no number until measured. Radiation tolerance and heat removal are
  different things. A 5 mm W face from its {ar["T_limit_K"]:g} K service limit to an {ar["coolant_K"]:g} K coolant carries {ar["q_max_W_m2"]/1e6:.0f} MW/m², and the 1.5
  peak is {ar["shortfall"]:.0f}× that. Shields keep their heat: at {sh[0]["T_K"]:g} K a hydride shield's heat costs {1+1/sh[0]["cop"]:.1f} W of radiator per watt, and at a
  polymer's {sh[1]["T_K"]:g} K it costs {1+1/sh[1]["cop"]:.1f} W. A nanophotonic radiator at emissivity {c["radiator_emissivity_nano"]} adds
  {pct(R["radiator"]["capacity_gain"])} capacity. Tank insulation leaks are {ins["aerogel_mli_W_m2"][0]}–{ins["aerogel_mli_W_m2"][2]} W/m², which is real for boil-off and
  irrelevant to closure.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Material</th><th>Use</th><th>Level</th><th>Service K</th><th>k W/(m K)</th><th>Yield Pa</th><th>kg/m³</th></tr></thead><tbody>{mats}</tbody></table></div>
<h3>Hydrogen reaction mass</h3>
<p>Heat leaves the ship only if the hydrogen that carries it leaves too. Carrying F6's excess ({gw(h2["excess_W"])} over four engines) takes:</p>
<ul class="plain">{hy}</ul>
<p>Wayfarer departs at about 4.6 kt. Regenerative hydrogen stays a research option for small loads, not this one.</p>
<h3>F0–F6: radiation and thermal closure (per engine, LOW source)</h3>
<p>Each lever runs on its own, then all together in one calculation. Nothing is multiplied, and heat a liner moves is still counted. The radiator column gives the
  four engines' demand over the installed radiator (low and high bracket). The SR-1 column gives the photon share the configuration could tolerate.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Configuration</th><th>Photons</th><th>Neutrons</th><th>Exhaust, thrust</th><th>Into hardware</th><th>Refrigeration</th>
<th>Hot radiator load</th><th>Radiator ×</th><th>SR-1 allows</th><th></th></tr></thead><tbody>{var}</tbody></table></div>
<p class="meta">Machine-readable: <code>references/evidence/vertex_fiji.json</code> → <code>variants</code>. A Fiji liner is a shield that runs hot, and an ordinary tungsten
  liner at its own service limit (F1-REF) does better, because Fiji's 1000 K operating point needs a heat pump to reach the 1800 K radiator.</p>
<h3>Canon reconciliation (for owner review; nothing edited)</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th></th><th>Canon</th><th>Proposal</th><th>Destination</th></tr></thead><tbody>{rec}</tbody></table></div>
<h3>Gates</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Gate</th><th></th><th>Status</th><th>Result</th></tr></thead><tbody>{gates}</tbody></table></div>
<p class="meta">Evidence file <code>references/evidence/vertex_fiji.json</code> (input hash <code>{esc(R["input_hash"])}</code>), written by
  <code>python3 src/wayfarer/vertex_fiji.py --evidence</code> in {R["cost"]["wall_s"]:.0f} s.</p>
</section>"""


def lab_ship(spec):
    """The canon ship as Engineering 2.0 draws it for scale, and its mission-ledger numbers (canon operating point)."""
    import layout
    o = layout.origins(spec)
    n = ship_numbers(spec)
    h = spec['habitat']
    r_out = h['outer_radius']['value'] if isinstance(h['outer_radius'], dict) else h['outer_radius']
    return {'hull': {'x_aft': o['AFT'], 'x_fwd': o['FWD'], 'r': spec['ship']['body_diameter']['value'] / 2, 'ring_x': o['RING_A'],
                     'ring_r': r_out}, 'departure_t': n['mission']['departure_mass_kg'] / 1e3, 'peak_g': n['burn']['accel_g'][1],
            'length_m': spec['ship']['length']['value']}


# The Fiji Crown production candidate (FDA Phase VI) lives on its own branch until its release review (issue #21), so its numbers
# cannot be read from main: they are quoted here with the commit that holds them, and the page labels them CANDIDATE.
FIJI_CROWN = {'commit': '5ec0568', 'report': 'lab/studies/fiji-drive-architecture/phase6/REPORT_P6.md', 'four_burn_c': 0.0157,
              'district_t': 1100}
EMERGENCY_G = 10            # the design case of issue #27: an emergency acceleration, no duration and no sustained capability implied


def targets_section(spec, revision):
    """The two design targets at the top of the Engineering page (issue #27): what physics supports, what the models reach and what the
    fiction assumes, each line linked to its study. Values come from the parameters and committed study results."""
    ts = spec['mission']['target_speed']
    v = ts['value']
    flight = json.loads((ROOT / 'lab/studies/fortress-flight/results/flight.json').read_text())
    run = {(r['config'], bool(r['mods']), r['posture'], r['plan']): r for r in flight['runs']}
    wsi = run[('wsi', False, 'couch', 'emergency')]
    nat, stack = run[('fortress_f', False, 'couch', 'emergency')], run[('fortress_f', True, 'couch', 'emergency')]
    sc = flight['scenario']
    hg = json.loads((ROOT / 'lab/studies/human-acceleration/results/human_g.json').read_text())['headline']
    reg = {e['id']: e for e in tomllib.loads((ROOT / 'data/technology_register.toml').read_text()).get('technology', [])}
    fc = FIJI_CROWN
    fc_link = f'{REPO}/blob/{fc["commit"]}/{fc["report"]}'
    reg_link = f'{REPO}/blob/{revision}/data/technology_register.toml'
    mass = f'{min(nat["propellant_t"], stack["propellant_t"]):.0f}–{max(nat["propellant_t"], stack["propellant_t"]):.0f} t'
    more = 'What physics says, what our models reach and what is fiction'
    speed = f'''<dl>
      <dt>Physics today</dt>
      <dd>The rocket equation allows it if the exhaust is fast enough: the four burns add up to {4 * v:.3f} c of speed change. No drive built
        today comes close, and the <a href="studies/four-burn-mission/">four-burn study</a> closes the round trip only with a pulsed
        D-³He drive far below 1 g.</dd>
      <dt>What our models reach</dt>
      <dd>The <a href="studies/wsi-architecture/">ship shown today</a> carries the propellant for {v} c with the drive as designed, and that
        drive is itself fiction.</dd>
      <dd>With the <a href="{fc_link}" rel="noopener">four-engine Fiji Drive</a> ({fc["district_t"]:,} t with its frame) the study reached
        <strong>{fc["four_burn_c"]} c</strong> on a full return, close to the target but not proof of it. One way, {v} c works.</dd>
      <dt>Fiction</dt>
      <dd>The Fiji Drive is a declared advance beyond today's technology: <a href="fusion/">where its energy goes</a>.
        In today's physics its machinery takes {science_values.fiji_radiation_gap():,.0f}× the radiation it is allowed.
        <a href="{reg_link}" rel="noopener">The list of declared advances</a>.</dd></dl>'''
    push = f'''<dl>
      <dt>Physics today</dt>
      <dd>Lying on a couch, an unmodified person stays conscious through {EMERGENCY_G} g for a minute but can work only up to
        {hg["couch:natural"]["op_60s"]:.1f} g. Standing up, {EMERGENCY_G} g is out of the question. <a href="human-g/">Human limits</a>.</dd>
      <dt>What our models reach</dt>
      <dd>The ship shown today flies at up to {wsi["peak_g"]:.2f} g. Its structure is calculated for the engines' <a href="studies/outer-frame/">full push</a>,
        about 0.3 g with full tanks, also with one engine off or one outer beam cut.</dd>
      <dd>A what-if ship with a <a href="variants/fortress/">braced core</a> is sized to carry {EMERGENCY_G} g for a minute.
        <a href="fortress/">Three ships compared</a>.</dd>
      <dd>In the <a href="flight/">High-g flight</a> simulation an emergency burn at {EMERGENCY_G} g ({sc["committed_s"]["emergency"]:.0f} s, up to
        {sc["max_full_s"]["emergency"]:.0f} s) takes that braced core to {nat["peak_structure_use"] * 100:.0f} % of its limit and spends {mass} of
        propellant. This holds for that what-if ship only.</dd>
      <dt>Fiction</dt>
      <dd>Seven changes to the body, the Burnmods, let a crew work at {EMERGENCY_G} g: in the simulation the unmodified pilot
        {'clears' if nat["clears"] else 'misses'} the hazard and the modified pilot {'clears' if stack["clears"] else 'misses'} it. A proposal, not part of the
        official design. <a href="burn/">The Burn</a>.</dd></dl>'''
    return f'''<section id="targets" class="targets" aria-labelledby="targets-h">
  <h3 id="targets-h">Two design targets</h3>
  <div class="targets-grid">
  <article class="target" id="target-speed">
    <p class="kicker">Speed</p>
    <p class="target-v">{v} c</p>
    <p class="target-s">{v * 100:.2f} % of the speed of light, or {v * C / 1e3:,.0f} km/s. The ship accelerates to it, brakes, and does the same on the way home.</p>
    {story_fold.fold(more, speed, basis=True)}
  </article>
  <article class="target" id="target-acceleration">
    <p class="kicker">Emergency push</p>
    <p class="target-v">{EMERGENCY_G} g</p>
    <p class="target-s">A short emergency case we design towards, not something the ship can do today. Its structure is designed for a
      gentle ramp up to {spec["mission"]["first_ignition"]["max_accel"]} g.</p>
    {story_fold.fold(more, push, basis=True)}
  </article>
  </div>
</section>'''


def main_page(site, spec, engine, entries, dropped, problem, revision, built, play=True, lab2=None, seq=None, vertex=False):
    import story_lab
    n = ship_numbers(spec)
    b, m, fi = n['burn'], n['mission'], n['fi']
    sh = spec['ship']
    ve_c = n['ve_m_s'] / C
    total_dv = n['dv_m_s'] * m['burns']
    rad = spec['radiators']
    four = ROOT / 'lab/studies/four-burn-mission/REPORT.md'
    four_summary = next((bd for h, bd in sections(four.read_text()) if h and h.lower().startswith('summary')), '') if four.exists() else ''
    fdp1 = json.loads((ROOT / 'lab/variants/fdp1/results/fdp1-v1/summary.json').read_text())
    base, goal = fdp1['baseline'], fdp1.get('goal_1g', {})
    open_items = open_in_canon(spec)
    counts = status_counts(spec)

    def row(name, value, status, why):
        return f'<tr><td>{name}</td><td class="num">{value}</td><td>{tag(status)}</td><td>{why}</td></tr>'

    constraints = ''.join([
        row('Cruise speed', f'{spec["mission"]["target_speed"]["value"]} c = {spec["mission"]["target_speed"]["value"] * C / 1e3:,.0f} km/s',
            spec['mission']['target_speed']['canon_status'], 'The mission. Fixed.'),
        row('Burns', f'{m["burns"]} (out, brake, home, brake)', 'WORKING', 'Full return without refuelling: the ship carries its return propellant.'),
        row('Total Δv', f'{total_dv / C:.3f} c = {total_dv / 1e3:,.0f} km/s', 'DERIVED', 'Four times the cruise speed.'),
        row('Exhaust velocity', f'{n["ve_m_s"] / 1e3:,.0f} km/s ({ve_c:.4f} c)', spec['physics']['operating_point']['canon_status'],
            'Total Δv is almost exactly one exhaust velocity, so the whole mission needs a mass ratio of e.'),
        row('Mass ratio', f'{m["mass_ratio_per_burn"]:.3f} per burn, {m["mass_ratio_per_burn"] ** m["burns"]:.3f} overall', 'DERIVED', 'Rocket equation.'),
        row('Mission duration', f'{spec["mission"]["duration"]["value"]:.1f} years', spec['mission']['duration']['canon_status'],
            'Bounds the burn times and the coast.'),
        row('Design crew', f'{spec["crew"]["rated_occupancy"]["value"]} persons', spec['crew']['rated_occupancy']['canon_status'],
            f'The ship is built for {spec["crew"]["rated_occupancy"]["value"]}: habitat, life support, refuge, bunks and burn couches, and the protected mass.'),
        row('Design acceleration', f'0 → {spec["mission"]["first_ignition"]["max_accel"]} g ramp', spec['mission']['first_ignition']['canon_status'],
            'The structural design-load case. The flight burns are power-limited and gentler.'),
        row('Peak fusion power', f'{b["peak_fusion_power_W"] / 1e12:,.0f} TW', spec['physics']['operating_point']['canon_status'],
            f'Directed jet efficiency {spec["physics"]["operating_point"]["directed_efficiency"]}.'),
        row('Drive heat absorbed', f'{b["peak_absorbed_heat_W"] / 1e9:.2f} GW of {b["hot_budget_W"] / 1e9:.2f} GW budget',
            spec['physics']['operating_point']['canon_status'],
            f'Only {spec["physics"]["operating_point"]["absorbed_fraction"]:.0e} of fusion power may reach the structure: a requirement on the drive, not a demonstrated property.'),
        row('Radiators', f'{rad["temperature"]["value"]:.0f} K, ε {rad["emissivity"]["value"]}, {rad["effective_area"]["value"]:,.0f} m² effective',
            rad['temperature']['canon_status'], f'Ideal rejection {b["ideal_rejection_W"] / 1e9:.2f} GW. Physical area is never shrunk to fit.'),
        row('Spin gravity', f'{spec["habitat"]["rpm"]:.0f} rpm at r {n["floor_r"]:.0f} m = {n["spin_g"]:.2f} g', spec['habitat']['canon_status'],
            'Two counter-rotating rings; they spin down and lock for high thrust.'),
        row('Forward shield', f'{spec["forward_shield"]["diameter"]["value"]:.0f} m diameter', spec['forward_shield']['diameter']['canon_status'],
            'Everything critical must stay in its shadow at 0.016 c. Its stack, material and mass are OPEN (OD-014).'),
    ])
    op_rows = ''.join(f'<tr><td>{a}</td><td class="num">{v}</td></tr>' for a, v in (
        ('Departure mass', t(m['departure_mass_kg'])), ('Mission propellant', t(m['propellant_kg'])), ('End mass (protected + operational)', t(m['end_mass_kg'])),
        ('First burn', f'{b["duration_d"]:.1f} days at {b["accel_g"][0]:.2f} to {b["accel_g"][1]:.2f} g, {b["distance_AU"]:.1f} AU'),
        ('Peak thrust', f'{b["peak_thrust_N"] / 1e6:.1f} MN'),
        ('Design ramp (0 → 1.5 g)', f'{fi["duration_d"]:.2f} days, {fi["distance_AU"]:.2f} AU')))
    open_html = ''.join(
        f'<details><summary><strong>{esc(area)}</strong> · {len(items)}</summary><ul class="plain">'
        + ''.join(f'<li><code>{esc(p)}</code> {esc(r)}</li>' for p, _, r in items) + '</ul></details>'
        for area, items in sorted(open_items.items(), key=lambda kv: -len(kv[1])))
    count_html = ' '.join(f'{tag(k)} {v}' for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    def record_card(e):
        return (f'<a class="card topic {(web_identity.topic(e["folder"].name) or ("",))[0]}" href="{e["kind_dir"]}/{e["folder"].name}/">'
                f'<strong>{esc(record_title(e))}</strong><span>{esc(record_summary(e))}</span>'
                f'<span class="meta">{esc(e["kind"].lower())} · {esc(story_records.status(e))} {web_identity.topic_chip(e["folder"].name)}</span></a>')

    about_site = [e for e in entries if e['folder'].name in story_records.SITE]
    ship_cards = ''.join(record_card(e) for e in entries if e not in about_site)
    site_cards = ''.join(record_card(e) for e in about_site)
    dropped_rows = ''.join(f'<tr><td>{Markdown(revision, ROOT / "lab").inline(a)}</td><td><code>{esc(b_)}</code></td><td>{esc(c)}</td></tr>'
                           for a, b_, c in dropped)
    prob = problem['data']
    play_links = ' · <a href="../interior/">Walk inside</a> · <a href="../exterior/">Go outside</a>' if play else ''
    crew = spec["crew"]["rated_occupancy"]["value"]
    cruise = spec["mission"]["target_speed"]["value"]
    unknowns = sum(len(v) for v in open_items.values())
    e2 = story_lab.areas_cards() if lab2 else ''
    ring = {'rpm': spec['habitat']['rpm'], 'floor_m': n['floor_r'], 'outer_m': spec['habitat']['outer_radius']['value'], 'g': n['spin_g'],
            'ship_m': sh['length']['value'], 'reach_m': engine['reach_m']}
    mission = {'mass': t(m['departure_mass_kg']), 'thrust': f'{b["peak_thrust_N"] / 1e6:.1f} MN',
               'push': f'{b["accel_g"][0]:.2f}–{b["peak_thrust_N"] * m["mass_ratio_per_burn"] ** m["burns"] / m["departure_mass_kg"] / G0:.2f} g'}
    walk = ('../interior/', 'Walk inside a ring') if play else ('../viewer/#view=threequarter&cut=1', 'The rings in 3D')
    body = f'''<header class="how-head">
  <h1>How the ship works</h1>
  <p class="lead">Choose a part of the ship.</p>
</header>
{story_how.parts(engine, ring, mission, walk)}
<p class="scene-act how-go"><a class="button" href="../simulations/">Five questions to try</a><a class="quiet" href="parts/">Six more parts explained</a></p>

<div class="deeper">
{story_fold.fold("The ship today", f"""
  <p>G.U. Wayfarer 001 is a fictional fusion ship that we design as if it had to fly: {sh["length"]["value"]:.0f} m long, as long as five airliners, and built
    for a crew of {crew}. It has a cone-shaped shield in front, two turning habitat rings, a tank farm, three radiator blades and four engines.</p>
  <ul class="keynums" aria-label="The ship in three numbers">
    <li><b>{mission["mass"]}</b>at departure, most of it propellant for the way out and back</li>
    <li><b>{mission["thrust"]}</b>of thrust from four engines</li>
    <li><b>{mission["push"]}</b>of push, rising as the tanks empty</li>
  </ul>
  <p class="wos-alt"><a href="../viewer/#view=threequarter">Ship 3D</a>{play_links}</p>""", "ship", heading="h2")}
{story_fold.fold("Ship state", """  <p>The state the ship's model is built in. Design values, not live telemetry.</p>
  <!--wos:state-->
  <p class="wos-alt"><a href="../status/#advisories">Advisories</a> · <a href="../status/#look">One ship in every program</a> · <a href="../status/#system">This release</a></p>""", "state", heading="h2")}
{story_fold.fold(f'{len(prob["register"])} open problems', f"""
  <p>{len(prob["register"])} problems stand between this design and a drive that would work. They are the honest part of the project.</p>
  <p><a class="go" href="problems/" data-anchors="problems">See the {len(prob["register"])} open problems</a></p>""", heading="h2")}
{story_fold.fold("Two design targets: speed and push", targets_section(spec, revision), heading="h2")}
{story_fold.fold("How it is built, and what is still missing", f"""<div class="cards">
  {'<a class="card" href="build/" data-anchors="build"><strong>How it is built</strong><span>The ship put together step by step, from the spine to the first burn.</span></a>' if seq else ''}
  {'<a class="card" href="compare/" data-anchors="compare"><strong>What it has, what it needs</strong><span>Today next to what each open problem asks for, in 3D at one scale.</span></a>' if prob.get("compare") else ''}
  {'<a class="card" href="vertex/" data-anchors="vertex"><strong>Vertex engine history</strong><span>Ten questions put to one engine, and why the drive changed.</span></a>' if vertex else ''}
  {e2}
  <a class="card" href="../simulations/#all" data-anchors="dust ignition e2"><strong>All experiments</strong><span>Everything you can switch on, fly or break, with pictures.</span></a>
</div>""", "simulations", heading="h2")}
</div>

<section id="records" class="deeper"><h2>Records</h2>
{story_fold.fold("How the mission works", f"""
  <p>The mission is four burns: accelerate out, brake at the destination, accelerate home, and brake home. That adds up to {total_dv / C:.3f} c
    of speed change, almost exactly the drive's exhaust velocity of {ve_c:.4f} c. The rocket equation then says the departing ship must be
    <strong>e ≈ {m["mass_ratio_per_burn"] ** m["burns"]:.2f} times</strong> as heavy as the ship that comes home.</p>
  <div class="grid2"><div class="panel"><h3>Mission numbers</h3><table>{op_rows}</table></div>
  <div class="panel"><h3>The hard parts</h3><ul class="plain">
    <li>The drive needs {b["peak_fusion_power_W"] / 1e12:,.0f} TW of fusion and must lose almost nothing of it to the structure.</li>
    <li>Everything critical must hide behind a {spec["forward_shield"]["diameter"]["value"]:.0f} m shield from dust that hits at {cruise * C / 1e3:,.0f} km/s.</li>
    <li>The waste heat goes out at {rad["temperature"]["value"]:.0f} K through radiators that must not see the habitat or the cold tanks.</li>
    <li>The crew live for years in {n["spin_g"]:.2f} g of spin gravity, with the rings locked during high thrust.</li></ul></div></div>""", "goal")}
{story_fold.fold("The limits the ship is designed within", f"""
  <p>Each value carries a status. LOCKED and BASELINE values are fixed by the design documents, WORKING values are agreed and can still move,
    DERIVED values are calculated, PROTOTYPE values are our own choices, and OPEN means nobody knows yet.</p>
  <div class="scroll" tabindex="0"><table><thead><tr><th>Quantity</th><th>Value</th><th>Status</th><th>Why it matters</th></tr></thead><tbody>{constraints}</tbody></table></div>""", "constraints", basis=True)}
{story_fold.fold(f"What the design does not know yet: {unknowns} unknowns", f"""
  <p>An unknown stays unknown and is never set to zero. By area:</p><div class="open">{open_html}</div>
  <p class="note">Statuses across all parameters: {count_html}</p>""", basis=True)}
{story_fold.fold("Every study and variant of the ship", f"""<p>A <em>variant</em> proposes another form, a <em>study</em> computes numbers, and a
    <em>problem map</em> shows where a design fails. All of them are what-ifs, not part of the official design.</p><div class="cards">{ship_cards}</div>""", "tried", basis=True)}
{story_fold.fold("The finding that shaped the drive", f"""
  <p class="note">From the <a href="studies/four-burn-mission/">four-burn study</a>, in its own words:</p>
  <div class="quote">{Markdown(revision, four.parent).render(four_summary)}</div>
  <p>The study sized a pulsed D-³He drive with one magnetic nozzle, <a href="variants/fdp1/">the single-nozzle drive</a>. It flies the four burns at
    <strong>{base["departure_t"]:,.0f} t</strong>, starting at {base["a0_g"]:.4f} g with {base["burn_years"]:.1f} years under thrust and a round trip of at least
    {base["min_round_trip_years"]:.2f} years. Its radiator wings reach {base["wing_tip_radius_m"]:,.0f} m out.
    {f'Holding 1 g does not work: the most it can reach is {goal["max_a0_g"]:.4f} g, a factor of {goal["deficit_factor"]:.0f} short.' if goal.get("max_a0_g") else ''}</p>""", basis=True)}
{story_fold.fold("Work we dropped", f'<div class="scroll" tabindex="0"><table><tbody>{dropped_rows}</tbody></table></div>', basis=True) if dropped_rows else ''}
{story_fold.fold("About this site", f'<p>Studies of the website, its simulations and the walk, not of the ship.</p><div class="cards">{site_cards}</div>', "about-site")}
{story_fold.fold("Follow the work", f"""
  <p>Everything behind these pages is public. Watch the <a href="{REPO}" rel="noopener">repository on GitHub</a>; each change to the ship lands there first.</p>
  <ul class="plain">
    <li><a href="{REPO}/blob/{revision}/data/wayfarer_3d.toml" rel="noopener">The ship's parameters</a> with their statuses, and
      <a href="{REPO}/blob/{revision}/data/source_map.toml" rel="noopener">where each one comes from</a>.</li>
    <li><a href="{REPO}/blob/{revision}/docs/MODEL.md" rel="noopener">A description of the current model</a>.</li>
    <li><a href="{REPO}/blob/{revision}/lab/README.md" rel="noopener">The index of variants and studies</a>.</li>
    <li><a href="{REPO}/commits/main" rel="noopener">The history</a>.</li></ul>""", "follow", basis=True)}
</section>'''
    (site / 'engineering/index.html').write_text(page('Engineering', 'What the fusion ship G.U. Wayfarer 001 must do, what is drawn '
                                                      'so far and where the design still fails.', body, 1, revision, built,
                                                      '\n<link rel="stylesheet" href="engine.css">' + ('\n<link rel="stylesheet" href="lab.css">' if lab2 else ''),))


BLADE_VIEWS = {'P06': ('blade=3.alone.heat', 'See the heat path in a radiator blade'), 'P07': ('blade=3.S3.heat.shut3', 'Shut off a radiator section and see')}
PROBLEMS = {       # register id: (the problem as a visitor would ask it, one sentence)
    'P01': ('Will the fuel light?', 'Every fuel pellet must give back a thousand times the energy that lights it. Nobody has lit this fuel yet.'),
    'P02': ('Can the igniter keep going?', 'Beams would have to light hundreds of pellets a second, for years, without a miss.'),
    'P03': ('Is the drive light enough?', 'How hard a ship can push depends on power per kilogram, and the drive is far too heavy for more than a gentle push.'),
    'P04': ('Can a magnetic nozzle take the blows?', 'Magnetic fields must turn each explosion into a jet and hold together while they do it.'),
    'P05': ('What stops the rays?', 'X-rays and neutrons ignore magnetic fields. Only mass in their way stops them.'),
    'P06': ('How does the heat travel?', 'The waste heat has to be collected and pumped to the radiators, and that plumbing is not designed.'),
    'P07': ('Are the radiators big enough?', 'In space heat leaves only as light, so a cooler radiator has to be enormous.'),
    'P08': ('Where does all the fuel go?', 'The ship leaves with the propellant for the way home on board.'),
    'P09': ('Will it last?', 'The frame feels one blow per pellet, billions of times.'),
    'P10': ('Does the whole trip add up?', 'Four burns fit on paper, with little to spare and more time than planned.'),
    'P11': ('What if dust hits the engines?', 'At this speed a grain of dust does severe damage, and parts of the drive stick out of the shield\'s shadow.'),
}


def problems_page(entry, data, spec, out_dir, revision, built):
    """engineering/problems/: the open problems as eleven short questions; the register record of each waits in its fold."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pp = data['protection']
    link = f'{entry["folder"].name}/'
    compare = '../compare/' if data.get('compare') else None

    def card(r):
        question, line = PROBLEMS.get(r['id'], (r['title'], ''))
        numbers = (f'<p>{esc(r["description"])}</p><dl><dt>Now</dt><dd><ul class="plain">{"".join(f"<li>{esc(c)}</li>" for c in r["current"])}</ul></dd>'
                   f'<dt>Needed</dt><dd>{esc(r["target"])}</dd><dt>Gap</dt><dd>{esc(r["gap"])}</dd></dl>')
        three = f' · <a href="{compare}#{r["id"]}">See it in 3D</a>' if compare else ''
        blade = BLADE_VIEWS.get(r['id'])
        blade = f'<p><a href="../../viewer/#{blade[0]}">{blade[1]}</a></p>' if blade else ''
        return (f'<article class="problem topic {(web_identity.topic(r["id"]) or ("",))[0]}" id="{r["id"]}"><h3>{esc(question)} {web_identity.topic_chip(r["id"])}</h3>'
                f'<p>{esc(line)}</p>{blade}{story_fold.fold("The numbers", numbers + f"""<p><a href="{link}#{r["id"]}">The full record</a>{three}</p>""", basis=True)}</article>')

    body = f'''<header><p class="eyebrow">Engineering</p><h1>{len(data["register"])} open problems</h1>
<p class="lead">Where the fusion drive fails, or where nobody knows yet. They were mapped on an earlier drive with one large nozzle. The
  four-engine Fiji Drive the ship shows today answers several of them only with declared fiction.</p>
{f'<p><a class="go" href="{compare}">Compare in 3D: what it has, what it needs</a></p>' if compare else ''}</header>
<section class="problem-list">{"".join(card(r) for r in data["register"])}</section>
<section>{story_fold.fold("How far the shield's shadow reaches", f"""<div class="figure">{elevation_svg(pp)}</div>
  <p class="note">The {spec["forward_shield"]["diameter"]["value"]:.0f} m shield shades a circle of {pp["shield_radius_m"]:.0f} m radius. The single-nozzle drive reaches
    {pp["engine"]["max_radius_m"]:.1f} m, and {pp["critical_outside"]} of {pp["critical_parts"]} critical parts lie outside the shadow.</p>""", "shadow", basis=True)}
{story_fold.fold("Source and basis", register_table(data["register"], link, compare), basis=True)}</section>'''
    (out_dir / 'index.html').write_text(page('Open problems · Wayfarer engineering', 'The open problems of the Wayfarer fusion drive, as short questions with their numbers.',
                                             body, 2, revision, built))


PLAIN_PAGES = ('.', 'parts', 'problems', 'fusion-ignition', 'fusion', 'fiji-drive', 'ignition', 'dust', 'protection', 'leading-side', 'mission', 'burn', 'human-g', 'flight',
               'fortress', 'first-ignition', 'build', 'compare', 'breakthrough-lab')


def build(root, site, revision=None, built=None, play=True):
    """Write <site>/engineering/ (with web/engineering/'s styles and scripts). Returns a small record for release.json."""
    from datetime import datetime, timezone
    from spec import load
    spec = load(root)[0]
    revision = revision or git('rev-parse', 'HEAD') or 'main'
    built = built or datetime.now(timezone.utc).strftime('%Y-%m-%d')
    out = Path(site) / 'engineering'
    out.mkdir(parents=True, exist_ok=True)
    for src in (root / 'web/engineering').iterdir():
        if src.is_file():
            shutil.copy2(src, out / src.name)
    shutil.copytree(root / 'web/engineering/questions', out / 'questions', dirs_exist_ok=True)
    entries, dropped = lab_entries()
    problem = lab2 = seq = None
    ignition = dust = fusion = False
    pages = ['engineering/index.html']
    import study_inputs
    point = study_inputs.fingerprint()
    for e in entries:
        stale = stale_operating_points(e['folder'], point)
        if stale:
            raise RuntimeError(f'{e["folder"].relative_to(ROOT)}: {", ".join(stale)} computed on an older ship operating point; rerun its model')
        d = out / e['kind_dir'] / e['folder'].name
        d.mkdir(parents=True, exist_ok=True)
        data = lab_story(e['folder'])
        if data and problem is None and e['kind_dir'] == 'problems':
            problem = {'entry': e, 'data': data}
            data['compare'] = compare_page(e, data, out / 'compare', revision, built)
            if data['compare']:
                pages.append('engineering/compare/index.html')
        entry_page(e, d, revision, built, data)
        pages.append(d.relative_to(site).as_posix() + '/index.html')
        if data and 'breakthroughs' in data:
            lab2 = data
        if data and data.get('contract') == 'WF_ASSEMBLY_SEQUENCE' and seq is None:
            seq = data
            build_page(e, seq, out / 'build', revision, built)
            pages.append('engineering/build/index.html')
        if data and data.get('contract') == 'WF_IGNITION_FAILURES' and not ignition:
            ignition = ignition_page(e, data, out / 'ignition', revision, built)
            pages.append('engineering/ignition/index.html')
        if data and data.get('contract') == 'WF_DUST_IMPACTS' and not dust:
            dust = dust_page(e, data, out / 'dust', revision, built)
            pages.append('engineering/dust/index.html')
        if data and data.get('contract') == 'WF_FUSION_IGNITION':
            import story_ignite
            story_ignite.build(e, data, out / 'fusion-ignition', revision, built, page)
            pages.append('engineering/fusion-ignition/index.html')
        if data and data.get('contract') == 'WF_HUMAN_G':
            import story_human
            story_human.build(e, data, out / 'human-g', revision, built, page)
            pages.append('engineering/human-g/index.html')
            import story_burn
            story_burn.build(data, out / 'burn', revision, built, page)
            pages.append('engineering/burn/index.html')
            import story_flight
            if story_flight.build(data, out / 'flight', revision, built, page):
                pages.append('engineering/flight/index.html')
            import story_fiji
            if story_fiji.build(spec, out / 'fiji-drive', revision, built, page):
                pages.append('engineering/fiji-drive/index.html')
            import story_fortress
            if story_fortress.build(out / 'fortress', revision, built, page):
                pages.append('engineering/fortress/index.html')
            import story_first_ignition
            if story_first_ignition.build(out / 'first-ignition', revision, built, page):
                pages.append('engineering/first-ignition/index.html')
        if data and data.get('contract') == 'WF_MISSION_REPLAY':
            import story_mission
            if story_mission.build(e, data, out / 'mission', revision, built, page):
                pages.append('engineering/mission/index.html')
        if data and data.get('contract') == 'WF_DUST_PROTECTION_SYSTEM':
            import story_protection
            pages += story_protection.build(e, data, out, revision, built, page)
        if data and data.get('contract') == 'WF_SELECTIVE_FUSION' and not fusion:
            fusion = fusion_page(e, data, out / 'fusion', revision, built)
            pages.append('engineering/fusion/index.html')
    if problem is None:
        raise RuntimeError('no lab problem map with a site.py: the Engineering page needs one')
    if lab2 is not None:
        import story_lab
        pages += story_lab.build(Path(site), lab2, lab_ship(spec), page, revision, built)
    engine = story_engine.publish(spec, out)
    vertex = vertex_page(spec, engine, out / 'vertex', revision, built)
    if vertex:
        pages += vertex
    problems_page(problem['entry'], problem['data'], spec, out / 'problems', revision, built)
    pages.append('engineering/problems/index.html')
    story_parts.build(spec, out / 'parts', revision, built, page)
    pages.append('engineering/parts/index.html')
    main_page(Path(site), spec, engine, entries, dropped, problem, revision, built, play, lab2, seq, vertex)
    story_related.connect(out)
    for slug in PLAIN_PAGES:
        if (out / slug / 'index.html').exists():
            plain_words.rewrite(out / slug)
    files = sorted(p.relative_to(site).as_posix() for p in out.rglob('*') if p.is_file())
    return {'entry': 'engineering/', 'pages': pages, 'files': len(files),
            'bytes': sum((Path(site) / f).stat().st_size for f in files), 'lab_entries': len(entries),
            'problems': len(problem['data']['register']), 'register': problem['data']['register']}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', type=Path, required=True, help='site directory; writes <out>/engineering/ and copies site.css')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'web/site.css', args.out / 'site.css')
    print(json.dumps(build(ROOT, args.out.resolve()), indent=1))


if __name__ == '__main__':
    main()
