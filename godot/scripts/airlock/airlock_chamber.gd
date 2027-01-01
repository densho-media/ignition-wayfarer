class_name WfAirlockChamber
extends Node3D
## The inside of the EVA airlock as the walk and the spacewalk both draw it (package `passage`, PROTOTYPE training layout): a hollow
## chamber in place of the ship model's solid fitting, two round hatches, the numbered handrail, a pressure gauge and the air's own signs:
## drifting dust and wall tags that move while the pressure changes and hang still in vacuum.

const REPLACED_PARTS := ["Airlock_EVA", "Crew_Connector_Airlock_EVA", "Ext_EVA_Anchor_Aft_01", "Ext_EVA_Standoff_Aft_01"]
const REPLACED_OUTSIDE := ["Ext_EVA_Rail_Aft"]
const OPENED_PARTS := ["Crew_Trunk", "Structural_Spine"]
const OPENED_BETWEEN_M := [0.4, 1.3]
const TRUNK_WALL_M := 0.72
const OPENED := "airlock_opened"
const SIDES := 40
const RAIL_RADIUS_M := 0.02
const POST_RADIUS_M := 0.014
const LEAF_THICK_M := 0.07
const LEAF_SWING_DEG := 92.0
const WALL := Color(0.62, 0.64, 0.66)
const FRAME := Color(0.24, 0.27, 0.31)
const LEAF := Color(0.72, 0.70, 0.64)
const RAIL := Color(0.95, 0.78, 0.15)
const CABIN := Color(0.35, 0.85, 0.62)
const CHANGING := Color(1.0, 0.62, 0.16)
const VACUUM := Color(0.42, 0.66, 1.0)
const MOTES := 26
const MOTE_PACE_M_S := 1.5
const TAGS := 4
const DUST := Color(0.9, 0.95, 1.0)

var spec: Dictionary
var cycle: WfAirlockCycle
var path: WfHandPath
var out := Vector3.UP
var foot := Vector3.ZERO
var calm := false
var _replaced: Array[MeshInstance3D] = []
var _inner_leaf: Node3D
var _outer_leaf: Node3D
var _gauges: Array[Label3D] = []
var _status: StandardMaterial3D
var _motes: MultiMeshInstance3D
var _mote_paint: StandardMaterial3D
var _tags: Array[Node3D] = []
var _lights: Array[OmniLight3D] = []
var _flow := 0.0
var _drift_m := 0.0
var _sway_s := 0.0
var _gust := 0.0

static func beside_the_trunk(passage: Dictionary, p_cycle: WfAirlockCycle, outward: Vector3) -> WfAirlockChamber:
	return WfSideDoorChamber.new(passage, p_cycle, outward) if WfSuitRoomPlan.on() else WfAirlockChamber.new(passage, p_cycle, outward)

func _init(passage: Dictionary, p_cycle: WfAirlockCycle, outward: Vector3) -> void:
	name = "AirlockChamber"
	spec = passage
	cycle = p_cycle
	out = outward
	foot = Vector3.RIGHT * float(spec["x"])
	path = WfHandPath.new(spec, out)
	calm = WfWebPage.reduced_motion()

func _ready() -> void:
	_draw_walls()
	_inner_leaf = _leaf(_m("inner_leaf_radius_m"), _m("inner_bulkhead_r_m") + LEAF_THICK_M * 0.5, 1.0)
	_outer_leaf = _leaf(_m("outer_leaf_radius_m"), _m("outer_bulkhead_r_m") - LEAF_THICK_M * 0.5, -1.0)
	_draw_rail()
	_draw_gauges()
	_draw_air()
	_show(0.0)

func _process(dt: float) -> void:
	_show(dt)

func _enter_tree() -> void:
	for item in _replaced:
		item.visible = false

func _exit_tree() -> void:
	for item in _replaced:
		if is_instance_valid(item):
			item.visible = true

func at(radius_m: float, forward_m := 0.0, across_m := 0.0) -> Vector3:
	return foot + out * radius_m + Vector3.RIGHT * forward_m + out.cross(Vector3.RIGHT) * across_m

func room() -> AABB:
	var wide := Vector3.ONE * _m("shell_radius_m")
	return AABB(at(_shell_r(0)) - wide, wide * 2.0).merge(AABB(at(_shell_r(1)) - wide, wide * 2.0))

