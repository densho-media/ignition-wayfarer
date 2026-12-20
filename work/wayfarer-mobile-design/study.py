import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import wos  # noqa: E402

THUMBS = "../../web/thumbs/"


def icon(name, flip=False):
    style = ' style="transform:scaleX(-1)"' if flip else ""
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"{style}>{wos.ICONS[name]}</svg>'


def thumb(name, size=960):
    return f"{THUMBS}{name}-{size}.webp"


DESTINATIONS = (("discover", "Discover", "overview"), ("explore", "Explore", "ship"), ("science", "Science", "engineering"))


def nav(current, glass=False):
    items = "".join(
        f'<a class="navi{" on" if key == current else ""}"{" aria-current=page" if key == current else ""}>{icon(ic)}<span>{label}</span></a>'
        for key, label, ic in DESTINATIONS
    )
    return f'<nav class="nav{" glass" if glass else ""}" aria-label="Primary">{items}</nav>'


def chrome(current, glass=False):
    return f'<div class="statusbar"><span>9:41</span><i>●●● ▮</i></div>{nav(current, glass)}<div class="home-ind"></div>'


def help_button(glass=False):
    return f'<button class="iconbtn{" glass" if glass else ""}" aria-label="Help and about">{icon("help")}</button>'


def back_line(title):
    return (f'<div class="topline solid"><button class="iconbtn" aria-label="Back">{icon("arrow", flip=True)}</button>'
            f'<span class="backtitle grow">{title}</span>{help_button()}</div>')


EVIDENCE = {
    "phys": ("●", "Established physics"),
    "model": ("◐", "Modeled result"),
    "target": ("◇", "Design target"),
    "open": ("○", "Unresolved"),
    "fic": ("✦", "Fictional assumption"),
}


def ev(kind, text=None):
    glyph, label = EVIDENCE[kind]
    return f'<span class="ev {kind}"><b aria-hidden="true">{glyph}</b>{text or label}</span>'


def phone(body, current, glass=False, extra_class=""):
    return f'<div class="phone {extra_class}">{body}{chrome(current, glass)}</div>'


def frame(screen, caption_title, caption, wide=False):
    return (f'<div class="frame{" wide" if wide else ""}">{screen}'
            f'<div class="cap"><b>{caption_title}</b>{caption}</div></div>')


def discover_opening(overlay=""):
    body = f"""
<div class="scroll">
  <div style="position:absolute;left:-125px;top:60px;width:640px;height:360px;transform:rotate(-58deg);transform-origin:50% 50%;
    background:url({thumb('ship-3d')}) center/cover;"></div>
  <div style="position:absolute;inset:0;background:linear-gradient(#05070B00 38%,#05070BE6 62%,#05070B 72%)"></div>
  <div class="topline"><span class="mark"><span class="dot"></span>Wayfarer</span><span class="grow"></span>{help_button(True)}</div>
  <span class="cls" style="position:absolute;top:110px;left:16px">MODEL</span>
  <div style="position:absolute;left:16px;right:16px;bottom:calc(var(--nav-h) + var(--safe-bottom) + 20px)">
    <p class="eyebrow fic">IGNITION · fictional spacecraft</p>
    <h1 class="display">G.U. WAYFARER 001</h1>
    <p class="lead">A crewed fusion ship, designed as if it had to fly.</p>
    <div style="height:20px"></div>
    <a class="btn primary block">{icon('ship')}Explore the ship</a>
    <div class="row between" style="margin-top:8px">
      <a class="textlink sci">How we know {icon('arrow')}</a>
      <span class="small">↓ Scroll for the story</span>
    </div>
  </div>
</div>{overlay}"""
    return phone(body, "discover")


def chapter(img, eyebrow, title, line, chip, action, cls="MODEL", fic=False, img_h=430, pos="center"):
    return f"""
<div style="height:{img_h}px;background:url({img}) {pos}/cover;position:relative">
  <div style="position:absolute;inset:0;background:linear-gradient(#05070B00 60%,#05070B)"></div>
  <span class="cls" style="position:absolute;left:16px;bottom:12px">{cls}</span>
</div>
<div style="padding:8px 16px 0">
  <p class="eyebrow{' fic' if fic else ''}">{eyebrow}</p>
  <h2 class="title">{title}</h2>
  <p class="lead">{line}</p>
  <div class="row wrap" style="margin:12px 0 4px">{chip}</div>
  {action}
</div>"""


