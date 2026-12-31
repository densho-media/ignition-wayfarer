class_name WfRingRail
extends RefCounted
## A handrail from the package's `ring_exit`: at every metre along it the point the hands follow and the body's frame there, z ahead along
## the rail and y away from it. The one on the ring is given from the ring's centre with the ring at its index.

var long_m := 0.0
var points := PackedVector3Array()
var _turned: Array[Quaternion] = []
var _at := PackedFloat64Array()

func _init(knots: Array) -> void:
	for row: String in knots:
		var q := row.split_floats(" ")
		var point := Vector3(q[0], q[1], q[2])
		var ahead := Vector3(q[3], q[4], q[5]).normalized()
		var away := Vector3(q[6], q[7], q[8]).normalized()
		if not points.is_empty():
			long_m += points[-1].distance_to(point)
		_at.append(long_m)
		points.append(point)
		_turned.append(Basis(away.cross(ahead), away, ahead).orthonormalized().get_rotation_quaternion())

const ROUNDS_A_CORNER_M := 0.8

func frame(along_m: float) -> Transform3D:
	var here := clampf(along_m, 0.0, long_m)
	return Transform3D(Basis(_attitude(here)), _point(here))

func _point(along_m: float) -> Vector3:
	var i := _before(along_m)
	return points[i].lerp(points[i + 1], (along_m - _at[i]) / (_at[i + 1] - _at[i]))

## Straight stretches keep their attitude; the turn into the next one is made round the corner between them.
func _attitude(along_m: float) -> Quaternion:
	var i := _before(along_m)
	var span := _at[i + 1] - _at[i]
	var share := (along_m - _at[i]) / span
	if span > 2.0 * ROUNDS_A_CORNER_M and _turned[i].angle_to(_turned[i + 1]) > 0.2:
		share = clampf((along_m - _at[i + 1]) / ROUNDS_A_CORNER_M + 1.0, 0.0, 1.0)
	return _turned[i].slerp(_turned[i + 1], smoothstep(0.0, 1.0, share))

func _before(along_m: float) -> int:
	return clampi(_at.bsearch(along_m) - 1, 0, _at.size() - 2)

func first_beyond(radius_m: float) -> float:
	for i in points.size():
		if Vector2(points[i].y, points[i].z).length() > radius_m:
			return _at[i]
	return long_m
