class_name WfShipMap
extends Control
## The one ship map of every experience, opened over the view: the ship as a hologram (WfShipHologram), every place of it inside and outside
## (WfShipPlaces), you, and the way to the place you picked or are heading for. Drag turns it, the wheel or a pinch zooms, the buttons
## choose what it shows and from which side, a tap on a place shows the way there and "Take me there" leads you along it. While the map is
## open the body stands still and the view behind it is not drawn. Display only.

const PATH_M := 0.6
const PIN_M := 1.6
const PICK_PX := 48.0
const YOU_COLOR := Color(1.0, 1.0, 1.0)
const PLACE_COLOR := Color(0.62, 0.74, 0.86)
const UPRIGHT_FARTHER := 0.95
const NAMES_SIZED_FOR_PX := 640.0
const MARKS_MADE_FOR_M := 130.0
const DOT_ON_A_SMALL_SCREEN := 0.7
const CAPTION_WIDEST_PX := 460.0
const GLIDE_S := 0.45
const PATH_EVERY_S := 0.5

var host
var guide: WfMapGuide
var view := SubViewportContainer.new()
var sub := SubViewport.new()
var cam: Camera3D
var root := Node3D.new()
var hologram: WfShipHologram = null
var pins: Array = []                      # {id, place, node, sphere, label}
var you := MeshInstance3D.new()
var you_label: Label3D
var drone_mark := MeshInstance3D.new()
var path_node := MeshInstance3D.new()
var title := Label.new()
var caption := Label.new()
var go := Button.new()
var ride := Button.new()
var no_ride := Label.new()               # why the transport drone does not come, over its button until another place is chosen
var close := Button.new()
var controls := Button.new()
var legend := HBoxContainer.new()
var stops_legend: Array = []
var to_do := WfKeyText.label(15)
var areas := HFlowContainer.new()
var angle := Button.new()
var area_buttons := {}
var ring_labels: Array = []
var selected := ""
var area := WfShipView.Area.HABITAT
var yaw := 0.95
var pitch := 0.25
var dist := 150.0
var _drag_from := Vector2.INF
var _pinch := {}
var _path_t := 0.0
var _glide: Tween = null

func _init(h, g: WfMapGuide) -> void:
	host = h
	guide = g
	visible = false
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	view.stretch = true
	view.set_anchors_preset(Control.PRESET_TOP_LEFT)
	view.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(view)
	sub.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	view.add_child(sub)
	cam = WfShipView.eye_in(sub)
	sub.add_child(root)
	view.gui_input.connect(_on_view_input)
	you.mesh = _sphere(PIN_M * 0.75)
	you.material_override = _on_top(YOU_COLOR)
	root.add_child(you)
	you_label = _label("You are here", YOU_COLOR)
	you_label.position = Vector3(0, 3.0, 0)
	you.add_child(you_label)
	drone_mark.mesh = _sphere(PIN_M * 0.75)
	drone_mark.material_override = _on_top(WfHabitatTour.COLOR_DONE)
	drone_mark.add_child(_label("Drone", WfHabitatTour.COLOR_DONE))
	(drone_mark.get_child(0) as Node3D).position = Vector3(0, 3.0, 0)
	root.add_child(drone_mark)
	root.add_child(path_node)
	_ui()

# ---- the drawing -----------------------------------------------------------------------------------------------------------------------------

func _flat(c: Color) -> StandardMaterial3D:
	return WfShipHologram._plain(c)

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
	l.pixel_size = 0.06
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

## The ship and its places, drawn when the map is first opened.
func _draw_ship() -> void:
	hologram = WfShipHologram.new()
	root.add_child(hologram)
	for k in 2:
		var ring_label := _label("Ring %s" % "AB"[k], WfShipHologram.RINGS[k])
		root.add_child(ring_label)
		ring_labels.append(ring_label)
	for place in WfShipPlaces.all():
		_add_pin(place)

func _add_pin(place: Dictionary) -> void:
	var node := Node3D.new()
	node.position = place["p"]
	var sphere := MeshInstance3D.new()
	sphere.mesh = _sphere(PIN_M)
	node.add_child(sphere)
	var name_ := _label(place["short"], PLACE_COLOR)
	name_.position = Vector3(0, PIN_M + 2.2, 0)
	name_.font_size = 44
	node.add_child(name_)
	root.add_child(node)
	pins.append({"id": place["id"], "place": place, "node": node, "sphere": sphere, "label": name_})

