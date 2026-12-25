class_name WfFlightPointer
extends WfTourPointer
## The exterior pointer: the tour pointer plus the velocity marker, a circle where the suit is drifting to (ship frame) with its speed and
## how fast the next waypoint comes closer. Display only.

const DRIFT_COLOR := Color(0.55, 0.95, 0.75)
const SHOWN_FROM_M_S := 0.03
const BELOW_THE_CARD_PX := 116.0

func _init() -> void:
	desktop_top_clear_px = BELOW_THE_CARD_PX

const RING_RADIUS_PX := 24.0
const RING_WIDTH_PX := 6.0
const RING_AT_HEIGHT := 0.36
const TURNING_WORDS := "Turning toward the next stop…"

func _draw() -> void:
	text_box = Rect2()
	if host != null and host.map_is_open():
		return
	super._draw()
	if host != null and host.tour != null and host.tour.turning():
		_draw_turn(host.tour.turned_fraction())
	if host == null or camera == null or host.active != "suit" or host.suit.held:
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
	var speed := "%.2f m/s" % v.length()
	var w: Dictionary = host.tour.waypoint()
	if not w.is_empty():
		var closing := v.dot((host.tour.waypoint_world(w) - host.suit.global_position).normalized())
		speed += " · closing %.2f" % closing
	draw_arc(at, 9.0, 0.0, TAU, 24, DRIFT_COLOR, 2.0, true)
	for d in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP]:
		draw_line(at + d * 9.0, at + d * 16.0, DRIFT_COLOR, 2.0, true)
	_text(ThemeDB.fallback_font, at + Vector2(0, -26), speed, 13 if WfInput.compact() else 14, DRIFT_COLOR)

## The turn toward the next stop as a ring that fills, so the pause before the flight explains itself.
func _draw_turn(done: float) -> void:
	var area := _marker_area(get_viewport_rect().size)
	var at := Vector2(area.get_center().x, maxf(area.position.y + area.size.y * RING_AT_HEIGHT, text_box.end.y + RING_RADIUS_PX + 2.0 * RING_WIDTH_PX))
	draw_circle(at, RING_RADIUS_PX + RING_WIDTH_PX, Color(0, 0, 0, 0.55))
	draw_arc(at, RING_RADIUS_PX, 0.0, TAU, 48, Color(1, 1, 1, 0.25), RING_WIDTH_PX, true)
	draw_arc(at, RING_RADIUS_PX, -PI * 0.5, -PI * 0.5 + TAU * maxf(done, 0.01), 48, COLOR, RING_WIDTH_PX, true)
	var font := ThemeDB.fallback_font
	var font_size := 15 if WfInput.compact() else 17
	var beside := Vector2(-RING_RADIUS_PX - 24.0 - font.get_string_size(TURNING_WORDS, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x * 0.5, 0)
	var is_low_screen := WfInput.compact() and area.size.x > area.size.y
	_text(font, at + (beside if is_low_screen else Vector2(0, RING_RADIUS_PX + 24.0)), TURNING_WORDS, font_size)
