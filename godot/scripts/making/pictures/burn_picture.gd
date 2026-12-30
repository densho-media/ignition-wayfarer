class_name WfBurnPicture
extends WfMenuPicture
## The room from the side, its floor below, its aft wall on the left: a person strapped in, a ball that is not, and an arrow for down. The same
## walls stay in the same place; only the arrow and the ball move.

const WIDE_OVER_TALL := 1.75
const WALL_PX := 6.0
const BALL_SHARE := 0.045
const FALLS_PX_S2_A_G := 420.0
const DRIFTS_PX_S := 22.0
const DRIFT_STARTS_PX_S2 := 14.0
const BOUNCE := 0.3
const DISC_IN_PX := 34.0

var room
var _box := Rect2()
var _ball := Vector2(0.62, 1.0)         # in shares of the room
var _ball_speed := Vector2.ZERO
var _drawn_ms := 0

func _init(of: WfMakingRoom) -> void:
	room = of

func arrange(places: Array, within: Rect2) -> void:
	area = within
	var wide := minf(within.size.x - 8.0, (within.size.y - 8.0) * WIDE_OVER_TALL)
	var size := Vector2(wide, minf(within.size.y - 8.0, wide / 1.15))
	_box = Rect2(within.get_center() - size * 0.5, size)
	var middle := _box.get_center()
	var spots := {"aft": Vector2(_box.position.x + DISC_IN_PX, middle.y - _box.size.y * 0.22), "front": Vector2(_box.end.x - DISC_IN_PX, middle.y), "floor": Vector2(middle.x + _box.size.x * 0.1, _box.end.y - DISC_IN_PX), "ceiling": Vector2(middle.x + _box.size.x * 0.1, _box.position.y + DISC_IN_PX)}
	for place in places:
		place.lay_disc(spots[place.spot])

func draw(on: CanvasItem) -> void:
	_let_the_ball_fall()
	var down_g := Vector2(-room.aft_g(), room.floor_g())
	_draw_the_room(on, _box, down_g)
	_draw_the_seat(on, _box)
	on.draw_circle(_ball_px(), _box.size.y * BALL_SHARE, WfMenuLook.CHOSEN, true, -1.0, true)
	var middle := _box.get_center() + Vector2(_box.size.x * 0.1, 0)
	var strength := down_g.length()
	if strength > 0.01:
		var arrow := down_g.normalized() * _box.size.y * (0.12 + 0.13 * minf(strength, 1.5))
		WfMakingLook.arrow(on, middle - arrow * 0.5, middle + arrow * 0.5, WfMenuLook.CHOSEN if room.aft_g() > 0.0 else WfMenuLook.AIR, 6.0)
	if room.step != room.Step.FLOATS or room.guess >= 0:
		WfMenuLook.write(on, "down %.1f g" % strength if strength > 0.01 else "no down", Vector2(middle.x + _box.size.x * 0.17, middle.y - _box.size.y * 0.16), WfMenuLook.NAME_PX, WfMenuLook.INK)

func _ball_px() -> Vector2:
	var free := _box.grow(-WALL_PX - _box.size.y * BALL_SHARE)
	return free.position + _ball * free.size

func _let_the_ball_fall() -> void:
	var now_ms := Time.get_ticks_msec()
	var dt := clampf((now_ms - _drawn_ms) * 0.001, 0.0, 0.05)
	_drawn_ms = now_ms
	var free := _box.grow(-WALL_PX - _box.size.y * BALL_SHARE).size
	var pull_px := Vector2(-room.aft_g(), room.floor_g()) * FALLS_PX_S2_A_G
	if pull_px.length() < 1.0:
		_ball_speed = _ball_speed.move_toward(Vector2(DRIFTS_PX_S * 0.5, -DRIFTS_PX_S), DRIFT_STARTS_PX_S2 * dt)
	_ball_speed += pull_px * dt
	_ball += _ball_speed * dt / free
	for axis in 2:
		if _ball[axis] < 0.0 or _ball[axis] > 1.0:
			_ball[axis] = clampf(_ball[axis], 0.0, 1.0)
			_ball_speed[axis] *= -BOUNCE
			_ball_speed[1 - axis] *= 0.6

