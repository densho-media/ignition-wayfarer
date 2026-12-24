class_name WfCelestialPopulations
extends Node3D
## The belts, the scattered disc and the Oort Cloud as drawn samples (#197): a fixed number of repeatable members of each statistical
## population, in chunks. The chunks shown follow the population's size in the view, and each chunk is one draw. The members' orbits are read
## a few per frame, so no frame waits for them. Always shown as dots, never named or arrived at: nobody has seen these objects.

const DOTS := preload("res://shaders/celestial/celestial_members.gdshader")
const MEMBERS_PER_CHUNK := 750
const READING_BUDGET_USEC := 1500
const FULL_FROM_RAD := 0.6            # the sample is complete once the population's radius fills this much of the view
const GONE_BELOW_PX := 10.0
const FIRST_PRIORITY := -110

## `reach_au` is the radius the population fills; `from_au`: the eye's distance from the Sun over which it fades in; `dot_px`: dot size.
const LAYERS := {
	"MAIN_BELT": {"chunks": 4, "colour": "e2a65a", "reach_au": 3.3, "from_au": [0.0, 0.5], "strength": 0.75, "dot_px": 2.3},
	"KUIPER_BELT": {"chunks": 5, "colour": "5f9cf0", "reach_au": 48.0, "from_au": [6.0, 24.0], "strength": 0.9, "dot_px": 2.6},
	"SCATTERED_DISC": {"chunks": 2, "colour": "4fd0b0", "reach_au": 150.0, "from_au": [20.0, 60.0], "strength": 0.8, "dot_px": 2.4},
	"OORT_CLOUD": {"chunks": 6, "colour": "9a78f0", "reach_au": 40000.0, "from_au": [250.0, 2500.0], "strength": 0.8, "dot_px": 2.4},
}

var catalogue: WfSolarCatalogue
var shown := {}                       # id -> {"members", "strength", "evidence"} for a HUD that must say what the dots are
var _range_m := 3000.0
var _chunks := {}                     # id -> [MeshInstance3D]
var _reading := {}                    # the chunk being read: {"id", "arrays", "next"}
var _reference_jd := {}

func setup(from: WfSolarCatalogue, range_m: float) -> WfCelestialPopulations:
	catalogue = from
	_range_m = range_m
	for id in LAYERS:
		_chunks[id] = []
		var valid: Array = catalogue.populations[id].get("valid_jd_tdb", [WfSolarCatalogue.JD_J2000, WfSolarCatalogue.JD_J2000])
		_reference_jd[id] = 0.5 * (valid[0] + valid[1])
	return self

func place(eye: PackedFloat64Array, jd: float, to_scene: Basis, pixel_rad: float, overall: float) -> void:
	var eye_au := Vector3(eye[0] / WfSolarCatalogue.AU_M, eye[1] / WfSolarCatalogue.AU_M, eye[2] / WfSolarCatalogue.AU_M)
	var from_sun := maxf(eye_au.length(), 1e-6)
	var wanted := {}
	shown = {}
	for id in LAYERS:
		var layer: Dictionary = LAYERS[id]
		var size_rad := atan(float(layer["reach_au"]) / from_sun)
		var strength: float = overall * float(layer["strength"]) * smoothstep(layer["from_au"][0], layer["from_au"][1], from_sun) \
			* smoothstep(GONE_BELOW_PX, 4.0 * GONE_BELOW_PX, size_rad / pixel_rad) * (1.0 if _covers(id, jd) else 0.0)
		var chunks: int = 0 if strength <= 0.004 else ceili(float(layer["chunks"]) * clampf(size_rad / FULL_FROM_RAD, 0.05, 1.0))
		wanted[id] = chunks
		var members := 0
		for i in _chunks[id].size():
			var chunk: MeshInstance3D = _chunks[id][i]
			chunk.visible = i < chunks
			if not chunk.visible:
				continue
			members += MEMBERS_PER_CHUNK
			var paint := chunk.material_override as ShaderMaterial
			paint.set_shader_parameter("to_scene", to_scene)
			paint.set_shader_parameter("eye_au", eye_au)
			paint.set_shader_parameter("days", jd - float(_reference_jd[id]))
			var share: float = float(layer["chunks"]) * clampf(size_rad / FULL_FROM_RAD, 0.05, 1.0) - i
			paint.set_shader_parameter("strength", strength * clampf(share, 0.0, 1.0))
		if members > 0:
			shown[id] = {"members": members, "strength": strength, "evidence": catalogue.populations[id]["evidence"]}
	_read_more(wanted)

