class_name WfSuitSection
extends RefCounted
## What one layer of the suit keeps out or in, as a moving drawing, and the same with the layer gone (WfSuitPicture). The four layers that lie on
## the skin are drawn as a cut through the suit, space on the left and the body on the right; the backpack and the jets each have their own scene.

const HEAT := Color("ff8a5c")
const BAD_AIR := Color("c9a35b")
const SKIN := Color("8d6f5f")
const FEVER := Color("d4523c")
const WATER := Color("7db8f5")
const WALLS := {WfSuitLayers.SHELL: [0.40, 0.46], WfSuitLayers.BLADDER: [0.49, 0.515], WfSuitLayers.COOLING: [0.66, 0.71]}
const BODY_FROM := 0.74
const LOOP_S := 6.0
const STILL_AT_S := 3.4                 # the moment shown to a visitor who asked for less motion
const GRAINS := 4
const AIR_DOTS := 16
const HOLE_AT := 0.44
const LABEL_PX := 13

var layer := ""
var there := true
var area := Rect2()
var calm := false

func draw(on: CanvasItem) -> void:
	var seconds := STILL_AT_S if calm else Time.get_ticks_msec() * 0.001
	match layer:
		"":
			pass
		WfSuitLayers.JETS:
			_draw_the_way_back(on, seconds)
		WfSuitLayers.BACKPACK:
			_draw_the_breath(on, seconds)
		_:
			_draw_the_cut(on, seconds)

func _p(across: float, down: float) -> Vector2:
	return area.position + area.size * Vector2(across, down)

func _label(on: CanvasItem, said: String, across: float, down: float, ink: Color) -> void:
	var half := WfMenuLook.size_of(said, LABEL_PX).x * 0.5
	var middle := _p(across, down)
	middle.x = clampf(middle.x, area.position.x + half + 4.0, area.end.x - half - 4.0)
	WfMenuLook.write(on, said, middle, LABEL_PX, ink)

func _dashed_box(on: CanvasItem, box: Rect2, ink: Color) -> void:
	var corners := [box.position, Vector2(box.end.x, box.position.y), box.end, Vector2(box.position.x, box.end.y)]
	for i in 4:
		on.draw_dashed_line(corners[i], corners[(i + 1) % 4], ink, 1.6, 7.0)

func _arrow(on: CanvasItem, from: Vector2, to: Vector2, ink: Color, wide := 2.2) -> void:
	var ahead := (to - from).normalized()
	on.draw_line(from, to, ink, wide, true)
	for side in [-1.0, 1.0]:
		on.draw_line(to, to - ahead.rotated(side * 0.6) * 8.0, ink, wide, true)

## The same scattered number for the same thing, frame after frame.
static func _scatter(i: int, salt: float) -> float:
	return fposmod(sin(i * 12.9898 + salt * 78.233) * 43758.5453, 1.0)

# the cut through the suit -------------------------------------------------------------------------------------------------------------------------

func _missing(id: String) -> bool:
	return id == layer and not there

func _draw_the_cut(on: CanvasItem, seconds: float) -> void:
	_draw_the_body(on, seconds)
	for id in WALLS:
		_draw_a_wall(on, id)
	match layer:
		WfSuitLayers.SHELL:
			_draw_the_air(on, seconds, not there)
			_draw_the_sunlight(on)
			_draw_the_grains(on, seconds)
		WfSuitLayers.BLADDER:
			if there:
				_draw_the_air(on, seconds, false)
				for down in [0.3, 0.5, 0.7]:
					_arrow(on, _p(0.60, down), _p(0.65, down), WfMenuLook.AIR)
			else:
				_draw_the_air_escaping(on, seconds)
				_draw_the_vapour(on, seconds)
			_label(on, "air", 0.585 if there else 0.2, 0.12, WfMenuLook.AIR)
		WfSuitLayers.COOLING:
			_draw_the_heat(on, seconds)
		WfSuitLayers.BODY:
			_draw_what_a_body_gives(on, seconds)
	_label(on, "space", 0.09, 0.93, WfMenuLook.QUIET)
	_label(on, "you", 0.88, 0.93, WfMenuLook.INK)