def discover_drive():
    body = f"""
<div class="scroll" style="top:0">
  <div class="topline solid"><span class="mark"><span class="dot"></span>Wayfarer</span><span class="grow"></span>{help_button()}</div>
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:0;right:0">
  {chapter(thumb('sim-fusion-ignition'), '1 · The drive', 'Four fusion engines, one push',
           'The ship brakes and accelerates on deuterium–helium-3 fusion, aimed through magnetic nozzles.',
           ev('model', 'Modeled result') + ev('open', 'Unresolved: target gain'),
           f'<a class="textlink sci">Why the drive is hard {icon("arrow")}</a>', cls="SIM", img_h=300)}
  <hr class="hair" style="margin:16px">
  <div style="padding:0 16px"><p class="eyebrow">2 · The habitat</p><h2 class="title" style="margin-bottom:0">Half Earth gravity</h2></div>
  </div>
</div>"""
    return phone(body, "discover")


def discover_habitat():
    body = f"""
<div class="scroll">
  <div class="topline solid"><span class="mark"><span class="dot"></span>Wayfarer</span><span class="grow"></span>{help_button()}</div>
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:0;right:0">
  {chapter(thumb('interior'), '2 · The habitat', 'Half Earth gravity',
           'Two rings turn at 4.0 rpm, so the floor 28 m from the axis pulls at 0.50 g.',
           ev('phys', 'Established physics') + ev('target', 'Design target: 12 crew'),
           f'<a class="btn secondary block" style="margin-top:8px">{icon("interior")}Walk inside</a>', img_h=300)}
  <hr class="hair" style="margin:16px">
  <div style="padding:0 16px"><p class="eyebrow">3 · Inside the hull</p><h2 class="title" style="margin-bottom:0">Every system, in its own colour</h2></div>
  </div>
</div>"""
    return phone(body, "discover")


def discover_end():
    body = f"""
<div class="scroll">
  <div class="topline solid"><span class="mark"><span class="dot"></span>Wayfarer</span><span class="grow"></span>{help_button()}</div>
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:0;right:0">
  {chapter(thumb('engineering'), '3 · Inside the hull', 'Every system, in its own colour',
           'Shield, fuel, rings, radiators and drive in the current design.',
           ev('model', 'Model of the current design'),
           f'<a class="textlink">Open it in 3D {icon("arrow")}</a>', img_h=180)}
  <div style="margin:8px 16px 0;padding:14px 16px;border-radius:14px;background:var(--surface-1);border:1px solid var(--line)">
    <p class="eyebrow">Where the evidence is</p>
    <p class="lead" style="margin:6px 0 10px">11 open problems show where the design still fails.</p>
    <a class="btn secondary block">{icon('engineering')}Go to Science</a>
  </div>
  <div style="margin:12px 16px 0;padding:14px 16px;border-radius:14px;border:1px solid #4A4370;background:#110F1C">
    <p class="eyebrow fic">The world it belongs to</p>
    <p class="lead" style="margin:6px 0 4px">Wayfarer is a fictional ship of IGNITION, worked out with real physics.</p>
    <a class="textlink" style="color:var(--violet)">About IGNITION {icon('arrow')}</a>
  </div>
  </div>
</div>"""
    return phone(body, "discover")


