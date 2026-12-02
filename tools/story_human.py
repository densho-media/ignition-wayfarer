"""engineering/human-g/: Human limits, the first FORTRESS page (lab/studies/human-acceleration, web/engineering/human-g.js).

The natural human's acceleration envelope beside the Burn Stack's. Every number is written into the page from the study's result
(site.py --json), so the page reads without JavaScript; the script redraws the chart and flies the runs from the same parameters.
"""
import json
from html import escape as esc

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../human-g.css">
<script type="module" src="../human-g.js"></script>'''
KEEP = ('study', 'version', 'body', 'channels', 'order', 'mods', 'mod_order', 'couplings', 'metabolic_load', 'equipment', 'postures', 'g_grid', 'const',
        'targets', 'anchors', 'checks', 'headline')


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def build(e, d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = {k: d[k] for k in KEEP}
    keep['envelopes'] = {k: v for k, v in d['envelopes'].items() if k.endswith(':0')}      # the natural reference; the rest is computed live
    (out_dir / 'human_g.json').write_text(json.dumps(keep, separators=(',', ':')))
    H, T, B = d['headline'], d['targets'], d['body']
    g = lambda v: 'below 1.25' if v is None else f'{v:.1f}'
    nc, sc, nu, su = H['couch:natural'], H['couch:stack'], H['upright:natural'], H['upright:stack']
    col = 1060 * 9.80665 * B['h_heart_eye_m'] / 133.322
    mods = ''.join(f'<li><label><input type="checkbox" value="{m}"><span>{esc(M["name"])}<small>{esc(M["source"].split(" (")[0])} · Y{M["year"]}</small></span></label></li>'
                   for m, M in ((m, d['mods'][m]) for m in d['mod_order']))
    ladder = ''.join(f'<tr><td>{"Natural human" if not r["mods"] else "+ " + esc(d["mods"][r["mods"][-1]]["name"])}</td><td class="num">{g(r["couch_60s"])}</td>'
                     f'<td class="num">{g(r["couch_7d"])}</td><td class="num">{g(r["upright_1h"])}</td><td class="num">{g(r["upright_7d"])}</td>'
                     f'<td>{esc(d["channels"][r["first_limit_3g"]]["limit"]) if r["first_limit_3g"] else "none within 60 days"}</td></tr>' for r in d['ladder'])
    duty = ''.join(f'<tr><td>{r["upright_h"]} h</td>' + ''.join(f'<td class="num">{x["limit_g"]:.1f} G</td>' for x in d['duty']['rows'] if x['upright_h'] == r['upright_h']) + '</tr>'
                   for r in d['duty']['rows'] if r['who'] == 'natural')
    modrows = ''.join(f'<tr><td><b>{esc(M["name"])}</b><br><span class="meta">{esc(M["canon"])} · {esc(M["source"])} · about Y{M["year"]}</span></td><td>{esc(M["solves"])}</td>'
                      f'<td>{esc(M["how"])}</td><td>{esc(M["analogue"])}</td><td>{esc(M["cost"])}</td></tr>' for M in (d['mods'][m] for m in d['mod_order']))
    chan = ''.join(f'<tr><td>{esc(c["limit"])}</td><td>{cls(c["cls"])}</td><td>{esc(c["basis"])}</td></tr>' for c in d['channels'].values())
    anchors = ''.join(f'<tr><td>{esc(a["axis"])}</td><td class="num">{a["g"]:g} G</td><td class="num">{"" if a["t_s"] is None else (f"{a['t_s']:g} s" if a["t_s"] < 600 else f"{a['t_s'] / 3600:g} h")}</td>'
                      f'<td>{esc(a["what"])}</td><td>{esc(a["source"])}</td><td>{"re-read 2026-12-02" if a["checked"] == "search" else "from the literature, source to re-read"}</td></tr>' for a in d['anchors'])
    deltas = ''.join(f'<tr><td><code>{x["id"]}</code> {esc(d["mods"][x["mod"]]["name"])}</td><td>{esc(x["quantity"])}</td><td>{esc(x["baseline"])}</td><td>{esc(x["required"])}</td>'
                     f'<td>{esc(x["adopted"])}</td></tr><tr><td></td><td colspan="4" class="meta">{esc(x["note"])}</td></tr>' for x in d['deltas'])
    coup = ''.join(f'<li><b>{esc(d["mods"][c["has"]]["name"])}</b> without <b>{esc(d["mods"][c["lacks"]]["name"])}</b>: {esc(c["why"].lower())}.</li>' for c in d['couplings'])
    body = f'''<header><p class="eyebrow">Project FORTRESS · the human · science baseline and fiction delta</p><h1>Human limits: who can fly this ship</h1>
