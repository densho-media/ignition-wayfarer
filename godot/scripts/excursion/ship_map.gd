class_name WfShipMap
extends Control
## The walk's 3D ship map, opened over the view: both rings' walking circuits, their crew tubes, the trunk, the tour's checkpoints and you,
## drawn from the rig (circuit points, body lines) in its own small world. Drag turns it, the wheel or a pinch zooms, a tap on a checkpoint
## shows the way there along the habitat's route and its length; "Guide me there" points the tour at it. While the map is open the body
## stands still and the ship's own view is not drawn. Display only.

const TUBE_M := 0.35
const PATH_M := 0.6
const PIN_M := 1.6
const PICK_PX := 48.0
const HOLOGRAM := preload("res://shaders/map_hologram.gdshader")
const HULL_TINT := Color(0.30, 0.62, 0.85)
const HULL_STRENGTH := 0.85
const RING_STRENGTH := 0.8
const HULL_FROM_RADIUS_M := 0.12
const BACKGROUND := Color(0.012, 0.02, 0.038)
const WHOLE_SHIP_M := 400.0
const UPRIGHT_FARTHER := 1.18
const NAMES_SIZED_FOR_PX := 640.0
const BESIDE_THE_LIST := 0.13
const OVER_THE_CAPTION := 0.09
const NAMES_BESIDE_RING_M := 7.0
const RINGS_M := 105.0
const ROOMS_NAMED_WITHIN_M := 170.0
const RING_COLORS := [Color(0.35, 0.80, 0.95), Color(0.75, 0.62, 1.0)]
const TRUNK_COLOR := Color(0.70, 0.74, 0.80)
const YOU_COLOR := Color(1.0, 1.0, 1.0)

var host                                  # the scene with a `tour` (WfExcursion, WfEvaOps)
var view := SubViewportContainer.new()
var sub := SubViewport.new()
var cam := Camera3D.new()
var root := Node3D.new()
var pins: Array = []                      # {i, node, sphere}
var you := MeshInstance3D.new()
var you_label: Label3D
var path_node := MeshInstance3D.new()
var title := Label.new()
var caption := Label.new()
var go := Button.new()
var close := Button.new()
var stops := RichTextLabel.new()          # the walk's checklist: a tap on a row shows the way there
var stops_button := Button.new()
var zoom := Button.new()
var room_labels: Array = []               # {label, id of its checkpoint}
var place_labels: Array = []
var ring_labels: Array = []
var learning_dots: Array = []
var ship_drawn := false
var ship_centre := Vector3.ZERO
var rings_centre := Vector3.ZERO
var whole_ship := true
var stops_shown := true
var selected := -1
var yaw := 0.35
var pitch := 0.4
var dist := 150.0
var focus := Vector3.ZERO
var _drag_from := Vector2.INF
var _pinch := {}
var _path_t := 0.0

func _init(h) -> void:
	host = h
	visible = false
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.01, 0.015, 0.03, 0.96)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	view.stretch = true
	view.set_anchors_preset(Control.PRESET_FULL_RECT)
	view.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(view)
	sub.own_world_3d = true
	sub.transparent_bg = not _is_walk()
	sub.msaa_3d = Viewport.MSAA_2X
	sub.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	view.add_child(sub)
	sub.add_child(root)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR if _is_walk() else Environment.BG_CLEAR_COLOR
	env.environment.background_color = BACKGROUND
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(1, 1, 1)
	root.add_child(env)
	cam.far = 2000.0
	cam.fov = 50.0
	root.add_child(cam)
	view.gui_input.connect(_on_view_input)
	_build_static()
	you.mesh = _sphere(PIN_M * 0.75 * mark_scale())
	you.material_override = _flat(YOU_COLOR)
	root.add_child(you)
	you_label = _label("You", YOU_COLOR)
	you_label.position = Vector3(0, 3.0 * mark_scale(), 0)
	you.add_child(you_label)
	root.add_child(path_node)
	_build_pins()
	_ui()

