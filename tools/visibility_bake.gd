extends SceneTree
## Draws every ship part in its own colour in the real walk scene, from places the eye can reach, and writes which parts showed.
## Started by tools/visibility.py; --job=scene|survey|walk|outside|pictures|contract. A door, a fitting the camera may fade, a detail with a drawing
## range and a posed figure may be away, so half of the pictures leave them out: what stands behind them is then on the list too.

const ID_SHADER := "shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled, %s;
uniform vec3 id_srgb;
void fragment() { ALBEDO = id_srgb; }"
const STEP := 8
const LOW := 24
const LEVELS := 28
const VOXEL_M := 0.25
const FROM_THE_PATH_M := 6.0
const PLACE_M := 2.4
const EYE_CLEAR_OF_WALLS_M := 0.15   # the walk's camera keeps 0.20 m (WfFollowCamera.SURFACE_GAP_M)
const CORNER_M := 0.09
const LINE_EYE_R_M := 0.35
const PIVOT_OVER_DECK_M := [1.35, 1.6]
const CAMERA_TRIES := 12
const TIMED_PICTURES := 5
const AIMED_VIEWS := 2
const COS_IN_VIEW := 0.75
const RING_SPLIT_U_M := -0.3
const SECTOR_HALF_WIDTH_M := 1.7
const SECTOR_FROM_R_M := 25.1
const TUBE_FROM_R_M := 2.3
const TRUNK_EYE_R_M := 0.8
const PASSAGE_R_M := 1.3
const ON_THE_AXIS_R_M := 1.1
const EYE_OVER_BODY_M := [0.0, 0.2, 0.4, 0.62, 0.72]
const SCENE_STEP := 0.0001
const MOVED_STATES := [[0.9, 0.5], [2.1, 1.0]]
const SIDE_LINES := ["HELM", "AIRLOCK"]
const FACES := [[Vector3.RIGHT, Vector3.UP], [Vector3.LEFT, Vector3.UP], [Vector3.UP, Vector3.BACK], [Vector3.DOWN, Vector3.FORWARD],
	[Vector3.BACK, Vector3.UP], [Vector3.FORWARD, Vector3.UP]]
const STEPS := [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]

var walk
var args := {}
var eye := Camera3D.new()
var plain := Environment.new()
var rng := RandomNumberGenerator.new()
var parts: Array = []
var part_of_node := {}
var doors: Array = []
var places := {}
var _shaders := {}
var _ball: PhysicsShapeQueryParameters3D = null

func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			args[a.get_slice("=", 0)] = a.get_slice("=", 1) if "=" in a else "1"
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.render_loop_enabled = false
	walk = (load("res://scenes/excursion.tscn") as PackedScene).instantiate()
	root.add_child(walk)
	current_scene = walk
	_begin.call_deferred()

## Classes that name an autoload do not compile together with a --script file, so they are fetched once the scene runs.
static func _game(script: String) -> GDScript:
	return load("res://scripts/%s.gd" % script)

func _begin() -> void:
	for i in 40:
		await physics_frame
	if walk.airlock_visit != null:
		_keep_whole_meshes()
		walk.airlock_visit.draw_the_chamber()
		_note_opened_meshes()
	for layer: CanvasLayer in root.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	walk.add_child(eye)
	eye.near = 0.03
	eye.far = 2000.0
	eye.current = true
	eye.cull_mask = 0xFFFFF
	for body: CollisionObject3D in root.find_children("*", "CollisionObject3D", true, false):
		body.disable_mode = CollisionObject3D.DISABLE_MODE_KEEP_ACTIVE     # a paused scene otherwise takes its walls away
	walk.process_mode = Node.PROCESS_MODE_DISABLED
	_collect_parts()
	if args["--job"] == "scene":
		_write_scene()
		quit(0)
		return
	await _survey()
	match args["--job"]:
		"survey": _write_survey()
		"walk":
			_wear_ids()
			await _walk()
		"outside":
			_wear_ids()
			await _outside()
		"pictures": await _pictures()
		"contract": _contract()
	quit(0)

# ---- the places an eye can reach ---------------------------------------------------------------------------------------------------------

func _set_doors(value_of: Callable) -> void:
	for id in walk.closures:
		walk.closures[id]["value"] = value_of.call()
	for id in walk.circ_doors:
		walk.circ_doors[id]["value"] = value_of.call()
	for id in walk.hatch:
		walk.hatch[id]["value"] = value_of.call()
	for bay in _bays():
		walk.bay_fronts.set_shut(bay, 1.0 - value_of.call())
	if "ring_places" in walk and walk.ring_places != null:
		walk.ring_places.exit_room.cover.open(value_of.call())

func _bays() -> Array:
	return walk.bay_fronts.bays if "bay_fronts" in walk else []

