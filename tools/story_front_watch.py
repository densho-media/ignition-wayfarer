"""The dust warning simulation at the top of engineering/protection/ (issues 90, 92, 95 and 96): from the first warning to the hole it leaves, the turn, braking and the exchange of a plate.

Markup, words and data for web/engineering/front-watch.js. Every number comes from lab/studies/front-protection/results/response.json and lab/studies/guns-on-arms/results/guns.json; the part
shapes and their motions from tools/front_model.py; the today / leap / cost / failure lines from data/technology_register.toml (FT-FP-*).
"""
import json
import tomllib
from html import escape as esc
from pathlib import Path

import front_model
import plate_magazine
import science_values as values
import spec
from marks import mark

ROOT = Path(__file__).resolve().parents[1]
RESPONSE = 'lab/studies/front-protection/results/response.json'
ARMS = 'lab/studies/guns-on-arms/results/guns.json'
PLATES_ALREADY_USED = 2

COMES = [('grain', 'A small grain'), ('milligram', 'A grain of 1 mg'), ('gram', 'A piece of 1 g'), ('kilogram', 'A rock of 1 kg'), ('cloud', 'A region with more dust')]
SPEEDS = [('slow', '1,000 km/s'), ('half', '2,400 km/s'), ('cruise', '4,800 km/s, cruise')]
WARNINGS = [('none', 'None'), ('1000', '1,000 km ahead'), ('10000', '10,000 km ahead'), ('30000', '30,000 km ahead'), ('100000', '100,000 km ahead'), ('150000', '150,000 km ahead'), ('300000', '300,000 km ahead'),
            ('day', 'One day ahead, on the dust map')]
SCENES = [('turn', 'The turn'), ('brake', 'Braking'), ('plate', 'Exchange the plate')]
STAGES = ['Quiet flight', 'Warning', 'Decision', 'Action', 'Impact', 'After']
SWITCHES = [('eyes', 'Telescopes and scouts'), ('guns', 'Dust guns'), ('layers', 'Front layers'), ('field', 'Lance field')]

PARTS = [
    ('eye', 'Telescope', 'sees', 'Looks into a narrow cone ahead, where all dust comes from. It measures distance and speed with a laser.', 'FT-FP-01',
     [('parked', 'Parked'), ('closed', 'Closed'), ('watching', 'Watching'), ('measuring', 'Measuring'), ('damaged', 'Damaged')]),
    ('scout', 'Scout', 'sees', 'Flies far ahead of the ship, opens its dust film and reports each hit by laser. Six are parked in the rim.', 'FT-FP-02', [('parked', 'Folded'), ('flying', 'Measuring')]),
    ('gun', 'Dust gun', 'acts early', 'One of four on arms beside the shield. It can turn to every side and has three tools: a thin curtain for grains too small to see, light for small pieces, and a hammer for a rock.', 'FT-FP-04',
     [('parked', 'Parked'), ('ready', 'Ready'), ('curtain', 'Curtain'), ('light', 'Light'), ('hammer', 'Hammer'), ('folded', 'No power: springs back')]),
    ('layer', 'Front layer', 'breaks', '301 thin plates, closed from edge to edge, 43 m ahead. A grain bursts on them, and the burst spreads out before it lands. A second layer 12 m ahead is the spare.', None, []),
    ('magazine', 'Plate magazine', 'stores', 'Sixty new plates in three racks behind the Bow Shield. Drones take one when a plate is broken.', 'FT-FP-07', [('closed', 'Closed'), ('open', 'Open')]),
    ('skin', 'Sensor skin', 'feels', 'Fine lines across the front layer. A hit cuts some of them, which gives its place and size.', 'FT-FP-03', []),
    ('lance', 'Lances', 'guide', 'Seven telescoping poles with a strong base and a tip that can be replaced. They hold the front layers and guide charged gas aside. Whole grains they cannot move.',
     'FT-FP-05', [('stowed', 'Stowed'), ('extended', 'Extended')]),
    ('shield', 'Bow Shield', 'stops', 'The last wall. It takes what is left, spread thin.', None, []),
]
REAL = {'layer': dict(today='Two-wall shields stop grains on spacecraft, tested to about 10 km/s.', leap='The same idea at 4,800 km/s, with a gap of 43 m.',
                      cost='About 38 t for layers, frames, lances and the steeper shield, and 47 t of propellant for them.', failure='One missing plate raises the harmful grains per leg from {all_on} to {one_panel_lost}.'),
        'shield': dict(today='Walls take thin, hot gas well.', leap='No test has reached this speed. The rule we count with is carried far beyond them.',
                       cost='It is the heaviest part of the front.', failure='A piece of a gram or more would break through.')}


