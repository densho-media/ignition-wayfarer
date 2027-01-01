class_name WfTransportFlight
extends RefCounted
## How the transport drone moves: one mass pushed by its cold-gas thrusters, held on its way and never faster there than they can bend its course
## or stop it again. Every change of speed or course burns its nitrogen. Position, speed and attitude are those of its middle.

const ARRIVED_M := 0.02
const SHARP_BEND_RAD := 0.4
const PAST_A_SHARP_BEND_M_S := 0.1
const SETTLES_S := 0.8
const TURN_SETTLES_S := 1.2

var spec: Dictionary
var tank: WfN2Tank
var middle := Vector3.ZERO
var axes := Basis.IDENTITY
var moves_m_s := Vector3.ZERO
var turns_rad_s := Vector3.ZERO
var carries_kg := 0.0
var way: Array = []
var _flown_m := 0.0
var _speed_m_s := 0.0
var _at_m := PackedFloat64Array()          # how far along the way each of its points is
var _allows_m_s := PackedFloat64Array()    # the speed at each point from which every later bend can still be flown
var thrust_share := Vector3.ZERO     # of what the thrusters give along each body axis, for the jets
var turn_share := Vector3.ZERO       # the same for turning about each body axis
var gas_short := false
var _ve := 637.4

func _init(s: Dictionary, ve_m_s: float) -> void:
	spec = s
	_ve = ve_m_s
	var v: Dictionary = spec["vessels"]
	tank = WfN2Tank.new("TRANSPORT_N2", "Transport drone N2 vessels", float(v["n2_kg"]), float(v["usable_kg"]), float(spec["feed_pa"]))

func deck() -> Transform3D:
	return Transform3D(axes, middle - axes.y * float(spec["centre_above_deck_m"]))

func stand_at(deck_frame: Transform3D) -> void:
	axes = deck_frame.basis.orthonormalized()
	middle = deck_frame.origin + axes.y * float(spec["centre_above_deck_m"])
	moves_m_s = Vector3.ZERO
	turns_rad_s = Vector3.ZERO
	thrust_share = Vector3.ZERO
	turn_share = Vector3.ZERO
	set_way([])

func mass_kg(with_kg := carries_kg) -> float:
	return float(spec["dry_kg"]) + tank.n2_kg + with_kg

func push_m_s2(with_kg := carries_kg) -> float:
	return float(spec["thrust_n"]) / mass_kg(with_kg)

func set_way(points: Array) -> void:
	way = points
	_flown_m = 0.0
	_at_m.resize(points.size())
	_allows_m_s.resize(points.size())
	if points.is_empty():
		return
	_at_m[0] = 0.0
	for i in range(1, points.size()):
		_at_m[i] = _at_m[i - 1] + (points[i - 1] as Vector3).distance_to(points[i])
	var last := points.size() - 1
	_allows_m_s[last] = 0.0
	for i in range(last - 1, -1, -1):
		_allows_m_s[i] = minf(_bend_speed_m_s(i), sqrt(_allows_m_s[i + 1] ** 2 + 2.0 * _brakes_m_s2() * (_at_m[i + 1] - _at_m[i])))
	_speed_m_s = maxf(0.0, moves_m_s.dot(ahead()))

func remaining_m() -> float:
	return _at_m[-1] - _flown_m if way.size() > 1 else 0.0

func ahead() -> Vector3:
	return _course_at(_flown_m) if way.size() > 1 else axes.z

## The rest of its way up to the point where it comes to rest when it brakes now.
func way_to_a_stop() -> Array:
	if way.size() < 2:
		return [middle, middle]
	var stops_at := minf(_at_m[-1], _flown_m + moves_m_s.length_squared() / (2.0 * _brakes_m_s2()) + 0.3)
	var out := [middle]
	for i in way.size():
		if _at_m[i] > _flown_m + 0.01 and _at_m[i] < stops_at - 0.01:
			out.append(way[i])
	return out + [_point_at(stops_at)]

const REHEARSED_IN_STEPS_OF_S := 0.1
const LONGEST_REHEARSAL_S := 300.0

## Seconds and nitrogen for a way from rest to rest: the same flight, flown ahead without a picture.
func cost(points: Array, with_kg: float) -> Dictionary:
	if points.size() < 2:
		return {"s": 0.0, "kg": 0.0}
	var ahead_of_time := WfTransportFlight.new(spec, _ve)
	ahead_of_time.axes = axes
	ahead_of_time.middle = points[0]
	ahead_of_time.carries_kg = with_kg
	ahead_of_time.set_way(points)
	var s := 0.0
	while s < LONGEST_REHEARSAL_S and not ahead_of_time.fly(REHEARSED_IN_STEPS_OF_S, float(spec["top_speed_m_s"])):
		s += REHEARSED_IN_STEPS_OF_S
	return {"s": s, "kg": ahead_of_time.tank.used_kg}

