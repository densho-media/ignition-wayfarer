class_name WfShipMap
extends Control
## The walk's 3D ship map, opened over the view: both rings' walking circuits, their crew tubes, the trunk, the tour's checkpoints and you,
## drawn from the rig (circuit points, body lines) in its own small world. Three signs, each named in the legend: you, the next stop and the
## other stops. Drag turns it, the wheel or a pinch zooms, a tap on a stop shows its name and the way there; "Take me there" points the tour
## at it. The spacewalk's map (WfExteriorMap) is the same map with another drawing. While the map is open the body
## stands still and the ship's own view is not drawn. Display only.

const TUBE_M := 0.35
const PATH_M := 0.6
const PIN_M := 1.6
const PICK_PX := 48.0
const HOLOGRAM := preload("res://shaders/map_hologram.gdshader")
const HULL_TINT := Color(0.30, 0.62, 0.85)
const HULL_STRENGTH := 0.85
const HULL_BEHIND_THE_RINGS := 0.12
const RING_STRENGTH := 0.8
const HULL_FROM_RADIUS_M := 0.12
const BACKGROUND := Color(0.012, 0.02, 0.038)
const WHOLE_SHIP_M := 400.0
const UPRIGHT_FARTHER := 0.95
const NAMES_SIZED_FOR_PX := 640.0
const OVER_THE_CAPTION := 0.09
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
var legend := HBoxContainer.new()
var zoom := Button.new()
var ring_labels: Array = []
var ship_drawn := false
var hull: Array[ShaderMaterial] = []
var ship_centre := Vector3.ZERO
var rings_centre := Vector3.ZERO
var whole_ship := true
var selected := -1
var yaw := 0.95
var pitch := 0.25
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
	you.material_override = _on_top(YOU_COLOR)
	root.add_child(you)
	you_label = _label("You are here", YOU_COLOR)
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

func marks_made_for_m() -> float:
	return 130.0

func reach_out() -> Vector2:
	return Vector2(25.0, 400.0)

func names_all() -> bool:
	return true

func you_are() -> Vector3:
	return host.actor.global_position

func place_state(cp: Dictionary, way_m: float) -> String:
	if host.tour.is_done(cp):
		return "done"
	return "%d m on the way" % int(round(way_m)) if host.tour._available(cp) else "open once you have been on ring B"

func can_guide(i: int) -> bool:
	var cp: Dictionary = host.tour.checkpoints[i]
	return not host.tour.is_done(cp) and host.tour._available(cp) and i != host.tour.suggested

# ---- the drawing -----------------------------------------------------------------------------------------------------------------------------

func _flat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c
	return m

func _on_top(c: Color) -> StandardMaterial3D:
	var m := _flat(c)
	m.no_depth_test = true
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
		ring_labels.append(ring_label)
	var board: WfLine = host.lines["BOARD"]
	_add_line(board.p, TUBE_M * 1.4, TRUNK_COLOR)
	var xs := [float(t._circuit(0)["centre_x_m"]), float(t._circuit(1)["centre_x_m"])]
	rings_centre = Vector3((xs[0] + xs[1]) * 0.5, 0, 0)
	focus = rings_centre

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
		if triangles.is_empty():
			continue
		for v in triangles:
			aft = minf(aft, v.x)
			bow = maxf(bow, v.x)
		if part == "ring":
			for k in 2:
				_add_hologram(_nearest_ring(triangles, k), RING_COLORS[k], RING_STRENGTH)
		else:
			hull.append(_add_hologram(triangles, HULL_TINT, HULL_STRENGTH))
	ship_centre = Vector3((aft + bow) * 0.5, 0, 0)

