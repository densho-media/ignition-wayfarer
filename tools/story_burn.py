"""engineering/burn/: The Burn, the experience layer of the human acceleration model (web/engineering/burn.js).

The first Burn Cascade chapter (lung and Breath Mod) as one guided loop in a generated 3D couch station and a 3D chest. It
reads the same human_g.json as the engineering page (tools/story_human.py writes it); this file writes only the page.
"""
import json
from html import escape as esc
from pathlib import Path

COUCH = Path(__file__).resolve().parents[1] / 'lab/studies/acceleration-couch/results/couch.json'

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../human-g.css">
<link rel="stylesheet" href="../burn.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../burn.js"></script>'''


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def couch_html():
    """FX-C1: the couch you lie on, as a human system (lab/studies/acceleration-couch, read only). Detail behind a disclosure."""
    if not COUCH.exists():
        return ''
    C = json.loads(COUCH.read_text()); o, hl, er = C['orientation'], C['head_limbs'], C['entry_recovery']
    rows = ''.join(f'<tr><td>{esc(i["item"])}</td><td>{esc(i["verdict"])}</td><td>{esc(i["basis"])}</td></tr>' for i in C['items'])
    bands = ''.join(f'<li>{"up to " + str(b["up_to_g"]) + " G" if b["up_to_g"] != "any" else "at any load"}: {esc(b["what"])}</li>' for b in hl['bands'])
    return f'''<section id="couch"><h2>The couch you lie on</h2>
<p>The couch in the station is the production FX-C1 couch that stands in every berth sector, in its burn pose: the same parts the ship's Blender model
draws, slid headward on its yoke with the legrest raised and the display arch clipped in front of the face {cls("MODEL")}. It is sized as a human system against the ship's
loads: the load goes straight through the chest, and for a 10 G emergency it trims {o["emergency_trim_deg"] - 90:.0f} degrees head-down on its trunnions, which in the model buys an
unmodified crew member {o["natural_10g_operate_s"][1]:.0f} s of useful work out of the minute instead of {o["natural_10g_operate_s"][0]:.0f} s {cls("ESTIMATE")}. <b>Emergency trim</b>
shows that setting in the station; the run itself keeps the chapter's back angle, and the trim is the couch study's value, not a mechanism the production model checks.</p>
<ul>{bands}</ul>
<details><summary>Every requirement and its verdict</summary><table><thead><tr><th>Item</th><th>Verdict</th><th>Basis</th></tr></thead><tbody>{rows}</tbody></table>
<p class="meta">The burn warning has to come {er["warning_needed_s"]:.0f} s ahead of an emergency burn. Skin pressure follows a fit to the Reswick and Rogers curve, strengths are recalled
population values, and the clocks are the human model's; nothing here is medically validated. Study: lab/studies/acceleration-couch.</p></details></section>'''


