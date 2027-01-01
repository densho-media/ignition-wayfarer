"""The layout every simulation page shares: one question, answered in three steps (docs/WOS.md, section 9).

Watch and Try take the first screen: the question, one picture, one or two sentences and the button to the next step. Go deeper lies below
in two closed lines: the full lab, which shows every control of the simulation around the same picture, and the numbers.
web/engineering/question.js runs the steps, web/engineering/questions/<page>.js lists them.
"""

import re

import story_fold

SIMULATION = re.compile(r'<section (?:class="(?:ign|burn|build|compare)[ "]|id="builder")')
STAGE = re.compile(r'\bclass="(?:[^"]* )?(?:stage|[a-z]+-stage)[ "]')
NUMBERS = 'The numbers and the studies'


def simulation_span(body):
    """Where the page's simulation section starts and ends, nested sections included."""
    start = SIMULATION.search(body).start()
    depth = 0
    for edge in re.finditer(r'<(/?)section\b', body[start:]):
        depth += -1 if edge[1] else 1
        if not depth:
            return start, body.index('>', start + edge.end()) + 1
    raise ValueError('the simulation section is never closed')


def mark_picture(simulation):
    """The simulation with its picture and every element around the picture marked, so that the steps can show the picture alone."""
    around, open_tags = {}, []
    for tag in story_fold.TAG.finditer(simulation):
        closing, name, attributes = tag[1], (tag[2] or '').lower(), tag[3] or ''
        if not name:
            continue
        if closing:
            open_tags.pop()
            continue
        inside_picture = any(around.get(position) == 'picture' for position in open_tags)
        if STAGE.search(attributes) and not inside_picture:
            around.update({position: 'around' for position in open_tags})
            around[tag.start(3)] = 'picture'
        if name not in story_fold.VOID and not attributes.rstrip().endswith('/'):
            open_tags.append(tag.start(3))
    if 'picture' not in around.values():
        raise ValueError('the simulation has no picture (an element with a stage class)')
    for position in sorted(around, reverse=True):
        simulation = f'{simulation[:position]} data-q="{around[position]}"{simulation[position:]}'
    return simulation


def with_poster(simulation, thumb, up):
    """A picture that waits for a press shows the still of its card until then."""
    gate = re.search(r'<div class="(?:[^"]* )?gate"[^>]*>', simulation)
    if not gate or '<img' in simulation[gate.end():gate.end() + 200]:
        return simulation
    return f'{simulation[:gate.end()]}<img class="q-poster {thumb}" src="{up}thumbs/{thumb}-960.webp" alt="" width="960" height="540">{simulation[gate.end():]}'


def arrange(body, simulation, following, up):
    """The page of one simulation from its plain body; `following` is the simulation that asks the next question, if any."""
    start, end = simulation_span(body)
    before, picture, after = body[:start], body[start:end], body[end:]
    header = re.search(r'<header>(.*?)</header>', before, re.S)
    introduction = re.sub(r'<p class="eyebrow">.*?</p>|<h1>.*?</h1>', '', header[1], flags=re.S)
    onward = (f'<a class="button" id="q-onward" href="{up}{following["href"]}" hidden>Next question: {following["title"]}</a>' if following else
              f'<a class="button" id="q-onward" href="{up}simulations/" hidden>Choose another question</a>')
    return f'''<header class="q-head"><h1>{simulation["title"]}</h1></header>
<div class="q" id="q" data-mode="steps">
<div class="q-labhead"><h2><span aria-hidden="true">{simulation["title"]}</span> The full lab</h2><button type="button" class="secondary" id="q-steps">Back to the steps</button></div>
{with_poster(mark_picture(picture), simulation['thumb'], up)}
<div class="q-guide">
<div class="q-words"><p class="q-say" id="q-say" aria-live="polite"></p><p class="q-ask" id="q-ask"></p></div>
<div class="q-row"><button type="button" id="q-go">Next</button>{onward}<button type="button" class="secondary" id="q-back" hidden>Back</button><span class="q-count" id="q-count"></span></div>
</div>
</div>
<div class="q-deep" id="q-deep">
<button type="button" class="q-line" id="q-lab" aria-expanded="false" aria-controls="q">Go deeper: the full lab</button>
<details class="q-numbers" id="numbers"><summary>{NUMBERS}</summary><div class="q-numbers-in">
<section class="sim-about">{introduction}{before[header.end():]}</section>
{after}</div></details>
</div>
<!--wos:journey-->'''
