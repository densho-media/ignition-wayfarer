"""The Equipment page (web/equipment/): every drone and robot of the ship as a card, and one window per machine with its jobs, its 3D model
and its facts. Counts and sizes come from [drones] of the ship's parameters, the robots' own geometry and data/eva_drone.toml; a machine
joins the page with one entry of MACHINES, its picture and its model.

  python3 tools/equipment_cards.py <renders dir>      # <id>.png of presentation/drone_preview.py --views cards -> web/equipment/pictures/
"""
import functools
import html
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'web/equipment'
PICTURE_WIDTHS_PX = (480, 960)
SMALL_COUNTS = ('no', 'one', 'two', 'three', 'four', 'five')
sys.path[:0] = [str(ROOT / 'src/wayfarer'), str(ROOT / 'tools')]

TASKS = {'inspect': 'Find damage', 'repair': 'Repair', 'carry': 'Carry things', 'crew': 'Help the crew'}

MACHINES = [
    {'id': 'dr-iva-01', 'slug': 'survey-flyer', 'name': 'Survey flyer', 'place': 'Inside', 'tasks': ('inspect', 'crew'),
     'line': 'Flies through the rooms on small fans and checks that all is well.',
     'jobs': ((None, 'Checks the air and listens for strange sounds'), (None, 'Looks for leaks and counts the stores'),
              ('undock_survey', 'Leaves its dock and flies to a room'), ('perch', 'Holds on to a handrail to save power')),
     'moves': 'Flies on fans while nothing has weight', 'home': 'Beside the storeroom, in the part of the ship that does not turn',
     'today': 'Astrobee and Int-Ball2 already fly inside the International Space Station.'},
    {'id': 'dr-iva-02', 'slug': 'house-rover', 'name': 'House rover', 'place': 'Inside', 'tasks': ('carry', 'crew'),
     'line': 'Drives through a crew ring and brings what is needed.',
     'jobs': (('drive', 'Drives along the floor of the ring'), ('arm_pick', 'Picks up a box and swaps used cartridges'), (None, 'Helps with the plants in the garden')),
     'moves': 'Drives on four wheels, held by a guide in the floor', 'home': 'One in the floor of each crew ring',
     'today': 'Robots have learned such housework on the International Space Station. None has driven in a turning ring yet.'},
    {'id': 'dr-iva-03', 'slug': 'duct-crawler', 'name': 'Duct crawler', 'place': 'Inside', 'tasks': ('inspect',),
     'line': 'Creeps through air ducts and cable channels that no hand can reach.',
     'jobs': (('crawl', 'Creeps along the narrow channel'), ('probe_inspect', 'Lowers a probe and sniffs for leaks'),
              ('jam_recover', 'Gets stuck and is pulled out on a line')),
     'moves': 'Crawls on tracks', 'home': 'In the ducts of both gardens, and beside the storeroom',
     'today': 'We know of nothing like it that has flown in space.'},
    {'id': 'dr-eva-01', 'slug': 'shield-crawler', 'name': 'Shield crawler', 'place': 'Outside', 'tasks': ('repair', 'inspect', 'carry'),
     'line': 'Rides behind the Bow Shield and cares for panels and telescopes.',
     'jobs': (('traverse', 'Rides along the back of the shield'), ('periscope', 'Raises a camera to look over the beams'),
              ('oru_exchange', 'Swaps a worn part for a new one')),
     'moves': 'Rides on two rails, always behind the shield and never in front of it', 'home': 'Four docks behind the Bow Shield',
     'today': 'The International Space Station moves its arm on a rail cart, and the robot Dextre swaps parts there.'},
    {'id': 'dr-eva-02', 'slug': 'radiator-crawler', 'name': 'Radiator crawler', 'place': 'Outside', 'tasks': ('inspect', 'repair'),
     'line': 'Searches the feet of the big radiators for leaks, once they are cold.',
     'jobs': (('thermal_survey', 'Checks that the radiator is cold enough'), ('leak_scan', 'Sweeps along the pipes to find a leak'),
              ('valve_service', 'Turns a valve to close it')),
     'moves': 'Rides on two rails behind its own heat shield', 'home': 'One at the foot of each radiator, a spare on the hull',
     'today': 'A robot tool on the International Space Station has already found a leak of ammonia this way.'},
    {'id': 'dr-eva-03', 'slug': 'hull-crawler', 'name': 'Hull crawler', 'place': 'Outside', 'tasks': ('carry', 'inspect', 'crew'),
     'line': 'Carries tools along the hull and fetches other robots that are stuck.',
     'jobs': (('inspect', 'Looks over the frame and the cables'), ('tool_present', 'Works with a tool beside the rail'),
              ('handoff', 'Hands a tool to somebody in a spacesuit'), (None, 'Tows a broken robot home')),
     'moves': 'Rides on two rails along the hull', 'home': 'Three docks along the hull',
     'today': 'The rail cart of the International Space Station does this work with a crew at the controls.'},
    {'id': 'dr-eva-04', 'slug': 'engine-inspector', 'name': 'Engine inspector', 'place': 'Outside', 'tasks': ('inspect',),
     'line': 'Looks at the engines from a safe distance after they are shut down.',
     'jobs': (('traverse', 'Rides to the end of the hull'), ('boom_survey', 'Stretches out its long camera arm without touching anything')),
     'moves': 'Rides on one rail, wrapped in gold foil against cold and heat', 'home': 'Two docks at the end of the hull, in front of the engines',
     'today': 'We know of nothing like it that has flown in space.'},
    {'id': 'dr-fix-01', 'slug': 'front-arm', 'name': 'Front arm', 'place': 'Outside', 'tasks': ('repair', 'carry'),
     'line': 'A robot arm behind the Bow Shield for work that needs a steady hand.',
     'jobs': (('unstow', 'Unfolds from its rest'), ('capture', 'Takes hold of a part and puts it away')),
     'moves': 'Stays in one place and turns in its joints', 'home': 'Behind the Bow Shield, near its middle',
     'today': 'Canadarm2 and Dextre have worked on the International Space Station for many years.'},
    {'id': 'dr-fix-02', 'slug': 'rear-arm', 'name': 'Rear arm', 'place': 'Outside', 'tasks': ('repair', 'carry'),
     'line': 'The same arm at the other end of the ship, with a hood against the heat.',
     'jobs': (('unstow', 'Unfolds from its rest'), ('capture', 'Catches a robot that is stuck and brings it in')),
     'moves': 'Stays in one place and turns in its joints', 'home': 'At the end of the hull, in front of the engines',
     'today': 'Canadarm2 and Dextre have worked on the International Space Station for many years.'},
    {'id': 'eva-companion', 'slug': 'companion-drone', 'name': 'Companion drone', 'place': 'Outside', 'tasks': ('crew', 'inspect', 'repair', 'carry'),
     'line': 'Rides on the spacesuit and flies ahead to look or to help.',
     'jobs': ((None, 'Moves the astronaut with its small gas jets'), (None, 'Flies off alone to look at a spot or to light it'),
              (None, 'Holds and hands over tools with its two arms'),
              (None, 'Brings full nitrogen bottles to an astronaut outside and takes the empty ones home')),
     'moves': 'Flies on small jets of cold nitrogen gas', 'home': 'On the back of a spacesuit, or in its socket beside the main airlock',
     'today': 'Astronauts flew with gas jets on their backs in 1984. A helper with arms is new.', 'go': ('../exterior/', 'Go outside')},
    {'id': 'transport-drone', 'slug': 'transport-drone', 'name': 'Transport drone', 'place': 'Outside', 'tasks': ('crew', 'carry'),
     'line': 'An open platform that carries an astronaut along the ship.',
     'jobs': ((None, 'Comes when it is called and locks the boots to its deck'), (None, 'Flies round the ship and lets the astronaut off at the chosen place'),
              (None, 'Has room behind the rider for repair parts')),
     'moves': 'Flies on 24 jets of cold nitrogen gas, while the engines rest', 'home': 'On a tank near the main airlock, where it also fills up',
     'today': 'Astronauts have stood on the end of robot arms, held by their boots. A flying platform is new.', 'go': ('../exterior/', 'Go outside')},
]
NOT_DECIDED = 'How strong and how fast it is, and how long it runs on one charge.'


