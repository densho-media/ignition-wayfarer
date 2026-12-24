class_name WfCelestialView
extends Node3D
## The Solar System around the eye, at every scale from a surface to the Oort Cloud (#197). Place it with the eye's own position:
##
##   view.place(eye_m, jd_tdb, ecliptic_to_scene, pixel_rad)
##
## The eye is the origin: each body's place relative to it is formed in float64 and only its direction, size and height reach the GPU, so
## nothing shakes at any distance. Directions and sizes are the true ones. Everything is drawn on a sky `range_m` away (small bodies' shapes
## a little nearer), behind anything the scene itself draws closer; worlds cover each other from far to near. Nothing here is a ship fact.

const SURFACE := preload("res://shaders/celestial/celestial_body.gdshader")
const ROCK := preload("res://shaders/celestial/celestial_rock.gdshader")

const MAX_BODIES := 20                # drawn at once, however many the catalogue holds
const MAX_MAPS := 6                   # surface maps kept in memory
const REFRESHED_PER_FRAME := 4        # bodies out of sight brought up to date each frame while time runs
const FAINTEST_SEEN := 6.5            # visual magnitude
const BRIGHTEST_POINT := -4.0
const DISC_FROM_PX := 0.7             # angular radius where a point begins to turn into its true disc...
const DISC_ALL_PX := 2.6              # ...and where only the disc is left
const MAP_FROM_PX := 3.0
const MAP_ALL_PX := 7.0
const SHAPE_FROM_PX := 9.0            # a small body's own lumps grow in between these sizes
const SHAPE_ALL_PX := 32.0
const FINE_SHAPE_PX := 60.0
const POINT_REACH_PX := 4.0
const RING_REACH := 2.36
const AIR_REACH_HEIGHTS := 2.4
const CAP_MARGIN := 1.03
const WHOLE_SKY_RAD := 0.985 * PI
const DEEPEST_GAP := 1.0e-6           # an eye never goes below a millionth of a radius above the ground
const FIRST_PRIORITY := -90
const SHAPE_RANGE_SHARE := 0.85

var range_m := 3000.0
var states: WfCelestialStates
var populations: WfCelestialPopulations
var guides: WfCelestialGuides
var shown := {}                       # id -> what is drawn and what it stands for, for a HUD and the checks
var landmarks := {}                   # id -> direction of planets and dwarf planets too faint to see, for a HUD that marks where they are
var out_of_date := []                 # bodies the catalogue does not cover on this date
var guide_strength := 1.0             # orbits, population dots: 0 leaves only what an eye would see
var _ids := []
var _slots := {}                      # id -> {"cap", "shape"}: reused nodes
var _free_slots := []
var _maps := {}                       # id -> {"texture", "used"}
var _frame := 0
var _cursor := 0
var _cap_mesh: ArrayMesh
var _shape_meshes := []

func setup(catalogue: WfSolarCatalogue, sky_range_m := 3000.0) -> WfCelestialView:
	range_m = sky_range_m
	states = WfCelestialStates.new().setup(catalogue)
	for id in catalogue.bodies:
		if catalogue.bodies[id]["kind"] != "barycentre":
			_ids.append(id)
	_cap_mesh = _cap()
	_shape_meshes = [_ball(48, 24), _ball(192, 96)]
	populations = WfCelestialPopulations.new().setup(catalogue, range_m)
	guides = WfCelestialGuides.new().setup(states, range_m)
	add_child(populations)
	add_child(guides)
	return self

func place(eye: PackedFloat64Array, jd: float, to_scene: Basis, pixel_rad: float) -> void:
	_frame += 1
	var candidates := _candidates(eye, jd, to_scene, pixel_rad)
	var nearest_rad := 0.0
	shown = {}
	for i in candidates.size():
		var body: Dictionary = candidates[i]
		_draw(body, jd, to_scene, pixel_rad, FIRST_PRIORITY + i, eye)
		shown[body["id"]] = body
		if body["id"] != "SUN":
			nearest_rad = maxf(nearest_rad, body["angular_radius_rad"])
	for id in _slots.keys():
		if not shown.has(id):
			_release(id)
	var open_space := guide_strength * (1.0 - smoothstep(0.03, 0.15, nearest_rad))
	populations.place(eye, jd, to_scene, pixel_rad, open_space)
	guides.place(eye, jd, to_scene, pixel_rad, open_space)

