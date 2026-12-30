class_name WfRingFlight
extends RefCounted
## Somebody who lets go of a turning ring, as a body that nothing pulls: straight on with the speed the ring had there, turning on as it did.
## A thruster can only take that speed off. Ship frame, Godot axes; the hand-over uses the ring's own frame rules (WfFrames.to_ship).

enum Ends {FLIES, ROOF, SHADE, FRAME, STOPS}

var from: Vector3
var velocity: Vector3
var speed_m_s := 0.0
var aid := {}                            # {id, dv_m_s, push_m_s2} once it is used
var aid_from_s := 0.0
var t := 0.0
var ends := Ends.FLIES
var ended_at_s := 0.0
var meets_with_m_s := 0.0
var left_the_shade_s := -1.0
var _spin: Vector3
var _roof_r: float
var _roof_x := Vector2.ZERO
var _shade_r: float
var _far_r: float

const FLIES_ON_TO := 1.3

func _init(place_on_ring: Vector3, centre_x: float, angle: float, spin_rad_s: float, sizes: Dictionary, roof_x: Vector2) -> void:
	var spin := WfFrames.v3(spin_rad_s, 0.0, 0.0)
	var there := WfFrames.to_ship(WfFrames.from_vec(place_on_ring), WfFrames.v3(0, 0, 0), centre_x, angle, spin)
	from = WfFrames.to_vec(there[0])
	velocity = WfFrames.to_vec(there[1])
	speed_m_s = velocity.length()
	_spin = WfFrames.to_vec(spin)
	_roof_r = float(sizes["roof_r_m"])
	_roof_x = roof_x
	_shade_r = float(sizes["shadow_r_m"])
	_far_r = _shade_r * FLIES_ON_TO

func use(which: Dictionary) -> void:
	if aid.is_empty() and ends == Ends.FLIES:
		aid = which
		aid_from_s = t

func enough(which: Dictionary) -> bool:
	return float(which["dv_m_s"]) >= speed_m_s

func pushes_for_s() -> float:
	return 0.0 if aid.is_empty() else minf(float(aid["dv_m_s"]), speed_m_s) / float(aid["push_m_s2"])

func speed_at(when: float) -> float:
	if aid.is_empty():
		return speed_m_s
	return speed_m_s - float(aid["push_m_s2"]) * clampf(when - aid_from_s, 0.0, pushes_for_s())

func flown_m(when: float) -> float:
	if aid.is_empty() or when <= aid_from_s:
		return speed_m_s * when
	var pushes := minf(when - aid_from_s, pushes_for_s())
	var push := float(aid["push_m_s2"])
	return speed_m_s * when - 0.5 * push * pushes * pushes - push * pushes * (when - aid_from_s - pushes)

func place(when: float) -> Vector3:
	return from + velocity / speed_m_s * flown_m(when)

func turned(when: float) -> Basis:
	return Basis(_spin.normalized(), _spin.length() * when)

func radius(when: float) -> float:
	var at := place(when)
	return Vector2(at.y, at.z).length()

## Where the point is on the ring after `when` seconds, as its people see it.
func seen_from_the_ring(when: float, centre_x: float, angle: float, spin_rad_s: float) -> Vector3:
	return WfFrames.to_vec(WfFrames.to_ring(WfFrames.from_vec(place(when)), WfFrames.v3(0, 0, 0), centre_x, angle + spin_rad_s * when, WfFrames.v3(spin_rad_s, 0, 0))[0])

func _over_the_roof(at: Vector3) -> bool:
	return at.x > _roof_x.x and at.x < _roof_x.y

func step(dt: float, hits: Callable) -> void:
	if ends != Ends.FLIES:
		return
	var was := t
	t += dt
	if radius(was) < _roof_r and radius(t) >= _roof_r and _over_the_roof(from):
		_end(Ends.ROOF, _when_at(_roof_r, was, t))
		var at := place(t)
		var moves := velocity.normalized() * speed_at(t)
		meets_with_m_s = (moves - _spin.cross(Vector3(0, at.y, at.z))).length()
		return
	if left_the_shade_s < 0.0 and radius(t) >= _shade_r:
		left_the_shade_s = _when_at(_shade_r, was, t)
	if hits.call(place(was), place(t)):
		meets_with_m_s = speed_at(t)
		_end(Ends.FRAME, was)
	elif speed_at(t) <= 1e-6:
		_end(Ends.STOPS, aid_from_s + pushes_for_s())
	elif radius(t) >= _far_r:
		_end(Ends.SHADE, t)

func _end(how: Ends, when: float) -> void:
	ends = how
	t = when
	ended_at_s = when

func _when_at(r: float, before: float, after: float) -> float:
	for i in 40:
		var middle := (before + after) * 0.5
		if radius(middle) < r:
			before = middle
		else:
			after = middle
	return after