@functools.cache
def _fleet():
    import drone_bodies
    spec, bodies = drone_bodies.load(ROOT)
    rows, _ = drone_bodies.check(spec, bodies)
    return {c['id']: {**c, 'size_m': rows[c['id']]['stowed_m']} for c in spec['drones']['classes']}


@functools.cache
def _fleet_robot(ident):
    body = _fleet()[ident.upper()]
    return {'size_m': body['size_m'], 'size_term': 'Size, folded', 'on_board': f'{body["active"] + body["reserve"]} on board',
            'count': _count_words(body['active'], body['reserve']), 'not_decided': NOT_DECIDED,
            'record': f'{ident.upper()} in [drones] of data/wayfarer_3d.toml and data/drone_bodies.toml; forms and sizes are PROTOTYPE, every performance value is OPEN'}


@functools.cache
def _companion():
    import eva_system
    body = tomllib.loads((ROOT / 'data/eva_drone.toml').read_text())['body']
    height_m = max(z for _, z in body['form']['profile_m'])
    return {'size_m': (body['length_m'], 2 * body['half_width_nose_m'], height_m), 'size_term': 'Size, folded', 'on_board': '1 per spacesuit',
            'count': 'One for each spacesuit on a walk', 'weight': f'{eva_system.budget()["drone_wet_kg"]:.0f} kg with its gas',
            'not_decided': 'How long its battery lasts at work, and how much nitrogen the ship can spare for refills.',
            'record': 'data/eva_drone.toml, docs/WAYFARER_EVA_SYSTEM.md; the refill is [refill] of data/eva_ops.toml, PROTOTYPE'}