## Hides the model's solid fitting and opens the trunk's wall behind it; `outside_too` also hides the rail that ran across the hatch.
func take_the_place_of_the_fitting(ship: Node, manifest: Dictionary, outside_too: bool) -> void:
	_replaced.clear()
	var gone := REPLACED_PARTS + (REPLACED_OUTSIDE if outside_too else [])
	for record in manifest.get("nodes", []):
		var part := str(record.get("source_name", ""))
		if not (part in gone or part in OPENED_PARTS):
			continue
		for item: MeshInstance3D in ship.find_children(str(record["node"]), "MeshInstance3D", true, false):
			if part in gone:
				item.visible = false
				_replaced.append(item)
			elif not item.has_meta(OPENED):
				item.set_meta(OPENED, true)
				WfMeshOpening.cut(item, foot, out, _m("trunk_opening_radius_m"), OPENED_BETWEEN_M[0], OPENED_BETWEEN_M[1])

## The surfaces that a suited body can touch; the outer hatch's disc is returned, since it is solid only while shut.
func make_solid(layer: int) -> CollisionShape3D:
	var body := StaticBody3D.new()
	body.name = "AIRLOCK_CHAMBER"
	body.collision_layer = layer
	body.collision_mask = 0
	var walls := ConcavePolygonShape3D.new()
	walls.backface_collision = true
	walls.set_faces(_lathe(_inside_profile() + [Vector2(_m("shell_radius_m"), _shell_r(1)), Vector2(_m("shell_radius_m"), _shell_r(0))]).commit().get_faces())
	var shell := CollisionShape3D.new()
	shell.shape = walls
	body.add_child(shell)
	var hatch := CollisionShape3D.new()
	var disc := CylinderShape3D.new()
	disc.radius = _m("outer_leaf_radius_m")
	disc.height = LEAF_THICK_M
	hatch.shape = disc
	hatch.transform = Transform3D(_upright(), at(_m("outer_bulkhead_r_m")))
	body.add_child(hatch)
	add_child(body)
	return hatch

func _m(field: String) -> float:
	return float(spec[field])

func _shell_r(end: int) -> float:
	return float(spec["shell_r_m"][end])

func _upright() -> Basis:
	return Basis(Vector3.RIGHT, out, Vector3.RIGHT.cross(out))

func _inside_profile() -> Array:
	var clear := _m("clear_radius_m")
	return [Vector2(_m("trunk_opening_radius_m"), TRUNK_WALL_M), Vector2(_m("trunk_opening_radius_m"), _m("inner_bulkhead_r_m")),
		Vector2(clear, _m("inner_bulkhead_r_m")), Vector2(clear, _m("outer_bulkhead_r_m")),
		Vector2(_m("outer_opening_radius_m"), _m("outer_bulkhead_r_m")), Vector2(_m("outer_opening_radius_m"), _shell_r(1))]

func _draw_walls() -> void:
	var profile := _inside_profile()
	_add(_lathe(profile.slice(2, 4)).commit(), _paint(WALL))
	var frames := _lathe(profile.slice(0, 3))
	_lathe(profile.slice(3), frames)
	_lathe([Vector2(_m("outer_opening_radius_m"), _shell_r(1)), Vector2(_m("shell_radius_m"), _shell_r(1)), Vector2(_m("shell_radius_m"), _shell_r(0))], frames)
	for r in [2.4, 4.0, 5.6]:
		_lathe([Vector2(_m("clear_radius_m"), r - 0.04), Vector2(_m("clear_radius_m") - 0.03, r - 0.03), Vector2(_m("clear_radius_m") - 0.03, r + 0.03),
			Vector2(_m("clear_radius_m"), r + 0.04)], frames)
	_add(frames.commit(), _paint(FRAME))
	_status = _glow(CABIN)
	var rims := _lathe([Vector2(_m("outer_leaf_radius_m") + 0.05, _m("outer_bulkhead_r_m") - 0.012), Vector2(_m("outer_leaf_radius_m") + 0.08, _m("outer_bulkhead_r_m") - 0.012)])
	_lathe([Vector2(_m("inner_leaf_radius_m") + 0.05, _m("inner_bulkhead_r_m") + 0.012), Vector2(_m("inner_leaf_radius_m") + 0.08, _m("inner_bulkhead_r_m") + 0.012)], rims)
	_add(rims.commit(), _status)
	for r in [2.9, 5.0]:
		var light := OmniLight3D.new()
		light.position = at(r, -0.35, 0.55)
		light.omni_range = 3.2
		light.light_energy = 0.9
		light.light_color = Color(1.0, 0.96, 0.9)
		add_child(light)
		_lights.append(light)
		var lamp := BoxMesh.new()
		lamp.size = Vector3(0.05, 0.6, 0.03)
		_add(lamp, _glow(Color(1.0, 0.97, 0.9)), Transform3D(_facing(-0.42, 0.9), at(r, -0.42, 0.9)))

