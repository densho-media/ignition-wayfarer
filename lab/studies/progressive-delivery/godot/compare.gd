extends SceneTree
## #116: compare two saved ship scenes node by node: names (export IDs), global transforms (scale and placement), mesh AABBs,
## surface counts, vertex and index counts per surface and material names. Prints one WF_COMPARE line (equal true only when every compared value is identical; max_position_delta_m bounds any vertex difference).
## godot --headless --path <project> --script res://lab_packs/compare.gd -- <scene a> <scene b>

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var t0 := Time.get_ticks_msec()
	var ia := (load(args[0]) as PackedScene).instantiate()
	var a := _walk(ia)
	ia.free()
	var load_a := Time.get_ticks_msec() - t0
	t0 = Time.get_ticks_msec()
	var ib := (ResourceLoader.load(args[1], "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
	var b := _walk(ib)
	ib.free()
	var load_b := Time.get_ticks_msec() - t0
	var diffs: Array = []
	var max_delta_m := 0.0
	for k in a:
		if not b.has(k):
			diffs.append("missing " + k)
		elif a[k] != b[k]:
			var parts: Array = []
			for i in maxi(a[k].size(), b[k].size()):
				if i >= a[k].size() or i >= b[k].size() or a[k][i] != b[k][i]:
					if a[k][i] is Array and b[k][i] is Array and a[k][i].size() == 5 and a[k][i][0] == b[k][i][0] \
							and a[k][i][1] == b[k][i][1] and a[k][i][2] == b[k][i][2] and a[k][i][4] == b[k][i][4]:
						var d := 0.0
						for v in a[k][i][0]:
							d = maxf(d, (a[k][i][3][v] - b[k][i][3][v]).length())
						max_delta_m = maxf(max_delta_m, d)
						parts.append([i, "positions differ by at most %.5f m" % d])
					else:
						parts.append([i, str(a[k][i]).left(200) if i < a[k].size() else null, str(b[k][i]).left(200) if i < b[k].size() else null])
			diffs.append("differs %s %s" % [k, str(parts.slice(0, 2))])
	for k in b:
		if not a.has(k):
			diffs.append("extra " + k)
	var counts := {"nodes": a.size(), "meshes": a.keys().filter(func(k): return a[k].size() > 1).size()}
	print("WF_COMPARE " + JSON.stringify({"equal": diffs.is_empty(), "nodes": counts.nodes, "mesh_nodes": counts.meshes,
		"diff_count": diffs.size(), "max_position_delta_m": max_delta_m, "diffs": diffs.slice(0, 6), "load_ms": [load_a, load_b]}))
	quit(0)

func _walk(root: Node) -> Dictionary:
	var out := {}
	var stack := [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		var key := str(root.get_path_to(n))
		var rec := []
		if n is Node3D:
			rec.append(var_to_str(_global(n)))
		if n is MeshInstance3D and n.mesh != null:
			var m: Mesh = n.mesh
			rec.append(var_to_str(m.get_aabb()))
			for s in m.get_surface_count():
				var arr := m.surface_get_arrays(s)
				var mat := m.surface_get_material(s)
				rec.append([arr[Mesh.ARRAY_VERTEX].size(), (arr[Mesh.ARRAY_INDEX] as PackedInt32Array).size(),
					mat.resource_name if mat != null else "", arr[Mesh.ARRAY_VERTEX], hash(arr[Mesh.ARRAY_INDEX])])
		out[key] = rec
		for c in n.get_children():
			stack.append(c)
	return out

func _global(n: Node3D) -> Transform3D:
	var t := n.transform
	var p := n.get_parent()
	while p is Node3D:
		t = (p as Node3D).transform * t
		p = p.get_parent()
	return t
