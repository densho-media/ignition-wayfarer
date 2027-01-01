class_name WfLaneFlight
extends RefCounted
## Flies a free body along a planned way on its own thrusters: as fast as asked on the straights, slower where the way turns, and with the
## speed `ends_with` at its end. It also estimates what a way takes in time and nitrogen.

const ALONG_SIDE_S := 5.0
const ALONG_SIDE_MAX_M_S := 0.3
const CORNER_GAS_FACTOR := 1.8
const TURNS_EARLY_M := [0.3, 6.0]

var body: WfEvaBody
var ctl: WfEvaControl
var turn_drift_m := 1.0
var speed_m_s := 1.0
var ends_with := Vector3.ZERO
var way: Array = []
var leg := 1

func _init(b: WfEvaBody, c: WfEvaControl, drift_m: float) -> void:
	body = b
	ctl = c
	turn_drift_m = drift_m

func take(points: Array) -> void:
	way = points
	leg = 1

func left_m() -> float:
	return _length_m(way, leg) if way.size() > 1 else 0.0

func step(up: Vector3) -> void:
	var here := body.global_position
	var along := ((way[leg] as Vector3) - (way[leg - 1] as Vector3)).normalized()
	var to_go := ((way[leg] as Vector3) - here).dot(along)
	if leg < way.size() - 1 and to_go < _turns_from_m():
		leg += 1
		along = ((way[leg] as Vector3) - (way[leg - 1] as Vector3)).normalized()
		to_go = ((way[leg] as Vector3) - here).dot(along)
	var beside := (way[leg] as Vector3) - here - along * to_go
	ctl.track(along * _speed_now(maxf(to_go, 0.0)) + (beside / ALONG_SIDE_S).limit_length(ALONG_SIDE_MAX_M_S), along, up)

func _turns_from_m() -> float:
	var speed := body.linear_velocity.length()
	var change := 2.0 * speed * sin(_turn(way, leg) * 0.5)
	return clampf(speed * change / (4.0 * ctl.braking_m_s2()), TURNS_EARLY_M[0], TURNS_EARLY_M[1])

func _speed_now(to_go_m: float) -> float:
	var brake := ctl.braking_m_s2()
	var last := ((way[-1] as Vector3) - (way[-2] as Vector3)).normalized()
	var v := maxf(0.0, ends_with.dot(last))
	for i in range(way.size() - 2, leg - 1, -1):
		v = minf(_corner_speed(way, i, speed_m_s, brake), sqrt(v * v + 2.0 * brake * (way[i] as Vector3).distance_to(way[i + 1])))
	return minf(maxf(speed_m_s, ends_with.length()), sqrt(v * v + 2.0 * brake * to_go_m))

func _corner_speed(points: Array, i: int, top_m_s: float, brake_m_s2: float) -> float:
	var change := sqrt(16.0 * brake_m_s2 * turn_drift_m)
	return minf(top_m_s, change / maxf(2.0 * sin(_turn(points, i) * 0.5), 1e-3))

static func _turn(points: Array, i: int) -> float:
	return ((points[i] as Vector3) - (points[i - 1] as Vector3)).angle_to((points[i + 1] as Vector3) - (points[i] as Vector3))

func _length_m(points: Array, from_leg: int) -> float:
	var length := body.global_position.distance_to(points[from_leg])
	for i in range(from_leg, points.size() - 1):
		length += (points[i] as Vector3).distance_to(points[i + 1])
	return length

## Seconds and kilograms of nitrogen for a whole way, flown at this mass and top speed.
func cost(points: Array, top_m_s: float, mass_kg: float) -> Dictionary:
	var length := 0.0
	for i in points.size() - 1:
		length += (points[i] as Vector3).distance_to(points[i + 1])
	var brake := ctl.braking_m_s2() * body.total_mass() / mass_kg
	var top := minf(top_m_s, sqrt(brake * length))
	if top <= 0.0:
		return {"s": 0.0, "kg": 0.0}
	var dv := 2.0 * top
	var seconds := length / top + top / brake
	for i in range(1, points.size() - 1):
		var slow := _corner_speed(points, i, top, brake)
		dv += 2.0 * (top - slow) + 2.0 * slow * sin(_turn(points, i) * 0.5) * CORNER_GAS_FACTOR
		seconds += pow(top - slow, 2.0) / (brake * top)
	return {"s": seconds, "kg": mass_kg * (1.0 - exp(-dv / (body.ve * body.alloc.gas_efficiency())))}
