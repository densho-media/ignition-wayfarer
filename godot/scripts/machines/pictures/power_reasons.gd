class_name WfPowerReasons
## Why each part of the ring's power is there (WfReasonPicture): with the part on one side, without it on the other. Schematic: which way the
## power goes and what goes dark, no amounts.

const LOAD_ACROSS := 0.62
const LINE_AT := {"A": 0.28, "B": 0.72}

static func _at(within: Rect2, across: float, down: float) -> Vector2:
	return within.position + within.size * Vector2(across, down)

static func _icon_px(within: Rect2) -> float:
	return clampf(minf(within.size.x * 0.11, within.size.y * 0.24), 18.0, 34.0)

static func _thing(on: CanvasItem, icon: String, at: Vector2, within: Rect2, ink: Color) -> void:
	var px := _icon_px(within)
	on.draw_circle(at, px * 0.78, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(at, px * 0.78, 0.0, TAU, 36, ink, 1.8, true)
	WfMenuIcons.put(on, icon, at, px, ink)

static func _line(on: CanvasItem, from: Vector2, to: Vector2, is_live: bool, now_s: float) -> void:
	WfMenuLook.flow(on, PackedVector2Array([from, to]), WfMenuLook.CHOSEN if is_live else WfMenuLook.SHUT, is_live, now_s)

static func _cut(on: CanvasItem, at: Vector2, within: Rect2) -> void:
	var px := _icon_px(within) * 0.36
	on.draw_circle(at, px * 1.7, WfMenuLook.SPACE, true, -1.0, true)
	for side in [-1.0, 1.0]:
		on.draw_line(at + Vector2(-px, -px * side), at + Vector2(px, px * side), WfMenuLook.WARNING, 3.0, true)

static func _lit(on_power: bool) -> Color:
	return WfMenuLook.CHOSEN if on_power else WfMenuLook.SHUT

static func two_lines(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var plant := _at(within, 0.12, 0.5)
	var fan := _at(within, LOAD_ACROSS, 0.5)
	var clear := _icon_px(within) * 0.9
	if with_it:
		for bus in LINE_AT:
			var is_live: bool = bus == "B"
			var from := _at(within, 0.24, LINE_AT[bus])
			var to := _at(within, 0.50, LINE_AT[bus])
			_line(on, plant, from, is_live, now_s)
			_line(on, from, to, is_live, now_s)
			_line(on, to, fan, is_live, now_s)
			if not is_live:
				_cut(on, from.lerp(to, 0.5), within)
	else:
		_line(on, plant, fan - Vector2(clear, 0), false, now_s)
		_cut(on, plant.lerp(fan, 0.5), within)
	_thing(on, "atom", plant, within, WfMenuLook.CHOSEN)
	_thing(on, "fan", fan, within, _lit(with_it))
	WfAirReasons.person_in(on, within, 0.86, 0.0 if with_it else 1.0)

static func breaker(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var from := _at(within, 0.10, 0.5)
	var to := _at(within, 0.88, 0.5)
	var gate := _at(within, 0.36, 0.5)
	if with_it:
		_line(on, from, gate, true, now_s)
		on.draw_line(gate + Vector2(_icon_px(within) * 0.9, 0), to, WfMenuLook.SHUT, 4.0, true)
		on.draw_circle(gate, 5.0, WfMenuLook.CHOSEN, true, -1.0, true)
		on.draw_circle(gate + Vector2(_icon_px(within) * 0.9, 0), 5.0, WfMenuLook.SHUT, true, -1.0, true)
		on.draw_line(gate, gate + Vector2(0.75, -0.62) * _icon_px(within), WfMenuLook.INK, 4.0, true)
	else:
		var glows := 0.75 + 0.25 * sin(now_s * 5.0)
		on.draw_line(from, to, Color(WfMenuLook.WARNING, 0.35 * glows), 16.0, true)
		on.draw_line(from, to, WfMenuLook.WARNING, 5.0, true)
		for across in [0.40, 0.58, 0.74]:
			WfMenuIcons.put(on, "flame", _at(within, across, 0.5) - Vector2(0, _icon_px(within) * 0.62), _icon_px(within) * 0.9, WfMenuLook.WARNING)
	_thing(on, "atom", from, within, WfMenuLook.CHOSEN)
	_thing(on, "alert", to, within, WfMenuLook.WARNING)

static func tie(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for bus in LINE_AT:
		var feeds: bool = bus == "B"
		var y: float = LINE_AT[bus]
		_line(on, _at(within, 0.14, y), _at(within, 0.44, y), feeds, now_s)
		_line(on, _at(within, 0.44, y), _at(within, 0.84, y), feeds or with_it, now_s)
		if not feeds:
			_cut(on, _at(within, 0.27, y), within)
		_thing(on, "light" if bus == "A" else "fan", _at(within, 0.84, y), within, _lit(feeds or with_it))
		WfMenuLook.write(on, bus, _at(within, 0.08, y), WfMenuLook.NAME_PX, WfMenuLook.INK if feeds else WfMenuLook.WARNING)
	if with_it:
		_line(on, _at(within, 0.52, LINE_AT["B"]), _at(within, 0.52, LINE_AT["A"]), true, now_s)
		_thing(on, "tie", _at(within, 0.52, 0.5), within, WfMenuLook.CHOSEN)

static func fire_wall(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for bus in LINE_AT:
		var burns: bool = bus == "A" or not with_it
		var y: float = LINE_AT[bus]
		_line(on, _at(within, 0.14, y), _at(within, 0.84, y), not burns, now_s)
		WfMenuLook.write(on, bus, _at(within, 0.08, y), WfMenuLook.NAME_PX, WfMenuLook.WARNING if burns else WfMenuLook.INK)
		if burns:
			for across in [0.34, 0.5]:
				var licks := 1.0 + 0.10 * sin(now_s * 7.0 + across * 20.0)
				WfMenuIcons.put(on, "flame", _at(within, across, y), _icon_px(within) * 1.2 * licks, WfMenuLook.WARNING)
		_thing(on, "light" if bus == "A" else "fan", _at(within, 0.84, y), within, _lit(not burns))
	if with_it:
		on.draw_line(_at(within, 0.05, 0.5), _at(within, 0.95, 0.5), WfMenuLook.EDGE, 9.0, true)

static func pack(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var fan := _at(within, LOAD_ACROSS, 0.5)
	for bus in LINE_AT:
		_line(on, _at(within, 0.06, LINE_AT[bus]), _at(within, 0.34, LINE_AT[bus]), false, now_s)
		_cut(on, _at(within, 0.16, LINE_AT[bus]), within)
	if with_it:
		var battery := _at(within, 0.38, 0.5)
		_line(on, battery, fan, true, now_s)
		_thing(on, "battery", battery, within, WfMenuLook.CHOSEN)
	_thing(on, "fan", fan, within, _lit(with_it))
	WfAirReasons.person_in(on, within, 0.86, 0.0 if with_it else 1.0)
