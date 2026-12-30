class_name WfGymRunner
## A running figure, side on. `ahead` 1 runs to the right, -1 to the left, 0 stands; `load` bends its knees (0.5 as standing in the ring).

const STEPS_S := 1.35
const LINE_SHARE := 0.075

static func draw(on: CanvasItem, foot: Vector2, tall: float, ahead: float, now_s: float, ink: Color, load := 0.5) -> void:
	var runs := ahead != 0.0
	var facing := signf(ahead) if runs else 1.0
	var turn := now_s * TAU * STEPS_S if runs else 0.0
	var line := tall * LINE_SHARE
	var flight := absf(sin(turn)) * tall * 0.06 * clampf(1.0 - load, 0.1, 1.0) if runs else 0.0
	var sink := tall * 0.10 * maxf(load - 0.4, 0.0)
	var hip := foot + Vector2(0, -tall * 0.49 - flight + sink)
	var chest := hip + Vector2(facing * tall * (0.07 if runs else 0.0), -tall * 0.30)
	for side in [0.0, PI]:
		var swing := sin(turn + side) if runs else (0.12 if side == 0.0 else -0.12)
		var shade := ink if side == 0.0 else ink.darkened(0.35)
		var knee := hip + Vector2(facing * swing * tall * 0.20, tall * 0.235)
		var lifted := maxf(cos(turn + side), 0.0) if runs else 0.0
		var heel := knee + Vector2(facing * (swing * 0.10 - 0.14 * lifted) * tall, tall * (0.245 - 0.10 * lifted))
		heel.y = minf(heel.y, foot.y - line * 0.4)
		_limb(on, [hip, knee, heel, heel + Vector2(facing * tall * 0.06, 0)], shade, line)
		var elbow := chest + Vector2(-facing * swing * tall * 0.12, tall * 0.14)
		_limb(on, [chest, elbow, elbow + Vector2(facing * tall * (0.12 if runs else 0.01), -tall * 0.05 if runs else tall * 0.13)], shade, line * 0.8)
	_limb(on, [hip, chest], ink, line * 1.9)
	on.draw_circle(chest + Vector2(facing * tall * 0.03, -tall * 0.115), tall * 0.075, ink, true, -1.0, true)

static func _limb(on: CanvasItem, joints: Array, ink: Color, wide: float) -> void:
	for i in joints.size() - 1:
		on.draw_line(joints[i], joints[i + 1], ink, wide, true)
	for joint in joints:
		on.draw_circle(joint, wide * 0.5, ink, true, -1.0, true)

## The deck under a runner, bent upwards as a ring's is: marks on it travel by.
static func deck(on: CanvasItem, middle: Vector2, half: float, rise: float, travelled: float, ink: Color) -> void:
	var line := PackedVector2Array()
	for i in 33:
		var x := i / 16.0 - 1.0
		line.append(middle + Vector2(x * half, -x * x * rise))
	on.draw_polyline(line, ink, 5.0, true)
	for i in 8:
		var x := fposmod(i / 8.0 + travelled, 1.0) * 2.0 - 1.0
		var at := middle + Vector2(x * half, -x * x * rise + 9.0)
		on.draw_line(at, at + Vector2(2.0 * x * rise / half, 1.0).normalized() * 9.0, Color(ink, 1.0 - absf(x)), 3.0, true)

static func arrow(on: CanvasItem, from: Vector2, to: Vector2, ink: Color, wide := 3.0) -> void:
	if from.distance_to(to) < 4.0:
		return
	on.draw_line(from, to, ink, wide, true)
	var back := (from - to).normalized() * (6.0 + wide)
	on.draw_polyline(PackedVector2Array([to + back.rotated(0.55), to, to + back.rotated(-0.55)]), ink, wide, true)
