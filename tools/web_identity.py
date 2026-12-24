"""Wayfarer website identity (WEB-005): the one source of the site's design tokens, and its engineering colours.

Four colour layers, kept apart (docs/WEB_IDENTITY.md):
  1. UI identity     the First Ignition palette and the tokens derived from it (IDENTITY below): surfaces, text, actions, focus.
  2. Function        the engineering function colours of src/wayfarer/functional_colors.py PALETTE (the Blender review colours), shown on
                     the site as the sRGB encoding of their scene-linear values, so a page shows the hue the Blender viewport shows.
                     The M5 subsystem overlay colours (shots/m5_subsystems.toml, sRGB: the viewer sets them with SRGBColorSpace) are
                     the same function colours since WEB-005 and are carried as --sub-<id> for legends about the viewer's holograms.
  3. Material        PMDS appearance base colours (data/materials/appearances.toml, linear) for material swatches; a material with no
                     appearance of its own shows its parent's, marked as inherited, or none.
  4. Status          state chips (good, info, warn, bad): never a function or identity colour.

`python3 tools/web_identity.py` rewrites the generated block between the <wf-identity> markers of web/site.css and web/viewer/viewer.css;
`--check` only reports whether they are current (web_export.verify_site runs it, so a stale block fails the site build). The page
background is plain near-black space (the lunar scene was retired with the three-destination shell, #159). Presentation only: nothing
here feeds a calculation, a material or the geometry.
"""
import argparse
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
sys.path.insert(0, str(ROOT / 'tools'))
import marks  # noqa: E402
from functional_colors import PALETTE  # noqa: E402

BEGIN, END = '/* <wf-identity>', '/* </wf-identity> */'

# 1. UI identity. The five First Ignition colours (named colours: the drive, plasma and radiator marks keep them), then the shell's
# role tokens (#155/#158: near-black space, amber actions, cyan science detail, violet fiction; contrast ratios against
# --surface-1 #0C1118 in docs/WEB_IDENTITY.md). Pure accents are used for small marks and rules, never as large fills.
IDENTITY = [
    ('wf-charcoal', '#1B2633', 'deep spacecraft charcoal'),
    ('wf-ignition', '#D8EAFF', 'blue-white ignition'),
    ('wf-plasma', '#D99AC9', 'deuterium plasma pink'),
    ('wf-violet', '#8C83C5', 'plasma violet'),
    ('wf-radiator', '#FF843C', 'radiator orange'),
    ('bg', '#05070B', 'page: near-black space'),
    ('surface-0', 'rgba(8, 11, 16, 0.92)', 'reading sheet'),
    ('surface-1', '#0C1118', 'panel'),
    ('surface-2', '#131A24', 'raised card, hover'),
    ('surface-3', '#1B2532', 'selected'),
    ('line', '#222D3B', 'hairline'),
    ('line-strong', '#34445A', 'card edge'),
    ('control-edge', '#5A6E88', 'edge of a secondary control 3.6:1 (WCAG 1.4.11)'),
    ('ink', '#E6EDF5', 'body text 16.0:1'),
    ('ink-strong', '#F4F8FC', 'titles'),
    ('muted', '#9BA9B9', 'secondary text 7.9:1'),
    ('accent', '#74D7E8', 'science detail: eyebrows, rules, the identity mark 11.4:1'),
    ('accent-2', '#B9A9F2', 'fiction 9.0:1'),
    ('link', '#FFC56E', 'links and text actions 12.1:1'),
    ('action', '#F2A93B', 'primary action fill (label 9.5:1)'),
    ('action-hover', '#F6BA5E', ''),
    ('action-pressed', '#C9852A', 'pressed primary action (label 6.2:1)'),
    ('action-ink', '#14100A', ''),
    ('focus', '#D8EAFF', 'focus ring'),
    ('selected', '#74D7E8', 'selected control edge and text'),
    ('good', '#7FD39B', 'status: holds, closes, locked'),
    ('info', '#8FC1F0', 'status: working, calculated'),
    ('warn', '#E9B85A', 'status: prototype, assumed, conditional, open'),
    ('bad', '#FF7F73', 'status: fails, error'),
]
VIEWER_KEYS = ('wf-charcoal', 'wf-ignition', 'wf-plasma', 'wf-violet', 'wf-radiator', 'bg', 'surface-1', 'surface-2', 'line', 'line-strong',
               'control-edge', 'ink', 'ink-strong', 'muted', 'accent', 'link', 'action', 'action-ink', 'focus', 'selected', 'good', 'info', 'warn', 'bad')

