class_name WfExteriorMap
extends WfShipMap
## The exterior's 3D map: the whole ship drawn from the package's solids, the stops, you and the way to a picked stop through the flight
## lanes. "Take me there" points the tour at it. The simulation runs on while the map is open: travel assist keeps flying, otherwise the
## suit keeps station. Display only.

const DRAWN_FROM_RADIUS_M := 0.15
const TANK_SIDES := 24
const FROM_AFAR_M := 330.0
const UPRIGHT_FARTHER_OUT := 1.25
const UPRIGHT_YAW := 0.95

func mark_scale() -> float:
	return 2.4

func marks_made_for_m() -> float:
	return FROM_AFAR_M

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
	for part in WfEvaSolids.parts(solids).filter(func(part): return part != "tank"):
		_add_part(WfEvaSolids.faces(solids, part, DRAWN_FROM_RADIUS_M), WfShipColours.of(part))
	for tank in host.pkg["tank_names"]:
		var sides := PackedVector3Array()
		WfEvaSolids._tube_faces(sides, WfEvaPkg.v(tank["a"]), WfEvaPkg.v(tank["b"]), float(tank["radius_m"]), TANK_SIDES)
		_add_part(sides, WfShipColours.of_tank(tank))
	for nm in host.world.revolved:
		_add_part(host.world.revolved[nm], WfShipColours.of("structure" if nm == "HULL_COLLAR" else "shield"))
	(root.get_child(0) as WorldEnvironment).environment.ambient_light_energy = 0.45
	var light := DirectionalLight3D.new()
	light.rotation = Vector3(-0.9, 0.6, 0.0)
	light.light_energy = 0.9
	root.add_child(light)
	dist = FROM_AFAR_M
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

## Zoomed in, the map turns round you; zoomed out, round the ship.
func _process(dt: float) -> void:
	focus = you_are() * clampf(inverse_lerp(300.0, 80.0, dist), 0.0, 1.0)
	super._process(dt)

func open() -> void:
	var upright := size.y > size.x
	dist = FROM_AFAR_M * (UPRIGHT_FARTHER_OUT if upright else 1.0)
	yaw = UPRIGHT_YAW if upright else 0.5
	super.open()

func _size_marks() -> void:
	for node: Node3D in [you] + pins.map(func(pin): return pin["node"]):
		node.scale = Vector3.ONE * _same_size_at(node.global_position)