func _survey() -> void:
	_set_doors(func(): return 1.0)
	walk._closure_colliders()
	for i in 4:
		await physics_frame
	var boarding := _along(walk.lines["BOARD"].p).filter(func(p): return Vector2(p.y, p.z).length() > TRUNK_EYE_R_M)
	_flood("STATIONARY", _along(walk.lines["BOARD"].p), func(p): return Vector2(p.y, p.z).length() < TRUNK_EYE_R_M \
			or boarding.any(func(q): return p.distance_to(q) < PASSAGE_R_M))
	for k in 2:
		var ring: String = walk.ring_ids[k]
		var seeds := _along(walk.lines["ACCESS_" + "AB"[k]].p)
		var deck: Dictionary = walk.stages["circuit"]["RING_" + "AB"[k]]
		var bore: Dictionary = walk.stages[["access", "access_b"][k]]["tube"]
		var bore_axis := _along(bore["points_m"].map(func(q): return _game("excursion/line").g(q)))
		for q in deck["circuit_m"]:
			var on_deck: Vector3 = _game("excursion/line").g(q)
			seeds.append(on_deck - Vector3(0, on_deck.y, on_deck.z).normalized() * 1.3)
		_flood(ring, seeds, func(p): return _on_the_deck(deck, p) \
				or Vector2(p.y, p.z).length() > TUBE_FROM_R_M and bore_axis.any(func(q): return p.distance_to(q) < float(bore["clear_radius_m"])))
	for id in SIDE_LINES:
		if walk.lines.has(id):
			var way = walk.lines[id]
			var eyes := []
			for i in 200:
				var pose: Array = way.at(way.length() * i / 199.0)
				for over in EYE_OVER_BODY_M:
					eyes.append(pose[0] + pose[1] * over)
					_add_place("STATIONARY", eyes[-1])
			_flood("STATIONARY", eyes, func(p): return eyes.any(func(q): return p.distance_to(q) < LINE_EYE_R_M))

## The clear space of a ring's deck: the corridors' walking volumes, and the sectors between them from wall to wall.
static func _on_the_deck(deck: Dictionary, p: Vector3) -> bool:
	var u := p.x - float(deck["centre_x_m"])
	var r := Vector2(p.y, p.z).length()
	var t := fposmod(atan2(p.y, -p.z) - float(deck["phase_rad"]), TAU)
	for s in deck["segments"]:
		if t >= s["t_rad"][0] and t <= s["t_rad"][1]:
			return u > s["u_m"][0] and u < s["u_m"][1] and r > s["r_m"][0] and r < s["r_m"][1]
	for k in deck["segments"].size() - 1:
		var gap: Array = [deck["segments"][k]["t_rad"][1], deck["segments"][k + 1]["t_rad"][0]]
		if deck["segments"][k]["fill"] == deck["segments"][k + 1]["fill"] and t > gap[0] and t < gap[1]:
			return false
	return absf(u) < SECTOR_HALF_WIDTH_M and r > SECTOR_FROM_R_M and r < float(deck["floor_radius_m"])

static func _along(points: Array) -> Array:
	var out := []
	for i in points.size() - 1:
		var n := ceili((points[i + 1] - points[i]).length() / VOXEL_M) + 1
		for j in n:
			out.append((points[i] as Vector3).lerp(points[i + 1], float(j) / n))
	return out

## Voxels joined to the path by free steps, with every door open; at a wall a voxel counts when one of its corners is free.
func _flood(frame: String, seeds: Array, allowed: Callable) -> void:
	var near_path := {}
	for s in seeds:
		near_path[Vector3i((s / 2.0).round())] = near_path.get(Vector3i((s / 2.0).round()), []) + [s]
	var close := func(p: Vector3) -> bool:
		var c := Vector3i((p / 2.0).round())
		for x in range(-2, 3):
			for y in range(-2, 3):
				for z in range(-2, 3):
					for s in near_path.get(c + Vector3i(x, y, z), []):
						if p.distance_squared_to(s) < FROM_THE_PATH_M * FROM_THE_PATH_M:
							return true
		return false
	var seen := {}
	var edges := {}
	var open := []
	for s: Vector3 in seeds:
		var start := _voxel(s)
		var at := _middle(start)
		if seen.has(start) or not allowed.call(at):
			continue
		if not _passes(s, at):
			continue
		seen[start] = true
		open.append(start)
	while not open.is_empty():
		var here: Vector3i = open.pop_back()
		_add_place(frame, _middle(here))
		for step in STEPS:
			var next: Vector3i = here + step
			if seen.has(next) or not close.call(_middle(next)):
				continue
			if allowed.call(_middle(next)) and _passes(_middle(here), _middle(next)):
				seen[next] = true
				open.append(next)
				continue
			for corner in 8:
				var beside := _middle(next) + (Vector3(corner & 1, corner >> 1 & 1, corner >> 2) * 2.0 - Vector3.ONE) * CORNER_M
				if allowed.call(beside) and _passes(_middle(here), beside):
					edges[next] = edges.get(next, []) + [beside]
	for voxel in edges:
		if not seen.has(voxel):
			for beside in edges[voxel]:
				_add_place(frame, beside)

static func _voxel(p: Vector3) -> Vector3i:
	return Vector3i((p / VOXEL_M).floor())

static func _middle(voxel: Vector3i) -> Vector3:
	return (Vector3(voxel) + Vector3.ONE * 0.5) * VOXEL_M

## Whether a ball smaller than the camera's own gets from one point to the other, past walls and furniture.
func _passes(from: Vector3, to: Vector3) -> bool:
	if _ball == null:
		_ball = PhysicsShapeQueryParameters3D.new()
		_ball.shape = SphereShape3D.new()
		_ball.shape.radius = EYE_CLEAR_OF_WALLS_M
		_ball.collision_mask = walk.LAYER | walk.OBSTACLE_LAYER
		_ball.exclude = [walk.actor.get_rid()]
	var space: PhysicsDirectSpaceState3D = walk.get_world_3d().direct_space_state
	_ball.transform.origin = from
	_ball.motion = to - from
	if space.cast_motion(_ball)[0] < 1.0:
		return false
	_ball.transform.origin = to
	_ball.motion = Vector3.ZERO
	return space.intersect_shape(_ball, 1).is_empty()

