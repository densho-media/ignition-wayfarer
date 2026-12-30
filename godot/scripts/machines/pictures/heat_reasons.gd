class_name WfHeatReasons
## Why each part of the cooling is there (WfReasonPicture): with the part on one side, without it on the other. Schematic: where the heat goes and
## what becomes of the people, no amounts.

const TRIP_S := 5.0
const BITS := 10

static func _bit_px(within: Rect2) -> float:
	return clampf(minf(within.size.x * 0.014, within.size.y * 0.034), 3.5, 6.5)

static func _gathers_round(on: CanvasItem, middle: Vector2, within: Rect2, now_s: float) -> void:
	for i in BITS * 2:
		var spread := WfMachineLook.scattered(i) - Vector2.ONE * 0.5
		WfMachineLook.warmth(on, middle + spread * Vector2(within.size.x * 0.44, within.size.y * 0.8) + Vector2(sin(now_s * 1.6 + i), cos(now_s * 1.4 + i)) * 3.0, _bit_px(within), 0.9)

static func cabin_cooler(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var person := WfAirReasons.person_in(on, within, 0.24 if with_it else 0.5, 0.0 if with_it else 1.0)
	if not with_it:
		_gathers_round(on, person, within, now_s)
		return
	var box := WfAirReasons.box_in(on, within, 0.76, 0.24, true)
	for i in 4:
		var y := box.position.y + box.size.y * (i + 0.8) / 4.6
		on.draw_line(Vector2(box.position.x + 7.0, y), Vector2(box.end.x - 7.0, y), WfMenuLook.COOLANT, 4.0, true)
	var starts := person.x + within.size.x * 0.13
	for i in BITS:
		var gone := WfMachineLook.under_way(i, BITS, now_s, TRIP_S)
		var there := gone < 0.5
		var along := gone * 2.0 if there else 2.0 - gone * 2.0
		WfMachineLook.warmth(on, Vector2(lerpf(starts, box.position.x - 8.0, along), within.get_center().y + within.size.y * (-0.16 if there else 0.18)), _bit_px(within), 0.75 if there else 0.0)

static func pumps(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var person := WfAirReasons.person_in(on, within, 0.16, 0.0 if with_it else 1.0)
	var loop := Rect2(within.position + within.size * Vector2(0.36, 0.26), within.size * Vector2(0.48, 0.5))
	var corners := [loop.position, Vector2(loop.end.x, loop.position.y), loop.end, Vector2(loop.position.x, loop.end.y)]
	for i in 4:
		on.draw_line(corners[i], corners[(i + 1) % 4], WfMenuLook.EDGE, 9.0, true)
	var round_px := 2.0 * (loop.size.x + loop.size.y)
	for i in BITS + 4:
		var walked := (fposmod(now_s / TRIP_S, 1.0) if with_it else 0.0) * round_px + round_px * i / (BITS + 4)
		var at := WfMenuLook.along(PackedVector2Array(corners + [corners[0]]), fposmod(walked, round_px))
		var hot := 0.75 if at.y < loop.get_center().y else 0.0
		WfMachineLook.warmth(on, at, _bit_px(within), hot if with_it else 0.9 if at.x < loop.get_center().x else 0.0)
	WfMachineLook.fan(on, Vector2(loop.get_center().x, loop.end.y), minf(within.size.y * 0.14, within.size.x * 0.08), now_s if with_it else 0.0, WfMenuLook.INK if with_it else WfMenuLook.SHUT)
	WfMenuIcons.put(on, "light", Vector2(loop.end.x + within.size.x * 0.09, loop.get_center().y), within.size.x * 0.09, WfMenuLook.CHOSEN if with_it else WfMenuLook.SHUT)
	if not with_it:
		for i in 6:
			var spread := WfMachineLook.scattered(i) - Vector2.ONE * 0.5
			WfMachineLook.warmth(on, person + spread * Vector2(within.size.x * 0.26, within.size.y * 0.7), _bit_px(within), 0.9)

static func heat_pump(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var low := Rect2(within.position + within.size * Vector2(0.06, 0.58), within.size * Vector2(0.26, 0.28))
	var high := Rect2(within.position + within.size * Vector2(0.68, 0.16), within.size * Vector2(0.26, 0.28))
	var up := low.get_center().lerp(high.get_center(), 0.5)
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.ink_of_heat(0.0), 0.35), WfMachineLook.ink_of_heat(0.0), 8, 2), low)
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.ink_of_heat(0.9), 0.35 if with_it else 0.08), WfMachineLook.ink_of_heat(0.9) if with_it else WfMenuLook.SHUT, 8, 2), high)
	var from := Vector2(low.end.x, low.position.y)
	var to := Vector2(high.position.x, high.end.y)
	for i in BITS:
		var gone := WfMachineLook.under_way(i, BITS, now_s, TRIP_S)
		if with_it:
			WfMachineLook.warmth(on, from.lerp(to, gone), _bit_px(within), 0.9 * gone)
		else:
			var rolls := 0.42 * sin(PI * gone)
			WfMachineLook.warmth(on, from.lerp(to, rolls), _bit_px(within), 0.25)
	var px := minf(within.size.y * 0.17, within.size.x * 0.1)
	if with_it:
		on.draw_circle(up, px, WfMenuLook.RAISED, true, -1.0, true)
		on.draw_arc(up, px, 0.0, TAU, 40, WfMenuLook.CHOSEN, 2.0, true)
		WfMenuIcons.put(on, "heat_pump", up, px * 1.3, WfMenuLook.CHOSEN)
	WfMenuLook.write(on, "cool water", Vector2(low.get_center().x, low.end.y + 10.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "hot rim" if with_it else "cool rim", Vector2(high.get_center().x, high.position.y - 10.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

static func rim(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for i in 14:
		on.draw_circle(within.position + within.size * Vector2(0.42 + 0.56 * WfMachineLook.scattered(i).x, WfMachineLook.scattered(i).y), 1.2, WfMenuLook.QUIET, true, -1.0, true)
	var ring := Rect2(within.position + within.size * Vector2(0.03, 0.14), within.size * Vector2(0.36, 0.72))
	var ink := WfMachineLook.GOOD if with_it else WfMenuLook.WARNING
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.10), WfMenuLook.EDGE, 12, 3), ring)
	WfAirReasons.person_in(on, within, 0.21, 0.0 if with_it else 1.0)
	if not with_it:
		for i in BITS + 4:
			var bounce := Vector2(pingpong(now_s * 0.22 + WfMachineLook.scattered(i).x * 2.0, 1.0), pingpong(now_s * 0.17 + WfMachineLook.scattered(i).y * 2.0, 1.0))
			WfMachineLook.warmth(on, ring.grow(-9.0).position + bounce * ring.grow(-9.0).size, _bit_px(within), 0.95)
		return
	var panel := Rect2(ring.end.x, ring.position.y + 6.0, 9.0, ring.size.y - 12.0)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE, WfMachineLook.ink_of_heat(0.8), 3, 2), panel)
	for i in 5:
		var y := panel.position.y + panel.size.y * (i + 0.5) / 5.0
		WfMachineLook.ray(on, Vector2(panel.end.x + 5.0, y), Vector2(within.end.x - 6.0, y + (i - 2) * within.size.y * 0.05), now_s, WfMachineLook.ink_of_heat(0.75))