## Bodies worth drawing, far to near. Each: id, direction, distance, sizes, light, and the form it takes.
func _candidates(eye: PackedFloat64Array, jd: float, to_scene: Basis, pixel_rad: float) -> Array:
	var found := []
	out_of_date = []
	landmarks = {}
	var turn := {}
	for k in REFRESHED_PER_FRAME:
		turn[_ids[(_cursor + k) % _ids.size()]] = true
	_cursor = (_cursor + REFRESHED_PER_FRAME) % _ids.size()
	for id in _ids:
		if not states.covers(id, jd):
			out_of_date.append(id)
			continue
		var there := states.remembered_place(id)
		if there.is_empty() or _slots.has(id) or turn.has(id):
			there = states.place(id, jd)
		var body := _seen(id, there, eye, pixel_rad)
		if body["form"] != "UNSEEN":
			found.append(body)
		elif states.catalogue.bodies[id]["kind"] in ["planet", "dwarf planet"]:
			landmarks[id] = _direction(body, to_scene)
	found = _in_the_open(found)
	if found.size() > MAX_BODIES:
		found.sort_custom(func(a, b): return a["prominence"] > b["prominence"])
		found.resize(MAX_BODIES)
	for body in found:
		var fresh := states.place(body["id"], jd)
		if fresh != body["place"]:
			body.merge(_seen(body["id"], fresh, eye, pixel_rad), true)
	found.sort_custom(func(a, b): return a["distance_m"] > b["distance_m"])
	return found

## Leaves out what stands wholly behind a nearer body.
static func _in_the_open(found: Array) -> Array:
	var covers := found.filter(func(body): return body["radius_px"] > 4.0)
	return found.filter(func(body): return not covers.any(func(cover): return _hides(cover, body)))

