extends WfAtlasRule

const EMPTIES_IN_S := 9.0
const STANDS_AT := 0.35

enum {NOTHING, FASTER}

func _init() -> void:
	name = "Thrust costs mass"
	says = "To go forward, throw something back. Every engine throws mass away."
	icon = "ship"
	room = "navigation room"
	ring = "RING_B"
	bay_deg = 90
	add_try("Throw nothing", "pause", "Nothing goes back, so nothing goes forward.")
	add_try("Throw it faster", "speed", "Each kilogram pushes harder, so the tank lasts longer. It still empties.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var long := minf(within.size.x * 0.42, within.size.y * 1.1)
	var used := fposmod(seconds / EMPTIES_IN_S * (0.45 if tried == FASTER else 1.0) + STANDS_AT, 1.0) if tried != NOTHING else STANDS_AT
	var moved := within.size.x * 0.10 * used * (1.6 if tried == FASTER else 1.0) if tried != NOTHING else 0.0
	var middle := WfAtlasLook.at(within, 0.56, 0.36) + Vector2(moved, 0)
	WfAtlasLook.ship(on, middle, long, WfMenuLook.INK)
	var nozzle := middle - Vector2(long * 0.53, 0)
	if tried == NOTHING:
		WfAtlasLook.glow(on, nozzle, long * 0.10, WfMenuLook.SHUT)
	else:
		var count := 9 if tried == FASTER else 20
		for i in count:
			var spread := WfMachineLook.scattered(i).y - 0.5
			var to := Vector2(within.position.x, nozzle.y + spread * within.size.y * 0.32)
			var thrown := nozzle.lerp(to, WfMachineLook.under_way(i, count, seconds, 0.7 if tried == FASTER else 2.0))
			on.draw_line(thrown, thrown + Vector2(14.0 if tried == FASTER else 3.0, 0), WfAtlasLook.HOT, 3.4, true)
		WfAtlasLook.arrow(on, middle + Vector2(long * 0.52, 0), middle + Vector2(long * 0.70, 0), WfMachineLook.GOOD)
	var tank := WfAtlasLook.box_at(WfAtlasLook.at(within, 0.5, 0.84), within.size.x * 0.6, clampf(within.size.y * 0.13, 16.0, 30.0))
	var full := tank.grow(-3.0)
	full.size.x *= 1.0 - used
	on.draw_style_box(WfMenuLook.box(Color(WfAtlasLook.HOT, 0.75), Color.TRANSPARENT, 4, 0), full)
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, 7, 2), tank)
	WfMenuIcons.put(on, "tank", tank.position + Vector2(-16.0, tank.size.y * 0.5), 22.0, WfMenuLook.QUIET)
