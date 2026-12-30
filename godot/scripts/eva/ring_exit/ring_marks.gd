class_name WfRingMarks
extends Control
## The signs in the picture of somebody who let go: where they are, where the place they held has gone, and the edge of the Bow Shield's shadow.

const BODY_PX := 11.0
const PLACE_PX := 7.0
const CORNERS := 96
const DASH_PX := 9.0

var mode: WfRingExit

func _draw() -> void:
	if mode.flight == null:
		return
	var cam: Camera3D = mode.ops.cam
	var x: float = mode.flight.from.x
	var r := float(mode.spec["let_go"]["shadow_r_m"])
	var edge := PackedVector2Array()
	for i in CORNERS + 1:
		var a := TAU * i / CORNERS
		edge.append(cam.unproject_position(Vector3(x, r * sin(a), -r * cos(a))))
	WfMenuLook.dashes(self, edge, Color(WfMenuLook.SUN, 0.55), 1.4, DASH_PX)
	var held := cam.unproject_position(mode.the_place_now())
	draw_circle(held, PLACE_PX, WfRingGear.RAIL, false, 2.0, true)
	WfMenuLook.write(self, "ring", held + Vector2(0, PLACE_PX + 9.0), WfMenuLook.NOTE_PX, WfRingGear.RAIL)
	var you := cam.unproject_position(mode.flight.place(mode.flight.t))
	draw_circle(you, BODY_PX, WfMenuLook.INK, false, 2.0, true)
	WfMenuLook.write(self, "you", you - Vector2(0, BODY_PX + 9.0), WfMenuLook.NOTE_PX, WfMenuLook.INK)
