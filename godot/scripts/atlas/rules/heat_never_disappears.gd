extends WfAtlasRule

const SPECKS := 34
const FINS := 5

enum {SHUT, COOLER}

func _init() -> void:
	name = "Heat never disappears"
	says = "Everything that runs gives off heat. It has to be carried out and radiated into space."
	icon = "flame"
	room = "heat bay"
	ring = "RING_A"
	bay_deg = 165
	add_try("Shut the radiator", "shut", "The heat stays inside. It gets hotter and hotter.")
	add_try("Add a cooler", "cold", "It only moves the heat, and adds its own. More has to go out.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var room_box := WfAtlasLook.box_at(WfAtlasLook.at(within, 0.24, 0.5), within.size.x * 0.44, within.size.y * 0.74)
	var fins := WfAtlasLook.box_at(WfAtlasLook.at(within, 0.72, 0.5), within.size.x * 0.12, within.size.y * 0.74)
	var hot := 1.0 if tried == SHUT else 0.0
	WfAtlasLook.body(on, room_box, WfMenuLook.EDGE.lerp(WfMenuLook.WARNING, hot), 0.12 + 0.2 * hot)
	var head := WfAtlasLook.unit(within) * 0.10
	WfMachineLook.person(on, room_box.get_center() + Vector2(room_box.size.x * 0.2, room_box.size.y * 0.5 - head * 2.9), head, hot)
	var works := room_box.position + room_box.size * Vector2(0.28, 0.72)
	WfMenuIcons.put(on, "machines", works, head * 2.6, WfMenuLook.INK)
	for i in SPECKS if tried == SHUT else SPECKS / 4:
		var drift := Vector2(sin(seconds + i), cos(seconds * 0.8 + i)) * 3.0
		on.draw_circle(room_box.position + (Vector2(0.06, 0.06) + WfMachineLook.scattered(i) * 0.88) * room_box.size + drift, 3.0, WfAtlasLook.HOT, true, -1.0, true)
	var pipe := PackedVector2Array([Vector2(room_box.end.x, within.get_center().y), Vector2(fins.position.x, within.get_center().y)])
	WfMenuLook.flow(on, pipe, WfAtlasLook.HOT, tried != SHUT, seconds)
	if tried == COOLER:
		WfAtlasLook.body(on, WfAtlasLook.box_at((pipe[0] + pipe[1]) * 0.5, head * 3.0, head * 3.0), WfMenuLook.CHOSEN)
		WfMenuIcons.put(on, "cooler", (pipe[0] + pipe[1]) * 0.5, head * 2.2, WfMenuLook.CHOSEN)
	for i in FINS:
		var y := fins.position.y + fins.size.y * (i + 0.5) / FINS
		on.draw_line(Vector2(fins.position.x, y), Vector2(fins.end.x, y), WfMenuLook.SHUT if tried == SHUT else WfAtlasLook.HOT, maxf(fins.size.y * 0.07, 3.0), true)
		if tried != SHUT:
			var reach := (within.end.x - fins.end.x - 8.0) * (1.0 if tried == COOLER else 0.6)
			WfAtlasLook.arrow(on, Vector2(fins.end.x + 6.0, y), Vector2(fins.end.x + 6.0 + reach, y), Color(WfAtlasLook.HOT, 0.6 + 0.3 * sin(seconds * 2.0 + i)), 2.4)
	on.draw_line(Vector2(fins.position.x, fins.position.y), Vector2(fins.position.x, fins.end.y), WfMenuLook.EDGE, 3.0, true)
