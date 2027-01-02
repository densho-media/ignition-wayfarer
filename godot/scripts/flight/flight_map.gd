class_name WfFlightMap
extends Control
## WF-9 (#93): the helm's top-down map of the inner solar system (ecliptic plane, heliocentric): the Earth and Mars orbits, both
## planets now, the arrival point at the arrival time, the ship and the track it has flown. Presentation of the flight state only.

const AU := 149597870700.0
var model: WfFlightModel = null
var small := false
var span_au := 1.75                     # half-width shown
var orbits := {}                        # name -> PackedVector2Array (AU)
var trail := PackedVector2Array()
var _last_trail_t := -1e18

func setup(m: WfFlightModel) -> void:
	model = m
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in m.bodies.size():
		var b: Dictionary = m.bodies[i]
		if str(b["name"]) == "JUPITER":
			continue
		var per := TAU / float(b["n"])
		var pts := PackedVector2Array()
		for k in 129:
			var p := m.body_state(i, per * k / 128.0)
			pts.append(Vector2(p[0] / AU, p[1] / AU))
		orbits[b["name"]] = pts
	m._bcache.clear()

func _process(_dt: float) -> void:
	if model == null:
		return
	var smp := model.sample()
	if float(smp["t"]) < _last_trail_t:
		trail.clear()
	if float(smp["t"]) - _last_trail_t >= 3600.0:
		_last_trail_t = float(smp["t"])
		trail.append(Vector2(float(smp["r"][0]) / AU, float(smp["r"][1]) / AU))
		if trail.size() > 800:
			trail = trail.slice(-800)
	queue_redraw()

func _to(p: Vector2) -> Vector2:
	var k := minf(size.x, size.y) * 0.5 / span_au
	return size * 0.5 + Vector2(p.x, -p.y) * k

func _draw() -> void:
	if model == null:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.03, 0.05, 0.72))
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.45, 0.6, 0.75, 0.5), false, 1.0)
	var col := {"EARTH": Color(0.32, 0.5, 0.85, 0.55), "MARS": Color(0.78, 0.42, 0.26, 0.55)}
	for n in orbits:
		var pts := PackedVector2Array()
		for p in orbits[n]:
			pts.append(_to(p))
		draw_polyline(pts, col[n], 1.0, true)
	draw_circle(_to(Vector2.ZERO), 4.0, Color(1.0, 0.93, 0.7))
	var smp := model.sample()
	var t := float(smp["t"])
	for i in model.bodies.size():
		var n := str(model.bodies[i]["name"])
		if not orbits.has(n):
			continue
		var p := model.body_state(i, t)
		var c: Color = col[n]
		c.a = 1.0
		draw_circle(_to(Vector2(p[0] / AU, p[1] / AU)), 3.5, c)
	var tg: Array = model.plan["target"]["r"]
	var tp := _to(Vector2(float(tg[0]) / AU, float(tg[1]) / AU))
	draw_arc(tp, 6.0, 0, TAU, 16, Color(0.95, 0.8, 0.3, 0.9), 1.0)
	if trail.size() > 1:
		var pts := PackedVector2Array()
		for p in trail:
			pts.append(_to(p))
		draw_polyline(pts, Color(0.55, 0.95, 0.8, 0.9), 1.5, true)
	var sp := _to(Vector2(float(smp["r"][0]) / AU, float(smp["r"][1]) / AU))
	draw_circle(sp, 3.0, Color(0.6, 1.0, 0.85))
	var f := get_theme_default_font()
	draw_string(f, Vector2(6, 17), "Yellow ring: arrival at Mars", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.75, 0.85, 0.95, 0.85))