static func _draw_the_room(on: CanvasItem, box: Rect2, down_g: Vector2) -> void:
	on.draw_rect(box, WfMenuLook.RAISED)
	var corners := [box.position, Vector2(box.end.x, box.position.y), box.end, Vector2(box.position.x, box.end.y)]
	for i in 4:
		on.draw_line(corners[i], corners[(i + 1) % 4], WfMenuLook.LINE, WALL_PX, true)
	if down_g.y > absf(down_g.x) and down_g.y > 0.01:
		on.draw_line(corners[3], corners[2], WfMenuLook.AIR, WALL_PX, true)
	elif down_g.x < -0.01:
		on.draw_line(corners[0], corners[3], WfMenuLook.CHOSEN, WALL_PX, true)
	WfMenuLook.write(on, "floor", Vector2(box.end.x - 30.0, box.end.y - 14.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "aft wall", Vector2(box.position.x + 36.0, box.position.y + 16.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

## Sitting on the floor with the back to the aft wall, so that the thrust presses into the back.
func _draw_the_seat(on: CanvasItem, box: Rect2) -> void:
	draw_the_sitter(on, box, room.step != room.Step.READY)

static func draw_the_sitter(on: CanvasItem, box: Rect2, strapped: bool) -> void:
	var u := box.size.y * 0.1
	var hip := Vector2(box.position.x + WALL_PX + u * 1.25, box.end.y - WALL_PX - u * 1.5)
	var neck := hip - Vector2(0, u * 2.4)
	var knee := hip + Vector2(u * 1.9, 0)
	var line := u * 0.62
	on.draw_line(hip + Vector2(-u * 0.75, u * 0.7), neck + Vector2(-u * 0.75, -u * 1.3), WfMenuLook.EDGE, u * 0.32, true)
	on.draw_line(hip + Vector2(-u * 0.75, u * 0.7), knee + Vector2(-u * 0.2, u * 0.7), WfMenuLook.EDGE, u * 0.32, true)
	var ink := WfMachineLook.GOOD
	on.draw_polyline(PackedVector2Array([neck, hip, knee, knee + Vector2(u * 0.15, u * 1.3)]), ink, line, true)
	for joint in [neck, hip, knee]:
		on.draw_circle(joint, line * 0.5, ink, true, -1.0, true)
	on.draw_circle(neck - Vector2(0, u * 0.95), u * 0.62, ink, true, -1.0, true)
	on.draw_line(neck + Vector2(0, u * 0.6), knee + Vector2(-u * 0.6, -u * 0.35), ink, line * 0.6, true)
	if strapped:
		on.draw_line(neck + Vector2(-u * 0.7, 0), hip + Vector2(u * 0.55, -u * 0.35), WfMenuLook.CHOSEN, u * 0.26, true)
		on.draw_line(hip + Vector2(-u * 0.7, -u * 0.1), hip + Vector2(u * 0.6, u * 0.3), WfMenuLook.CHOSEN, u * 0.26, true)

static func reason(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	var tall := minf(within.size.y * 0.8, within.size.x * 0.45)
	var box := Rect2(-tall * 0.7, -tall * 0.5, tall * 1.4, tall)
	var middle := within.get_center()
	on.draw_set_transform(middle, 0.0 if with_it else PI * 0.5)
	_draw_the_room(on, box, Vector2(-1, 0) if with_it else Vector2(0, 1))
	draw_the_sitter(on, box, true)
	on.draw_set_transform(Vector2.ZERO)
	WfMakingLook.arrow(on, middle + Vector2(tall * 0.35, 0), middle + Vector2(-tall * 0.12, 0), WfMenuLook.CHOSEN, 5.0)
