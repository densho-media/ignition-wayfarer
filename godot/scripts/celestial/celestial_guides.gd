class_name WfCelestialGuides
extends Node3D
## Drawn guides around the real sky (#197): the planets' orbits as thin lines, which fade out beside a world, and the tails of comets near
## the Sun. A tail's length and light are ILLUSTRATIVE; it points away from the Sun, as real gas tails do.

const LINE := preload("res://shaders/celestial/celestial_line.gdshader")
const ORBITS := {"MERCURY": "8f8a84", "VENUS": "c9a870", "EARTH_MOON_BARYCENTRE": "6f9bd6", "MARS": "c07a52", "JUPITER": "b8aa98", "SATURN": "d2bd98",
	"URANUS": "8fc4cc", "NEPTUNE": "5b7fd0", "PLUTO_BARYCENTRE": "9a7a60"}
const ORBIT_POINTS := 240
const ORBIT_STRENGTH := 0.6
const REDRAWN_AFTER_DAYS := 1500.0    # a planet's orbit turns far less than a pixel in this time
const SMALLEST_ORBIT_PX := 14.0
const COMET_AWAKE_AU := 3.0
const TAIL_AU := 0.35
const COMA_AU := 0.02                 # nearer than this the thin gas thins out for the eye inside it
const FIRST_PRIORITY := -100

var states: WfCelestialStates
var _range_m := 3000.0
var _orbits := {}                     # id -> {"node", "jd", "a_au"}
var _comets := []
var _tails := {}

func setup(from: WfCelestialStates, range_m: float) -> WfCelestialGuides:
	states = from
	_range_m = range_m
	for id in states.catalogue.bodies:
		if states.catalogue.bodies[id]["kind"] == "comet":
			_comets.append(id)
	return self

func place(eye: PackedFloat64Array, jd: float, to_scene: Basis, pixel_rad: float, overall: float) -> void:
	var from_sun := maxf(WfCelestialStates.length(eye) / WfSolarCatalogue.AU_M, 1e-6)
	var drawn_new := false
	for id in ORBITS:
		if not states.covers(id, jd):
			_hide(_orbits, id)
			continue
		if not _orbits.has(id) or absf(float(_orbits[id]["jd"]) - jd) > REDRAWN_AFTER_DAYS:
			if drawn_new:
				continue
			_trace(id, jd)
			drawn_new = true
		var orbit: Dictionary = _orbits[id]
		var size_px := atan(float(orbit["a_au"]) / from_sun) / pixel_rad
		var strength := overall * ORBIT_STRENGTH * smoothstep(SMALLEST_ORBIT_PX, 3.0 * SMALLEST_ORBIT_PX, size_px)
		orbit["node"].visible = strength > 0.004
		_aim(orbit["node"], to_scene, PackedFloat64Array([-eye[0], -eye[1], -eye[2]]), strength)
	for id in _comets:
		var there := states.remembered_place(id)
		if not states.covers(id, jd) or there.is_empty():
			_hide(_tails, id)
			continue
		var sun_au := WfCelestialStates.length(there) / WfSolarCatalogue.AU_M
		var awake := pow(clampf((COMET_AWAKE_AU - sun_au) / (COMET_AWAKE_AU - 0.5), 0.0, 1.0), 1.5)
		if awake <= 0.0:
			_hide(_tails, id)
			continue
		_tail(id, WfCelestialStates.between(eye, there), there, to_scene, awake, pixel_rad)

func lines_drawn() -> int:
	var total := 0
	for lines in [_orbits, _tails]:
		for id in lines:
			total += 1 if lines[id]["node"].visible else 0
	return total

static func _hide(lines: Dictionary, id: String) -> void:
	if lines.has(id):
		lines[id]["node"].visible = false

static func _aim(node: MeshInstance3D, to_scene: Basis, from: PackedFloat64Array, strength: float) -> void:
	var paint := node.material_override as ShaderMaterial
	paint.set_shader_parameter("to_scene", to_scene)
	paint.set_shader_parameter("from_au", Vector3(from[0] / WfSolarCatalogue.AU_M, from[1] / WfSolarCatalogue.AU_M, from[2] / WfSolarCatalogue.AU_M))
	paint.set_shader_parameter("strength", strength)

