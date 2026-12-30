class_name WfGapReasons
extends WfAirReasons
## Why the way out of a turning ring is as it is (WfReasonPicture): with it on one side, without it on the other. Schematic, no amounts.

const FALLS_S := 2.4

static func _deck(on: CanvasItem, within: Rect2, high: float, from := 0.08, to := 0.92) -> float:
	var y := within.position.y + within.size.y * high
	on.draw_line(Vector2(within.position.x + within.size.x * from, y), Vector2(within.position.x + within.size.x * to, y), WfMenuLook.EDGE, 5.0, true)
	return y

static func _suited(on: CanvasItem, feet: Vector2, within: Rect2, feels: float) -> Vector2:
	var px := _head_px(within) * 0.8
	var head := feet - Vector2(0, px * 2.75)
	WfMachineLook.person(on, head, px, feels)
	return head + Vector2(0, px * 1.8)

static func _falls(on: CanvasItem, within: Rect2, across: float, from: float, now_s: float) -> void:
	var share := 0.5 if WfMachineLook.is_calm() else WfMachineLook.under_way(0, 1, now_s, FALLS_S)
	_suited(on, within.position + within.size * Vector2(across, lerpf(from, 1.0, share)), within, 1.0)

static func roof_hatch(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	if with_it:
		var roof := _deck(on, within, 0.55)
		_deck(on, within, 0.92)
		_suited(on, Vector2(within.get_center().x, roof), within, 0.0)
	else:
		_deck(on, within, 0.14)
		var from := within.position.y + within.size.y * 0.3
		_deck(on, within, 0.3, 0.08, 0.4)
		_deck(on, within, 0.3, 0.6, 0.92)
		_falls(on, within, 0.5, (from - within.position.y) / within.size.y + 0.2, now_s)

static func two_tethers(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var rail := _deck(on, within, 0.8)
	var clips := [0.3, 0.7] if with_it else []
	if not with_it:
		_falls(on, within, 0.5, 0.45, now_s)
	else:
		var waist := _suited(on, Vector2(within.get_center().x, rail), within, 0.0)
		for across in clips:
			var clip := Vector2(within.position.x + within.size.x * across, rail)
			on.draw_line(waist, clip, WfMenuLook.CHOSEN, 2.6, true)
			on.draw_circle(clip, 5.0, WfMenuLook.CHOSEN, true, -1.0, true)

static func the_gap(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var roof := _deck(on, within, 0.8, 0.05, 0.55)
	_suited(on, Vector2(within.position.x + within.size.x * (0.2 if with_it else 0.5), roof), within, 0.0 if with_it else 1.0)
	for i in 5:
		var y := within.position.y + within.size.y * lerpf(0.05, 0.95, WfMachineLook.under_way(i, 5, now_s, 1.6))
		on.draw_line(Vector2(within.position.x + within.size.x * 0.66, y), Vector2(within.position.x + within.size.x * 0.95, y), WfMenuLook.WARNING, 6.0, true)
