class_name WfRefugeReasons
## Why each part of the refuge's machines is there (WfReasonPicture), with it and without it. Schematic: what happens, no amounts.

const TRIP_S := 4.0
const CELLS := 4

static func _in(within: Rect2, x: float, y: float) -> Vector2:
	return within.position + within.size * Vector2(x, y)

static func _box(within: Rect2, x: float, y: float, wide: float, tall: float) -> Rect2:
	return Rect2(_in(within, x, y), within.size * Vector2(wide, tall))

static func _px(within: Rect2) -> float:
	return clampf(minf(within.size.x * 0.018, within.size.y * 0.04), 4.0, 8.0)

static func _icon_px(within: Rect2) -> float:
	return minf(within.size.y * 0.34, within.size.x * 0.2)

static func water(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var wall := _box(within, 0.34, 0.06, 0.24, 0.88)
	if with_it:
		on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.WATER, 0.5), WfMachineLook.WATER, 8, 2), wall)
	else:
		WfAirReasons.box_in(on, within, 0.46, 0.24, false)
	WfAirReasons.person_in(on, within, 0.82, 0.0 if with_it else 1.0)
	for i in 14:
		var spread := WfMachineLook.scattered(i)
		var ends := 0.36 + 0.2 * spread.x if with_it else 0.96
		var along := minf(0.02 + WfMachineLook.under_way(i, 14, now_s, TRIP_S), ends)
		WfRefugeLook.particle(on, _in(within, along, 0.1 + 0.8 * spread.y), Vector2.RIGHT, _px(within) * 0.5)

static func cells(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var wall := _box(within, 0.18, 0.08, 0.34, 0.84)
	var leaks_at := 2
	if with_it:
		for i in CELLS:
			var cell := Rect2(wall.position + Vector2(0, wall.size.y / CELLS * i), Vector2(wall.size.x, wall.size.y / CELLS - 4.0))
			WfMachineLook.tank(on, cell, 0.0 if i == leaks_at else 1.0, WfMenuLook.WARNING if i == leaks_at else WfMachineLook.WATER)
	else:
		WfMachineLook.tank(on, wall, 0.0, WfMenuLook.WARNING)
	var hole := Vector2(wall.end.x, wall.position.y + wall.size.y * (leaks_at + 0.45) / CELLS)
	for i in 5:
		WfMachineLook.drop(on, hole + Vector2(within.size.x * 0.4 * WfMachineLook.under_way(i, 5, now_s, TRIP_S), (i - 2) * 5.0), _px(within))

static func cold(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_draw_a_warm_room(on, within, with_it, 0.0 if with_it else 1.0, now_s)

static func _draw_a_warm_room(on: CanvasItem, within: Rect2, takes_it_up: bool, wall_heat: float, now_s: float) -> Rect2:
	var wall := _box(within, 0.66, 0.06, 0.3, 0.88)
	var ink := WfMenuLook.COOLANT.lerp(WfMenuLook.WARNING, wall_heat)
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.45), ink, 8, 2), wall)
	var mouth := WfAirReasons.person_in(on, within, 0.22, 0.0 if takes_it_up else 1.0)
	for i in 12:
		var spread := WfMachineLook.scattered(i)
		var along := WfMachineLook.under_way(i, 12, now_s, TRIP_S)
		var gathers := _in(within, 0.04 + 0.56 * spread.x, 0.08 + 0.84 * spread.y) + Vector2(sin(now_s + i), cos(now_s + i)) * 3.0
		var goes := mouth.lerp(Vector2(wall.position.x + wall.size.x * 0.3, _in(within, 0, 0.12 + 0.76 * spread.y).y), along)
		WfMachineLook.warmth(on, goes if takes_it_up else gathers, _px(within) * 0.7, 0.9)
	return wall

