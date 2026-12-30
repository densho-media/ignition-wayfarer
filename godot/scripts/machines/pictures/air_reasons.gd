class_name WfAirReasons
## Why each part of the air unit is there (WfReasonPicture): with the part on one side, without it on the other. Schematic: what goes where and
## what becomes of it, no amounts.

const TRIP_S := 5.0
const BREATHS := 16
const EDGE_STEPS := 40
const HEAD_SHARE := 0.15

static func _head_px(within: Rect2) -> float:
	return minf(within.size.y * HEAD_SHARE, within.size.x * 0.085)

static func person_in(on: CanvasItem, within: Rect2, across: float, feels: float) -> Vector2:
	var px := _head_px(within)
	var head := within.position + Vector2(within.size.x * across, within.size.y * 0.52)
	WfMachineLook.person(on, head, px, feels)
	return WfMachineLook.mouth_of(head, px)

static func box_in(on: CanvasItem, within: Rect2, across: float, wide: float, works: bool) -> Rect2:
	var box := Rect2(within.position + Vector2(within.size.x * (across - wide * 0.5), within.size.y * 0.24), Vector2(within.size.x * wide, within.size.y * 0.56))
	if works:
		on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 8, 2), box)
	else:
		var corners := PackedVector2Array()
		for corner in [box.position, box.position + Vector2(box.size.x, 0), box.end, box.position + Vector2(0, box.size.y), box.position]:
			if not corners.is_empty():
				var from := corners[-1]
				for i in range(1, EDGE_STEPS + 1):
					corners.append(from.lerp(corner, float(i) / EDGE_STEPS))
			else:
				corners.append(corner)
		WfMenuLook.dashes(on, corners, WfMenuLook.LINE, 1.6, 9.0)
	return box

static func _molecule_px(within: Rect2) -> float:
	return clampf(minf(within.size.x * 0.018, within.size.y * 0.04), 4.0, 8.0)

static func _stream(on: CanvasItem, from: Vector2, to: Vector2, count: int, now_s: float, thing: Callable, px: float) -> void:
	for i in count:
		thing.call(on, from.lerp(to, WfMachineLook.under_way(i, count, now_s, TRIP_S)), px)

