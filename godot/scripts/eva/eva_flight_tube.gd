class_name WfFlightTube
extends RefCounted
## A sphere flown straight from a to b fills a capsule, so one overlap test of that capsule answers "is the flight free?".

static func is_free(space: PhysicsDirectSpaceState3D, a: Vector3, b: Vector3, radius_m: float, mask: int) -> bool:
	var length_m := a.distance_to(b)
	var tube := CapsuleShape3D.new()
	tube.radius = radius_m
	tube.height = length_m + 2.0 * radius_m
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = tube
	query.transform = Transform3D(_along(b - a, length_m), (a + b) * 0.5)
	query.collision_mask = mask
	return space.intersect_shape(query, 1).is_empty()

static func _along(travel: Vector3, length_m: float) -> Basis:
	if length_m < 1e-6:
		return Basis.IDENTITY
	var y := travel / length_m
	var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
	return Basis(x, y, x.cross(y))
