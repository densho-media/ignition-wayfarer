class_name WfWasteReasons
extends WfWaterReasons
## Why each part of the waste bay is there (WfReasonPicture): with it on one side, without it on the other. Schematic, no amounts.

static func _lumps(on: CanvasItem, box: Rect2, count: int, filled: float, ink: Color, px: float) -> void:
	for i in count:
		var spot := WfMachineLook.scattered(i)
		on.draw_circle(box.position + Vector2(0.1 + 0.8 * spot.x, 1.0 - filled * (0.08 + 0.84 * spot.y)) * box.size, px, ink, true, -1.0, true)

static func _bin(on: CanvasItem, within: Rect2, across: float, ink: Color) -> Rect2:
	var box := Rect2(within.position + within.size * Vector2(across - 0.12, 0.34), within.size * Vector2(0.24, 0.5))
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, ink, 7, 2), box)
	return box

static func sealed_bin(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var box := _bin(on, within, 0.26, WfMenuLook.EDGE)
	_lumps(on, box, 22, 0.8, WfMachineLook.WET_WASTE, 4.5)
	person_in(on, within, 0.82, 0.0 if with_it else 1.0)
	if with_it:
		on.draw_line(box.position + Vector2(-5.0, -4.0), Vector2(box.end.x + 5.0, box.position.y - 4.0), WfMenuLook.INK, 5.0, true)
		return
	for i in 10:
		var rises := WfMachineLook.under_way(i, 10, now_s, TRIP_S)
		var spot := WfMachineLook.scattered(i)
		var at := Vector2(lerpf(box.get_center().x, within.position.x + within.size.x * 0.76, rises), box.position.y - within.size.y * (0.26 * sin(PI * minf(rises * 1.4, 1.0)) * spot.y + 0.02))
		on.draw_circle(at, 3.5, WfMachineLook.SLIME, true, -1.0, true)

static func dryer(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var box := _bin(on, within, 0.5, WfMenuLook.EDGE if with_it else WfMenuLook.WARNING)
	_lumps(on, box, 16, 0.5 if with_it else 0.85, WfMachineLook.PRESSED if with_it else WfMachineLook.WET_WASTE, 4.5)
	if not with_it:
		_lumps(on, box, 26, 0.95, WfMachineLook.SLIME, 3.2)
		return
	WfMenuIcons.put(on, "flame", Vector2(box.get_center().x, within.end.y - 7.0), 22.0, WfMenuLook.CHOSEN)
	for i in 8:
		var rises := WfMachineLook.under_way(i, 8, now_s, TRIP_S)
		on.draw_circle(Vector2(box.position.x + box.size.x * WfMachineLook.scattered(i).x + 4.0 * sin(now_s * 2.0 + i), box.position.y - rises * within.size.y * 0.32), 3.2, Color(WfMachineLook.VAPOUR, 1.0 - 0.7 * rises), true, -1.0, true)

static func cold_plate(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var plate := within.position + within.size * Vector2(0.46, 0.5)
	var tank := _tank(on, within, 0.84, 0.7 if with_it else 0.1, WfMachineLook.WATER, with_it)
	for i in 9:
		var goes := WfMachineLook.under_way(i, 9, now_s, TRIP_S)
		var high := within.position.y + within.size.y * (0.25 + 0.5 * WfMachineLook.scattered(i).y)
		var ends := plate.x - 8.0 if with_it else tank.position.x - 10.0
		on.draw_circle(Vector2(lerpf(within.position.x + 6.0, ends, goes), high - (0.0 if with_it else goes * within.size.y * 0.2)), 3.4, WfMachineLook.VAPOUR, true, -1.0, true)
	if with_it:
		on.draw_line(plate - Vector2(0, within.size.y * 0.34), plate + Vector2(0, within.size.y * 0.34), WfMenuLook.COOLANT, 7.0, true)
		_stream(on, plate + Vector2(12.0, within.size.y * 0.24), Vector2(tank.position.x - 8.0, plate.y + within.size.y * 0.24), 4, now_s, WfMachineLook.drop, 4.0)

static func press(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var shelf := Rect2(within.position + within.size * Vector2(0.3, 0.14), within.size * Vector2(0.4, 0.74))
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE if with_it else WfMenuLook.WARNING, 4, 2), shelf)
	if with_it:
		_bricks(on, shelf, Vector2.ZERO)
	else:
		_lumps(on, shelf.grow_individual(12.0, 10.0, 12.0, 0.0), 46, 1.0, WfMachineLook.PRESSED, 6.5)

static func _bricks(on: CanvasItem, shelf: Rect2, slid: Vector2) -> void:
	var brick := shelf.size * Vector2(0.24, 0.2)
	for i in 6:
		on.draw_rect(Rect2(shelf.position + Vector2(4.0 + (i % 3) * brick.x * 1.06, shelf.size.y - 4.0 - (1 + i / 3) * brick.y * 1.08) + slid * (1.0 + 0.4 * (i % 3)), brick), WfMachineLook.PRESSED)

static func brick_store(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var shelf := Rect2(within.position + within.size * Vector2(0.3, 0.2), within.size * Vector2(0.4, 0.62))
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, 4, 2), shelf)
	var pushed := 0.0 if with_it else WfMachineLook.under_way(0, 1, now_s, TRIP_S * 0.6)
	_bricks(on, shelf, Vector2(-pushed * within.size.x * 0.26, -absf(sin(pushed * PI)) * 6.0))
	if with_it:
		on.draw_line(shelf.position + shelf.size * Vector2(0.0, 0.52), shelf.position + shelf.size * Vector2(1.0, 0.52), WfMenuLook.CHOSEN, 4.0, true)
	for high in [0.3, 0.5, 0.7]:
		WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(0.96, high), within.position + within.size * Vector2(0.8, high)]), WfMenuLook.CHOSEN, true, now_s)
