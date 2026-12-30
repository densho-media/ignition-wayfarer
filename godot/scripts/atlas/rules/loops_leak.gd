extends WfAtlasRule

const FALLS_S := 2.6

enum {TIGHT, CLEANED}

func _init() -> void:
	name = "Every loop leaks"
	says = "Water goes round and is drunk again and again. A little is lost on every lap."
	icon = "return"
	room = "water bay"
	ring = "RING_A"
	bay_deg = 195
	add_try("Close every valve", "shut", "Nobody drinks now, and the joints still seep.")
	add_try("Clean it twice", "filter", "Less is lost. Never nothing.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var radius := WfAtlasLook.unit(within) * 0.33
	var middle := WfAtlasLook.at(within, 0.5, 0.42)
	var half := Vector2(minf(radius * 1.7, within.size.x * 0.36), radius)
	WfMenuLook.flow(on, WfMenuLook.ellipse(middle, half), WfMachineLook.WATER, tried != TIGHT, seconds)
	var head := radius * 0.24
	on.draw_circle(middle + Vector2(half.x, 0), head * 2.2, WfMenuLook.SPACE, true, -1.0, true)
	WfMachineLook.person(on, middle + Vector2(half.x, -head * 0.7), head, 0.35 if tried == TIGHT else 0.0)
	var tank := WfAtlasLook.box_at(middle - Vector2(half.x, 0), head * 2.8, head * 4.4)
	on.draw_rect(tank, WfMenuLook.SPACE)
	WfMachineLook.tank(on, tank, 0.72, WfMenuLook.EDGE)
	for i in 2 if tried == CLEANED else 1:
		var filter := middle + Vector2((i - 0.5) * head * 3.4 if tried == CLEANED else 0.0, -half.y)
		WfAtlasLook.body(on, WfAtlasLook.box_at(filter, head * 2.2, head * 2.2), WfMenuLook.CHOSEN)
		WfMenuIcons.put(on, "filter", filter, head * 1.7, WfMenuLook.CHOSEN)
	var joint := middle + Vector2(0, half.y)
	on.draw_circle(joint, 5.0, WfMenuLook.WARNING, true, -1.0, true)
	var floor_y := within.end.y - 4.0
	var fallen := fposmod(seconds / FALLS_S + 0.45, 1.0)
	WfMachineLook.drop(on, joint.lerp(Vector2(joint.x, floor_y), fallen * fallen), radius * {NO_TRY: 0.10, TIGHT: 0.06, CLEANED: 0.05}[tried])
	on.draw_colored_polygon(WfMenuLook.ellipse(Vector2(joint.x, floor_y), Vector2(radius * {NO_TRY: 0.55, TIGHT: 0.35, CLEANED: 0.22}[tried], 4.0), 32).slice(0, 32), Color(WfMachineLook.WATER, 0.8))
