class_name WfTransportDroneModel
extends RefCounted
## The drawn transport drone and its cradle (package `transport`, PROTOTYPE): made here, not part of the ship model. Body frame as in the
## package: nose +Z, +Y up, origin on the deck in its middle. Every part of one paint is one surface.

const HULL := Color(0.60, 0.61, 0.60)
const FRAME := Color(0.27, 0.30, 0.35)
const GRATING := Color(0.16, 0.17, 0.19)
const VESSEL := Color(0.42, 0.45, 0.48)
const SAFETY := Color(0.86, 0.62, 0.10)
const LAMP := Color(1.0, 0.94, 0.84)
const SCREEN := Color(0.30, 0.72, 0.80)
const PORT_LIGHT := Color(1.0, 0.22, 0.16)
const STARBOARD_LIGHT := Color(0.20, 0.95, 0.45)
const LETTERS := Color(0.92, 0.93, 0.92)
const NAME_ON_ITS_SIDE := "TRANSPORT 1"

const BEVEL_M := 0.012
const TUBE_SIDES := 10
const RAIL_BEAM_M := Vector2(0.09, 0.12)
const VESSEL_AXIS_Y_M := -0.36
const VESSEL_SPACING_M := 0.42
const LOWER_RAIL := Vector2(0.52, -0.62)
const BAY_M := 0.56
const HAND_RAIL_Y_M := 1.0
const HAND_RAIL_HALF_WIDTH_M := 0.56
const SOLE_HALF_SPACING_M := 0.12
const NOZZLE_M := 0.075
const DOCK_FACE_Y_M := -0.76

var spec: Dictionary
var nozzles: Array = []              # {p, e}: where each thruster stands and which way its jet goes, body frame
var _surfaces := {}                  # paint -> SurfaceTool
var _half := Vector3.ZERO

func _init(s: Dictionary) -> void:
	spec = s
	var deck := WfEvaPkg.v(spec["deck_m"])
	_half = Vector3(deck.x * 0.5, deck.y, deck.z * 0.5)

func drone() -> Node3D:
	_surfaces = {}
	_deck_frame()
	_cargo_bed()
	_vessels()
	_boxes_under_the_deck()
	_thrusters()
	_rider_station()
	_handling_arm()
	_lights()
	_ring(Vector3(0, DOCK_FACE_Y_M, 0), Vector3.DOWN, 0.20, 0.05, "frame")
	var root := _node("TransportDrone")
	for side in [1.0, -1.0]:
		root.add_child(_name_plate(side))
	return root

## Four legs on the tank's skin and a collar that takes the drone's docking face. Origin where the moored drone's deck is.
func cradle(deck_above_tank_m: float) -> Node3D:
	_surfaces = {}
	var skin_y := -deck_above_tank_m
	_box(Vector3(0.95, 0.05, 0.95), Vector3(0, skin_y + 0.02, 0), "frame")
	_ring(Vector3(0, DOCK_FACE_Y_M - 0.06, 0), Vector3.DOWN, 0.24, 0.06, "safety")
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			_tube(Vector3(sx * 0.42, skin_y + 0.04, sz * 0.42), Vector3(sx * 0.17, DOCK_FACE_Y_M - 0.06, sz * 0.17), 0.028, "hull")
	_box(Vector3(0.30, 0.34, 0.24), Vector3(-0.72, skin_y + 0.17, 0.30), "hull")
	_tube(Vector3(-0.57, skin_y + 0.24, 0.30), Vector3(-0.22, DOCK_FACE_Y_M - 0.05, 0.08), 0.022, "grating")
	_box(Vector3(0.05, 0.03, 0.05), Vector3(-0.72, skin_y + 0.355, 0.30), "starboard")
	return _node("TransportCradle")

# ---- parts -------------------------------------------------------------------------------------------------------------------------------------