func shown_id() -> String:
	return selected if selected != "" else guide.next_id()

func _paint_pins() -> void:
	for pin in pins:
		var c := WfHabitatTour.COLOR_NEXT if pin["id"] == shown_id() else WfHabitatTour.COLOR_DONE if guide.is_seen(pin["id"]) \
			else WfHabitatTour.COLOR_OPEN if guide.is_a_stop(pin["id"]) else PLACE_COLOR
		(pin["sphere"] as MeshInstance3D).material_override = _on_top(c)
		(pin["label"] as Label3D).modulate = c

func _is_shown(place: Dictionary) -> bool:
	if place["id"] == shown_id():
		return true
	var ring := WfShipView.ring_of(area)
	if ring >= 0 and place["ring"] != ring:
		return false
	match place["named"]:
		WfShipPlaces.Named.ALWAYS: return dist > WfShipPlaces.OUTSIDE_SEEN_FROM_M \
			or area == WfShipView.Area.YOU and guide.here()["zone"] == WfShipPlan.OUTSIDE and you.position.distance_to(place["p"]) < WfShipPlaces.OUTSIDE_NEARBY_M
		WfShipPlaces.Named.INSIDE_VIEW: return dist < WfShipPlaces.INSIDE_SEEN_WITHIN_M
	return dist < WfShipPlaces.BAYS_SEEN_WITHIN_M

## Marks and names keep their size on the screen while the map zooms from the whole ship into a ring.
func _size_marks() -> void:
	for node: Node3D in [you, drone_mark] + pins.map(func(pin): return pin["node"]):
		node.scale = Vector3.ONE * _same_size_at(node.global_position)
	hologram.show_about(WfShipView.hull_share(dist), WfShipView.ring_of(area))
	for k in ring_labels.size():
		var scale_now := _same_size_at(ring_labels[k].global_position)
		ring_labels[k].scale = Vector3.ONE * scale_now
		ring_labels[k].position = WfShipPlan.of_the_ship().ring_centre(k) \
			+ Vector3(0, (WfShipPlan.of_the_ship().ring_radius_m(k) + 9.0 * scale_now) * (1.0 if k == 0 else -1.0), 0)
		ring_labels[k].visible = WfShipView.ring_of(area) in [-1, k]
	for pin in pins:
		(pin["node"] as Node3D).visible = _is_shown(pin["place"])
		(pin["sphere"] as Node3D).scale = Vector3.ONE * (DOT_ON_A_SMALL_SCREEN if WfInput.compact() else 1.0)

## The part of the screen no button or list lies on: the picture stands in its middle and the names stay inside it.
func free_area() -> Rect2:
	if not WfInput.compact():
		return Rect2(0.0, close.position.y + close.size.y, size.x, areas.position.y - close.position.y - close.size.y)
	if size.x > size.y:
		return Rect2(areas.position.x + areas.size.x, 0.0, size.x - areas.position.x - areas.size.x, size.y)
	var top := areas.position.y + areas.size.y
	return Rect2(0.0, top, size.x, go.position.y - top)

## The view covers the whole screen and has its middle in the middle of the free part.
func _place_the_view() -> void:
	var middle := free_area().get_center()
	view.size = 2.0 * middle.max(size - middle)
	view.position = middle - view.size * 0.5

## The scale that gives a mark the same size on the screen however far away it stands, larger on a small screen.
func _same_size_at(at: Vector3) -> float:
	var small_screen := clampf(NAMES_SIZED_FOR_PX / maxf(minf(size.x, size.y), 1.0), 1.0, 1.7)
	var narrower := tan(deg_to_rad(cam.fov) * 0.5) / tan(deg_to_rad(WfShipView.FOV_DEG) * 0.5)
	return maxf(_depth_m(at), 1.0) / MARKS_MADE_FOR_M * small_screen * narrower

func _update_path() -> void:
	_tell_the_way()
	_place_the_caption.call_deferred()