static func pump(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var wall := _draw_a_warm_room(on, within, with_it, 0.0, now_s)
	if with_it:
		var ring := wall.grow(-wall.size.x * 0.2)
		var way := PackedVector2Array([ring.position, ring.position + Vector2(ring.size.x, 0), ring.end, ring.position + Vector2(0, ring.size.y), ring.position])
		WfMenuLook.flow(on, way, WfMenuLook.INK, true, now_s)
		WfMenuIcons.put(on, "pump", wall.get_center(), minf(wall.size.x, wall.size.y) * 0.45, WfMenuLook.INK)
	else:
		var hot := WfMenuLook.WARNING
		on.draw_style_box(WfMenuLook.box(Color(hot, 0.8), hot, 6, 1), Rect2(wall.position, Vector2(wall.size.x * 0.22, wall.size.y)))

static func cartridge(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var can := WfAirReasons.box_in(on, within, 0.44, 0.22, with_it)
	var mouth := WfAirReasons.person_in(on, within, 0.86, 0.0 if with_it else 1.0)
	if with_it:
		for i in 30:
			on.draw_circle(can.position + can.size * (Vector2(0.1, 0.08) + WfMachineLook.scattered(i) * Vector2(0.8, 0.84)), _px(within) * 0.8, WfMachineLook.HYDROGEN, true, -1.0, true)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(can.end.x + 6.0, within.get_center().y), Vector2(mouth.x - within.size.x * 0.12, within.get_center().y)]), WfMenuLook.AIR, true, now_s)
	for i in 8:
		var spread := WfMachineLook.scattered(i)
		var from := _in(within, 0.02, 0.28 + 0.46 * spread.y)
		var to := can.position + can.size * spread if with_it else mouth + Vector2(-within.size.x * 0.12, (spread.y - 0.5) * within.size.y * 0.5)
		WfMachineLook.co2(on, from.lerp(to, minf(WfMachineLook.under_way(i, 8, now_s, TRIP_S) * (1.6 if with_it else 1.0), 1.0)), _px(within))

static func bottles(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var mouth := WfAirReasons.person_in(on, within, 0.82, 0.0 if with_it else 1.0)
	for i in 3:
		var body := _box(within, 0.06 + 0.11 * i, 0.3, 0.085, 0.56)
		if with_it:
			on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.OXYGEN, 0.5), WfMachineLook.OXYGEN, 9, 2), body)
			on.draw_line(Vector2(body.get_center().x, body.position.y), Vector2(body.get_center().x, body.position.y - within.size.y * 0.1), WfMachineLook.OXYGEN, 3.0, true)
	if not with_it:
		WfAirReasons.box_in(on, within, 0.21, 0.3, false)
		return
	for i in 5:
		WfMachineLook.oxygen(on, _in(within, 0.3, 0.2).lerp(mouth - Vector2(within.size.x * 0.12, 0), WfMachineLook.under_way(i, 5, now_s, TRIP_S)), _px(within))

static func nozzle(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var mouth := WfAirReasons.person_in(on, within, 0.5, 0.0 if with_it else 1.0)
	if with_it:
		var tip := _in(within, 0.14, 0.24)
		on.draw_line(_in(within, 0.02, 0.24), tip, WfMenuLook.EDGE, 9.0, true)
		for lane in [-0.08, 0.0, 0.08]:
			WfMenuLook.flow(on, PackedVector2Array([tip, mouth + Vector2(-within.size.x * 0.1, lane * within.size.y), _in(within, 0.96, 0.7 + lane)]), WfMenuLook.AIR, true, now_s)
	for i in 9:
		var spread := WfMachineLook.scattered(i) - Vector2.ONE * 0.5
		var hangs := mouth + spread * Vector2(within.size.x * 0.34, within.size.y * 0.6) + Vector2(sin(now_s + i), cos(now_s * 0.8 + i)) * 3.0
		var goes := mouth.lerp(_in(within, 0.98, 0.7 + spread.y * 0.3), WfMachineLook.under_way(i, 9, now_s, TRIP_S))
		WfMachineLook.co2(on, goes if with_it else hangs, _px(within) * 0.9)

static func two_stores(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var broken := _box(within, 0.06, 0.12, 0.26, 0.34)
	WfMachineLook.tank(on, broken, 0.7, WfMenuLook.WARNING, WfMenuLook.SHUT)
	WfMenuIcons.put(on, "close", broken.get_center(), _icon_px(within) * 0.7, WfMenuLook.WARNING)
	var fan := _in(within, 0.78, 0.5)
	if with_it:
		var whole := _box(within, 0.06, 0.54, 0.26, 0.34)
		WfMachineLook.tank(on, whole, 0.7, WfMenuLook.EDGE, WfMenuLook.CHOSEN)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(whole.end.x, whole.get_center().y), Vector2(fan.x, whole.get_center().y), fan]), WfMenuLook.CHOSEN, true, now_s)
	WfMachineLook.fan(on, fan, _icon_px(within) * 0.7, now_s if with_it else 0.0, WfMenuLook.INK if with_it else WfMenuLook.WARNING)

