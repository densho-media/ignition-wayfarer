extends WfAtlasRule

const TRIP_S := 6.0
const STANDS_AT := 0.55                  # of the way, for who asked for less motion
const SHIP_SHARE := 0.35                 # of the light's speed, drawn

enum {BRIGHTER, FROM_A_FAST_SHIP}

func _init() -> void:
	name = "Nothing outruns light"
	says = "Light has one speed. A message takes its time, whoever sends it."
	icon = "light"
	room = "signal room"
	ring = "RING_B"
	bay_deg = 30
	add_try("Send it brighter", "plus", "Brighter, not faster. Both arrive together.")
	add_try("Send it from a fast ship", "speed", "The ship rushes on. Its light keeps the same speed.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var share := fposmod(seconds / TRIP_S + STANDS_AT, 1.0)
	var lanes := [0.5] if tried == NO_TRY else [0.27, 0.73]
	var size := WfAtlasLook.unit(within) * 0.12
	var fronts := []
	for i in lanes.size():
		var is_tried := i == 1
		var from := WfAtlasLook.at(within, 0.16, lanes[i])
		var to := WfAtlasLook.at(within, 0.86, lanes[i])
		var pulse := from.lerp(to, share)
		on.draw_dashed_line(from, to, WfMenuLook.LINE, 1.5, 6.0, true, true)
		var ship_at := from.lerp(to, share * SHIP_SHARE) if is_tried and tried == FROM_A_FAST_SHIP else from
		WfAtlasLook.ship(on, ship_at - Vector2(size * 1.0, 0), size * 2.0, WfMenuLook.INK)
		WfAtlasLook.glow(on, pulse, size * (1.5 if is_tried and tried == BRIGHTER else 0.75), WfMenuLook.SUN)
		on.draw_circle(to + Vector2(size * 0.7, 0), size * 0.6, Color("4f86c6"), true, -1.0, true)
		on.draw_arc(to + Vector2(size * 0.7, 0), size * 0.6, 0.0, TAU, 32, WfMenuLook.AIR, 1.5, true)
		fronts.append(pulse)
	if fronts.size() > 1:
		on.draw_dashed_line(fronts[0], fronts[1], WfMenuLook.CHOSEN, 1.6, 5.0, true, true)
