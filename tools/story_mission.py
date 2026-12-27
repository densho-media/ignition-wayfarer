"""engineering/mission/: the 0.016 c mission replay (DPA-4, issue #49, program #45). One deterministic timeline from rest to 0.016 c and back
to rest: acceleration bow first, coast, the engines-off flip, braking engine first, arrival and stow, with the engine-end poses (DPA-2), the
EYE turrets and the stern Dust Lance (DPA-3) and the dust the ship meets (Science Baseline, dust-impacts rules through DPA-1).

Reads the lab study's `site.py --json` (lab/studies/mission-replay/results/leg_today.json, never runs the model), writes the page and one data
file (mission.json); web/engineering/mission.js replays it on a 2-D canvas, interpolating the study's rows and adding nothing to them. No
model download and no 3D runtime of its own. Nothing here is a production, canon or register change: the page states each standing.
"""
import json
import shutil
from pathlib import Path
from html import escape as esc

import front_model
import science_values
import shield_terms
import spec
import story_fold
from marks import mark
from wos import SIM_NAME

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../mission.css">
<script type="module" src="../mission.js"></script>'''

REPO = 'https://github.com/densho-media/ignition-wayfarer/blob/main/'
STAND = {'PHYSICS': ('KNOWN', 'physics'), 'SOURCE': ('RELEASED', 'released value'), 'CANDIDATE': ('CANDIDATE', 'candidate'),
         'PROPOSED': ('PROPOSED', 'proposed'), 'OPEN': ('OPEN', 'open'), 'ILLUSTRATIVE': ('PROTOTYPE', 'illustrative')}


def st(key):
    c, w = STAND[key]
    return f'<span class="st st-{c}">{esc(w)}</span>'


def num(v, p=0):
    return f'{v:,.{p}f}'


def peak_g(summary):
    return max(summary['accelerate']['a_end_g'], summary['brake']['a_end_g'])


def cnt(v):
    return f'{v:,.0f}' if v >= 10 else (f'{v:.2g}' if v > 0 else '0')


CURRENT_FILM = ('ec3_cinema_film', 'stills_ec3_cinema_film/flip.jpg', 'Cinematic edition',
                'The leg as a film on the current production ship: the turreted Bow Shield, the Stern Shield and Engine Armour, the rings clear overhead.')
HISTORICAL_FILMS = (  # made on the earlier DPA candidate ship; kept as evidence of that configuration, not the current one
    ('dpa5_cinema_film', 'stills_cinema/flip.jpg', 'Cinematic edition, December 12',
     'The first cinematic cut, on lab candidates of the released ship: no Stern Shield or Engine Armour, captions say Brow.'),
    ('dpa5_mission_film', 'stills/flip_top.jpg', 'Engineering edition',
     'The same clock with full telemetry: every state, the mechanism status and the running dust counts, on the earlier DPA candidate ship.'),
)


def film_card(src, fd, stem, poster, title, line):
    """Copy one committed film (MP4, captions, poster) beside the page; it loads only when played (preload none)."""
    mp4, vtt, img = src / f'{stem}.mp4', src / f'{stem}.vtt', src / poster
    if not (mp4.exists() and vtt.exists() and img.exists()):
        return ''
    fd.mkdir(parents=True, exist_ok=True)
    small = src / f'{stem}_small.mp4'
    plays = small if small.exists() else mp4
    for f, name in ((mp4, mp4.name), (plays, plays.name), (vtt, vtt.name), (img, f'{stem}.jpg')):
        shutil.copyfile(f, fd / name)
    mb = lambda f: f'{f.stat().st_size / 1e6:.1f} MB'
    full = f'<a href="film/{mp4.name}">full quality, {mb(mp4)}</a> · ' if plays is small else ''
    return (f'<figure class="mr-film"><video controls preload="none" playsinline poster="film/{stem}.jpg" aria-label="{esc(title)}">'
            f'<source src="film/{plays.name}" type="video/mp4"><track kind="captions" src="film/{vtt.name}" srclang="en" label="English" default>'
            f'</video><figcaption><b>{esc(title)}</b> · {esc(line)} <span class="meta">MP4, {mb(plays)}, loads when played · {full}'
            f'<a href="film/{vtt.name}">captions</a></span></figcaption></figure>')


def films(e, d, out_dir):
    src = e['folder'] / 'film' / 'renders'; fd = out_dir / 'film'
    current = film_card(src, fd, *CURRENT_FILM)
    history = ''.join(film_card(src, fd, *f) for f in HISTORICAL_FILMS)
    if not (current or history):
        return ''
    old = (f'<details class="mr-history"><summary>Earlier films (historical)</summary><p>{st("CANDIDATE")} Made before the shield names changed and '
           f'before the reconciled ship: their engine-first shots show the stern without the Stern Shield, Shield Skirt or Engine Armour. Kept as '
           f'evidence of that configuration.</p><div class="mr-films">{history}</div></details>') if history else ''
    return (f'<section id="films"><h2>The leg as a film</h2><p>{st("CANDIDATE")} The current ship, as production builds it, flies the reference leg of this '
            f'page. Its clock is the earlier flight of a heavier ship ({num(d["earlier"]["drive"]["departure_t"])} t, {num(d["earlier"]["headline"]["trip_days"])} days), '
            f'so its days and speeds differ a little from the replay above. {st("ILLUSTRATIVE")} Dust, plume looks and the cyan protective spread are drawn, not simulated; time is compressed.</p>'
            f'<div class="mr-films">{current}</div>{old}</section>')


def build(e, d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    d = shield_terms.apply(d)                      # lab sentences under the current shield names (#77)
    keep = ('study', 'status', 'contract', 'inputs_hash', 'model_base', 'sources', 'assumptions', 'drive', 'ship', 'enums', 'exposure_keys',
            'exposure_labels', 'target_events', 'scenarios', 'headline')
    brow, lances = front_model.side_outline(spec.load()[0])
    d = dict(d, ship=dict(d['ship'], brow=dict(d['ship']['brow'], **brow), fwd_lance=lances))
    (out_dir / 'mission.json').write_text(json.dumps({k: d[k] for k in keep}, separators=(',', ':')))
    sc = {x['id']: x for x in d['scenarios']}
    ref, rat, h, dr = sc['ref']['summary'], sc['rating']['summary'], d['headline'], d['drive']
    S, A = d['sources'], d['assumptions']
    earlier = d['earlier']
    front_m = science_values.front()['standoff_m']
    before = next(x['summary'] for x in science_values.record('lab/studies/mission-replay/results/dpa4.json')['scenarios'] if x['id'] == 'ref')
    wide_extra = ref['brake']['propellant_t'] / sc['narrow']['summary']['brake']['propellant_t'] - 1
    brake_start_au = ref['r_end_AU'] - ref['brake']['distance_AU']
    return_t = sc['narrow']['summary']['end_t'] - dr['dry_t']
    burned_share = ref['dhe3_burned_t'] / ref['propellant_t']
    lab = f'../{e["kind_dir"]}/{e["folder"].name}/'
    buttons = ''.join(f'<button type="button" data-scn="{x["id"]}" aria-pressed="{str(x["id"] == "ref").lower()}"'
                      f'{" class=stress" if x["profile"] != "CAP" else ""} title="{esc(x["line"])}">{esc(x["title"])}</button>' for x in d['scenarios'])
    rows = ''
    for x in d['scenarios']:
        s = x['summary']
        rows += (f'<tr><th scope="row">{esc(x["title"])}</th><td class="num">{num(s["accelerate"]["days"], 1)} d</td>'
                 f'<td class="num">{num(s["coast"]["days"], 0)} d</td><td class="num">{num(s["brake"]["days"], 1)} d</td>'
                 f'<td class="num">{num(s["trip_days"], 1)} d</td><td class="num">{num(s["distance_AU"], 1)} AU</td>'
                 f'<td class="num">{num(s["max_thrust_MN"], 2)} MN</td><td class="num">{s["accelerate"]["a_start_g"]:.3f} → {peak_g(s):.3f} g</td>'
                 f'<td class="num">{num(s["propellant_t"], 0)} t</td><td class="num">{num(s["end_t"], 0)} t</td>'
                 f'<td>{"yes" if s["within_verified_rating"] else "<b>no</b>"}</td></tr>')
    labels = d['exposure_labels']
    dust_rows = ''
    for x in d['scenarios']:
        s = x['summary']; ex, lo, hi = s['exposure'], s['exposure_low'], s['exposure_high']
        cells = ''.join(f'<td class="num">{cnt(ex.get(k, 0.0))}<small>{cnt(lo.get(k, 0.0))}–{cnt(hi.get(k, 0.0))}</small></td>' for k in d['exposure_keys'])
        dust_rows += f'<tr><th scope="row">{esc(x["title"])}</th>{cells}</tr>'
    dust_head = ''.join(f'<th scope="col">{esc(labels[k])}</th>' for k in d['exposure_keys'])
    energy = (f'{num(ref["jet_energy_EJ"], 0)} EJ of jet energy and {num(ref["fusion_energy_EJ"], 0)} EJ of fusion energy. That equals burning '
              f'{num(ref["dhe3_burned_t"], 0)} t of deuterium and helium-3 completely, {burned_share:.0%} of the {num(ref["propellant_t"], 0)} t of propellant that leaves the engines')
    assumptions = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(json.dumps(v["value"]) if not isinstance(v["value"], str) else v["value"])}</td>'
                          f'<td>{esc(v["why"])}</td></tr>' for k, v in A.items() if k != 'display_s')
    sources = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(str(v["value"]))}</td><td>{esc(v["why"])}</td></tr>' for k, v in S.items())
    mb = d['model_base']
    body = f'''<header><p class="eyebrow">Simulation · mission</p><h1>{SIM_NAME["mission"]}</h1>
