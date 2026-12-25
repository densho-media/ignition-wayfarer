class_name WfSetView
extends CanvasLayer
## Set view (issue 60): the ship as a film set. Text and figure go away, the saved cameras of each set (manifest look.film_sets,
## film_sets.py) are one key apart, the light changes mood and a picture can be saved at 4K: as seen, without background, or as depth.
## Presentation only: the body waits where it stands and every light returns to its own value on leaving.

const PICTURE := Vector2i(3840, 2160)
const LAMPS_ON := 8
const STATION_LAMP_ENERGY := 3.0
const BAR_SHOWN_S := 3.5
const DEPTH_LAYER := 1 << 19
const GUIDE_LAYER := 1 << 18
const SET_REACH_M := 4.6
const KIND_NAME := {"plain": "picture", "transparent": "no background", "depth": "depth"}
const DEPTH_SHADER := "shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float near_m; uniform float far_m;
void vertex() { POSITION = vec4(VERTEX.xy, 0.0, 1.0); }
void fragment() {
	vec4 v = INV_PROJECTION_MATRIX * vec4(vec3(SCREEN_UV, textureLod(depth_tex, SCREEN_UV, 0.0).r) * 2.0 - 1.0, 1.0);
	float grey = clamp((far_m + v.z / v.w) / (far_m - near_m), 0.0, 1.0);
	ALBEDO = vec3(grey <= 0.04045 ? grey / 12.92 : pow((grey + 0.055) / 1.055, 2.4));
}"

var host: WfExcursion
var film: Dictionary
var sets: Array
var active := false
var set_i := 0
var camera_i := 0
var mood_i := 0
var camera := Camera3D.new()
var open_button := Button.new()
var bar := PanelContainer.new()
var title := Label.new()
var camera_row := HBoxContainer.new()
var mood_row := HBoxContainer.new()
var _bar_t := 0.0
var _clock_s := 0.0
var _lamps: Array = []
var _station_lamps: Array = []
var _materials := {}
var _records := {}
var _labels: Array = []
var _inspection_light: DirectionalLight3D
var _hero_environment: Environment
var _hero_lights: Array = []
var _busy := false
var _controls_begun := false

static func requested_set() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--sets"):
			return a.trim_prefix("--sets").trim_prefix("=")
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		var hash := str(JavaScriptBridge.eval("location.hash", true))
		if hash.begins_with("#interior-sets"):
			return hash.trim_prefix("#interior-sets").trim_prefix("-")
	return "-"

static func requested() -> bool:
	return requested_set() != "-"

func _init(p_host: WfExcursion, by_name: Dictionary) -> void:
	host = p_host
	layer = 60
	film = host.manifest.get("look", {}).get("film_sets", {})
	sets = film.get("sets", [])
	for record in host.manifest["nodes"]:
		_records[record["node"]] = record
	for l in host.lamps:
		var record: Dictionary = _records[str(l.get_parent().name)]
		_lamps.append({"light": l, "class": str(record["light"]["class"]), "energy": l.light_energy, "color": l.light_color})
	for node_name in _records:
		if _records[node_name].has("light") and by_name.get(node_name) is MeshInstance3D:
			_collect_emitters(by_name[node_name], str(_records[node_name]["light"]["class"]))

	for l in host.station_root.find_children("*", "OmniLight3D", true, false):
		_station_lamps.append({"light": l, "class": "cabin", "energy": l.light_energy, "color": l.light_color})
	for m in host.station_root.find_children("*", "MeshInstance3D", true, false):
		var own := m.material_override as BaseMaterial3D
		if own != null and own.emission_enabled and own.emission_energy_multiplier >= STATION_LAMP_ENERGY:
			_materials[own] = {"class": "cabin", "energy": own.emission_energy_multiplier, "color": own.emission}

func _collect_emitters(mesh: MeshInstance3D, light_class: String) -> void:
	for i in mesh.mesh.get_surface_count():
		var m := mesh.get_active_material(i) as BaseMaterial3D
		if m != null and m.emission_enabled and not _materials.has(m):
			_materials[m] = {"class": light_class, "energy": m.emission_energy_multiplier, "color": m.emission}