func _covers(id: String, jd: float) -> bool:
	if not catalogue.populations[id].has("valid_jd_tdb"):
		return true
	var valid: Array = catalogue.populations[id]["valid_jd_tdb"]
	return jd >= valid[0] and jd <= valid[1]

func members_held() -> int:
	var total := 0
	for id in _chunks:
		total += _chunks[id].size() * MEMBERS_PER_CHUNK
	return total

func members_drawn() -> int:
	var total := 0
	for id in shown:
		total += shown[id]["members"]
	return total

func reading() -> bool:
	return not _reading.is_empty()

func _read_more(wanted: Dictionary) -> void:
	if _reading.is_empty():
		for id in LAYERS:
			if _chunks[id].size() < wanted[id]:
				_reading = {"id": id, "next": 0, "places": PackedVector3Array(), "orbits": PackedFloat32Array(), "along": PackedFloat32Array(),
					"across": PackedFloat32Array()}
				break
		if _reading.is_empty():
			return
	var started := Time.get_ticks_usec()
	while _reading["next"] < MEMBERS_PER_CHUNK and Time.get_ticks_usec() - started < READING_BUDGET_USEC:
		_read_member(_reading["id"], _chunks[_reading["id"]].size() * MEMBERS_PER_CHUNK + int(_reading["next"]))
		_reading["next"] += 1
	if _reading["next"] >= MEMBERS_PER_CHUNK:
		_finish_chunk()

func _read_member(id: String, index: int) -> void:
	var member := catalogue.population_member(id, index)
	var look := fposmod(index * 0.61803398875, 1.0)
	if member.has("position_m"):
		var p: PackedFloat64Array = member["position_m"]
		_reading["places"].append(Vector3(p[0] / WfSolarCatalogue.AU_M, p[1] / WfSolarCatalogue.AU_M, p[2] / WfSolarCatalogue.AU_M))
		_reading["orbits"].append_array([0.0, 0.0, 0.0, 0.0])
		_reading["along"].append_array([0.0, 0.0, 0.0, look])
		_reading["across"].append_array([0.0, 0.0, 0.0, 0.0])
		return
	var shape := WfSolarCatalogue.ellipse_shape(member["orbit"], _reference_jd[id])
	_reading["places"].append(Vector3.ZERO)
	_reading["orbits"].append_array([shape["a_m"] / WfSolarCatalogue.AU_M, shape["e"], shape["mean_anomaly_rad"], shape["rate_rad_day"]])
	_reading["along"].append_array([shape["along"][0], shape["along"][1], shape["along"][2], look])
	_reading["across"].append_array([shape["across"][0], shape["across"][1], shape["across"][2], 0.0])

func _finish_chunk() -> void:
	var id: String = _reading["id"]
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = _reading["places"]
	parts[Mesh.ARRAY_CUSTOM0] = _reading["orbits"]
	parts[Mesh.ARRAY_CUSTOM1] = _reading["along"]
	parts[Mesh.ARRAY_CUSTOM2] = _reading["across"]
	var four_floats := Mesh.ARRAY_CUSTOM_RGBA_FLOAT
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, parts, [], {}, four_floats << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		| four_floats << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT | four_floats << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT)
	var paint := ShaderMaterial.new()
	paint.shader = DOTS
	paint.render_priority = FIRST_PRIORITY
	paint.set_shader_parameter("range_m", _range_m)
	paint.set_shader_parameter("colour", Color(LAYERS[id]["colour"]))
	paint.set_shader_parameter("dot_px", float(LAYERS[id]["dot_px"]))
	paint.set_shader_parameter("clear_au", 0.02 if id != "OORT_CLOUD" else 400.0)
	var chunk := MeshInstance3D.new()
	chunk.name = "%s_%d" % [id, _chunks[id].size()]
	chunk.mesh = mesh
	chunk.material_override = paint
	chunk.custom_aabb = AABB(Vector3.ONE * -_range_m, Vector3.ONE * 2.0 * _range_m)
	chunk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	chunk.visible = false
	add_child(chunk)
	_chunks[id].append(chunk)
	_reading = {}
