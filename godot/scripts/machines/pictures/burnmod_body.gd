class_name WfBurnmodBody
## A standing body and the seven Burnmods as layers on it, from the front. Its measures are those of the clinic's figure
## (src/wayfarer/detail/pack_ra_clinic.py), in metres: x from the middle line, h above the feet.

const TALL_M := 1.78
const WIDE_M := 0.74
const WIDE_FOR_ITS_HEIGHT := WIDE_M / TALL_M
const MODS := ["breath", "heart", "vessels", "web", "bone", "blood", "nerve"]
const FROM_THE_INSIDE := ["bone", "blood", "nerve", "breath", "vessels", "heart", "web"]
const INKS := {"breath": Color("8fd3f4"), "heart": Color("ff5a4d"), "vessels": Color("f08a5c"), "web": Color("e6d08a"), "bone": Color("f2efdc"), "blood": Color("c2456b"), "nerve": Color("b79bff")}
const SPOTS := {"breath": Vector2(0.085, 1.32), "heart": Vector2(-0.03, 1.27), "vessels": Vector2(0.10, 0.62), "web": Vector2(0.0, 1.03), "bone": Vector2(-0.10, 0.36), "blood": Vector2(-0.13, 0.70), "nerve": Vector2(0.0, 1.66)}
const SKIN := Color("24404f")
const ARM := [Vector2(0.175, 1.40), Vector2(0.235, 1.13), Vector2(0.282, 0.86)]
const LEG := [Vector2(0.085, 0.90), Vector2(0.095, 0.50), Vector2(0.105, 0.06)]
const LUNG := [Vector2(0.022, 1.40), Vector2(0.060, 1.425), Vector2(0.105, 1.36), Vector2(0.130, 1.22), Vector2(0.115, 1.165), Vector2(0.040, 1.19), Vector2(0.026, 1.28)]
const HEART := [Vector2(-0.010, 1.31), Vector2(-0.036, 1.33), Vector2(-0.066, 1.31), Vector2(-0.078, 1.275), Vector2(-0.062, 1.23), Vector2(-0.024, 1.185), Vector2(0.010, 1.235), Vector2(0.014, 1.285)]
const BEATS_S := 1.1

## Where a mod sits, 0 to 1 in the body's frame.
static func spot(mod: String) -> Vector2:
	return Vector2(0.5 + SPOTS[mod].x / WIDE_M, 1.0 - SPOTS[mod].y / TALL_M)

static func draw(on: CanvasItem, within: Rect2, wears: Array, now_s: float, hurts := "") -> void:
	var scale := within.size.y / TALL_M
	var at := func(place: Vector2) -> Vector2: return Vector2(within.get_center().x + place.x * scale, within.end.y - place.y * scale)
	_draw_the_skin(on, at, scale)
	for mod in FROM_THE_INSIDE:
		if mod in wears:
			_draw_a_layer(on, mod, at, scale, now_s)
	if hurts != "":
		_draw_the_harm(on, hurts, at, scale, now_s)

## Corners cut twice, so that an organ has none.
static func rounded(places: Array) -> Array:
	for cut in 2:
		var softer := []
		for i in places.size():
			var next: Vector2 = places[(i + 1) % places.size()]
			softer.append_array([(places[i] as Vector2).lerp(next, 0.25), (places[i] as Vector2).lerp(next, 0.75)])
		places = softer
	return places

static func _line(on: CanvasItem, at: Callable, places: Array, ink: Color, wide: float) -> void:
	on.draw_polyline(PackedVector2Array(places.map(func(place): return at.call(place))), ink, maxf(wide, 1.2), true)

static func _both(places: Array, side: float) -> Array:
	return places.map(func(place): return Vector2(place.x * side, place.y))

static func _draw_the_skin(on: CanvasItem, at: Callable, scale: float) -> void:
	for side in [-1.0, 1.0]:
		for limb in [[ARM, 0.085], [LEG, 0.135]]:
			_line(on, at, _both(limb[0], side), SKIN, limb[1] * scale)
			for joint in limb[0]:
				on.draw_circle(at.call(Vector2(joint.x * side, joint.y)), limb[1] * 0.5 * scale, SKIN, true, -1.0, true)
	var trunk := [Vector2(0.06, 1.50), Vector2(0.17, 1.44), Vector2(0.185, 1.36), Vector2(0.15, 1.08), Vector2(0.165, 0.88), Vector2(0.10, 0.82)]
	var mirrored := _both(trunk, -1.0)
	mirrored.reverse()
	on.draw_colored_polygon(PackedVector2Array((trunk + mirrored).map(func(place): return at.call(place))), SKIN)
	_line(on, at, [Vector2(0, 1.44), Vector2(0, 1.60)], SKIN, 0.10 * scale)
	on.draw_colored_polygon(WfMenuLook.ellipse(at.call(Vector2(0, 1.645)), Vector2(0.092, 0.122) * scale, 40).slice(1), SKIN)