func _place_name(frame: String, p: Vector3) -> String:
	if frame == "STATIONARY":
		var cell := Vector3i((p / PLACE_M).floor()) if Vector2(p.y, p.z).length() > ON_THE_AXIS_R_M else Vector3i(floori(p.x / PLACE_M), 99, 99)
		return "%s %d %d %d" % [frame, cell.x, cell.y, cell.z]
	var r := Vector2(p.y, p.z).length()
	if r < SECTOR_FROM_R_M:
		return "%s tube %d" % [frame, floori(r / PLACE_M)]
	var bins := roundi(TAU * 28.0 / PLACE_M)
	var side := "room" if p.x - (walk.frames[frame]["rest"] as Vector3).x > RING_SPLIT_U_M else "corridor"
	return "%s %s %d" % [frame, side, floori(fposmod(atan2(p.y, -p.z), TAU) / TAU * bins)]

func _add_place(frame: String, p: Vector3) -> void:
	var id := _place_name(frame, _middle(_voxel(p)))
	if not places.has(id):
		places[id] = {"frame": frame, "at": PackedVector3Array()}
	places[id]["at"].append(p)

func _write_survey() -> void:
	var out := {"places": {}, "voxel_m": VOXEL_M, "ring_ids": walk.ring_ids, "drum_ids": walk.drum_ids, "pictures_m": [], "helm_centre_m": [], "screens_within_m": 0.0}
	for id in places:
		var voxels := {}
		for p: Vector3 in places[id]["at"]:
			voxels[_voxel(p)] = true
		out["places"][id] = {"frame": places[id]["frame"], "points": places[id]["at"].size(), "voxels": voxels.keys().map(func(v): return [v.x, v.y, v.z])}
	for view in walk.helm_visit.VIEWS.values():
		out["pictures_m"].append([view["at"].x, view["at"].y, view["at"].z])
	var c: Vector3 = walk.helm_visit.centre
	out["helm_centre_m"] = [c.x, c.y, c.z]
	out["screens_within_m"] = walk.helm_visit.SCREENS_LIVE_WITHIN_M
	var box := AABB()
	var first := true
	for q in parts:
		if q["index"] < 0:
			continue
		var b: AABB = q["item"].global_transform * q["item"].get_aabb()
		for f in walk.frames:
			if f != "STATIONARY" and walk.frames[f]["node"].is_ancestor_of(q["item"]):
				var reach := maxf(Vector2(b.position.y, b.position.z).length(), Vector2(b.end.y, b.end.z).length())
				b = AABB(Vector3(b.position.x, -reach, -reach), Vector3(b.size.x, 2 * reach, 2 * reach))
		box = b if first else box.merge(b)
		first = false
	box = box.grow(1.0)
	out["outside_box_m"] = [box.position.x, box.position.y, box.position.z, box.size.x, box.size.y, box.size.z]
	out["managed"] = parts.filter(func(q): return q["index"] >= 0 and not q["always"]).map(func(q): return q["index"])
	out["movable"] = parts.filter(func(q): return q["index"] >= 0 and q["role"] != "").map(func(q): return [q["index"], q["role"]])
	out["model_key"] = WfSeenParts.model_key(walk.manifest)
	_store(out)

