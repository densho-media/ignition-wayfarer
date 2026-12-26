class_name WfEngineGlow
extends Node3D
## The light of the four engines, drawn at the places, sizes and colours of the package (`engines`, src/wayfarer/eva_ops.py): the exhaust
## follows the engine power, the armour rings keep glowing after a burn. Display only; the colours are not a spectrum.

const TURNS := 40
const CORE_WIDTH := 0.34
const PLUME_POWER := 1.6
const CORE_POWER := 2.6
const SHORTEST_PLUME := 0.45
const FOLLOWS_POWER_S := 0.6
const LIGHT_RANGE_M := 70.0

var power := 0.0
var heat := 0.0
var _shown_power := -1.0
var _plumes: Array = []               # {node, material, power}
var _hot := StandardMaterial3D.new()
var _hot_parts := Node3D.new()
var _light := OmniLight3D.new()
var _hot_color := Color.WHITE

func _init(engines: Dictionary) -> void:
	if engines.is_empty():
		return
	name = "EngineGlow"
	add_child(_hot_parts)
	var c: Dictionary = engines["colors"]
	_hot_color = _color(c["hot"])
	_hot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var profile: Array = engines["plume_profile_m"]
	var outer := _lathe(profile, 1.0)
	var core := _lathe(profile, CORE_WIDTH)
	var middle := Vector3.ZERO
	for e in engines["exits"]:
		var aft := WfEvaPkg.v(e["aft"]).normalized()
		var exit := WfEvaPkg.v(e["p"])
		var place := Transform3D(_basis_x(aft), exit)
		_plume(outer, place, _color(c["plume"]), PLUME_POWER)
		_plume(core, place, _color(c["burn"]), CORE_POWER)
		for ring in engines["hot_rings"]:
			var torus := TorusMesh.new()
			torus.inner_radius = float(ring["r_m"]) - float(ring["half_width_m"])
			torus.outer_radius = float(ring["r_m"]) + float(ring["half_width_m"])
			torus.rings = 48
			torus.ring_segments = 8
			_hot_part(torus, Transform3D(place.basis * Basis(Vector3.BACK, PI * 0.5), exit + aft * float(ring["aft_m"])))
		var disc := CylinderMesh.new()
		disc.top_radius = float(engines["hot_face"]["r_m"])
		disc.bottom_radius = disc.top_radius
		disc.height = 0.04
		disc.radial_segments = 48
		_hot_part(disc, Transform3D(place.basis * Basis(Vector3.BACK, PI * 0.5), exit + aft * float(engines["hot_face"]["aft_m"])))
		middle += exit / engines["exits"].size()
	_light.position = middle
	_light.omni_range = LIGHT_RANGE_M
	_light.light_color = _color(c["plume"])
	add_child(_light)
	_show()

func set_heat(h: float) -> void:
	heat = h
	_show()

func _process(dt: float) -> void:
	_light.omni_range = LIGHT_RANGE_M * scale.x
	var next := move_toward(maxf(_shown_power, 0.0), power, dt / FOLLOWS_POWER_S)
	if next != _shown_power:
		_shown_power = next
		_show()

func _show() -> void:
	var p := maxf(_shown_power, 0.0)
	for plume in _plumes:
		plume["node"].visible = p > 0.0
		plume["node"].scale = Vector3(lerpf(SHORTEST_PLUME, 1.0, p), 1.0, 1.0)
		plume["material"].set_shader_parameter("power", p * float(plume["power"]))
	_light.visible = p > 0.0
	_light.light_energy = 4.0 * p
	var glow := maxf(heat, p)
	_hot_parts.visible = glow > 0.0
	_hot.albedo_color = Color(_hot_color.r * minf(1.0, glow * 1.6), _hot_color.g * glow, _hot_color.b * glow * glow)

func _plume(mesh: Mesh, place: Transform3D, color: Color, strength: float) -> void:
	var holder := Node3D.new()
	holder.transform = place
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/plume.gdshader")
	mat.set_shader_parameter("color", color)
	mi.material_override = mat
	holder.add_child(mi)
	add_child(holder)
	_plumes.append({"node": mi, "material": mat, "power": strength})

func _hot_part(mesh: Mesh, place: Transform3D) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.transform = place
	mi.material_override = _hot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_hot_parts.add_child(mi)

## The profile (metres aft of the exit, radius) turned about +X, UV.y along it.
static func _lathe(profile: Array, width: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var first := float(profile[0][0])
	var length := float(profile[-1][0]) - first
	for row in profile:
		for k in TURNS + 1:
			var a := TAU * k / TURNS
			var out := Vector3(0, cos(a), sin(a))
			st.set_normal(out)
			st.set_uv(Vector2(float(k) / TURNS, (float(row[0]) - first) / length))
			st.add_vertex(Vector3(float(row[0]), 0, 0) + out * float(row[1]) * width)
	var n := TURNS + 1
	for i in profile.size() - 1:
		for k in TURNS:
			var a := i * n + k
			for index in [a, a + n, a + 1, a + 1, a + n, a + n + 1]:
				st.add_index(index)
	return st.commit()

static func _basis_x(x: Vector3) -> Basis:
	var y := Vector3.UP if absf(x.y) < 0.9 else Vector3.RIGHT
	y = (y - x * y.dot(x)).normalized()
	return Basis(x, y, x.cross(y))

static func _color(rgb: Array) -> Color:
	return Color(float(rgb[0]), float(rgb[1]), float(rgb[2]))
