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
var path_node := MeshInstance3D.new()
var title := Label.new()
var caption := Label.new()
var go := Button.new()
var close := Button.new()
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
	sub.transparent_bg = true
	sub.msaa_3d = Viewport.MSAA_2X
	sub.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	view.add_child(sub)
	sub.add_child(root)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_CLEAR_COLOR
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
	var you_label := _label("You", YOU_COLOR)
	you_label.position = Vector3(0, 3.0 * mark_scale(), 0)
	you.add_child(you_label)
	root.add_child(path_node)
	_build_pins()
	_ui()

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
func _tube(pts: Array, r: float, closed := false) -> ArrayMesh:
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
	mi.mesh = _tube(pts, r, closed)
	mi.material_override = _flat(c)
	root.add_child(mi)

func _build_static() -> void:
	var t = host.tour
	for k in 2:
		_add_line(t._circuit_points(k), TUBE_M, RING_COLORS[k], true)
		var access: WfLine = host.lines["ACCESS_" + "AB"[k]]
		_add_line(access.p, TUBE_M, RING_COLORS[k].darkened(0.25))
		var c: Dictionary = t._circuit(k)
		var ring_label := _label("Ring %s" % "AB"[k], RING_COLORS[k])
		ring_label.position = Vector3(float(c["centre_x_m"]), (float(c["floor_radius_m"]) + 6.0) * (1.0 if k == 0 else -1.0), 0)
		root.add_child(ring_label)
	var board: WfLine = host.lines["BOARD"]
	_add_line(board.p, TUBE_M * 1.4, TRUNK_COLOR)
	var trunk_label := _label("Trunk", TRUNK_COLOR)
	trunk_label.position = (board.p[board.p.size() / 2] as Vector3) + Vector3(0, 4.0, 0)
	root.add_child(trunk_label)
	var xs := [float(t._circuit(0)["centre_x_m"]), float(t._circuit(1)["centre_x_m"])]
	focus = Vector3((xs[0] + xs[1]) * 0.5, 0, 0)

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
		(pin["label"] as Label3D).text = ("%s · done" % cp["title"]) if t.is_done(cp) else str(cp["title"])
		(pin["label"] as Label3D).visible = c == WfHabitatTour.COLOR_NEXT or names_all()

func _update_path() -> void:
	var t = host.tour
	var i: int = selected if selected >= 0 else t.suggested
	var finished: bool = t.complete() and selected < 0
	if finished or i < 0:
		path_node.mesh = null
		caption.text = t.summary() if finished else ""
		go.visible = false
		return
	var cp: Dictionary = t.checkpoints[i]
	var pts: Array = t.path_to(cp)
	path_node.mesh = _tube(pts, PATH_M * mark_scale()) if pts.size() >= 2 else null
	path_node.material_override = _flat(WfHabitatTour.COLOR_NEXT)
	var state := place_state(cp, WfHabitatTour.path_length(pts))
	caption.text = "%s%s · %s" % [cp["title"], (" · " + str(cp["caption"])) if str(cp["caption"]) != "" else "", state]
	go.visible = can_guide(i)

# ---- open, close, camera ---------------------------------------------------------------------------------------------------------------------

func open() -> void:
	visible = true
	selected = -1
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
		if cam.is_position_behind(p):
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
	resized.connect(_layout)
	_layout()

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