func _trace(id: String, jd: float) -> void:
	var shape := WfSolarCatalogue.ellipse_shape(states.catalogue.bodies[id]["orbit"], jd)
	var a_au: float = shape["a_m"] / WfSolarCatalogue.AU_M
	var points := PackedVector3Array()
	for i in ORBIT_POINTS + 1:
		var turn := TAU * i / ORBIT_POINTS
		var along: float = a_au * (cos(turn) - shape["e"])
		var across: float = a_au * sqrt(1.0 - shape["e"] * shape["e"]) * sin(turn)
		points.append(Vector3(along * shape["along"][0] + across * shape["across"][0], along * shape["along"][1] + across * shape["across"][1],
			along * shape["along"][2] + across * shape["across"][2]))
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = points
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINE_STRIP, parts)
	if not _orbits.has(id):
		_orbits[id] = {"node": _line_node("Orbit_%s" % id, Color(ORBITS[id]))}
	_orbits[id]["node"].mesh = mesh
	_orbits[id]["jd"] = jd
	_orbits[id]["a_au"] = a_au

func _tail(id: String, rel: PackedFloat64Array, there: PackedFloat64Array, to_scene: Basis, awake: float, pixel_rad: float) -> void:
	if not _tails.has(id):
		_tails[id] = {"node": _line_node("Tail_%s" % id, Color("a8cfe6"))}
		_tails[id]["node"].mesh = _ribbon()
	var node: MeshInstance3D = _tails[id]["node"]
	var away := WfCelestialView._vector(WfCelestialStates._unit(there))
	var sight := WfCelestialView._vector(WfCelestialStates._unit(rel))
	var across := away.cross(sight)
	node.visible = across.length() > 1e-3
	if not node.visible:
		return
	var paint := node.material_override as ShaderMaterial
	paint.set_shader_parameter("tail", true)
	paint.set_shader_parameter("tail_along", away)
	paint.set_shader_parameter("tail_across", across.normalized())
	paint.set_shader_parameter("tail_au", TAIL_AU * awake)
	paint.set_shader_parameter("head_au", maxf(5e-4, 1.6 * pixel_rad * WfCelestialStates.length(rel) / WfSolarCatalogue.AU_M))
	var outside := smoothstep(0.0, COMA_AU, WfCelestialStates.length(rel) / WfSolarCatalogue.AU_M)
	_aim(node, to_scene, rel, 0.75 * sqrt(awake) * lerpf(0.05, 1.0, outside))

func _line_node(node_name: String, colour: Color) -> MeshInstance3D:
	var paint := ShaderMaterial.new()
	paint.shader = LINE
	paint.render_priority = FIRST_PRIORITY
	paint.set_shader_parameter("range_m", _range_m)
	paint.set_shader_parameter("colour", colour)
	var node := MeshInstance3D.new()
	node.name = node_name
	node.material_override = paint
	node.custom_aabb = AABB(Vector3.ONE * -_range_m, Vector3.ONE * 2.0 * _range_m)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	add_child(node)
	return node

static func _ribbon() -> ArrayMesh:
	const LENGTHS := 24
	const WIDTHS := 6
	var at := PackedVector2Array()
	var vertices := PackedVector3Array()
	var order := PackedInt32Array()
	for i in LENGTHS + 1:
		for k in WIDTHS + 1:
			at.append(Vector2(float(i) / LENGTHS, 2.0 * k / WIDTHS - 1.0))
			vertices.append(Vector3.ZERO)
			if i < LENGTHS and k < WIDTHS:
				var here := i * (WIDTHS + 1) + k
				order.append_array([here, here + WIDTHS + 1, here + 1, here + 1, here + WIDTHS + 1, here + WIDTHS + 2])
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = vertices
	parts[Mesh.ARRAY_TEX_UV] = at
	parts[Mesh.ARRAY_INDEX] = order
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts)
	return mesh
