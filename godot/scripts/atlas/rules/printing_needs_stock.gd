extends WfAtlasRule

const PRINTS_IN_S := 8.0
const STANDS_AT := 0.6
const LAYERS := 10

enum {EMPTY, TWO}

func _init() -> void:
	name = "Printers make no matter"
	says = "A printer gives stock a new shape. What goes into the part is missing from the spool."
	icon = "workshop"
	room = "fabrication bay"
	ring = "RING_B"
	bay_deg = 135
	add_try("Print without stock", "clear", "The printer runs. Nothing comes out.")
	add_try("Ask for two", "plus", "The spool is enough for one part. The second stays a wish.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var size := WfAtlasLook.unit(within) * 0.36
	var done := fposmod(seconds / PRINTS_IN_S + STANDS_AT, 1.0) if tried == NO_TRY else 0.0 if tried == EMPTY else 1.0
	var spool := WfAtlasLook.at(within, 0.2, 0.36)
	var left := 0.0 if tried == EMPTY else 1.0 - done
	on.draw_circle(spool, size * (0.22 + 0.30 * sqrt(left)), WfMenuLook.CHOSEN, true, -1.0, true)
	on.draw_arc(spool, size * 0.56, 0.0, TAU, 48, WfMenuLook.EDGE, 2.0, true)
	on.draw_circle(spool, size * 0.22, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(spool, size * 0.22, 0.0, TAU, 32, WfMenuLook.EDGE, 2.0, true)
	var bed_y := WfAtlasLook.at(within, 0.0, 0.86).y
	var parts := [WfAtlasLook.at(within, 0.62, 0.0).x] if tried != TWO else [WfAtlasLook.at(within, 0.50, 0.0).x, WfAtlasLook.at(within, 0.80, 0.0).x]
	on.draw_line(Vector2(WfAtlasLook.at(within, 0.36, 0.0).x, bed_y), Vector2(within.end.x, bed_y), WfMenuLook.EDGE, 4.0, true)
	for i in parts.size():
		var share := done if i == 0 else 0.0
		var whole := Rect2(parts[i] - size * 0.35, bed_y - size * 1.0 - 2.0, size * 0.7, size * 1.0)
		if share < 1.0:
			WfAtlasLook.missing(on, whole)
		for layer in int(share * LAYERS + 0.01):
			on.draw_rect(Rect2(whole.position.x, whole.end.y - whole.size.y * (layer + 1) / LAYERS + 1.0, whole.size.x, whole.size.y / LAYERS - 1.5), WfMenuLook.CHOSEN)
	var nozzle := Vector2(parts[-1] + sin(seconds * 3.0) * size * 0.3, bed_y - size * (1.0 if tried == TWO else done) - 8.0)
	if tried == TWO:
		nozzle.y = bed_y - 10.0
	on.draw_polyline(PackedVector2Array([spool + Vector2(size * 0.5, -size * 0.2), Vector2(nozzle.x, within.position.y + 6.0), nozzle - Vector2(0, 16.0)]), WfMenuLook.CHOSEN if left > 0.0 else WfMenuLook.LINE, 2.0, true)
	on.draw_colored_polygon(PackedVector2Array([nozzle, nozzle + Vector2(-9, -16), nozzle + Vector2(9, -16)]), WfMenuLook.INK)
