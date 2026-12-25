class_name WfHandPath
extends RefCounted
## The handrail through the EVA airlock (package `passage.rail`): a point and a body frame for every coordinate u, which is the outside
## rail's own x from `joins_u` on. The frame's z leads outward along the rail, its y points away from the wall the rail is on.

var joins_u: float
var first_u: float
var _u := PackedFloat64Array()
var _p := PackedVector3Array()
var _lean := PackedFloat64Array()
var _out: Vector3

func _init(passage: Dictionary, out: Vector3) -> void:
	_out = out
	joins_u = float(passage["joins_u"])
	for row: String in passage["rail"]:
		var q := row.split_floats(" ")
		_u.append(q[0])
		_p.append(out * q[1] + Vector3.RIGHT * (float(passage["x"]) + q[2]))
		_lean.append(q[3])
	first_u = _u[0]

func leads(u: float) -> bool:
	return u < joins_u

func point(u: float) -> Vector3:
	if u <= first_u:
		return _p[0] + _out * (u - first_u)
	if u >= joins_u:
		return _p[-1] + Vector3.RIGHT * (u - joins_u)
	var i := _before(u)
	return _p[i].lerp(_p[i + 1], _share(i, u))

func basis(u: float) -> Basis:
	var i := _before(clampf(u, first_u, joins_u))
	var lean := lerpf(_lean[i], _lean[i + 1], clampf(_share(i, u), 0.0, 1.0))
	var ahead := _out * cos(lean) + Vector3.RIGHT * sin(lean)
	var away := _out * sin(lean) - Vector3.RIGHT * cos(lean)
	return Basis(away.cross(ahead), away, ahead)

func points(from_u: float, to_u: float) -> Array:
	var out := []
	for i in _u.size():
		if _u[i] >= from_u and _u[i] <= to_u:
			out.append(_p[i])
	return out

func _before(u: float) -> int:
	return clampi(_u.bsearch(u) - 1, 0, _u.size() - 2)

func _share(i: int, u: float) -> float:
	return (u - _u[i]) / (_u[i + 1] - _u[i])
