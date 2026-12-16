"""engineering/mission/: the 0.016 c mission replay (DPA-4, issue #49, program #45). One deterministic timeline from rest to 0.016 c and back
to rest: acceleration bow first, coast, the engines-off flip, braking engine first, arrival and stow, with the engine-end poses (DPA-2), the
EYE turrets and the stern Dust Lance (DPA-3) and the dust the ship meets (Science Baseline, dust-impacts rules through DPA-1).

Reads the lab study's `site.py --json` (lab/studies/mission-replay/results/dpa4.json, never runs the model), writes the page and one data
file (mission.json); web/engineering/mission.js replays it on a 2-D canvas, interpolating the study's rows and adding nothing to them. No
model download and no 3D runtime of its own. Nothing here is a production, canon or register change: the page states each standing.
"""
import json
import shutil
from html import escape as esc

import shield_terms

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../mission.css">
<script type="module" src="../mission.js"></script>'''

REPO = 'https://github.com/densho-media/ignition-wayfarer/blob/main/'
STAND = {'PHYSICS': ('KNOWN', 'physics'), 'SOURCE': ('RELEASED', 'released value'), 'CANDIDATE': ('CANDIDATE', 'candidate'),
         'PROPOSED': ('ASSUMED', 'proposed Fiction Delta'), 'OPEN': ('OPEN', 'open'), 'ILLUSTRATIVE': ('PROTOTYPE', 'illustrative')}


def st(key):
    c, w = STAND[key]
    return f'<span class="st st-{c}">{esc(w)}</span>'


def num(v, p=0):
    return f'{v:,.{p}f}'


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
    for f, name in ((mp4, mp4.name), (vtt, vtt.name), (img, f'{stem}.jpg')):
        shutil.copyfile(f, fd / name)
    mb = mp4.stat().st_size / 1e6
    return (f'<figure class="mr-film"><video controls preload="none" playsinline poster="film/{stem}.jpg" aria-label="{esc(title)}">'
            f'<source src="film/{mp4.name}" type="video/mp4"><track kind="captions" src="film/{vtt.name}" srclang="en" label="English" default>'
            f'</video><figcaption><b>{esc(title)}</b> · {esc(line)} <span class="meta">MP4, {mb:.1f} MB, loads when played · '
            f'<a href="film/{vtt.name}">captions</a></span></figcaption></figure>')


def films(e, out_dir):
    src = e['folder'] / 'film' / 'renders'; fd = out_dir / 'film'
    current = film_card(src, fd, *CURRENT_FILM)
    history = ''.join(film_card(src, fd, *f) for f in HISTORICAL_FILMS)
    if not (current or history):
        return ''
    old = (f'<details class="mr-history"><summary>Earlier films (historical)</summary><p>{st("CANDIDATE")} Made before the shield names changed and '
           f'before the reconciled ship: their engine-first shots show the stern without the Stern Shield, Shield Skirt or Engine Armour. Kept as '
           f'evidence of that configuration.</p><div class="mr-films">{history}</div></details>') if history else ''
    return (f'<section id="films"><h2>The leg as a film</h2><p>{st("CANDIDATE")} The current ship, as production builds it, flies the reference leg of this '
            f'page on the same rows; the film adds no number. The leg was flown on the lighter earlier ship and is not re-flown: the end card says how '
            f'far the extra mass moves it. {st("ILLUSTRATIVE")} Dust, plume looks and the cyan protective spread are drawn, not simulated; time is compressed.</p>'
            f'<div class="mr-films">{current}</div>{old}</section>')


def build(e, d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    d = shield_terms.apply(d)                      # lab sentences under the current shield names (#77)
    keep = ('study', 'status', 'contract', 'inputs_hash', 'model_base', 'sources', 'assumptions', 'drive', 'ship', 'enums', 'exposure_keys',
            'exposure_labels', 'target_events', 'scenarios', 'headline')
    (out_dir / 'mission.json').write_text(json.dumps({k: d[k] for k in keep}, separators=(',', ':')))
    sc = {x['id']: x for x in d['scenarios']}
    ref, rat, h, dr = sc['ref']['summary'], sc['rating']['summary'], d['headline'], d['drive']
    S, A = d['sources'], d['assumptions']
    lab = f'../{e["kind_dir"]}/{e["folder"].name}/'
    buttons = ''.join(f'<button type="button" data-scn="{x["id"]}" aria-pressed="{str(x["id"] == "ref").lower()}"'
                      f'{" class=stress" if x["profile"] != "CAP" else ""} title="{esc(x["line"])}">{esc(x["title"])}</button>' for x in d['scenarios'])
    rows = ''
    for x in d['scenarios']:
        s = x['summary']
        rows += (f'<tr><th scope="row">{esc(x["title"])}</th><td class="num">{num(s["accelerate"]["days"], 1)} d</td>'
                 f'<td class="num">{num(s["coast"]["days"], 0)} d</td><td class="num">{num(s["brake"]["days"], 1)} d</td>'
                 f'<td class="num">{num(s["trip_days"], 1)} d</td><td class="num">{num(s["distance_AU"], 1)} AU</td>'
                 f'<td class="num">{num(s["max_thrust_MN"], 2)} MN</td><td class="num">{s["accelerate"]["a_start_g"]:.3f} → {s["max_accel_g"]:.3f} g</td>'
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
              f'{num(ref["dhe3_burned_t"], 0)} t of deuterium and helium-3 completely, nearly all of the {num(ref["propellant_t"], 0)} t of propellant: at this '
              f'exhaust speed the jet is almost pure fusion ash')
    assumptions = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(json.dumps(v["value"]) if not isinstance(v["value"], str) else v["value"])}</td>'
                          f'<td>{esc(v["why"])}</td></tr>' for k, v in A.items() if k != 'display_s')
    sources = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(str(v["value"]))}</td><td>{esc(v["why"])}</td></tr>' for k, v in S.items())
    mb = d['model_base']
    cmp = d.get('dpa1_comparison', {})
    body = f'''<header><p class="eyebrow">Simulations · mission · candidate</p><h1>The 0.016 c leg: accelerate, flip, brake</h1>