func _store(out: Dictionary) -> void:
	var f := FileAccess.open(args["--out"], FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	f.close()

# ---- what the lists were drawn from -------------------------------------------------------------------------------------------------------

## "fixed": every ship part as the walk holds it, in the frame that carries it, with all doors shut and all rings at their index: free of
## sines, so equal on every machine. "moved": where the frames and doors go, to be compared with a tolerance.
## "opened": the shapes cut open for the airlock, which the ship's file does not hold.
func _write_scene() -> void:
	var fixed := []
	var moved := []
	var opened := {}
	_pose_scene(0.0, 0.0)
	for q in parts:
		if q["index"] < 0:
			continue
		var item: GeometryInstance3D = q["item"]
		var meshes := []
		for mesh: Mesh in ([_whole[item][0], item.mesh] if _whole.has(item) else [item.mesh] if item is MeshInstance3D and item.mesh != null else []):
			var surfaces := []
			for s in mesh.get_surface_count():
				surfaces.append([mesh.surface_get_array_len(s), mesh.surface_get_array_index_len(s)])
			meshes.append([surfaces, _rounded(mesh.get_aabb().position), _rounded(mesh.get_aabb().size)])
		var carrier := _carried_by(item)
		var at: Transform3D = walk.frames[carrier]["node"].global_transform.affine_inverse() * item.global_transform
		if _whole.has(item) and item.mesh != _whole[item][0]:
			opened[str(item.name)] = _corners(item.mesh)
		fixed.append([q["index"], str(item.name), q["role"], q["always"], item.visible, meshes, _placed(at), carrier, _listed(at)])
	for state in MOVED_STATES:
		_pose_scene(state[0], state[1])
		for id in walk.frames:
			moved.append([id, _placed(walk.frames[id]["node"].global_transform)])
		for q in parts:
			if q["index"] >= 0 and q["role"] == "door":
				moved.append([str(q["item"].name), _placed(q["item"].global_transform)])
	fixed.sort_custom(func(a, b): return [a[0], a[1]] < [b[0], b[1]])
	var rest := {}
	for id in walk.frames:
		var at: Vector3 = walk.frames[id]["rest"]
		rest[id] = [at.x, at.y, at.z]
	_store({"model_key": WfSeenParts.model_key(walk.manifest), "fixed": fixed, "moved": moved, "rest_m": rest, "opened": opened})

## x y z of every triangle corner, surface by surface, in the part's own axes.
static func _corners(mesh: Mesh) -> Array:
	var surfaces := []
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var numbers := PackedFloat32Array()
		for i in (arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else range(at.size())):
			numbers.append_array([at[i].x, at[i].y, at[i].z])
		surfaces.append(Array(numbers))
	return surfaces

func _pose_scene(angle: float, open: float) -> void:
	for id in walk.frames:
		if id != "STATIONARY":
			walk.frames[id]["angle"] = angle
	_set_doors(func(): return open)
	walk._apply_mechanisms()

func _carried_by(item: Node) -> String:
	for id in walk.frames:
		if id != "STATIONARY" and walk.frames[id]["node"].is_ancestor_of(item):
			return id
	return "STATIONARY"

static func _rounded(v: Vector3) -> Array:
	return [snappedf(v.x, SCENE_STEP), snappedf(v.y, SCENE_STEP), snappedf(v.z, SCENE_STEP)]

static func _listed(t: Transform3D) -> Array:
	var out := []
	for v in [t.basis.x, t.basis.y, t.basis.z, t.origin]:
		out.append_array([v.x, v.y, v.z])
	return out

static func _placed(t: Transform3D) -> Array:
	return _rounded(t.basis.x) + _rounded(t.basis.y) + _rounded(t.basis.z) + _rounded(t.origin)

# ---- parts and their colours -------------------------------------------------------------------------------------------------------------

var _whole := {}
func _keep_whole_meshes() -> void:
	for item: MeshInstance3D in walk.ship.find_children("WF_*", "MeshInstance3D", true, false):
		_whole[item] = [item.mesh, item.visible]

func _note_opened_meshes() -> void:
	for item in _whole.keys():
		if item.mesh == _whole[item][0] and item.visible == _whole[item][1]:
			_whole.erase(item)

static func _see_through(m: Material) -> bool:
	if m is BaseMaterial3D:
		return m.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
	if m is ShaderMaterial and m.shader != null:
		return "ALPHA" in m.shader.code or "blend_" in m.shader.code
	return false

func _collect_parts() -> void:
	var figure_kind: String = _game("excursion/set_view").FIGURE_KIND
	var longest_faded_m: float = _game("excursion/nearby_fittings").LONGEST_FADED_M
	var index := {}
	var nodes: Array = walk.manifest["nodes"]
	for i in nodes.size():
		index[str(nodes[i]["node"])] = i
	var closure_nodes: Array = walk.closures.values().map(func(c): return c["node"])
	var leaves: Array = walk.circ_doors.values().map(func(d): return d["node"])
	for bay in _bays():
		leaves.append_array(bay["leaves"].map(func(leaf): return leaf["node"]))
	for item: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		var i: int = index.get(str(item.name).get_slice(".", 0), -1) if walk.ship.is_ancestor_of(item) else -1
		var q := {"item": item, "index": i, "always": i < 0, "role": ""}
		if i >= 0:
			var record: Dictionary = nodes[i]
			if not item is MeshInstance3D or item.mesh == null:
				q["always"] = true
			else:
				for s in item.mesh.get_surface_count():
					q["always"] = q["always"] or _see_through(item.get_active_material(s))
			if item.get_parent() in closure_nodes or item in leaves:
				q["role"] = "door"
			elif _whole.has(item):
				q["role"] = "airlock"
			elif str(record.get("kind", "")) == figure_kind or record.get("layer", "") == "PRODUCTION" \
					or str(record.get("zone", "")).begins_with("INTERIOR") and not record.has("light") and item.get_aabb().get_longest_axis_size() <= longest_faded_m:
				q["role"] = "may be away"
		parts.append(q)

func _id_material(i: int, m: Material) -> ShaderMaterial:
	var cull := "cull_back"
	if m is BaseMaterial3D:
		cull = ["cull_back", "cull_front", "cull_disabled"][m.cull_mode]
	elif m is ShaderMaterial and m.shader != null and "cull_disabled" in m.shader.code:
		cull = "cull_disabled"
	if not _shaders.has(cull):
		_shaders[cull] = Shader.new()
		_shaders[cull].code = ID_SHADER % cull
	var out := ShaderMaterial.new()
	out.shader = _shaders[cull]
	var n := i + 1
	out.set_shader_parameter("id_srgb", Vector3(LOW + STEP * (n % LEVELS), LOW + STEP * ((n / LEVELS) % LEVELS), LOW + STEP * (n / (LEVELS * LEVELS))) / 255.0)
	return out

func _wear_ids() -> void:
	plain.background_mode = Environment.BG_COLOR
	plain.background_color = Color.BLACK
	plain.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	eye.environment = plain
	root.msaa_3d = Viewport.MSAA_DISABLED
	root.scaling_3d_scale = 1.0
	root.use_debanding = false
	root.mesh_lod_threshold = 0.0
	for q in parts:
		var item: GeometryInstance3D = q["item"]
		if q["always"]:
			item.layers = 0
			continue
		item.material_override = null
		item.material_overlay = null
		item.layers = 1
		q["worn"] = {}
		for mesh in ([item.mesh, _whole[item][0]] if _whole.has(item) else [item.mesh]):
			var worn := []
			for s in mesh.get_surface_count():
				worn.append(_id_material(q["index"], mesh.surface_get_material(s) if mesh != item.mesh else item.get_active_material(s)))
			q["worn"][mesh] = worn
		_wear(q)

func _wear(q: Dictionary) -> void:
	var worn: Array = q["worn"][q["item"].mesh]
	for s in worn.size():
		q["item"].set_surface_override_material(s, worn[s])

## One possible state of the ship: turned rings and drums, doors anywhere or away, fittings and details there or away.
func _new_state(with_doors: bool, share_away: float) -> void:
	for id in walk.frames:
		if id != "STATIONARY":
			walk.frames[id]["angle"] = rng.randf_range(0, TAU)
	_set_doors(func(): return [0.0, 1.0, rng.randf()][rng.randi_range(0, 2)])
	walk._apply_mechanisms()
	var chamber_open := rng.randf() < 0.5
	for q in parts:
		if q["index"] < 0 or q["always"]:
			continue
		var item: MeshInstance3D = q["item"]
		match q["role"]:
			"door": item.layers = 1 if with_doors else 0
			"may be away": item.layers = 1 if rng.randf() >= share_away else 0
			"airlock":
				item.visible = _whole[item][1] or not chamber_open
				var mesh: Mesh = q["worn"].keys()[0 if chamber_open or q["worn"].size() < 2 else 1]
				if item.mesh != mesh:
					for s in item.get_surface_override_material_count():
						item.set_surface_override_material(s, null)
					item.mesh = mesh
					_wear(q)

func _ranges(on: bool) -> void:
	for q in parts:
		if q["index"] >= 0 and q["item"].has_meta("assembly"):
			if not q.has("range"):
				q["range"] = q["item"].visibility_range_end
			q["item"].visibility_range_end = q["range"] if on else 0.0

## The engine hands moved nodes to the renderer at the end of a frame; a picture drawn before that shows the state before.
func _settled() -> void:
	await process_frame

## Pixels per part in the picture: {part: pixels}.
func _seen() -> Dictionary:
	eye.force_update_transform()
	RenderingServer.force_draw(false)
	var img := root.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	var pixels := img.get_data().to_int32_array()
	pixels.sort()
	var out := {}
	var i := 0
	while i < pixels.size():
		var c := pixels[i]
		var next := pixels.bsearch(c, false)
		var r := (c & 255) - LOW
		var g := ((c >> 8) & 255) - LOW
		var b := ((c >> 16) & 255) - LOW
		if r > -4 or g > -4:
			var part := roundi(r / float(STEP)) + LEVELS * roundi(g / float(STEP)) + LEVELS * LEVELS * maxi(roundi(b / float(STEP)), 0) - 1
			out[part] = out.get(part, 0) + next - i
		i = next
	return out

# ---- the walk ----------------------------------------------------------------------------------------------------------------------------

func _mine(n: int) -> bool:
	return n % int(args.get("--of", "1")) == int(args.get("--part", "0"))

func _eye_in(place: Dictionary) -> Vector3:
	var p: Vector3 = place["at"][rng.randi_range(0, place["at"].size() - 1)]
	for i in 6:
		var beside := p + (Vector3(rng.randf(), rng.randf(), rng.randf()) - Vector3.ONE * 0.5) * VOXEL_M
		if _passes(p, beside):
			return beside
	return p

func _stand(place: Dictionary, at: Vector3) -> Transform3D:
	var f: Dictionary = walk.frames[place["frame"]]
	var up := -Vector3(0, at.y, at.z).normalized() if place["frame"] != "STATIONARY" else Vector3.UP
	return f["node"].global_transform * Transform3D(Basis.looking_at(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.UP, up), at - (f["rest"] as Vector3))

## Where the walk's own camera ends up behind a body standing in the place, in the ship at rest; the place itself when nobody can stand there.
func _camera_eye(place: Dictionary) -> Transform3D:
	if place["frame"] == "STATIONARY":
		return Transform3D(Basis.IDENTITY, Vector3.INF)
	var deck: Dictionary = walk.stages["circuit"]["RING_" + "AB"[walk.ring_ids.find(place["frame"])]]
	for i in CAMERA_TRIES:
		var p: Vector3 = place["at"][rng.randi_range(0, place["at"].size() - 1)]
		if not _on_the_deck(deck, p):
			break
		var up := -Vector3(0, p.y, p.z).normalized()
		var over_m := rng.randf_range(PIVOT_OVER_DECK_M[0], PIVOT_OVER_DECK_M[1])
		var pivot := Vector3(p.x, 0, 0) - up * (float(deck["floor_radius_m"]) - over_m)
		if not _passes(p, pivot):
			continue
		var look := Basis.looking_at(Vector3.RIGHT, up) * Basis.from_euler(Vector3(rng.randf_range(-1.2, 1.2), rng.randf_range(-PI, PI), 0))
		var camera = _game("excursion/follow_camera").new()
		if rng.randf() < 0.5:
			camera.open_room()
		return camera.follow(walk.get_world_3d().direct_space_state, walk.actor.get_rid(), pivot, look, up, float(walk.loco_params.get("camera_distance_m", 2.4)), 1.0 / 60.0)
	return Transform3D(Basis.IDENTITY, Vector3.INF)

## --aim=file: the ship changed at some spots only; see _look_again.
## --quiet=n: a place is done once n eyes in a row showed no new part (never before --least, never after --most eyes).
## --known=file: a test of baked lists; every part that shows and is not on them is reported with its pixels.
func _walk() -> void:
	if args.has("--aim"):
		await _look_again()
		return
	var out := {}
	var known: WfSeenParts = null
	var testing := args.has("--known")
	if testing:
		known = WfSeenParts.new()
		assert(known.open(walk.manifest, WfSeenParts.load_spec(args["--known"])))
	var names := places.keys()
	names.sort()
	var only: PackedStringArray = args.get("--only", "").split(",", false)
	var n := -1
	for id in names:
		if not only.is_empty() and not id.replace(" ", "_") in only:
			continue
		n += 1
		if not _mine(n):
			continue
		rng.seed = hash([id, int(args.get("--seed", "1"))])
		var seen := {}
		var lost := []
		var quiet := 0
		var eyes := 0
		var views := 0
		var from_camera_eyes := 0
		var drawn_in_full := 0
		var outside_places := []
		while eyes < int(args.get("--least", "6")) or quiet < int(args.get("--quiet", "8")) and eyes < int(args.get("--most", "60")):
			_new_state(eyes % 2 == 1, 0.5 if eyes % 4 >= 2 else 0.0)
			await _settled()
			var behind := _camera_eye(places[id]) if testing and eyes % 2 == 0 else Transform3D(Basis.IDENTITY, Vector3.INF)
			var from_camera := behind.origin != Vector3.INF
			var at := behind.origin if from_camera else _eye_in(places[id])
			var here: String = _place_name(places[id]["frame"], _middle(_voxel(at)))
			var stand := _stand(places[id], at)
			var fresh := 0
			var list := known.list_at(stand.origin, walk.frames) if testing else 0
			if testing:
				from_camera_eyes += int(from_camera)
				drawn_in_full += int(list == WfSeenParts.EVERYTHING)
				if list == WfSeenParts.EVERYTHING:
					outside_places.append([snappedf(at.x, 0.01), snappedf(at.y, 0.01), snappedf(at.z, 0.01), from_camera])
					eyes += 1
					continue
				eye.fov = 75.0
				var turn := rng.randf_range(0, TAU)
				for h in 5:
					eye.global_transform = stand * Transform3D(Basis(Vector3.UP, turn + TAU * h / 5.0) * Basis(Vector3.RIGHT, rng.randf_range(-1.2, 1.2)), Vector3.ZERO)
					var picture := _seen()
					views += 1
					for part in picture:
						if not known.contains(list, part):
							lost.append([part, picture[part], here, eyes, h, from_camera, snappedf(at.x, 0.01), snappedf(at.y, 0.01), snappedf(at.z, 0.01)])
			else:
				eye.fov = 90.0
				for face in FACES:
					eye.global_transform = stand * Transform3D(Basis.looking_at(face[0], face[1]), Vector3.ZERO)
					var picture := _seen()
					for part in picture:
						fresh += 0 if seen.has(part) else 1
						seen[part] = seen.get(part, 0) + picture[part]
			quiet = 0 if fresh > 0 else quiet + 1
			eyes += 1
		out[id] = {"eyes": eyes, "views": views, "quiet": quiet, "seen": seen, "lost": lost, "from_camera": from_camera_eyes, "drawn_in_full": drawn_in_full, "not_covered": outside_places}
		print("PLACE %s eyes %d parts %d lost %d" % [id, eyes, seen.size(), lost.size()])
	_store(out)

## Pictures toward the spots where the ship changed, from every place with a kept list ("lists"), until no part turns up that is not on it.
## Eyes that could not be there before ("fresh": voxels of a place) look all round. Writes only the parts that are missing on the list.
func _look_again() -> void:
	var aim: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args["--aim"]))
	var spots := _read_spots(aim)
	var out := {}
	var names: Array = aim["order"]
	for n in names.size():
		if not _mine(n):
			continue
		var id: String = names[n]
		rng.seed = hash([id, int(args.get("--seed", "1")), "again"])
		var known := {}
		for part in aim["lists"][id]:
			known[int(part)] = true
		var fresh := {}
		for v in aim["fresh"].get(id, []):
			fresh[Vector3i(v[0], v[1], v[2])] = true
		var added := {"frame": places[id]["frame"], "at": Array(places[id]["at"]).filter(func(p): return fresh.has(_voxel(p)))}
		var found := {}
		var eyes := [0, 0]
		var views := 0
		for all_round in [false, true]:
			var from: Dictionary = added if all_round else places[id]
			if from["at"].is_empty() or not all_round and (known.is_empty() or spots.is_empty()):
				continue
			var quiet := 0
			while eyes[int(all_round)] < int(args["--least"]) or quiet < int(args["--quiet"]) and eyes[int(all_round)] < int(args["--most"]):
				var i: int = eyes[int(all_round)]
				_new_state(i % 2 == 1, 0.5 if i % 4 >= 2 else 0.0)
				await _settled()
				var stand := _stand(from, _eye_in(from))
				var new_here := false
				eye.fov = 90.0
				for turned in _turns_all_round(stand) if all_round else _turns_toward(spots, stand.origin):
					eye.global_transform = turned
					views += 1
					var picture := _seen()
					for part in picture:
						if not known.has(part):
							new_here = new_here or not found.has(part)
							found[part] = found.get(part, 0) + picture[part]
				quiet = 0 if new_here else quiet + 1
				eyes[int(all_round)] += 1
		out[id] = {"eyes": eyes[0] + eyes[1], "views": views, "seen": found}
		print("AGAIN %s eyes %s views %d missing %d" % [id, eyes, views, found.size()])
	_store(out)

