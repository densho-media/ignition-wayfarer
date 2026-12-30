class_name WfBalanceReasons
extends WfAirReasons
## Why each part of the ring's balance and of its hub is there (WfReasonPicture): with it on one side, without it on the other. Schematic, no
## amounts: the ship's own bearings, power gap and turning pipes are not rated yet.

const SPIN_S := 6.0

static func _ring_px(within: Rect2) -> float:
	return minf(within.size.y * 0.42, within.size.x * 0.3)

static func _ring(on: CanvasItem, at: Vector2, px: float, ink: Color, now_s: float) -> void:
	on.draw_arc(at, px, 0.0, TAU, 72, ink, px * 0.16, true)
	for i in 3:
		var spoke := Vector2.from_angle(TAU * (now_s / SPIN_S + i / 3.0))
		on.draw_line(at + spoke * px * 0.22, at + spoke * px * 0.9, Color(ink, 0.6), 2.0, true)

static func _shaking(now_s: float, by_px: float) -> Vector2:
	return Vector2.from_angle(TAU * now_s) * by_px if not WfMachineLook.is_calm() else Vector2(by_px, 0)

static func stores(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _ring_px(within)
	var at := within.get_center() + (Vector2.ZERO if with_it else _shaking(now_s, px * 0.08))
	_ring(on, at, px, WfMachineLook.GOOD if with_it else WfMenuLook.WARNING, 0.0)
	for i in 4:
		on.draw_circle(at + Vector2.from_angle(-0.5 + i * 0.16) * px, 4.0, WfMenuLook.INK, true, -1.0, true)
	if with_it:
		on.draw_circle(at + Vector2.from_angle(PI - 0.26) * px, px * 0.2, WfMachineLook.WATER, true, -1.0, true)
	on.draw_circle(within.get_center(), 3.0, WfMenuLook.QUIET, true, -1.0, true)

static func pumps(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tall := within.size * Vector2(0.2, 0.62)
	var left := Rect2(within.position + within.size * Vector2(0.1, 0.2), tall)
	var right := Rect2(within.position + within.size * Vector2(0.7, 0.2), tall)
	WfMachineLook.tank(on, left, 0.5 if with_it else 0.9, WfMenuLook.EDGE)
	WfMachineLook.tank(on, right, 0.5 if with_it else 0.1, WfMenuLook.EDGE if with_it else WfMenuLook.WARNING)
	var middle := within.get_center()
	WfMenuLook.flow(on, PackedVector2Array([Vector2(left.end.x, middle.y), Vector2(right.position.x, middle.y)]), WfMachineLook.WATER, with_it, now_s)
	if with_it:
		WfMachineLook.fan(on, middle, within.size.y * 0.13, now_s, WfMenuLook.INK)

static func _axle(on: CanvasItem, at: Vector2, px: float) -> void:
	on.draw_circle(at, px, WfMenuLook.LIFTED, true, -1.0, true)
	on.draw_arc(at, px, 0.0, TAU, 40, WfMenuLook.EDGE, 2.0, true)

static func _collar(on: CanvasItem, at: Vector2, px: float, ink: Color, now_s: float) -> void:
	on.draw_arc(at, px, 0.0, TAU, 72, ink, px * 0.14, true)
	for i in 6:
		var out := Vector2.from_angle(TAU * (now_s / SPIN_S + i / 6.0))
		on.draw_line(at + out * px * 1.07, at + out * px * 1.3, ink, 3.0, true)

static func magnet_bearing(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var at := within.get_center()
	var px := _ring_px(within) * 0.72
	_axle(on, at, px * 0.56)
	_collar(on, at if with_it else at + Vector2(0, px * 0.3), px, WfMachineLook.GOOD if with_it else WfMenuLook.WARNING, now_s)
	for i in 8:
		var out := Vector2.from_angle(TAU * i / 8.0)
		if with_it:
			on.draw_line(at + out * px * 0.62, at + out * px * 0.86, WfMenuLook.CHOSEN, 2.4, true)
	if not with_it:
		for i in 7:
			var spark := Vector2.from_angle(-PI * 0.5 + (i - 3) * 0.24)
			on.draw_line(at + spark * px * 0.6, at + spark * px * (0.76 + 0.14 * absf(sin(now_s * 9.0 + i))), WfMenuLook.SUN, 2.0, true)

static func catch_bearing(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var at := within.get_center()
	var px := _ring_px(within) * 0.72
	_axle(on, at, px * 0.5)
	if with_it:
		on.draw_arc(at, px * 0.68, 0.0, TAU, 56, WfMenuLook.EDGE, px * 0.1, true)
		for i in 10:
			on.draw_circle(at + Vector2.from_angle(TAU * (i / 10.0 + now_s * 0.05)) * px * 0.68, px * 0.075, WfMenuLook.INK, true, -1.0, true)
	_collar(on, at + Vector2(0, px * (0.12 if with_it else 0.42)), px, WfMenuLook.CHOSEN if with_it else WfMenuLook.WARNING, now_s if with_it else 0.0)

static func _coil(on: CanvasItem, at: Vector2, px: float, side: float, ink: Color) -> void:
	for i in 4:
		on.draw_arc(at + Vector2(0, (i - 1.5) * px * 0.42), px * 0.3, -PI * 0.5 * side, PI * 0.5 * side, 16, ink, 2.6, true)

static func power_gap(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var at := within.get_center()
	var px := within.size.y * 0.34
	var lamp := within.position + within.size * Vector2(0.86, 0.5)
	if with_it:
		_coil(on, at - Vector2(px * 0.5, 0), px, -1.0, WfMenuLook.CHOSEN)
		_coil(on, at + Vector2(px * 0.5, 0), px, 1.0, WfMenuLook.CHOSEN)
		for lane in [-0.4, 0.0, 0.4]:
			WfMenuLook.flow(on, PackedVector2Array([at + Vector2(-px * 0.36, lane * px), at + Vector2(px * 0.36, lane * px)]), WfMenuLook.SUN, true, now_s)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(within.position.x, at.y), at - Vector2(px * 0.9, 0)]), WfMenuLook.CHOSEN, true, now_s)
		WfMenuLook.flow(on, PackedVector2Array([at + Vector2(px * 0.9, 0), lamp - Vector2(16, 0)]), WfMenuLook.CHOSEN, true, now_s)
	else:
		var wire := PackedVector2Array([Vector2(within.position.x, at.y)])
		for i in 41:
			var along := i / 40.0
			wire.append(Vector2(lerpf(at.x - px * 1.4, at.x + px * 0.5, along), at.y + sin(along * TAU * 4.0) * px * 0.4 * sin(PI * along)))
		on.draw_polyline(wire, WfMenuLook.WARNING, 3.0, true)
	WfMenuIcons.put(on, "plug", lamp, 24.0, WfMenuLook.CHOSEN if with_it else WfMenuLook.SHUT)

static func turning_pipe(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var at := within.get_center()
	var tall := within.size.y * 0.16
	var left := within.position.x + within.size.x * 0.06
	var right := within.end.x - within.size.x * 0.06
	var ends := at.x + (0.0 if with_it else -within.size.x * 0.1)
	var starts := at.x + (0.0 if with_it else within.size.x * 0.1)
	for pipe in [[left, ends], [starts, right]]:
		on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.WATER, 0.25), WfMenuLook.EDGE, 3, 2), Rect2(pipe[0], at.y - tall * 0.5, pipe[1] - pipe[0], tall))
	if with_it:
		var sleeve := Rect2(at - Vector2(within.size.x * 0.09, tall), Vector2(within.size.x * 0.18, tall * 2.0))
		on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.INK, 5, 2), sleeve)
		for i in 3:
			var stripe := sleeve.position.y + sleeve.size.y * fposmod(now_s * 0.3 + i / 3.0, 1.0)
			on.draw_line(Vector2(sleeve.position.x + 3.0, stripe), Vector2(sleeve.end.x - 3.0, stripe), WfMenuLook.QUIET, 2.0, true)
	WfMenuLook.flow(on, PackedVector2Array([Vector2(left, at.y), Vector2(ends if not with_it else right, at.y)]), WfMachineLook.WATER, true, now_s)
	if not with_it:
		for i in 6:
			var falls := fposmod(now_s * 0.5 + i / 6.0, 1.0)
			WfMachineLook.drop(on, Vector2(ends + within.size.x * 0.05 * (0.4 + WfMachineLook.scattered(i).x), at.y + falls * within.size.y * 0.45), 4.0)
