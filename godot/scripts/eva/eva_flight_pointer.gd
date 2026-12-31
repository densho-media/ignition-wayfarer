class_name WfFlightPointer
extends WfTourPointer
## The exterior pointer: the tour pointer plus the velocity marker, a circle where the suit is drifting to (ship frame) with its speed and
## how fast the next waypoint comes closer. Display only.

const DRIFT_COLOR := Color(0.55, 0.95, 0.75)
const SHOWN_FROM_M_S := 0.03
const BELOW_THE_CARD_PX := 116.0

static var _explained := false

func _init() -> void:
	desktop_top_clear_px = BELOW_THE_CARD_PX

func _draw() -> void:
	text_box = Rect2()
	if host != null and (host.map_is_open() or host.opening.is_on()):
		return
	super._draw()
	if host == null or camera == null or host.active != "suit" or host.suit.held or WfInput.compact() and host.easy.flies(host.suit_ctl):
		return
	var v: Vector3 = host.suit.linear_velocity
	if v.length() < SHOWN_FROM_M_S:
		return
	var ahead := camera.global_position + v.normalized() * 100.0
	if camera.is_position_behind(ahead):
		return
	var at := camera.unproject_position(ahead)
	if WfInput.compact() and not WfInput.touch.marker_area().has_point(at):
		return
	if not _explained:
		_explained = true
		host.say("The green cross shows where you drift.")
	draw_arc(at, 9.0, 0.0, TAU, 24, DRIFT_COLOR, 2.0, true)
	for d in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP]:
		draw_line(at + d * 9.0, at + d * 16.0, DRIFT_COLOR, 2.0, true)
	if WfInput.compact():
		return
	var speed := "%.2f m/s" % v.length()
	var w: Dictionary = host.tour.waypoint()
	if not w.is_empty():
		var closing := v.dot((host.tour.waypoint_world(w) - host.suit.global_position).normalized())
		speed += " · closing %.2f" % closing
	_text(ThemeDB.fallback_font, at + Vector2(0, -26), speed, 14, DRIFT_COLOR)