func _nearest_ring(triangles: PackedVector3Array, k: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	var own := float(host.tour._circuit(k)["centre_x_m"])
	var other := float(host.tour._circuit(1 - k)["centre_x_m"])
	for i in range(0, triangles.size(), 3):
		var x := (triangles[i].x + triangles[i + 1].x + triangles[i + 2].x) / 3.0
		if absf(x - own) < absf(x - other):
			out.append_array([triangles[i], triangles[i + 1], triangles[i + 2]])
	return out

func _add_hologram(triangles: PackedVector3Array, tint: Color, strength: float) -> ShaderMaterial:
	var mi := MeshInstance3D.new()
	mi.mesh = WfEvaSolids.mesh(triangles)
	var m := ShaderMaterial.new()
	m.shader = HOLOGRAM
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("strength", strength)
	mi.material_override = m
	root.add_child(mi)
	return m

func _show_whole_ship(yes: bool) -> void:
	whole_ship = yes
	dist = (WHOLE_SHIP_M if yes else RINGS_M) * (UPRIGHT_FARTHER if size.y > size.x else 1.0)
	zoom.text = "Show the rings" if yes else "Whole ship"
	zoom.icon = WfMenuIcons.picture("inside" if yes else "ship")
	_layout()

## Marks and names keep their size on the screen while the walk's map zooms from the whole ship into the rings.
func _size_marks() -> void:
	for node: Node3D in [you] + pins.map(func(pin): return pin["node"]):
		node.scale = Vector3.ONE * _same_size_at(node.global_position)
	var named := dist < ROOMS_NAMED_WITHIN_M
	for m in hull:
		m.set_shader_parameter("strength", lerpf(HULL_BEHIND_THE_RINGS, HULL_STRENGTH, clampf(inverse_lerp(RINGS_M, WHOLE_SHIP_M, dist), 0.0, 1.0)))
	var t = host.tour
	for i in ring_labels.size():
		var k := _same_size_at(ring_labels[i].global_position)
		ring_labels[i].scale = Vector3.ONE * k
		ring_labels[i].position.y = (float(t._circuit(i)["floor_radius_m"]) + 9.0 * k) * (1.0 if i == 0 else -1.0)
	var shown: Dictionary = t.checkpoints[selected if selected >= 0 else t.suggested]
	for pin in pins:
		(pin["node"] as Node3D).visible = named or t.checkpoints[pin["i"]]["id"] == shown["id"]
	cam.v_offset = -OVER_THE_CAPTION * dist if WfInput.compact() and size.x > size.y else 0.0

## The scale that gives a mark the same size on the screen however far away it stands, larger on a small screen.
func _same_size_at(at: Vector3) -> float:
	var small_screen := clampf(NAMES_SIZED_FOR_PX / maxf(minf(size.x, size.y), 1.0), 1.0, 1.7)
	return maxf(_depth_m(at), 1.0) / marks_made_for_m() * small_screen

func _build_pins() -> void:
	var t = host.tour
	for i in t.checkpoints.size():
		var cp: Dictionary = t.checkpoints[i]
		if cp["kind"] in ["lap", "back"]:
			continue
		var node := Node3D.new()
		node.position = cp.get("on_the_map", cp["p"])
		var sphere := MeshInstance3D.new()
		sphere.mesh = _sphere(PIN_M * mark_scale())
		sphere.material_override = _on_top(WfHabitatTour.COLOR_OPEN)
		node.add_child(sphere)
		var l := _label(str(cp.get("short", cp["title"])), WfHabitatTour.COLOR_OPEN)
		l.position = Vector3(0, (PIN_M + 2.2) * mark_scale(), 0)
		l.font_size = 44
		node.add_child(l)
		root.add_child(node)
		pins.append({"i": i, "node": node, "sphere": sphere, "label": l})

func _paint_pins() -> void:
	var t = host.tour
	for pin in pins:
		var cp: Dictionary = t.checkpoints[pin["i"]]
		var c := WfHabitatTour.COLOR_NEXT if pin["i"] == (selected if selected >= 0 else t.suggested) else WfHabitatTour.COLOR_OPEN
		(pin["sphere"] as MeshInstance3D).material_override = _on_top(c)
		(pin["label"] as Label3D).modulate = c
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
	path_node.mesh = tube_mesh(pts, PATH_M * mark_scale()) if pts.size() >= 2 else null
	path_node.material_override = _flat(WfHabitatTour.COLOR_NEXT)
	var state := place_state(cp, WfDeckWay.length_m(pts))
	caption.text = "%s · %s" % [cp["title"], state]
	go.visible = can_guide(i)

# ---- open, close, camera ---------------------------------------------------------------------------------------------------------------------

func open() -> void:
	visible = true
	selected = -1
	if _is_walk():
		if not ship_drawn:
			_draw_ship()
		_show_whole_ship(false)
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
	_path_t += dt
	if _path_t > 0.5:
		_path_t = 0.0
		_update_path()
	var b := Basis.from_euler(Vector3(-pitch, yaw, 0))
	cam.transform = Transform3D(b, focus + b.z * dist)
	_size_marks()
	_part_the_labels()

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
	for l in [title, caption]:
		l.add_theme_color_override("font_outline_color", Color.BLACK)
		l.add_theme_constant_override("outline_size", 6)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(l)
	title.text = "Map"
	title.add_theme_font_size_override("font_size", 20)
	caption.add_theme_font_size_override("font_size", 17)
	caption.add_theme_color_override("font_color", WfHabitatTour.COLOR_NEXT)
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	close.text = "Close map"
	WfMenuLook.dress(close, "close")
	close.custom_minimum_size = Vector2(130, 48)
	close.pressed.connect(close_map)
	add_child(close)
	go.text = "Take me there"
	WfMenuLook.dress(go, "walk" if _is_walk() else "flight", true)
	go.custom_minimum_size = Vector2(168, 56)
	go.pressed.connect(_guide_there)
	add_child(go)
	WfMenuLook.dress(zoom, "ship")
	zoom.custom_minimum_size = Vector2(148, 48)
	zoom.pressed.connect(func(): _show_whole_ship(not whole_ship))
	zoom.visible = _is_walk()
	add_child(zoom)
	_add_legend()
	resized.connect(_layout)
	_layout()

func _guide_there() -> void:
	host.tour.choose(selected)
	selected = -1
	close_map()

func _add_legend() -> void:
	legend.mouse_filter = Control.MOUSE_FILTER_IGNORE
	legend.add_theme_constant_override("separation", 6)
	for sign_ in [["You", YOU_COLOR], ["Next stop", WfHabitatTour.COLOR_NEXT], ["Stops", WfHabitatTour.COLOR_OPEN]]:
		var name_ := Label.new()
		name_.text = sign_[0]
		name_.add_theme_font_size_override("font_size", 14)
		var dot := Panel.new()
		var round_ := StyleBoxFlat.new()
		round_.bg_color = sign_[1]
		round_.set_corner_radius_all(6)
		dot.add_theme_stylebox_override("panel", round_)
		dot.custom_minimum_size = Vector2(12, 12)
		dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var gap := Control.new()
		gap.custom_minimum_size.x = 8.0
		for part in [dot, name_, gap]:
			part.mouse_filter = Control.MOUSE_FILTER_IGNORE
			legend.add_child(part)
	add_child(legend)

func _layout() -> void:
	var s := size if size.x > 0.0 else Vector2(1280, 720)
	var compact: bool = WfInput.compact()
	var top: float = WfInput.touch.text_top() if compact else 14.0
	cam.keep_aspect = Camera3D.KEEP_WIDTH if s.y > s.x else Camera3D.KEEP_HEIGHT
	title.position = Vector2(16.0, top)
	legend.position = Vector2(16.0, top + 32.0)
	close.visible = not compact
	close.position = Vector2(s.x - close.custom_minimum_size.x - 14.0, 12.0)
	for button: Button in [go, zoom]:
		button.size = button.get_combined_minimum_size()
	go.position = Vector2(s.x - go.size.x - 14.0, s.y - go.size.y - 12.0)
	zoom.position = Vector2(s.x - zoom.size.x - 14.0, go.position.y - zoom.size.y - 8.0)
	caption.size = Vector2(minf(go.position.x - 32.0, 460.0), 84.0)
	caption.position = Vector2(16.0, s.y - caption.size.y - 16.0)

# ---- names that make room for each other -----------------------------------------------------------------------------------------------------

var label_boxes: Array[Rect2] = []       # where the names stand on the screen

const LABEL_GAP_PX := 3.0
const MARK_PX := 8.0
const LABEL_STEPS := [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6, -7, 7, -8, 8]       # lines up (negative) or down from the label's own place, nearest first

## Labels that would lie on each other move up or down; you and the chosen stop keep their place.
func _part_the_labels() -> void:
	var chosen: int = selected if selected >= 0 else host.tour.suggested
	var first := pins.filter(func(pin): return pin["i"] == chosen)
	var others := pins.filter(func(pin): return pin["i"] != chosen)
	label_boxes.clear()
	for label: Label3D in [you_label] + (first + others).map(func(pin): return pin["label"]) + ring_labels:
		if not label.is_visible_in_tree() or cam.is_position_behind(label.global_position):
			continue
		var px_per_unit := _screen_px_per_m(label.global_position) * label.pixel_size * label.global_basis.get_scale().x
		var size_px := ThemeDB.fallback_font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.font_size) * px_per_unit
		var own := Rect2(cam.unproject_position(label.global_position) - size_px * 0.5, size_px).grow(LABEL_GAP_PX)
		var place := own
		for spot: Vector2 in _places_for(own, label):
			place = Rect2(spot.clamp(Vector2.ZERO, (size - own.size).max(Vector2.ZERO)), own.size)
			if not label_boxes.any(func(box): return box.intersects(place)):
				break
		label_boxes.append(place)
		label.offset = Vector2(place.position.x - own.position.x, own.position.y - place.position.y) / px_per_unit

## Where a name may stand, nearest first: over its mark, beside it, under it, then lines above and below.
func _places_for(own: Rect2, label: Label3D) -> Array:
	var places: Array = [own.position]
	if label not in ring_labels:
		var mark := cam.unproject_position((label.get_parent() as Node3D).global_position)
		var beside := Vector2(own.size.x * 0.5 + MARK_PX, 0.0)
		var under := Vector2(0.0, own.size.y * 0.5 + MARK_PX)
		for away: Vector2 in [beside, -beside, under, beside + under, under - beside, beside - under, -beside - under]:
			places.append(mark + away - own.size * 0.5)
	return places + LABEL_STEPS.map(func(step): return own.position + Vector2(0, step * own.size.y))

func _screen_px_per_m(at: Vector3) -> float:
	var across := sub.size.x if cam.keep_aspect == Camera3D.KEEP_WIDTH else sub.size.y
	return across / (2.0 * maxf(_depth_m(at), 0.1) * tan(deg_to_rad(cam.fov) * 0.5))

func _depth_m(at: Vector3) -> float:
	return -(cam.global_transform.affine_inverse() * at).z