func _draw_a_wall(on: CanvasItem, id: String) -> void:
	var box := Rect2(_p(WALLS[id][0], 0.0), area.size * Vector2(WALLS[id][1] - WALLS[id][0], 1.0))
	if _missing(id):
		_dashed_box(on, box, WfMenuLook.WARNING)
		return
	var ink: Color = {WfSuitLayers.SHELL: WfMenuLook.INK, WfSuitLayers.BLADDER: Color("c98a52"), WfSuitLayers.COOLING: WATER}[id]
	on.draw_rect(box, Color(ink, 0.95 if id == layer else 0.28))
	if id == WfSuitLayers.BLADDER and layer == WfSuitLayers.SHELL and not there:
		on.draw_rect(Rect2(box.position + Vector2(-1.0, area.size.y * (HOLE_AT - 0.035)), Vector2(box.size.x + 2.0, area.size.y * 0.07)), WfMenuLook.SPACE)

func _draw_the_body(on: CanvasItem, seconds: float) -> void:
	var box := Rect2(_p(BODY_FROM, 0.0), area.size * Vector2(1.0 - BODY_FROM, 1.0))
	if _missing(WfSuitLayers.BODY):
		_dashed_box(on, box, WfMenuLook.QUIET)
		return
	var fever := fposmod(seconds, LOOP_S) / LOOP_S if _missing(WfSuitLayers.COOLING) else 0.0
	on.draw_rect(box, SKIN.lerp(FEVER, fever) if layer != WfSuitLayers.BODY else SKIN.lightened(0.12))

func _draw_the_sunlight(on: CanvasItem) -> void:
	for down in [0.14, 0.24]:
		var end: float = WALLS[WfSuitLayers.SHELL][0] if there else WALLS[WfSuitLayers.BLADDER][0]
		_arrow(on, _p(0.03, down), _p(end - 0.01, down), WfMenuLook.SUN)
		if there:
			_arrow(on, _p(end - 0.01, down + 0.015), _p(end - 0.17, down + 0.07), Color(WfMenuLook.SUN, 0.55), 1.6)
	_label(on, "sunlight", 0.13, 0.07, WfMenuLook.SUN)

func _draw_the_grains(on: CanvasItem, seconds: float) -> void:
	for i in GRAINS:
		var gone := fposmod(seconds * 0.7 + i / float(GRAINS), 1.0)
		var down := HOLE_AT if i == 0 else 0.44 + 0.13 * i
		var stops: float = WALLS[WfSuitLayers.SHELL][0] if there else (WALLS[WfSuitLayers.COOLING][0] if i == 0 else WALLS[WfSuitLayers.BLADDER][0])
		var flying := minf(gone / 0.6, 1.0)
		var tip := _p(lerpf(0.0, stops, flying), down)
		if flying < 1.0:
			on.draw_line(Vector2(maxf(tip.x - area.size.x * 0.07, area.position.x), tip.y), tip, Color(WfMenuLook.CHOSEN, 0.5), 2.0, true)
			on.draw_circle(tip, 3.0, WfMenuLook.CHOSEN, true, -1.0, true)
		else:
			var spread := (gone - 0.6) / 0.4
			for spark in 5:
				on.draw_circle(tip + Vector2.LEFT.rotated((spark - 2) * 0.5) * spread * 20.0, 1.8, Color(WfMenuLook.CHOSEN, 1.0 - spread), true, -1.0, true)
	_label(on, "dust", 0.07, 0.38, WfMenuLook.CHOSEN)

func _draw_the_air(on: CanvasItem, seconds: float, leaks: bool) -> void:
	var from: float = WALLS[WfSuitLayers.BLADDER][1] + 0.015
	var to: float = WALLS[WfSuitLayers.COOLING][0] - 0.015
	for i in AIR_DOTS:
		if leaks and i % 2 == 0:
			var out := fposmod(seconds * 0.45 + _scatter(i, 3.0), 1.0)
			on.draw_circle(_p(lerpf(to, 0.08, out), HOLE_AT + (_scatter(i, 5.0) - 0.5) * 0.3 * absf(out - 0.3)), 2.6, Color(WfMenuLook.AIR, 1.0 - out * 0.7), true, -1.0, true)
			continue
		var across := pingpong(seconds * (0.5 + _scatter(i, 1.0) * 0.5) + i, 1.0)
		var down := pingpong(seconds * (0.1 + _scatter(i, 2.0) * 0.15) + _scatter(i, 4.0) * 2.0, 1.0)
		on.draw_circle(_p(lerpf(from, to, across), lerpf(0.04, 0.96, down)), 2.6, WfMenuLook.AIR, true, -1.0, true)

