"""engineering/burn/: The Burn, the experience layer of the human acceleration model (web/engineering/burn.js).

The first Burn Cascade chapter (lung and Breath Mod) as one guided loop in a generated 3D couch station and a 3D chest. It
reads the same human_g.json as the engineering page (tools/story_human.py writes it); this file writes only the page.
"""
from html import escape as esc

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


def build(d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    M, H = d['mods']['breath'], d['headline']
    layers = ''.join(f'<label><input type="checkbox" value="{k}" checked> {l}</label>' for k, l in
                     (('skin', 'Body'), ('bone', 'Ribs and spine'), ('lung', 'Lungs'), ('heart', 'Heart'), ('flow', 'Air and blood'), ('mod', 'Breath Mod')))
    body = f'''<header><p class="eyebrow">Project FORTRESS · the Burn Cascade · chapter 1 of 7</p><h1>The Burn: the first thing that fails is your breathing</h1>
<p class="lead">Lie on a Wayfarer burn couch, take a hard burn as an unmodified human, find the limit, look inside your own chest, and fly it again with the first Burnmod.</p></header>
<section class="burn" id="burn" data-stage="intro" data-view="station">
  <ol id="b-steps" aria-label="Chapter steps"><li>Experience</li><li>Understand</li><li>Engineer</li><li>Repeat</li><li>Improve</li></ol>
  <div class="b-main">
    <div class="b-stage" id="b-stage"><canvas id="b-gl" aria-label="First-person view from a burn couch, or the chest in 3D"></canvas><div id="b-veil" aria-hidden="true"></div>
      <p class="b-tag">TRAINING SIMULATION · research load · today's Wayfarer peaks at 1.5 G</p>
      <p class="b-tag b-tag2">ILLUSTRATIVE anatomy · the numbers beside it are the model's</p></div>
    <div class="b-side">
      <div class="b-guide"><div class="b-who" aria-hidden="true">LT</div><div><p class="eyebrow">Dr. Laisa Tawake · ship's physician</p><p id="b-line" aria-live="polite">Loading the burn deck.</p><p id="b-actions"></p></div></div>
      <ul id="b-fx" aria-label="What you are feeling, and why"></ul>
      <div class="b-anat">
        <div class="lever"><label for="a-load">Load on the chest <output id="a-load-o">1.0 G</output></label><input type="range" id="a-load" min="1" max="10" step="0.1" value="1"></div>
        <dl><div><dt>Blood oxygen {cls("ESTIMATE")}</dt><dd id="a-sat"></dd></div><div><dt>Lung closed</dt><dd id="a-closed"></dd></div><div><dt>Breaths</dt><dd id="a-rr"></dd></div></dl>
        <p id="a-views" aria-label="Views"><button class="secondary" value="side">Side</button> <button class="secondary" value="above">Above</button> <button class="secondary" value="slice">Slice</button> <button class="secondary" value="front">From the feet</button></p>
        <div class="lever two"><label for="a-cut">Slice</label><input type="range" id="a-cut" min="0" max="1" step="0.01" value="0"><label for="a-explode">Pull apart</label><input type="range" id="a-explode" min="0" max="1" step="0.01" value="0"></div>
        <p id="a-layers">{layers}</p>
        <p class="meta">Drag to turn the body. Blue: air. Bright red: blood that met air. Dark: blood that passed closed lung.</p></div>
    </div>
  </div>
  <div id="b-cards"></div>
  <div id="b-compare"></div>
  <div class="b-med"><canvas id="b-inst" aria-label="Medical instruments: heart rate, breathing, blood oxygen, pressure at the eye, breathing-muscle reserve, ability to work"></canvas></div>
  <p class="b-set"><span id="b-clock">Simulated time 00:00 · clock ×1</span>
    <button id="t-sound" class="secondary" aria-pressed="false">Sound</button> <button id="t-voice" class="secondary" aria-pressed="false">Voice</button>
    <button id="t-vision" class="secondary" aria-pressed="true">Vision effects</button> <button id="t-motion" class="secondary" aria-pressed="true">Motion</button></p>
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
<p class="meta">Six more chapters follow the same loop: Burn Heart, Vascular Flow, the Web, Bone, Deep Blood, Neural Cradle. In the model a natural human on the couch works {H["couch:natural"]["op_60s"]:.1f} G for a minute; the full stack {H["couch:stack"]["op_60s"]:.1f} G.</p></section>'''
    (out_dir / 'index.html').write_text(page('The Burn · Wayfarer', 'Take a hard burn on a Wayfarer couch as an unmodified human, look inside your chest, and fly it again with the first Burnmod.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
