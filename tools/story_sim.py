"""The layout every simulation page shares: a title line, the simulation directly below it, then the text and the labels about it."""

import re

SIMULATION = re.compile(r'<section (?:class="(?:ign|burn|build|compare)[ "]|id="builder")')
SECTION_EDGE = re.compile(r'<(/?)section\b')


def simulation_span(body):
    """Where the page's simulation section starts and ends, nested sections included."""
    start = SIMULATION.search(body).start()
    depth = 0
    for edge in SECTION_EDGE.finditer(body, start):
        depth += -1 if edge[1] else 1
        if not depth:
            return start, body.index('>', edge.end()) + 1
    raise ValueError('the simulation section is never closed')


def arrange(body, line, guide):
    start, end = simulation_span(body)
    before, simulation, after = body[:start], body[start:end], body[end:]
    header = re.search(r'<header>(.*?)</header>', before, re.S)
    title = re.search(r'<h1>(.*?)</h1>', header[1], re.S)
    introduction = re.sub(r'<p class="eyebrow">.*?</p>', '', header[1].replace(title[0], ''), count=1, flags=re.S)
    figures = before[header.end():]
    return (f'<header class="sim-title">{title[0]}<p>{line}</p></header>\n{simulation}\n{guide}\n<!--wos:journey-->\n'
            f'<section class="sim-about"><h2>About this simulation</h2>{introduction}{figures}</section>\n{after}')
