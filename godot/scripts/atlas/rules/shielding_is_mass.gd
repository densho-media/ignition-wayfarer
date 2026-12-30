extends WfAtlasRule

const RAYS := 9

enum {THIN, FOAM}

func _init() -> void:
	name = "Shielding is mass"
	says = "Radiation stops where it hits enough matter. The water under the berths is that matter."
	icon = "berths"
	room = "berths"
	ring = "RING_A"
	bay_deg = 0
	stands_at = "Prod_RA1_BRT_Berth_1"
	add_try("Make it thin", "minus", "Less water, less mass. More radiation comes through.")
	add_try("Use foam", "grain", "As thick as before, but almost nothing in it. It comes through.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var head := WfAtlasLook.unit(within) * 0.105
	var tall := within.size.y * (0.07 if tried == THIN else 0.26)
	var layer := Rect2(WfAtlasLook.at(within, 0.12, 0.76) - Vector2(0, tall), Vector2(within.size.x * 0.76, tall))
	var holds := tried == NO_TRY
	if tried == FOAM:
		WfAtlasLook.missing(on, layer, WfMenuLook.QUIET)
		for i in 26:
			on.draw_arc(layer.position + (Vector2(0.03, 0.12) + WfMachineLook.scattered(i) * Vector2(0.94, 0.76)) * layer.size, 5.0, 0.0, TAU, 14, WfMenuLook.QUIET, 1.0, true)
	else:
		WfAtlasLook.body(on, layer, WfMachineLook.WATER, 0.55)
	WfMachineLook.person(on, Vector2(within.get_center().x, layer.position.y - head * 3.0), head, 0.0 if holds else 0.9)
	for i in RAYS:
		var x := within.position.x + within.size.x * (0.18 + 0.64 * i / (RAYS - 1.0))
		var passes := i % 4 == 2 if holds else i % 4 != 0
		var ends_at := within.position.y if passes else layer.end.y - tall * (0.35 + 0.3 * WfMachineLook.scattered(i).x)
		on.draw_line(Vector2(x, within.end.y), Vector2(x, ends_at), Color(WfMenuLook.WARNING, 0.25), WfAtlasLook.RAY_WIDE_PX, true)
		var y := lerpf(within.end.y, ends_at, fposmod(seconds * 0.45 + WfMachineLook.scattered(i).y, 1.0))
		on.draw_line(Vector2(x, y), Vector2(x, minf(y + 12.0, within.end.y)), WfMenuLook.WARNING, WfAtlasLook.RAY_WIDE_PX * 1.4, true)