def explore_canvas(sheet="", selected=False, overlay="", ship_top=250, ring_xy=(150, 200)):
    ring = (f'<div style="position:absolute;left:{ring_xy[0]}px;top:{ring_xy[1]}px;width:180px;height:116px;border-radius:50%;'
            'box-shadow:0 0 0 2px var(--cyan),0 0 0 6px #74D7E833"></div>') if selected else ""
    body = f"""
<div class="scroll" style="background:#07090D">
  <div style="position:absolute;left:-105px;top:{ship_top}px;width:600px;height:338px;transform:rotate(-112deg);background:url({thumb('ship-3d')}) center/cover"></div>
  {ring}
  <div class="topline"><span class="mark"><span class="dot"></span>Explore</span><span class="grow"></span>
    <span class="cls" style="margin-right:4px">MODEL</span>{help_button(True)}</div>
  <div style="position:absolute;right:12px;top:calc(var(--safe-top) + 64px);display:flex;flex-direction:column;gap:8px">
    <button class="tool" aria-label="List of parts">{icon('records')}</button>
    <button class="tool" aria-label="Reset view">{icon('navigation')}</button>
  </div>
  {sheet if sheet else f'''
  <div style="position:absolute;left:12px;right:12px;bottom:calc(var(--nav-h) + var(--safe-bottom) + 12px);display:flex;flex-direction:column;gap:10px">
    <div class="seg" role="tablist" aria-label="View"><span class="on">Ship</span><span>Systems</span><span>Cutaway</span></div>
    <div class="row"><a class="btn primary" style="flex:1">{icon('interior')}Walk inside</a><a class="btn secondary" style="flex:1">{icon('eva')}Go outside</a></div>
  </div>
  <div style="position:absolute;left:0;right:0;bottom:calc(var(--nav-h) + var(--safe-bottom) + 132px);text-align:center"><span class="small" style="background:#05070BB3;padding:6px 12px;border-radius:14px">Drag to turn · pinch to zoom · tap a part</span></div>'''}
</div>{overlay}"""
    return phone(body, "explore", glass=True)


def component_sheet():
    return f"""
<div class="sheet" style="bottom:calc(var(--nav-h) + var(--safe-bottom));height:372px">
  <button class="grab" aria-label="Expand details"></button>
  <div class="row between"><p class="eyebrow" style="color:#E7C876">Shielding</p>
    <button class="iconbtn" style="margin:-12px -8px -12px 0" aria-label="Close">{icon('close')}</button></div>
  <h2 class="title" style="margin-top:0">Bow Shield</h2>
  <p class="lead">A 90 m plate that meets dust and gas first, with a sacrificial layer 2 m ahead of it.</p>
  <div class="kv" style="margin-top:8px"><span class="k">Stops grains up to</span><span class="v">3.42 g</span>
    <span class="m">{ev('model')}<span class="small">at 7 km/s test speed</span></span></div>
  <div class="kv"><span class="k">At cruise, 0.016 c</span><span class="v">7.28 µg</span>
    <span class="m">{ev('open', 'Unresolved')}</span></div>
  <div class="row" style="margin-top:12px"><a class="btn secondary" style="flex:1">{icon('sim')}Run the dust test</a>
    <a class="textlink sci" style="padding:0 4px">Evidence {icon('arrow')}</a></div>
</div>"""


def science_home():
    qs = (
        ("sim-fusion-ignition", "Can fusion push a ship to 0.016 c?", ev("model", "Modeled") + ev("open", "Open")),
        ("sim-dust", "What happens when dust hits at speed?", ev("model", "Modeled") + ev("open", "Open")),
        ("sim-human-g", "How much acceleration can a crew take?", ev("phys", "Physics")),
        ("sim-protection", "How is the ship protected in flight?", ev("model", "Modeled") + ev("fic", "Assumption")),
    )
    rows = "".join(
        f'<div class="qcard"><img src="{thumb(t, 480)}" alt=""><div><h3>{q}</h3><div class="row wrap" style="gap:6px">{c}</div></div></div>'
        for t, q, c in qs
    )
    body = f"""
<div class="scroll">
  <div class="topline solid"><span class="mark"><span class="dot"></span>Science</span><span class="grow"></span>{help_button()}</div>
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:16px;right:16px">
    <h1 class="title" style="font-size:28px;line-height:34px;margin:4px 0">Questions the ship must answer</h1>
    <p class="small" style="margin-bottom:6px">Pick a question; each one leads to its evidence and sources.</p>
    {rows}
    <div style="margin-top:14px" class="label">More in Science</div>
    <div class="row wrap" style="gap:8px;margin-top:10px">
      <a class="btn secondary" style="height:44px;padding:0 14px;font-size:15px">{icon('sim')}All simulations</a>
      <a class="btn secondary" style="height:44px;padding:0 14px;font-size:15px">{icon('status')}Ship state</a>
      <a class="btn secondary" style="height:44px;padding:0 14px;font-size:15px">{icon('records')}Records</a>
    </div>
  </div>
</div>"""
    return phone(body, "science")