<p class="lead">Wayfarer speeds up bow first, turns end over end with its engines off, and brakes engine first. Fly one leg from rest to 0.016 c
({0.016 * 299792.458:,.0f} km/s) and back to rest.</p>
<p class="meta">The replay flies today's ship: {num(dr["departure_t"])} t at departure. Its dust counts use today's front and do not yet include the Stern Shield. <a href="../protection/">See what happens when dust comes</a>.</p></header>
<section class="ign mr" id="mr" aria-label="Mission replay">
  <p class="presets mr-scn" role="group" aria-label="Scenario">{buttons}</p>
  <div class="stage mr-stage" id="stage">
    <canvas id="mr-view" role="img" aria-label="Side view of Wayfarer flying the leg: body axis, thrust and velocity arrows, plumes, EYE turrets, stern Lance and illustrative dust"></canvas>
    <ul class="mr-key" aria-label="Arrows"><li><i class="k-body"></i>body axis (bow)</li><li><i class="k-thrust"></i>thrust on the ship</li>
      <li><i class="k-vel"></i>velocity</li><li><i class="k-dust"></i>incoming dust</li></ul>
    <div class="hud" id="hud" role="region" tabindex="0" aria-label="Telemetry"></div>
    <div class="evcap mr-cap" id="cap" aria-live="polite"></div>
    <p class="mr-tag" id="mr-tag">Time compressed · dust particles illustrative, counts from the model</p>
  </div>
  <div class="itools">
    <span class="nav" role="toolbar" aria-label="Playback"><button id="play" aria-label="Play">▶</button><button id="restart" aria-label="Replay from the start">↺</button></span>
    <input type="range" id="scrub" min="0" max="1000" value="0" aria-label="Replay position">
    <span class="clock" id="clock"></span>
  </div>
  <p class="meta mr-line" id="mr-line"></p>
  <ol class="mr-phases" id="phases" aria-label="Phases"></ol>
  <p class="presets mr-opts" role="group" aria-label="Display"><label><input type="checkbox" id="fd"> Draw a fictional idea: the wide plume turns charged
    dust aside (never counted in the numbers)</label></p>
