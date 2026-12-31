"""The top of the Engineering page: the ship in one picture with five named parts, and each part opens its own picture, a few words and one
experiment. Ship and engine are pictures of the model; the trip and the ring are drawings whose numbers come from the parameters and the
mission replay."""
import json
import math
from html import escape as esc
from pathlib import Path

import engine_picture
import story_engine

ROOT = Path(__file__).resolve().parents[1]
SIDE = '../thumbs/ship-side-1920.webp'
SIDE_SMALL = '../thumbs/ship-side-960.webp'
SIDE_WIDTH, SIDE_HEIGHT = 1920, 640
SIDE_SHIP_PIXELS = 1720        # from the engine exits to the bow of the shield in the ship-side picture
AIRLINER_LENGTH_M = 71
SIDE_LABELS = (('engines', 'Engines', 235, 245), ('radiators', 'Radiators', 700, 260), ('rings', 'Living rings', 1245, 225), ('tanks', 'Hydrogen tanks', 1480, 235),
               ('shield', 'Bow Shield', 1740, 190))


def _airliner(x, y, length):
    """A generic airliner in side view, nose to the right, `length` pixels long, its belly on y."""
    k = length / 100
    outline = ('M0,-9 L-1,-22 L6,-22 L14,-11 L88,-11 C95,-10.5 99,-7 100,-5 C99,-2 93,0 86,0 L18,0 C10,-1 4,-5 0,-9 Z M36,-4 L52,-4 L40,2 L34,2 Z M50,0 L58,0 L58,4 L50,4 Z')
    return f'<path transform="translate({x:g} {y:g}) scale({k:.3f})" d="{outline}" fill="#dfe6ee"/>'


def ship_view(engine_reach_m):
    airliner = AIRLINER_LENGTH_M * SIDE_SHIP_PIXELS / engine_reach_m
    lines = ''.join(f'<line x1="{(i + 0.5) * SIDE_WIDTH / len(SIDE_LABELS):.0f}" y1="0" x2="{x}" y2="{y}"/><circle cx="{x}" cy="{y}" r="7"/>'
                    for i, (_, _, x, y) in enumerate(SIDE_LABELS))
    names = ''.join(f'<a href="#part-{part}">{esc(name)}</a>' for part, name, *_ in SIDE_LABELS)
    return (f'<nav class="how-parts" aria-label="Parts of the ship">{names}</nav><span class="how-view"><img src="{SIDE_SMALL}" srcset="{SIDE_SMALL} 960w, {SIDE} 1920w" sizes="(min-width: 1100px) 1060px, 100vw" '
            f'width="{SIDE_WIDTH}" height="{SIDE_HEIGHT}" alt="The whole ship from the side: four engines, long radiators, two rings, tanks and the shield in front" decoding="async">'
            f'<svg class="eng-lines" viewBox="0 0 {SIDE_WIDTH} {SIDE_HEIGHT}" aria-hidden="true">{lines}{_airliner(800, 575, airliner)}</svg></span>')


def push_view(engine):
    return f'<span class="how-view">{story_engine.picture(engine, "push", "", "The engine cut open: fuel comes in from the right, burns in the middle and leaves to the left as a jet")}</span>'


def heat_view():
    pipe = 'M175,250 L255,315 L330,322 L970,322'
    blades = '<polygon class="blade" points="345,232 985,232 985,302 285,302"/><polygon class="blade" points="298,345 985,345 985,464 395,464"/>'
    rays = ''.join(f'<path class="glow-out" d="M{x},{226} L{x + 18},{146}"/><path class="glow-out" d="M{x},{470} L{x + 18},{536}"/>' for x in range(420, 1000, 95))
    marks = ((175, 210), (330, 322), (700, 400), (840, 165))
    width, height, left, top = 1100, 481, 50, 95
    numbers = ''.join(f'<b class="eng-n" style="left:{100 * (x - left) / width:.1f}%;top:{100 * (y - top) / height:.1f}%" aria-hidden="true">{i}</b>' for i, (x, y) in enumerate(marks, 1))
    return (f'<span class="how-view crop"><svg viewBox="{left} {top} {width} {height}" role="img" aria-label="Heat flows from the engines along the ship into the radiator blades, which glow it away into space">'
            f'<image href="{SIDE}" width="{SIDE_WIDTH}" height="{SIDE_HEIGHT}"/>{blades}{rays}<path class="flow lithium" d="{pipe}"/></svg>{numbers}</span>')


