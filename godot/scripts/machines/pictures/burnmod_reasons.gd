class_name WfBurnmodReasons
## What each Burnmod does for a body under load, with and without it (WfReasonPicture). Fiction, drawn as schematics without amounts.

static func _in(within: Rect2, x: float, y: float) -> Vector2:
	return within.position + within.size * Vector2(x, y)

static func _ink(mod: String) -> Color:
	return WfBurnmodBody.INKS[mod]

static func _load(on: CanvasItem, within: Rect2, y: float) -> void:
	for x in [0.3, 0.5, 0.7]:
		WfGymRunner.arrow(on, _in(within, x, y - 0.15), _in(within, x, y), WfMenuLook.CHOSEN, 4.0)

static func breath(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := minf(within.size.x * 0.3, within.size.y * 0.42)
	var pressed := 1.0 + 0.10 * sin(now_s * 1.8) if with_it else 0.34
	_load(on, within, 0.22)
	for side in [-1.0, 1.0]:
		var lung := PackedVector2Array(WfBurnmodBody.rounded(WfBurnmodBody.LUNG).map(func(place): return _in(within, 0.5, 0.9) + Vector2(place.x * side * 7.0, -(place.y - 1.165) * 4.6 * pressed) * px))
		on.draw_colored_polygon(lung, Color(_ink("breath"), 0.85) if with_it else Color(WfMenuLook.WARNING, 0.6))
		if with_it:
			for i in 6:
				on.draw_arc(_in(within, 0.5, 0.9) + Vector2(side * (0.40 + 0.24 * (i % 2)) * px, -(0.24 + 0.28 * floorf(i / 2.0)) * px * pressed), px * 0.09, 0.0, TAU, 14, WfMenuLook.SPACE, 1.8, true)

static func heart(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := minf(within.size.y * 0.12, within.size.x * 0.07)
	var head := _in(within, 0.62, 0.16)
	var heart_at := _in(within, 0.38, 0.78)
	WfMachineLook.person(on, head, px, 0.0 if with_it else 1.0)
	var way := PackedVector2Array([heart_at, Vector2(heart_at.x, head.y + px * 0.2), head - Vector2(px * 1.2, -px * 0.2)])
	if with_it:
		WfMenuLook.flow(on, way, _ink("heart"), true, now_s)
	else:
		on.draw_polyline(way, WfMenuLook.LINE, 2.4, true)
		var reaches := heart_at.lerp(way[1], 0.35 + 0.08 * sin(now_s * 5.0))
		on.draw_line(heart_at, reaches, _ink("heart"), 5.0, true)
	var beat := 1.0 + (0.16 if with_it else 0.05) * maxf(sin(now_s * TAU / WfBurnmodBody.BEATS_S), 0.0)
	on.draw_colored_polygon(PackedVector2Array(WfBurnmodBody.rounded(WfBurnmodBody.HEART).map(func(place): return heart_at + Vector2(place.x + 0.03, 1.27 - place.y) * px * 20.0 * beat)), _ink("heart") if with_it else WfMenuLook.SHUT)
	WfGymRunner.arrow(on, _in(within, 0.12, 0.2), _in(within, 0.12, 0.8), WfMenuLook.CHOSEN, 5.0)

static func vessels(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var half := within.size.y * 0.13
	var middle := within.get_center()
	for side in [-1.0, 1.0]:
		var wall := PackedVector2Array()
		for i in 41:
			var x := i / 40.0
			var out := half * (1.0 + 0.10 * sin(x * 14.0 - now_s * 4.0)) if with_it else half * (1.0 + 1.1 * exp(-pow((x - 0.55) * 5.0, 2.0)))
			wall.append(Vector2(within.position.x + x * within.size.x, middle.y + side * out))
		on.draw_polyline(wall, _ink("vessels") if with_it else WfMenuLook.WARNING, 7.0 if with_it else 3.0, true)
	for lane in [-0.5, 0.0, 0.5]:
		WfMenuLook.flow(on, PackedVector2Array([Vector2(within.position.x, middle.y + lane * half), Vector2(within.end.x, middle.y + lane * half)]), _ink("heart"), true, now_s * 1.6)
	if not with_it:
		for i in 6:
			var gone := WfMachineLook.under_way(i, 6, now_s, 2.4)
			on.draw_circle(Vector2(within.position.x + within.size.x * (0.48 + 0.03 * i), middle.y + half * 2.1 + gone * within.size.y * 0.2), 4.0, _ink("heart"), true, -1.0, true)

static func web(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var half := within.size.x * 0.24
	var top := _in(within, 0.5, 0.12)
	var sag := within.size.y * (0.36 if with_it else 0.66) + 3.0 * sin(now_s * 1.5)
	for side in [-1.0, 1.0]:
		on.draw_line(top + Vector2(side * half, 0), top + Vector2(side * half, within.size.y * 0.8), WfBurnmodBody.INKS["bone"], 7.0, true)
	var organ := top + Vector2(0, sag)
	if with_it:
		for k in 6:
			var down := within.size.y * (0.10 + 0.11 * k)
			for side in [-1.0, 1.0]:
				on.draw_line(top + Vector2(-side * half, down), top + Vector2(side * half, down + within.size.y * 0.13), _ink("web"), 2.4, true)
	else:
		for side in [-1.0, 1.0]:
			on.draw_line(top + Vector2(side * half, 0), organ, WfMenuLook.WARNING, 1.6, true)
	on.draw_colored_polygon(WfMenuLook.ellipse(organ, Vector2(half * 0.55, within.size.y * 0.11), 36).slice(1), Color("c98a80") if with_it else WfMenuLook.WARNING)

static func bone(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var bend := 0.0 if with_it else within.size.x * (0.10 + 0.012 * sin(now_s * 4.0))
	var column := PackedVector2Array()
	for i in 21:
		var y := i / 20.0
		column.append(_in(within, 0.5, 0.28 + 0.62 * y) + Vector2(sin(y * PI) * bend, 0))
	on.draw_polyline(column, _ink("bone") if with_it else WfMenuLook.WARNING, within.size.y * (0.14 if with_it else 0.07), true)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.EDGE, Color.TRANSPARENT, 5, 0), Rect2(_in(within, 0.28, 0.19), within.size * Vector2(0.44, 0.09)))
	_load(on, within, 0.16)
	on.draw_line(_in(within, 0.2, 0.93), _in(within, 0.8, 0.93), WfMenuLook.EDGE, 4.0, true)
	if not with_it:
		var crack := column[10]
		on.draw_polyline(PackedVector2Array([crack + Vector2(-9, -7), crack + Vector2(-2, 1), crack + Vector2(2, -5), crack + Vector2(9, 6)]), WfMenuLook.SPACE, 3.0, true)

static func blood(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var muscle := WfMenuLook.ellipse(_in(within, 0.42, 0.5), within.size * Vector2(0.30, 0.26), 44).slice(1)
	on.draw_colored_polygon(muscle, Color(_ink("blood"), 0.85) if with_it else Color("6b4a50"))
	var px := clampf(within.size.y * 0.035, 4.0, 8.0)
	for i in (18 if with_it else 2):
		var spread := WfMachineLook.scattered(i) - Vector2.ONE * 0.5
		var drift := Vector2(sin(now_s + i), cos(now_s * 0.8 + i)) * 2.5
		WfMachineLook.oxygen(on, _in(within, 0.42, 0.5) + spread * within.size * Vector2(0.38, 0.30) + drift, px)
	WfMachineLook.person(on, _in(within, 0.87, 0.42), minf(within.size.y * 0.11, within.size.x * 0.06), 0.0 if with_it else 1.0)

static func nerve(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := minf(within.size.y * 0.30, within.size.x * 0.24)
	var middle := _in(within, 0.5, 0.48)
	var sinks := Vector2(0, 0.0 if with_it else px * 0.34)
	on.draw_arc(middle, px * 1.25, 0.0, TAU, 64, WfBurnmodBody.INKS["bone"], 5.0, true)
	if with_it:
		on.draw_arc(middle, px * 1.06, 0.0, TAU, 64, _ink("nerve"), px * 0.16, true)
	on.draw_colored_polygon(WfMenuLook.ellipse(middle + sinks, Vector2(px * 0.82, px * (0.72 if with_it else 0.56)), 40).slice(1), Color("d9a7b0") if with_it else Color("7c6468"))
	if with_it:
		for i in 5:
			var spread := WfMachineLook.scattered(i + 2) - Vector2.ONE * 0.5
			on.draw_circle(middle + spread * px * 1.1, 4.0, Color(_ink("nerve"), 0.4 + 0.6 * absf(sin(now_s * 2.0 + i * 1.3))), true, -1.0, true)
	else:
		WfMenuLook.write(on, "z z", middle + sinks, 20, WfMenuLook.WARNING)
	WfGymRunner.arrow(on, _in(within, 0.08, 0.2), _in(within, 0.08, 0.8), WfMenuLook.CHOSEN, 5.0)