</section>
{films(e, d, out_dir)}
<section id="numbers"><h2>The leg in numbers</h2>
<p>{st("PHYSICS")} The rocket equation fixes the propellant: each 0.016 c burn at {dr["ve_m_s"] / 1e6:.2f} Mm/s needs a mass ratio of
{2.718281828 ** (0.016 * 299792458 / dr["ve_m_s"]):.4f}. That costs {num(ref["accelerate"]["propellant_t"])} t to speed up from {num(dr["departure_t"])} t and
{num(ref["brake"]["propellant_t"])} t to stop with the wide plume, {wide_extra:.0%} more than the narrow plume needs. {st("SOURCE")} The reference scenarios hold
thrust at an economical {num(dr["cap_MN"], 2)} MN, so the engines run at {100 * dr["cap_power_share"]:.0f} % power and the burns take {num(ref["accelerate"]["days"], 1)} and
{num(ref["brake"]["days"], 1)} days. Acceleration rises from {ref["accelerate"]["a_start_g"]:.3f} g to {peak_g(ref):.3f} g as propellant is used, never above
the 0.25 g sizing. The drive's own 0.25 g rating needs {num(rat["max_thrust_MN"], 1)} MN at departure. Since the three outer beams were added the structure is
calculated for that full push too; this leg keeps the gentler burn, for which its dust and braking were calculated.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Scenario</th><th scope="col">Accelerate</th><th scope="col">Coast</th><th scope="col">Brake</th>
<th scope="col">Trip</th><th scope="col">Distance</th><th scope="col">Peak thrust</th><th scope="col">Acceleration</th><th scope="col">Propellant</th>
<th scope="col">End mass</th><th scope="col">At or below 21.77 MN</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">The flip takes {num(ref["flip_s"])} s with the engines off (a candidate timing, not verified attitude performance).
The table shows propellant closing for one modeled leg, not that the ship survives it. The reference leg ends at {num(ref["r_end_AU"], 1)} AU, and its ship clock runs
{num(ref["ship_clock_behind_min"], 0)} min behind the departure frame (special relativity at 0.016 c). The leg uses {energy}. Propellant left: {num(ref["propellant_left_t"])} t
above the dry mass. The same trip home needs {num(return_t)} t of that with the narrow plume, so the wide plume uses up fuel the way back would need.</p>
<p class="meta">An earlier flight of this leg with a heavier ship ({num(earlier["drive"]["departure_t"])} t) took {num(earlier["headline"]["trip_days"], 1)} days.</p>
</section>
<section id="dust"><h2>Dust met on the way</h2>
<p>{mark("model")} Expected numbers of grains that would breach each face, from the dust-impacts environment through the DPA-1 faces: bare 5 mm faces, the Bow Shield behind
its front layer {front_m:.0f} m ahead, and no credit for any field or plume. The design rule is {d["target_events"]:g} per mission. The small figures give the LOW to HIGH dust bracket.</p>
<div class="scroll" tabindex="0"><table class="mr-dust"><thead><tr><th scope="col">Scenario (NOMINAL dust)</th>{dust_head}</tr></thead><tbody>{dust_rows}</tbody></table></div>
<ul><li>{mark("model")} Braking engine first, the engine fronts and the stern disc lead into the dust:
{cnt(ref["exposure"]["engine_fronts"])} and {cnt(ref["exposure"]["stern_disc"])} on the reference leg, braking far out at {num(brake_start_au)}–{num(ref['r_end_AU'])} AU.
Braking inbound through the Kuiper belt raises that to {cnt(sc["inbound"]["summary"]["exposure"]["engine_fronts"])} and {cnt(sc["inbound"]["summary"]["exposure"]["stern_disc"])}.
The shortest leg stops inside the belt: {cnt(sc["short"]["summary"]["exposure"]["engine_fronts"])} and {cnt(sc["short"]["summary"]["exposure"]["stern_disc"])}.</li>
<li>{mark("model")} The bow-first Bow Shield count ({cnt(ref["exposure"]["brow"])}) is for today's front: a front layer {front_m:.0f} m ahead on lances and a steep cone. The earlier layer, 2 m ahead,
let through {cnt(before["exposure"]["brow"])} on its flight of this leg. In the thickest dust today's front still lets through {cnt(ref["exposure_high"]["brow"])}, and a mission of several legs adds up.</li>
<li>{mark("model")} These counts are not proven. {science_values.shield_doubt()} <a href="../dust/#certainty">How sure is this?</a></li>
<li>{st("CANDIDATE")} Engine out keeps the thrust: at the verified rating one diagonal pair at {100 * 2 * dr["cap_power_share"]:.0f} % power carries the whole flow, so the
braking time and the dust count stay the same. Only the plume cover halves, and that cover is credited zero anyway.</li>
<li>{st("CANDIDATE")} In the power loss ship-wide power is out for {A["power_loss_h"]["value"]:g} h. The first pair then recharges its seed fields, so the ship falls engine
first, unlit and without a field, for {sc["power_loss"]["summary"]["unlit_fault_h"]:.0f} h in all. It overshoots the stop by {num(sc["power_loss"]["summary"]["r_end_AU"] - ref["r_end_AU"], 1)} AU, and its engine-front count rises only to
{cnt(sc["power_loss"]["summary"]["exposure"]["engine_fronts"])}.</li>
<li>{st("PROPOSED")} With the plume and the stern Lance credited zero, the stern needs passive protection (DPA-1 D5). The proposed Fiction Delta FD-DPA-P would
have to remove most of these grains, not just vaporise them. The display option above draws that proposal. It is never counted.</li>
<li>{st("ILLUSTRATIVE")} The particles in the replay are illustrative. Their density follows the model's breach rate at the ship's current distance on a log scale,
and they show direction and speed, not individual grains. No impact is simulated.</li></ul></section>
<section id="standing"><h2>What this is, and what it is not</h2>
<ul><li><b>A single-leg demonstration.</b> It is not the full return. Four burns to {dr["four_burn_v_c"]:.3f} c empty the tanks completely, with nothing left for an emergency, and
this replay does not change that.</li>
<li><b>Frame of reference.</b> {esc(A["frame"]["why"])}. The Sun's gravity (escape speed 42 km/s at 1 AU) and Earth's 30 km/s orbit change the cruise speed by under 1 %
and are left out. The path is radial; the end point at {num(A["reference_end_au"]["value"], 0)} AU is a comparison distance, not a destination.</li>
<li><b>Three directions.</b> The body axis points to the bow. Thrust on the ship always points along it. The velocity, and the incoming dust with it, points along the
bow before the flip and along the stern after it. The Bow Shield does not lead after the flip.</li>
<li><b>Candidate hardware.</b> The L4 carriage (DPA-2), the EYE turrets and the stern Lance (DPA-3) are candidates. Their timings and interlocks are the
ones those studies set, and the replay checks every interlock on every row. The production model carries the turrets and the Lance as candidates but draws them only at rest, with the engine ends at the narrow station; only the replay and the film move them.</li>
<li><b>Open.</b> The stroke-to-angle field solve; plume wings, glare and heating on the stern; FD-DPA-P effectiveness; Lance field strength and stored energy
(OD-018); passive stern protection mass; the joints and long-term ageing of the outer beams.</li></ul>
<details><summary>Assumptions of this replay</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Name</th><th scope="col">Value</th><th scope="col">Why</th></tr></thead>
<tbody>{assumptions}</tbody></table></div></details>
<details><summary>Released values it rests on</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Name</th><th scope="col">Value</th><th scope="col">Source</th></tr></thead>
<tbody>{sources}</tbody></table></div></details>
{shield_terms.legend_html(esc)}</section>
<section id="export"><h2>Timeline export</h2>
<p>The same clock drives both films (DPA-5 and #59). Its export holds the reference scenario's protection state on the display clock, four keyframes per display
second, with the knots that map display seconds to mission time: <a href="{REPO}lab/studies/mission-replay/results/dpa4_film.json" rel="noopener">dpa4_film.json</a>.
The films keep the clock of the earlier flight (<a href="{REPO}lab/studies/mission-replay/results/dpa4.json" rel="noopener">dpa4.json</a>).
The data on this page come from <a href="{REPO}lab/studies/mission-replay/results/leg_today.json" rel="noopener">leg_today.json</a> (inputs {esc(d["inputs_hash"])}; Fiji ledger
{esc(mb["fiji_crown_json"])}, DPA-1 {esc(mb["dpa1"])}, DPA-2 {esc(mb["dpa2"])}, DPA-3 {esc(mb["dpa3"])}).</p></section>'''
    body = story_fold.records(body, keep=('The film', 'The films'), basis=('Timeline export', 'What this is, and what it is not'), rename={'Timeline export': 'Source and basis: the data behind the replay'})
    (out_dir / 'index.html').write_text(page(SIM_NAME['mission'], 'Replay one 0.016 c leg of Wayfarer from rest to rest: acceleration bow first, '
                                             'the engines-off flip, braking engine first, with the protective modes and the dust, on one clock.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('mission', 'One leg from rest to 0.016 c and back to rest: what leads into the dust, and what protects it.',
                                                    'Press play, then jump to the flip and watch the velocity stay put while the ship turns.',
                                                    ('Dust met', '#dust'))))
    return True