static func _turns_all_round(stand: Transform3D) -> Array:
	return FACES.map(func(face): return stand * Transform3D(Basis.looking_at(face[0], face[1]), Vector3.ZERO))

static func _read_spots(aim: Dictionary) -> Array:
	var out := []
	for frame in aim["spots"]:
		for p in aim["spots"][frame]:
			out.append([frame, Vector3(p[0], p[1], p[2])])
	return out

func _spot_now(spot: Array) -> Vector3:
	var f: Dictionary = walk.frames[spot[0]]
	return f["node"].global_transform * (spot[1] - (f["rest"] as Vector3))

## Two views at spots drawn by lot, near ones more often; the second at a spot the first does not show.
func _turns_toward(spots: Array, at: Vector3) -> Array:
	var ways: Array = spots.map(func(s): return _spot_now(s) - at)
	var out := []
	for n in AIMED_VIEWS:
		var total := 0.0
		var sums := PackedFloat64Array()
		for way: Vector3 in ways:
			total += 1.0 / (1.0 + way.length_squared())
			sums.append(total)
		if total == 0.0:
			break
		var toward: Vector3 = ways[mini(sums.bsearch(rng.randf() * total), ways.size() - 1)].normalized()
		if toward.is_zero_approx():
			toward = Vector3.RIGHT
		var turned := Transform3D(Basis.looking_at(toward, Vector3.UP if absf(toward.y) < 0.9 else Vector3.RIGHT) * Basis(Vector3.BACK, rng.randf_range(0, TAU)), at)
		out.append(turned)
		ways = ways.filter(func(way): return way.normalized().dot(toward) < COS_IN_VIEW)
	return out