def science_question():
    body = f"""
<div class="scroll">
  {back_line('Dust at speed')}
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:0;right:0">
    <div style="height:220px;background:url({thumb('sim-dust')}) 70% center/cover;position:relative">
      <span class="cls" style="position:absolute;left:16px;bottom:10px">SIM</span>
      <a class="btn primary" style="position:absolute;right:16px;bottom:10px;height:44px;font-size:15px;padding:0 16px">Run it</a></div>
    <div style="padding:12px 16px 0">
      <p class="eyebrow">Question</p>
      <h1 class="title" style="margin-top:2px">What happens when dust hits at speed?</h1>
      <p class="lead">At 0.016 c a grain of fine sand carries the energy of 2.75 g of TNT.</p>
      <div class="label" style="margin:14px 0 6px">What we know, and how</div>
      <div class="kv" style="grid-template-columns:auto 1fr;padding:10px 0"><span>{ev('phys')}</span><span class="small" style="color:var(--ink)">Kinetic energy ½mv² at 4,797 km/s</span></div>
      <div class="kv" style="grid-template-columns:auto 1fr;padding:10px 0"><span>{ev('model')}</span><span class="small" style="color:var(--ink)">Layer stops 3.42 g at 7 km/s</span></div>
      <div class="kv" style="grid-template-columns:auto 1fr;padding:10px 0"><span>{ev('open')}</span><span class="small" style="color:var(--ink)">Only 7.28 µg at cruise</span></div>
    </div>
  </div>
</div>"""
    return phone(body, "science")


def science_evidence():
    body = f"""
<div class="scroll">
  {back_line('Dust at speed')}
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:0;right:0">
    <div style="height:300px;background:#020305 url({thumb('sim-dust')}) 30% center/cover;position:relative;border-bottom:1px solid var(--line)">
      <span class="cls" style="position:absolute;left:16px;top:10px;color:var(--cyan);border-color:#3E7C88">SIM · running</span></div>
    <div style="padding:12px 16px 0">
      <div class="row between"><span class="label">Impact speed</span><span class="data">4,797 km/s</span></div>
      <div style="height:44px;display:flex;align-items:center"><div style="flex:1;height:4px;border-radius:2px;background:linear-gradient(90deg,var(--amber) 82%,var(--line-strong) 82%);position:relative">
        <span style="position:absolute;left:82%;top:-12px;width:28px;height:28px;margin-left:-14px;border-radius:50%;background:var(--ink-strong);box-shadow:0 0 0 4px #F2A93B55"></span></div></div>
      <div class="row" style="gap:8px"><a class="btn primary" style="flex:1;height:48px">Start</a><a class="btn secondary" style="flex:1;height:48px">Reset</a></div>
      <div style="height:12px"></div>
      <div class="disclose">The numbers behind it</div>
      <div class="disclose" style="border-top:0">Sources and studies</div>
      <div class="disclose" style="border-top:0">Fiction in this answer</div>
    </div>
  </div>
</div>"""
    return phone(body, "science")


def science_state():
    rows = (
        ("Ring rate", "4.0 rpm", "SPEC", "BASELINE"),
        ("Gravity at the ring floor", "0.50 g", "SPEC", "DERIVED"),
        ("Cabin pressure", "80 kPa", "NOM", "BASELINE"),
        ("Cruise speed", "0.016 c", "SPEC", "LOCKED"),
        ("Body length", "356.0 m", "SPEC", "WORKING"),
        ("Electrical load", "OPEN", "SPEC", None),
    )
    items = "".join(
        f'<div class="kv"><span class="k">{k}</span><span class="v"{" style=color:var(--warn)" if v == "OPEN" else ""}>{v}</span>'
        f'<span class="m"><span class="cls">{c}</span>{f"<span class=cls>{st}</span>" if st else ev("open", "Open")}</span></div>'
        for k, v, c, st in rows
    )
    body = f"""
<div class="scroll">
  {back_line('Ship state')}
  <div style="position:absolute;top:calc(var(--safe-top) + 52px);left:16px;right:16px">
    <p class="small" style="margin:4px 0 6px">Design values the model is built in. Not live telemetry.</p>
    <div class="seg" style="margin:8px 0 4px"><span class="on">Values</span><span>Advisories</span><span>Release</span></div>
    {items}
    <div class="disclose" style="border-top:0">Sources for every value</div>
  </div>
</div>"""
    return phone(body, "science")