# 2. Function: short site labels for the functional_colors keys (the registry's own label stays the long name and the title).
SHORT = {'STRUCTURE': 'Structure', 'SHIELD': 'Shielding', 'SENSORS_COMMS': 'EYE and sensors', 'HABITAT': 'Habitat and crew',
         'HYDROGEN': 'Hydrogen', 'DEUTERIUM': 'Deuterium', 'HELIUM3': 'Helium-3', 'HOT_RADIATOR': 'Hot radiators',
         'WARM_RADIATOR': 'Warm radiators', 'LOW_RADIATOR': 'Low-temperature radiators', 'MAIN_PROPULSION': 'Fusion propulsion',
         'RCS': 'Manoeuvring', 'POWER': 'Electrical power', 'SERVICE': 'Docking and service'}
# A topic about the whole ship (mass loop, mission, layout) has no single function: it takes the identity mark, labelled as such.
WHOLE_SHIP = ('SHIP', 'Whole ship', '#D8EAFF')

# Engineering topics -> function key: the subsystem each lab entry, problem, weakest link and breakthrough is mainly about (presentation;
# the research records are unchanged). WL-008 and P05 are radiation shielding, which the Blender registry folds into MAIN_PROPULSION
# (the shadow shield) and SHIELD (the forward dust shield); the site files them under SHIELD, the protection family (owner question in
# docs/WEB_IDENTITY.md).
TOPICS = {
    'fdp1-requirements': 'MAIN_PROPULSION', 'breakthrough-lab': 'SHIP', 'four-burn-mission': 'SHIP',
    'graded-thermal-blade': 'WARM_RADIATOR', 'fdp1': 'MAIN_PROPULSION', 'fiji-drive': 'MAIN_PROPULSION', 'redesign-layout': 'SHIP',
    'P01': 'MAIN_PROPULSION', 'P02': 'POWER', 'P03': 'MAIN_PROPULSION', 'P04': 'MAIN_PROPULSION', 'P05': 'SHIELD', 'P06': 'WARM_RADIATOR',
    'P07': 'HOT_RADIATOR', 'P08': 'HYDROGEN', 'P09': 'STRUCTURE', 'P10': 'SHIP', 'P11': 'SHIELD',
    'WL-001': 'MAIN_PROPULSION', 'WL-002': 'MAIN_PROPULSION', 'WL-003': 'SHIP', 'WL-004': 'MAIN_PROPULSION', 'WL-005': 'HOT_RADIATOR',
    'WL-006': 'STRUCTURE', 'WL-007': 'MAIN_PROPULSION', 'WL-008': 'SHIELD', 'WL-009': 'MAIN_PROPULSION',
    'BT-001': 'MAIN_PROPULSION', 'BT-002': 'STRUCTURE', 'BT-003': 'MAIN_PROPULSION', 'BT-004': 'HOT_RADIATOR', 'BT-005': 'MAIN_PROPULSION',
    'BT-006': 'POWER', 'BT-007': 'STRUCTURE',
}


def srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hexcolor(rgb, linear=True):
    return '#' + ''.join(f'{round((srgb(v) if linear else max(0.0, min(1.0, v))) * 255):02X}' for v in rgb[:3])


def function_colors():
    """key -> (short label, registry label, sRGB hex)."""
    return {k: (SHORT[k], label, hexcolor(rgba)) for k, (label, rgba, _) in PALETTE.items()}


def subsystem_colors():
    subs = tomllib.loads((ROOT / 'shots/m5_subsystems.toml').read_text())['subsystem']
    return [(s['id'], s['name'], hexcolor(s['color'], linear=False)) for s in subs]


def topic(key):
    """(css class, short label, long label) of an engineering topic id; None if the topic is not mapped."""
    fn = TOPICS.get(key)
    if fn is None:
        return None
    if fn == 'SHIP':
        return 'fn-SHIP', WHOLE_SHIP[1], 'Whole-ship topic: no single subsystem'
    short, label, _ = function_colors()[fn]
    return f'fn-{fn}', short, label


def topic_chip(key):
    t = topic(key)
    return f'<span class="fnchip {t[0]}" title="{t[2]}"><i aria-hidden="true"></i>{t[1]}</span>' if t else ''