def register():
    rows = tomllib.loads((ROOT / 'data/technology_register.toml').read_text())['technology']
    return {row['id']: row['page'] for row in rows if 'page' in row}


def arms():
    study = values.record(ARMS); future = study['with_future_technology']; plates = study['plates']; curtain = future['curtain']; model = spec.load(ROOT)[0]
    return dict(turn=dict(turn_s=study['turn']['turn_s'], path_km=study['turn']['path_km'], bare=study['turn']['cases']['expected']['bare_side'], behind=study['turn']['cases']['expected']['behind_the_curtain']['2 m']),
                curtain=dict(across_m=[390.0, curtain['area_m2'] / 390.0], mass_t=curtain['film']['2 m']['mass_t']), jet=dict(beside_deg=study['jet']['burn_beside_the_line_of_sight_deg']),
                plates=dict(spares=plate_magazine.spare_count(model), used_before=PLATES_ALREADY_USED, broken_per_leg=plates['whole_plates_broken_per_leg'], exchange_h=study['exchange']['one_plate_h'], breaks_from_kg=plates['whole_plate_breaks_from_kg'],
                            spares_kg=plates['magazine']['spare_plates_kg'], racks_kg=plates['magazine']['with_racks_kg'], per_layer=plates['count_per_layer'], worst_layers=plates['magazine']['layers_needed_in_the_worst_dust']))


def data(folder):
    response, pages = values.record(RESPONSE), register()
    counts = {k: values.count(v) for k, v in response['counts'].items()}
    parts = {key: dict(name=name, job=job, text=text, lines={k: v.format(**counts) for k, v in (pages[entry] if entry else REAL[key]).items()}, fiction=bool(entry), states=states)
             for key, name, job, text, entry, states in PARTS}
    front_model.write(spec.load(ROOT)[0], folder)
    (folder / 'watch.json').write_text(json.dumps(dict(response, arms=arms(), counts_text=counts, parts=parts, stages=STAGES), separators=(',', ':'), ensure_ascii=False))
    return response, parts


def select(name, label, options, chosen):
    rows = ''.join(f'<option value="{k}"{" selected" if k == chosen else ""}>{esc(text)}</option>' for k, text in options)
    return f'<label class="fw-pick">{label}<select data-pick="{name}">{rows}</select></label>'


