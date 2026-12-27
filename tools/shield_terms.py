"""Viewer-facing names of Wayfarer's dust protection (owner 2026-12-12, issue #77; first used by DUST-6, #67).

Pages, captions and in-ship labels say Bow Shield, Stern Shield, Rim Back Cover and Engine Armour. Older lab records, committed films and
stable identifiers (object names, IDs, TOML keys, routes, URL parameters) keep their original words; `viewer()` turns such a record
sentence into the current names when a page shows it, and `LEGACY` is the alias table the pages print. Standard library only.
"""
import re

# The specific terms first, then any remaining Brow (the bow shield itself). Strike Net and Dust Protection System are unchanged.
RENAME = [('Stern Brow', 'Stern Shield'), ('Brow skirt', 'Shield Skirt'), ('Stern annulus', 'Stern Shield'), ('cowl armour', 'Engine Armour'),
          ('cowl lips', 'Engine Armour lips'), ('Engine-front sacrificial armour', 'Engine Armour')]
LEGACY = [('Bow Shield', 'the Brow: the 90 m forward shield; its disruptor layer is now the front layers on seven lances'),
          ('Stern Shield', 'Stern Brow (DUST-5), stern annulus (DUST-4)'), ('Rim Back Cover', 'replaces the Shield Skirt or Brow skirt (DUST-5), a separate ring behind the Bow Shield that the ship no longer has'),
          ('Engine Armour', 'cowl armour, cowl lips and Crown-face facing (DUST-5), engine-front sacrificial armour (DUST-4)')]


def viewer(text):
    """One sentence under the current names."""
    if not isinstance(text, str):
        return text
    for a, b in RENAME:
        text = text.replace(a, b)
    return re.sub(r'\bBrow\b', 'Bow Shield', text)


def apply(obj):
    """Every string value of a site data object under the current names; keys and non-strings unchanged."""
    if isinstance(obj, dict):
        return {k: apply(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [apply(v) for v in obj]
    return viewer(obj)


def legend_html(esc):
    """A short 'earlier name' disclosure for pages that show older records or films."""
    rows = ''.join(f'<li><b>{esc(a)}</b>: {esc(b)}</li>' for a, b in LEGACY)
    return (f'<details class="terms"><summary>Earlier names</summary><p class="meta">Older lab records, the committed films and part names '
            f'keep the earlier words.</p><ul class="plain meta">{rows}</ul></details>')
