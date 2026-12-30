class_name WfFoodReasons
extends WfAirReasons
## Why each part of the food bays is there (WfReasonPicture): with it on one side, without it on the other. Schematic: what happens, no amounts.

static func _at(within: Rect2, x: float, y: float) -> Vector2:
	return within.position + within.size * Vector2(x, y)

static func _part(within: Rect2, x: float, y: float, wide: float, tall: float) -> Rect2:
	return Rect2(_at(within, x, y), within.size * Vector2(wide, tall))

static func _note(on: CanvasItem, within: Rect2, text: String) -> void:
	WfMenuLook.write(on, text, _at(within, 0.5, 0.97), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

static func lamps(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	WfFoodLook.bed(on, _part(within, 0.12, 0.12, 0.76, 0.76), WfFoodLook.salad, 4, 1.0 if with_it else 0.0, 1.0 if with_it else 0.0, 1.0 if with_it else 0.7)

static func tray_lid(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tray := _part(within, 0.15, 0.66, 0.7, 0.2)
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.WATER, 0.5), WfMenuLook.EDGE, 4, 2), tray)
	for i in 3:
		var root := Vector2(tray.position.x + tray.size.x * (i + 0.5) / 3.0, tray.position.y)
		if not with_it:
			root += Vector2(8.0 * (i - 1), -within.size.y * (0.10 + 0.05 * i))
			WfMachineLook.drop(on, root + Vector2(18.0, 12.0 + 3.0 * sin(now_s + i)), 4.0)
		for side in [-1.0, 0.0, 1.0]:
			on.draw_line(root, root + Vector2(side * 9.0, tray.size.y * 0.75), WfFoodLook.THREAD, 1.6, true)
		WfFoodLook.salad(on, root, within.size.y * 0.36, 1.0 if with_it else 0.4)
	if with_it:
		on.draw_line(tray.position, tray.position + Vector2(tray.size.x, 0), WfMenuLook.INK, 5.0, true)