func _tell_the_way() -> void:
	var place := WfShipPlaces.by_id(shown_id())
	go.visible = selected != "" and selected != guide.next_id()
	ride.visible = selected != "" and guide.can_ride_to(place)
	no_ride.visible = ride.visible and no_ride.text != ""
	if place.is_empty():
		path_node.mesh = null
		caption.text = "Tap a place to see the way there."
		return
	var way := guide.way_to(place)
	path_node.mesh = tube_mesh(way, PATH_M * maxf(1.0, dist / MARKS_MADE_FOR_M)) if way.size() >= 2 else null
	path_node.material_override = _flat(WfHabitatTour.COLOR_NEXT)
	caption.text = "%s · %s" % [WfShipPlaces.title_in_full(place), _the_way_in_words(place, WfDeckWay.length_m(way))]

func _the_way_in_words(place: Dictionary, way_m: float) -> String:
	var starts_outside: bool = guide.here()["zone"] == WfShipPlan.OUTSIDE
	if WfShipPlaces.is_outside(place) == starts_outside:
		return "%d m on the way" % roundi(way_m)
	var outside_m := WfShipPlan.of_the_ship().metres_outside(guide.here(), place)
	if starts_outside:
		return "%d m back to the airlock, then %d m inside" % [roundi(outside_m), roundi(maxf(way_m - outside_m, 0.0))]
	return "%d m to the suits, out through the airlock%s" % [roundi(maxf(way_m - outside_m, 0.0)), ", then %d m flying" % roundi(outside_m) if roundi(outside_m) > 0 else ""]

# ---- open, close, camera ---------------------------------------------------------------------------------------------------------------------

func open() -> void:
	visible = true
	selected = ""
	no_ride.text = ""
	if hologram == null:
		_draw_ship()
	yaw = WfShipView.ANGLES[WfShipView.chosen_angle]["yaw"]
	pitch = WfShipView.ANGLES[WfShipView.chosen_angle]["pitch"]
	area = guide.starts_with() if WfShipView.chosen_area < 0 else WfShipView.chosen_area
	dist = _wanted_dist()
	cam.fov = WfShipView.fov_deg(area)
	_mark_the_view()
	_read_the_list()
	WfMenuLook.dress(go, "walk" if guide.goes_on_foot() else "flight", true)
	go.custom_minimum_size = Vector2(168, 56)
	for part in stops_legend:
		part.visible = pins.any(func(pin): return guide.is_a_stop(pin["id"]))
	_layout()
	_paint_pins()
	_place_the_marks()
	_update_path()
	host.get_viewport().disable_3d = true

func close_map() -> void:
	visible = false
	host.get_viewport().disable_3d = false

func _wanted_dist() -> float:
	var upright := size.y > size.x
	return WfShipView.FROM_M[area] * (1.0 if not upright else WfShipView.UPRIGHT_SHIP_FARTHER if area == WfShipView.Area.SHIP and WfShipView.ANGLES[WfShipView.chosen_angle]["name"] != "From the bow" else UPRIGHT_FARTHER)

func look_at_area(wanted: WfShipView.Area) -> void:
	WfShipView.chosen_area = wanted
	area = wanted
	_glide_to(yaw, pitch)

func next_angle() -> void:
	WfShipView.chosen_angle = (WfShipView.chosen_angle + 1) % WfShipView.ANGLES.size()
	var wanted: Dictionary = WfShipView.ANGLES[WfShipView.chosen_angle]
	_glide_to(yaw + angle_difference(yaw, wanted["yaw"]), wanted["pitch"])

func _glide_to(to_yaw: float, to_pitch: float) -> void:
	_mark_the_view()
	if _glide != null:
		_glide.kill()
	_glide = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	_glide.tween_property(self, "yaw", to_yaw, GLIDE_S)
	_glide.tween_property(self, "pitch", to_pitch, GLIDE_S)
	_glide.tween_property(self, "dist", _wanted_dist(), GLIDE_S)
	_glide.tween_property(cam, "fov", WfShipView.fov_deg(area), GLIDE_S)

func _by_hand() -> void:
	if _glide != null:
		_glide.kill()
		_glide = null

func _process(dt: float) -> void:
	if not visible:
		return
	_path_t += dt
	if _path_t > PATH_EVERY_S:
		_path_t = 0.0
		_update_path()
	_place_the_marks()