func _exit_tree() -> void:
	if is_instance_valid(camera) and camera.get_parent() == null:
		camera.free()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 10
	camera.cull_mask &= ~(DEPTH_LAYER | GUIDE_LAYER)
	_build_open_button()
	_build_bar()
	if requested():
		var ids := sets.map(func(q): return str(q["id"]))
		enter(maxi(ids.find(requested_set()), 0))
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--set-stills="):
			_stills.call_deferred(a.trim_prefix("--set-stills="))

func _build_open_button() -> void:
	if not WfInput.compact():
		open_button.tooltip_text = "See the rooms as film sets: saved cameras, light moods, pictures"
	open_button.focus_mode = Control.FOCUS_NONE
	open_button.custom_minimum_size = Vector2(118, 44)
	open_button.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	open_button.pressed.connect(func(): enter(_nearest_set()))
	add_child(open_button)

func _button(text: String, tip: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	if not WfInput.compact():
		b.tooltip_text = tip
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(44, 44)
	b.pressed.connect(action)
	return b

func _build_bar() -> void:
	bar.add_theme_stylebox_override("panel", WfKeyText.dark_panel())
	bar.visible = false
	add_child(bar)
	var rows := VBoxContainer.new()
	bar.add_child(rows)
	var top := HBoxContainer.new()
	rows.add_child(top)
	top.add_child(_button("<", "Previous set (up arrow)", func(): show_camera(set_i - 1, 0)))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.custom_minimum_size.x = 210
	top.add_child(title)
	top.add_child(_button(">", "Next set (down arrow)", func(): show_camera(set_i + 1, 0)))
	top.add_child(_button("Leave", "Back to the walk (Esc)", leave))
	rows.add_child(_scrolling(camera_row))
	var moods := HBoxContainer.new()
	rows.add_child(_scrolling(moods))
	moods.add_child(mood_row)
	moods.add_child(VSeparator.new())
	moods.add_child(_button("Save picture", "4K picture (P)", func(): save("plain")))
	moods.add_child(_button("No background", "4K picture of the set without its walls (T)", func(): save("transparent")))
	moods.add_child(_button("Depth", "4K depth picture: white is near (D)", func(): save("depth")))
	for i in film.get("moods", []).size():
		mood_row.add_child(_button(film["moods"][i]["name"], "Light: %s (%d)" % [film["moods"][i]["name"], i + 1], func(): set_mood(i)))

func _scrolling(row: Control) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.custom_minimum_size.y = 48
	s.add_child(row)
	return s

func _nearest_set() -> int:
	var best := 0
	var best_m := INF
	for i in sets.size():
		var d: float = host.camera.global_position.distance_to(_pivot(sets[i]).to_global(_local(sets[i], sets[i]["cameras"][0]["at"])))
		if d < best_m:
			best_m = d
			best = i
	return best

# ---- in and out ------------------------------------------------------------------------------------------------------------------------------

func enter(i: int) -> void:
	if sets.is_empty() or active:
		return
	active = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	host.layer.visible = false
	host.walk_override = Vector3.ZERO
	host.cmd_override = 0.0
	WfInput.touch_provider = func(): return {}
	WfInput.release_touch()
	_labels = host.ship.find_children("*", "Label3D", true, false).filter(func(l): return l.visible and not l.has_meta("painted"))
	for l in _labels:
		l.visible = false
	_out_of_the_picture(host.actor)
	for sign in get_tree().get_nodes_in_group(WfExcursion.SIGN_GROUP):
		_out_of_the_picture(sign)
	if host.tour != null:
		for cp in host.tour.checkpoints:
			_out_of_the_picture(cp["marker"])
	bar.visible = true
	_ready_camera()
	show_camera(i, 0)
	set_mood(0)

func _out_of_the_picture(root: Node) -> void:
	if root != null:
		for n in root.find_children("*", "VisualInstance3D", true, false):
			if not n is Light3D:
				n.layers = GUIDE_LAYER

func _ready_camera() -> void:
	if camera.get_parent() == null:
		host.ship.add_child(camera)
		_ready_hero_light()
	camera.current = true

func leave() -> void:
	if not active:
		return
	active = false
	bar.visible = false
	host.camera.current = true
	host.layer.visible = true
	host.walk_override = Vector3.INF
	host.cmd_override = INF
	WfInput.touch_provider = host.touch_state
	for l in _labels:
		if is_instance_valid(l):
			l.visible = true
	for q in _lamps + _station_lamps:
		q["light"].light_energy = q["energy"]
		q["light"].light_color = q["color"]
	for m in _materials:
		m.emission_energy_multiplier = _materials[m]["energy"]
		m.emission = _materials[m]["color"]
	_light_the_hull(false)
	var env := host.world_env.environment
	env.ambient_light_color = Color("b6c8dc")
	env.ambient_light_energy = WfExcursion.AMBIENT_FILL
	if requested() and not _controls_begun:
		_controls_begun = true
		WfInput.begin("interior")

# ---- cameras ---------------------------------------------------------------------------------------------------------------------------------

func _frame(q: Dictionary) -> Dictionary:
	if q["frame"] == "station":
		return {"node": host.station_root, "rest": Vector3.ZERO}
	return host.frames["STATIONARY" if q["ring"] == null else host.ring_ids[int(q["ring"]) - 1]]

func _pivot(q: Dictionary) -> Node3D:
	return _frame(q)["node"]

func _local(q: Dictionary, p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2]) - (_frame(q)["rest"] as Vector3)

