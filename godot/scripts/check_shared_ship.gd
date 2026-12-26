class_name WfSharedShipCheck
extends WfInspectionCheck
## #352 headless check (-- --check-shared-ship): walk, spacewalk and helm share one loaded ship and leave it as it was loaded. Goes from the
## walk to the other perspectives and back six times, once leaving during a film mood, and compares the ship's materials, meshes, placements
## and part names before every opening with the first. The walk's own materials must be the same few on every visit. Lives on the tree root.
## Prints one WF_GODOT_SHARED_SHIP line and quits.

const ROUND_TRIPS := ["exterior", "helm", "exterior", "exterior", "helm", "exterior"]
const FILMED_TRIP := 2

func _run() -> void:
	await _opened("interior")
	var loaded := _state()
	var parts := _parts()
	var worn := _worn_by_the_walk()
	notes["ship"] = {"materials": loaded["materials"].size(), "meshes": loaded["meshes"].size(), "nodes": loaded["nodes"].size(), "parts": parts.size()}
	notes["walk_materials"] = worn
	notes["memory_mb"] = [_memory_mb()]
	var fresh := _state(ResourceLoader.load(WfSession.SHIP, "", ResourceLoader.CACHE_MODE_IGNORE_DEEP))
	_same(fresh, loaded, "after the first walk opened")
	for trip in ROUND_TRIPS.size():
		if trip == FILMED_TRIP:
			var film = get_tree().current_scene.set_view
			film.enter(0)
			film.set_mood(2)
			await _ticks(3)
		await _go(ROUND_TRIPS[trip])
		_same(fresh, _state(), "trip %d, in the %s" % [trip + 1, ROUND_TRIPS[trip]])
		if _parts() != parts:
			fail("trip %d: the %s names other ship parts than the walk" % [trip + 1, ROUND_TRIPS[trip]])
		await _go("interior")
		_same(fresh, _state(), "trip %d, back in the walk" % (trip + 1))
		if _worn_by_the_walk() != worn:
			fail("trip %d: the walk wears %s own materials, at first %s" % [trip + 1, _worn_by_the_walk(), worn])
		notes["memory_mb"].append(_memory_mb())
	_end()

func _go(to: String) -> void:
	WfSession.switch(to)
	await _opened(to)

func _opened(perspective: String) -> void:
	while WfSession.perspective != perspective or get_tree().current_scene == null or not get_tree().current_scene.is_node_ready():
		await get_tree().process_frame
	await _ticks(10)

func _memory_mb() -> float:
	return snappedf(OS.get_static_memory_usage() / 1e6, 0.1)

func _parts() -> Dictionary:
	var out := {}
	for entry in WfSession._index:
		if is_instance_valid(entry[0]):
			out[String(entry[0].name)] = WfSession.component(String(entry[0].name))[0]
	return out

func _worn_by_the_walk() -> Dictionary:
	var dressed := {}
	var lamps := {}
	for mesh: MeshInstance3D in get_tree().current_scene.ship.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.get_surface_override_material_count():
			var own := mesh.get_surface_override_material(i) as BaseMaterial3D
			if own in WfSession.walk_materials.values():
				dressed[own] = true
			elif own != null and own.emission_enabled and own.resource_name.begins_with("Runtime_WF_MAT"):
				lamps[own] = true
	return {"dressed": dressed.size(), "lamps": lamps.size(), "kept": WfSession.walk_materials.size()}

func _state(scene: PackedScene = WfSession.ship_scene()) -> Dictionary:
	var out := {"materials": {}, "meshes": {}, "nodes": {}}
	var root := scene.instantiate()
	var seen := {}
	for node: Node in [root] + root.find_children("*", "", true, false):
		var at := str(root.get_path_to(node))
		if node is Node3D:
			out["nodes"][at] = hash([node.transform, node.visible, node.get_child_count()])
		if node is MeshInstance3D:
			out["meshes"][at] = hash([node.mesh.get_surface_count(), node.mesh.get_aabb()])
			for i in node.mesh.get_surface_count():
				var worn: Material = node.get_active_material(i)
				if worn != null and not seen.has(worn):
					seen[worn] = true
					out["materials"]["%s #%d" % [worn.resource_name, seen.size()]] = _look_of(worn)
	root.free()
	return out

func _look_of(material: Material) -> Dictionary:
	var look := {}
	for property in material.get_property_list():
		if property["usage"] & PROPERTY_USAGE_STORAGE:
			var value = material.get(property["name"])
			look[property["name"]] = value.get_class() if value is Object else str(value)
	return look

func _same(before: Dictionary, now: Dictionary, when: String) -> void:
	for kind in before:
		var changed: Array = before[kind].keys().filter(func(k): return before[kind][k] != now[kind].get(k))
		if not changed.is_empty() or before[kind].size() != now[kind].size():
			fail("%s: %d of %d shared ship %s changed, such as %s" % [when, changed.size(), before[kind].size(), kind, changed.slice(0, 3)])

func _end() -> void:
	print("WF_GODOT_SHARED_SHIP " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
