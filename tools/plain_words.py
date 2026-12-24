"""Plain words for the visitor pages: the project's shorthand is turned into what it means (issue 01 of the 2026-12-23 visitor review).

The simulation pages and the Engineering start page carry sentences that come out of study results, written with internal codes. `page_text`
rewrites the visible text of a built page and `data_text` the sentences of its JSON. Source records (a fold marked `basis`, tools/
story_fold.py), code and scripts keep their wording, because that is where the codes are looked up.
"""
import json
import re

CODE = r'(?:ENG|WL|SR|SP|OD|OD-B|FT|FD|FX|DPA|DUST|EC|XA|FTL|RAD|HAB|DS|MF|DEV|LC|VTX|BT|WSI|D)-[A-Z]?\d*[A-Z]?\d*(?:-[A-Z]?\d*[A-Z]?)*'
ISSUE = r'(?:PR |issue )?#\d+'
CITE = rf'(?:{CODE}|{ISSUE}|Q-[A-Z]+-\d+|ME-\d+|C-\d\d|U\d)'
RULES = [(re.compile(p), r) for p, r in (
    (rf'\s*\((?:see )?(?:owner )?{CITE}(?:(?:,| and| to|;| or) ?{CITE})*\)', ''),
    (r'\s*\(owner [^)]*\)', ''),
    (r'\b(?:FX|SR)-[A-Z]?\d+[a-z]? (?=\w)', ''),
    (r'(\d) ?G\b(?!\.?U)', r'\1 g'),
    (r'\bIGNITION canon\b', 'IGNITION setting'),
    (r'(?i)\bnothing (?:on this page|here) is canon\b', 'All of this is a what-if, not part of the official design'),
    (r'(?i)\bnot yet canon\b', 'not yet part of the official design'),
    (r'(?i)\bnot canon\b', 'a what-if, not part of the official design'),
    (r'\bFDP-1(?:\'s)? optimistic\b', 'an earlier study\'s optimistic'),
    (r'\bFDP-1\'s\b', 'the single-nozzle drive\'s'),
    (r'\bFDP-1\b', 'the single-nozzle drive'),
    (r'\b[Tt]he canon ([a-z])', r'the official \1'),
    (r'\bcanon ([a-z])', r'official \1'),
    (r'\bCanon ([a-z])', r'The official design \1'),
    (r'\bin canon\b', 'in the official design'),
    (r'\b(?:the )?canon\b', 'the official design'),
    (r'\bThe (?:approved|released) (?:Wayfarer \()?WSI-1\.1\)?(?: ship)?\b', 'Today\'s ship'),
    (r'\b(?:the )?(?:released )?WSI-1\.1 ship\b', 'today\'s ship'),
    (r'\b(?:the )?(?:released )?WSI-1\.1\'s\b', 'today\'s ship\'s'),
    (r'\b(?:the )?(?:released )?WSI-1\.[01]\b(?: \(released ship\))?', 'today\'s ship'),
    (r'\b[Mm]ission ledger\b', 'mission numbers'),
    (r'\b[Mm]ass ledger\b', 'mass budget'),
    (r'\bcoupled ledger\b', 'coupled balance'),
    (r'\bledgers\b', 'balances'),
    (r'\bledger\b', 'balance'),
    (r'\bLedger\b', 'Balance'),
    (r'\bScience Baseline\b', 'physics today'),
    (r'\bFiction Deltas?\b', 'fictional advance'),
    (r'\bPROTOTYPE\b', 'our own choice'),
    (r'\bTrack F\b', 'fiction'),
    (r'\bTrack R\b', 'research'),
    (r'\bProject FORTRESS\b', 'the hard-burn studies'),
    (r'\bFortress-F\b', 'the braced ship'),
    (r'\bFortress-S\b', 'the 3 g ship'),
    (r'\bFORTRESS\b', 'the bracing'),
    (r'\bT0\d V4\b|\bVertex V4\b', 'the full package'),
    (r'\bDPA-\d\'s\b', 'the first estimate\'s'),
    (r'\bDPA-\d\b', 'the first estimate'),
    (r'\bDUST-\d\b', 'the dust study'),
    (r'\bFD-DPA-P\b', 'the charged plume'),
    (r'\bFD-S1\b', 'the surge trade'),
    (r'\bVertex \d\.\d+[A-F]?(?:[–-]\d\.\d+)?(?: Phase [A-Z])? (stud(?:y|ies))\b', r'earlier engine \1'),
    (r'\bVertex \d\.\d+[A-F]?(?: Phase [A-Z])?(?:\'s)?\b', 'an earlier engine study'),
    (r'\bGate 2\b', 'the last review'),
    (r'\bPSA\b', 'structure study'),
    (r'\bISSA\b', 'systems study'),
    (r'\bFDA\b', 'drive study'),
    (r'\bMAT2-F\b', 'the mixed-material frame'),
    (r'\bFG-(\d)', r'shape \1'),
    (r'\bSTN-002\b', 'the station'),
    (r'\bPMDS\b', 'the material tables'),
    (r'\bowner-selected\b', 'chosen'),
    (r'\bowner decision open\b', 'not decided yet'),
    (r'\buntil the owner confirms it\b', 'until it is confirmed'),
    (r'\bEC-1 reconciled ship\b', 'today\'s ship'),
)]
SKIP = re.compile(r'(<(script|style|code)\b.*?</\2>|<!--.*?-->|<[^>]*>)', re.S)


