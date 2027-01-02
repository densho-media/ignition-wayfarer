class_name WfFollowCamera
extends RefCounted
## The walk's third-person camera (docs/LOCOMOTION.md "Camera"): over the shoulder, a ball SURFACE_GAP_M in radius that is swept from the
## body to its place, so it stops in front of every wall instead of inside it. Where the place behind the view is blocked it slides round the body
## to the nearest bearing with room. A room opens with a wide view for ROOM_VIEW_S. Display only, PROTOTYPE values.

const SURFACE_GAP_M := 0.20
const CLEAR_OF_CONTACT_M := 0.002     # a sweep that starts touching a wall passes through it
const SHOULDER_M := 0.38
const AIM_AHEAD_M := 4.0
const ROOM_VIEW_S := 2.0
const ROOM_VIEW_FADE_S := 0.8
const ROOM_VIEW_DISTANCE := 1.35
const ROOM_VIEW_LIFT_DEG := 9.0
const OVER_THE_HEAD_DEG := 13.0
const ROOM_VIEW_WIDER_DEG := 12.0
const ENOUGH_ROOM_M := 1.5
const SIDESTEPS_DEG := [0.0, 12.0, -12.0, 24.0, -24.0, 36.0, -36.0, 48.0, -48.0, 62.0, -62.0, 76.0, -76.0]
const LIFTS_DEG := [0.0, 14.0, 30.0]
const TURN_COST := 0.35
const KEEP_BEARING_BONUS := 0.12
const SHOULDERS := {1.0: 0.40, -1.0: 0.30, 0.0: 0.0}      # right, left, straight behind: what each metre beside the body is worth
const BEARINGS_A_FRAME := 5
const BEARINGS_A_FRAME_CRAMPED := 13
const CRAMPED_ROOM_M := 0.8
const TIGHT_FORGOTTEN_M := 0.4
const BODY_HIDES_M := 0.35
const HIDDEN_THING_COST := 1.0
const AIM_BESIDE_THE_BODY := 0.5
const TURN_RATE := 7.0
const TURN_RATE_CRAMPED := 18.0

var thing_to_see := Vector3.INF
var _thing_in_view := 0.0
var _thing_last_seen := Vector3.ZERO
var pivot := Vector3.INF
var place := Transform3D.IDENTITY
var room_m := 0.0
var clipped_m := 0.0
var wide := 0.0
var _room_view_left_s := 0.0
var _sidestep := 0.0
var _lift := 0.0
var _distance := 0.0
var _shoulder := 0.0
var _shoulder_room := {1.0: 0.0, -1.0: 0.0, 0.0: 0.0}
var _want_sidestep := 0.0
var _want_lift := 0.0
var _want_shoulder := 1.0
var _look_at := 0
var _best := [0.0, 0.0, 1.0, 0]
var _want_index := 0
var _tight := {}
var _tight_at := Vector3.INF
var _best_worth := -INF
var _ball := SphereShape3D.new()

func _init() -> void:
	_ball.radius = SURFACE_GAP_M

func open_room() -> void:
	_room_view_left_s = ROOM_VIEW_S + ROOM_VIEW_FADE_S

func restart() -> void:
	pivot = Vector3.INF

## Free travel of the camera ball from `from` along `travel` (m). One cast is exact to about 1.5 mm, which shows as a jerk while walking along a
## wall; a second cast over the undecided rest makes it even (docs/SMOOTH_PICTURE.md).
func _sweep(space: PhysicsDirectSpaceState3D, from: Vector3, travel: Vector3, body: RID) -> float:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _ball
	q.transform = Transform3D(Basis.IDENTITY, from)
	q.motion = travel
	q.collision_mask = WfExcursion.LAYER | WfExcursion.OBSTACLE_LAYER
	q.exclude = [body]
	var free := space.cast_motion(q)
	if free[0] >= 1.0:
		return travel.length()
	var last_free := free[0]
	var first_blocked := free[1]
	q.transform.origin = from + travel * last_free
	q.motion = travel * (first_blocked - last_free)
	return travel.length() * (last_free + (first_blocked - last_free) * space.cast_motion(q)[0])

func _room_beside(space: PhysicsDirectSpaceState3D, side: Vector3, body: RID) -> float:
	return maxf(0.0, _sweep(space, pivot, side * (SHOULDER_M + CLEAR_OF_CONTACT_M), body) - CLEAR_OF_CONTACT_M)

static func _bearing(look: Basis, up: Vector3, sidestep: float, lift: float) -> Vector3:
	var back := look.z.rotated(up, sidestep)
	var level := back - up * back.dot(up)
	if level.length() < 0.15:
		return back.normalized()
	var tilt_axis := level.normalized().cross(up).normalized()
	return back.rotated(tilt_axis, lift).normalized()

static func _worth(room: float, sidestep: float, lift: float) -> float:
	return minf(room, ENOUGH_ROOM_M) + 0.15 * room - TURN_COST * (absf(sidestep) + absf(lift))

func _body_hides_the_thing(eye: Vector3) -> bool:
	return thing_to_see != Vector3.INF and pivot.distance_to(Geometry3D.get_closest_point_to_segment(pivot, eye, thing_to_see)) < BODY_HIDES_M