## One step along the way, never faster than `limit_m_s`. True once it rests at the end.
func fly(dt: float, limit_m_s: float) -> bool:
	if remaining_m() < ARRIVED_M:
		_push_towards(Vector3.ZERO, dt)
		return true
	var most := _brakes_m_s2() * dt
	_speed_m_s += clampf(minf(limit_m_s, _planned_speed_m_s()) - _speed_m_s, -most * 1.2, most)
	_flown_m = minf(_flown_m + _speed_m_s * dt, _at_m[-1])
	_change_speed_to(_course_at(_flown_m) * _speed_m_s, dt)
	middle = _point_at(_flown_m)
	return false

func slows_towards(distance_m: float, near_m_s: float) -> float:
	return sqrt(near_m_s * near_m_s + 2.0 * _brakes_m_s2() * maxf(distance_m, 0.0))

## Straight at a point that itself rests: the last metres up to the boots.
func close_in(dt: float, goal: Vector3, limit_m_s: float) -> float:
	var off := goal - middle
	_push_towards((off / SETTLES_S).limit_length(minf(limit_m_s, sqrt(2.0 * _brakes_m_s2() * off.length()))), dt)
	return off.length()

func turn(dt: float, target: Basis) -> float:
	var off := WfEvaBody.rotation_vector(axes, target.orthonormalized())
	var wished := (off / TURN_SETTLES_S).limit_length(deg_to_rad(float(spec["turn_rate_deg_s"])))
	var change := (wished - turns_rad_s).limit_length(deg_to_rad(float(spec["turn_accel_deg_s2"])) * dt)
	turns_rad_s += change
	turn_share = axes.transposed() * change / maxf(deg_to_rad(float(spec["turn_accel_deg_s2"])) * dt, 1e-9)
	_burn_kg(_turning_inertia_kg_m2() * change.length() / _turning_lever_m())
	if turns_rad_s.length() > 1e-6:
		axes = (Basis(turns_rad_s.normalized(), turns_rad_s.length() * dt) * axes).orthonormalized()
	return off.length()

func _push_towards(wished: Vector3, dt: float) -> void:
	_change_speed_to(moves_m_s + (wished - moves_m_s).limit_length(push_m_s2() * dt), dt)
	middle += moves_m_s * dt

func _change_speed_to(next_m_s: Vector3, dt: float) -> void:
	var in_body := axes.transposed() * (next_m_s - moves_m_s)
	_burn_kg(mass_kg() * (absf(in_body.x) + absf(in_body.y) + absf(in_body.z)))
	thrust_share = (in_body / (push_m_s2() * dt)).clampf(-1.0, 1.0)
	moves_m_s = next_m_s

func _burn_kg(impulse_n_s: float) -> void:
	var wanted := impulse_n_s / _ve
	gas_short = tank.draw(wanted) < wanted - 1e-9

func _turning_inertia_kg_m2() -> float:
	var deck_size := WfEvaPkg.v(spec["deck_m"])
	return mass_kg() / 12.0 * (deck_size.x * deck_size.x + deck_size.z * deck_size.z)

func _turning_lever_m() -> float:
	return float(spec["thruster_corners_m"][2])

func _brakes_m_s2() -> float:
	return push_m_s2() * float(spec["brake_fraction"])

func _bend_speed_m_s(i: int) -> float:
	if i == 0:
		return INF
	var before: Vector3 = way[i] - way[i - 1]
	var after: Vector3 = way[i + 1] - way[i]
	var bend := before.angle_to(after) if minf(before.length(), after.length()) > 1e-3 else 0.0
	if bend > SHARP_BEND_RAD:
		return PAST_A_SHARP_BEND_M_S
	return sqrt(_brakes_m_s2() * 0.5 * (before.length() + after.length()) / maxf(bend, 1e-4))

func _planned_speed_m_s() -> float:
	var next := _next_point(_flown_m)
	var to_it := maxf(_at_m[next] - _flown_m, 0.0)
	var speed := minf(float(spec["top_speed_m_s"]), sqrt(_allows_m_s[next] ** 2 + 2.0 * _brakes_m_s2() * to_it))
	return minf(speed, (remaining_m() + ARRIVED_M) / SETTLES_S)

func _next_point(at_m: float) -> int:
	return clampi(_at_m.bsearch(at_m, false), 1, way.size() - 1)

func _point_at(at_m: float) -> Vector3:
	var next := _next_point(at_m)
	var length := _at_m[next] - _at_m[next - 1]
	return (way[next - 1] as Vector3).lerp(way[next], clampf((at_m - _at_m[next - 1]) / length, 0.0, 1.0)) if length > 1e-6 else way[next]

## The course turns evenly from the middle of one leg to the middle of the next.
func _course_at(at_m: float) -> Vector3:
	var next := _next_point(at_m)
	var length := _at_m[next] - _at_m[next - 1]
	var share := (at_m - _at_m[next - 1]) / length if length > 1e-6 else 0.5
	var here := _leg_course(next)
	var other := _leg_course(clampi(next + (1 if share > 0.5 else -1), 1, way.size() - 1))
	if here.angle_to(other) > SHARP_BEND_RAD:
		return here
	return here.lerp(other, absf(share - 0.5)).normalized()

func _leg_course(i: int) -> Vector3:
	var course := (way[i] as Vector3) - (way[i - 1] as Vector3)
	return course.normalized() if course.length() > 1e-6 else axes.z