func _is_walk() -> bool:
	return host is WfExcursion

# ---- what the exterior map changes -----------------------------------------------------------------------------------------------------------

func mark_scale() -> float:
	return 1.0

func reach_out() -> Vector2:
	return Vector2(25.0, 400.0)

func names_all() -> bool:
	return false

func you_are() -> Vector3:
	return host.actor.global_position

func place_state(cp: Dictionary, way_m: float) -> String:
	if host.tour.is_done(cp):
		return "done"
	return "%d m on the way" % int(round(way_m)) if host.tour._available(cp) else "open after ring B's lap"

func can_guide(i: int) -> bool:
	var cp: Dictionary = host.tour.checkpoints[i]
	return not host.tour.is_done(cp) and host.tour._available(cp) and i != host.tour.suggested

# ---- the drawing -----------------------------------------------------------------------------------------------------------------------------

func _flat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c
	return m

func _sphere(r: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = 2.0 * r
	m.radial_segments = 12
	m.rings = 6
	return m

func _label(text: String, c: Color) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = 56
	l.pixel_size = 0.06 * mark_scale()
	l.outline_size = 10
	l.modulate = c
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.fixed_size = false
	return l

## A polyline as a thin square tube (one surface), so it reads at any zoom on a phone, unlike a one-pixel line.
static func tube_mesh(pts: Array, r: float, closed := false) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := pts.size() if closed else pts.size() - 1
	for i in n:
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[(i + 1) % pts.size()]
		var d := b - a
		if d.length() < 1e-4:
			continue
		var side := d.cross(Vector3.RIGHT if absf(d.normalized().dot(Vector3.RIGHT)) < 0.9 else Vector3.UP).normalized() * r
		var up := d.cross(side).normalized() * r
		var ring := [side + up, side - up, -side - up, -side + up]
		for k in 4:
			var p0: Vector3 = ring[k]
			var p1: Vector3 = ring[(k + 1) % 4]
			for v in [a + p0, b + p0, b + p1, a + p0, b + p1, a + p1]:
				st.add_vertex(v)
	return st.commit()

func _add_line(pts: Array, r: float, c: Color, closed := false) -> void:
	if pts.size() < 2:
		return
	var mi := MeshInstance3D.new()
	mi.mesh = tube_mesh(pts, r, closed)
	mi.material_override = _flat(c)
	root.add_child(mi)

func _build_static() -> void:
	var t = host.tour
	for k in 2:
		_add_line(WfDeckWay.circuit_points(t.host, k), TUBE_M, RING_COLORS[k], true)
		var access: WfLine = host.lines["ACCESS_" + "AB"[k]]
		_add_line(access.p, TUBE_M, RING_COLORS[k].darkened(0.25))
		var c: Dictionary = t._circuit(k)
		var ring_label := _label("Ring %s" % "AB"[k], RING_COLORS[k])
		ring_label.position = Vector3(float(c["centre_x_m"]), (float(c["floor_radius_m"]) + 6.0) * (1.0 if k == 0 else -1.0), 0)
		root.add_child(ring_label)
		place_labels.append(ring_label)
		ring_labels.append(ring_label)
	var board: WfLine = host.lines["BOARD"]
	_add_line(board.p, TUBE_M * 1.4, TRUNK_COLOR)
	var trunk_label := _label("Trunk", TRUNK_COLOR)
	trunk_label.position = (board.p[board.p.size() / 2] as Vector3) + Vector3(0, 4.0, 0)
	root.add_child(trunk_label)
	place_labels.append(trunk_label)
	var xs := [float(t._circuit(0)["centre_x_m"]), float(t._circuit(1)["centre_x_m"])]
	rings_centre = Vector3((xs[0] + xs[1]) * 0.5, 0, 0)
	focus = rings_centre
	_name_the_rooms()

func _name_the_rooms() -> void:
	for cp in host.tour.checkpoints:
		if not cp.has("short"):
			continue
		var l := _label(cp["short"], Color.WHITE)
		l.font_size = 34
		var outside := NAMES_BESIDE_RING_M * (-1.0 if int(cp["ring"]) == 0 else 1.0)
		l.position = (cp["p"] as Vector3) * Vector3(1.0, 1.12, 1.12) + Vector3(outside, 0, 0)
		root.add_child(l)
		room_labels.append({"label": l, "id": cp["id"]})

## The ship as a see-through hologram from the package's solids, the two rings bright in their colours. Built when the map is first opened.
func _draw_ship() -> void:
	ship_drawn = true
	var solids: Dictionary = WfEvaPkg.load_package().get("ship", {}).get("solids", {})
	if solids.is_empty():
		return
	var aft := INF
	var bow := -INF
	for part in WfEvaSolids.parts(solids):
		var triangles := WfEvaSolids.faces(solids, part, HULL_FROM_RADIUS_M)
		for v in triangles:
			aft = minf(aft, v.x)
			bow = maxf(bow, v.x)
		if part == "ring":
			for k in 2:
				_add_hologram(_nearest_ring(triangles, k), RING_COLORS[k], RING_STRENGTH)
		else:
			_add_hologram(triangles, HULL_TINT, HULL_STRENGTH)
	ship_centre = Vector3((aft + bow) * 0.5, 0, 0)
	_add_learning_points()

func _nearest_ring(triangles: PackedVector3Array, k: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	var own := float(host.tour._circuit(k)["centre_x_m"])
	var other := float(host.tour._circuit(1 - k)["centre_x_m"])
	for i in range(0, triangles.size(), 3):
		var x := (triangles[i].x + triangles[i + 1].x + triangles[i + 2].x) / 3.0
		if absf(x - own) < absf(x - other):
			out.append_array([triangles[i], triangles[i + 1], triangles[i + 2]])
	return out

func _add_hologram(triangles: PackedVector3Array, tint: Color, strength: float) -> void:
	if triangles.is_empty():
		return
	var mi := MeshInstance3D.new()
	mi.mesh = WfEvaSolids.mesh(triangles)
	var m := ShaderMaterial.new()
	m.shader = HOLOGRAM
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("strength", strength)
	mi.material_override = m
	root.add_child(mi)

func _add_learning_points() -> void:
	if host.learning == null:
		return
	for i in host.learning.stations.size():
		var dot := MeshInstance3D.new()
		dot.mesh = _sphere(PIN_M * 0.45)
		dot.material_override = _flat(WfLearning.POINT_COLOR)
		dot.position = host.learning.centre(i)
		root.add_child(dot)
		learning_dots.append(dot)

func _show_whole_ship(yes: bool) -> void:
	whole_ship = yes
	dist = (WHOLE_SHIP_M if yes else RINGS_M) * (UPRIGHT_FARTHER if size.y > size.x else 1.0)
	zoom.text = "Show the rings" if yes else "Whole ship"

## Marks and names keep their size on the screen while the walk's map zooms from the whole ship into the rings.
func _size_marks() -> void:
	var small_screen := clampf(NAMES_SIZED_FOR_PX / maxf(minf(size.x, size.y), 1.0), 1.0, 1.7)
	var k := clampf(dist / 130.0, 0.35, 3.0) * small_screen
	you.scale = Vector3.ONE * k
	for pin in pins:
		(pin["node"] as Node3D).scale = Vector3.ONE * k
	var named := dist < ROOMS_NAMED_WITHIN_M
	var t = host.tour
	for dot in learning_dots:
		dot.scale = Vector3.ONE * k
		dot.visible = named
	for l in place_labels:
		l.scale = Vector3.ONE * k
		l.visible = named or l in ring_labels
	for i in ring_labels.size():
		ring_labels[i].position.y = (float(t._circuit(i)["floor_radius_m"]) + 9.0 * k) * (1.0 if i == 0 else -1.0)
	var shown: Dictionary = t.checkpoints[selected if selected >= 0 else t.suggested]
	for r in room_labels:
		(r["label"] as Label3D).scale = Vector3.ONE * k
		(r["label"] as Label3D).visible = named
		(r["label"] as Label3D).modulate = WfHabitatTour.COLOR_NEXT if r["id"] == shown["id"] else Color.WHITE
	for pin in pins:
		(pin["node"] as Node3D).visible = named or t.checkpoints[pin["i"]]["id"] == shown["id"]
		if t.checkpoints[pin["i"]].has("short"):
			(pin["label"] as Label3D).visible = not named and t.checkpoints[pin["i"]]["id"] == shown["id"]
	cam.v_offset = -OVER_THE_CAPTION * dist if WfInput.compact() and size.x > size.y else 0.0
	cam.h_offset = -BESIDE_THE_LIST * dist if stops.visible and not WfInput.compact() else 0.0

func _build_pins() -> void:
	var t = host.tour
	for i in t.checkpoints.size():
		var cp: Dictionary = t.checkpoints[i]
		if cp["kind"] == "lap":
			continue
		var node := Node3D.new()
		node.position = cp["p"]
		var sphere := MeshInstance3D.new()
		sphere.mesh = _sphere(PIN_M * mark_scale())
		sphere.material_override = _flat(WfHabitatTour.COLOR_OPEN)
		node.add_child(sphere)
		var l := _label(str(cp["title"]), WfHabitatTour.COLOR_OPEN)
		l.position = Vector3(0, (PIN_M + 2.2) * mark_scale(), 0)
		l.font_size = 44
		node.add_child(l)
		root.add_child(node)
		pins.append({"i": i, "node": node, "sphere": sphere, "label": l})

func _paint_pins() -> void:
	var t = host.tour
	for pin in pins:
		var cp: Dictionary = t.checkpoints[pin["i"]]
		var c := WfHabitatTour.COLOR_DONE if t.is_done(cp) else (WfHabitatTour.COLOR_NEXT if pin["i"] == (selected if selected >= 0 else t.suggested) else WfHabitatTour.COLOR_OPEN)
		(pin["sphere"] as MeshInstance3D).material_override = _flat(c)
		(pin["label"] as Label3D).modulate = c
		(pin["label"] as Label3D).text = str(cp["title"])
		(pin["label"] as Label3D).visible = c == WfHabitatTour.COLOR_NEXT or names_all()

func _list_stops() -> void:
	var t = host.tour
	var rows := []
	for i in t.checkpoints.size():
		var cp: Dictionary = t.checkpoints[i]
		var shown: bool = i == (selected if selected >= 0 else t.suggested)
		var mark := "[x]" if t.is_done(cp) else ("[>]" if shown else "[ ]")
		rows.append("%s  [url=%d][color=%s]%s[/color][/url]" % [WfKeyText.rich(mark), i,
			(WfHabitatTour.COLOR_NEXT if shown else Color(0.86, 0.90, 0.95)).to_html(false), cp["title"]])
	if host.learning != null and not host.learning.stations.is_empty():
		rows.append("[color=#8fb4ff]%s[/color]" % host.learning.count_line())
	stops.text = "\n".join(rows)
	stops.reset_size()

func _choose_row(meta: Variant) -> void:
	selected = int(str(meta))
	_paint_pins()
	_update_path()

func _update_path() -> void:
	var t = host.tour
	if _is_walk():
		_list_stops()
	var i: int = selected if selected >= 0 else t.suggested
	var finished: bool = t.complete() and selected < 0
	if finished or i < 0:
		path_node.mesh = null
		caption.text = t.summary() if finished else ""
		go.visible = false
		return
	var cp: Dictionary = t.checkpoints[i]
	var pts: Array = t.path_to(cp)
	path_node.mesh = tube_mesh(pts, PATH_M * mark_scale()) if pts.size() >= 2 else null
	path_node.material_override = _flat(WfHabitatTour.COLOR_NEXT)
	var state := place_state(cp, WfDeckWay.length_m(pts))
	caption.text = "%s%s · %s" % [cp["title"], (" · " + str(cp["caption"])) if str(cp["caption"]) != "" else "", state]
	go.visible = can_guide(i)

# ---- open, close, camera ---------------------------------------------------------------------------------------------------------------------

func open() -> void:
	visible = true
	selected = -1
	if _is_walk():
		if not ship_drawn:
			_draw_ship()
		stops_shown = not WfInput.compact()
		_show_whole_ship(true)
	_layout()
	_paint_pins()
	_update_path()
	host.get_viewport().disable_3d = true

func close_map() -> void:
	visible = false
	host.get_viewport().disable_3d = false

func _process(dt: float) -> void:
	if not visible:
		return
	you.position = you_are()
	if _is_walk():
		focus = ship_centre.lerp(rings_centre, clampf(inverse_lerp(WHOLE_SHIP_M, RINGS_M * 1.4, dist), 0.0, 1.0))
		_size_marks()
	_path_t += dt
	if _path_t > 0.5:
		_path_t = 0.0
		_update_path()
	var b := Basis.from_euler(Vector3(-pitch, yaw, 0))
	cam.transform = Transform3D(b, focus + b.z * dist)

func _on_view_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		if e.pressed:
			_pinch[e.index] = e.position
		else:
			_pinch.erase(e.index)
	elif e is InputEventScreenDrag:
		if _pinch.size() >= 2:
			var keys := _pinch.keys()
			var a: Vector2 = _pinch[keys[0]]
			var b: Vector2 = _pinch[keys[1]]
			var before := a.distance_to(b)
			_pinch[e.index] = e.position
			var after := (_pinch[keys[0]] as Vector2).distance_to(_pinch[keys[1]])
			if after > 1.0:
				dist = clampf(dist * before / after, reach_out().x, reach_out().y)
			return
		_pinch[e.index] = e.position
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			dist = clampf(dist * 0.9, reach_out().x, reach_out().y)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			dist = clampf(dist / 0.9, reach_out().x, reach_out().y)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				_drag_from = e.position
			else:
				if _drag_from != Vector2.INF and e.position.distance_to(_drag_from) < 8.0:
					_pick(e.position)
				_drag_from = Vector2.INF
		accept_event()
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT and _pinch.size() < 2:
		yaw -= e.relative.x * 0.008
		pitch = clampf(pitch + e.relative.y * 0.008, -1.3, 1.3)
		accept_event()

func _pick(at: Vector2) -> void:
	var best := -1
	var best_d := PICK_PX
	for pin in pins:
		var p: Vector3 = (pin["node"] as Node3D).position
		if not (pin["node"] as Node3D).visible or cam.is_position_behind(p):
			continue
		var d := cam.unproject_position(p).distance_to(at)
		if d < best_d:
			best_d = d
			best = int(pin["i"])
	if best >= 0:
		selected = best
		_paint_pins()
		_update_path()

# ---- the panel's own controls ------------------------------------------------------------------------------------------------------------------

func _ui() -> void:
	title.text = "Ship map · drag to turn, pinch or wheel to zoom, tap a checkpoint for the way there"
	title.position = Vector2(16, 14)
	title.add_theme_font_size_override("font_size", 15)
	title.add_theme_color_override("font_outline_color", Color.BLACK)
	title.add_theme_constant_override("outline_size", 6)
	add_child(title)
	close.text = "Close map"
	close.custom_minimum_size = Vector2(120, 48)
	close.pressed.connect(close_map)
	add_child(close)
	caption.add_theme_font_size_override("font_size", 17)
	caption.add_theme_color_override("font_color", WfHabitatTour.COLOR_NEXT)
	caption.add_theme_color_override("font_outline_color", Color.BLACK)
	caption.add_theme_constant_override("outline_size", 6)
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(caption)
	go.text = "Guide me there"
	go.custom_minimum_size = Vector2(170, 48)
	go.pressed.connect(func():
		host.tour.choose(selected)
		selected = -1
		close_map())
	add_child(go)
	if _is_walk():
		_walk_ui()
	else:
		for only_in_the_walk in [stops, zoom, stops_button]:
			only_in_the_walk.visible = false
			add_child(only_in_the_walk)
	resized.connect(_layout)
	_layout()

func _walk_ui() -> void:
	stops.bbcode_enabled = true
	stops.fit_content = true
	stops.scroll_active = false
	stops.autowrap_mode = TextServer.AUTOWRAP_OFF
	stops.meta_underlined = false
	stops.add_theme_constant_override("line_separation", 7)
	stops.add_theme_stylebox_override("normal", WfKeyText.dark_panel(0.7))
	stops.meta_clicked.connect(_choose_row)
	add_child(stops)
	zoom.custom_minimum_size = Vector2(150, 48)
	zoom.pressed.connect(func(): _show_whole_ship(not whole_ship))
	add_child(zoom)
	stops_button.text = "Stops"
	stops_button.custom_minimum_size = Vector2(90, 48)
	stops_button.pressed.connect(func():
		stops_shown = not stops_shown
		_layout())
	add_child(stops_button)

func _place_walk_ui(s: Vector2, compact: bool) -> void:
	cam.keep_aspect = Camera3D.KEEP_WIDTH if s.y > s.x else Camera3D.KEEP_HEIGHT
	stops.add_theme_font_size_override("normal_font_size", 13 if compact else 16)
	stops.add_theme_constant_override("line_separation", 3 if compact else 7)
	stops.visible = stops_shown
	stops.reset_size()
	stops_button.visible = compact
	if compact:
		title.visible = false
		if s.y > s.x:
			zoom.position = Vector2(12, 70)
			stops_button.position = Vector2(12, 126)
			stops.position = Vector2(12, 182)
			caption.position.y = s.y - 150.0
			return
		stops.position = Vector2(12, 66)
		zoom.position = Vector2(s.x - zoom.custom_minimum_size.x - 14.0, s.y - 62.0)
		stops_button.position = zoom.position - Vector2(stops_button.custom_minimum_size.x + 8.0, 0)
		go.position = stops_button.position - Vector2(go.custom_minimum_size.x + 8.0, 0)
		if stops_shown:
			caption.position.x = stops.position.x + stops.size.x + 12.0
			caption.size.x = s.x - caption.position.x - 16.0
		return
	title.text = "Ship map   drag to turn, wheel to zoom, click a stop for the way there"
	stops.position = Vector2(16, 52)
	zoom.position = close.position + Vector2(-zoom.custom_minimum_size.x - 10.0, 0)
	caption.size.x = s.x - 440.0

func _layout() -> void:
	var s := size if size.x > 0.0 else Vector2(1280, 720)
	var compact: bool = WfInput.compact()
	title.text = "Ship map · drag to turn · tap a checkpoint" if compact else "Ship map · drag to turn, pinch or wheel to zoom, tap a checkpoint for the way there"
	title.size.x = s.x - 160.0
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	close.visible = not compact
	close.position = Vector2(s.x - close.custom_minimum_size.x - 14.0, 12.0)
	caption.position = Vector2(16, s.y - 118.0)
	caption.size = Vector2(s.x - 220.0 if not compact else s.x - 32.0, 60)
	go.position = Vector2(s.x - go.custom_minimum_size.x - 14.0, s.y - 66.0) if not compact else Vector2(16, s.y - 62.0)
	if _is_walk():
		_place_walk_ui(s, compact)