## Looks round the body a few bearings a frame (rays, cheap beside the ball's sweep) and keeps the one with the most room for the least turn away
## from the view, over the shoulder where that has room too.
func _search(space: PhysicsDirectSpaceState3D, body: RID, look: Basis, up: Vector3, side: Vector3, reach: float, room_lift: float, bearings: int) -> void:
	for n in bearings:
		var sidestep := deg_to_rad(SIDESTEPS_DEG[_look_at % SIDESTEPS_DEG.size()])
		var lift := deg_to_rad(LIFTS_DEG[_look_at / SIDESTEPS_DEG.size()])
		var travel := _bearing(look, up, sidestep, lift + room_lift) * reach
		for over_shoulder: float in SHOULDERS:
			var start: Vector3 = pivot + side * over_shoulder * _shoulder_room[over_shoulder]
			var room := _ray(space, start, travel, body)
			var worth: float = _worth(room, sidestep, lift) + float(SHOULDERS[over_shoulder]) * _shoulder_room[over_shoulder]
			if _body_hides_the_thing(start + travel.normalized() * room):
				worth -= HIDDEN_THING_COST
			if _tight.has([_look_at, over_shoulder]):
				worth -= ENOUGH_ROOM_M
			if absf(sidestep - _want_sidestep) < 0.01 and absf(lift - _want_lift) < 0.01:
				worth += KEEP_BEARING_BONUS
			if worth > _best_worth:
				_best_worth = worth
				_best = [sidestep, lift, over_shoulder, _look_at]
		_look_at += 1
		if _look_at == SIDESTEPS_DEG.size() * LIFTS_DEG.size() or (_look_at % SIDESTEPS_DEG.size() == 0 and _best_worth >= _worth(ENOUGH_ROOM_M, 0.0, 0.0)):
			_want_sidestep = _best[0]
			_want_lift = _best[1]
			_want_shoulder = _best[2]
			_want_index = _best[3]
			_look_at = 0
			_best_worth = -INF

## A bearing that a ray finds free but the ball does not fit through is passed over until the body has moved on.
func _remember_tight_bearing() -> void:
	if pivot.distance_to(_tight_at) > TIGHT_FORGOTTEN_M:
		_tight = {}
		_tight_at = pivot
	if room_m < CRAMPED_ROOM_M and absf(_sidestep - _want_sidestep) < 0.03 and absf(_lift - _want_lift) < 0.03:
		_tight[[_want_index, _want_shoulder]] = true

func _ray(space: PhysicsDirectSpaceState3D, from: Vector3, travel: Vector3, body: RID) -> float:
	var q := PhysicsRayQueryParameters3D.create(from, from + travel, WfExcursion.LAYER | WfExcursion.OBSTACLE_LAYER, [body])
	var met := space.intersect_ray(q)
	return travel.length() if met.is_empty() else maxf(0.0, from.distance_to(met["position"]) - SURFACE_GAP_M)

func follow(space: PhysicsDirectSpaceState3D, body: RID, at: Vector3, look: Basis, up: Vector3, distance: float, dt: float) -> Transform3D:
	var fresh := pivot == Vector3.INF or pivot.distance_to(at) > 3.0
	if fresh:
		_look_at = 0
		_best_worth = -INF
	pivot = at if fresh else pivot.lerp(at, 1.0 - exp(-dt * 14.0))
	_room_view_left_s = maxf(_room_view_left_s - dt, 0.0)
	wide = smoothstep(0.0, ROOM_VIEW_FADE_S, _room_view_left_s)
	var reach := distance * lerpf(1.0, ROOM_VIEW_DISTANCE, wide)
	var room_lift := deg_to_rad(OVER_THE_HEAD_DEG + ROOM_VIEW_LIFT_DEG * wide)

	var side := look.x - up * look.x.dot(up)
	side = side.normalized() if side.length() > 0.1 else look.x
	_shoulder_room = {1.0: _room_beside(space, side, body), -1.0: _room_beside(space, -side, body), 0.0: 0.0}
	var is_cramped := room_m < CRAMPED_ROOM_M
	_search(space, body, look, up, side, reach, room_lift, SIDESTEPS_DEG.size() * LIFTS_DEG.size() if fresh else BEARINGS_A_FRAME_CRAMPED if is_cramped else BEARINGS_A_FRAME)
	var haste := TURN_RATE_CRAMPED if is_cramped else TURN_RATE
	var ease_turn := 1.0 if fresh else 1.0 - exp(-dt * haste)
	_sidestep = lerpf(_sidestep, _want_sidestep, ease_turn)
	_lift = lerpf(_lift, _want_lift, ease_turn)
	_shoulder = clampf(lerpf(_shoulder, _shoulder_room[_want_shoulder] * _want_shoulder, ease_turn), -float(_shoulder_room[-1.0]), _shoulder_room[1.0])
	var from := pivot + side * _shoulder
	var bearing := _bearing(look, up, _sidestep, _lift + room_lift)
	room_m = _sweep(space, from, bearing * reach, body)
	_remember_tight_bearing()
	clipped_m = maxf(0.0, reach - room_m)
	_distance = room_m if fresh else minf(room_m, lerpf(_distance, room_m, 1.0 - exp(-dt * 6.0)))
	var eye := from + bearing * _distance
	var aim := from - look.z * AIM_AHEAD_M
	if absf(_sidestep) > 0.02 or absf(_lift) > 0.02:
		aim = aim.lerp(pivot, clampf((absf(_sidestep) + absf(_lift)) / deg_to_rad(60.0), 0.0, 1.0))
	if thing_to_see != Vector3.INF:
		_thing_last_seen = thing_to_see
	_thing_in_view = lerpf(_thing_in_view, 1.0 if thing_to_see != Vector3.INF else 0.0, 1.0 if fresh else 1.0 - exp(-dt * TURN_RATE))
	if _thing_in_view > 0.01:
		aim = aim.lerp(pivot.lerp(_thing_last_seen, AIM_BESIDE_THE_BODY), _thing_in_view)
	var to := aim - eye
	if to.length() < 0.05 or absf(to.normalized().dot(up)) > 0.995:
		place = Transform3D(look, eye)
	else:
		place = Transform3D(Basis.looking_at(to, up), eye)
	return place
