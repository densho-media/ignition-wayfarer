class_name WfQuietReasons
## What keeps a cabin quiet, each with and without it (WfReasonPicture). Schematic: where the shaking and the sound go, no amounts.

const SHAKES_HZ := 5.0
const CASE_INK := Color("8b95a3")

## A pump in its case. On soft feet it shakes and its floor does not; bolted down, both do.
static func pump(on: CanvasItem, middle: Vector2, px: float, soft: bool, now_s: float) -> void:
	var shake := Vector2(0, sin(now_s * TAU * SHAKES_HZ) * px * 0.05)
	var case := Rect2(middle - Vector2(px, px * 0.75) + shake, Vector2(2.0 * px, 1.5 * px))
	var floor_y := middle.y + px * (1.35 if soft else 0.8)
	if soft:
		for side in [-0.65, 0.65]:
			spring(on, Vector2(middle.x + side * px, case.end.y), Vector2(middle.x + side * px, floor_y), px * 0.16)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, CASE_INK, 7, 2), case)
	WfMachineLook.fan(on, case.get_center(), px * 0.52, now_s, WfMenuLook.CHOSEN)
	var floor_line := PackedVector2Array()
	for i in 25:
		var x := lerpf(-1.4, 1.4, i / 24.0)
		floor_line.append(Vector2(middle.x + x * px, floor_y + (0.0 if soft else sin(x * 9.0 + now_s * TAU * SHAKES_HZ) * px * 0.07)))
	on.draw_polyline(floor_line, WfMenuLook.EDGE if soft else WfMenuLook.WARNING, 3.0, true)

static func spring(on: CanvasItem, from: Vector2, to: Vector2, half: float) -> void:
	var across := (to - from).orthogonal().normalized() * half
	var turns := PackedVector2Array([from])
	for i in range(1, 8):
		turns.append(from.lerp(to, i / 8.0) + across * (1.0 if i % 2 == 1 else -1.0))
	turns.append(to)
	on.draw_polyline(turns, WfMenuLook.AIR, 2.0, true)

static func hum(on: CanvasItem, from: Vector2, to: Vector2, left_over: float, now_s: float, opening := 0.32) -> void:
	var way := from.distance_to(to)
	for i in 5:
		var gone := WfMachineLook.under_way(i, 5, now_s, 4.0)
		on.draw_arc(from, gone * way, (to - from).angle() - opening, (to - from).angle() + opening, 20, Color(WfMenuLook.CHOSEN, 0.9 * lerpf(1.0, left_over, gone)), 2.4, true)

static func _px(within: Rect2) -> float:
	return minf(within.size.y * 0.13, within.size.x * 0.07)

static func _in(within: Rect2, x: float, y: float) -> Vector2:
	return within.position + within.size * Vector2(x, y)

static func soft_mounts(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _px(within)
	pump(on, _in(within, 0.3, 0.5), px * 2.0, with_it, now_s)
	WfMachineLook.person(on, _in(within, 0.8, 0.45), px, 0.0 if with_it else 1.0)
	if not with_it:
		hum(on, _in(within, 0.3, 0.66), _in(within, 0.72, 0.62), 0.7, now_s, 0.2)

static func distance(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _px(within)
	var stands := _in(within, 0.12 if with_it else 0.5, 0.5)
	var ear := _in(within, 0.86, 0.45)
	hum(on, stands, ear - Vector2(px * 1.6, 0), 0.05 if with_it else 0.95, now_s)
	pump(on, stands, px * 1.3, true, now_s)
	WfMachineLook.person(on, ear, px, 0.0 if with_it else 1.0)
	if with_it:
		WfGymRunner.arrow(on, _in(within, 0.45, 0.88), _in(within, 0.12, 0.88), WfMenuLook.EDGE)
		WfGymRunner.arrow(on, _in(within, 0.45, 0.88), _in(within, 0.80, 0.88), WfMenuLook.EDGE)

static func sealed_door(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _px(within)
	var gap := 0.0 if with_it else within.size.y * 0.07
	var x := _in(within, 0.5, 0.0).x
	var floor_y := _in(within, 0.0, 0.92).y
	hum(on, _in(within, 0.04, 0.74), _in(within, 0.47, 0.74), 0.8, now_s, 0.3)
	if not with_it:
		hum(on, Vector2(x, floor_y - gap * 0.5), _in(within, 0.8, 0.62), 0.6, now_s, 0.3)
	on.draw_line(Vector2(x, within.position.y), Vector2(x, floor_y - gap - (5.0 if with_it else 0.0)), Color("a06a3c"), 10.0, true)
	if with_it:
		on.draw_circle(Vector2(x, floor_y - 5.0), 6.0, WfMenuLook.AIR, true, -1.0, true)
	on.draw_line(Vector2(within.position.x, floor_y), Vector2(within.end.x, floor_y), WfMenuLook.EDGE, 3.0, true)
	WfMachineLook.person(on, _in(within, 0.82, 0.42), px, 0.0 if with_it else 0.8)

static func lined_walls(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _px(within)
	var room := Rect2(_in(within, 0.12, 0.08), within.size * Vector2(0.76, 0.84))
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, Color("a06a3c") if with_it else WfMenuLook.EDGE, 10, 12 if with_it else 3), room)
	var corners := PackedVector2Array([Vector2(0.06, 0.55), Vector2(0.4, 0.06), Vector2(0.94, 0.5), Vector2(0.55, 0.94), Vector2(0.06, 0.4), Vector2(0.62, 0.06), Vector2(0.94, 0.75)])
	var bounces := 1 if with_it else corners.size() - 1
	for i in bounces:
		WfMenuLook.flow(on, PackedVector2Array([room.position + room.size * corners[i], room.position + room.size * corners[i + 1]]), Color(WfMenuLook.CHOSEN, 1.0 - 0.1 * i), true, now_s)
	WfMachineLook.person(on, _in(within, 0.5, 0.48), px, 0.0 if with_it else 0.8)

static func floating_bed(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := _px(within)
	var beat := absf(sin(now_s * 3.5))
	var shake := Vector2(0, 0.0 if with_it else beat * px * 0.28)
	var bed := Rect2(_in(within, 0.42, 0.62) + shake, Vector2(within.size.x * 0.5, px * 0.7))
	var floor_y := _in(within, 0.0, 0.94).y
	for x in [0.12, 0.88]:
		var foot := Vector2(bed.position.x + bed.size.x * x, bed.end.y)
		if with_it:
			spring(on, foot, Vector2(foot.x, floor_y), px * 0.25)
		else:
			on.draw_line(foot, Vector2(foot.x, floor_y), CASE_INK, 5.0, true)
	on.draw_style_box(WfMenuLook.box(Color("a06a3c"), Color.TRANSPARENT, 5, 0), bed)
	WfMachineLook.person(on, bed.position + Vector2(bed.size.x * 0.5, -px * 2.8), px, 0.0 if with_it else 0.9)
	on.draw_line(Vector2(within.position.x, floor_y), Vector2(within.end.x, floor_y), WfMenuLook.EDGE, 3.0, true)
	var step := _in(within, 0.16, 0.94)
	on.draw_style_box(WfMenuLook.box(CASE_INK, Color.TRANSPARENT, 5, 0), Rect2(step + Vector2(-px, -px * 0.7 - (1.0 - beat) * px), Vector2(px * 1.8, px * 0.7)))
	hum(on, step, Vector2(_in(within, 0.45, 0.0).x, floor_y), 0.5, now_s, 0.18)