@functools.cache
def _transport():
    spec = tomllib.loads((ROOT / 'data/eva_ops.toml').read_text())['transport']
    width_m, _, length_m = spec['deck_m']
    return {'size_m': (length_m, width_m), 'size_term': 'Size of its deck', 'on_board': '1 on board', 'count': 'One',
            'weight': f'about {sum(spec["dry_parts_kg"].values()):.0f} kg without its gas',
            'not_decided': 'How much nitrogen the ship can spare for its flights, and which repair parts it will carry.',
            'record': '[transport] of data/eva_ops.toml, docs/EVA_OPERATIONS.md; PROTOTYPE, its weights are estimates'}


OWN_RECORDS = {'eva-companion': _companion, 'transport-drone': _transport}


def _body(q):
    return OWN_RECORDS[q['id']]() if q['id'] in OWN_RECORDS else _fleet_robot(q['id'])


def _count_words(active, reserve):
    return f'{SMALL_COUNTS[active]} at work'.capitalize() + (f', {SMALL_COUNTS[reserve]} spare' if reserve else '')


def _size_words(size_m):
    return ' × '.join(f'{100 * v:.0f}' for v in size_m) + ' cm'


def _facts(q):
    body = _body(q)
    rows = [('How many', body['count']), (body['size_term'], _size_words(body['size_m'])), *([('Weight', body['weight'])] if 'weight' in body else []),
            ('How it moves', q['moves']), ('Where it lives', q['home']), ('Today', q['today']), ('Not decided yet', body['not_decided'])]
    return ''.join(f'<div><dt>{term}</dt><dd>{html.escape(text)}</dd></div>' for term, text in rows)