static func _hides(cover: Dictionary, body: Dictionary) -> bool:
	if cover["distance_m"] >= body["distance_m"] or cover["form"] == "SHAPE":
		return false
	var a: PackedFloat64Array = cover["rel"]
	var b: PackedFloat64Array = body["rel"]
	var apart := acos(clampf((a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / (cover["distance_m"] * body["distance_m"]), -1.0, 1.0))
	return apart + body["angular_radius_rad"] < 0.9 * cover["angular_radius_rad"]

func _seen(id: String, there: PackedFloat64Array, eye: PackedFloat64Array, pixel_rad: float) -> Dictionary:
	var rel := WfCelestialStates.between(eye, there)
	var distance := maxf(WfCelestialStates.length(rel), 1.0)
	var record: Dictionary = states.catalogue.bodies[id]
	var size := WfCelestialLooks.radius(id, record)
	var radius: float = size["radius_m"]
	var angular := asin(minf(radius / distance, 1.0))
	var px := angular / pixel_rad
	var sun_distance := WfCelestialStates.length(there)
	var bright := WfCelestialStates.SUN_MAGNITUDE_AT_1_AU + 5.0 * log(distance / WfSolarCatalogue.AU_M) / log(10.0)
	if id != "SUN":
		var phase := acos(clampf((rel[0] * there[0] + rel[1] * there[1] + rel[2] * there[2]) / (distance * sun_distance), -1.0, 1.0))
		bright = WfCelestialStates.magnitude(radius, float(WfCelestialLooks.of(id)["albedo"]), sun_distance, distance, phase)
	var form := "DISC" if px >= DISC_FROM_PX else ("POINT" if bright <= FAINTEST_SEEN else "UNSEEN")
	if form == "DISC" and px > SHAPE_FROM_PX and WfCelestialLooks.of(id).get("lumpy", false):
		form = "SHAPE"
	return {"id": id, "form": form, "place": there, "rel": rel, "distance_m": distance, "radius_m": radius, "radius_measured": size["measured"],
		"angular_radius_rad": angular, "radius_px": px, "magnitude": bright, "sun_distance_m": sun_distance, "evidence": record["evidence"],
		"enlarged": px < DISC_ALL_PX, "prominence": px * 10.0 + clampf((FAINTEST_SEEN - bright) / 10.0, 0.0, 3.0)}

static func _direction(body: Dictionary, to_scene: Basis) -> Vector3:
	return (to_scene * _vector(WfCelestialStates._unit(body["rel"]))).normalized()

## Exposure follows the sunlight at the eye, as an eye adapts: a world beside the eye looks equally bright at Earth and at Neptune.
static func relative_light(eye: PackedFloat64Array, sun_distance_m: float) -> float:
	var ratio := WfCelestialStates.irradiance(sun_distance_m) / WfCelestialStates.irradiance(maxf(WfCelestialStates.length(eye), 0.2 * WfSolarCatalogue.AU_M))
	return clampf(pow(ratio, 0.5), 0.04, 2.0)

func _draw(body: Dictionary, jd: float, to_scene: Basis, pixel_rad: float, priority: int, eye: PackedFloat64Array) -> void:
	var id: String = body["id"]
	var look := WfCelestialLooks.of(id)
	var rel: PackedFloat64Array = body["rel"]
	body["direction"] = _direction(body, to_scene)
	body["sun_share"] = states.sun_share(id, jd)
	var light := relative_light(eye, maxf(body["sun_distance_m"], 1.0)) * float(body["sun_share"])
	var axes := states.axes(id, jd)
	var half: Array = WfCelestialLooks.half_axes(id)
	var radius: float = body["radius_m"]
	var eye_body := PackedFloat64Array()          # the eye from the body's centre, body axes, in body radii
	var sun_body := Vector3.ZERO
	var there: PackedFloat64Array = body["place"]
	var from_sun := maxf(body["sun_distance_m"], 1.0)
	for k in 3:
		eye_body.append(-(rel[0] * axes[3 * k] + rel[1] * axes[3 * k + 1] + rel[2] * axes[3 * k + 2]) / radius)
		sun_body[k] = -(there[0] * axes[3 * k] + there[1] * axes[3 * k + 1] + there[2] * axes[3 * k + 2]) / from_sun
	var body_to_scene := to_scene * Basis(Vector3(axes[0], axes[1], axes[2]), Vector3(axes[3], axes[4], axes[5]), Vector3(axes[6], axes[7], axes[8]))
	var slot := _slot(id)
	slot["cap"].visible = body["form"] != "SHAPE"
	slot["shape"].visible = body["form"] == "SHAPE"
	if body["form"] == "SHAPE":
		_draw_shape(slot["shape"], body, look, half, eye_body, sun_body, body_to_scene, light)
	else:
		_draw_cap(slot["cap"], body, look, half, eye_body, sun_body, body_to_scene, light, pixel_rad, priority)

func _draw_cap(cap: MeshInstance3D, body: Dictionary, look: Dictionary, half: Array, eye_body: PackedFloat64Array, sun_body: Vector3, body_to_scene: Basis,
		light: float, pixel_rad: float, priority: int) -> void:
	var paint := cap.material_override as ShaderMaterial
	paint.render_priority = priority
	var round_eye := PackedFloat64Array([eye_body[0] / half[0], eye_body[1] / half[1], eye_body[2] / half[2]])
	var gap := maxf(round_eye[0] * round_eye[0] + round_eye[1] * round_eye[1] + round_eye[2] * round_eye[2] - 1.0, DEEPEST_GAP)
	var centre := sqrt(gap + 1.0)
	body["height_m"] = (centre - 1.0) * float(body["radius_m"])
	var inward := PackedFloat64Array([-round_eye[0], -round_eye[1], -round_eye[2]])
	inward = WfCelestialStates._unit(inward)
	var side := WfCelestialStates._unit(WfCelestialStates._cross(PackedFloat64Array([0.0, 0.0, 1.0] if absf(inward[2]) < 0.9 else [1.0, 0.0, 0.0]), inward))
	var other := WfCelestialStates._cross(inward, side)
	var px: float = body["radius_px"]
	var disc := smoothstep(DISC_FROM_PX, DISC_ALL_PX, px)
	var air: Array = look.get("air", ["000000", 0.0, 0.01])
	var reach := RING_REACH if look.get("ringed", false) else 1.0 + AIR_REACH_HEIGHTS * float(air[2])
	var spread := WHOLE_SKY_RAD if centre <= reach * 1.05 else asin(reach / centre)
	if look.get("star", false):
		spread += _glare_rad(pixel_rad)
	var narrowest: float = [half[0], half[1], half[2]].min()
	spread = minf(maxf(spread * CAP_MARGIN, POINT_REACH_PX * pixel_rad / narrowest), WHOLE_SKY_RAD)
	paint.set_shader_parameter("range_m", range_m)
	paint.set_shader_parameter("pixel_rad", pixel_rad)
	paint.set_shader_parameter("spread_rad", spread)
	paint.set_shader_parameter("centre", centre)
	paint.set_shader_parameter("gap", gap)
	paint.set_shader_parameter("eye_to_body", Basis(_vector(side), _vector(other), _vector(inward)))
	paint.set_shader_parameter("body_to_scene", body_to_scene)
	paint.set_shader_parameter("to_sun", sun_body)
	paint.set_shader_parameter("to_sun_round", (sun_body / Vector3(half[0], half[1], half[2])).normalized())
	paint.set_shader_parameter("eye_round", _vector(round_eye))
	paint.set_shader_parameter("sunlight", light)
	paint.set_shader_parameter("disc", disc)
	paint.set_shader_parameter("point_light", _point_light(body["magnitude"], px))
	paint.set_shader_parameter("glare_rad", _glare_rad(pixel_rad))
	var wants_map := smoothstep(MAP_FROM_PX, MAP_ALL_PX, px) if WfCelestialLooks.map_path(body["id"]) != "" else 0.0
	var texture := _map(body["id"]) if wants_map > 0.0 else null
	body["mapped"] = texture != null
	paint.set_shader_parameter("map_share", wants_map if texture != null else 0.0)
	paint.set_shader_parameter("surface_map", texture)
	if texture != null:
		paint.set_shader_parameter("map_texel", TAU / texture.get_width())

## Turns ecliptic directions into the scene of a camera looking along `sight`, north of the ecliptic up.
static func facing(sight: PackedFloat64Array) -> Basis:
	var ahead := _vector(WfCelestialStates._unit(sight))
	var right := ahead.cross(Vector3(0, 0, 1)).normalized()
	var up := right.cross(ahead)
	return Basis(right, up, -ahead).transposed()

## The Sun's glare is a fixed patch of the picture, as in an eye or a lens; its disc keeps its true size.
static func _glare_rad(pixel_rad: float) -> float:
	return minf(150.0 * pixel_rad, 0.25)

static func _point_light(magnitude: float, px: float) -> float:
	var by_brightness := pow(clampf((FAINTEST_SEEN - magnitude) / (FAINTEST_SEEN - BRIGHTEST_POINT), 0.0, 1.0), 0.6)
	return maxf(by_brightness, smoothstep(0.4, DISC_FROM_PX, px))

func _draw_shape(shape: MeshInstance3D, body: Dictionary, look: Dictionary, half: Array, eye_body: PackedFloat64Array, sun_body: Vector3, body_to_scene: Basis,
		light: float) -> void:
	var paint := shape.material_override as ShaderMaterial
	var px: float = body["radius_px"]
	var radius: float = body["radius_m"]
	var tallest: float = [half[0], half[1], half[2]].max() * 1.35
	var shrink := range_m * SHAPE_RANGE_SHARE / (float(body["distance_m"]) / radius + tallest)      # the same picture, scaled about the eye
	shape.mesh = _shape_meshes[1 if px > FINE_SHAPE_PX else 0]
	shape.basis = body_to_scene.scaled(Vector3.ONE * shrink)
	shape.position = body["direction"] * (float(body["distance_m"]) / radius * shrink)
	paint.set_shader_parameter("lumps", smoothstep(SHAPE_FROM_PX, SHAPE_ALL_PX, px))
	paint.set_shader_parameter("to_sun", sun_body)
	paint.set_shader_parameter("eye_body", _vector(eye_body))
	paint.set_shader_parameter("sunlight", light)
	body["height_m"] = float(body["distance_m"]) - radius
	body["mapped"] = false

func _slot(id: String) -> Dictionary:
	if _slots.has(id):
		return _slots[id]
	var slot: Dictionary
	if _free_slots.is_empty():
		slot = {"cap": _instance(_cap_mesh, SURFACE), "shape": _instance(_shape_meshes[0], ROCK)}
	else:
		slot = _free_slots.pop_back()
	_slots[id] = slot
	_dress(slot, id)
	return slot

func _release(id: String) -> void:
	_slots[id]["cap"].visible = false
	_slots[id]["shape"].visible = false
	(_slots[id]["cap"].material_override as ShaderMaterial).set_shader_parameter("surface_map", null)
	_free_slots.append(_slots[id])
	_slots.erase(id)

func _instance(mesh: Mesh, shader: Shader) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = ShaderMaterial.new()
	node.material_override.shader = shader
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if shader == SURFACE:
		node.custom_aabb = AABB(Vector3.ONE * -range_m, Vector3.ONE * 2.0 * range_m)
	else:
		node.extra_cull_margin = 1.0
	node.visible = false
	add_child(node)
	return node

func _dress(slot: Dictionary, id: String) -> void:
	var look := WfCelestialLooks.of(id)
	var surface: Dictionary = look.get("surface", {})
	var half: Array = WfCelestialLooks.half_axes(id)
	var air: Array = look.get("air", ["000000", 0.0, 0.01])
	var cap := slot["cap"].material_override as ShaderMaterial
	var shape := slot["shape"].material_override as ShaderMaterial
	slot["cap"].name = "Body_%s" % id
	slot["shape"].name = "Shape_%s" % id
	for paint in [cap, shape]:
		paint.set_shader_parameter("half_axes", Vector3(half[0], half[1], half[2]))
		paint.set_shader_parameter("tint", Color(look["colour"]))
	for key in ["dusty", "relief", "grain", "banded"]:
		cap.set_shader_parameter(key, float(surface.get(key, 0.0)))
	cap.set_shader_parameter("cratered", float(surface.get("cratered", 1.0)))
	cap.set_shader_parameter("dark_side", float(look.get("dark_side", 0.0)))
	cap.set_shader_parameter("sea_shine", float(look.get("sea_shine", 0.0)))
	cap.set_shader_parameter("air", Color(air[0]))
	cap.set_shader_parameter("air_strength", float(air[1]))
	cap.set_shader_parameter("air_height", float(air[2]))
	cap.set_shader_parameter("ringed", look.get("ringed", false))
	cap.set_shader_parameter("star", look.get("star", false))
	shape.set_shader_parameter("seed", float(absi(hash(id)) % 97))
	shape.set_shader_parameter("two_lobes", float(look.get("two_lobes", 0.0)))

var _loaded_on_frame := -1

## A body's surface map: one is loaded per frame at most, and the least recently shown makes room. Null means: show the plain colour now.
func _map(id: String) -> Texture2D:
	if _maps.has(id):
		_maps[id]["used"] = _frame
		return _maps[id]["texture"]
	if _loaded_on_frame == _frame:
		return null
	if _maps.size() >= MAX_MAPS:
		var oldest = null
		for other in _maps:
			if _maps[other]["used"] < _frame - 1 and (oldest == null or _maps[other]["used"] < _maps[oldest]["used"]):
				oldest = other
		if oldest == null:
			return null
		_maps.erase(oldest)
	_loaded_on_frame = _frame
	var path := WfCelestialLooks.map_path(id)
	_maps[id] = {"texture": load(path) if ResourceLoader.exists(path) else null, "used": _frame}
	return _maps[id]["texture"]

## What is held and drawn now, against the fixed limits.
func stats() -> Dictionary:
	var map_bytes := 0
	for id in _maps:
		var texture: Texture2D = _maps[id]["texture"]
		if texture != null:
			map_bytes += int(texture.get_width() * texture.get_height() * 4 * 4.0 / 3.0)
	return {"catalogue": _ids.size(), "drawn": shown.size(), "slots": _slots.size() + _free_slots.size(), "maps": _maps.size(), "map_bytes": map_bytes,
		"evaluations": states.evaluations, "members_drawn": populations.members_drawn(), "members_held": populations.members_held(), "lines": guides.lines_drawn()}

static func _vector(v: PackedFloat64Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])

## A cap of the sky around an axis: UV is (share of the half angle, share of the turn).
static func _cap() -> ArrayMesh:
	const RINGS := 12
	const SIDES := 48
	var at := PackedVector2Array()
	var vertices := PackedVector3Array()
	var order := PackedInt32Array()
	for ring in RINGS + 1:
		for side in SIDES + 1:
			at.append(Vector2(float(ring) / RINGS, float(side) / SIDES))
			vertices.append(Vector3(ring, side, 0))
			if ring < RINGS and side < SIDES:
				var here := ring * (SIDES + 1) + side
				order.append_array([here, here + SIDES + 1, here + 1, here + 1, here + SIDES + 1, here + SIDES + 2])
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = vertices
	parts[Mesh.ARRAY_TEX_UV] = at
	parts[Mesh.ARRAY_INDEX] = order
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts)
	return mesh

static func _ball(around: int, rings: int) -> SphereMesh:
	var mesh := SphereMesh.new()
	mesh.radius = 1.0
	mesh.height = 2.0
	mesh.radial_segments = around
	mesh.rings = rings
	return mesh