func _place_the_marks() -> void:
	you.position = guide.here()["p"]
	var drone_at := guide.drone_at()
	drone_mark.visible = drone_at != Vector3.INF
	if drone_mark.visible:
		drone_mark.position = drone_at
	cam.transform = WfShipView.pose(WfShipView.focus(area, dist, you.position, yaw), yaw, pitch, dist)
	_size_marks()
	_part_the_labels()

func zoom_by(factor: float) -> void:
	_by_hand()
	dist = clampf(dist * factor, WfShipView.NEAREST_M, WfShipView.FARTHEST_M)

func _on_view_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		if e.pressed:
			_pinch[e.index] = e.position
		else:
			_pinch.erase(e.index)
	elif e is InputEventScreenDrag:
		if _pinch.size() >= 2:
			var keys := _pinch.keys()
			var before := (_pinch[keys[0]] as Vector2).distance_to(_pinch[keys[1]])
			_pinch[e.index] = e.position
			var after := (_pinch[keys[0]] as Vector2).distance_to(_pinch[keys[1]])
			if after > 1.0:
				zoom_by(before / after)
			return
		_pinch[e.index] = e.position
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			zoom_by(0.9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			zoom_by(1.0 / 0.9)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				_drag_from = e.position
			else:
				if _drag_from != Vector2.INF and e.position.distance_to(_drag_from) < 8.0:
					_pick(e.position)
				_drag_from = Vector2.INF
		accept_event()
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT and _pinch.size() < 2:
		_by_hand()
		yaw -= e.relative.x * 0.008
		pitch = clampf(pitch + e.relative.y * 0.008, -WfShipView.STEEPEST, WfShipView.STEEPEST)
		accept_event()

func _pick(at: Vector2) -> void:
	var best := ""
	var best_d := PICK_PX
	for pin in pins:
		var p: Vector3 = (pin["node"] as Node3D).position
		if not (pin["node"] as Node3D).visible or cam.is_position_behind(p):
			continue
		var d := cam.unproject_position(p).distance_to(at)
		if d < best_d:
			best_d = d
			best = pin["id"]
	if best != "":
		pick(best)

func pick(id: String) -> void:
	no_ride.text = ""
	selected = id
	_paint_pins()
	_update_path()

# ---- the panel's own controls ------------------------------------------------------------------------------------------------------------------

func _ui() -> void:
	for l in [title, caption, no_ride]:
		l.add_theme_color_override("font_outline_color", Color.BLACK)
		l.add_theme_constant_override("outline_size", 6)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(l)
	title.text = "Map"
	title.add_theme_font_size_override("font_size", 20)
	caption.add_theme_font_size_override("font_size", 17)
	caption.add_theme_color_override("font_color", WfHabitatTour.COLOR_NEXT)
	no_ride.visible = false
	no_ride.add_theme_font_size_override("font_size", 17)
	no_ride.add_theme_color_override("font_color", WfHabitatTour.COLOR_NEXT)
	no_ride.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	for words: Control in [caption, no_ride, to_do]:
		words.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	add_child(to_do)
	_add_button(close, "Close map", "close", close_map)
	_add_button(controls, "Controls", "keys", WfInput.open_controls)
	_add_button(ride, "Ride the transport drone", "drone", _ride_there)
	_add_button(go, "Take me there", "walk", _guide_there)
	areas.add_theme_constant_override("h_separation", 6)
	areas.add_theme_constant_override("v_separation", 6)
	areas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(areas)
	for one in WfShipView.NAMES:
		area_buttons[one] = Button.new()
		areas.add_child(area_buttons[one])
		area_buttons[one].focus_mode = Control.FOCUS_NONE
		area_buttons[one].pressed.connect(look_at_area.bind(one))
	angle.focus_mode = Control.FOCUS_NONE
	angle.pressed.connect(next_angle)
	areas.add_child(angle)
	_add_legend()
	resized.connect(_layout)
	_layout()

func _add_button(button: Button, words: String, icon: String, act: Callable) -> void:
	button.text = words
	WfMenuLook.dress(button, icon)
	button.custom_minimum_size = Vector2(130, 48)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(act)
	add_child(button)

const AREA_ICONS := {WfShipView.Area.SHIP: "ship", WfShipView.Area.HABITAT: "inside", WfShipView.Area.RING_A: "orbit", WfShipView.Area.RING_B: "orbit",
	WfShipView.Area.YOU: "position"}

func _mark_the_view() -> void:
	for one in area_buttons:
		area_buttons[one].text = WfShipView.NAMES[one]
		WfMenuLook.dress(area_buttons[one], AREA_ICONS[one], one == area)
		area_buttons[one].custom_minimum_size = Vector2(0, 44)
	angle.text = WfShipView.ANGLES[WfShipView.chosen_angle]["name"]
	WfMenuLook.dress(angle, "look")
	angle.custom_minimum_size = Vector2(150, 44)

func _read_the_list() -> void:
	to_do.text = WfKeyText.rich("\n".join(guide.to_do()))

func touch_panels() -> Array:
	return [go, ride, areas].filter(func(panel): return panel.visible)

func _guide_there() -> void:
	guide.go(WfShipPlaces.by_id(selected))
	selected = ""
	close_map()

func _ride_there() -> void:
	var why_not := guide.ride_to(WfShipPlaces.by_id(selected))
	if why_not == "":
		close_map()
	else:
		no_ride.text = why_not
		no_ride.visible = true
		_place_the_refusal.call_deferred()

func _place_the_refusal() -> void:
	no_ride.size = Vector2(minf(size.x - 2.0 * EDGE_PX, NO_RIDE_WIDEST_PX), 0.0)
	no_ride.size.y = no_ride.get_combined_minimum_size().y
	no_ride.position = Vector2(size.x - no_ride.size.x - EDGE_PX, ride.position.y - no_ride.size.y - 8.0)

func _add_legend() -> void:
	legend.mouse_filter = Control.MOUSE_FILTER_IGNORE
	legend.add_theme_constant_override("separation", 6)
	for sign_ in [["You", YOU_COLOR], ["Next", WfHabitatTour.COLOR_NEXT], ["Stops", WfHabitatTour.COLOR_OPEN], ["Seen", WfHabitatTour.COLOR_DONE]]:
		var name_ := Label.new()
		name_.text = sign_[0]
		name_.add_theme_font_size_override("font_size", 14)
		var dot := Panel.new()
		dot.add_theme_stylebox_override("panel", WfMenuLook.box(sign_[1], sign_[1], 6))
		dot.custom_minimum_size = Vector2(12, 12)
		dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var gap := Control.new()
		gap.custom_minimum_size.x = 8.0
		for part in [dot, name_, gap]:
			part.mouse_filter = Control.MOUSE_FILTER_IGNORE
			legend.add_child(part)
			if sign_[0] in ["Stops", "Seen"]:
				stops_legend.append(part)
	add_child(legend)

const EDGE_PX := 16.0
const NO_RIDE_WIDEST_PX := 360.0
const PAGE_BUTTONS_PX := 48.0
const BESIDE_THE_VIEW_PX := 210.0

func _layout() -> void:
	var s := size if size.x > 0.0 else Vector2(1280, 720)
	var compact: bool = WfInput.compact()
	var upright := s.y > s.x
	var top: float = WfInput.touch.text_top() if compact else 14.0
	cam.keep_aspect = Camera3D.KEEP_WIDTH if upright else Camera3D.KEEP_HEIGHT
	title.position = Vector2(EDGE_PX, top)
	legend.position = Vector2(EDGE_PX, top + 32.0)
	to_do.visible = not compact and to_do.text != ""
	to_do.position = Vector2(EDGE_PX, top + 66.0)
	to_do.custom_minimum_size.x = 260.0
	to_do.size = Vector2(260.0, 0)
	close.visible = not compact
	controls.visible = not compact
	for button: Button in [go, ride, close, controls]:
		button.size = button.get_combined_minimum_size()
	close.position = Vector2(s.x - close.size.x - EDGE_PX, 12.0)
	controls.text = "Controls  %s" % WfInput.label("ui.codex")
	controls.position = Vector2(close.position.x - controls.size.x - 8.0, 12.0)
	var foot := s.y - (EDGE_PX if compact else PAGE_BUTTONS_PX)
	go.position = Vector2(s.x - go.size.x - EDGE_PX, foot - go.size.y)
	ride.position = Vector2(s.x - ride.size.x - EDGE_PX, go.position.y - ride.size.y - 8.0)
	var beside_the_view := compact and not upright
	title.visible = not beside_the_view
	var wide := s.x - 2.0 * EDGE_PX if not beside_the_view else BESIDE_THE_VIEW_PX
	areas.size = Vector2(wide, 0)
	if compact and upright:
		areas.position = Vector2(EDGE_PX, top + 62.0)
	elif compact:
		legend.position = Vector2(EDGE_PX, top)
		areas.position = Vector2(EDGE_PX, top + 28.0)
	else:
		areas.alignment = FlowContainer.ALIGNMENT_CENTER
		areas.position = Vector2(EDGE_PX, foot - 44.0)
		areas.size.x = s.x - 2.0 * EDGE_PX
	_place_the_view.call_deferred()
	_place_the_caption()
	_place_the_refusal()

func _place_the_caption() -> void:
	var foot := size.y - EDGE_PX if WfInput.compact() else areas.position.y - 12.0
	var beside_go := go.position.x - 2.0 * EDGE_PX if go.visible or ride.visible else size.x - 2.0 * EDGE_PX
	caption.size = Vector2(minf(beside_go, CAPTION_WIDEST_PX), 0.0)
	caption.size.y = caption.get_combined_minimum_size().y
	caption.position = Vector2(EDGE_PX, foot - caption.size.y)

# ---- names that make room for each other -----------------------------------------------------------------------------------------------------

var label_boxes: Array[Rect2] = []       # where the names stand on the screen

const LABEL_GAP_PX := 3.0
const MARK_PX := 8.0
const LABEL_STEPS := [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6, -7, 7, -8, 8]       # lines up (negative) or down from the label's own place, nearest first

## Labels that would lie on each other move up or down; you and the chosen stop keep their place.
func _part_the_labels() -> void:
	var first := pins.filter(func(pin): return pin["id"] == shown_id())
	var others := pins.filter(func(pin): return pin["id"] != shown_id())
	label_boxes.clear()
	var free := free_area()
	free = Rect2(free.position - view.position, free.size.max(Vector2.ZERO))
	for label: Label3D in [you_label] + (first + others).map(func(pin): return pin["label"]) + ring_labels:
		if not label.is_visible_in_tree() or cam.is_position_behind(label.global_position):
			continue
		label.transparency = 0.0 if label == you_label or free.has_point(cam.unproject_position(_marked_by(label))) else 1.0
		if label.transparency > 0.0:
			continue
		var px_per_unit := _screen_px_per_m(label.global_position) * label.pixel_size * label.global_basis.get_scale().x
		var size_px := ThemeDB.fallback_font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.font_size) * px_per_unit
		var own := Rect2(cam.unproject_position(label.global_position) - size_px * 0.5, size_px).grow(LABEL_GAP_PX)
		var place := own
		for spot: Vector2 in _places_for(own, label):
			place = Rect2(spot.clamp(free.position, (free.end - own.size).max(free.position)), own.size)
			if not label_boxes.any(func(box): return box.intersects(place)):
				break
		label_boxes.append(place)
		label.offset = Vector2(place.position.x - own.position.x, own.position.y - place.position.y) / px_per_unit

