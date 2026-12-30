extends WfAtlasRule

const SENSORS := [0.5, 0.2, 0.35, 0.65, 0.8]

enum {MORE, SOMEONE}

func _init() -> void:
	name = "Sensing is not repairing"
	says = "The ship feels a leak at once. Feeling it does not close it."
	icon = "ear"
	room = "ship brain"
	ring = "RING_B"
	bay_deg = 45
	add_try("Add more sensors", "plus", "More alarms, the same leak.")
	add_try("Send someone", "hands", "Hands and a clamp close it. Now the sensor is quiet.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var size := WfAtlasLook.unit(within) * 0.1
	var y := WfAtlasLook.at(within, 0.0, 0.46).y
	var pipe := Rect2(within.position.x, y - size * 0.6, within.size.x, size * 1.2)
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.WATER, 0.45), WfMenuLook.EDGE, 6, 2), pipe)
	var crack := Vector2(within.get_center().x, pipe.end.y)
	var is_closed := tried == SOMEONE
	var lamp := WfMachineLook.GOOD if is_closed else WfMenuLook.WARNING
	for i in SENSORS.size() if tried == MORE else 1:
		var x: float = within.position.x + within.size.x * SENSORS[i]
		on.draw_line(Vector2(x, pipe.position.y), Vector2(x, pipe.position.y - size * 0.9), WfMenuLook.EDGE, 3.0, true)
		var pulses := 1.0 if is_closed else 0.75 + 0.25 * sin(seconds * 5.0)
		WfAtlasLook.glow(on, Vector2(x, pipe.position.y - size * 1.8), size * 1.5 * pulses, lamp)
	if is_closed:
		WfAtlasLook.body(on, WfAtlasLook.box_at(Vector2(crack.x, y), size * 1.4, size * 1.9), WfMenuLook.CHOSEN)
		WfMachineLook.person(on, Vector2(crack.x + size * 4.2, crack.y + size * 1.5), size * 1.0, 0.0)
		on.draw_line(Vector2(crack.x + size * 3.0, crack.y + size * 3.3), crack + Vector2(size * 0.7, 0), WfMachineLook.GOOD, 4.0, true)
		return
	on.draw_polyline(PackedVector2Array([crack + Vector2(-size * 0.5, -size), crack + Vector2(size * 0.15, -size * 0.55), crack + Vector2(-size * 0.15, -size * 0.3), crack]), WfMenuLook.WARNING, 2.6, true)
	for i in 5:
		var fallen := WfMachineLook.under_way(i, 5, seconds, 1.8)
		WfMachineLook.drop(on, crack + Vector2((WfMachineLook.scattered(i).x - 0.5) * size, size * 0.8 + fallen * fallen * (within.end.y - crack.y - size * 1.4)), size * 0.28)