def trip_view():
    ship = f'<image href="{SIDE_SMALL}" x="-90" y="-30" width="180" height="60"/>'
    jet = '<polygon points="-82,0 -150,-13 -150,13" fill="url(#how-jet)"/>'
    leg = (f'<g transform="translate(180 0)">{jet}{ship}</g><g transform="translate(470 0)">{ship}</g><g transform="translate(730 0)"><g class="turn">{ship}</g></g>'
           f'<g transform="translate(985 0) rotate(180)">{jet}{ship}</g>')
    return (f'<span class="how-view crop"><svg viewBox="0 0 1200 525" role="img" aria-label="On the way out the ship speeds up, coasts, turns round and brakes with its engines in front, and it comes home the same way">'
            '<defs><linearGradient id="how-jet" x1="1" x2="0"><stop offset="0" stop-color="#F3C9E6"/><stop offset="1" stop-color="#D99AC9" stop-opacity="0"/></linearGradient></defs>'
            '<rect width="1200" height="525" fill="#08090d"/><path d="M60,265 C60,120 90,85 180,85 L985,85 C1100,85 1140,150 1140,262 C1140,380 1100,440 985,440 L180,440 C90,440 60,400 60,265" fill="none" stroke="#4b5866" stroke-width="2" stroke-dasharray="3 9"/>'
            '<circle cx="60" cy="262" r="24" fill="#6f9fd0"/><circle cx="1140" cy="262" r="24" fill="#c9a26a"/>'
            f'<g transform="translate(0 85)">{leg}</g><g transform="translate(1200 440) rotate(180)">{leg}</g></svg></span>')


def ring_view(ring):
    """The ring drawn to scale with its people, and one of them enlarged on the floor."""
    metre = 7.0
    outer, floor, person = ring['outer_m'] * metre, ring['floor_m'] * metre, 1.8 * metre
    crew = ''.join(f'<g transform="rotate({a})"><rect x="-2.5" y="{floor - person:.1f}" width="5" height="{person:.1f}" rx="2.5" fill="#f2d27a"/></g>' for a in range(20, 380, 45))
    spokes = ''.join(f'<rect x="-6" y="-{outer - 8:.0f}" width="12" height="{2 * outer - 16:.0f}" fill="#39434f" transform="rotate({a})"/>' for a in (0, 60, 120))
    wheel = (f'<g transform="translate(260 262)"><g class="ring"><circle r="{outer:.0f}" fill="none" stroke="#1b222c"/>{spokes}<circle r="{(outer + floor) / 2:.0f}" fill="none" stroke="#8a96a4" '
             f'stroke-width="{outer - floor:.0f}"/><circle r="40" fill="#56616e"/>{crew}</g></g>')
    angle = math.radians(38)
    turning = f'<path d="M{260 + 250 * math.cos(-angle):.0f},{262 + 250 * math.sin(-angle):.0f} A250,250 0 0 1 {260 + 250 * math.cos(angle):.0f},{262 + 250 * math.sin(angle):.0f}" fill="none" stroke="#dfe6ee" stroke-width="5" marker-end="url(#how-tip)"/>'
    standing = ('<g transform="translate(850 430)"><path d="M-330,-26 Q0,44 330,-26 L330,22 Q0,92 -330,22 Z" fill="#8a96a4"/><g fill="#f2d27a" transform="translate(-60 8)">'
                '<circle cx="0" cy="-262" r="25"/><path d="M-27,-226 Q0,-238 27,-226 L31,-120 L20,-118 L17,-190 L15,0 L2,0 L0,-105 L-2,0 L-15,0 L-17,-190 L-20,-118 L-31,-120 Z"/></g>'
                '<path d="M90,2 L90,-150" stroke="#8fc1f0" stroke-width="12" marker-end="url(#how-tip)"/></g>')
    return (f'<span class="how-view crop"><svg viewBox="0 0 1200 525" role="img" aria-label="A turning ring with people standing on the inside of its rim, and one person enlarged with an arrow from the floor upward">'
            '<defs><marker id="how-tip" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.4" markerHeight="3.4" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="context-stroke"/></marker></defs>'
            f'{wheel}{turning}{standing}</svg></span>')