func _deck_frame() -> void:
	var rail_x := _half.x - RAIL_BEAM_M.x * 0.5
	var y := -RAIL_BEAM_M.y * 0.5
	for side in [-1.0, 1.0]:
		_box(Vector3(RAIL_BEAM_M.x, RAIL_BEAM_M.y, _half.z * 2.0), Vector3(side * rail_x, y, 0), "hull")
		_tube(Vector3(side * LOWER_RAIL.x, LOWER_RAIL.y, -_half.z + 0.25), Vector3(side * LOWER_RAIL.x, LOWER_RAIL.y, _half.z - 0.25), 0.026, "frame")
	var z := -_half.z + 0.045
	while z <= _half.z:
		_box(Vector3(_half.x * 2.0 - 0.18, 0.09, 0.07), Vector3(0, y - 0.005, z), "frame")
		z += (_half.z * 2.0 - 0.09) / 6.0
	for bay in range(-2, 3):
		for side in [-1.0, 1.0]:
			var foot := Vector3(side * LOWER_RAIL.x, LOWER_RAIL.y, bay * BAY_M)
			_tube(foot, Vector3(side * rail_x, y, bay * BAY_M), 0.018, "frame")
			if bay < 2:
				_tube(foot, Vector3(side * rail_x, y, (bay + 1) * BAY_M), 0.014, "frame")
		_tube(Vector3(-LOWER_RAIL.x, LOWER_RAIL.y, bay * BAY_M), Vector3(LOWER_RAIL.x, LOWER_RAIL.y, bay * BAY_M), 0.016, "frame")

func _cargo_bed() -> void:
	var across: Array = spec["bed_m"][0]
	var along: Array = spec["bed_m"][1]
	var width: float = across[1] - across[0] - 0.18
	var z: float = along[0] + 0.06
	while z < along[1]:
		_box(Vector3(width, 0.022, 0.045), Vector3(0, -0.012, z), "grating")
		z += 0.09
	for x in [-0.5, 0.0, 0.5]:
		_box(Vector3(0.05, 0.03, along[1] - along[0]), Vector3(x, -0.035, (along[0] + along[1]) * 0.5), "grating")
	for sx in [-1.0, 1.0]:
		for z_latch in [along[0] + 0.35, along[1] - 0.35]:
			_latch(Vector3(sx * 0.48, 0.0, z_latch))
		var rail_x: float = sx * (_half.x - 0.045)
		_tube(Vector3(rail_x, 0.11, along[0] + 0.1), Vector3(rail_x, 0.11, along[1]), 0.016, "safety")
		for k in 5:
			var post_z := lerpf(along[0] + 0.1, along[1], k / 4.0)
			_tube(Vector3(rail_x, 0.0, post_z), Vector3(rail_x, 0.11, post_z), 0.012, "safety")

func _latch(at: Vector3) -> void:
	_box(Vector3(0.20, 0.035, 0.20), at + Vector3(0, 0.014, 0), "hull")
	_ring(at + Vector3(0, 0.032, 0), Vector3.UP, 0.062, 0.022, "safety")
	_tube(at + Vector3(0, 0.02, 0), at + Vector3(0, 0.055, 0), 0.026, "frame")

func _vessels() -> void:
	var v: Dictionary = spec["vessels"]
	var radius := float(v["outer_d_m"]) * 0.5
	var half_length := float(v["length_m"]) * 0.5
	for i in int(v["n"]):
		var x := (i - (int(v["n"]) - 1) * 0.5) * VESSEL_SPACING_M
		var profile := []
		for k in 7:
			var a := deg_to_rad(15.0 * k)
			profile.append(Vector2(sin(a) * radius, -half_length + radius * (1.0 - cos(a))))
		var other_end := []
		for p in profile:
			other_end.push_front(Vector2(p.x, -p.y))
		_lathe(Vector3(x, VESSEL_AXIS_Y_M, 0), Vector3.BACK, profile + other_end, "vessel", 16)
		for z in [-0.5, 0.5]:
			_lathe(Vector3(x, VESSEL_AXIS_Y_M, z), Vector3.BACK, [Vector2(radius + 0.004, -0.03), Vector2(radius + 0.009, -0.03), Vector2(radius + 0.009, 0.03),
				Vector2(radius + 0.004, 0.03)], "frame", 16)
		_tube(Vector3(x, VESSEL_AXIS_Y_M, -half_length), Vector3(x, VESSEL_AXIS_Y_M, -half_length - 0.09), 0.02, "hull")
	_tube(Vector3(-VESSEL_SPACING_M * 1.5, VESSEL_AXIS_Y_M, -half_length - 0.09), Vector3(VESSEL_SPACING_M * 1.5, VESSEL_AXIS_Y_M, -half_length - 0.09), 0.018, "hull")

