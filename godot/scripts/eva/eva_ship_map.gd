class_name WfExteriorMap
extends WfShipMap
## The exterior's 3D map: the whole ship drawn from the package's solids, the stops, you and the way to a picked stop through the flight
## lanes. "Guide me there" points the tour at it. The simulation runs on while the map is open: travel assist keeps flying, otherwise the
## suit keeps station. Display only.

const PART_COLORS := {"structure": Color(0.42, 0.40, 0.38), "tank": Color(0.62, 0.66, 0.72), "radiator": Color(0.62, 0.36, 0.22),
	"ring": Color(0.33, 0.66, 0.50), "shield": Color(0.36, 0.50, 0.72), "drive": Color(0.66, 0.28, 0.28)}
const DRAWN_FROM_RADIUS_M := 0.15

func mark_scale() -> float:
	return 2.4

func reach_out() -> Vector2:
	return Vector2(40.0, 900.0)

func you_are() -> Vector3:
	return host.suit.global_position

func place_state(cp: Dictionary, way_m: float) -> String:
	return "%s%d m on the way" % ["visited, " if host.tour.is_done(cp) else "", int(round(way_m))]

func can_guide(i: int) -> bool:
	return i != host.tour.suggested or not host.tour.touring

func _build_static() -> void:
	var solids: Dictionary = host.pkg["ship"]["solids"]
	for part in WfEvaSolids.parts(solids):
		_add_part(WfEvaSolids.faces(solids, part, DRAWN_FROM_RADIUS_M), PART_COLORS.get(part, Color(0.5, 0.5, 0.5)))
	for nm in host.world.revolved:
		_add_part(host.world.revolved[nm], PART_COLORS["structure" if nm == "HULL_COLLAR" else "shield"])
	(root.get_child(0) as WorldEnvironment).environment.ambient_light_energy = 0.45
	var light := DirectionalLight3D.new()
	light.rotation = Vector3(-0.9, 0.6, 0.0)
	light.light_energy = 0.9
	root.add_child(light)
	dist = 330.0
	pitch = 0.45
	yaw = 0.5

func _add_part(triangles: PackedVector3Array, c: Color) -> void:
	if triangles.is_empty():
		return
	var mi := MeshInstance3D.new()
	mi.mesh = WfEvaSolids.mesh(triangles)
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.9
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = m
	root.add_child(mi)

func names_all() -> bool:
	return not WfInput.compact()

## Zoomed in, the map turns round you; zoomed out, round the ship.
func _process(dt: float) -> void:
	focus = you_are() * clampf(inverse_lerp(300.0, 80.0, dist), 0.0, 1.0)
	super._process(dt)
	if visible:
		_part_the_labels()

var label_boxes: Array[Rect2] = []       # where the names stand on the screen

const LABEL_GAP_PX := 6.0
const LABEL_STEPS := [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6, -7, 7, -8, 8]       # lines up (negative) or down from the label's own place, nearest first

## Labels that would lie on each other move up or down; you and the chosen stop keep their place.
func _part_the_labels() -> void:
	var chosen: int = selected if selected >= 0 else host.tour.suggested
	var first := pins.filter(func(pin): return pin["i"] == chosen)
	var others := pins.filter(func(pin): return pin["i"] != chosen)
	label_boxes.clear()
	for label: Label3D in [you_label] + (first + others).map(func(pin): return pin["label"]):
		if not label.visible or cam.is_position_behind(label.global_position):
			continue
		var px_per_unit := _screen_px_per_m(label.global_position) * label.pixel_size
		var size_px := ThemeDB.fallback_font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.font_size) * px_per_unit
		var own := Rect2(cam.unproject_position(label.global_position) - size_px * 0.5, size_px).grow(LABEL_GAP_PX)
		var place := own
		for step in LABEL_STEPS:
			place = Rect2(own.position + Vector2(0, step * own.size.y), own.size)
			if not label_boxes.any(func(box): return box.intersects(place)):
				break
		label_boxes.append(place)
		label.offset = Vector2(0, own.position.y - place.position.y) / px_per_unit

func _screen_px_per_m(at: Vector3) -> float:
	var depth := -(cam.global_transform.affine_inverse() * at).z
	return sub.size.y / (2.0 * maxf(depth, 0.1) * tan(deg_to_rad(cam.fov) * 0.5))