<p class="lead">Wayfarer speeds up bow first, turns end over end with its engines off, and brakes engine first, so after the flip its four engines lead
into the dust. This replay runs one leg from rest to 0.016 c and back to rest on a single clock. Speed, mass, thrust, engine-end pose, EYE turrets,
stern Dust Lance and the dust count all follow that clock.</p>
<p>{st("CANDIDATE")} The replay draws the DPA candidate made before the reconciled ship: no Stern Shield or Engine Armour, earlier turret poses.
 <a href="#films">The film</a> flies the current ship; the current model is in <a href="../../viewer/">Explore Ship</a> and its protection on <a href="../protection/">Dust protection</a> · {st("SOURCE")} 21.77 MN verified structural rating ·
 {st("OPEN")} protective plume effectiveness · <a href="{lab}">the study behind this page</a> · <a href="../../viewer/#eng=N1">the engines in 3D</a></p></header>
<section class="ign mr" id="mr" aria-label="Mission replay">
  <p class="presets mr-scn" role="group" aria-label="Scenario">{buttons}</p>
  <p class="meta mr-line" id="mr-line"></p>
  <div class="stage mr-stage" id="stage">
    <canvas id="mr-view" role="img" aria-label="Side view of Wayfarer flying the leg: body axis, thrust and velocity arrows, plumes, EYE turrets, stern Lance and illustrative dust"></canvas>
    <ul class="mr-key" aria-label="Arrows"><li><i class="k-body"></i>body axis (bow)</li><li><i class="k-thrust"></i>thrust on the ship</li>
      <li><i class="k-vel"></i>velocity</li><li><i class="k-dust"></i>incoming dust</li></ul>
    <div class="hud" id="hud" aria-label="Telemetry"></div>
    <div class="evcap mr-cap" id="cap" aria-live="polite"></div>
    <p class="mr-tag" id="mr-tag">Time compressed · dust particles illustrative, counts from the model</p>
  </div>
  <div class="itools">
    <span class="nav" role="toolbar" aria-label="Playback"><button id="play" aria-label="Play">▶</button><button id="restart" aria-label="Replay from the start">↺</button></span>
    <input type="range" id="scrub" min="0" max="1000" value="0" aria-label="Replay position">
    <span class="clock" id="clock"></span>
  </div>
  <ol class="mr-phases" id="phases" aria-label="Phases"></ol>
  <p class="presets mr-opts" role="group" aria-label="Display"><label><input type="checkbox" id="fd"> Draw the proposed Fiction Delta FD-DPA-P
    (charged residue turned aside by the wide plume; effectiveness OPEN, never counted)</label></p>
