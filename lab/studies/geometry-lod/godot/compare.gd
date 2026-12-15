extends SceneTree
## #126: compare two imported ship scenes as a visitor's picking and shading see them. Per MeshInstance3D: name (export ID), global
## transform, mesh AABB, surface count, LOD0 vertex and index counts and materials must be equal; positions and normals are matched
## order-independently (vertices keyed by position at 0.1 mm, or matched in world space when the transforms differ), reporting
## unmatched positions, world position deltas and the largest normal angle.
##   godot --headless --path <project> --script res://compare.gd -- <scene a> <scene b> <out.json>

func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var ra := (load(a[0]) as PackedScene).instantiate()
	var rb := (ResourceLoader.load(a[1], "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
	var ma := _index(ra)
	var mb := _index(rb)
	var out := {"nodes_a": ma.size(), "nodes_b": mb.size(), "missing": [], "extra": [], "transform_diff": 0, "aabb_diff": 0,
		"surface_diff": 0, "count_diff": 0, "material_diff": 0, "vertex_order_diff": 0, "unmatched_positions": 0,
		"normals_over_1deg": 0, "max_normal_deg": 0.0, "vertices": 0, "examples": [], "max_world_aabb_delta_m": 0.0,
		"max_world_position_delta_m": 0.0, "world_position_deltas_over_1mm": 0}
	for k in ma:
		if not mb.has(k):
			out.missing.append(k)
			continue
		var x: MeshInstance3D = ma[k]
		var y: MeshInstance3D = mb[k]
		if not _global(x).is_equal_approx(_global(y)):
			out.transform_diff += 1
		if x.mesh == null or y.mesh == null:
			continue
		var gx := _global(x)
		var gy := _global(y)
		var wa: AABB = gx * x.mesh.get_aabb()
		var wb: AABB = gy * y.mesh.get_aabb()
		out.max_world_aabb_delta_m = maxf(out.max_world_aabb_delta_m, maxf((wa.position - wb.position).abs()[(wa.position - wb.position).abs().max_axis_index()],
			(wa.end - wb.end).abs()[(wa.end - wb.end).abs().max_axis_index()]))
		if not x.mesh.get_aabb().is_equal_approx(y.mesh.get_aabb()):
			out.aabb_diff += 1
		if x.mesh.get_surface_count() != y.mesh.get_surface_count():
			out.surface_diff += 1
			continue
		for s in x.mesh.get_surface_count():
			var sa := x.mesh.surface_get_arrays(s)
			var sb := y.mesh.surface_get_arrays(s)
			var ka := _name(x.mesh.surface_get_material(s))
			if ka != _name(y.mesh.surface_get_material(s)):
				out.material_diff += 1
			var va: PackedVector3Array = sa[Mesh.ARRAY_VERTEX]
			var vb: PackedVector3Array = sb[Mesh.ARRAY_VERTEX]
			if va.size() != vb.size() or (sa[Mesh.ARRAY_INDEX] as PackedInt32Array).size() != (sb[Mesh.ARRAY_INDEX] as PackedInt32Array).size():
				out.count_diff += 1
				if out.examples.size() < 6:
					out.examples.append("%s counts %d/%d" % [k, va.size(), vb.size()])
				continue
			if va != vb:
				out.vertex_order_diff += 1
			if gx.is_equal_approx(gy):
				_match(va, sa[Mesh.ARRAY_NORMAL], vb, sb[Mesh.ARRAY_NORMAL], out, k)
			else:
				_match_world(gx, va, sa[Mesh.ARRAY_NORMAL], gy, vb, sb[Mesh.ARRAY_NORMAL], out, k)
	for k in mb:
		if not ma.has(k):
			out.extra.append(k)
	out["equal_identity"] = out.missing.is_empty() and out.extra.is_empty() and out.transform_diff == 0 and out.aabb_diff == 0 \
		and out.surface_diff == 0 and out.count_diff == 0 and out.material_diff == 0
	out["equal_names_counts_materials"] = out.missing.is_empty() and out.extra.is_empty() and out.surface_diff == 0 \
		and out.count_diff == 0 and out.material_diff == 0
	out.missing = out.missing.slice(0, 6)
	out.extra = out.extra.slice(0, 6)
	var f := FileAccess.open(a[2], FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	f.close()
	print("WF_COMPARE ", JSON.stringify(out))
	ra.free()
	rb.free()
	quit(0)

func _match(va: PackedVector3Array, na: PackedVector3Array, vb: PackedVector3Array, nb: PackedVector3Array, out: Dictionary, k: String) -> void:
	var at := {}
	for i in vb.size():
		var key := Vector3i((vb[i] * 10000.0).round())
		if not at.has(key):
			at[key] = []
		at[key].append(i)
	for i in va.size():
		out.vertices += 1
		var key := Vector3i((va[i] * 10000.0).round())
		if not at.has(key):
			out.unmatched_positions += 1
			continue
		var best := 180.0
		for j in at[key]:
			best = minf(best, rad_to_deg(na[i].angle_to(nb[j])) if na.size() > i and nb.size() > j else 0.0)
		if best > 1.0:
			out.normals_over_1deg += 1
		if best > out.max_normal_deg:
			out.max_normal_deg = best
			if best > 1.0 and out.examples.size() < 6:
				out.examples.append("%s normal %.2f deg" % [k, best])

## Transforms differ (a quantizing encoder moves offset and scale into the node): match each vertex in world space to the nearest of
## the other mesh's vertices in its own and the neighbouring 5 mm cells; the normal is compared with the closest such vertex's.
func _match_world(ga: Transform3D, va: PackedVector3Array, na: PackedVector3Array, gb: Transform3D, vb: PackedVector3Array,
		nb: PackedVector3Array, out: Dictionary, k: String) -> void:
	const CELL := 0.005
	var cells := {}
	var wb := PackedVector3Array()
	wb.resize(vb.size())
	for i in vb.size():
		wb[i] = gb * vb[i]
		var key := Vector3i((wb[i] / CELL).floor())
		if not cells.has(key):
			cells[key] = []
		cells[key].append(i)
	var nbasis_a := ga.basis.inverse().transposed()
	var nbasis_b := gb.basis.inverse().transposed()
	for i in va.size():
		out.vertices += 1
		var w := ga * va[i]
		var c := Vector3i((w / CELL).floor())
		var best_d := INF
		var best_j := -1
		for dx in [-1, 0, 1]:
			for dy in [-1, 0, 1]:
				for dz in [-1, 0, 1]:
					for j in cells.get(c + Vector3i(dx, dy, dz), []):
						var d := w.distance_to(wb[j])
						if d < best_d - 1e-7 or (absf(d - best_d) <= 1e-7 and na.size() > i and nb.size() > j \
								and (nbasis_a * na[i]).angle_to(nbasis_b * nb[j]) < (nbasis_a * na[i]).angle_to(nbasis_b * nb[best_j])):
							best_d = d
							best_j = j
		if best_j < 0:
			out.unmatched_positions += 1
			continue
		out.max_world_position_delta_m = maxf(out.max_world_position_delta_m, best_d)
		if best_d > 0.001:
			out.world_position_deltas_over_1mm += 1
		if na.size() > i and nb.size() > best_j:
			var ang := rad_to_deg((nbasis_a * na[i]).normalized().angle_to((nbasis_b * nb[best_j]).normalized()))
			if ang > 1.0:
				out.normals_over_1deg += 1
			if ang > out.max_normal_deg:
				out.max_normal_deg = ang
				if ang > 1.0 and out.examples.size() < 6:
					out.examples.append("%s normal %.2f deg" % [k, ang])

func _name(m: Material) -> String:
	return m.resource_name if m != null else ""

func _index(root: Node) -> Dictionary:
	var out := {}
	for n in root.find_children("*", "MeshInstance3D", true, false):
		out[str(root.get_path_to(n))] = n
	return out

func _global(n: Node3D) -> Transform3D:
	var t := n.transform
	var p := n.get_parent()
	while p is Node3D:
		t = (p as Node3D).transform * t
		p = p.get_parent()
	return t
