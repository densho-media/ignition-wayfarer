class_name WfLeakReasons
extends WfAirReasons
## Why each thing is in the safety kit (WfReasonPicture): with it on one side, without it on the other. Schematic, no amounts.

const HOLE := Vector2(0.72, 0.5)
const WALL_WIDE := 0.05

static func _wall(on: CanvasItem, within: Rect2, across: float, hole_px: float) -> Vector2:
	var hole := within.position + within.size * Vector2(across, HOLE.y)
	var wide := within.size.x * WALL_WIDE
	for part in [[within.position.y, hole.y - hole_px], [hole.y + hole_px, within.end.y]]:
		on.draw_rect(Rect2(hole.x - wide * 0.5, part[0], wide, part[1] - part[0]), WfMenuLook.EDGE)
	return hole

static func _hole_px(within: Rect2) -> float:
	return minf(within.size.y * 0.07, within.size.x * 0.04)

static func _air(on: CanvasItem, room: Rect2, count: int, now_s: float) -> void:
	for i in count:
		var at := room.position + WfMachineLook.scattered(i) * room.size
		on.draw_circle(at + Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i * 1.7)) * 3.0, 2.6, WfMenuLook.AIR, true, -1.0, true)

static func _escapes(on: CanvasItem, from: Vector2, hole: Vector2, out: Vector2, now_s: float) -> void:
	WfMenuLook.flow(on, PackedVector2Array([from, hole, out]), WfMenuLook.AIR, true, now_s)

static func ear(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _head_px(within)
	var hole := _wall(on, within, 0.86, _hole_px(within))
	for i in 3:
		var spread := fposmod(now_s * 0.4 + i / 3.0, 1.0)
		on.draw_arc(hole, within.size.x * (0.04 + 0.2 * spread), PI * 0.72, PI * 1.28, 24, Color(WfMenuLook.WARNING, 1.0 - spread), 2.0, true)
	WfMachineLook.person(on, within.position + within.size * Vector2(0.24, 0.42), px, 0.0 if with_it else 0.5)
	if with_it:
		var held := within.position + within.size * Vector2(0.5, 0.5)
		WfMenuIcons.put(on, "ear", held, px * 2.0, WfMenuLook.CHOSEN)
		WfMenuLook.flow(on, PackedVector2Array([held + Vector2(px * 1.4, 0), hole - Vector2(px, 0)]), WfMenuLook.CHOSEN, true, now_s)
	else:
		WfMenuLook.write(on, "?", within.position + within.size * Vector2(0.5, 0.36), WfMenuLook.TITLE_PX, WfMenuLook.WARNING)

static func mask(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_air(on, within, 7, now_s)
	var px := _head_px(within) * 1.5
	var head := within.position + within.size * Vector2(0.5, 0.36)
	WfMachineLook.person(on, head, px, 0.0 if with_it else 1.0)
	if not with_it:
		return
	var over := Rect2(WfMachineLook.mouth_of(head, px) - Vector2(px * 0.55, px * 0.42), Vector2(px * 1.1, px * 0.84))
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.AIR, 0.6), WfMenuLook.AIR, 8, 2), over)
	var bottle := Rect2(within.position + within.size * Vector2(0.8, 0.5), Vector2(px * 0.8, px * 1.9))
	WfMenuLook.flow(on, PackedVector2Array([bottle.position + Vector2(0, px * 0.3), over.get_center() + Vector2(px * 0.55, 0)]), WfMenuLook.AIR, true, now_s)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.AIR, WfMenuLook.INK, 6, 2), bottle)

static func foam(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _hole_px(within)
	var hole := _wall(on, within, HOLE.x, px)
	var room := Rect2(within.position, Vector2(within.size.x * (HOLE.x - 0.06), within.size.y))
	_air(on, room, 24 if with_it else 6, now_s)
	if with_it:
		WfLeakPicture.foam(on, hole, px * 2.6)
	else:
		for lane in [-0.3, 0.0, 0.3]:
			_escapes(on, Vector2(room.position.x + room.size.x * 0.3, hole.y + lane * within.size.y), hole, Vector2(within.end.x, hole.y + lane * within.size.y * 0.5), now_s)

static func bottles(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _hole_px(within)
	var hole := _wall(on, within, 0.94, px)
	WfLeakPicture.foam(on, hole, px * 2.2)
	var room := Rect2(within.position + Vector2(within.size.x * 0.2, 0), Vector2(within.size.x * 0.66, within.size.y))
	_air(on, room, 40 if with_it else 6, now_s)
	WfMachineLook.person(on, within.position + within.size * Vector2(0.56, 0.42), _head_px(within), 0.0 if with_it else 1.0)
	if with_it:
		for i in 2:
			var bottle := Rect2(within.position + Vector2(within.size.x * (0.01 + 0.09 * i), within.size.y * 0.3), Vector2(within.size.x * 0.07, within.size.y * 0.5))
			on.draw_style_box(WfMenuLook.box(WfMenuLook.AIR, WfMenuLook.INK, 6, 2), bottle)
		WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(0.2, 0.36), within.position + within.size * Vector2(0.4, 0.2)]), WfMenuLook.AIR, true, now_s)

static func plate(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var px := _hole_px(within)
	var hole := _wall(on, within, 0.5, px)
	WfLeakPicture.foam(on, hole, px * 2.2)
	if with_it:
		var wide := within.size.x * WALL_WIDE
		on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.INK, 3, 2), Rect2(hole.x + wide * 0.5, hole.y - within.size.y * 0.3, wide, within.size.y * 0.6))
		return
	for side in [-1.0, 1.0]:
		var crack := PackedVector2Array([hole + Vector2(0, side * px)])
		for i in range(1, 6):
			crack.append(hole + Vector2((i % 2 - 0.5) * within.size.x * WALL_WIDE * 0.8, side * (px + within.size.y * 0.055 * i)))
		on.draw_polyline(crack, WfMenuLook.WARNING, 2.4, true)