func _marked_by(label: Label3D) -> Vector3:
	return label.global_position if label in ring_labels else (label.get_parent() as Node3D).global_position

## Where a name may stand, nearest first: over its mark, beside it, under it, then lines above and below.
func _places_for(own: Rect2, label: Label3D) -> Array:
	var places: Array = [own.position]
	if label not in ring_labels:
		var mark := cam.unproject_position(_marked_by(label))
		var beside := Vector2(own.size.x * 0.5 + MARK_PX, 0.0)
		var under := Vector2(0.0, own.size.y * 0.5 + MARK_PX)
		for away: Vector2 in [beside, -beside, under, beside + under, under - beside, beside - under, -beside - under]:
			places.append(mark + away - own.size * 0.5)
	return places + LABEL_STEPS.map(func(step): return own.position + Vector2(0, step * own.size.y))

func _screen_px_per_m(at: Vector3) -> float:
	return _px_per_m_from(_depth_m(at))

func _px_per_m_from(depth_m: float) -> float:
	var across := view.size.x if cam.keep_aspect == Camera3D.KEEP_WIDTH else view.size.y
	return across / (2.0 * maxf(depth_m, 0.1) * tan(deg_to_rad(cam.fov) * 0.5))

func _depth_m(at: Vector3) -> float:
	return -(cam.global_transform.affine_inverse() * at).z