func _facing(forward_m: float, across_m: float) -> Basis:
	var inward := -(Vector3.RIGHT * forward_m + out.cross(Vector3.RIGHT) * across_m).normalized()
	return Basis(out.cross(inward), out, inward)

func _leaf(radius: float, at_r: float, into_the_chamber: float) -> Node3D:
	var hinge := Node3D.new()
	hinge.transform = Transform3D(_upright(), at(at_r, -radius))
	hinge.set_meta("opens", into_the_chamber)
	var disc := CylinderMesh.new()
	disc.top_radius = radius
	disc.bottom_radius = radius
	disc.height = LEAF_THICK_M
	disc.radial_segments = SIDES
	disc.rings = 1
	var plate := MeshInstance3D.new()
	plate.mesh = disc
	plate.material_override = _paint(LEAF)
	plate.position.x = radius
	hinge.add_child(plate)
	var wheel := TorusMesh.new()
	wheel.inner_radius = radius * 0.26
	wheel.outer_radius = radius * 0.32
	wheel.rings = 20
	wheel.ring_segments = 8
	var grip := MeshInstance3D.new()
	grip.mesh = wheel
	grip.material_override = _paint(RAIL)
	grip.position = Vector3(radius, into_the_chamber * (LEAF_THICK_M * 0.5 + 0.05), 0)
	hinge.add_child(grip)
	add_child(hinge)
	return hinge

func _draw_rail() -> void:
	var yellow := _paint(RAIL)
	_add(_tube(path.points(_rail_from_u(), path.joins_u), RAIL_RADIUS_M), yellow)
	for r in _rail_posts_r():
		_post(at(r, 0.9), at(r, _m("clear_radius_m")), yellow)
	_post(at(6.97, 1.18), at(6.45, 1.22), yellow)
	for i in spec["handholds_u"].size():
		var hold := path.point(float(spec["handholds_u"][i]))
		var knob := SphereMesh.new()
		knob.radius = 0.034
		knob.height = 0.068
		knob.radial_segments = 10
		knob.rings = 5
		_add(knob, yellow, Transform3D(Basis.IDENTITY, hold))
		_label(str(i + 1), at((hold - foot).dot(out), 0.8, 0.6), 44, RAIL)

func _rail_from_u() -> float:
	return path.first_u

func _rail_posts_r() -> Array:
	return [2.35, 3.8, 5.2]

func _post(a: Vector3, b: Vector3, paint: Material) -> void:
	_add(_tube([a, b], POST_RADIUS_M), paint)

func _tube(points: Array, radius_m: float) -> Mesh:
	var shaded := SurfaceTool.new()
	shaded.create_from(WfShipMap.tube_mesh(points, radius_m), 0)
	shaded.generate_normals()
	return shaded.commit()

func _draw_gauges() -> void:
	_gauges = [_label("", at(5.55, 0.42, 0.9), 54, CABIN), _label("", at(2.3, 0.42, 0.9), 54, CABIN)]
	_label("OUTER HATCH", at(6.4, -0.1, 0.98), 30, Color.WHITE)
	_label("INNER HATCH", at(1.6, -0.1, 0.98), 30, Color.WHITE)

func _label(text: String, where: Vector3, size: int, colour: Color) -> Label3D:
	var tag := Label3D.new()
	tag.text = text
	tag.font_size = size
	tag.pixel_size = 0.0022
	tag.outline_size = 10
	tag.modulate = colour
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position = where
	add_child(tag)
	return tag

func _draw_air() -> void:
	var speck := BoxMesh.new()
	speck.size = Vector3(0.004, 0.09, 0.004)
	var field := MultiMesh.new()
	field.transform_format = MultiMesh.TRANSFORM_3D
	field.mesh = speck
	field.instance_count = MOTES
	_mote_paint = _glow(DUST)
	_mote_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_motes = MultiMeshInstance3D.new()
	_motes.multimesh = field
	_motes.material_override = _mote_paint
	_motes.visible = false
	add_child(_motes)
	var ribbon := BoxMesh.new()
	ribbon.size = Vector3(0.035, 0.24, 0.004)
	for i in TAGS:
		var pivot := Node3D.new()
		var forward := -0.55 if i % 2 == 0 else -0.2
		pivot.transform = Transform3D(_facing(forward, -0.8), at(2.7 + i * 0.85, forward, -0.8))
		var strip := MeshInstance3D.new()
		strip.mesh = ribbon
		strip.material_override = _paint(CHANGING)
		strip.position.y = 0.12
		pivot.add_child(strip)
		pivot.set_meta("rest", pivot.basis)
		add_child(pivot)
		_tags.append(pivot)