# ---- the whole ship from outside ---------------------------------------------------------------------------------------------------------

## Parallel pictures from every direction show whatever any eye outside the box round the ship can see, and whatever sunlight can reach.
func _outside() -> void:
	var known: WfSeenParts = null
	var testing := args.has("--known")
	if testing:
		known = WfSeenParts.new()
		assert(known.open(walk.manifest, WfSeenParts.load_spec(args["--known"])))
	rng.seed = hash([int(args.get("--seed", "1")), args.get("--part", "0"), testing])
	var seen := {}
	var lost := []
	var fresh_by_view := []
	var picture_m := float(root.size.x) / root.size.y
	var spots := _read_spots(JSON.parse_string(FileAccess.get_file_as_string(args["--aim"]))) if args.has("--aim") else []
	for n in int(args["--most"]):
		_new_state(n % 2 == 1, 0.5 if n % 4 >= 2 else 0.0)
		await _settled()
		_ranges(testing)
		var y := rng.randf_range(-1, 1)
		var a := rng.randf_range(0, TAU)
		var away := Vector3(y, sqrt(1 - y * y) * cos(a), sqrt(1 - y * y) * sin(a))
		var focus := Vector3(rng.randf_range(-190, 180), rng.randf_range(-25, 25), rng.randf_range(-25, 25))
		if not spots.is_empty():
			focus = _spot_now(spots[rng.randi_range(0, spots.size() - 1)])
		if testing:
			var distance_m: float = [140.0, 250.0, 520.0, 1000.0, 1900.0][n % 5]
			var box: Array = known._spec["outside_box_m"]
			var out_of := AABB(Vector3(box[0], box[1], box[2]), Vector3(box[3], box[4], box[5]))
			if distance_m > 400:
				focus = Vector3(-5, 0, 0)
			while out_of.has_point(focus + away * distance_m):
				distance_m += 20.0
			eye.projection = Camera3D.PROJECTION_PERSPECTIVE
			eye.fov = 55.0
			eye.near = 1.0
			eye.far = 5000.0
			eye.look_at_from_position(focus + away * distance_m, focus, Vector3.UP if absf(away.y) < 0.95 else Vector3.RIGHT)
		else:
			eye.projection = Camera3D.PROJECTION_ORTHOGONAL
			eye.near = 1.0
			eye.far = 1500.0
			eye.size = float(args.get("--height_m", "50"))
			eye.look_at_from_position(focus + away * 600.0, focus, Vector3.UP if absf(away.y) < 0.95 else Vector3.RIGHT)
		var picture := _seen()
		var fresh := 0
		for part in picture:
			if testing:
				if not known.contains(known.list_outside(eye.global_position), part):
					lost.append([part, picture[part], n])
			else:
				fresh += 0 if seen.has(part) else 1
				seen[part] = maxi(seen.get(part, 0), picture[part])
		fresh_by_view.append(fresh)
	print("OUTSIDE views %d parts %d lost %d" % [int(args["--most"]), seen.size(), lost.size()])
	_store({"views": int(args["--most"]), "seen": seen, "lost": lost, "fresh": fresh_by_view})

