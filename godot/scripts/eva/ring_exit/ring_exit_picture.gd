class_name WfRingExitPicture
extends WfAxisPicture
## The way out of a turning ring as one line: from the rim over the roof and the spoke to the still hub, then along the still rail to the main
## airlock. The wedge over the ring's part is the weight there. Distances from the hub to the rim are true, the rest is drawn short.

const HUB_AT := 0.62
const RIM_AT := 0.05
const AIRLOCK_AT := 0.95

var rim_r_m := 1.0
var roof_r_m := 1.0
var radii := {}

func _init(let_go: Dictionary) -> void:
	rim_r_m = float(let_go["rim_r_m"])
	roof_r_m = float(let_go["roof_r_m"])
	for place in let_go["places"]:
		radii[place["id"]] = float(place["r_m"])

func along(r_m: float) -> float:
	return HUB_AT - (HUB_AT - RIM_AT) * r_m / rim_r_m

func spot_at(name: String) -> Vector2:
	match name:
		"HATCH":
			return Vector2(along(roof_r_m), 0.16)
		"AIRLOCK":
			return Vector2(AIRLOCK_AT, 0.16)
	return Vector2(along(radii.get(name, 0.0)), -0.16)

func draw_scene(on: CanvasItem) -> void:
	var wedge := PackedVector2Array([on_screen(Vector2(along(rim_r_m), 0.0)), on_screen(Vector2(along(rim_r_m), 0.62)), on_screen(Vector2(HUB_AT, 0.0))])
	on.draw_colored_polygon(wedge, Color(WfMenuLook.CHOSEN, 0.20))
	on.draw_line(wedge[1], wedge[2], Color(WfMenuLook.CHOSEN, 0.7), 1.5, true)
	WfMenuLook.write(on, "weight", on_screen(Vector2(0.0, 0.3) if upright else Vector2(along(rim_r_m * 0.72), 0.13)), WfMenuLook.NOTE_PX, WfMenuLook.CHOSEN)
	for r in [roof_r_m, rim_r_m]:
		on.draw_line(on_screen(Vector2(along(r), 0.62)), on_screen(Vector2(along(r), -0.62)), WfMenuLook.EDGE, 3.0, true)
	on.draw_line(on_screen(Vector2(along(roof_r_m), 0.0)), on_screen(Vector2(HUB_AT, 0.0)), WfRingGear.RAIL, 3.0, true)
	on.draw_line(on_screen(Vector2(HUB_AT, 0.0)), on_screen(Vector2(AIRLOCK_AT, 0.0)), WfRingGear.STILL_RAIL, 3.0, true)
	var hub := on_screen(Vector2(HUB_AT, 0.0))
	on.draw_circle(hub, 7.0, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(hub, 7.0, 0.0, TAU, 28, WfRingGear.STILL_RAIL, 2.0, true)