def build(d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    M, H = d['mods']['breath'], d['headline']
    layers = ''.join(f'<label><input type="checkbox" value="{k}" checked> {l}</label>' for k, l in
                     (('skin', 'Body'), ('bone', 'Ribs and spine'), ('lung', 'Lungs'), ('heart', 'Heart'), ('head', 'Head and neck'), ('organs', 'Organs'), ('pool', 'Blood'), ('flow', 'Air and blood'), ('mod', 'Burnmod')))
    body = f'''<header><p class="eyebrow">Project FORTRESS · the Burn Cascade</p><h1>The Burn</h1>
<p class="lead">Lie on a Wayfarer burn couch, take a hard burn in the body you have, find the limit, look inside yourself, and fly it again with a Burnmod. Seven chapters, each fitted on top of the last: breathing, the heart, the vessels, the organs, the skeleton, the oxygen in the brain, and the eyes.</p></header>
<section class="burn" id="burn" data-stage="intro" data-view="station">
  <p id="b-chap" aria-label="Chapters"><span id="b-chapter" class="meta"></span></p>
  <ol id="b-steps" aria-label="Chapter steps"><li>Experience</li><li>Understand</li><li>Engineer</li><li>Repeat</li><li>Improve</li></ol>
  <div class="b-main">
    <div class="b-stage" id="b-stage"><canvas id="b-gl" aria-label="First-person view from a burn couch, or the chest in 3D"></canvas><div id="b-veil" aria-hidden="true"></div>
      <p class="b-tag">TRAINING SIMULATION · research load · the room is a MODEL render of the berth sector · Wayfarer's own drive gives 0.14 to 0.37 G</p>
      <p class="b-tag b-tag2">ILLUSTRATIVE anatomy · the numbers beside it are the model's</p></div>
    <div class="b-side">
      <div class="b-guide"><div class="b-who" aria-hidden="true">LT</div><div><p class="eyebrow">Dr. Laisa Tawake · ship's physician</p><p id="b-line" aria-live="polite">Loading the burn deck.</p><p id="b-actions"></p></div></div>
      <ul id="b-fx" aria-label="What you are feeling, and why"></ul>
      <div class="b-anat">
        <div class="lever"><label for="a-load"><span id="a-lever">Load on the chest</span> <output id="a-load-o">1.0 G</output></label><input type="range" id="a-load" min="1" max="10" step="0.1" value="1"></div>
        <dl id="a-dl"></dl>
        <p id="a-views" aria-label="Views"><button class="secondary" value="side">Side</button> <button class="secondary" value="head">Head</button> <button class="secondary" value="belly">Belly</button> <button class="secondary" value="spine">Back</button> <button class="secondary" value="above">Above</button> <button class="secondary" value="slice">Slice</button> <button class="secondary" value="front">From the feet</button></p>
        <div class="lever two"><label for="a-cut">Slice</label><input type="range" id="a-cut" min="0" max="1" step="0.01" value="0"><label for="a-explode">Pull apart</label><input type="range" id="a-explode" min="0" max="1" step="0.01" value="0"></div>
        <p id="a-layers">{layers}</p>
        <p class="meta" id="a-hint"></p></div>
    </div>
  </div>
  <div id="b-cards"></div>
  <div id="b-compare"></div>
  <div class="b-med"><canvas id="b-inst" aria-label="Medical instruments: heart rate, breathing, blood oxygen, pressure at the eye, breathing-muscle reserve, ability to work"></canvas></div>
  <p class="b-set"><span id="b-clock">Simulated time 00:00 · clock ×1</span>
    <button id="t-sound" class="secondary" aria-pressed="false">Sound</button> <button id="t-voice" class="secondary" aria-pressed="false">Voice</button>
    <button id="t-vision" class="secondary" aria-pressed="true">Vision effects</button> <button id="t-motion" class="secondary" aria-pressed="true">Motion</button>
    <button id="t-trim" class="secondary" aria-pressed="false" title="Lying only: the couch turns on its trunnions as for a 10 G emergency. The run keeps the chapter's back angle.">Emergency trim</button></p>
</section>
<section><h2>What this chapter shows</h2>
<p><b>Lying down protects the eyes and the brain, not the lungs.</b> On a couch the blood column between heart and eye is short, so vision holds far beyond the 4 G at which a
seated person greys out. The limit moves to the chest: the load closes the back of the lung, blood oxygen falls, and the breathing muscles tire. Centrifuge volunteers in
the 1950s and 60s held 6 G chest-to-back for minutes, not hours {cls("MEASURED")}.</p>
<p><b>The Breath Mod</b> ({esc(M["canon"])}, {esc(M["source"])}, about year {M["year"]}) is IGNITION's first answer {cls("FICTION")}. {esc(M["how"])} It leans on real biology: {esc(M["analogue"][0].lower() + M["analogue"][1:])}
Price: {esc(M["cost"][0].lower() + M["cost"][1:])}</p>
<p><b>How far to trust it.</b> The run uses the reduced model of the <a href="../human-g/">engineering page</a>: the breathing clock is fitted to centrifuge data, the other body clocks are
estimates, the Burnmod values are fiction, and the 3D chest is an illustration driven by the model's oxygen number, not a simulation of tissue. The sound is synthesised: heartbeat and
breathing follow the model's rates; the drive is heard only as vibration through the couch, because nothing carries sound outside the hull.</p>
<p class="meta">Six more chapters follow the same loop: Burn Heart, Vascular Flow, the Web, Bone, Deep Blood, Neural Cradle. In the model a natural human on the couch works {H["couch:natural"]["op_60s"]:.1f} G for a minute; the full stack {H["couch:stack"]["op_60s"]:.1f} G.</p></section>''' + couch_html()
    (out_dir / 'index.html').write_text(page('The Burn · Wayfarer', 'Take a hard burn on a Wayfarer couch as an unmodified human, look inside your chest, and fly it again with the first Burnmod.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