def section(folder, files=''):
    """The simulation; `files` is the address of the page that holds its data, seen from this page."""
    response, parts = data(folder)
    steps = ''.join(f'<li><button type="button" data-stage="{i}"><b>{i + 1}</b> {name}</button></li>' for i, name in enumerate(STAGES))
    switches = ''.join(f'<label><input type="checkbox" data-switch="{k}" checked> {esc(text)}</label>' for k, text in SWITCHES)
    chips = ''.join(f'<button type="button" data-part="{k}" aria-pressed="false">{esc(p["name"])}<small>{esc(p["job"])}</small></button>' for k, p in parts.items())
    scenes = ''.join(f'<button type="button" data-scene="{k}" aria-pressed="false">{esc(name)}</button>' for k, name in SCENES)
    study = arms()
    counts, guns, finding = response['counts'], response['guns'], response['finding']
    return f'''<section class="ign fw" id="watch" data-files="{files}" aria-label="Dust warning, step by step">
  <div class="fw-picks">{select("size", "What comes", COMES, "gram")}{select("speed", "Speed of the ship", SPEEDS, "cruise")}{select("warning", "Seen", WARNINGS, "30000")}</div>
  <ol class="fw-steps" aria-label="Steps">{steps}</ol>
  <div class="stage fw-stage" id="fw-stage">
    <canvas id="fw-gl" role="img" aria-label="The front of Wayfarer with its shield, lances, front layers, dust guns and telescopes"></canvas>
    <div class="gate" id="fw-gate"><img src="../../thumbs/sim-protection-960.webp" alt="" width="960" height="540"><button type="button" id="fw-start">Start the warning</button>
      <p class="meta" id="fw-status">Loads the 3D picture, about 1 MB</p></div>
    <div class="fw-hud" id="fw-hud" hidden></div>
    <p class="fw-cap" id="fw-cap" aria-live="polite" hidden></p>
    <p class="fw-aid" id="fw-aid" hidden></p>
  </div>
  <canvas id="fw-map" class="fw-map" role="img" aria-label="The way ahead: distance from the ship, on a stretched scale"></canvas>
  <div class="fw-bar"><button type="button" id="fw-play">▶ Play</button><button type="button" id="fw-slow">Impact again, slowly</button><button type="button" id="fw-view" hidden>Follow the story</button>
    <span class="fw-count" id="fw-count" aria-live="polite"></span></div>
  <div class="fw-scenes" role="group" aria-label="Other situations"><span>Also see</span>{scenes}</div>
  <fieldset class="dp-layers"><legend>Switch a part off</legend>{switches}</fieldset>
  <div class="fw-parts" role="group" aria-label="Look at one part">{chips}</div>
  <div class="fw-part" id="fw-part" aria-live="polite" hidden></div>
  <details id="sure"><summary>How sure is each part?</summary><ul class="dp-gaps">
    <li>{mark("model")} <b>Front layers and shield.</b> Real principles, calculated far beyond any test. {values.count(counts["all_on"])} harmful grains expected per leg; {values.count(counts["without_far_layer"])} without the far layer. {values.two_flight_plans()}</li>
    <li>{mark("fic")} <b>Telescopes, scouts, guns and lance field.</b> Fiction built on real science. They count zero: the number above is the same with all of them off.</li>
    <li>{mark("open")} <b>Seeing it in time is not proven.</b> The distance you choose is an assumption. To find a grain of 1 mg at 10,000 km with its own light the ship would need about {finding["light_per_look_J"] / 1e12:.0f} million million joules per look; its store holds 20 million.</li>
    <li>{mark("open")} <b>Aiming.</b> At 10,000 km the joint light spot is about {guns["joint_spot_m"] * 100:.0f} cm wide. The two guns must keep step to {guns["step_error_m"] * 1e9:.0f} millionths of a millimetre while the ship shakes.</li>
    <li>{mark("model")} <b>Heat.</b> A full shot of light leaves {guns["heat_per_gun_J"] / 1e6:.1f} MJ in each gun. It warms by about {guns["warms_K"]:.0f} °C and cools in about {guns["cooling_s"] / 60:.0f} minutes through the fins on its back.</li>
    <li>{mark("target")} <b>Light safety.</b> A gun can never fire toward the ship, its layers or its radiators: those directions are blocked in the joints, and nobody can switch that off. It stays locked while a scout, a drone or a person is near the line of fire, and until every telescope has shut its light filter.</li>
    <li>{mark("model")} <b>Where even guns are not enough.</b> A rock of 1 kg must be hit at least about 65,000 km ahead. Closer, its pieces still land together and break through. Anything much heavier can only be avoided.</li>
    <li>{mark("model")} <b>The turn, without any fiction.</b> The bare side takes about {study["turn"]["bare"]:.2f} harmful grains per turn, more than on the whole flight with the front ahead. <b>With future technology</b>, a curtain of about {study["curtain"]["mass_t"]:.0f} t would lower that to {study["turn"]["behind"]:.3f}. The two numbers are never mixed.</li>
    <li>{mark("model")} <b>Plates.</b> A plate breaks as a whole from about {study["plates"]["breaks_from_kg"] * 1e3:.0f} g, about once in {round(1 / study["plates"]["broken_per_leg"], -4):,.0f} legs. The {study["plates"]["spares"]} spare plates weigh {study["plates"]["spares_kg"] / 1e3:.1f} t. In the worst dust we count with, whole layers would wear away {study["plates"]["worst_layers"]:.1f} times over, and no magazine is enough.</li>
    <li>{mark("model")} <b>How rare.</b> On one leg the front meets about {values.count(response["sizes"]["milligram"]["met_per_leg"])} grains of 1 mg or more. A piece of 1 g comes about once in {round(1 / response["sizes"]["gram"]["met_per_leg"], -2):,.0f} legs, a rock of 1 kg once in {1 / response["sizes"]["kilogram"]["met_per_leg"] / 1e6:,.0f} million.</li></ul></details>
</section>'''
