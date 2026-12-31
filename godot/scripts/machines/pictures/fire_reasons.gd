class_name WfFireReasons
extends WfAirReasons
## Why each thing is there that puts out a fire in one bay (WfReasonPicture): with it on one side, without it on the other. Schematic, no amounts.

const FRONT_ACROSS := 0.52
const GAS := 14

static func _icon_px(within: Rect2) -> float:
	return minf(within.size.y * 0.34, within.size.x * 0.16)

static func _at(within: Rect2, across: float, down: float) -> Vector2:
	return within.position + within.size * Vector2(across, down)

static func _flame(on: CanvasItem, at: Vector2, px: float, now_s: float) -> void:
	WfMenuIcons.put(on, "flame", at, px * (1.0 + 0.1 * sin(now_s * 7.0 + at.x)), WfMenuLook.WARNING)

static func _shut_front(on: CanvasItem, within: Rect2) -> void:
	on.draw_line(_at(within, FRONT_ACROSS, 0.02), _at(within, FRONT_ACROSS, 0.98), WfMenuLook.CHOSEN, 6.0, true)

static func front(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_flame(on, _at(within, 0.2, 0.5), _icon_px(within) * 1.3, now_s)
	person_in(on, within, 0.82, 0.0 if with_it else 1.0)
	if with_it:
		_shut_front(on, within)
	else:
		for across in [0.42, 0.6]:
			_flame(on, _at(within, across, 0.6), _icon_px(within) * 0.8, now_s)

static func own_switch(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var gate := _at(within, 0.34, 0.5)
	var machine := _at(within, 0.78, 0.5)
	WfMenuLook.flow(on, PackedVector2Array([_at(within, 0.06, 0.5), gate]), WfMenuLook.CHOSEN, not with_it, now_s)
	if with_it:
		on.draw_line(gate, gate + Vector2(0.75, -0.62) * _icon_px(within), WfMenuLook.INK, 4.0, true)
	else:
		WfMenuLook.flow(on, PackedVector2Array([gate, machine]), WfMenuLook.CHOSEN, true, now_s)
		_flame(on, machine - Vector2(0, _icon_px(within) * 0.8), _icon_px(within), now_s)
	WfMenuIcons.put(on, "pump", machine, _icon_px(within), WfMenuLook.SHUT if with_it else WfMenuLook.WARNING)

static func bottles(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within)
	for i in GAS:
		var at := within.position + WfMachineLook.scattered(i) * within.size * Vector2(0.72, 1.0) + Vector2(within.size.x * 0.24, 0) + Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i)) * 3.0
		if with_it:
			WfMachineLook.co2(on, at, px)
		else:
			WfMachineLook.oxygen(on, at, px)
	if with_it:
		for i in 2:
			on.draw_style_box(WfMenuLook.box(WfMachineLook.CARBON, WfMenuLook.INK, 6, 2), Rect2(_at(within, 0.02 + 0.1 * i, 0.26), within.size * Vector2(0.08, 0.5)))
	else:
		_flame(on, _at(within, 0.6, 0.5), _icon_px(within) * 1.6, now_s)

static func new_air(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within)
	for i in GAS:
		var at := within.position + WfMachineLook.scattered(i) * within.size + Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i)) * 3.0
		if with_it:
			WfMachineLook.oxygen(on, at, px)
		else:
			WfMachineLook.co2(on, at, px)
	person_in(on, within, 0.5, 0.0 if with_it else 1.0)
