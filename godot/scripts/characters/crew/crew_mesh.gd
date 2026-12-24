class_name WfCrewMesh
extends RefCounted
## Mesh work for the crew figures: surface points, single eyes and the reduced mobile body.

## The outermost surface point within `radius_m` of the ray from `from` along `out`, on the ray itself and no further than `within_m`.
static func surface_point(mesh: ArrayMesh, from: Vector3, out: Vector3, radius_m: float, within_m: float) -> Vector3:
	var farthest := 0.0
	for surface in mesh.get_surface_count():
		for v in mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
			var along := (v - from).dot(out)
			if along > farthest and along < within_m and (v - from - out * along).length() < radius_m:
				farthest = along
	return from + out * farthest

## The part of a mesh on one side of the body (sign of x), unskinned, about its own centre.
static func one_side(mesh: ArrayMesh, sign_x: float) -> Dictionary:
	var arrays := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var kept := PackedInt32Array()
	for i in arrays[Mesh.ARRAY_INDEX] as PackedInt32Array:
		if points[i].x * sign_x > 0.0:
			kept.append(i)
	var part := compacted(arrays, kept, [])
	var box := AABB(part["arrays"][Mesh.ARRAY_VERTEX][0], Vector3.ZERO)
	for v in part["arrays"][Mesh.ARRAY_VERTEX]:
		box = box.expand(v)
	var moved := PackedVector3Array()
	for v in part["arrays"][Mesh.ARRAY_VERTEX]:
		moved.append(v - box.get_center())
	part["arrays"][Mesh.ARRAY_VERTEX] = moved
	part["arrays"][Mesh.ARRAY_BONES] = null
	part["arrays"][Mesh.ARRAY_WEIGHTS] = null
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, part["arrays"])
	out.surface_set_material(0, mesh.surface_get_material(0))
	return {"mesh": out, "centre": box.get_center()}

## Vertex arrays (and blend shapes) holding only the vertices `indices` uses.
static func compacted(arrays: Array, indices: PackedInt32Array, shapes: Array) -> Dictionary:
	var place := {}
	var order := PackedInt32Array()
	var renumbered := PackedInt32Array()
	for i in indices:
		if not place.has(i):
			place[i] = order.size()
			order.append(i)
		renumbered.append(place[i])
	var count := (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var out := _picked(arrays, order, count)
	out[Mesh.ARRAY_INDEX] = renumbered
	return {"arrays": out, "shapes": shapes.map(func(s: Array) -> Array: return _picked(s, order, count))}

static func _picked(arrays: Array, order: PackedInt32Array, count: int) -> Array:
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	for kind in arrays.size():
		if arrays[kind] == null or kind == Mesh.ARRAY_INDEX:
			continue
		var each: int = arrays[kind].size() / count
		var picked = arrays[kind].duplicate()
		picked.resize(order.size() * each)
		for i in order.size():
			for k in each:
				picked[i * each + k] = arrays[kind][order[i] * each + k]
		out[kind] = picked
	return out

## The mesh with about `share` of its triangles, silhouette first, with its skin weights and corrective shapes.
static func reduced(mesh: ArrayMesh, share: float) -> ArrayMesh:
	var out := ArrayMesh.new()
	out.blend_shape_mode = mesh.blend_shape_mode
	for i in mesh.get_blend_shape_count():
		out.add_blend_shape(mesh.get_blend_shape_name(i))
	for surface in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(surface)
		var full: int = arrays[Mesh.ARRAY_INDEX].size()
		var levels := ImporterMesh.new()
		levels.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
		levels.generate_lods(60.0, 60.0, [])
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for k in levels.get_surface_lod_count(0):
			var candidate := levels.get_surface_lod_indices(0, k)
			if absf(candidate.size() - full * share) < absf(indices.size() - full * share):
				indices = candidate
		var part := compacted(arrays, indices, mesh.surface_get_blend_shape_arrays(surface))
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, part["arrays"], part["shapes"])
		out.surface_set_name(surface, mesh.surface_get_name(surface))
		out.surface_set_material(surface, mesh.surface_get_material(surface))
	return out

## Vertex numbers of one hand's glove by the part that carries them: "palm" and the finger names.
static func hand_parts(body: MeshInstance3D, skeleton: Skeleton3D, side: String) -> Dictionary:
	var arrays := body.mesh.surface_get_arrays(0)
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var each := bones.size() / (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var part_of := {}
	for bind in body.skin.get_bind_count():
		var bone := _bound_bone(body.skin, skeleton, bind)
		if bone == "hand_" + side:
			part_of[bind] = "palm"
		elif bone.ends_with("_" + side) and bone.get_slice("_", 0) in WfCrewAnatomy.FINGERS:
			part_of[bind] = bone.get_slice("_", 0)
	var out := {}
	for v in bones.size() / each:
		var strongest := v * each
		for k in each:
			if weights[v * each + k] > weights[strongest]:
				strongest = v * each + k
		if part_of.has(bones[strongest]):
			out.get_or_add(part_of[bones[strongest]], PackedInt32Array()).append(v)
	return out

static func _bound_bone(skin: Skin, skeleton: Skeleton3D, bind: int) -> String:
	var named := skin.get_bind_name(bind)
	return named if named != &"" else skeleton.get_bone_name(skin.get_bind_bone(bind))

## Where the skinned surface has these vertices now, in the skeleton's axes; read it on modification_processed.
static func skinned(body: MeshInstance3D, skeleton: Skeleton3D, wanted: PackedInt32Array) -> PackedVector3Array:
	var arrays := body.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var each := bones.size() / points.size()
	var moved := []
	for bind in body.skin.get_bind_count():
		moved.append(skeleton.get_bone_global_pose(skeleton.find_bone(_bound_bone(body.skin, skeleton, bind))) * body.skin.get_bind_pose(bind))
	var out := PackedVector3Array()
	for v in wanted:
		var at := Vector3.ZERO
		for k in each:
			var weight := weights[v * each + k]
			if weight > 0.0:
				at += (moved[bones[v * each + k]] as Transform3D) * points[v] * weight
		out.append(at)
	return out