func _draw_the_air_escaping(on: CanvasItem, seconds: float) -> void:
	for i in AIR_DOTS:
		var out := fposmod(seconds / LOOP_S * 2.0 + _scatter(i, 3.0) * 0.4, 1.0)
		on.draw_circle(_p(lerpf(0.64, -0.0, out), lerpf(0.5, _scatter(i, 4.0), 0.4 + 0.6 * out)), 2.6, Color(WfMenuLook.AIR, 1.0 - out), true, -1.0, true)

func _draw_the_vapour(on: CanvasItem, seconds: float) -> void:
	for i in 9:
		var grown := fposmod(seconds / LOOP_S * 1.5 + _scatter(i, 6.0), 1.0)
		on.draw_arc(_p(BODY_FROM + 0.03 + _scatter(i, 7.0) * 0.16, 0.06 + _scatter(i, 8.0) * 0.76), 2.0 + grown * 6.0, 0.0, TAU, 18, Color(WfMenuLook.INK, 1.0 - grown), 1.6, true)

func _draw_the_heat(on: CanvasItem, seconds: float) -> void:
	var tube: float = (WALLS[WfSuitLayers.COOLING][0] + WALLS[WfSuitLayers.COOLING][1]) * 0.5
	for down in [0.2, 0.4, 0.6, 0.8]:
		var pushed := fposmod(seconds * 0.6 + down, 1.0)
		if there:
			_arrow(on, _p(0.86, down), _p(lerpf(0.84, 0.73, pushed), down), HEAT)
		else:
			var turned := minf(pushed, 0.5) * 0.36
			on.draw_arc(_p(0.80, down), area.size.x * (0.02 + turned * 0.2), -PI * 0.5, PI * 0.9, 20, HEAT, 2.2, true)
	if there:
		WfMenuLook.flow(on, PackedVector2Array([_p(tube, 0.98), _p(tube, 0.02)]), WfMenuLook.SPACE, true, seconds)
		_arrow(on, _p(tube, 0.10), _p(0.52, 0.10), WATER)
		_label(on, "to the backpack", 0.18, 0.10, WATER)
	_label(on, "heat", 0.93, 0.10, WfMenuLook.INK)

func _draw_what_a_body_gives(on: CanvasItem, seconds: float) -> void:
	if not there:
		return
	for row in [[0.22, "heat", HEAT], [0.48, "breath", BAD_AIR], [0.74, "water", WATER]]:
		WfMenuLook.flow(on, PackedVector2Array([_p(0.82, row[0]), _p(0.30, row[0])]), row[2], true, seconds)
		_label(on, row[1], 0.19, row[0], row[2])

# the backpack -------------------------------------------------------------------------------------------------------------------------------------