def landscape_explore():
    sheet = f"""
<div style="position:absolute;z-index:45;top:12px;right:12px;bottom:12px;width:330px;background:var(--surface-1);border:1px solid var(--line-strong);border-radius:16px;padding:8px 16px 16px;overflow:hidden">
  <div class="row between"><p class="eyebrow" style="color:#E7C876">Shielding</p><button class="iconbtn" style="margin-right:-10px" aria-label="Close">{icon('close')}</button></div>
  <h2 class="title" style="margin:0">Bow Shield</h2>
  <p class="small" style="color:var(--ink)">A 90 m plate that meets dust and gas first.</p>
  <div class="kv"><span class="k">Stops grains up to</span><span class="v">3.42 g</span><span class="m">{ev('model')}</span></div>
  <div class="row" style="margin-top:10px"><a class="btn secondary" style="flex:1;height:44px;font-size:15px">Run the dust test</a></div>
</div>"""
    body = f"""
<div class="scroll" style="left:76px;background:#07090D">
  <div style="position:absolute;left:-170px;top:-30px;width:600px;height:338px;background:url({thumb('ship-3d')}) center/cover;transform:rotate(8deg)"></div>
  <div style="position:absolute;left:338px;top:178px;width:112px;height:176px;border-radius:50%;box-shadow:0 0 0 2px var(--cyan),0 0 0 6px #74D7E833"></div>
  <div style="position:absolute;left:12px;top:12px" class="row"><span class="cls">MODEL</span></div>
  <div style="position:absolute;left:12px;bottom:22px;width:300px" class="seg"><span class="on">Ship</span><span>Systems</span><span>Cutaway</span></div>
  {sheet}
</div>"""
    return phone(body, "explore", extra_class="land")


def landscape_science():
    body = f"""
<div class="scroll" style="left:76px">
  <div style="position:absolute;left:0;top:0;bottom:0;width:440px;background:#020305 url({thumb('sim-dust')}) 30% center/cover;border-right:1px solid var(--line)">
    <span class="cls" style="position:absolute;left:12px;top:12px;color:var(--cyan);border-color:#3E7C88">SIM · running</span></div>
  <div style="position:absolute;left:440px;right:0;top:0;bottom:0;padding:6px 16px 0;overflow:hidden">
    <div class="row"><button class="iconbtn" style="margin-left:-12px" aria-label="Back">{icon('arrow', flip=True)}</button><span class="backtitle grow">Dust at speed</span>{help_button()}</div>
    <div class="row between"><span class="label">Impact speed</span><span class="data">4,797 km/s</span></div>
    <div style="height:40px;display:flex;align-items:center"><div style="flex:1;height:4px;border-radius:2px;background:linear-gradient(90deg,var(--amber) 82%,var(--line-strong) 82%);position:relative">
      <span style="position:absolute;left:82%;top:-12px;width:28px;height:28px;margin-left:-14px;border-radius:50%;background:var(--ink-strong)"></span></div></div>
    <div class="row" style="gap:8px"><a class="btn primary" style="flex:1;height:44px">Start</a><a class="btn secondary" style="flex:1;height:44px">Reset</a></div>
    <div class="row wrap" style="gap:6px;margin-top:12px">{ev('phys')}{ev('model')}{ev('open')}</div>
    <div class="disclose" style="margin-top:10px">The numbers behind it</div>
  </div>
</div>"""
    return phone(body, "science", extra_class="land")


def reach_overlay():
    return ('<div class="reach hard"><span>Stretch: status and help only</span></div>'
            '<div class="reach ok"><span>Reachable: secondary actions</span></div>'
            '<div class="reach easy"><span>One-thumb zone: primary action and navigation</span></div>')


