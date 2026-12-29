"""The dust warning simulation at the top of engineering/protection/ (issues 90 and 92): from the first warning to the repaired panel.

Markup, words and data for web/engineering/front-watch.js. Every number comes from lab/studies/front-protection/results/response.json; the part
shapes and their motions from tools/front_model.py; the today / leap / cost / failure lines from data/technology_register.toml (FT-FP-*).
"""
import json
import tomllib
from html import escape as esc
from pathlib import Path

import front_model
import science_values as values
import spec
from marks import mark

ROOT = Path(__file__).resolve().parents[1]
RESPONSE = 'lab/studies/front-protection/results/response.json'

COMES = [('grain', 'A small grain'), ('milligram', 'A grain of 1 mg'), ('gram', 'A piece of 1 g'), ('kilogram', 'A rock of 1 kg'), ('cloud', 'A region with more dust')]
SPEEDS = [('slow', '1,000 km/s'), ('half', '2,400 km/s'), ('cruise', '4,800 km/s, cruise')]
WARNINGS = [('none', 'None'), ('1000', '1,000 km ahead'), ('10000', '10,000 km ahead'), ('30000', '30,000 km ahead'), ('150000', '150,000 km ahead'), ('300000', '300,000 km ahead'),
            ('day', 'One day ahead, on the dust map')]
STAGES = ['Quiet flight', 'Warning', 'Decision', 'Action', 'Impact', 'After']
SWITCHES = [('eyes', 'Telescopes and scouts'), ('guns', 'Dust guns'), ('layers', 'Front layers'), ('field', 'Lance field')]

PARTS = [
    ('eye', 'Telescope', 'sees', 'Looks into a narrow cone ahead, where all dust comes from. It measures distance and speed with a laser.', 'FT-FP-01',
     [('closed', 'Closed'), ('watching', 'Watching'), ('measuring', 'Measuring'), ('damaged', 'Damaged')]),
    ('scout', 'Scout', 'sees', 'Flies far ahead of the ship, opens its dust film and reports each hit by laser. Six are parked in the rim.', 'FT-FP-02', [('parked', 'Folded'), ('flying', 'Measuring')]),
    ('gun', 'Dust gun', 'acts early', 'A 3 m head of ultraviolet light behind a flush door. Twelve of them fire in step to turn a small piece into vapour.', 'FT-FP-04',
     [('closed', 'Door closed'), ('open', 'Door open'), ('out', 'Head out'), ('charging', 'Charging'), ('firing', 'Firing'), ('cooling', 'Cooling')]),
    ('layer', 'Front layer', 'breaks', 'A thin sheet 43 m ahead. A grain bursts on it, and the burst spreads out before it lands. A second sheet 12 m ahead is the spare.', None, []),
    ('skin', 'Sensor skin', 'feels', 'Fine lines across the front layer. A hit cuts some of them, which gives its place and size.', 'FT-FP-03', []),
    ('lance', 'Lances', 'guide', 'Seven telescoping poles with a strong base and a tip that can be replaced. They hold the front layers and guide charged gas aside. Whole grains they cannot move.',
     'FT-FP-05', [('stowed', 'Stowed'), ('extended', 'Extended')]),
    ('shield', 'Bow Shield', 'stops', 'The last wall. It takes what is left, spread thin.', None, []),
]
REAL = {'layer': dict(today='Two-wall shields stop grains on spacecraft, tested to about 10 km/s.', leap='The same idea at 4,800 km/s, with a gap of 43 m.',
                      cost='About 38 t for layers, frames, lances and the steeper shield, and 47 t of propellant for them.', failure='One lost panel raises the harmful grains per leg from {all_on} to {one_panel_lost}.'),
        'shield': dict(today='Walls take thin, hot gas well.', leap='No test has reached this speed. The rule we count with is carried far beyond them.',
                       cost='It is the heaviest part of the front.', failure='A piece of a gram or more would break through.')}


def register():
    rows = tomllib.loads((ROOT / 'data/technology_register.toml').read_text())['technology']
    return {row['id']: row['page'] for row in rows if 'page' in row}


