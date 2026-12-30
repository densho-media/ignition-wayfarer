extends WfAtlasRule

enum {TOOL, ROBOCRAT}

func _init() -> void:
	name = "A Robocrat is a person"
	says = "AI is a tool: you use it. A Robocrat is a person: you ask."
	icon = "voice"
	room = "Robocrat dock"
	ring = "RING_B"
	bay_deg = 15
	add_try("Order the tool", "machines", "It does as it is told. It wants nothing.")
	add_try("Order the Robocrat", "people", "They may say no, as any person may.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var size := WfAtlasLook.unit(within) * 0.36
	var tool_at := WfAtlasLook.at(within, 0.26, 0.56)
	var robocrat := WfAtlasLook.at(within, 0.72, 0.56)
	WfAtlasLook.body(on, WfAtlasLook.box_at(tool_at, size * 1.1, size * 1.1), WfMenuLook.CHOSEN if tried == TOOL else WfMenuLook.EDGE)
	on.draw_set_transform(tool_at, seconds * 1.5 if tried == TOOL else 0.0)
	WfMenuIcons.put(on, "machines", Vector2.ZERO, size * 0.8, WfMenuLook.CHOSEN if tried == TOOL else WfMenuLook.QUIET)
	on.draw_set_transform(Vector2.ZERO)
	_draw_the_robocrat(on, robocrat, size, WfMenuLook.CHOSEN if tried == ROBOCRAT else WfMachineLook.GOOD)
	WfAtlasLook.name_under(on, "AI", tool_at + Vector2(0, size * 0.95))
	WfAtlasLook.name_under(on, "Robocrat", robocrat + Vector2(0, size * 0.95))
	if tried != NO_TRY:
		var to := tool_at if tried == TOOL else robocrat
		WfAtlasLook.arrow(on, to - Vector2(0, size * 1.45), to - Vector2(0, size * 0.72), WfMenuLook.CHOSEN)
	if tried == ROBOCRAT:
		var bubble := WfAtlasLook.box_at(robocrat - Vector2(size * 0.95, size * 1.05), size * 0.9, size * 0.5)
		WfAtlasLook.body(on, bubble, WfMenuLook.INK)
		on.draw_line(bubble.end - Vector2(6, 4), robocrat - Vector2(size * 0.42, size * 0.35), WfMenuLook.INK, 2.0, true)
		WfMenuLook.write(on, "No.", bubble.get_center(), int(clampf(size * 0.28, 12.0, 24.0)), WfMenuLook.INK, 0)

func _draw_the_robocrat(on: CanvasItem, middle: Vector2, size: float, ink: Color) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, ink, int(size * 0.3), 3), WfAtlasLook.box_at(middle, size * 0.95, size))
	for side in [-1.0, 1.0]:
		on.draw_circle(middle + Vector2(side * size * 0.2, -size * 0.1), size * 0.08, ink, true, -1.0, true)
		on.draw_line(middle + Vector2(side * size * 0.48, -size * 0.12), middle + Vector2(side * size * 0.58, -size * 0.12), ink, 4.0, true)
	on.draw_arc(middle + Vector2(0, size * 0.08), size * 0.2, 0.35, PI - 0.35, 14, ink, 3.0, true)