def states_card():
    return f"""
<div class="phone" style="height:auto;padding:24px 20px;display:flex;flex-direction:column;gap:14px">
  <div class="label">Buttons</div>
  <div class="row" style="gap:10px"><a class="btn primary" style="flex:1">Default</a><a class="btn primary" style="flex:1;background:#C9852A">Pressed</a></div>
  <div class="row" style="gap:10px"><a class="btn primary focusring" style="flex:1">Focus</a><a class="btn primary" style="flex:1;background:#3A3326;color:#8E8673">Off</a></div>
  <div class="row" style="gap:10px"><a class="btn secondary" style="flex:1">Secondary</a><a class="btn secondary" style="flex:1;color:var(--muted)">Loading…</a></div>
  <div class="label">Evidence marks (glyph + word, never colour alone)</div>
  <div class="row wrap" style="gap:8px">{''.join(ev(k) for k in EVIDENCE)}</div>
  <div class="label">Data class marks (unchanged)</div>
  <div class="row wrap" style="gap:8px"><span class="cls">SPEC</span><span class="cls">NOM</span><span class="cls">SIM</span><span class="cls">SCENARIO</span><span class="cls">EXAMPLE</span><span class="cls">MODEL</span></div>
  <div class="label">Navigation</div>
  <div style="position:relative;height:64px;border:1px solid var(--line);border-radius:12px;overflow:hidden">
    <nav class="nav" style="position:absolute;height:64px;padding:0">{''.join(f'<a class="navi{" on" if i == 1 else ""}">{icon(ic)}<span>{l}</span></a>' for i, (_, l, ic) in enumerate(DESTINATIONS))}</nav></div>
  <div class="label">Sheet</div>
  <div class="row" style="gap:8px"><span class="cls">CLOSED</span>→<span class="cls">PEEK 120</span>→<span class="cls">HALF 372</span>→<span class="cls">FULL −64</span></div>
  <div class="label">Unknown values</div>
  <div class="kv" style="padding:6px 0"><span class="k">Electrical load</span><span class="v" style="color:var(--warn)">OPEN</span></div>
</div>"""


def type_card():
    rows = (
        ("display", "Display 34/38 · 600", "G.U. WAYFARER 001"),
        ("title", "Title 24/30 · 600", "Half Earth gravity"),
        ("lead", "Body 17/25 · 400", "Two rings turn at 4.0 rpm."),
        ("label", "Label 13/16 · 600 caps", "Impact speed"),
        ("data", "Data 15/20 · mono 500", "4,797 km/s"),
        ("small", "Note 14/20 · 400", "Not live telemetry."),
    )
    lines = "".join(f'<div style="padding:10px 0;border-bottom:1px solid var(--line)"><div class="small" style="font-size:12px">{n}</div><div class="{c}" style="margin:2px 0 0">{t}</div></div>' for c, n, t in rows)
    space = "".join(f'<div class="row" style="gap:12px"><span style="width:{v}px;height:16px;background:var(--cyan-dim);border:1px solid var(--cyan)"></span><span class="small">{n} · {v} px</span></div>' for n, v in (("s1", 4), ("s2", 8), ("s3", 12), ("s4", 16), ("s5", 24), ("s6", 32), ("s7", 48)))
    colours = "".join(f'<div class="row" style="gap:10px"><span style="width:28px;height:28px;border-radius:6px;background:var(--{t});border:1px solid #fff3"></span><span class="small" style="color:var(--ink)">--{t}</span><span class="small">{u}</span></div>'
                      for t, u in (("space", "page"), ("surface-1", "sheet, panel"), ("ink", "text 16.0:1"), ("muted", "secondary 7.9:1"), ("amber", "action fill, label 9.5:1"), ("amber-ink", "links 12.1:1"), ("cyan", "science 11.4:1"), ("violet", "fiction 9.0:1"), ("warn", "open 10.3:1"), ("control-edge", "control edge 3.6:1")))
    return f"""
<div class="phone" style="height:auto;padding:24px 20px;display:flex;flex-direction:column;gap:14px">
  <div class="label">Type: system font, no web font download</div>{lines}
  <div class="label" style="margin-top:6px">Spacing: 4 px grid · page gutter 16 · targets ≥ 48 (44 minimum)</div>{space}
  <div class="label" style="margin-top:6px">Colour roles (PROTOTYPE tokens)</div>{colours}
</div>"""


GESTURES = """
<div class="notecard"><h2>Gestures and their alternatives</h2>
<table><tr><th>Gesture</th><th>Does</th><th>Same without it</th></tr>
<tr><td>One-finger drag</td><td>Turn the ship</td><td>Arrow keys; Reset view button</td></tr>
<tr><td>Pinch</td><td>Zoom</td><td>+/− keys; double-tap a part frames it</td></tr>
<tr><td>Two-finger drag</td><td>Move the view</td><td>Shift + arrows</td></tr>
<tr><td>Tap a part</td><td>Open its sheet at peek</td><td>Parts list button (screen reader, keyboard)</td></tr>
<tr><td>Drag sheet handle</td><td>Peek → half → full</td><td>Tap or Enter on the handle cycles; Close button; Esc</td></tr>
<tr><td>Swipe down on sheet</td><td>Back one sheet state</td><td>Close button; browser Back closes an open sheet</td></tr>
<tr><td>Edge swipe / Back</td><td>Previous page</td><td>The back arrow; every view state is a URL</td></tr>
</table>
<p style="margin:10px 0 0">Reduced motion: no auto-turn, no camera fly-to (cut instead), sheets snap without easing. Nothing depends on a long press, hover or a multi-finger gesture alone.</p></div>"""