# ---- real pictures: everything drawn against the list alone --------------------------------------------------------------------------------

func _pictures() -> void:
	var known := WfSeenParts.new()
	assert(known.open(walk.manifest, WfSeenParts.load_spec(args["--known"])))
	known.attach(walk.ship, walk.manifest)
	eye.cull_mask = walk.camera.cull_mask
	var names := places.keys()
	names.sort()
	var rows := []
	for n in int(args["--most"]):
		if not _mine(n):
			continue
		rng.seed = hash([n, int(args.get("--seed", "1")), "picture"])
		var id: String = names[int(float(n) * names.size() / int(args["--most"]))]
		for f in walk.frames:
			if f != "STATIONARY":
				walk.frames[f]["angle"] = rng.randf_range(0, TAU)
		_set_doors(func(): return [0.0, 1.0, rng.randf()][rng.randi_range(0, 2)])
		walk._apply_mechanisms()
		eye.fov = 75.0
		var behind := _camera_eye(places[id])
		var from_camera := behind.origin != Vector3.INF
		eye.global_transform = _stand(places[id], behind.origin if from_camera else _eye_in(places[id])) * Transform3D(Basis(Vector3.UP, rng.randf_range(0, TAU)) * Basis(Vector3.RIGHT, rng.randf_range(-0.6, 0.4)), Vector3.ZERO)
		walk.camera.global_transform = eye.global_transform
		walk._lamp_t = 1.0
		walk._update_lamps()
		await _settled()
		var pair := []
		var sent := []
		var here := known.list_at(eye.global_position, walk.frames)
		for list in [WfSeenParts.EVERYTHING, WfSeenParts.EVERYTHING, here]:
			known.show_only(list)
			for i in 2:
				RenderingServer.force_draw(false)
			var img := root.get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			pair.append(img)
			sent.append(_info())
		var frame_ms := [[], []]
		for i in 2 * TIMED_PICTURES if here != WfSeenParts.EVERYTHING else 0:
			known.show_only(here if i % 2 else WfSeenParts.EVERYTHING)
			RenderingServer.force_draw(false)
			var began := Time.get_ticks_usec()
			RenderingServer.force_draw(false)
			root.get_texture().get_image()
			frame_ms[i % 2].append((Time.get_ticks_usec() - began) / 1000.0)
		known.everything()
		rows.append({"place": id, "from_camera": from_camera, "list": here, "frame_ms": frame_ms, "noise": _difference(pair[0], pair[1]), "change": _difference(pair[0], pair[2]), "drawn": [sent[0], sent[2]]})
		if args.has("--keep") and (rows[-1]["change"][0] > 0 or n % 10 == 0):
			pair[0].save_png("%s/%03d_all.png" % [args["--keep"], n])
			pair[2].save_png("%s/%03d_list.png" % [args["--keep"], n])
		await process_frame
	_store({"pictures": rows})