static func fan(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var mouth := person_in(on, within, 0.24, 0.0 if with_it else 1.0)
	var blades := within.position + within.size * Vector2(0.82, 0.5)
	WfMachineLook.fan(on, blades, minf(within.size.y * 0.32, within.size.x * 0.15), now_s if with_it else 0.0, WfMenuLook.INK if with_it else WfMenuLook.SHUT)
	var px := _molecule_px(within)
	for i in BREATHS:
		var on_its_way := WfMachineLook.under_way(i, BREATHS, now_s, TRIP_S)
		var spread := WfMachineLook.scattered(i) - Vector2.ONE * 0.5
		var gathers := mouth + spread * Vector2(within.size.x * 0.42, within.size.y * 0.8)
		var goes := (mouth + Vector2(_head_px(within) * 1.5, 0)).lerp(blades, on_its_way) + Vector2(0, spread.y * within.size.y * 0.3 * sin(PI * on_its_way))
		WfMachineLook.co2(on, goes if with_it else gathers + Vector2(sin(now_s + i), cos(now_s * 0.8 + i)) * 3.0, px)

static func co2_trap(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within)
	var bed := box_in(on, within, 0.42, 0.22, with_it)
	var beads := 5
	var bead := bed.size.x / (beads * 2.0 + 1.0)
	if with_it:
		for column in beads:
			for row in int(bed.size.y / (bead * 2.4)):
				on.draw_circle(bed.position + Vector2(bead * (2.0 * column + 1.5), bead * (2.4 * row + 1.6)), bead * 0.92, Color(WfMenuLook.CHOSEN, 0.35), true, -1.0, true)
	var enters := within.position + within.size * Vector2(0.02, 0.5)
	var person := person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	for i in 9:
		var spread := WfMachineLook.scattered(i)
		var from := enters + Vector2(0, (spread.y - 0.5) * within.size.y * 0.5)
		var caught := bed.position + bed.size * Vector2(0.2 + 0.6 * spread.x, 0.1 + 0.8 * spread.y)
		var gone := person + Vector2(-_head_px(within) * 1.5, (spread.y - 0.5) * within.size.y * 0.4)
		var travelled := WfMachineLook.under_way(i, 9, now_s, TRIP_S)
		WfMachineLook.co2(on, from.lerp(caught, minf(travelled * 2.0, 1.0)) if with_it else from.lerp(gone, travelled), px)
	if with_it:
		for lane in [-0.16, 0.0, 0.16]:
			var y: float = within.get_center().y + lane * within.size.y
			WfMenuLook.flow(on, PackedVector2Array([Vector2(bed.end.x + 6.0, y), Vector2(person.x - _head_px(within) * 2.0, y)]), WfMenuLook.AIR, true, now_s)

static func oxygen_maker(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within) * 1.15
	var box := box_in(on, within, 0.42, 0.18, with_it)
	var mouth := person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	var middle := within.get_center().y
	if not with_it:
		for i in 2:
			WfMachineLook.oxygen(on, mouth + Vector2(-_head_px(within) * (2.6 + 1.4 * i), (i - 0.5) * within.size.y * 0.3), px)
		return
	WfMenuIcons.put(on, "plug", box.get_center(), minf(box.size.x, box.size.y) * 0.6, WfMenuLook.CHOSEN)
	_stream(on, Vector2(within.position.x + px * 2.0, middle), Vector2(box.position.x - px * 2.0, middle), 4, now_s, WfMachineLook.water, px)
	_stream(on, Vector2(box.end.x + px * 2.0, middle - box.size.y * 0.25), mouth - Vector2(_head_px(within) * 1.4, 0), 4, now_s, WfMachineLook.oxygen, px)
	_stream(on, Vector2(box.end.x + px * 2.0, middle + box.size.y * 0.3), Vector2(within.position.x + within.size.x * 0.66, within.end.y - px), 3, now_s, WfMachineLook.hydrogen, px)

static func water_maker(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within) * 1.15
	var box := box_in(on, within, 0.42, 0.18, with_it)
	var tank := Rect2(within.position + within.size * Vector2(0.78, 0.24), within.size * Vector2(0.16, 0.56))
	WfMachineLook.tank(on, tank, 0.8 if with_it else 0.12, WfMenuLook.EDGE if with_it else WfMenuLook.WARNING)
	var left := within.position.x + px * 3.0
	var upper := box.position.y + box.size.y * 0.28
	var lower := box.position.y + box.size.y * 0.76
	if not with_it:
		_stream(on, Vector2(left, upper), Vector2(tank.position.x - px * 4.0, within.position.y + px * 2.0), 5, now_s, WfMachineLook.co2, px)
		return
	WfMenuIcons.put(on, "flame", box.get_center(), minf(box.size.x, box.size.y) * 0.6, WfMenuLook.CHOSEN)
	_stream(on, Vector2(left, upper), Vector2(box.position.x - px * 2.5, upper), 3, now_s, WfMachineLook.co2, px)
	_stream(on, Vector2(left, lower), Vector2(box.position.x - px * 2.0, lower), 4, now_s, WfMachineLook.hydrogen, px)
	_stream(on, Vector2(box.end.x + px * 2.0, lower), Vector2(tank.position.x - px * 1.5, lower), 3, now_s, WfMachineLook.drop, px)
	_stream(on, Vector2(box.end.x + px * 2.0, upper), Vector2(within.position.x + within.size.x * 0.70, within.position.y + px), 2, now_s, WfMachineLook.methane, px)

static func trace_filter(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _molecule_px(within) * 0.75
	var box := box_in(on, within, 0.42, 0.22, with_it)
	if with_it:
		for i in 26:
			var at := box.position + box.size * (Vector2(0.12, 0.09) + WfMachineLook.scattered(i) * Vector2(0.76, 0.82))
			on.draw_circle(at, box.size.x * 0.10, WfMenuLook.SPACE, true, -1.0, true)
			on.draw_arc(at, box.size.x * 0.10, 0.0, TAU, 7, WfMenuLook.EDGE, 1.2, true)
	var mouth := person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	for i in 14:
		var spread := WfMachineLook.scattered(i + 3)
		var from := within.position + Vector2(px, within.size.y * (0.25 + 0.5 * spread.y))
		var caught := box.position + box.size * Vector2(0.15 + 0.7 * spread.x, 0.1 + 0.8 * spread.y)
		var gone := mouth + (spread - Vector2(0.9, 0.5)) * _head_px(within) * 3.4
		var travelled := WfMachineLook.under_way(i, 14, now_s, TRIP_S)
		var at := from.lerp(caught, minf(travelled * 2.0, 1.0)) if with_it else from.lerp(gone, travelled)
		on.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -px * 1.4), at + Vector2(px * 1.4, 0), at + Vector2(0, px * 1.4), at + Vector2(-px * 1.4, 0)]), WfMachineLook.VAPOUR)
	if with_it:
		WfMenuLook.flow(on, PackedVector2Array([Vector2(box.end.x + 6.0, within.get_center().y), Vector2(mouth.x - _head_px(within) * 2.0, within.get_center().y)]), WfMenuLook.AIR, true, now_s)