# 3. Material: PMDS appearance swatches.
_MATERIALS = None


def materials():
    global _MATERIALS
    if _MATERIALS is None:
        cat = tomllib.loads((ROOT / 'data/materials/catalogue.toml').read_text())['material']
        app = tomllib.loads((ROOT / 'data/materials/appearances.toml').read_text())['appearance']
        first = {}
        for aid, a in app.items():
            first.setdefault(a['material'], (aid, a))
        _MATERIALS = (cat, first)
    return _MATERIALS


def material_chip(mid):
    """A material code with its PMDS swatch: its own first appearance, else its parent's (marked inherited), else a neutral 'none'."""
    cat, first = materials()
    m = cat.get(mid)
    if m is None:
        return f'<code>{mid}</code>'
    own, src = first.get(mid), mid
    if own is None and m.get('parent') in first:
        own, src = first[m['parent']], m['parent']
    name = m['name'].replace('"', '&quot;')
    if own is None:
        sw, note = '<i class="sw none" aria-hidden="true"></i>', 'no PMDS appearance recorded'
    else:
        aid, a = own
        cls = 'sw metal' if a.get('metallic', 0) >= 0.5 else 'sw'
        sw = f'<i class="{cls}" style="--mat:{hexcolor(a["base_color"])}" aria-hidden="true"></i>'
        note = f'appearance {aid}' + (f', inherited from {src}' if src != mid else '')
    return (f'<span class="mat" title="{name} · level {m.get("level", "?")} · {note}">{sw}<code>{mid}</code>'
            f'<span class="lvl">{m.get("level", "?")}</span></span>')


# ---------------------------------------------------------------------------------------------------------------- generated blocks
def site_block():
    lines = [f'{BEGIN} generated by tools/web_identity.py from functional_colors.py, m5_subsystems.toml and the PMDS appearances;',
             '   edit the generator, not this block (python3 tools/web_identity.py). */', ':root {']
    for name, value, note in IDENTITY:
        lines.append(f'  --{name}: {value};' + (f'  /* {note} */' if note else ''))
    lines.append('  /* engineering functions: sRGB of the Blender scene-linear review colours (functional_colors.PALETTE) */')
    for k, (short, label, hx) in function_colors().items():
        lines.append(f'  --fn-{k}: {hx};  /* {label} */')
    lines.append(f'  --fn-SHIP: var(--wf-ignition);  /* {WHOLE_SHIP[1]}: identity mark, no subsystem */')
    lines.append('  /* M5 subsystem overlay colours of the viewer holograms (shots/m5_subsystems.toml, sRGB) */')
    for sid, name, hx in subsystem_colors():
        lines.append(f'  --sub-{sid}: {hx};  /* {name} */')
    lines.append('}')
    lines.append(' '.join(f'.fn-{k} {{ --fn: var(--fn-{k}); }}' for k in [*PALETTE, 'SHIP']))
    lines.append(marks.css())
    lines.append(END)
    return '\n'.join(lines)


def viewer_block():
    lines = [f'{BEGIN} generated by tools/web_identity.py: the site identity tokens the viewer uses; do not edit by hand. */', ':root {']
    for name, value, note in IDENTITY:
        if name in VIEWER_KEYS:
            lines.append(f'  --{name}: {value};')
    lines.append('}')
    lines.append(END)
    return '\n'.join(lines)


TARGETS = {'web/site.css': site_block, 'web/viewer/viewer.css': viewer_block}


def apply(text, block):
    pattern = re.compile(re.escape(BEGIN) + r'.*?' + re.escape(END), re.S)
    if not pattern.search(text):
        raise ValueError('no <wf-identity> block')
    return pattern.sub(lambda _: block, text, count=1)


def stale(root=ROOT):
    """The target files whose generated block differs from the generator's output."""
    return [rel for rel, make in TARGETS.items() if apply((root / rel).read_text(), make()) != (root / rel).read_text()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='report stale blocks; change nothing')
    args = ap.parse_args()
    if args.check:
        bad = stale()
        print('identity blocks: ' + ('STALE ' + ', '.join(bad) if bad else 'current'))
        return 1 if bad else 0
    for rel, make in TARGETS.items():
        p = ROOT / rel
        new = apply(p.read_text(), make())
        if new != p.read_text():
            p.write_text(new)
            print('wrote', rel)
    return 0


if __name__ == '__main__':
    sys.exit(main())