func _boxes_under_the_deck() -> void:
	_box(Vector3(0.98, 0.36, 0.46), Vector3(0, -0.33, 1.20), "hull")
	_box(Vector3(0.98, 0.30, 0.34), Vector3(0, -0.31, -1.30), "hull")
	for x in [-0.3, 0.0, 0.3]:
		_box(Vector3(0.24, 0.012, 0.30), Vector3(x, -0.515, 1.20), "grating")
	_box(Vector3(0.34, 0.10, 0.34), Vector3(0, -0.68, 0), "hull")
	_box(Vector3(0.24, 0.13, 0.12), Vector3(0, -0.30, 1.48), "frame")
	for x in [-0.06, 0.06]:
		_tube(Vector3(x, -0.30, 1.53), Vector3(x, -0.30, 1.555), 0.036, "grating")

func _thrusters() -> void:
	nozzles.clear()
	var corner := WfEvaPkg.v(spec["thruster_corners_m"])
	var middle_y := 0.06 - corner.y
	for sx in [1.0, -1.0]:
		for sy in [1.0, -1.0]:
			for sz in [1.0, -1.0]:
				var at := Vector3(sx * (corner.x - 0.07), middle_y + sy * corner.y, sz * corner.z)
				_box(Vector3(0.13, 0.12, 0.16), at, "frame")
				if sy < 0.0:
					_tube(at, Vector3(sx * LOWER_RAIL.x, LOWER_RAIL.y, sz * (corner.z - 0.12)), 0.022, "frame")
					_tube(at, Vector3(at.x, -0.06, at.z), 0.022, "frame")
				for way in [Vector3(sx, 0, 0), Vector3(0, sy, 0), Vector3(0, 0, sz)]:
					var base: Vector3 = at + way * (0.055 if way.x != 0.0 or way.y != 0.0 else 0.075)
					_lathe(base, way, [Vector2(0.012, 0.0), Vector2(0.034, NOZZLE_M)], "vessel", 10)
					nozzles.append({"p": base + way * NOZZLE_M, "e": way})

func _rider_station() -> void:
	var feet := WfEvaPkg.v(spec["feet_m"])
	_box(Vector3(_half.x * 2.0 - 0.18, 0.03, _half.z - 0.50), Vector3(0, -0.016, (_half.z + 0.44) * 0.5), "grating")
	_box(Vector3(0.62, 0.03, 0.46), Vector3(0, feet.y - 0.016, feet.z), "hull")
	for x in [-0.325, 0.325]:
		_box(Vector3(0.035, 0.045, 0.50), Vector3(x, feet.y - 0.012, feet.z), "safety")
	for z in [-0.245, 0.245]:
		_box(Vector3(0.68, 0.045, 0.035), Vector3(0, feet.y - 0.012, feet.z + z), "safety")
	for sx in [-1.0, 1.0]:
		var foot := feet + Vector3(sx * SOLE_HALF_SPACING_M, 0, 0)
		var bridge := [Vector3(-0.085, 0, 0.12), Vector3(-0.075, 0.115, 0.10), Vector3(0.075, 0.115, 0.10), Vector3(0.085, 0, 0.12)]
		for k in 3:
			_tube(foot + bridge[k], foot + bridge[k + 1], 0.013, "safety")
		_box(Vector3(0.14, 0.055, 0.03), foot + Vector3(0, 0.02, -0.185), "safety")
	var rail := [Vector3(-HAND_RAIL_HALF_WIDTH_M, HAND_RAIL_Y_M, 0.86), Vector3(-HAND_RAIL_HALF_WIDTH_M, HAND_RAIL_Y_M, 1.32), Vector3(-0.40, HAND_RAIL_Y_M, 1.50),
		Vector3(0.40, HAND_RAIL_Y_M, 1.50), Vector3(HAND_RAIL_HALF_WIDTH_M, HAND_RAIL_Y_M, 1.32), Vector3(HAND_RAIL_HALF_WIDTH_M, HAND_RAIL_Y_M, 0.86)]
	for k in rail.size() - 1:
		_tube(rail[k], rail[k + 1], 0.020, "safety")
		_tube(rail[k] - Vector3(0, 0.45, 0), rail[k + 1] - Vector3(0, 0.45, 0), 0.013, "frame")
	for p in rail:
		_tube(Vector3(p.x, -0.02, p.z), p, 0.018, "frame")
		_ball(p, 0.022, "safety")
	_box(Vector3(0.32, 0.21, 0.035), Vector3(0, HAND_RAIL_Y_M + 0.02, 1.47), "frame", Basis(Vector3.RIGHT, -0.45))
	_box(Vector3(0.27, 0.16, 0.012), Vector3(0, HAND_RAIL_Y_M + 0.035, 1.452), "screen", Basis(Vector3.RIGHT, -0.45))

