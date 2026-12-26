class_name WfMeshOpening
extends RefCounted
## Cuts a round opening into one placed mesh of the ship for display: the triangles inside a prism about `axis` are clipped away. The shared
## mesh of the ship scene stays as it is; only this instance gets the opened copy.

const SIDES := 24
const TOUCHING_M := 1e-5

static func cut(item: MeshInstance3D, centre: Vector3, axis: Vector3, radius_m: float, from_m: float, to_m: float) -> bool:
	var to_mesh := item.global_transform.affine_inverse()
	var planes := _planes(to_mesh, centre, axis, radius_m, from_m, to_m)
	var reach := AABB(to_mesh * (centre + axis * from_m), Vector3.ZERO).expand(to_mesh * (centre + axis * to_m)).grow(radius_m)
	var source := item.mesh
	var opened := ArrayMesh.new()
	var worn: Array[Material] = []
	var touched := false
	for s in source.get_surface_count():
		var arrays := source.surface_get_arrays(s)
		touched = _open_surface(arrays, planes, reach) or touched
		if (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
			continue
		opened.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		opened.surface_set_material(opened.get_surface_count() - 1, source.surface_get_material(s))
		worn.append(item.get_surface_override_material(s))
	if touched:
		item.mesh = opened
		for s in worn.size():
			item.set_surface_override_material(s, worn[s])
	return touched

static func _planes(to_mesh: Transform3D, centre: Vector3, axis: Vector3, radius_m: float, from_m: float, to_m: float) -> Array[Plane]:
	var out: Array[Plane] = [to_mesh * Plane(-axis, -axis.dot(centre) - from_m), to_mesh * Plane(axis, axis.dot(centre) + to_m)]
	var across := axis.cross(Vector3.RIGHT if absf(axis.x) < 0.9 else Vector3.UP).normalized()
	for k in SIDES:
		var side := across.rotated(axis, TAU * k / SIDES)
		out.append(to_mesh * Plane(side, side.dot(centre) + radius_m * cos(PI / SIDES)))
	return out

static func _open_surface(arrays: Array, planes: Array[Plane], reach: AABB) -> bool:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index := PackedInt32Array()
	if arrays[Mesh.ARRAY_INDEX] != null:
		index = arrays[Mesh.ARRAY_INDEX]
	else:
		index.resize(at.size())
		for i in at.size():
			index[i] = i
	var kept := PackedInt32Array()
	var touched := false
	for i in range(0, index.size(), 3):
		var a := index[i]
		var b := index[i + 1]
		var c := index[i + 2]
		if not reach.intersects(AABB(at[a], Vector3.ZERO).expand(at[b]).expand(at[c]).grow(TOUCHING_M)):
			kept.append_array([a, b, c])
			continue
		touched = true
		_keep_outside(arrays, [a, b, c], planes, kept)
	arrays[Mesh.ARRAY_INDEX] = kept
	return touched

static func _keep_outside(arrays: Array, polygon: Array, planes: Array[Plane], kept: PackedInt32Array) -> void:
	var inside := polygon
	for plane in planes:
		var beyond := _side(arrays, inside, plane, 1.0)
		for k in range(1, beyond.size() - 1):
			kept.append_array([beyond[0], beyond[k], beyond[k + 1]])
		inside = _side(arrays, inside, plane, -1.0)
		if inside.size() < 3:
			return

static func _side(arrays: Array, polygon: Array, plane: Plane, sign_kept: float) -> Array:
	var out := []
	for k in polygon.size():
		var a: int = polygon[k]
		var b: int = polygon[(k + 1) % polygon.size()]
		var da := plane.distance_to(arrays[Mesh.ARRAY_VERTEX][a]) * sign_kept
		var db := plane.distance_to(arrays[Mesh.ARRAY_VERTEX][b]) * sign_kept
		if da >= 0.0:
			out.append(a)
		if da * db < 0.0:
			out.append(_vertex_between(arrays, a, b, da / (da - db)))
	return out if out.size() >= 3 else []

static func _vertex_between(arrays: Array, a: int, b: int, share: float) -> int:
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	for kind in Mesh.ARRAY_INDEX:
		var values = arrays[kind]
		if values == null or values.is_empty():
			continue
		var width: int = values.size() / count
		for k in width:
			var from = values[a * width + k]
			var to = values[b * width + k]
			var mid = lerp(from, to, share)
			values.append(mid.normalized() if kind == Mesh.ARRAY_NORMAL else mid)
		arrays[kind] = values
	return count
