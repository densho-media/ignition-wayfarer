class_name WfSetView
extends CanvasLayer
## Set view (issue 60): the ship as a film set. Text and people go away, the saved cameras of each set (manifest look.film_sets,
## film_sets.py) are one key apart, the light changes mood, the camera can drift in a seamless loop and a picture can be saved at 4K: as
## seen, without background, or as depth.
## Presentation only: the body waits where it stands and every light returns to its own value on leaving.

const PICTURE := Vector2i(3840, 2160)
const LAMPS_ON := 8
const STATION_LAMP_ENERGY := 3.0
const BAR_SHOWN_S := 3.5
const BAR_WIDEST_PX := 1180.0
const BAR_MARGIN_PX := 12.0
const OPTIONS_WIDEST_ON_A_PHONE_PX := 420.0
const BAR_FONT_PX := 14
const BAR_FONT_PHONE_PX := 13
const BAR_ICON_PX := 18
const OUTSIDE_SUN_SHARE := 0.5
const DRIFT_LOOP_S := 10.0
const DRIFT_PUSH_SHARE := 0.12
const DRIFT_SIDE_SHARE := 0.04
const DRIFT_PUSH_INSIDE_M := 0.45
const DRIFT_SIDE_INSIDE_M := 0.10
const DEPTH_LAYER := 1 << 19
const GUIDE_LAYER := 1 << 18
const SET_REACH_M := 4.6
const FIGURE_KIND := "character"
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
var options := HFlowContainer.new()
var room_name := Label.new()
var title := Label.new()
var camera_button: Button
var mood_button: Button
var people_button: Button
var drift_button: Button
var people_shown := false
var drifting := false
var _drift_t := 0.0
var _rest_pose := Transform3D()
var _posed_figures: Array = []
var _hidden_people: Array = []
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

	_posed_figures = _records.keys().filter(func(n): return _records[n]["kind"] == FIGURE_KIND).map(func(n): return by_name.get(n))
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

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(camera) and camera.get_parent() == null:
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
	open_button.pressed.connect(open)
	add_child(open_button)

func _button(text: String, tip: String, action: Callable, icon := "") -> Button:
	var b := Button.new()
	b.text = text
	if icon != "":
		b.icon = WfMenuIcons.picture(icon)
		b.add_theme_constant_override("icon_max_width", BAR_ICON_PX)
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
	var lines := VBoxContainer.new()
	lines.add_theme_constant_override("separation", 0)
	bar.add_child(lines)
	var rooms := HFlowContainer.new()
	rooms.visible = not WfInput.compact()
	var row := options
	for flow in [rooms, row]:
		flow.add_theme_constant_override("h_separation", 0)
	var words := Theme.new()
	words.default_font_size = BAR_FONT_PHONE_PX if WfInput.compact() else BAR_FONT_PX
	lines.theme = words
	lines.add_child(rooms)
	lines.add_child(row)
	options.visible = false
	rooms.add_child(_button("", "Previous set (up arrow)", func(): show_camera(set_i - 1, 0), "previous"))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.custom_minimum_size = Vector2(150, 44)
	rooms.add_child(title)
	rooms.add_child(_button("", "Next set (down arrow)", func(): show_camera(set_i + 1, 0), "next"))
	rooms.add_child(_button("Options", "Camera, light, people and pictures", show_options, "more"))
	rooms.add_child(_button("Leave", "Back to the walk (Esc)", leave, "leave"))
	camera_button = _button("", "Next camera of this set (left and right arrows)", func(): show_camera(set_i, camera_i + 1), "film")
	mood_button = _button("", "Next light (1 to %d)" % film.get("moods", []).size(), func(): set_mood(mood_i + 1), "light")
	people_button = _button("", "Show or hide the people (H)", func(): show_people(not people_shown), "people")
	drift_button = _button("", "Let the camera drift in a %d second loop (M)" % int(DRIFT_LOOP_S), func(): drift(not drifting), "drift")
	for b in [camera_button, mood_button, people_button, drift_button]:
		row.add_child(b)
	row.add_child(_button("Save", "4K picture (P)", func(): save("plain"), "save"))
	row.add_child(_button("No background", "4K picture of the set without its walls (T)", func(): save("transparent"), "picture_cut"))
	row.add_child(_button("Depth", "4K depth picture: white is near (D)", func(): save("depth"), "depth"))
	room_name.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	room_name.visible = false
	add_child(room_name)