static func switches(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var store := _box(within, 0.06, 0.14, 0.2, 0.72)
	WfMachineLook.tank(on, store, 0.7 if with_it else 0.12, WfMenuLook.EDGE if with_it else WfMenuLook.WARNING, WfMenuLook.CHOSEN)
	var hangs_on := ["fan", "voice", "flame"]
	for i in hangs_on.size():
		var at := _in(within, 0.8, 0.18 + 0.32 * i)
		var runs := i == 0 or not with_it
		WfMenuLook.flow(on, PackedVector2Array([Vector2(store.end.x, at.y), at - Vector2(_icon_px(within) * 0.6, 0)]), WfMenuLook.CHOSEN, runs, now_s)
		WfMenuIcons.put(on, hangs_on[i], at, _icon_px(within) * 0.8, WfMenuLook.CHOSEN if runs else WfMenuLook.SHUT)

static func air_watch(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	WfAirReasons.person_in(on, within, 0.3, 0.1 if with_it else 1.0)
	for i in 3:
		WfMachineLook.oxygen(on, _in(within, 0.12 + 0.18 * i, 0.16), _px(within))
	if with_it:
		_ring_out(on, _in(within, 0.76, 0.5), _icon_px(within), now_s, "alert")

static func _ring_out(on: CanvasItem, at: Vector2, px: float, now_s: float, icon: String) -> void:
	for i in 2:
		var out := fposmod(now_s * 0.6 + i * 0.5, 1.0)
		on.draw_arc(at, px * (0.6 + 0.6 * out), 0.0, TAU, 40, Color(WfMenuLook.CHOSEN, 1.0 - out), 2.0, true)
	WfMenuIcons.put(on, icon, at, px, WfMenuLook.CHOSEN)

static func _sun(on: CanvasItem, within: Rect2) -> Vector2:
	var at := _in(within, 0.1, 0.5)
	on.draw_circle(at, _icon_px(within) * 0.42, WfMenuLook.SUN, true, -1.0, true)
	return at

static func _swarm(on: CanvasItem, within: Rect2, from: float, to: float, now_s: float) -> void:
	for i in 9:
		var along := lerpf(from, to, WfMachineLook.under_way(i, 9, now_s, TRIP_S))
		WfRefugeLook.particle(on, _in(within, along, 0.2 + 0.6 * WfMachineLook.scattered(i).y), Vector2.RIGHT, _px(within) * 0.5)

static func xray_eye(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var sun := _sun(on, within)
	if with_it:
		var eye := _in(within, 0.62, 0.3)
		WfMachineLook.ray(on, sun, eye - Vector2(_icon_px(within) * 0.5, 0), now_s, WfMenuLook.SUN)
		WfMenuIcons.put(on, "look", eye, _icon_px(within), WfMenuLook.SUN)
		_swarm(on, within, 0.16, 0.34, now_s)
	else:
		_swarm(on, within, 0.16, 0.96, now_s)
	WfAirReasons.person_in(on, within, 0.84, 0.0 if with_it else 1.0)

static func alarm(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	if with_it:
		_ring_out(on, _in(within, 0.2, 0.4), _icon_px(within) * 0.8, now_s, "sound")
	for i in 3:
		WfAirReasons.person_in(on, within, 0.44 + 0.21 * i, 0.0 if with_it else 1.0)
	if not with_it:
		_swarm(on, within, 0.02, 0.96, now_s)

static func counter(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var dial := _in(within, 0.24, 0.5)
	if with_it:
		WfMenuIcons.put(on, "inspect", dial, _icon_px(within), WfRefugeLook.PARTICLE)
		WfMenuLook.write(on, "none left", dial + Vector2(0, _icon_px(within) * 0.7), WfMenuLook.NAME_PX, WfMachineLook.GOOD)
	else:
		_swarm(on, within, 0.02, 0.96, now_s)
	var door := _box(within, 0.52, 0.08, 0.05, 0.84)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMachineLook.GOOD if with_it else WfMenuLook.WARNING, 5, 2), door if not with_it else Rect2(door.position, Vector2(door.size.x, door.size.y * 0.25)))
	WfAirReasons.person_in(on, within, 0.78, 0.0 if with_it else 1.0)

static func dose_meter(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var got := [0.25, 0.9]
	for i in 2:
		var x := 0.26 + 0.48 * i
		WfAirReasons.person_in(on, within, x, got[i] if with_it else 0.5)
		if with_it:
			var bar := _box(within, x - 0.14, 0.1, 0.28, 0.08)
			on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 5, 1), bar)
			on.draw_style_box(WfMenuLook.box(WfMachineLook.GOOD if i == 0 else WfMenuLook.WARNING, Color.TRANSPARENT, 5, 0), Rect2(bar.position, Vector2(bar.size.x * got[i], bar.size.y)))
		else:
			WfMenuLook.write(on, "?", _in(within, x, 0.14), WfMenuLook.TITLE_PX, WfMenuLook.WARNING)