func show_camera(p_set: int, p_camera: int) -> void:
	set_i = posmod(p_set, sets.size())
	var q: Dictionary = sets[set_i]
	camera_i = posmod(p_camera, q["cameras"].size())
	var c: Dictionary = q["cameras"][camera_i]
	camera.reparent(_pivot(q), false)
	var at := _local(q, c["at"])
	camera.transform = Transform3D(Basis.looking_at(_local(q, c["look"]) - at, Vector3(c["up"][0], c["up"][1], c["up"][2])), at)
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = float(c["fov_deg"])
	camera.near = float(c["cut_m"])
	camera.far = 4000.0
	_light_the_hull(q["frame"] == "ship")
	title.text = "%s: %s" % [q["name"], c["name"]]
	for child in camera_row.get_children():
		child.queue_free()
	for i in q["cameras"].size():
		var b := _button(q["cameras"][i]["name"], "Camera %d of %d (left and right arrows)" % [i + 1, q["cameras"].size()], func(): show_camera(set_i, i))
		b.disabled = i == camera_i
		camera_row.add_child(b)
	_bar_t = BAR_SHOWN_S

func _ready_hero_light() -> void:
	var hero := WfHeroLook.record()
	_inspection_light = host.find_children("*", "DirectionalLight3D", true, false).pop_front()
	_hero_environment = WfHeroLook.environment(hero)
	_hero_lights = [WfHeroLook.key_light(hero), WfHeroLook.fill_light(hero)]
	for l in _hero_lights:
		l.light_cull_mask = WfExcursion.EXTERIOR_LAYER
		l.visible = false
		host.add_child(l)

func _light_the_hull(outside: bool) -> void:
	camera.environment = _hero_environment if outside else null
	_inspection_light.visible = not outside
	for l in host.sunlight:
		l.visible = not outside
	for l in _hero_lights:
		l.visible = outside

func set_mood(i: int) -> void:
	mood_i = i
	_clock_s = 0.0
	for k in mood_row.get_child_count():
		(mood_row.get_child(k) as Button).disabled = k == i
	_apply_mood()
	_bar_t = BAR_SHOWN_S

func _apply_mood() -> void:
	var mood: Dictionary = film["moods"][mood_i]
	var env := host.world_env.environment
	env.ambient_light_color = Color(mood["fill"][0], mood["fill"][1], mood["fill"][2])
	env.ambient_light_energy = float(mood["fill_energy"])
	for q in _lamps + _station_lamps:
		var rule: Dictionary = mood["classes"].get(q["class"], {})
		q["light"].light_energy = q["energy"] * _gain(rule)
		q["light"].light_color = _tint(rule, q["color"])
	for m in _materials:
		var rule: Dictionary = mood["classes"].get(_materials[m]["class"], {})
		m.emission_energy_multiplier = _materials[m]["energy"] * _gain(rule)
		m.emission = _tint(rule, _materials[m]["color"])

func _gain(rule: Dictionary) -> float:
	var g := float(rule.get("gain", 1.0))
	if rule.has("pulse_s"):
		g *= 0.35 + 0.65 * (0.5 + 0.5 * cos(TAU * _clock_s / float(rule["pulse_s"])))
	return g