func show_options() -> void:
	options.visible = not options.visible
	_bar_t = BAR_SHOWN_S

## On a phone: arrows between the rooms, one button for everything else, and Close where the menu stands in every game.
func _touch_state() -> Dictionary:
	return {"move": "", "look": false, "actions": [["set.next", "Next room", "primary"], ["set.options", "Options", "nav"]], "left": [["set.previous", "Room before"]],
		"close": ["set.leave", "Close"], "panels": [bar] if bar.visible else [],
		"local": {"set.next": func(): show_camera(set_i + 1, 0), "set.previous": func(): show_camera(set_i - 1, 0), "set.options": show_options, "set.leave": leave}}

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

func open() -> void:
	enter(_nearest_set())

func enter(i: int) -> void:
	if sets.is_empty() or active:
		return
	active = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	host.layer.visible = false
	host.walk_override = Vector3.ZERO
	host.cmd_override = 0.0
	WfInput.touch_provider = _touch_state
	WfInput.release_touch()
	_labels = host.ship.find_children("*", "Label3D", true, false).filter(func(l): return l.visible and not l.has_meta("painted"))
	for l in _labels:
		l.visible = false
	for sign in get_tree().get_nodes_in_group(WfExcursion.SIGN_GROUP):
		_out_of_the_picture(sign)
	if host.tour != null:
		for cp in host.tour.checkpoints:
			_out_of_the_picture(cp["marker"])
	bar.visible = true
	_ready_camera()
	show_camera(i, 0)
	set_mood(0)
	show_people(false)
	drift(false)

func _out_of_the_picture(root: Node) -> void:
	if root != null:
		for n in root.find_children("*", "VisualInstance3D", true, false):
			if not n is Light3D:
				n.layers = GUIDE_LAYER

## The visitor, the ship's posed figures and the crew, who may still be loading when the set opens.
func _people() -> Array:
	var crew: Array = host.mentor.people() if host.mentor != null else []
	return ([host.body_vis] + crew + _posed_figures).filter(func(p): return p != null)

func show_people(shown: bool) -> void:
	people_shown = shown
	people_button.text = "People: on" if shown else "People: off"
	_place_people()
	_bar_t = BAR_SHOWN_S

func _place_people() -> void:
	for p in _people():
		if not people_shown and p.visible:
			p.visible = false
			if not _hidden_people.has(p):
				_hidden_people.append(p)
	if people_shown:
		_bring_people_back()

func _bring_people_back() -> void:
	for p in _hidden_people:
		if is_instance_valid(p):
			p.visible = true
	_hidden_people.clear()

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
	options.visible = false
	room_name.visible = false
	WfInput.overlay.corner.modulate.a = 1.0
	host.camera.current = true
	host.layer.visible = true
	host.walk_override = Vector3.INF
	host.cmd_override = INF
	WfInput.touch_provider = host.touch_state
	for l in _labels:
		if is_instance_valid(l):
			l.visible = true
	_bring_people_back()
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
	_rest_pose = camera.transform
	_drift_t = 0.0
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = float(c["fov_deg"])
	camera.near = float(c["cut_m"])
	camera.far = 4000.0
	_light_the_hull(q["frame"] == "ship")
	title.text = q["name"]
	room_name.text = q["name"]
	camera_button.text = "%s  %d/%d" % [c["name"], camera_i + 1, q["cameras"].size()]
	_bar_t = BAR_SHOWN_S

func drift(on: bool) -> void:
	drifting = on
	_drift_t = 0.0
	drift_button.text = "Drift: on" if on else "Drift: off"
	_bar_t = BAR_SHOWN_S

