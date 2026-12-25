class_name WfBladeHeat
extends RefCounted
## The radiator blades in the colours of their temperature, blade by blade, as the drone's heat camera shows them (#249). Colours stand for
## temperature, not for light an eye would see.

const CELL := "Blade_Cell_"
const BRIGHTEST_K := 1500.0
const BLACK_HOT := Color(0.16, 0.02, 0.10, 0.92)
const RED_HOT := Color(0.92, 0.16, 0.02, 0.94)
const YELLOW_HOT := Color(1.0, 0.86, 0.36, 0.96)
const LIFTED_M := 1.2

var _cells: Array = []                   # per blade: its sheets
var _looks: Array = []

func setup(ship: Node3D, manifest: Dictionary, blades: Array) -> WfBladeHeat:
	var is_cell := {}
	for record in manifest.get("nodes", []):
		if str(record.get("source_name", "")).begins_with(CELL):
			is_cell[record["node"]] = true
	for blade in blades:
		_cells.append([])
		var look := WfHeatView._glow(WfHeatView.HOTTEST_K, false)
		look.set_shader_parameter("lifted_m", LIFTED_M)
		_looks.append(look)
	for mesh: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		if is_cell.has(str(mesh.name).get_slice(".", 0)):
			_cells[_blade_at(mesh.global_transform * mesh.get_aabb().get_center(), blades)].append(mesh)
	return self

func cells(blade: int) -> Array:
	return _cells[blade]

static func _blade_at(place: Vector3, blades: Array) -> int:
	var angle := azimuth_rad(place)
	var nearest := 0
	for i in blades.size():
		if _apart(angle, blades[i]) < _apart(angle, blades[nearest]):
			nearest = i
	return nearest

static func _apart(angle_rad: float, blade: Dictionary) -> float:
	return absf(angle_difference(angle_rad, deg_to_rad(float(blade["azimuth_deg"]))))

## Scene axes (bow +X, dorsal +Y) and the ship's azimuth about the bow, counted from port to dorsal.
static func azimuth_rad(place: Vector3) -> float:
	return atan2(place.y, -place.z)

static func place(x_m: float, radius_m: float, at_azimuth_rad: float) -> Vector3:
	return Vector3(x_m, radius_m * sin(at_azimuth_rad), -radius_m * cos(at_azimuth_rad))

## As bright as the heat a sheet gives off, which goes with the fourth power of its temperature.
static func color_at(temperature_k: float) -> Color:
	var share := minf(pow(temperature_k / BRIGHTEST_K, 4.0), 1.0) * 2.0
	return BLACK_HOT.lerp(RED_HOT, share) if share < 1.0 else RED_HOT.lerp(YELLOW_HOT, share - 1.0)

func show(temperatures_k: Array) -> void:
	for blade in _cells.size():
		_looks[blade].set_shader_parameter("glow", color_at(temperatures_k[blade]))
		_looks[blade].set_shader_parameter("shown", 1.0)
		for mesh in _cells[blade]:
			mesh.material_overlay = _looks[blade]

func hide() -> void:
	for meshes in _cells:
		for mesh in meshes:
			mesh.material_overlay = null
