class_name WfShipHologram
extends Node3D
## The whole ship as one see-through hologram, the same on every map: the package's simple solids as light, the two rings in their colours,
## the ways a visitor can walk or float as bright lines. The shapes are made once and shared by every map; each map lights its own.

const LIGHT := preload("res://shaders/map_hologram.gdshader")
const HULL := Color(0.30, 0.62, 0.85)
const RINGS := [Color(0.35, 0.80, 0.95), Color(0.75, 0.62, 1.0)]
const TRUNK := Color(0.70, 0.74, 0.80)
const HULL_STRENGTH := 0.85
const HULL_BEHIND_THE_RINGS := 0.12
const RING_STRENGTH := 0.8
const OTHER_RING_STRENGTH := 0.15
const DRAWN_FROM_RADIUS_M := 0.12
const WAY_RADIUS_M := 0.35
const TUBE_SIDES := 6
const FLOATS_PER_TUBE := 12

static var _shapes := {}

var _hull_light := _light(HULL)
var _ring_lights := [_light(RINGS[0]), _light(RINGS[1])]
var _ring_ways: Array = [[], []]

static func shapes() -> Dictionary:
	if _shapes.is_empty():
		_shapes = _made_shapes()
	return _shapes

static func whole() -> AABB:
	return shapes()["whole"]

func _init() -> void:
	var known := shapes()
	if known.has("tubes"):
		var tubes := MultiMeshInstance3D.new()
		tubes.multimesh = known["tubes"]
		tubes.material_override = _hull_light
		add_child(tubes)
		_draw(known["plates"], _hull_light)
		for k in 2:
			_draw(known["rings"][k], _ring_lights[k])
	for k in 2:
		_ring_ways[k].append(_draw(known["decks"][k], _plain(RINGS[k])))
		_ring_ways[k].append(_draw(known["ladders"][k], _plain(RINGS[k].darkened(0.25))))
	for way in known["trunk"]:
		_draw(way, _plain(TRUNK))

## How brightly the hull stands behind what the map is about, 0 to 1, and which ring it is about (-1 for both).
func show_about(hull_share: float, ring: int) -> void:
	_hull_light.set_shader_parameter("strength", lerpf(HULL_BEHIND_THE_RINGS, HULL_STRENGTH, hull_share))
	for k in 2:
		var is_meant: bool = ring < 0 or ring == k
		_ring_lights[k].set_shader_parameter("strength", RING_STRENGTH if is_meant else OTHER_RING_STRENGTH)
		for line: MeshInstance3D in _ring_ways[k]:
			line.visible = is_meant

func _draw(mesh: Mesh, light: Material) -> MeshInstance3D:
	var drawn := MeshInstance3D.new()
	drawn.mesh = mesh
	drawn.material_override = light
	add_child(drawn)
	return drawn

static func _light(tint: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = LIGHT
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("strength", RING_STRENGTH)
	return m

static func _plain(colour: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = colour
	return m

# ---- the shared shapes -----------------------------------------------------------------------------------------------------------------------

static func _made_shapes() -> Dictionary:
	var plan := WfShipPlan.of_the_ship()
	var made := {"decks": [], "ladders": [], "whole": AABB(plan.rings_centre(), Vector3.ZERO)}
	for k in 2:
		made["decks"].append(WfShipMap.tube_mesh(WfDeckWay.circuit_points(plan, k), WAY_RADIUS_M, true))
		made["ladders"].append(WfShipMap.tube_mesh(plan.access_way(k), WAY_RADIUS_M))
	made["trunk"] = [plan.trunk_way(), plan.side_way(WfShipPlan.HELM), plan.side_way(WfShipPlan.SUITS)].filter(func(way): return way.size() > 1) \
		.map(func(way): return WfShipMap.tube_mesh(way, WAY_RADIUS_M))
	var solids: Dictionary = WfEvaPkg.load_package().get("ship", {}).get("solids", {})
	if solids.is_empty():
		return made
	made["tubes"] = _tubes(solids["tubes"])
	made["rings"] = [0, 1].map(func(k): return _ring(solids["discs"], plan.ring_centre(k).x))
	made["plates"] = _plates(solids)
	made["whole"] = (made["tubes"] as MultiMesh).get_aabb().merge((made["plates"] as Mesh).get_aabb())
	return made

static func _tubes(parts: Dictionary) -> MultiMesh:
	var places := PackedFloat32Array()
	for part in parts:
		for kind in parts[part]:
			for row: String in parts[part][kind]:
				var n := row.split_floats(" ")
				if n[6] >= DRAWN_FROM_RADIUS_M:
					places.append_array(_unit_tube_at(Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]), n[6]))
	var tubes := MultiMesh.new()
	tubes.transform_format = MultiMesh.TRANSFORM_3D
	tubes.mesh = _unit_tube()
	tubes.instance_count = places.size() / FLOATS_PER_TUBE
	tubes.buffer = places
	return tubes

static func _unit_tube() -> CylinderMesh:
	var tube := CylinderMesh.new()
	tube.top_radius = 1.0
	tube.bottom_radius = 1.0
	tube.height = 1.0
	tube.radial_segments = TUBE_SIDES * 2
	tube.rings = 0
	return tube

## The rows of the transform that stretches the unit tube from p to q.
static func _unit_tube_at(p: Vector3, q: Vector3, radius: float) -> PackedFloat32Array:
	var b := WfEvaSolids._along(q - p)
	var x := b.x * radius
	var y := q - p
	var z := b.z * radius
	var middle := (p + q) * 0.5
	return PackedFloat32Array([x.x, y.x, z.x, middle.x, x.y, y.y, z.y, middle.y, x.z, y.z, z.z, middle.z])

static func _ring(discs: Array, centre_x_m: float) -> ArrayMesh:
	var rings := discs.filter(func(d): return d["part"] == "ring")
	rings.sort_custom(func(a, b): return absf((a["x"][0] + a["x"][1]) * 0.5 - centre_x_m) < absf((b["x"][0] + b["x"][1]) * 0.5 - centre_x_m))
	return WfEvaSolids.mesh(WfEvaSolids.disc_faces(rings[0]))

static func _plates(solids: Dictionary) -> ArrayMesh:
	var faces := PackedVector3Array()
	for disc in solids["discs"]:
		if disc["part"] != "ring":
			faces.append_array(WfEvaSolids.disc_faces(disc))
	for box in solids["boxes"]:
		WfEvaSolids._box_faces(faces, WfEvaSolids._box_transform(box), WfEvaPkg.v(box["size"]) * 0.5)
	return WfEvaSolids.mesh(faces)
