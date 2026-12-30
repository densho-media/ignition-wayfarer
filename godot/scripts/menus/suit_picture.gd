class_name WfSuitPicture
extends WfMenuPicture
## A suit from the side with its back module on the hinge, and a line from each check to the part it is about. What has passed is green, what
## is being tested moves, and nothing here stands for a measured value.

const BACK := "back"
const OXYGEN := "oxygen"
const LEAK := "leak"
const SPOTS := {BACK: Vector2(-0.14, 1.27), OXYGEN: Vector2(-0.26, 1.36), LEAK: Vector2(0.13, 1.02)}
const TALL_M := 2.0
const BODY_WIDE_M := 1.3
const SHARE_OF_THE_WIDTH := 0.46
const SHARE_OF_THE_HEIGHT := 0.5
const PLACE_TALL_PX := 58.0
const MODULE := [Vector2(-0.14, 1.56), Vector2(-0.31, 1.52), Vector2(-0.31, 0.98), Vector2(-0.14, 0.95)]
const HINGE := Vector2(-0.14, 0.95)
const SHOWN_OPEN_RAD := 0.55
const OUTLINE := [Vector2(-0.13, 1.55), Vector2(-0.14, 0.95), Vector2(-0.13, 0.55), Vector2(-0.09, 0.12), Vector2(-0.09, 0.0), Vector2(0.2, 0.0),
	Vector2(0.2, 0.08), Vector2(0.09, 0.14), Vector2(0.11, 0.5), Vector2(0.15, 0.92), Vector2(0.21, 1.25), Vector2(0.17, 1.5), Vector2(0.1, 1.56)]
const ARM := [Vector2(0.02, 1.42), Vector2(0.03, 1.16), Vector2(0.17, 0.96)]

var back_open := 1.0
var passed := []
var testing := ""
var _places := []
var _origin := Vector2.ZERO
var _px_per_m := 100.0

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_places = places
	var drawn := Rect2(within.position, Vector2(within.size.x, within.size.y * SHARE_OF_THE_HEIGHT) if upright else Vector2(within.size.x * SHARE_OF_THE_WIDTH, within.size.y))
	_px_per_m = minf(drawn.size.y / TALL_M, drawn.size.x / BODY_WIDE_M)
	_origin = drawn.get_center() + Vector2(0.0, 0.92 * _px_per_m)
	var column := Rect2(within.position + Vector2(0.0, drawn.size.y), within.size - Vector2(0.0, drawn.size.y)) if upright \
		else Rect2(within.position + Vector2(drawn.size.x, 0.0), within.size - Vector2(drawn.size.x, 0.0))
	var row := minf(column.size.y / maxi(places.size(), 1), PLACE_TALL_PX * 1.4)
	var top := column.position.y + (column.size.y - row * places.size()) * 0.5
	for i in places.size():
		var wide := minf(maxf(places[i].wide_needed(), 180.0), column.size.x)
		places[i].lay(Rect2(column.position.x, top + row * i, wide, minf(row, maxf(places[i].tall_for(wide), 46.0))))

func draw(on: CanvasItem) -> void:
	for place in _places:
		if SPOTS.has(place.spot):
			WfMenuLook.join(on, _at(SPOTS[place.spot]), place.disc_middle(), _ink(place.spot), not upright)
	var body := PackedVector2Array(OUTLINE.map(_at))
	on.draw_colored_polygon(body, WfMenuLook.RAISED)
	body.append(body[0])
	on.draw_polyline(body, _ink(LEAK), 2.4 if testing == LEAK else 1.8, true)
	on.draw_circle(_at(Vector2(0.03, 1.69)), 0.15 * _px_per_m, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(_at(Vector2(0.03, 1.69)), 0.15 * _px_per_m, 0.0, TAU, 40, _ink(LEAK), 1.8, true)
	on.draw_arc(_at(Vector2(0.03, 1.69)), 0.11 * _px_per_m, -0.9, 0.7, 20, WfMenuLook.AIR, 2.6, true)
	on.draw_polyline(PackedVector2Array(ARM.map(_at)), _ink(LEAK), 1.8, true)
	var module := PackedVector2Array(MODULE.map(func(at): return _at(HINGE + (at - HINGE).rotated(SHOWN_OPEN_RAD * back_open))))
	on.draw_colored_polygon(module, WfMenuLook.LIFTED)
	module.append(module[0])
	on.draw_polyline(module, _ink(BACK), 2.2, true)
	if back_open <= 0.0:
		_draw_the_oxygen(on)
	if testing == LEAK:
		var swell := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.006)
		on.draw_arc(_at(Vector2(0.02, 1.2)), (0.62 + 0.06 * swell) * _px_per_m, 0.0, TAU, 48, Color(WfMenuLook.AIR, 0.25 + 0.3 * swell), 2.0, true)

func _draw_the_oxygen(on: CanvasItem) -> void:
	var hose := PackedVector2Array([Vector2(-0.24, 1.12), Vector2(-0.24, 1.42), Vector2(-0.1, 1.5), Vector2(0.0, 1.62)].map(_at))
	WfMenuLook.flow(on, hose, WfMenuLook.AIR, testing == OXYGEN or OXYGEN in passed, Time.get_ticks_msec() * 0.001)

func _ink(part: String) -> Color:
	return WfMenuLook.HERE if part in passed else WfMenuLook.CHOSEN if part == testing else WfMenuLook.EDGE

func _at(metres: Vector2) -> Vector2:
	return _origin + Vector2(metres.x, -metres.y) * _px_per_m