func _handling_arm() -> void:
	var x := 0.70
	_tube(Vector3(x, -0.02, -1.30), Vector3(x, 0.24, -1.30), 0.075, "hull")
	var elbow := Vector3(x, 0.26, 0.10)
	_tube(Vector3(x, 0.20, -1.30), elbow, 0.042, "hull")
	_tube(Vector3(x - 0.06, 0.26, 0.10), Vector3(x + 0.06, 0.26, 0.10), 0.062, "frame")
	var wrist := Vector3(x - 0.02, 0.36, -1.02)
	_tube(elbow + Vector3(0, 0.02, 0), wrist, 0.036, "hull")
	_ball(wrist, 0.052, "frame")
	for side in [-1.0, 1.0]:
		_tube(wrist, wrist + Vector3(side * 0.045, 0.01, -0.11), 0.014, "safety")
		_tube(wrist + Vector3(side * 0.045, 0.01, -0.11), wrist + Vector3(side * 0.018, 0.01, -0.21), 0.014, "safety")

func _lights() -> void:
	for sx in [-1.0, 1.0]:
		var front := Vector3(sx * 0.42, -0.06, _half.z - 0.01)
		_tube(front, front + Vector3(0, 0, 0.03), 0.055, "frame")
		_tube(front + Vector3(0, 0, 0.028), front + Vector3(0, 0, 0.036), 0.044, "lamp")
		for z in [-_half.z + 0.10, _half.z - 0.32]:
			_box(Vector3(0.02, 0.035, 0.11), Vector3(sx * (_half.x + 0.004), -0.045, z), "port" if sx > 0.0 else "starboard")

func _name_plate(side: float) -> Label3D:
	var words := Label3D.new()
	words.text = NAME_ON_ITS_SIDE
	words.font_size = 64
	words.pixel_size = 0.0016
	words.modulate = LETTERS
	words.outline_size = 0
	words.double_sided = false
	words.shaded = true
	words.basis = Basis(Vector3.UP, side * PI * 0.5)
	words.position = Vector3(side * (_half.x + 0.006), -0.06, -0.55)
	words.visibility_range_end = 45.0
	return words

# ---- surfaces ----------------------------------------------------------------------------------------------------------------------------------

func _paint(kind: String) -> StandardMaterial3D:
	match kind:
		"hull": return WfShipPaint.matt(HULL, 0.7)
		"frame": return WfShipPaint.matt(FRAME, 0.7)
		"grating": return WfShipPaint.matt(GRATING, 0.7)
		"vessel": return WfShipPaint.matt(VESSEL, 0.7)
		"safety": return WfShipPaint.matt(SAFETY, 0.7)
		"lamp": return WfShipPaint.glowing(LAMP, 2.5)
		"screen": return WfShipPaint.glowing(SCREEN, 0.8)
		"port": return WfShipPaint.glowing(PORT_LIGHT, 2.0)
	return WfShipPaint.glowing(STARBOARD_LIGHT, 2.0)

func _node(id: String) -> Node3D:
	var root := Node3D.new()
	root.name = id
	var mesh := ArrayMesh.new()
	for kind in _surfaces:
		var tool: SurfaceTool = _surfaces[kind]
		tool.index()
		tool.commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, _paint(kind))
	var drawn := MeshInstance3D.new()
	drawn.mesh = mesh
	root.add_child(drawn)
	return root

func _surface(kind: String) -> SurfaceTool:
	if not _surfaces.has(kind):
		_surfaces[kind] = SurfaceTool.new()
		_surfaces[kind].begin(Mesh.PRIMITIVE_TRIANGLES)
	return _surfaces[kind]

func _face(tool: SurfaceTool, corners: Array, normals: Array) -> void:
	for k in range(1, corners.size() - 1):
		for i in [0, k + 1, k]:
			tool.set_normal(normals[i])
			tool.add_vertex(corners[i])

func _flat(tool: SurfaceTool, corners: Array, outward: Vector3) -> void:
	var n := ((corners[1] - corners[0]) as Vector3).cross(corners[2] - corners[0]).normalized()
	if n.dot(outward) < 0.0:
		corners.reverse()
		n = -n
	var normals := []
	normals.resize(corners.size())
	normals.fill(n)
	_face(tool, corners, normals)