def shield_view():
    return ('<span class="how-view"><img src="../thumbs/first-look-960.webp" width="960" height="540" loading="lazy" decoding="async" '
            'alt="The round shield at the bow, close in front, with the tanks and rings behind it"></span>')


def parts(engine, ring, mission, walk):
    """The picture with its five names, and the panel each name opens. `mission` holds the ship's departure mass, thrust and push as text."""
    leg = json.loads((ROOT / 'lab/studies/mission-replay/results/leg_today.json').read_text())['headline']
    captions = lambda pairs: '<span class="how-labels">' + ''.join(f'<b>{esc(a)}<small>{esc(b)}</small></b>' for a, b in pairs) + '</span>'
    accelerate, brake = leg['accelerate_days'], leg['brake_days']
    days = lambda count: f'{count:.0f} days'
    details = {
        'engines': (f'Fuel flows in, fuses, and magnets throw the hot gas out backwards as a jet. Four engines make {mission["thrust"]} of thrust.',
                    push_view(engine) + captions((('1 Fuel', 'flows in'), ('2 Fusion', 'burns'), ('3 Nozzle', 'aims it'), ('4 Jet', 'pushes'))),
                    ('fusion-ignition/', 'Start a fusion burn'), ('vertex/anatomy/#push', 'The engine, part by part')),
        'radiators': ('Liquid metal carries the engine heat into the big blades, and they glow it away. In space there is no other way to lose heat.',
                      heat_view() + captions((('1 Engine', 'gets hot'), ('2 Hot loop', 'carries heat'), ('3 Radiators', 'glow'), ('4 Space', 'takes it'))),
                      ('fusion/', 'Follow the energy'), ('../viewer/#blade=3.alone.heat', 'One radiator blade in 3D')),
        'rings': ('The crew live in two rings that turn, so the floor pushes them up with about half of Earth\'s gravity.',
                  ring_view(ring) + captions(((f'{ring["rpm"]:.0f} turns', 'a minute'), (f'{ring["floor_m"]:.0f} m', 'from the axis to the floor'), (f'{ring["g"]:.1f} g', 'under your feet'))),
                  ('human-g/', 'Test what a body can take'), walk),
        'tanks': (f'At departure the ship weighs {mission["mass"]}, most of it propellant. It has to speed up, brake and come home on what it carries.',
                  captions((('Speed up', days(accelerate)), ('Coast', days(leg['trip_days'] - accelerate - brake)), ('Turn round', 'engines first'), ('Brake', days(brake)))) + trip_view(),
                  ('mission/', 'Fly the whole trip'), ('../viewer/#view=side', 'The tanks in 3D')),
        'shield': ('At cruise speed a grain of sand hits like grams of explosive. The shield goes first, and the ship hides behind it.', shield_view(),
                   ('dust/', 'Hit the shield with dust'), ('protection/', 'Protecting the whole ship')),
    }
    link = lambda way, look: f'<a class="{look}" href="{way[0]}">{esc(way[1])}</a>'
    panels = ''.join(
        f'<section class="part" id="part-{part}" aria-labelledby="part-{part}-h"><h2 id="part-{part}-h">{esc(name)}</h2><p>{esc(details[part][0])}</p>'
        f'{details[part][1]}<p class="scene-act">{link(details[part][2], "button")}{link(details[part][3], "quiet")}<a class="quiet" href="#how">Close</a></p></section>'
        for part, name, *_ in SIDE_LABELS)
    return f'<div class="how" id="how">{ship_view(ring["reach_m"])}</div><div class="parts">{panels}</div>'