</section>
{films(e, out_dir)}
<section id="numbers"><h2>The leg in numbers</h2>
<p>{st("PHYSICS")} The rocket equation fixes the propellant: each 0.016 c burn at {dr["ve_m_s"] / 1e6:.2f} Mm/s needs a mass ratio of
{2.718281828 ** (0.016 * 299792458 / dr["ve_m_s"]):.4f}. That costs {num(ref["accelerate"]["propellant_t"])} t to speed up from {num(dr["departure_t"])} t and
{num(ref["brake"]["propellant_t"])} t to stop with the wide plume, about 6 % more than the narrow plume needs. {st("SOURCE")} The reference scenarios hold
thrust at the verified {num(dr["cap_MN"], 2)} MN, so the engines run at {100 * dr["cap_power_share"]:.0f} % power and the burns take {num(ref["accelerate"]["days"], 1)} and
{num(ref["brake"]["days"], 1)} days. Acceleration rises from {ref["accelerate"]["a_start_g"]:.3f} g to {ref["max_accel_g"]:.3f} g as propellant is used, never above
the 0.25 g sizing. The drive's own 0.25 g rating needs {num(rat["max_thrust_MN"], 1)} MN at departure. The structure is verified only to 21.77 MN, so that
scenario runs only as a labelled comparison.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Scenario</th><th scope="col">Accelerate</th><th scope="col">Coast</th><th scope="col">Brake</th>
<th scope="col">Trip</th><th scope="col">Distance</th><th scope="col">Peak thrust</th><th scope="col">Acceleration</th><th scope="col">Propellant</th>
<th scope="col">End mass</th><th scope="col">Within 21.77 MN</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">The flip takes {num(ref["flip_s"])} s with the engines off (a candidate timing, not verified attitude performance).
The table shows propellant closing for one modeled leg, not that the ship survives it. The reference leg ends at {num(ref["r_end_AU"], 1)} AU, and its ship clock runs
{num(ref["ship_clock_behind_min"], 0)} min behind the departure frame (special relativity at 0.016 c). The leg uses {energy}. Propellant left: {num(ref["propellant_left_t"])} t
above the dry mass. That is a single-leg figure, not a reserve.</p>
<details><summary>Compared with DPA-1</summary><p>{esc(cmp.get("note", ""))} DPA-1 had {num(cmp.get("accelerate_days", 0), 1)} and
{num(cmp.get("brake_days_wide", 0), 1)} days. DPA-3 sized the turret arm at the braking start ({cmp.get("brake_start_g_wide", 0):.3f} g); at the verified rating it is
{ref["brake"]["a_start_g"]:.3f} g, so those loads are bounding.</p></details></section>
<section id="dust"><h2>Dust met on the way</h2>
<p>{st("PHYSICS")} Expected numbers of grains that would breach each face, from the dust-impacts environment through the DPA-1 faces: bare 5 mm faces, the Bow Shield behind
its 2 m stand-off, and no credit for any field or plume. The design rule is {d["target_events"]:g} per mission. The small figures give the LOW to HIGH dust bracket.</p>
<div class="scroll" tabindex="0"><table class="mr-dust"><thead><tr><th scope="col">Scenario (NOMINAL dust)</th>{dust_head}</tr></thead><tbody>{dust_rows}</tbody></table></div>
<ul><li>{st("PHYSICS")} Braking lasts longer at the verified rating, so the engine fronts and stern disc take about twice DPA-1's counts:
{cnt(ref["exposure"]["engine_fronts"])} and {cnt(ref["exposure"]["stern_disc"])} on the reference leg, braking far out at about 270–324 AU.
Braking inbound through the Kuiper belt raises that to {cnt(sc["inbound"]["summary"]["exposure"]["engine_fronts"])} and {cnt(sc["inbound"]["summary"]["exposure"]["stern_disc"])}.
The shortest leg stops inside the belt: {cnt(sc["short"]["summary"]["exposure"]["engine_fronts"])} and {cnt(sc["short"]["summary"]["exposure"]["stern_disc"])}.</li>
<li>{st("OPEN")} The bow-first Bow Shield count ({cnt(ref["exposure"]["brow"])}) is the existing gap of the dust-impacts study: grains above about 7 µg defeat the 2 m stand-off. It stays open; this replay does not change it
and does not show that the Bow Shield stops these grains.</li>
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
<ul><li><b>A single-leg demonstration.</b> It is not the four-burn full return: the released compromise reaches {dr["four_burn_v_c"]:.4f} c with no emergency reserve, and this
replay does not change that. It does not claim reserves or qualification.</li>
<li><b>Frame of reference.</b> {esc(A["frame"]["why"])}. The Sun's gravity (escape speed 42 km/s at 1 AU) and Earth's 30 km/s orbit change the cruise speed by under 1 %
and are left out. The path is radial; the end point at {num(A["reference_end_au"]["value"], 0)} AU is a comparison distance, not a destination.</li>
<li><b>Three directions.</b> The body axis points to the bow. Thrust on the ship always points along it. The velocity, and the incoming dust with it, points along the
bow before the flip and along the stern after it. The Bow Shield does not lead after the flip.</li>
<li><b>Candidate hardware.</b> The L4 carriage (DPA-2), the EYE turrets and the stern Lance (DPA-3) are candidates. Their timings and interlocks are the
ones those studies set, and the replay checks every interlock on every row. The production model carries the turrets and the Lance as candidates but draws them only at rest, with the engine ends at the narrow station; only the replay and the film move them.</li>
<li><b>Open.</b> The stroke-to-angle field solve; plume wings, glare and heating on the stern; FD-DPA-P effectiveness; Lance field strength and stored energy
(OD-018); passive stern protection mass; Fortress-F or a re-sized structure above 21.77 MN (SR-22-1).</li></ul>
<details><summary>Assumptions of this replay</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Name</th><th scope="col">Value</th><th scope="col">Why</th></tr></thead>
<tbody>{assumptions}</tbody></table></div></details>
<details><summary>Released values it rests on</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Name</th><th scope="col">Value</th><th scope="col">Source</th></tr></thead>
<tbody>{sources}</tbody></table></div></details>
{shield_terms.legend_html(esc)}</section>
<section id="export"><h2>Timeline export</h2>
<p>The same clock drives both films (DPA-5 and #59). Its export holds the reference scenario's protection state on the display clock, four keyframes per display
second, with the knots that map display seconds to mission time: <a href="{REPO}lab/studies/mission-replay/results/dpa4_film.json" rel="noopener">dpa4_film.json</a>.
The data on this page come from <a href="{REPO}lab/studies/mission-replay/results/dpa4.json" rel="noopener">dpa4.json</a> (inputs {esc(d["inputs_hash"])}; Fiji ledger
{esc(mb["fiji_crown_json"])}, DPA-1 {esc(mb["dpa1"])}, DPA-2 {esc(mb["dpa2"])}, DPA-3 {esc(mb["dpa3"])}).</p></section>'''
    (out_dir / 'index.html').write_text(page('The 0.016 c leg · Wayfarer', 'Replay one 0.016 c leg of Wayfarer from rest to rest: acceleration bow first, '
                                             'the engines-off flip, braking engine first, with the protective modes and the dust, on one clock.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('mission', 'One leg from rest to 0.016 c and back to rest: what leads into the dust, and what protects it.',
                                                    'Press play, then jump to the flip and watch the velocity stay put while the ship turns.',
                                                    ('Dust met', '#dust'))))
    return True