def sentence(text):
    for pattern, plain in RULES:
        text = pattern.sub(plain, text)
    return re.sub(r'(^|[.!?] )(today\'s ship|the braced ship|the 3 g ship|the first estimate|the dust study|the single-nozzle drive|our own choice|physics today|fictional advance|an earlier engine study|the official)', lambda m: m.group(1) + m.group(2)[0].upper() + m.group(2)[1:], text)


SOURCE_FOLD = r'<details class="(?:fold basis|[\w -]*wos-facts-src)'


def outside_basis(markup):
    """The markup as (plain part, kept part) pairs: a basis fold with everything nested in it is kept."""
    start = 0
    for m in re.finditer(SOURCE_FOLD, markup):
        if m.start() < start:
            continue
        depth, end = 0, len(markup)
        for t in re.finditer(r'<details\b|</details>', markup[m.start():]):
            depth += 1 if t.group(0) != '</details>' else -1
            if depth == 0:
                end = m.start() + t.end()
                break
        yield markup[start:m.start()], markup[m.start():end]
        start = end
    yield markup[start:], ''


def page_text(markup):
    out = []
    for open_part, basis in outside_basis(markup):
        pieces, last = [], 0
        for m in SKIP.finditer(open_part):
            pieces += [sentence(open_part[last:m.start()]), m.group(0)]
            last = m.end()
        out += pieces + [sentence(open_part[last:]), basis]
    return re.sub(r'([.!?]</b> )([a-z])', lambda m: m.group(1) + m.group(2).upper(), ''.join(out))


def data_text(value):
    if isinstance(value, dict):
        return {k: data_text(v) for k, v in value.items()}
    if isinstance(value, list):
        return [data_text(v) for v in value]
    return sentence(value) if isinstance(value, str) and ' ' in value and '/' not in value.split(' ')[0] else value


INLINE_DATA = re.compile(r'(<script type="application/json"[^>]*>)(.*?)(</script>)', re.S)


def compact(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False)


def rewrite(folder):
    """The page of one folder, with the data inside it and the JSON its script reads."""
    index = folder / 'index.html'
    markup = INLINE_DATA.sub(lambda m: m.group(1) + compact(data_text(json.loads(m.group(2)))).replace('</', '<\\/') + m.group(3), index.read_text())
    index.write_text(page_text(markup))
    for data in folder.glob('*.json'):
        data.write_text(compact(data_text(json.loads(data.read_text()))) + '\n')