func _tint(rule: Dictionary, own: Color) -> Color:
	return Color(rule["color"][0], rule["color"][1], rule["color"][2]) if rule.has("color") else own

func _light_the_set() -> void:
	var c: Dictionary = sets[set_i]["cameras"][camera_i]
	var reach := minf(float(c["cut_m"]) + 1.6, camera.global_position.distance_to(_pivot(sets[set_i]).to_global(_local(sets[set_i], c["look"]))))
	var centre := camera.global_position - camera.global_basis.z * reach
	var near := []
	for q in _lamps:
		q["light"].visible = false
		if q["light"].light_energy > 0.001:
			near.append([q["light"].global_position.distance_squared_to(centre), q["light"]])
	near.sort_custom(func(a, b): return a[0] < b[0])
	for i in mini(near.size(), LAMPS_ON):
		near[i][1].visible = true

func _process(dt: float) -> void:
	open_button.visible = not active and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and host.actor != null and host.layer.visible \
		and not (host.ship_map != null and host.ship_map.visible) and not WfInput.modal()
	var view := get_viewport().get_visible_rect().size
	open_button.text = "Set view" if WfInput.uses_touch_labels() else "Set view  F8"
	open_button.position = Vector2(view.x - open_button.size.x - 12.0, (host.ring_map.position.y + host.ring_map.size.y + 10.0) if host.ring_map != null else 74.0)
	if not active or _busy:
		return
	_clock_s += dt
	_apply_mood()
	_light_the_set()
	_bar_t -= dt
	bar.visible = _bar_t > 0.0
	bar.size = Vector2(minf(760.0, view.x - 24.0), 0.0)
	bar.position = Vector2((view.x - bar.size.x) * 0.5, view.y - bar.size.y - 12.0)

func _input(e: InputEvent) -> void:
	var key := e as InputEventKey
	if not active:
		if key != null and key.pressed and not key.echo and key.keycode == KEY_F8 and host.actor != null and not WfInput.modal():
			enter(_nearest_set())
			get_viewport().set_input_as_handled()
		return
	if e is InputEventMouse or e is InputEventScreenTouch or e is InputEventScreenDrag:
		_bar_t = BAR_SHOWN_S
		return
	get_viewport().set_input_as_handled()
	if key == null or not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_RIGHT: show_camera(set_i, camera_i + 1)
		KEY_LEFT: show_camera(set_i, camera_i - 1)
		KEY_DOWN: show_camera(set_i + 1, 0)
		KEY_UP: show_camera(set_i - 1, 0)
		KEY_P: save("plain")
		KEY_T: save("transparent")
		KEY_D: save("depth")
		KEY_ESCAPE, KEY_F8: leave()
		_:
			if key.keycode >= KEY_1 and key.keycode < KEY_1 + film["moods"].size():
				set_mood(key.keycode - KEY_1)

func _unhandled_input(_e: InputEvent) -> void:
	if active:
		get_viewport().set_input_as_handled()

# ---- pictures --------------------------------------------------------------------------------------------------------------------------------

func save(kind: String) -> void:
	if _busy:
		return
	var file := _file_name(kind)
	var image := await picture(kind)
	if OS.has_feature("web"):
		JavaScriptBridge.download_buffer(image.save_png_to_buffer(), file, "image/png")
	else:
		image.save_png("user://" + file)
	title.text = "Saved %s (%s)" % [file, KIND_NAME[kind]]
	_bar_t = BAR_SHOWN_S

func _file_name(kind: String) -> String:
	return "wayfarer-%s-%s-%s%s.png" % [sets[set_i]["id"], sets[set_i]["cameras"][camera_i]["id"], film["moods"][mood_i]["id"],
		"" if kind == "plain" else "-" + kind]