func open_leaf_stands_between(a: Vector3, b: Vector3) -> bool:
	var to_the_hinge := _outer_leaf.global_transform.affine_inverse()
	var from := to_the_hinge * a
	var to := to_the_hinge * b
	if from.y * to.y >= 0.0:
		return false
	var crossing := from.lerp(to, from.y / (from.y - to.y))
	var radius := _m("outer_leaf_radius_m")
	return crossing.distance_to(Vector3(radius, 0, 0)) < radius

func _show(dt: float) -> void:
	_inner_leaf.basis = _upright() * Basis(Vector3.BACK, deg_to_rad(LEAF_SWING_DEG) * _eased(cycle.inner))
	_outer_leaf.basis = _upright() * Basis(Vector3.BACK, -deg_to_rad(LEAF_SWING_DEG) * _eased(cycle.outer))
	var state := cycle.state()
	var colour := CHANGING
	if cycle.at_cabin_pressure():
		colour = CABIN
	elif cycle.in_vacuum():
		colour = VACUUM
	_status.albedo_color = colour
	for gauge in _gauges:
		gauge.text = "%.0f kPa" % cycle.kpa
		gauge.modulate = colour
	_move_the_air(state, dt)

static func _eased(share: float) -> float:
	return smoothstep(0.0, 1.0, share)

func _move_the_air(state: String, dt: float) -> void:
	var toward := -1.0 if state == "VENTING" else 1.0 if state == "FILLING" else 0.0
	_flow = move_toward(_flow, toward, dt * 2.0)
	var air := cycle.pressure_share()
	_motes.visible = not calm and absf(_flow) > 0.01 and air > 0.01
	if _motes.visible:
		_drift_m += _flow * MOTE_PACE_M_S * dt
		_mote_paint.albedo_color.a = absf(_flow) * 0.65 * air
		for i in MOTES:
			_motes.multimesh.set_instance_transform(i, _mote_at(i))
	_gust = lerpf(_gust, 0.0 if calm else _flow * air, 1.0 - exp(-dt * 3.0))
	_sway_s += dt
	for i in _tags.size():
		var swing := _gust * (0.7 + 0.35 * sin(_sway_s * 7.0 + i * 1.9))
		_tags[i].basis = (_tags[i].get_meta("rest") as Basis) * Basis(Vector3.RIGHT, 0.12 + swing)

func _mote_at(i: int) -> Transform3D:
	var length := _m("outer_bulkhead_r_m") - _m("inner_bulkhead_r_m")
	var turn := i * 2.399963
	var radius := _m("clear_radius_m") * 0.88 * sqrt((i + 0.5) / MOTES)
	var along := _m("inner_bulkhead_r_m") + fposmod(i * 0.618034 * length + _drift_m * (0.7 + 0.6 * fposmod(i * 0.37, 1.0)), length)
	return Transform3D(_upright(), at(along, radius * cos(turn), radius * sin(turn)))

func _add(mesh: Mesh, paint: Material, placed := Transform3D.IDENTITY) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = paint
	item.transform = placed
	add_child(item)
	return item

func _paint(colour: Color) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.7
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	return paint

func _glow(colour: Color) -> StandardMaterial3D:
	var paint := _paint(colour)
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return paint

## Turns a profile of (distance from the airlock's axis, radius from the ship's axis) round the airlock's axis.
func _lathe(profile: Array, onto: SurfaceTool = null) -> SurfaceTool:
	var tool := onto
	if tool == null:
		tool = SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in profile.size() - 1:
		var a: Vector2 = profile[i]
		var b: Vector2 = profile[i + 1]
		var along := (b - a).normalized()
		for k in SIDES:
			var e0 := _spoke(TAU * k / SIDES)
			var e1 := _spoke(TAU * (k + 1) / SIDES)
			var corner := func(q: Vector2, e: Vector3) -> Vector3: return foot + e * q.x + out * q.y
			for vertex in [[a, e0], [b, e0], [b, e1], [a, e0], [b, e1], [a, e1]]:
				tool.set_normal((-vertex[1] * along.y + out * along.x).normalized())
				tool.add_vertex(corner.call(vertex[0], vertex[1]))
	return tool

func _spoke(angle: float) -> Vector3:
	return Vector3.RIGHT * cos(angle) + out.cross(Vector3.RIGHT) * sin(angle)
