class_name WfGymReasons
## What each thing in the gym adds, with and without it (WfReasonPicture). Schematic, no amounts.

static func _in(within: Rect2, x: float, y: float) -> Vector2:
	return within.position + within.size * Vector2(x, y)

static func _tall(within: Rect2) -> float:
	return minf(within.size.y * 0.66, within.size.x * 0.4)

static func ring_run(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tall := _tall(within) * 0.86
	var changes := [0.28, -0.16] if with_it else [0.0, 0.0]
	for i in 2:
		var x := 0.27 + 0.46 * i
		var foot := _in(within, x, 0.80)
		if with_it:
			WfGymRunner.deck(on, foot + Vector2(0, 4), within.size.x * 0.21, within.size.y * 0.05, now_s * 0.1, WfMenuLook.EDGE)
		else:
			on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 7, 2), Rect2(foot - Vector2(within.size.x * 0.16, 0), Vector2(within.size.x * 0.32, 12)))
		WfGymRunner.draw(on, foot, tall, 1.0 if i == 0 else -1.0, now_s, WfMenuLook.INK, 0.5 + changes[i])
		var pull: float = within.size.y * (0.22 + changes[i] * 0.45)
		var ink := WfMenuLook.CHOSEN if changes[i] > 0.0 else WfMenuLook.AIR if changes[i] < 0.0 else WfMenuLook.SHUT
		WfGymRunner.arrow(on, foot + Vector2(within.size.x * 0.15, -tall * 0.85), foot + Vector2(within.size.x * 0.15, -tall * 0.85 + pull), ink, 5.0)

static func belt(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tall := _tall(within)
	var foot := _in(within, 0.5, 0.86)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 7, 2), Rect2(foot - Vector2(within.size.x * 0.3, 0), Vector2(within.size.x * 0.6, 12)))
	var drifts := 0.0 if with_it else within.size.y * (0.10 + 0.05 * sin(now_s * 0.8))
	if with_it:
		for side in [-1.0, 1.0]:
			on.draw_line(foot + Vector2(0, -tall * 0.52), foot + Vector2(side * within.size.x * 0.24, 0), WfMenuLook.AIR, 3.0, true)
	WfGymRunner.draw(on, foot - Vector2(0, drifts), tall, 1.0, now_s, WfMenuLook.INK if with_it else WfMenuLook.WARNING)

static func flywheel(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var tall := _tall(within)
	var foot := _in(within, 0.3, 0.9)
	var pulled := 0.5 + 0.5 * sin(now_s * 2.2)
	WfGymRunner.draw(on, foot, tall, 0.0, now_s, WfMenuLook.INK, 0.5 + 0.8 * pulled)
	var hands := foot + Vector2(tall * (0.30 - 0.14 * pulled), -tall * 0.62)
	on.draw_line(foot + Vector2(0, -tall * 0.74), hands, WfMenuLook.INK, tall * 0.06, true)
	if with_it:
		var wheel := _in(within, 0.78, 0.58)
		var px := tall * 0.24
		on.draw_line(hands, wheel - Vector2(px * 0.4, 0), WfMenuLook.AIR, 3.0, true)
		on.draw_circle(wheel, px, WfMenuLook.RAISED, true, -1.0, true)
		on.draw_arc(wheel, px, 0.0, TAU, 48, WfMachineLook.GOOD, px * 0.22, true)
		for i in 3:
			on.draw_line(wheel, wheel + Vector2.from_angle(TAU * i / 3.0 + sin(now_s * 2.2) * 3.0) * px * 0.8, WfMachineLook.GOOD, 3.0, true)
		WfGymRunner.arrow(on, hands + Vector2(tall * 0.05, -16), hands + Vector2(tall * 0.42, -16), WfMenuLook.CHOSEN, 4.0)
	else:
		_dumbbell(on, hands + Vector2(tall * 0.12, 0), tall * 0.07, WfMenuLook.SHUT)
		WfMenuLook.write(on, "weighs nothing in free fall", _in(within, 0.62, 0.2), WfMenuLook.NOTE_PX, WfMenuLook.WARNING)

static func _dumbbell(on: CanvasItem, at: Vector2, px: float, ink: Color) -> void:
	on.draw_line(at - Vector2(px * 1.6, 0), at + Vector2(px * 1.6, 0), ink, 4.0, true)
	for side in [-1.0, 1.0]:
		on.draw_circle(at + Vector2(side * px * 1.6, 0), px, ink, true, -1.0, true)

static func latches(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := within.size.y * 0.075
	var rack := _in(within, 0.5, 0.80)
	on.draw_line(_in(within, 0.12, 0.80) + Vector2(0, px), _in(within, 0.88, 0.80) + Vector2(0, px), WfMenuLook.EDGE, 5.0, true)
	for i in 4:
		var stands := Vector2(within.position.x + within.size.x * (0.2 + 0.2 * i), rack.y)
		var spread := WfMachineLook.scattered(i + 3)
		var at := stands if with_it else within.position + within.size * (Vector2(0.15, 0.1) + spread * Vector2(0.7, 0.55)) + Vector2(sin(now_s * 0.7 + i), cos(now_s * 0.6 + i * 2)) * px
		on.draw_circle(at, px, WfMenuLook.CHOSEN if with_it else WfMenuLook.WARNING, true, -1.0, true)
		if with_it:
			on.draw_arc(at, px * 1.35, 0.15, PI - 0.15, 16, WfMenuLook.AIR, 4.0, true)
	if not with_it:
		WfMachineLook.person(on, _in(within, 0.5, 0.5), px * 1.1, 0.9)