def data(folder):
    response, pages = values.record(RESPONSE), register()
    counts = {k: values.count(v) for k, v in response['counts'].items()}
    parts = {key: dict(name=name, job=job, text=text, lines={k: v.format(**counts) for k, v in (pages[entry] if entry else REAL[key]).items()}, fiction=bool(entry), states=states)
             for key, name, job, text, entry, states in PARTS}
    front_model.write(spec.load(ROOT)[0], folder)
    (folder / 'watch.json').write_text(json.dumps(dict(response, counts_text=counts, parts=parts, stages=STAGES), separators=(',', ':'), ensure_ascii=False))
    return response, parts


def select(name, label, options, chosen):
    rows = ''.join(f'<option value="{k}"{" selected" if k == chosen else ""}>{esc(text)}</option>' for k, text in options)
    return f'<label class="fw-pick">{label}<select data-pick="{name}">{rows}</select></label>'


def section(folder):
    response, parts = data(folder)
    steps = ''.join(f'<li><button type="button" data-stage="{i}"><b>{i + 1}</b> {name}</button></li>' for i, name in enumerate(STAGES))
    switches = ''.join(f'<label><input type="checkbox" data-switch="{k}" checked> {esc(text)}</label>' for k, text in SWITCHES)
    chips = ''.join(f'<button type="button" data-part="{k}" aria-pressed="false">{esc(p["name"])}<small>{esc(p["job"])}</small></button>' for k, p in parts.items())
    counts, guns, finding = response['counts'], response['guns'], response['finding']
    return f'''<section class="ign fw" id="watch" aria-label="Dust warning, step by step">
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
  <fieldset class="dp-layers"><legend>Switch a part off</legend>{switches}</fieldset>
  <div class="fw-parts" role="group" aria-label="Look at one part">{chips}</div>
  <div class="fw-part" id="fw-part" aria-live="polite" hidden></div>
  <details id="sure"><summary>How sure is each part?</summary><ul class="dp-gaps">
    <li>{mark("model")} <b>Front layers and shield.</b> Real principles, calculated far beyond any test. {values.count(counts["all_on"])} harmful grains expected per leg; {values.count(counts["without_far_layer"])} without the far layer. {values.two_flight_plans()}</li>
    <li>{mark("fic")} <b>Telescopes, scouts, guns and lance field.</b> Fiction built on real science. They count zero: the number above is the same with all of them off.</li>
    <li>{mark("open")} <b>Seeing it in time is not proven.</b> The distance you choose is an assumption. To find a grain of 1 mg at 10,000 km with its own light the ship would need about {finding["light_per_look_J"] / 1e12:.0f} million million joules per look; its store holds 20 million.</li>
    <li>{mark("open")} <b>Aiming.</b> At 10,000 km the joint light spot is about {guns["joint_spot_m"] * 100:.0f} cm wide. The heads must keep step to {guns["step_error_m"] * 1e9:.0f} millionths of a millimetre while the ship shakes.</li>
    <li>{mark("model")} <b>Heat.</b> A full shot leaves {guns["heat_per_gun_J"] / 1e6:.1f} MJ in each gun. It warms by about {guns["warms_K"]:.0f} °C and cools in about {guns["cooling_s"] / 60:.0f} minutes through the fins on its back.</li>
    <li>{mark("target")} <b>Light safety.</b> The guns only fire forward, past the front layer. They stay locked while a scout is near the line of fire, while anyone or any drone is outside ahead of the rim, and until every telescope has shut its light filter.</li>
    <li>{mark("model")} <b>How rare.</b> On one leg the front meets about {values.count(response["sizes"]["milligram"]["met_per_leg"])} grains of 1 mg or more. A piece of 1 g comes about once in {1 / response["sizes"]["gram"]["met_per_leg"]:,.0f} legs, a rock of 1 kg once in {1 / response["sizes"]["kilogram"]["met_per_leg"] / 1e6:,.0f} million.</li></ul></details>
</section>'''
