class_name WfSenseRobocrat
## The Robocrat of the dock as a flat drawing, the same shapes as the one in the room: a round head with a dark face, a woven belt, two arms.

const SHELL := Color("d8ccb4")
const JOINT := Color("252a33")
const WEAVE := Color("a8442c")
const EYES := Color("8dffdc")

static func head(on: CanvasItem, middle: Vector2, px: float) -> void:
	for side in [-1.0, 1.0]:
		on.draw_circle(middle + Vector2(side * px * 1.0, 0), px * 0.26, WEAVE, true, -1.0, true)
	on.draw_style_box(WfMenuLook.box(SHELL, WfMenuLook.SPACE, int(px * 0.8), 1), Rect2(middle - Vector2(px, px * 1.1), Vector2(px * 2.0, px * 2.1)))
	on.draw_style_box(WfMenuLook.box(JOINT, WfMenuLook.SPACE, int(px * 0.3), 1), Rect2(middle - Vector2(px * 0.76, px * 0.42), Vector2(px * 1.52, px * 0.78)))
	for side in [-1.0, 1.0]:
		on.draw_circle(middle + Vector2(side * px * 0.38, -px * 0.03), px * 0.2, EYES, true, -1.0, true)

## Standing, `tall` px from its feet; the left arm (to the viewer's right) can hang apart from its shoulder.
static func body(on: CanvasItem, feet: Vector2, tall: float, arm_off: Vector2, arm_ink: Color) -> void:
	var u := tall / 19.0
	for side in [-1.0, 1.0]:
		_limb(on, feet + Vector2(side * 1.2, -8.8) * u, feet + Vector2(side * 1.25, -1.2) * u, u * 1.5, SHELL)
		on.draw_circle(feet + Vector2(side * 1.22, -5.2) * u, u * 0.72, JOINT, true, -1.0, true)
	on.draw_line(feet + Vector2(0, -11.0) * u, feet + Vector2(0, -9.0) * u, JOINT, u * 1.8)
	on.draw_style_box(WfMenuLook.box(SHELL, WfMenuLook.SPACE, int(u * 0.6), 1), Rect2(feet + Vector2(-1.9, -10.0) * u, Vector2(3.8, 1.6) * u))
	on.draw_style_box(WfMenuLook.box(SHELL, WfMenuLook.SPACE, int(u * 0.8), 1), Rect2(feet + Vector2(-2.3, -15.4) * u, Vector2(4.6, 4.4) * u))
	on.draw_rect(Rect2(feet + Vector2(-2.2, -12.0) * u, Vector2(4.4, 0.7) * u), WEAVE)
	_arm(on, feet + Vector2(-3.0, -14.6) * u, u, SHELL)
	on.draw_circle(feet + Vector2(3.0, -14.6) * u, u * 0.8, JOINT, true, -1.0, true)
	_arm(on, feet + Vector2(3.0, -14.6) * u + arm_off, u, arm_ink)
	on.draw_line(feet + Vector2(0, -16.4) * u, feet + Vector2(0, -15.2) * u, JOINT, u * 1.1)
	head(on, feet + Vector2(0, -17.6) * u, u * 1.35)

static func _arm(on: CanvasItem, shoulder: Vector2, u: float, ink: Color) -> void:
	_limb(on, shoulder + Vector2(0, 0.8) * u, shoulder + Vector2(0, 2.6) * u, u * 1.1, ink)
	on.draw_circle(shoulder + Vector2(0, 3.2) * u, u * 0.55, JOINT, true, -1.0, true)
	_limb(on, shoulder + Vector2(0, 3.8) * u, shoulder + Vector2(0, 5.6) * u, u * 1.0, ink)
	on.draw_style_box(WfMenuLook.box(JOINT, WfMenuLook.SPACE, int(u * 0.3), 1), Rect2(shoulder + Vector2(-0.5, 6.0) * u, Vector2(1.0, 1.3) * u))

static func _limb(on: CanvasItem, from: Vector2, to: Vector2, wide: float, ink: Color) -> void:
	on.draw_line(from, to, ink, wide, true)
	for end in [from, to]:
		on.draw_circle(end, wide * 0.5, ink, true, -1.0, true)
