class_name WfSpinFall
extends RefCounted
## A thing let go at rest on a spinning ring, in free flight until it meets the floor: it keeps the straight line it had, the floor turns on.
## Exact motion about the ring's axis; the air's drag is left out.

var axis_point: Vector3
var spin_rad_s: Vector3
var floor_radius_m: float
var from_axis: Vector3
var falls_for_s: float

func _init(released_at: Vector3, on_axis: Vector3, spin: Vector3, floor_radius: float) -> void:
	axis_point = on_axis
	spin_rad_s = spin
	floor_radius_m = floor_radius
	var offset := released_at - axis_point
	var axis := spin.normalized()
	axis_point += axis * offset.dot(axis)
	from_axis = offset - axis * offset.dot(axis)
	falls_for_s = sqrt(pow(floor_radius_m / from_axis.length(), 2.0) - 1.0) / spin.length()

## Where it is after t seconds, seen from the turning floor.
func place(t: float) -> Vector3:
	var flown := from_axis + spin_rad_s.cross(from_axis) * t
	return axis_point + flown.rotated(spin_rad_s.normalized(), -spin_rad_s.length() * t)

func straight_down() -> Vector3:
	return axis_point + from_axis.normalized() * floor_radius_m

func landing() -> Vector3:
	return place(falls_for_s)

func lands_beside_m() -> float:
	return floor_radius_m * straight_down().direction_to(axis_point).angle_to(landing().direction_to(axis_point))
