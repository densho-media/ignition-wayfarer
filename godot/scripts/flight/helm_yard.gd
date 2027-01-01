class_name WfHelmYard
extends Node3D
## The Luna Yard's cradle as the helm sees it: a schematic truss round the berth, where the flight state has it, so the ship leaves it behind
## when the tugs pull. The same form as the web pages' cradle (web/engineering/yard-frame.js): keel and one side closed, open above, outboard
## and at both ends. PROTOTYPE: the Yard's size, place and tugs are not canon. Runtime axes: bow +X, up +Y.

const CLEARANCE_M := 5.4
const BEAM_M := 5.4
const RIB_M := 3.8
const STRUT_M := 0.33
const RIBS := 9
const THIN := 0.6
const BAY_SHARE := 1.3
const DRAWN_WITHIN_M := 2500.0        # farther off it is drawn at this range, smaller: the same picture inside the camera's far plane
const LAMP_M := 1.6
const TUG_AHEAD_M := 70.0
const TUG_APART_M := 26.0
const CABLE_M := 0.25
const STEEL := Color(0.44, 0.47, 0.50)
const LAMP := Color(1.0, 0.86, 0.62)
const TUG := Color(0.86, 0.62, 0.20)

var reach_m := 0.0
var _struts: Array[Transform3D] = []
var _tugs := Node3D.new()
var _tugs_middle := Vector3.ZERO

func setup(ship: AABB) -> WfHelmYard:
	name = "LunaYard"
	reach_m = ship.size.length() * 0.5
	_cradle(ship)
	var steel := _paint(STEEL, 0.0)
	_many(_rod(4), _struts, steel)
	var lamps: Array[Transform3D] = []
	for k in RIBS:
		for at in [Vector3(_rib_x(ship, k), _keel_y(ship) - BEAM_M, ship.end.z * 0.8), Vector3(_rib_x(ship, k), ship.end.y * 0.8, _wall_z(ship) - BEAM_M)]:
			lamps.append(Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * LAMP_M), at))
	_many(BoxMesh.new(), lamps, _paint(LAMP, 2.0))
	_add_tugs(ship, steel)
	return self

func tugs_middle() -> Vector3:
	return _tugs_middle

func tugs() -> Node3D:
	return _tugs

static func _keel_y(ship: AABB) -> float:
	return ship.position.y - CLEARANCE_M - BEAM_M / 2.0

static func _wall_z(ship: AABB) -> float:
	return ship.position.z - CLEARANCE_M - BEAM_M / 2.0

static func _rib_x(ship: AABB, k: int) -> float:
	return ship.position.x + RIB_M / 2.0 + (ship.size.x - RIB_M) * k / (RIBS - 1.0)

func _cradle(ship: AABB) -> void:
	var from_x := ship.position.x
	var to_x := ship.end.x
	for z in [0.55 * ship.end.z, 0.55 * ship.position.z]:
		_truss(Vector3(from_x, _keel_y(ship), z), Vector3(to_x, _keel_y(ship), z), Vector3.BACK, BEAM_M)
	for y in [0.45 * ship.position.y, 0.55 * ship.end.y]:
		_truss(Vector3(from_x, y, _wall_z(ship)), Vector3(to_x, y, _wall_z(ship)), Vector3.UP, BEAM_M)
	var outside_keel := _keel_y(ship) - BEAM_M / 2.0 - RIB_M / 2.0
	var outside_wall := _wall_z(ship) - BEAM_M / 2.0 - RIB_M / 2.0
	for k in RIBS:
		var x := _rib_x(ship, k)
		var path := [Vector3(x, outside_keel, 0.75 * ship.end.z), Vector3(x, outside_keel, ship.position.z), Vector3(x, ship.position.y, outside_wall),
			Vector3(x, 0.75 * ship.end.y, outside_wall)]
		for i in path.size() - 1:
			_truss(path[i], path[i + 1], Vector3.RIGHT, RIB_M)

func _truss(from: Vector3, to: Vector3, sideways: Vector3, depth_m: float) -> void:
	var along := (to - from).normalized()
	var side := sideways * depth_m / 2.0
	var rise := along.cross(sideways).normalized() * depth_m / 2.0
	var corners := [side + rise, rise - side, -side - rise, side - rise]
	var bays := maxi(1, roundi(from.distance_to(to) / (depth_m * BAY_SHARE)))
	for c in 4:
		_strut(from + corners[c], to + corners[c], STRUT_M)
	for bay in bays + 1:
		var here := from.lerp(to, float(bay) / bays)
		var next := from.lerp(to, float(bay + 1) / bays)
		for c in 4:
			_strut(here + corners[c], here + corners[(c + 1) % 4], STRUT_M * THIN)
			if bay < bays:
				_strut(here + corners[(c + bay % 2) % 4], next + corners[(c + 1 - bay % 2) % 4], STRUT_M * THIN)

func _strut(from: Vector3, to: Vector3, radius_m: float) -> void:
	_struts.append(_between(from, to, radius_m))

static func _between(from: Vector3, to: Vector3, radius_m: float) -> Transform3D:
	var along := to - from
	var up := along.normalized()
	var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.UP).normalized()
	return Transform3D(Basis(side * radius_m, along, side.cross(up) * radius_m), (from + to) / 2.0)

static func _rod(sides: int) -> CylinderMesh:
	var rod := CylinderMesh.new()
	rod.top_radius = 1.0
	rod.bottom_radius = 1.0
	rod.height = 1.0
	rod.radial_segments = sides
	rod.rings = 0
	rod.cap_top = false
	rod.cap_bottom = false
	return rod

static func _paint(color: Color, glow: float) -> StandardMaterial3D:
	return WfShipPaint.glowing(color, glow, 0.6, 0.3) if glow > 0.0 else WfShipPaint.matt(color, 0.6, 0.3)

func _many(mesh: Mesh, places: Array[Transform3D], paint: Material) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

## Two tugs ahead of the bow on cables. They pull forward, so nothing of theirs blows on the ship's drive or the Yard.
func _add_tugs(ship: AABB, steel: Material) -> void:
	_tugs_middle = Vector3(ship.end.x + TUG_AHEAD_M, 0.0, 0.0)
	for side in [-1.0, 1.0]:
		var at := Vector3(ship.end.x + TUG_AHEAD_M, 0.0, side * TUG_APART_M)
		var tug := MeshInstance3D.new()
		var hull := CapsuleMesh.new()
		hull.radius = 3.0
		hull.height = 14.0
		tug.mesh = hull
		tug.material_override = _paint(TUG, 0.0)
		tug.transform = Transform3D(Basis(Vector3.BACK, PI / 2.0), at)
		_tugs.add_child(tug)
		var cable := MeshInstance3D.new()
		cable.mesh = _rod(4)
		cable.material_override = steel
		cable.transform = _between(Vector3(ship.end.x - 2.0, 0.0, side * 4.0), at - Vector3(7.0, 0.0, 0.0), CABLE_M)
		_tugs.add_child(cable)

## Stands the cradle where the Yard is: `berth` the way from the ship to the berth's middle and `turned` the Yard's attitude, in the ship's
## runtime axes; `eye` is the camera.
func place(berth: Vector3, turned: Basis, eye: Vector3) -> void:
	var from_eye := berth - eye
	var shrink := minf(1.0, DRAWN_WITHIN_M / maxf(from_eye.length(), 1.0))
	transform = Transform3D(turned.scaled(Vector3.ONE * shrink), eye + from_eye * shrink)