static func water_pipe(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var ground := _at(within, 0.5, 0.84)
	WfFoodLook.salad(on, ground, minf(within.size.y * 0.5, within.size.x * 0.3), 1.0 if with_it else 0.0)
	WfFoodLook.tray(on, _part(within, 0.28, 0.84, 0.44, 0.09))
	WfMenuLook.flow(on, PackedVector2Array([_at(within, 0.02, 0.89), _at(within, 0.27, 0.89)]), WfMachineLook.WATER, with_it, now_s)
	if with_it:
		for i in 6:
			var rises := WfMachineLook.under_way(i, 6, now_s, TRIP_S)
			WfMachineLook.drop(on, _at(within, 0.34 + 0.064 * i, lerpf(0.42, 0.06, rises)), 3.0)

## The engine pushes: aft, here to the left, becomes down.
static func latch(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var rack := _part(within, 0.36, 0.14, 0.44, 0.68)
	var step := rack.size.y / 3.0
	for i in 3:
		var slides := 0.0 if with_it else within.size.x * (0.14 + 0.09 * ((i * 2) % 3))
		WfFoodLook.crate(on, Rect2(rack.position + Vector2(4.0 - slides, step * i + 5.0), Vector2(rack.size.x - 10.0, step - 9.0)))
		on.draw_line(rack.position + Vector2(0, step * (i + 1)), rack.position + Vector2(rack.size.x, step * (i + 1)), WfMenuLook.EDGE, 2.0, true)
		if with_it:
			on.draw_line(rack.position + Vector2(-1.0, step * i + 8.0), rack.position + Vector2(-1.0, step * (i + 1) - 6.0), WfMenuLook.CHOSEN, 5.0, true)
	WfMenuLook.flow(on, PackedVector2Array([_at(within, 0.98, 0.5), _at(within, 0.84, 0.5)]), WfMenuLook.WARNING, true, now_s)
	_note(on, within, "engine pushes")

static func dark_tray(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var soil := _part(within, 0.12, 0.5, 0.76, 0.38)
	WfFoodLook.potato_plant(on, Vector2(soil.get_center().x, soil.position.y), within.size.y * 0.42, 1.0)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE if with_it else Color(WfFoodLook.LAMP, 0.35), WfMenuLook.EDGE, 6, 2), soil)
	var px := minf(soil.size.y * 0.24, soil.size.x * 0.07)
	for i in 5:
		WfFoodLook.potato(on, soil.position + soil.size * Vector2(0.14 + 0.18 * i, 0.36 + 0.3 * (i % 2)), px, WfFoodLook.POTATO if with_it else WfFoodLook.MOULD)

static func wheat_lamps(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	WfFoodLook.bed(on, _part(within, 0.08, 0.1, 0.5, 0.76), WfFoodLook.wheat, 5, 0.33 if with_it else 1.0, 1.0, 0.8 if with_it else 1.0)
	person_in(on, within, 0.8, 0.0 if with_it else 0.9)
	if not with_it:
		for i in 3:
			WfMachineLook.drop(on, _at(within, 0.72 + 0.08 * i, 0.26 + 0.05 * (i % 2)), 3.0)
	_note(on, within, "a third of the light" if with_it else "all the light")

static func four_sowings(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	for i in 4:
		var foot := _at(within, 0.16 + 0.225 * i, 0.74)
		WfFoodLook.wheat(on, foot, within.size.y * 0.56 * (0.3 + 0.23 * i if with_it else 1.0), 1.0)
		WfFoodLook.tray(on, Rect2(foot - Vector2(within.size.x * 0.09, 0), Vector2(within.size.x * 0.18, 9.0)))
	_note(on, within, "some every month" if with_it else "all at once, then nothing")

static func scale(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var foot := _part(within, 0.28, 0.72, 0.44, 0.17)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.EDGE, 6, 2), foot)
	WfMenuLook.write(on, "weighs" if with_it else "0", foot.get_center(), WfMenuLook.NAME_PX, WfMenuLook.CHOSEN)
	var px := minf(within.size.y * 0.09, within.size.x * 0.05)
	for i in 4:
		var rests := Vector2(foot.get_center().x + (i - 1.5) * px * 2.1, foot.position.y - px * 0.8)
		var floats := _at(within, 0.2 + 0.2 * i, 0.2 + 0.13 * (i % 3)) + Vector2(sin(now_s * 0.7 + i), cos(now_s * 0.6 + i)) * 4.0
		WfFoodLook.potato(on, rests if with_it else floats, px)

static func leaf_bin(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	WfFoodLook.leaf_bag(on, _part(within, 0.1, 0.16, 0.26, 0.66), WfFoodLook.DEAD_LEAF, 0.0, now_s)
	WfMenuLook.flow(on, PackedVector2Array([_at(within, 0.42, 0.52), _at(within, 0.6, 0.52)]), WfFoodLook.DEAD_LEAF, with_it, now_s)
	if with_it:
		for i in 3:
			WfFoodLook.mushroom(on, _at(within, 0.7 + 0.1 * i, 0.72), within.size.y * (0.28 + 0.06 * (i % 2)))
	else:
		person_in(on, within, 0.8, 0.8)

static func steam(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var bag := _part(within, 0.36, 0.18, 0.28, 0.68)
	WfFoodLook.leaf_bag(on, bag, WfFoodLook.DEAD_LEAF if with_it else WfFoodLook.MOULD, 0.8 if with_it else 0.0, now_s)
	if not with_it:
		for i in 10:
			on.draw_circle(bag.position + bag.size * (Vector2(0.1, 0.3) + WfMachineLook.scattered(i) * Vector2(0.8, 0.6)), bag.size.x * 0.07, WfFoodLook.MOULD.darkened(0.3), true, -1.0, true)

static func dark_shelf(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	if not with_it:
		WfFoodLook.lamp(on, _part(within, 0.12, 0.08, 0.76, 0.05), 1.0)
	for i in 3:
		WfFoodLook.leaf_bag(on, _part(within, 0.14 + 0.26 * i, 0.24, 0.2, 0.54), WfFoodLook.DEAD_LEAF, 1.0, now_s)
	_note(on, within, "dark is enough" if with_it else "lamps for nothing")

static func fresh_air(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for i in 4:
		WfFoodLook.mushroom(on, _at(within, 0.16 + 0.13 * i, 0.86), within.size.y * (0.34 if with_it else 0.52), not with_it)
	WfMachineLook.fan(on, _at(within, 0.82, 0.5), minf(within.size.y * 0.26, within.size.x * 0.12), now_s if with_it else 0.0, WfMenuLook.INK if with_it else WfMenuLook.SHUT)
	for i in (2 if with_it else 7):
		WfMachineLook.co2(on, _at(within, 0.1 + 0.5 * WfMachineLook.scattered(i).x, 0.08 + 0.3 * WfMachineLook.scattered(i).y), _molecule_px(within))

static func glass_tubes(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	WfFoodLook.lamp(on, _part(within, 0.12, 0.06, 0.76, 0.05), 1.0)
	if with_it:
		for i in 4:
			on.draw_line(_at(within, 0.14, 0.28 + 0.17 * i), _at(within, 0.86, 0.28 + 0.17 * i), WfFoodLook.SALAD, within.size.y * 0.09, true)
	else:
		for i in 6:
			on.draw_rect(_part(within, 0.14, 0.22 + 0.11 * i, 0.72, 0.112), WfFoodLook.SALAD.lerp(WfMenuLook.SPACE, minf(i * 0.24, 0.92)))
		on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, 6, 2), _part(within, 0.14, 0.22, 0.72, 0.67))

static func closed_tank(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tank := _part(within, 0.3, 0.2, 0.4, 0.68)
	WfMachineLook.tank(on, tank, 0.0, WfMenuLook.EDGE)
	for i in 16:
		var at := tank.position + tank.size * (Vector2(0.12, 0.25) + WfMachineLook.scattered(i) * Vector2(0.76, 0.66)) + Vector2(sin(now_s + i), cos(now_s + i)) * 2.0
		var stray := not with_it and i % 3 != 0
		on.draw_circle(at, 5.0, WfFoodLook.MOULD.darkened(0.2) if stray else WfFoodLook.GRAIN, true, -1.0, true)
	if with_it:
		on.draw_line(tank.position + Vector2(-5.0, 0), tank.position + Vector2(tank.size.x + 5.0, 0), WfMenuLook.INK, 6.0, true)
	else:
		on.draw_line(tank.position, tank.position + Vector2(tank.size.x, 0), WfMenuLook.SPACE, 5.0)

static func stirrer(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tank := _part(within, 0.3, 0.16, 0.4, 0.72)
	WfMachineLook.tank(on, tank, 0.0, WfMenuLook.EDGE)
	if with_it:
		var middle := tank.get_center() + Vector2(0, tank.size.y * 0.2)
		var turns := cos(now_s * 3.0) * tank.size.x * 0.3 if not WfMachineLook.is_calm() else tank.size.x * 0.3
		on.draw_line(Vector2(middle.x, tank.position.y - 8.0), middle, WfMenuLook.INK, 3.0, true)
		on.draw_line(middle - Vector2(turns, 0), middle + Vector2(turns, 0), WfMenuLook.INK, 5.0, true)
	for i in 18:
		var place := WfMachineLook.scattered(i)
		var y := 0.1 + 0.8 * place.y if with_it else 0.95 - 0.13 * place.y
		on.draw_circle(tank.position + tank.size * Vector2(0.1 + 0.8 * place.x, y), 4.0, WfFoodLook.PROTEIN if with_it else WfFoodLook.PROTEIN.darkened(0.45), true, -1.0, true)

static func jars(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	for i in 3:
		var jar := _part(within, 0.14 + 0.26 * i, 0.26, 0.2, 0.56)
		var ink: Color = [WfFoodLook.SALAD, WfFoodLook.GRAIN, WfFoodLook.PROTEIN][i]
		if with_it:
			WfFoodLook.jar(on, jar, 0.8, ink)
		else:
			on.draw_circle(jar.get_center() + Vector2(0, jar.size.y * 0.3), jar.size.x * 0.42, ink.lerp(WfFoodLook.MOULD.darkened(0.4), 0.75), true, -1.0, true)

static func sealed_pack(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	for i in 3:
		var pack := _part(within, 0.16 + 0.25 * i, 0.24, 0.18, 0.56)
		on.draw_style_box(WfMenuLook.box([WfFoodLook.FRUIT, WfFoodLook.GRAIN, WfFoodLook.SALAD][i] if with_it else WfFoodLook.PALE.darkened(0.3), WfMenuLook.INK if with_it else WfMenuLook.WARNING, 4, 2), pack)
		if with_it:
			on.draw_line(pack.position + Vector2(2.0, 8.0), pack.position + Vector2(pack.size.x - 2.0, 8.0), WfMenuLook.INK, 2.0)
		else:
			for n in 6:
				on.draw_circle(pack.position + pack.size * WfMachineLook.scattered(n + i), 4.0, WfFoodLook.MOULD, true, -1.0, true)

static func oldest_first(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	for i in 4:
		var old := i if with_it else 3 - i
		WfFoodLook.crate(on, _part(within, 0.08 + 0.19 * i, 0.32, 0.16, 0.36), WfFoodLook.SALAD.lerp(WfFoodLook.PALE if with_it else WfMenuLook.WARNING, old / 3.0))
	WfMenuLook.flow(on, PackedVector2Array([_at(within, 0.84, 0.5), _at(within, 0.99, 0.5)]), WfFoodLook.GRAIN, true, now_s)
	_note(on, within, "old ones leave first" if with_it else "old ones stay behind")

static func four_rooms(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var count := 4 if with_it else 1
	var wide := 0.8 / count
	for i in count:
		var room := _part(within, 0.1 + wide * i, 0.2, wide - 0.03, 0.58)
		var lost := i == 0
		on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.WARNING if lost else WfMenuLook.EDGE, 6, 2), room)
		if lost:
			on.draw_line(room.position + room.size * 0.25, room.end - room.size * 0.25, WfMenuLook.WARNING, 3.0, true)
			on.draw_line(room.position + room.size * Vector2(0.75, 0.25), room.position + room.size * Vector2(0.25, 0.75), WfMenuLook.WARNING, 3.0, true)
		else:
			for n in 3:
				WfFoodLook.crate(on, Rect2(room.position + room.size * Vector2(0.14, 0.08 + 0.30 * n), room.size * Vector2(0.72, 0.25)))
	_note(on, within, "three are left" if with_it else "nothing is left")
