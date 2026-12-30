class_name WfWaterReasons
extends WfAirReasons
## Why each part of the water bay is there (WfReasonPicture): with it on one side, without it on the other. Schematic, no amounts.

const GRAINS := 12

static func _pipe(on: CanvasItem, within: Rect2, from: float, to: float, high: float, ink: Color, flows: bool, now_s: float) -> void:
	WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(from, high), within.position + within.size * Vector2(to, high)]), ink, flows, now_s)

static func _tank(on: CanvasItem, within: Rect2, across: float, filled: float, holds: Color, is_well := true) -> Rect2:
	var box := Rect2(within.position + within.size * Vector2(across - 0.09, 0.2), within.size * Vector2(0.18, 0.62))
	WfMachineLook.tank(on, box, filled, WfMenuLook.EDGE if is_well else WfMenuLook.WARNING, holds)
	return box

static func _membrane(on: CanvasItem, within: Rect2, across: float, slime: float) -> float:
	var x := within.position.x + within.size.x * across
	var top := within.position.y + within.size.y * 0.16
	var long := within.size.y * 0.7
	WfMenuLook.dashes(on, PackedVector2Array(range(29).map(func(i): return Vector2(x, top + long * i / 28.0))), WfMenuLook.INK, 3.0, 7.0)
	for i in roundi(18 * slime):
		var spot := WfMachineLook.scattered(i)
		on.draw_circle(Vector2(x - 3.0 - spot.x * within.size.x * 0.05, top + spot.y * long), 5.0, WfMachineLook.SLIME, true, -1.0, true)
	return x

static func _grain(on: CanvasItem, at: Vector2, px: float) -> void:
	on.draw_rect(Rect2(at - Vector2.ONE * px, Vector2.ONE * px * 2.0), WfMachineLook.PRESSED)

static func used_tank(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for i in 3:
		person_in(on, Rect2(within.position + Vector2(0, within.size.y * 0.1), within.size), 0.15 + 0.12 * i, 0.0 if with_it else 0.6)
	if with_it:
		_tank(on, within, 0.62, 0.55, WfMachineLook.USED_WATER)
		_pipe(on, within, 0.42, 0.52, 0.5, WfMachineLook.USED_WATER, true, now_s)
		_pipe(on, within, 0.72, 0.88, 0.5, WfMachineLook.USED_WATER, true, now_s)
	else:
		_pipe(on, within, 0.42, 0.88, 0.5, WfMachineLook.USED_WATER, true, now_s)
		for i in 14:
			var spot := WfMachineLook.scattered(i)
			WfMachineLook.drop(on, within.position + within.size * Vector2(0.5 + 0.36 * spot.x, 0.62 + 0.3 * spot.y), 4.0, WfMachineLook.USED_WATER)
	_membrane(on, within, 0.92, 0.0)

static func pump(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within)
	var wall := _membrane(on, within, 0.56, 0.0)
	var pushes := within.position + within.size * Vector2(0.13, 0.5)
	if with_it:
		WfMachineLook.fan(on, pushes, minf(within.size.y * 0.2, within.size.x * 0.09), now_s, WfMenuLook.INK)
	for i in 8:
		var lane := within.position.y + within.size.y * (0.2 + 0.62 * WfMachineLook.scattered(i).y)
		var from := pushes.x + within.size.x * 0.13
		var goes := lerpf(from, within.end.x - px * 2.0, WfMachineLook.under_way(i, 8, now_s, TRIP_S)) if with_it else lerpf(from, wall - px * 3.0, WfMachineLook.scattered(i).x)
		WfMachineLook.water(on, Vector2(goes, lane), px)
	for i in 6:
		var spot := WfMachineLook.scattered(i + 11)
		_grain(on, Vector2(lerpf(pushes.x + within.size.x * 0.14, wall - px * 2.0, spot.x), within.position.y + within.size.y * (0.18 + 0.66 * spot.y)), px * 0.6)

static func membranes(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within)
	var stops := _membrane(on, within, 0.42, 0.0) - px * 1.6 if with_it else INF
	var mouth := person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	var goes_to := mouth.x - _head_px(within) * 1.6
	for i in GRAINS:
		var spot := WfMachineLook.scattered(i)
		var travelled := WfMachineLook.under_way(i, GRAINS, now_s, TRIP_S)
		var at := Vector2(lerpf(within.position.x + px, goes_to, travelled), within.position.y + within.size.y * (0.2 + 0.6 * spot.y))
		if i % 2:
			WfMachineLook.water(on, at, px)
		else:
			_grain(on, Vector2(minf(at.x, stops - spot.x * within.size.x * 0.1), at.y), px * 0.7)

static func spares(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_tank(on, within, 0.14, 0.5 if with_it else 0.95, WfMachineLook.USED_WATER, with_it)
	_membrane(on, within, 0.45, 0.0 if with_it else 1.0)
	_tank(on, within, 0.86, 0.7 if with_it else 0.08, WfMachineLook.WATER, with_it)
	for high in [0.35, 0.5, 0.65]:
		_pipe(on, within, 0.25, 0.38, high, WfMachineLook.USED_WATER, with_it, now_s)
		if with_it:
			_pipe(on, within, 0.5, 0.75, high, WfMachineLook.WATER, true, now_s)

static func tester(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var eye := within.position + within.size * Vector2(0.45, 0.42)
	var mouth := person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	_pipe(on, within, 0.04, 0.36, 0.42, WfMachineLook.USED_WATER, true, now_s)
	if not with_it:
		WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(0.36, 0.42), Vector2(mouth.x - _head_px(within) * 1.6, mouth.y)]), WfMachineLook.USED_WATER, true, now_s)
		return
	WfMenuIcons.put(on, "inspect", eye, minf(within.size.y * 0.4, within.size.x * 0.18), WfMenuLook.CHOSEN)
	WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(0.55, 0.42), Vector2(mouth.x - _head_px(within) * 1.6, mouth.y)]), WfMachineLook.WATER, true, now_s)
	var back := [Vector2(0.45, 0.66), Vector2(0.45, 0.88), Vector2(0.04, 0.88), Vector2(0.04, 0.5)].map(func(share): return within.position + within.size * share)
	WfMenuLook.flow(on, PackedVector2Array(back), WfMenuLook.WARNING, true, now_s)

static func clean_tank(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_membrane(on, within, 0.1, 1.0)
	if with_it:
		_tank(on, within, 0.42, 0.75, WfMachineLook.WATER)
	_pipe(on, within, 0.52 if with_it else 0.16, 0.72, 0.5, WfMachineLook.WATER, with_it, now_s)
	person_in(on, within, 0.86, 0.0 if with_it else 1.0)
