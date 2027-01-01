class_name WfGasBottle
extends Node3D
## One nitrogen bottle of the flight backpack, with a lit strip along its side that shows how full it is.

const RADIUS_M := 0.12
const STRIP_WIDTH_M := 0.035
const HULL := Color(0.80, 0.81, 0.80)
const FULL := Color(0.45, 0.85, 1.0)
const LOW := Color(1.0, 0.72, 0.25)
const EMPTY := Color(1.0, 0.35, 0.28)
const LOW_BELOW := 0.4
const EMPTY_BELOW := 0.15

var length_m := 0.9
var _strip := MeshInstance3D.new()
var _light := StandardMaterial3D.new()
var _shown := -1.0

static func color_of(share: float) -> Color:
	return EMPTY if share < EMPTY_BELOW else LOW if share < LOW_BELOW else FULL

func _init(length := 0.9) -> void:
	length_m = length
	var hull := MeshInstance3D.new()
	var shape := CapsuleMesh.new()
	shape.radius = RADIUS_M
	shape.height = length_m
	shape.radial_segments = 24
	hull.mesh = shape
	hull.material_override = WfShipPaint.matt(HULL, 0.45)
	add_child(hull)
	_box(Vector3(STRIP_WIDTH_M + 0.016, _strip_m() + 0.016, 0.01), -RADIUS_M, WfShipPaint.matt(Color(0.05, 0.06, 0.07)))
	_light.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var bar := BoxMesh.new()
	bar.size = Vector3(STRIP_WIDTH_M, 1.0, 0.01)
	_strip.mesh = bar
	_strip.material_override = _light
	_strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_strip)
	show_share(1.0)

func _strip_m() -> float:
	return length_m - 2.4 * RADIUS_M

func show_share(share: float) -> void:
	if absf(share - _shown) < 0.003:
		return
	_shown = share
	var lit_m := maxf(0.005, _strip_m() * clampf(share, 0.0, 1.0))
	_strip.scale = Vector3(1.0, lit_m, 1.0)
	_strip.position = Vector3(0, (lit_m - _strip_m()) * 0.5, -RADIUS_M - 0.006)
	_light.albedo_color = color_of(share)

func _box(size: Vector3, z: float, paint: Material) -> void:
	var part := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	part.mesh = mesh
	part.material_override = paint
	part.position.z = z
	add_child(part)
