class_name WfHeatView
extends RefCounted
## Colours the surfaces that give off the ship's heat while the visitor looks at it from outside: the rings' rims and bow faces, which stay
## usable for the cold loops while the drive burns (src/wayfarer/thermal_loops.py), the radiator sheets behind the rings and the drive's three
## long blades. The colours stand for temperature, not for light an eye would see.

const RINGS := "rings"
const RING_FACES := ["Ring_Web_", "Ring_1_Hoop_Outer", "Ring_2_Hoop_Outer", "Ring_1_Fill_", "Ring_2_Fill_", "Prod_RA_EXT_FWD_", "Prod_RB_EXT_FWD_",
	"Prod_RA_EXT_AFT_", "Prod_RB_EXT_AFT_"]
const COLDEST_K := 320.0
const HOTTEST_K := 1800.0
const COLDEST := Color(0.86, 0.08, 0.02, 0.66)
const MIDDLE := Color(1.0, 0.42, 0.04, 0.74)
const HOTTEST := Color(1.0, 0.88, 0.45, 0.84)
const APPEARS_S := 1.2

var _glows := {}
var _surfaces := {}
var _shown := 0.0

func _init(host: WfExcursion, at_most_k: Dictionary) -> void:
	for kind in at_most_k:
		_glows[kind] = _glow(float(at_most_k[kind]), kind == RINGS)
	var glow_of := {}
	for record in host.manifest["nodes"]:
		var kind := _kind_of(str(record.get("source_name", "")))
		if kind != "" and str(record.get("kind", "")) != "radiator_zone_support":
			glow_of[record["node"]] = _glows[kind]
	for mesh in host.ship.find_children("*", "MeshInstance3D", true, false):
		var node := str(mesh.name).get_slice(".", 0)
		if glow_of.has(node):
			_surfaces[mesh] = glow_of[node]

func surfaces() -> int:
	return _surfaces.size()

func shown() -> bool:
	return _shown > 0.0

func appear(dt: float) -> void:
	if _shown == 0.0:
		for mesh in _surfaces:
			mesh.material_overlay = _surfaces[mesh]
	_share(minf(_shown + dt / APPEARS_S, 1.0))

func end() -> void:
	_share(0.0)
	for mesh in _surfaces:
		if is_instance_valid(mesh):
			mesh.material_overlay = null

func _kind_of(part: String) -> String:
	if RING_FACES.any(part.begins_with):
		return RINGS
	for kind in _glows:
		if part.begins_with(kind):
			return kind
	return ""

func _share(share: float) -> void:
	_shown = share
	for glow in _glows.values():
		glow.set_shader_parameter("shown", share)

static func _color_at(temperature_k: float) -> Color:
	var share := inverse_lerp(log(COLDEST_K), log(HOTTEST_K), log(temperature_k)) * 2.0
	return COLDEST.lerp(MIDDLE, share) if share < 1.0 else MIDDLE.lerp(HOTTEST, share - 1.0)

static func _glow(temperature_k: float, only_ahead_and_rim: bool) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load("res://shaders/heat_glow.gdshader")
	look.set_shader_parameter("glow", _color_at(temperature_k))
	look.set_shader_parameter("only_ahead_and_rim", 1.0 if only_ahead_and_rim else 0.0)
	return look
