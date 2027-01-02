class_name WfShipStance
extends Control
## The drawn part of the ship's small picture at the helm: the plane of the orbits as a ring round the ship, the line that points up from it,
## the Sun and the goal where they stand, and an arrow where the bow looks. Seen like the solar map, slanted: right is right on both.

const ECLIPTIC_UPRIGHT := Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0))
const LOOKED_DOWN_RAD := 0.62
const SKY_RADIUS_M := 232.0
const SPAN_M := 530.0
const UP_M := 190.0
const EYE_AWAY_M := 1000.0
const RING_POINTS := 72
const PLANE := Color(0.45, 0.6, 0.75)
const NAME_PX := 12
const SMALL_NAME_PX := 10

var small := false
var heading: WfHeading
var _eye := Basis.IDENTITY

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func stand(eye: Camera3D) -> void:
	eye.transform = WfShipView.pose(Vector3.ZERO, 0.0, LOOKED_DOWN_RAD, EYE_AWAY_M)
	eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	eye.size = SPAN_M
	_eye = eye.transform.basis

func show_heading(now: WfHeading) -> void:
	heading = now
	queue_redraw()

func on_paper(ecliptic_m: Vector3) -> Vector2:
	var seen := _eye.inverse() * (ECLIPTIC_UPRIGHT * ecliptic_m)
	return size * 0.5 + Vector2(seen.x, -seen.y) * size.y / SPAN_M

func _draw() -> void:
	if heading == null:
		return
	var ring := PackedVector2Array()
	for i in RING_POINTS + 1:
		ring.append(on_paper(Vector3(cos(TAU * i / RING_POINTS), sin(TAU * i / RING_POINTS), 0.0) * SKY_RADIUS_M))
	draw_colored_polygon(ring.slice(0, RING_POINTS), Color(PLANE, 0.07))
	draw_polyline(ring, Color(PLANE, 0.55), 1.0, true)
	var top := on_paper(Vector3(0, 0, UP_M))
	_arrow(size * 0.5, top, Color(WfMenuLook.INK, 0.75))
	var taken: Array[Rect2] = []
	_name("Up", top + Vector2(0, -8), WfMenuLook.INK, taken)
	_arrow(on_paper(heading.bow * SKY_RADIUS_M * 0.8), on_paper(heading.bow * SKY_RADIUS_M), WfVoyageMap.SHIP_COLOR)
	var sun := _stem(heading.to_sun, WfVoyageMap.SUN_COLOR)
	draw_circle(sun, 2.5 if small else 3.5, WfVoyageMap.SUN_COLOR, true, -1.0, true)
	taken.append(Rect2(sun - Vector2(4, 4), Vector2(8, 8)))
	if heading.goal_name != "":
		var goal := _stem(heading.to_goal, WfVoyageMap.GOAL_COLOR)
		draw_arc(goal, 4.0 if small else 6.0, 0.0, TAU, 20, WfVoyageMap.GOAL_COLOR, 1.5, true)
		taken.append(Rect2(goal - Vector2(5, 5), Vector2(10, 10)))
		_name(heading.goal_name, goal, WfVoyageMap.GOAL_COLOR, taken)
	_name("Sun", sun, WfVoyageMap.SUN_COLOR, taken)

## The place of a direction on the sky round the ship, with the line that shows how far it stands over or under the plane.
func _stem(direction: Vector3, ink: Color) -> Vector2:
	var at := direction * SKY_RADIUS_M
	draw_line(on_paper(Vector3(at.x, at.y, 0.0)), on_paper(at), Color(ink, 0.5), 1.0, true)
	return on_paper(at)

func _arrow(from: Vector2, to: Vector2, ink: Color) -> void:
	draw_line(from, to, ink, 1.5, true)
	var along := (to - from).normalized() * (4.0 if small else 6.0)
	if along != Vector2.ZERO:
		draw_colored_polygon(PackedVector2Array([to + along * 0.6, to - along + along.orthogonal() * 0.7, to - along - along.orthogonal() * 0.7]), ink)

func _name(text: String, at: Vector2, ink: Color, taken: Array[Rect2]) -> void:
	var px := SMALL_NAME_PX if small else NAME_PX
	var wide := WfMenuLook.size_of(text, px)
	for away in [Vector2(0, 15), Vector2(0, -15), Vector2(wide.x * 0.5 + 10.0, 0), Vector2(-wide.x * 0.5 - 10.0, 0)]:
		var middle: Vector2 = at if text == "Up" else at + away
		middle.x = clampf(middle.x, wide.x * 0.5 + 2.0, size.x - wide.x * 0.5 - 2.0)
		var box := Rect2(middle - wide * 0.5, wide)
		if Rect2(Vector2.ZERO, size).encloses(box) and not taken.any(func(other): return other.intersects(box)):
			taken.append(box)
			WfMenuLook.write(self, text, middle, px, ink)
			return