func _draw_the_breath(on: CanvasItem, seconds: float) -> void:
	var pack := Rect2(_p(0.30, 0.34), area.size * Vector2(0.20, 0.46))
	var head := _p(0.78, 0.34)
	var round_px := minf(area.size.x * 0.17, area.size.y * 0.26)
	var stale := 0.0 if there else fposmod(seconds, LOOP_S) / LOOP_S
	on.draw_circle(head, round_px, Color(BAD_AIR, 0.10 + 0.45 * stale) if not there else Color(WfMenuLook.AIR, 0.14), true, -1.0, true)
	on.draw_arc(head, round_px, 0.0, TAU, 48, WfMenuLook.INK, 2.0, true)
	on.draw_circle(head + Vector2(0, round_px * 0.08), round_px * 0.52, SKIN, true, -1.0, true)
	on.draw_line(head + Vector2(-round_px * 0.6, round_px * 1.25), head + Vector2(-round_px * 0.8, round_px * 2.2), WfMenuLook.EDGE, 2.0, true)
	on.draw_line(head + Vector2(round_px * 0.6, round_px * 1.25), head + Vector2(round_px * 0.8, round_px * 2.2), WfMenuLook.EDGE, 2.0, true)
	if there:
		on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.CHOSEN, 10, 2), pack)
		WfMenuIcons.put(on, "backpack", pack.get_center(), minf(pack.size.x, pack.size.y) * 0.55, WfMenuLook.CHOSEN)
		var over := head.y - round_px * 0.45
		var under := head.y + round_px * 0.75
		WfMenuLook.flow(on, PackedVector2Array([Vector2(pack.get_center().x, pack.position.y), Vector2(pack.get_center().x, over), Vector2(head.x - round_px * 0.9, over)]), WfMenuLook.AIR, true, seconds)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(head.x - round_px * 0.66, under), Vector2(pack.end.x, under)]), BAD_AIR, true, seconds)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(pack.position.x, pack.get_center().y), _p(0.04, 0.57)]), HEAT, true, seconds)
		_label(on, "oxygen", 0.52, 0.10, WfMenuLook.AIR)
		_label(on, "breath", 0.58, 0.72, BAD_AIR)
		_label(on, "heat", 0.12, 0.45, HEAT)
		return
	_dashed_box(on, pack, WfMenuLook.WARNING)
	var breaths := int(stale * 26.0) + 1
	for i in breaths:
		var turned := TAU * _scatter(i, 1.0) + seconds * 0.3
		on.draw_circle(head + Vector2.from_angle(turned) * round_px * lerpf(0.62, 0.92, _scatter(i, 2.0)), 2.8, BAD_AIR, true, -1.0, true)
	_label(on, "carbon dioxide", 0.46, 0.08, BAD_AIR)

# the jets -----------------------------------------------------------------------------------------------------------------------------------------

const LETS_GO_AT := 0.86
const FARTHEST_AT := 0.34
const DRIFTS_TO := 0.18

func _draw_the_way_back(on: CanvasItem, seconds: float) -> void:
	var hull := Rect2(_p(0.92, 0.0), area.size * Vector2(0.08, 1.0))
	on.draw_rect(hull, WfMenuLook.LIFTED)
	on.draw_line(hull.position, Vector2(hull.position.x, hull.end.y), WfMenuLook.EDGE, 2.0, true)
	_label(on, "ship", 0.86, 0.93, WfMenuLook.QUIET)
	var gone := fposmod(seconds, LOOP_S) / LOOP_S
	var across: float
	var puffs := false
	if there:
		across = lerpf(LETS_GO_AT, FARTHEST_AT, sin(gone * PI))
		puffs = gone > 0.25 and gone < 0.75
	else:
		across = lerpf(LETS_GO_AT, DRIFTS_TO, gone)
	var at := _p(across, 0.5)
	on.draw_dashed_line(_p(LETS_GO_AT, 0.5), at, Color(WfMenuLook.EDGE, 0.8), 1.4, 6.0)
	if puffs:
		for i in 7:
			var blown := fposmod(seconds * 1.6 + i / 7.0, 1.0)
			on.draw_circle(at + Vector2(-20.0 - blown * 46.0, (_scatter(i, 1.0) - 0.5) * 26.0 * blown), 2.0 + blown * 3.0, Color(WfMenuLook.INK, 0.8 * (1.0 - blown)), true, -1.0, true)
		_label(on, "gas", across - 0.14, 0.32, WfMenuLook.INK)
	_draw_an_astronaut(on, at)
	var speed_px := area.size.x * 0.10
	if not there or gone < 0.4:
		_arrow(on, at + Vector2(-6.0, 38.0), at + Vector2(-6.0 - speed_px, 38.0), WfMenuLook.WARNING)
	elif gone > 0.6:
		_arrow(on, at + Vector2(6.0, 38.0), at + Vector2(6.0 + speed_px * 0.6, 38.0), WfMenuLook.HERE)

func _draw_an_astronaut(on: CanvasItem, at: Vector2) -> void:
	on.draw_circle(at, 21.0, WfMenuLook.SPACE, true, -1.0, true)
	WfMenuIcons.put(on, "float", at, 42.0, WfMenuLook.INK)