def _picture(q, sizes, alt=''):
    sources = ', '.join(f'pictures/{q["slug"]}-{w}.webp {w}w' for w in PICTURE_WIDTHS_PX)
    return (f'<img src="pictures/{q["slug"]}-{PICTURE_WIDTHS_PX[-1]}.webp" srcset="{sources}" sizes="{sizes}" width="960" height="540" '
            f'alt="{html.escape(alt)}" decoding="async"')


def _card(q):
    return (f'<li class="robot" data-tasks="{" ".join(q["tasks"])}"><a href="#{q["slug"]}">'
            f'{_picture(q, "(min-width: 1200px) 20vw, (min-width: 900px) 25vw, 50vw")}>'
            f'<span class="robot-t"><b>{q["name"]}</b><span>{html.escape(q["line"])}</span><small>{q["place"]} · {_body(q)['on_board']}</small></span></a></li>')


def _job(action, words, icon):
    if not action:
        return f'<li>{html.escape(words)}</li>'
    return f'<li><button type="button" class="secondary" data-action="{action}">{icon("film")}<span>{html.escape(words)}</span></button></li>'


def _source(q):
    import story_fold
    return story_fold.fold('Source', f'<p>{html.escape(_body(q)['record'])}.</p>', basis=True)


def _window(q, before, after, icon):
    jobs = ''.join(_job(action, words, icon) for action, words in q['jobs'])
    go = f'<p><a class="button" href="{q["go"][0]}">{icon("eva")} {q["go"][1]}</a></p>' if 'go' in q else ''
    return (f'<dialog class="robot-window" id="{q["slug"]}" aria-labelledby="{q["slug"]}-h"><div class="robot-stage" data-model="models/{q["id"]}.glb">'
            f'{_picture(q, "(min-width: 900px) 60vw, 100vw", q["name"])} loading="lazy">'
            f'<p class="robot-says" role="status"></p><button type="button" class="secondary robot-turn">{icon("turn")} Turn it in 3D</button></div>'
            f'<div class="robot-about"><h2 id="{q["slug"]}-h">{q["name"]}</h2><p class="robot-line">{html.escape(q["line"])}</p>{go}'
            f'<h3>What it does</h3><ul class="robot-jobs">{jobs}</ul><dl>{_facts(q)}</dl>'
            f'{_source(q)}</div>'
            f'<nav class="robot-nav" aria-label="Other machines"><a href="#{before["slug"]}" aria-label="Back to {before["name"]}">{icon("back")}</a>'
            f'<a href="#{after["slug"]}" aria-label="On to {after["name"]}">{icon("arrow")}</a>'
            f'<button type="button" class="secondary" data-close aria-label="Close">{icon("close")}</button></nav></dialog>')


def cards(icon):
    filters = ''.join(f'<button type="button" class="secondary" data-task="{key}" aria-pressed="{str(not key).lower()}">{words}</button>'
                      for key, words in (('', 'All'), *TASKS.items()))
    windows = ''.join(_window(q, MACHINES[i - 1], MACHINES[(i + 1) % len(MACHINES)], icon) for i, q in enumerate(MACHINES))
    return (f'<div class="robot-tasks" role="group" aria-label="Show the machines for one task" hidden>{filters}</div>'
            f'<ul class="robots">{"".join(map(_card, MACHINES))}</ul>{windows}')


def pack(renders):
    from PIL import Image
    (PAGE / 'pictures').mkdir(parents=True, exist_ok=True)
    for q in MACHINES:
        png = Path(renders) / f'{q["id"]}.png'
        if not png.exists():
            continue
        for width in PICTURE_WIDTHS_PX:
            out = PAGE / 'pictures' / f'{q["slug"]}-{width}.webp'
            Image.open(png).convert('RGB').resize((width, width * 9 // 16), Image.LANCZOS).save(out, quality=80, method=6)
            print(out.relative_to(ROOT), out.stat().st_size)


if __name__ == '__main__':
    pack(sys.argv[1])