## The present camera's picture at `size`: "plain", "transparent" (a room's own fittings without its walls; elsewhere all but space) or "depth"
## (white at the near end of the camera's range_m, black at the far end).
func picture(kind: String, size := PICTURE) -> Image:
	_busy = true
	var was_paused := get_tree().paused
	get_tree().paused = true
	var view := SubViewport.new()
	view.size = size
	view.msaa_3d = Viewport.MSAA_4X if kind != "depth" else Viewport.MSAA_DISABLED
	view.world_3d = host.get_world_3d()
	view.transparent_bg = kind == "transparent"
	var shot := Camera3D.new()
	view.add_child(shot)
	add_child(view)
	shot.fov = camera.fov
	shot.near = camera.near
	shot.far = camera.far
	shot.global_transform = camera.global_transform
	shot.cull_mask = camera.cull_mask
	shot.environment = camera.environment
	var hidden: Array = []
	if kind == "transparent":
		hidden = _hide_all_but_the_set()
		shot.environment = (camera.environment if camera.environment != null else host.world_env.environment).duplicate()
		shot.environment.background_mode = Environment.BG_CLEAR_COLOR
	elif kind == "depth":
		shot.cull_mask |= DEPTH_LAYER
		shot.environment = Environment.new()
		shot.add_child(_depth_quad(sets[set_i]["cameras"][camera_i]["range_m"]))
	_light_the_set()
	if sets[set_i]["frame"] == "helm":
		host.helm_visit.draw_pictures()
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for frame in 2:
		await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	for n in hidden:
		n.visible = true
	view.queue_free()
	get_tree().paused = was_paused
	_busy = false
	return image

func _has_removable_walls(q: Dictionary) -> bool:
	return q["cameras"].any(func(c): return float(c["cut_m"]) > 1.0)

func _hide_all_but_the_set() -> Array:
	var c: Dictionary = sets[set_i]["cameras"][camera_i]
	var q: Dictionary = sets[set_i]
	var centre := _pivot(q).to_global((_local(q, c["look"]) + _local(q, c["at"])) * 0.5) if float(c["cut_m"]) < 1.0 \
		else camera.global_position - camera.global_basis.z * (float(c["cut_m"]) + 1.6)
	var hidden := []
	if not _has_removable_walls(q):
		return hidden
	for n in host.ship.find_children("*", "GeometryInstance3D", true, false):
		var zone := str(_records.get(str(n.name), {}).get("zone", ""))
		var box: AABB = n.global_transform * n.get_aabb()
		var keep: bool = zone.begins_with("INTERIOR") and box.get_center().distance_to(centre) < SET_REACH_M
		if n.visible and not keep:
			n.visible = false
			hidden.append(n)
	return hidden

func _depth_quad(range_m: Array) -> MeshInstance3D:
	var quad := MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = Vector2(2, 2)
	quad.mesh = mesh
	quad.layers = DEPTH_LAYER
	quad.extra_cull_margin = 16384.0
	quad.position.z = -1.0
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = DEPTH_SHADER
	m.set_shader_parameter("near_m", float(range_m[0]))
	m.set_shader_parameter("far_m", float(range_m[1]))
	quad.material_override = m
	return quad

## `--set-stills=<dir>` (native): every camera in every mood, plus the transparent and depth versions in daylight.
## `--stills=1920x1080` sets the size, `--stills-set=garden` one set, `--stills-moods=1` only the first moods,
## `--stills-kinds=plain,depth` only those versions.
func _stills(dir: String) -> void:
	var asked := {"--stills": "%dx%d" % [PICTURE.x, PICTURE.y], "--stills-set": "", "--stills-moods": str(film["moods"].size()),
		"--stills-kinds": ",".join(KIND_NAME.keys())}
	for a in OS.get_cmdline_user_args():
		if asked.has(a.get_slice("=", 0)):
			asked[a.get_slice("=", 0)] = a.get_slice("=", 1)
	var size := Vector2i(int(asked["--stills"].get_slice("x", 0)), int(asked["--stills"].get_slice("x", 1)))
	DirAccess.make_dir_recursive_absolute(dir)
	if not active:
		enter(0)
	for i in sets.size():
		if asked["--stills-set"] != "" and str(sets[i]["id"]) != asked["--stills-set"]:
			continue
		for k in sets[i]["cameras"].size():
			show_camera(i, k)
			for m in int(asked["--stills-moods"]):
				set_mood(m)
				for kind in (asked["--stills-kinds"].split(",") if m == 0 else ["plain"]):
					(await picture(kind, size)).save_png(dir.path_join(_file_name(kind)))
	print("WF_SETS saved ", dir)
	get_tree().quit()
