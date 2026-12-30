extends WfAtlasRule

const SPOKES := 3

enum {STILL, ENGINE}

func _init() -> void:
	name = "Weight is earned"
	says = "Space gives no weight. The turning floor pushes you round, and that push is your weight."
	icon = "lap"
	room = "spin lab"
	ring = "RING_B"
	bay_deg = 75
	add_try("Stop the ring", "pause", "No push, no weight. Everything floats.")
	add_try("Fire the engine", "flame", "The aft wall pushes now, so the wall is your floor. That push costs mass.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var middle := within.get_center()
	var radius := WfAtlasLook.unit(within) * 0.46
	var head := radius * 0.15
	if tried == ENGINE:
		_draw_the_room_under_thrust(on, within, head, seconds)
		return
	on.draw_arc(middle, radius, 0.0, TAU, 96, WfMenuLook.EDGE, radius * 0.07, true)
	var turned := seconds / WfAtlasLook.TURN_S * TAU if tried == NO_TRY else 0.0
	for i in SPOKES:
		on.draw_line(middle, middle + Vector2.from_angle(turned + 0.5 + TAU * i / SPOKES) * radius, WfMenuLook.LINE, 3.0, true)
	if tried == STILL:
		WfAtlasLook.person_toward(on, middle + Vector2(radius * 0.12, radius * 0.20 + sin(seconds) * 4.0), head, Vector2.from_angle(-1.1 + sin(seconds * 0.4) * 0.2))
		on.draw_circle(middle + Vector2(-radius * 0.38, radius * 0.12 + cos(seconds * 0.8) * 4.0), head * 0.6, WfMenuLook.CHOSEN, true, -1.0, true)
		return
	WfMachineLook.person(on, middle + Vector2(0, radius * 0.95 - head * 2.75), head, 0.0)
	on.draw_circle(middle + Vector2(-radius * 0.42, radius * 0.78), head * 0.6, WfMenuLook.CHOSEN, true, -1.0, true)
	WfAtlasLook.arrow(on, middle + Vector2(radius * 0.30, radius * 0.86), middle + Vector2(radius * 0.30, radius * 0.40), WfMachineLook.GOOD)
	for side in [0.0, PI]:
		var from: float = side - 0.5
		on.draw_arc(middle, radius * 1.13, from, from + 0.8, 16, WfMenuLook.QUIET, 2.0, true)
		var tip := middle + Vector2.from_angle(from + 0.86) * radius * 1.13
		WfAtlasLook.arrow(on, middle + Vector2.from_angle(from + 0.76) * radius * 1.13, tip, WfMenuLook.QUIET, 2.0)

func _draw_the_room_under_thrust(on: CanvasItem, within: Rect2, head: float, seconds: float) -> void:
	var walls := WfAtlasLook.box_at(WfAtlasLook.at(within, 0.55, 0.5), within.size.x * 0.5, within.size.y * 0.72)
	WfAtlasLook.body(on, walls, WfMenuLook.EDGE)
	on.draw_line(walls.position, Vector2(walls.position.x, walls.end.y), WfMenuLook.CHOSEN, 6.0, true)
	WfAtlasLook.person_toward(on, Vector2(walls.position.x + 3.0 + head * 2.75, walls.get_center().y), head, Vector2.RIGHT)
	on.draw_circle(Vector2(walls.position.x + 3.0 + head * 0.6, walls.position.y + walls.size.y * 0.22), head * 0.6, WfMenuLook.CHOSEN, true, -1.0, true)
	WfAtlasLook.arrow(on, WfAtlasLook.at(within, 0.62, 0.5), WfAtlasLook.at(within, 0.76, 0.5), WfMachineLook.GOOD)
	for i in 12:
		var spread := WfMachineLook.scattered(i)
		var from := Vector2(walls.position.x - 6.0, walls.get_center().y + (spread.y - 0.5) * walls.size.y * 0.4)
		var to := Vector2(within.position.x, walls.get_center().y + (spread.y - 0.5) * walls.size.y)
		on.draw_circle(from.lerp(to, WfMachineLook.under_way(i, 12, seconds, 1.4)), 2.6, WfAtlasLook.HOT, true, -1.0, true)