## A box with bevelled edges and corners.
func _box(size: Vector3, at: Vector3, kind: String, turned := Basis.IDENTITY) -> void:
	var tool := _surface(kind)
	var h := size * 0.5
	var bevel := minf(BEVEL_M, minf(h.x, minf(h.y, h.z)) * 0.5)
	var on := func(signs: Vector3, full_axis: int) -> Vector3:
		var p := Vector3.ZERO
		for i in 3:
			p[i] = signs[i] * (h[i] if i == full_axis else h[i] - bevel)
		return at + turned * p
	for axis in 3:
		var u := (axis + 1) % 3
		var w := (axis + 2) % 3
		for side in [-1.0, 1.0]:
			var ring := []
			for q in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
				var signs := Vector3.ZERO
				signs[axis] = side
				signs[u] = q.x
				signs[w] = q.y
				ring.append(on.call(signs, axis))
			var out := Vector3.ZERO
			out[axis] = side
			_flat(tool, ring, turned * out)
			for other in [-1.0, 1.0]:
				var a := Vector3.ZERO
				a[u] = side
				a[w] = other
				var b := a
				a[axis] = -1.0
				b[axis] = 1.0
				_flat(tool, [on.call(a, u), on.call(b, u), on.call(b, w), on.call(a, w)], turned * (a + b))
	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			for sz in [-1.0, 1.0]:
				var signs := Vector3(sx, sy, sz)
				_flat(tool, [on.call(signs, 0), on.call(signs, 1), on.call(signs, 2)], turned * signs)

func _tube(a: Vector3, b: Vector3, radius: float, kind: String) -> void:
	_lathe(a, b - a, [Vector2(0.0, 0.0), Vector2(radius, 0.0), Vector2(radius, a.distance_to(b)), Vector2(0.0, a.distance_to(b))], kind, TUBE_SIDES)

func _ball(at: Vector3, radius: float, kind: String) -> void:
	var profile := []
	for k in 7:
		profile.append(Vector2(sin(PI * k / 6.0), -cos(PI * k / 6.0)) * radius)
	_lathe(at, Vector3.UP, profile, kind, TUBE_SIDES)

## A flat collar round `axis`, `thick` deep and its band half as wide as it is deep.
func _ring(at: Vector3, axis: Vector3, radius: float, thick: float, kind: String) -> void:
	_lathe(at, axis, [Vector2(radius - thick * 0.5, 0.0), Vector2(radius + thick * 0.5, 0.0), Vector2(radius + thick * 0.5, thick), Vector2(radius - thick * 0.5, thick),
		Vector2(radius - thick * 0.5, 0.0)], kind, 20)

const SMOOTH_BELOW_RAD := 0.6

## A profile (radius, along) turned round an axis; edges stay sharp where the profile bends strongly.
func _lathe(at: Vector3, axis: Vector3, profile: Array, kind: String, sides: int) -> void:
	var tool := _surface(kind)
	var y := axis.normalized()
	var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
	var z := y.cross(x)
	var slopes := []
	for k in profile.size() - 1:
		var d: Vector2 = profile[k + 1] - profile[k]
		slopes.append(Vector2(d.y, -d.x).normalized())
	for k in profile.size() - 1:
		var p: Vector2 = profile[k]
		var q: Vector2 = profile[k + 1]
		if p.distance_to(q) < 1e-6:
			continue
		var n_p: Vector2 = slopes[k]
		var n_q: Vector2 = slopes[k]
		if k > 0 and absf(slopes[k - 1].angle_to(slopes[k])) < SMOOTH_BELOW_RAD:
			n_p = (slopes[k - 1] + slopes[k]).normalized()
		if k + 1 < slopes.size() and absf(slopes[k].angle_to(slopes[k + 1])) < SMOOTH_BELOW_RAD:
			n_q = (slopes[k] + slopes[k + 1]).normalized()
		for i in sides:
			var a := x * cos(TAU * i / sides) + z * sin(TAU * i / sides)
			var b := x * cos(TAU * (i + 1) / sides) + z * sin(TAU * (i + 1) / sides)
			var corners := [at + a * p.x + y * p.y, at + b * p.x + y * p.y, at + b * q.x + y * q.y, at + a * q.x + y * q.y]
			var normals := [a * n_p.x + y * n_p.y, b * n_p.x + y * n_p.y, b * n_q.x + y * n_q.y, a * n_q.x + y * n_q.y]
			if p.x < 1e-6:
				corners.remove_at(1)
				normals.remove_at(1)
			elif q.x < 1e-6:
				corners.remove_at(3)
				normals.remove_at(3)
			_face(tool, corners, normals)