static func _draw_a_layer(on: CanvasItem, mod: String, at: Callable, scale: float, now_s: float) -> void:
	var ink: Color = INKS[mod]
	match mod:
		"bone":
			_line(on, at, [Vector2(0, 0.96), Vector2(0, 1.50)], ink, 0.024 * scale)
			for k in 4:
				for side in [-1.0, 1.0]:
					var wide := 0.135 - 0.010 * k
					_line(on, at, [Vector2(0, 1.23 + 0.055 * k), Vector2(side * wide * 0.8, 1.215 + 0.055 * k), Vector2(side * wide, 1.17 + 0.055 * k)], ink, 0.010 * scale)
			for side in [-1.0, 1.0]:
				_line(on, at, _both([Vector2(0.0, 0.96), Vector2(0.12, 0.99), Vector2(0.085, 0.90)], side), ink, 0.020 * scale)
				_line(on, at, _both(ARM, side), ink, 0.020 * scale)
				_line(on, at, _both(LEG, side), ink, 0.028 * scale)
		"blood":
			for side in [-1.0, 1.0]:
				for muscle in [[Vector2(0.128, 0.86), Vector2(0.137, 0.54), 0.045], [Vector2(0.137, 0.44), Vector2(0.135, 0.18), 0.036], [Vector2(0.200, 1.36), Vector2(0.262, 1.16), 0.032]]:
					_line(on, at, _both([muscle[0], muscle[1]], side), Color(ink, 0.9), muscle[2] * scale)
		"nerve":
			on.draw_colored_polygon(WfMenuLook.ellipse(at.call(Vector2(0, 1.675)), Vector2(0.060, 0.055) * scale, 32).slice(1), ink)
			on.draw_arc(at.call(Vector2(0, 1.65)), 0.108 * scale, PI * 0.80, PI * 2.20, 32, ink, maxf(0.012 * scale, 1.4), true)
			_line(on, at, [Vector2(0, 1.62), Vector2(0, 1.00)], ink, 0.007 * scale)
		"breath":
			var full := 1.0 + 0.04 * sin(now_s * 1.6)
			for side in [-1.0, 1.0]:
				on.draw_colored_polygon(PackedVector2Array(rounded(LUNG).map(func(place): return at.call(Vector2(place.x * side * full, place.y)))), Color(ink, 0.85))
			_line(on, at, [Vector2(0, 1.52), Vector2(0, 1.40)], ink, 0.018 * scale)
		"vessels":
			for side in [-1.0, 1.0]:
				for way in [[Vector2(0, 1.32), Vector2(0.030, 1.46), Vector2(0.040, 1.58)], [Vector2(0, 1.36), Vector2(0.15, 1.39), Vector2(0.218, 1.13), Vector2(0.268, 0.88)], [Vector2(0, 1.32), Vector2(0, 0.97), Vector2(0.065, 0.88), Vector2(0.075, 0.50), Vector2(0.085, 0.10)]]:
					WfMenuLook.flow(on, PackedVector2Array(_both(way, side).map(func(place): return at.call(place))), ink, true, now_s)
		"heart":
			var beat := 1.0 + 0.10 * maxf(sin(now_s * TAU / BEATS_S), 0.0)
			on.draw_colored_polygon(PackedVector2Array(rounded(HEART).map(func(place): return at.call(SPOTS["heart"] + (place - SPOTS["heart"]) * beat))), ink)
		"web":
			for k in 5:
				var h := 0.90 + 0.065 * k
				var half := 0.125 + 0.008 * absf(k - 2)
				for side in [-1.0, 1.0]:
					_line(on, at, [Vector2(-half * side, h), Vector2(half * side, h + 0.13)], ink, 0.006 * scale)

## Red where a mod without its partner does harm.
static func _draw_the_harm(on: CanvasItem, hurts: String, at: Callable, scale: float, now_s: float) -> void:
	var glow := 0.65 + 0.35 * sin(now_s * 5.0)
	var places := {"vessels": [Vector2(0.0, 1.62), Vector2(0.0, 1.05), Vector2(-0.075, 0.5), Vector2(0.075, 0.5)], "bone": [Vector2(0, 1.02), Vector2(-0.09, 0.88), Vector2(0.09, 0.88)], "nerve": [Vector2(0, 1.66)]}
	for place in places[hurts]:
		on.draw_circle(at.call(place), 0.055 * scale, Color(WfMenuLook.WARNING, 0.35 * glow), true, -1.0, true)
		on.draw_arc(at.call(place), 0.075 * scale, 0.0, TAU, 28, Color(WfMenuLook.WARNING, glow), 2.4, true)