<p class="lead">Lying on a couch, an unmodified person can work at about {g(nc["op_60s"])} G for a minute. Centrifuges showed that sixty years ago. What nobody can
do is live under load: the model gives {g(nc["op_7d"])} G for a week lying still and {g(nu["op_7d"])} G on your feet. Wayfarer's First Ignition burn rises to
1.5 G over {T["sustained_days"]} days, and the ship is now being designed for {T["sustained_g"]:.0f} G burns and {T["emergency_g"]:.0f} G emergencies. In IGNITION the answer is
the Burn Stack, seven modifications of the body. With all seven the same model gives {g(sc["op_60s"])} G for a minute and {g(sc["op_7d"])} G for a week lying down,
and {g(su["op_7d"])} G for a week upright.</p>
<p>{cls("MEASURED")} human experiments · {cls("ESTIMATE")} reasoned beyond the data · {cls("FICTION")} the Burn Stack, which does not exist</p></header>
<section class="ign hg" data-mode="envelope">
  <div class="ign-modes" role="tablist" aria-label="View">
    <button role="tab" data-mode="envelope" aria-selected="true"><b>The envelope</b><span>How much load, for how long</span></button>
    <button role="tab" data-mode="ride" aria-selected="false"><b>Fly a burn</b><span>Hold a load and see what fails first</span></button>
    <button role="tab" data-mode="live" aria-selected="false"><b>Living under load</b><span>{T["sustained_days"]} days, working and sleeping</span></button></div>
  <div class="stage" id="stage"><canvas id="hg-view" aria-label="Chart of tolerable acceleration against duration, or the view from the burn station"></canvas></div>
  <div class="ign-side" role="region" aria-label="Controls and results">
    <p class="who"><b id="stack-n">Natural human</b>
      <span role="group" aria-label="Posture"><button data-posture="couch" aria-pressed="true">Lying on a couch</button> <button data-posture="upright" aria-pressed="false">Upright</button></span>
      <label id="equip-row" hidden><input type="checkbox" id="equip"> Anti-G suit and straining (today's equipment)</label></p>
    <ul id="mods" aria-label="Burnmods fitted">{mods}</ul>
    <p class="presets"><button id="stack-next">Fit the next Burnmod</button> <button id="stack-all">Full Burn Stack</button> <button id="stack-none">Natural human</button></p>
    <ul id="e-warn" hidden></ul>
    <div data-for="envelope">
      <p class="key"><span><i></i>can still work</span><span class="k-c"><i></i>stays conscious</span><span class="k-s"><i></i>survives (estimate)</span>
        <span class="k-n"><i></i>natural human, for comparison</span><span class="k-m"><i></i>measured in people</span><span class="k-t"><i></i>Wayfarer design targets</span></p>
      <div class="readouts" id="e-read" aria-live="polite"></div></div>
    <div data-for="ride">
      <div class="lever"><label for="r-g">Load to hold <output id="r-g-o"></output></label><input type="range" id="r-g" min="2" max="24" step="0.5" value="6"></div>
      <p class="presets"><button class="button" id="r-go">Start the burn</button> <label><input type="checkbox" id="calm"> Calm display (no tunnel vision or dimming)</label></p>
      <div id="r-tm" aria-live="off"></div>
      <div id="r-card" hidden aria-live="polite"></div></div>
    <div data-for="live">
      <div class="lever"><label for="l-g">Steady load <output id="l-g-o"></output></label><input type="range" id="l-g" min="1" max="6" step="0.1" value="{T["sustained_g"]}"></div>
      <div class="lever"><label for="l-up">Hours a day on your feet <output id="l-up-o"></output></label><input type="range" id="l-up" min="0" max="18" step="1" value="10"></div>
      <div class="readouts" id="l-read" aria-live="polite"></div>
      <p class="meta">Each line is one body system filling toward its limit while upright and draining while lying down.</p></div>
  </div>
</section>
<section><h2>What the model says</h2>
<p><b>Brief survival is the easy part.</b> The owner's first targets were {T["sustained_g"]:.0f} G for days and {T["emergency_g"]:.0f} G for a minute. The second is almost
within reach of a natural human on a couch ({g(nc["conscious_60s"])} G conscious for a minute in the model, in line with the 1960s centrifuge runs). The first is far outside
anything measured: the longest human exposure is one day at 2 G.</p>
<p><b>Posture decides everything.</b> Each G costs {col:.0f} mmHg of blood pressure between heart and eye when you are upright and about a fifth of that lying down. That
is why a relaxed, seated person loses vision near 4 G but a person on their back keeps it past 10 G, and why every high burn is flown lying down.</p>
<p><b>The stack only works as a stack.</b> Fit the Burnmods one at a time and the one-minute limit climbs, but the week-long limit hardly moves until the seventh is in:
whichever system is still natural ends the burn.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Fitted, in canon order</th><th>1 min lying, G</th><th>{T["sustained_days"]} d lying, G</th><th>1 h upright, G</th><th>{T["sustained_days"]} d upright, G</th>
<th>First limit at 3 G lying</th></tr></thead><tbody>{ladder}</tbody></table></div>
<p><b>Living at 3 G means lying down half the day.</b> Highest steady load lived through for {T["sustained_days"]} days, by hours spent upright each day:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Upright each day</th><th>Natural human</th><th>Full Burn Stack</th></tr></thead><tbody>{duty}</tbody></table></div>
<p class="meta">Resulting envelope proposed for the ship's design, not yet canon: {T["sustained_g"]:.0f} G sustained with the crew upright up to 16 h a day, and {T["emergency_g"]:.0f} G emergency burns
flown on couches for up to about an hour ({g(sc["op_1h"])} G for one hour in the model).</p></section>
<section><h2>The seven Burnmods</h2>
<p>{cls("FICTION")} Names, order, source Wild Zones and dates are IGNITION canon. The mechanisms, analogues and prices below are this study's proposal.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Burnmod</th><th>Natural limit it answers</th><th>What it changes</th><th>Real biology it leans on</th><th>Price</th></tr></thead><tbody>{modrows}</tbody></table></div>
<h3>What a missing partner costs</h3><ul>{coup}<li>Every Burnmod raises the body's resting energy use; Deep Blood takes most of that back.</li></ul>
<h3>The smallest change each target asks for</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Delta</th><th>Quantity</th><th>Natural human</th><th>Needed</th><th>Adopted</th></tr></thead><tbody>{deltas}</tbody></table></div></section>
<section><h2>How far to trust this</h2>
<p>The model is a reduced one: a blood column, a pressure reflex, a brain oxygen reserve, a lung that loses gas exchange under load, and seven endurance clocks, one per
body system. Only the first of those clocks is fitted to people in centrifuges. The other six are estimates, because no one has kept a person above 2 G for more than a
day, and they decide the week-long numbers. The Burn Stack values are fiction chosen to stay inside what some animal already does. A page simulation that runs is not
evidence that such a body can be built.</p>
<details><summary>Body systems and what each natural limit rests on</summary>
<div class="scroll" tabindex="0"><table><thead><tr><th>Limit</th><th>Class</th><th>Basis</th></tr></thead><tbody>{chan}</tbody></table></div></details>
<details><summary>Measured human points</summary>
<div class="scroll" tabindex="0"><table><thead><tr><th>Axis</th><th>Load</th><th>Time</th><th>Result</th><th>Source</th><th>Checked</th></tr></thead><tbody>{anchors}</tbody></table></div>
<p class="meta">+Gz: load down the spine, upright. +Gx: load through the chest, lying on the back.</p></details>
<p class="meta"><a href="../{e["kind_dir"]}/{e["folder"].name}/">The study behind this page</a> · the page script mirrors its <code>model.py</code>, and the site check compares the two.</p></section>'''
    (out_dir / 'index.html').write_text(page('Human limits · Wayfarer engineering',
                                             'The acceleration a natural human can take, and what the seven Burnmods of IGNITION change.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('human-g', 'How much acceleration a person can take, and for how long.', 'Open Fly a burn, hold 6 G, then fit the Burnmod it offers.', ('The Burnmods', '#mods'))))
    return True