func _info() -> Array:
	var out := []
	for kind in [RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME]:
		out.append(RenderingServer.viewport_get_render_info(root.get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, kind))
	return out

## [pixels that differ at all, pixels that differ by more than 8 of 255, largest difference]
static func _difference(a: Image, b: Image) -> Array:
	var x := a.get_data()
	var y := b.get_data()
	if x == y:
		return [0, 0, 0]
	var any := 0
	var clear := 0
	var most := 0
	for i in range(0, x.size(), 3):
		var d := maxi(maxi(absi(x[i] - y[i]), absi(x[i + 1] - y[i + 1])), absi(x[i + 2] - y[i + 2]))
		any += 1 if d > 0 else 0
		clear += 1 if d > 8 else 0
		most = maxi(most, d)
	return [any, clear, most]

# ---- every doubt draws everything ----------------------------------------------------------------------------------------------------------

func _contract() -> void:
	var spec := WfSeenParts.load_spec(args["--known"])
	var held := func() -> Dictionary:
		var out := {}
		for q in parts:
			out[q["item"]] = q["item"].layers
		return out
	var before: Dictionary = held.call()
	var lamps_lit := func() -> Array: return walk.ship.find_children("*", "Light3D", true, false).map(func(l): return [l.is_visible_in_tree(), l.layers, l.light_energy])
	var lit: Array = lamps_lit.call()
	var all_drawn := func(changes: Dictionary, at: Vector3, near_m := 0.03) -> bool:
		var seen := WfSeenParts.new()
		seen.open(walk.manifest, {} if changes.has("no lists") else spec.merged(changes, true))
		seen.attach(walk.ship, walk.manifest)
		seen.show_only(seen.list_at(at, walk.frames, near_m))
		return seen.shown_list == WfSeenParts.EVERYTHING and held.call() == before
	var names := places.keys()
	names.sort()
	var trusted := WfSeenParts.new()
	trusted.open(walk.manifest, spec)
	var listed := Vector3.INF
	for id in names:
		if listed == Vector3.INF and trusted.list_at(_stand(places[id], places[id]["at"][0]).origin, walk.frames) != WfSeenParts.EVERYTHING:
			listed = _stand(places[id], places[id]["at"][0]).origin
	var other_ship: Dictionary = walk.manifest.duplicate()
	other_ship["triangles"] = int(other_ship["triangles"]) + 1
	var stale := WfSeenParts.new()
	var fits := WfSeenParts.new()
	var opened := Time.get_ticks_usec()
	fits.open(walk.manifest, spec)
	fits.attach(walk.ship, walk.manifest)
	var open_ms := (Time.get_ticks_usec() - opened) / 1000.0
	fits.show_only(fits.list_at(listed, walk.frames))
	var used := fits.shown_list >= 0 and fits.parts_moved > 0
	var lamps_kept: bool = lamps_lit.call() == lit
	fits.everything()
	var restored: bool = held.call() == before
	var switches := []
	var looks := []
	for id in names:
		var at := _stand(places[id], places[id]["at"][0]).origin
		var start := Time.get_ticks_usec()
		var list := fits.list_at(at, walk.frames)
		looks.append(Time.get_ticks_usec() - start)
		start = Time.get_ticks_usec()
		fits.show_only(list)
		switches.append(Time.get_ticks_usec() - start)
	fits.everything()
	looks.sort()
	switches.sort()
	_store({"checks": {
		"lists are used where they fit": used,
		"everything() puts every layer back": restored,
		"no lamp is switched off": lamps_kept,
		"no file": WfSeenParts.load_spec("res://generated/no_such_file.json").is_empty() and all_drawn.call({"no lists": true}, listed),
		"another format": all_drawn.call({"format": 99}, listed),
		"another model key": all_drawn.call({"model_key": "x"}, listed),
		"another ship": not stale.open(other_ship, spec) and stale.list_at(listed, walk.frames) == WfSeenParts.EVERYTHING,
		"cut-off bits": all_drawn.call({"bits": str(spec["bits"]).left(400)}, listed),
		"no bits": all_drawn.call({"bits": ""}, listed),
		"eye outside every place": all_drawn.call({}, Vector3(0, 300, 0)) and all_drawn.call({}, Vector3(75, 3, 0)),
		"cut-open view": all_drawn.call({}, listed, 2.0),
		"helm eye inside the ship's box": fits.list_outside(Vector3(0, 0, 0)) == WfSeenParts.EVERYTHING,
	}, "open_and_attach_ms": open_ms, "find_list_us": [looks[looks.size() / 2], looks[-1]], "switch_us": [switches[switches.size() / 2], switches[-1]]})