RULES = """
<div class="notecard"><h2>Thumb reach</h2><ul>
<li>The primary action and the three destinations sit in the bottom 42 % of a 390 × 844 phone.</li>
<li>The top line holds only the mark, the page title and Help: nothing anyone needs every visit.</li>
<li>On Explore the canvas owns the middle; the two tools sit at the right edge, reachable by the right thumb, and mirror for left-handed use is NOT proposed (see open choices).</li>
<li>Landscape moves the destinations to a left rail and the sheet to the right: both thumbs, nothing under the notch or home bar.</li></ul></div>"""


def board(title, sub, frames_html):
    return f'<section class="board" data-board="{title}"><h1>{title}</h1><p class="sub">{sub}</p><div class="frames">{frames_html}</div></section>'


def page():
    boards = [
        board("1 · Discover: opening and scroll", "The ship is the first thing a visitor meets. One amber action, the fiction stated in the first line, evidence one tap away. Scrolling tells three short chapters, then hands over to Science and to IGNITION.",
              frame(discover_opening(), "Opening", "Real model picture, full bleed to the top; text space reserved below the ship. No hero card, no tour.")
              + frame(discover_drive(), "Scroll: the drive", "One picture, one sentence, evidence marks, one science link per chapter.")
              + frame(discover_habitat(), "Scroll: the habitat", "Facts come from wos.json; the action leads into Explore's walk.")
              + frame(discover_end(), "Scroll: hand-over", "Science and IGNITION as the two ways onward; the fiction card is violet.")),
        board("2 · Explore: at rest and with a component sheet", "The canvas is the page. Two tools at the edge, one segmented view switch and the two experiences above the bar; selecting a part opens a sheet instead of a panel stack.",
              frame(explore_canvas(), "At rest", "Hint until the first touch. Walk inside and Go outside keep their on-demand engine loads.")
              + frame(explore_canvas(component_sheet(), selected=True, ship_top=300, ring_xy=(92, 126)), "Bow Shield selected", "Sheet at half height: name, one sentence, two values with their evidence marks, one action into Science.")
              + frame(explore_canvas(overlay=reach_overlay()), "Thumb reach", "Primary and navigation in the green zone; status and help only at the top.")
              + RULES),
        board("3 · Science: question to evidence", "Simulations, Engineering and Status become one destination organised by questions. Each answer separates established physics, modeled results, design targets, unresolved constraints and fiction, with sources behind disclosures.",
              frame(science_home(), "Questions", "Picture, question, evidence marks. All simulations, Ship state and Records stay one tap away.")
              + frame(science_question(), "A question", "The answer in one line, then what we know and how sure we are.")
              + frame(science_evidence(), "The evidence", "Running simulation, sticky stage, controls below, detail in three disclosures.")
              + frame(science_state(), "Ship state", "The crushed table becomes rows: name, value, class and status, readable at 390 px.")),
        board("4 · Compact landscape", "844 × 390: the destinations become a left rail, sheets dock right, simulations split stage and controls. Same controls as portrait.",
              frame(landscape_explore(), "Explore, part selected", "Canvas keeps 60 % of the width; the sheet scrolls on its own.", wide=True)
              + frame(landscape_science(), "Science, simulation", "Stage left, controls right; no control hidden.", wide=True)),
        board("5 · Type, spacing, colour and states", "Proposed tokens for the shared shell (#159). Values are PROTOTYPE until the shell lands; contrast figures are WCAG ratios against --surface-1 (the darker --space is higher).",
              frame(type_card(), "Type, spacing, colour", "")
              + frame(states_card(), "Visual states", "")
              + GESTURES),
    ]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Wayfarer mobile visitor journey: design study (#158)</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="study.css"></head>
<body>{''.join(boards)}</body></html>
"""


if __name__ == "__main__":
    (HERE / "study.html").write_text(page(), encoding="utf-8")
    print(HERE / "study.html")