## One closed loop from the saved camera: a slow push toward what it looks at and a small sway, always looking at the same point. What a
## camera leaves out in front of it (cut_m) stays left out.
func _drift_camera(dt: float) -> void:
	_drift_t = fposmod(_drift_t + dt, DRIFT_LOOP_S) if drifting else 0.0
	var q: Dictionary = sets[set_i]
	var c: Dictionary = q["cameras"][camera_i]
	var look := _local(q, c["look"])
	var reach_m := look.distance_to(_rest_pose.origin)
	var inside: bool = q["frame"] != "ship"
	var push_m := minf(reach_m * DRIFT_PUSH_SHARE, DRIFT_PUSH_INSIDE_M if inside else INF) * (0.5 - 0.5 * cos(TAU * _drift_t / DRIFT_LOOP_S))
	var side_m := minf(reach_m * DRIFT_SIDE_SHARE, DRIFT_SIDE_INSIDE_M if inside else INF) * sin(TAU * _drift_t / DRIFT_LOOP_S)
	var at := _rest_pose.origin - _rest_pose.basis.z * push_m + _rest_pose.basis.x * side_m
	camera.transform = Transform3D(Basis.looking_at(look - at, Vector3(c["up"][0], c["up"][1], c["up"][2])), at)
	camera.near = maxf(float(c["cut_m"]) - push_m, 0.05)

func _ready_hero_light() -> void:
	var hero := WfHeroLook.record()
	_inspection_light = host.find_children("*", "DirectionalLight3D", true, false).pop_front()
	_hero_environment = WfHeroLook.environment(hero)
	_hero_lights = [WfHeroLook.key_light(hero), WfHeroLook.fill_light(hero)]
	_hero_lights[0].light_energy *= OUTSIDE_SUN_SHARE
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
	mood_i = posmod(i, film["moods"].size())
	_clock_s = 0.0
	mood_button.text = "Light: %s" % film["moods"][mood_i]["name"]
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
	var reach := minf(float(c["cut_m"]) + 1.6, _rest_pose.origin.distance_to(_local(sets[set_i], c["look"])))
	var centre := _pivot(sets[set_i]).to_global(_rest_pose.origin - _rest_pose.basis.z * reach)
	var near := []
	for q in _lamps:
		q["light"].visible = false
		if q["light"].light_energy > 0.001:
			near.append([q["light"].global_position.distance_squared_to(centre), q["light"]])
	near.sort_custom(func(a, b): return a[0] < b[0])
	for i in mini(near.size(), LAMPS_ON):
		near[i][1].visible = true

func _process(dt: float) -> void:
	open_button.visible = not active and not WfInput.uses_touch_labels() and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and host.actor != null and host.layer.visible \
		and not (host.ship_map != null and host.ship_map.visible) and not WfInput.modal()
	var view := get_viewport().get_visible_rect().size
	open_button.modulate.a = WfRestingControls.opacity
	open_button.text = "Set view  F8"
	open_button.position = Vector2(view.x - open_button.size.x - 12.0, (host.ring_map.position.y + host.ring_map.size.y + 10.0) if host.ring_map != null else 74.0)
	if open_button.visible and _under_a_card(open_button.get_global_rect()):
		open_button.visible = false
	if not active or _busy:
		return
	_clock_s += dt
	_apply_mood()
	_drift_camera(dt)
	_light_the_set()
	_place_people()
	_bar_t -= dt
	bar.visible = options.visible if WfInput.compact() else _bar_t > 0.0 or options.visible
	room_name.visible = WfInput.compact()
	room_name.position = Vector2(BAR_MARGIN_PX, WfInput.touch.text_top())
	_place_bar(view)

func _under_a_card(rect: Rect2) -> bool:
	var card := host._page()
	return card != null and card.get_global_rect().intersects(rect)

## Along the lower edge, right of the page's Exit link and the Controls button where those stand there.
func _place_bar(view: Vector2) -> void:
	var controls := WfInput.overlay.corner as Control
	controls.modulate.a = 1.0 if bar.visible else 0.0
	var left := controls.get_global_rect().end.x + BAR_MARGIN_PX if WfInput.overlay.controls_button.is_visible_in_tree() else BAR_MARGIN_PX
	bar.size = Vector2(minf(BAR_WIDEST_PX, view.x - left - BAR_MARGIN_PX), 0.0)
	bar.position = Vector2(maxf(left, (view.x - bar.size.x) * 0.5), view.y - bar.size.y - BAR_MARGIN_PX)
	if WfInput.compact():
		bar.size.x = minf(view.x - 2.0 * BAR_MARGIN_PX, OPTIONS_WIDEST_ON_A_PHONE_PX)
		bar.position = Vector2(BAR_MARGIN_PX, WfInput.touch.text_top() + room_name.size.y + 8.0)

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
		KEY_H: show_people(not people_shown)
		KEY_M: drift(not drifting)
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
