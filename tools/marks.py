"""The public evidence marks of the website: five marks, one meaning each, and the finer classes that sit under them.

Every claim label on the site (`st st-*`, `cls *`, `cl cl-*`, `bt bt-ev-*`) shows its public mark first and its own finer word second.
The stylesheet does that from the class alone (`css()` below, in the generated block of web/site.css), so a label written by a page
generator and one written by a simulation's script look the same. The legend page (`labels/`, tools/site_frame.py) is written from the same
tables, so it always explains exactly the words the site uses. A label of no mark is the state of a record, not a claim about the ship."""
from html import escape

MARKS = {
    'phys': ('●', 'Physics', 'established physics or a published measurement', 'accent', 'solid'),
    'model': ('◐', 'Model', 'our own calculation, simulation or estimate', 'accent', 'dashed'),
    'target': ('◇', 'Target', 'a design value or requirement, not a demonstrated capability', 'ink', 'solid'),
    'open': ('○', 'Open', 'not resolved yet: nobody has shown it works', 'warn', 'solid'),
    'fic': ('✦', 'Fiction', "a declared assumption beyond today's engineering", 'accent-2', 'dotted'),
}

FINE = {
    'phys': {
        'KNOWN': 'established science', 'THEORY': 'follows from established theory', 'THEORETICAL': 'follows from established theory',
        'MEASURED': 'measured in an experiment', 'MEASURED_REFERENCE': 'measured on existing hardware', 'DEMONSTRATED': 'shown to work in practice',
        'LITERATURE': 'taken from published work', 'LITERATURE_RANGE': 'a range found in published work', 'LITERATURE_SUPPORTED': 'backed by published work',
    },
    'model': {
        'MODEL': 'from our own model', 'CALCULATED': 'calculated from the design values', 'DERIVED': 'follows from other design values by a formula',
        'ANALYTIC': 'calculated by hand formulas', 'ESTIMATE': 'a reasoned estimate', 'FITTED': 'a curve fitted to measured data',
        'EXTRAPOLATION': 'carried beyond the range that was tested', 'EXTRAPOLATED': 'carried beyond the range that was tested',
        'ASSUMED': 'an input we chose in order to calculate', 'INFERRED': 'worked out from the drawings', 'SIMULATION': 'the result of a simulation',
        'RESEARCH': 'from one of our studies, not part of the approved ship', 'DIAGNOSTIC': 'a check on the model itself',
        'ANALYTICALLY_SIZED': 'sized by calculation', 'CONDITIONALLY_SIZED': 'sized, if the stated conditions hold',
        'FEA_SCREENED': 'checked with a structural computer model', 'RAY_TRACED': 'followed ray by ray in a computer model',
        'REDUCED_MODEL': 'from a simplified computer model', 'REDUCED_PLASMA_MODEL': 'from a simplified plasma model',
        'COUPLED_CAVITY_MODEL': 'from a coupled computer model', 'VACUUM_FIELD_SOLVED': 'magnetic field calculated without plasma',
        'PARTICLE_TRAJECTORY_SCREENED': 'checked with single-particle paths', 'SCREENING_BOUND': 'a calculated limit',
        'BRACKETED': 'calculated between two limits', 'TRANSCRIBED': 'carried over from an earlier study',
    },
    'target': {
        'SPEC': 'set in the ship specification', 'REQUIREMENT': 'what the design has to reach', 'LOCKED': 'fixed in the design',
        'BASELINE': 'the current reference value', 'WORKING': 'in use for now, may change', 'CANDIDATE': 'proposed, not approved',
        'RELEASED': 'part of the approved ship', 'CANON': 'fixed in the design', 'CANON_WORKING': 'in use for now, may change',
        'PROTOTYPE': 'our own first choice, without a source yet', 'ENGINEERING_PROTOTYPE': 'our own first choice, without a source yet',
        'PROVISIONAL': 'in use for now, may change', 'PROPOSED_FOR_AUTHOR_APPROVAL': 'proposed, not approved',
    },
    'open': {
        'OPEN': 'not resolved yet', 'UNRESOLVED': 'not resolved yet', 'SPECULATIVE': 'an idea without a demonstration',
        'EXTREME_SPECULATIVE': 'an idea far from any demonstration', 'UNVERIFIED': 'nobody has confirmed it',
        'UNSIZED': 'not calculated yet', 'BLOCKED': 'cannot go on until something else is solved', 'DETACHMENT_OPEN': 'not resolved yet',
        'MATERIAL_LIMIT_OPEN': 'waits on a material limit', 'PLASMA_COUPLING_OPEN': 'not resolved yet', 'THRUST_UNPROVEN': 'thrust not shown yet',
        'PROMISING_NOT_DEMONSTRATED': 'promising, not demonstrated', 'NOT_RUN': 'not calculated yet',
    },
    'fic': {
        'FICTION': "beyond today's engineering", 'FICTIONAL': "beyond today's engineering", 'FICTIONAL_ASSUMPTION': "beyond today's engineering",
        'PROPOSED': "a proposed technology beyond today's engineering", 'STORY': 'comes from the fictional setting',
    },
}
RECORD_STATES = {'Active': 'work on it goes on', 'Parked': 'stopped, may be taken up again', 'Promoted': 'its result went into the approved ship',
                 'Superseded': 'a later piece of work replaced it', 'Hold': 'not cleared for use'}
PICTURES = {'Model': 'rendered from the design model of the ship', 'Simulation': 'a frame of a running simulation',
            'Schematic': 'a simplified drawing', 'Illustrative': 'shows an idea, not the ship itself'}
SAME_WORD = ('KNOWN', 'OPEN', 'MODEL', 'FICTION')
MARK_OF = {word: mark for mark, words in FINE.items() for word in words}


def mark(key, text=None):
    """One public mark on its own, as a page's own chip."""
    glyph, name, meaning, *_ = MARKS[key]
    return f'<span class="ev ev-{key}" title="{escape(meaning, quote=True)}">{glyph} {escape(text or name)}</span>'


def key_line(prefix):
    """The one small link of a detail page that says how far to trust it: it opens the five marks in place, each with its entry on the
    legend page."""
    rows = ''.join(f'<li><a class="ev ev-{k}" href="{prefix}labels/#{k}" data-mark="{k}">{m[0]} {m[1]}</a> {escape(m[2])}</li>' for k, m in MARKS.items())
    return (f'<details class="how-sure"><summary>How sure is this?</summary><p>Five marks say how far to trust a statement.</p><ul>{rows}</ul>'
            f'<p><a href="{prefix}labels/">What the labels mean</a></p></details>')


def _selectors(words):
    return ','.join(f'.st-{w},.cls.{w},.cl-{w},.bt-ev-{w}' for w in words)


def css():
    """The stylesheet that puts the public mark in front of a finer label, from the label's class alone."""
    lines = ['/* public evidence marks (tools/marks.py): the mark first, the finer word after it */']
    for key, (glyph, name, _, colour, edge) in MARKS.items():
        lines.append(f':is({_selectors(FINE[key])}) {{ --mark: {key}; --mark-t: "{glyph} {name}"; --mark-c: var(--{colour}); --mark-b: {edge}; }}')
    lines.append(f':is({_selectors(SAME_WORD)}) {{ font-size: 0; }}')
    lines.append(f':is({_selectors(SAME_WORD)})::before {{ margin: 0; }}')
    return '\n'.join(lines)
