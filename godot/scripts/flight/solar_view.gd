class_name WfSolarView
extends Node3D
## WF-9 (#93): the Sun, the Earth (Earth-Moon barycentre), Mars and Jupiter around the ship, from the session's flight state, with the
## ship as the floating origin. Every relative position is formed in float64 (WfFlightModel.rel_body) and only then becomes a Vector3,
## so nothing local jitters at any distance. Bodies are drawn as impostors at a fixed range `range_m` with the angular size they really
## have (a sphere of radius R at distance d is drawn at range_m with radius R * range_m / d), never smaller than `min_px_rad`, so a
## planet is a disc when near and a point of light when far. Presentation only: no spacecraft fact is computed here.
##
## Axes: the flight is heliocentric ecliptic J2000; the ship body is +X bow, +Z dorsal (data/wayfarer_3d.toml [coordinates]); the
## glTF import maps the body (x, y, z) to Godot (x, z, -y). The bow follows the flight's attitude (WfFlightModel.bow); dorsal is the
## ecliptic pole made perpendicular to the bow (PROTOTYPE roll: the attitude law sets only the bow).

const COLORS := {"SUN": Color(1.0, 0.93, 0.78), "EARTH": Color(0.32, 0.5, 0.85), "MARS": Color(0.78, 0.42, 0.26), "JUPITER": Color(0.82, 0.72, 0.58)}
const NAMES := {"SUN": "Sun", "EARTH": "Earth", "MARS": "Mars", "JUPITER": "Jupiter"}

const MAPS := {"EARTH": "res://textures/planets/earth.jpg", "MARS": "res://textures/planets/mars.jpg"}     # tools/planet_textures.py
const AIR := {"EARTH": [Color(0.36, 0.60, 1.0), 0.85, 1.022], "MARS": [Color(0.95, 0.62, 0.42), 0.38, 1.014]}   # colour, strength, shell radius
const SHINE := {"EARTH": 0.5}
const TILT_DEG := {"EARTH": 23.4, "MARS": 25.2, "JUPITER": 3.1}
const DAY_H := {"EARTH": 23.93, "MARS": 24.62, "JUPITER": 9.93}
const SMOOTH_EDGE_SEGMENTS := 128
const POINT_SEGMENTS := 24
const POINT_BELOW_RAD := 0.003         # smaller than this a body is drawn as a point of its own colour

var range_m := 3000.0                   # where the impostors are drawn (inside the camera's far plane)
var min_px_rad := 0.0015                # the smallest drawn angular radius (rad): a point of light still visible on a phone
var with_light := true                  # the scene's sun light follows the real Sun direction (off where a scene lights itself)
var with_labels := true
var model: WfFlightModel = null
var override_sample := {}               # the distance test: a sample from elsewhere (its own ship position and time)
var meshes := {}
var labels := {}
var sun_light: DirectionalLight3D = null
var basis_body := Basis.IDENTITY        # HCI -> ship body (rows: bow, port, dorsal), float32 only for directions
var shown := {}                         # name -> {dir: Vector3 (Godot, ship frame), dist_m, ang_rad} for the HUD and the checks

func _ready() -> void:
	for n in ["SUN", "EARTH", "MARS", "JUPITER"]:
		var mi := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 1.0
		sm.height = 2.0
		var segments: int = SMOOTH_EDGE_SEGMENTS if MAPS.has(n) else POINT_SEGMENTS
		sm.radial_segments = segments
		sm.rings = segments / 2
		mi.mesh = sm
		mi.material_override = _sun_surface() if n == "SUN" else _planet_surface(n)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.name = "Body_" + n
		add_child(mi)
		meshes[n] = mi
		if AIR.has(n):
			mi.add_child(_air_shell(n))
		if with_labels:
			var l := Label3D.new()
			l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			l.fixed_size = true
			l.pixel_size = 0.0011
			l.no_depth_test = false              # a far body's label never shows through a near disc
			l.modulate = Color(0.85, 0.92, 1.0, 0.9)
			l.outline_size = 6
			l.font_size = 22
			add_child(l)
			labels[n] = l
	if with_light:
		sun_light = WfHeroLook.key_light(WfHeroLook.record())
		sun_light.shadow_enabled = false
		add_child(sun_light)

func _sun_surface() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = COLORS["SUN"]
	return mat

func _planet_surface(n: String) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/planet.gdshader")
	mat.set_shader_parameter("tint", COLORS[n])
	mat.set_shader_parameter("shine", SHINE.get(n, 0.0))
	if MAPS.has(n):
		mat.set_shader_parameter("map", load(MAPS[n]))
		mat.set_shader_parameter("has_map", 1.0)
	return mat

func _air_shell(n: String) -> MeshInstance3D:
	var shell := MeshInstance3D.new()
	var radius: float = AIR[n][2]
	var sphere := SphereMesh.new()
	sphere.radius = radius
	sphere.height = 2.0 * radius
	sphere.radial_segments = SMOOTH_EDGE_SEGMENTS
	sphere.rings = SMOOTH_EDGE_SEGMENTS / 2
	shell.mesh = sphere
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/planet_air.gdshader")
	mat.set_shader_parameter("air", AIR[n][0])
	mat.set_shader_parameter("strength", AIR[n][1])
	mat.set_shader_parameter("edge_facing", sqrt(1.0 - 1.0 / (radius * radius)))
	shell.material_override = mat
	shell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shell.name = "Air"
	return shell

## The planet's own axes in the ship's Godot frame: its north pole tilted from the ecliptic pole, turned by the time of its day (PROTOTYPE:
## the tilt's direction and the longitude at the epoch are chosen, not ephemeris values).
func _planet_axes(n: String, t: float) -> Basis:
	var to_godot := Basis(_hci_to_godot(Vector3.RIGHT), _hci_to_godot(Vector3.BACK), _hci_to_godot(Vector3.DOWN))
	return to_godot * Basis(Vector3.RIGHT, deg_to_rad(float(TILT_DEG.get(n, 0.0)))) * Basis(Vector3.UP, fposmod(t / (float(DAY_H.get(n, 24.0)) * 3600.0), 1.0) * TAU)

func _hci_to_godot(v: Vector3) -> Vector3:
	var b := basis_body * v
	return Vector3(b.x, b.z, -b.y)

func _process(_dt: float) -> void:
	refresh()

## Place every body for the current flight sample (or the distance test's sample).
func refresh() -> void:
	if model == null or not model.ok:
		return
	var smp := override_sample if not override_sample.is_empty() else model.sample()
	var bow := model.bow(float(smp["t"])) if override_sample.is_empty() else PackedFloat64Array(override_sample.get("bow", [1, 0, 0]))
	basis_body = hci_to_body(bow)
	var sun_rel := _relative("SUN", smp)
	for n in meshes:
		var rel := _relative(n, smp)
		var d := sqrt(float(rel[0]) * float(rel[0]) + float(rel[1]) * float(rel[1]) + float(rel[2]) * float(rel[2]))
		var dir_hci := Vector3(float(rel[0]) / d, float(rel[1]) / d, float(rel[2]) / d)     # unit: float32 is plenty for a direction
		var b := basis_body * dir_hci                                                           # body axes (bow, port, dorsal)
		var g := Vector3(b.x, b.z, -b.y)                                                        # Godot axes of the imported ship
		var radius := float(model.sc["radii_m"][n])
		var ang := atan2(radius, d)
		var drawn := maxf(ang, min_px_rad)
		var mi: MeshInstance3D = meshes[n]
		mi.position = g * range_m
		mi.basis = _planet_axes(n, float(smp["t"])).scaled(Vector3.ONE * (range_m * tan(drawn)))
		if n != "SUN":
			_light_planet(n, _hci_to_godot(_direction(rel, sun_rel)), drawn)
		shown[n] = {"dir": g, "dist_m": d, "ang_rad": ang}
		if labels.has(n):
			var l: Label3D = labels[n]
			l.position = g * range_m + Vector3(0, range_m * tan(drawn) * 1.3 + range_m * 0.012, 0)
			l.text = "%s  %s" % [NAMES[n], dist_text(d)]
		if n == "SUN" and sun_light != null:
			WfHeroLook.aim_sun(get_world_3d().environment, sun_light, g)

func _relative(n: String, smp: Dictionary) -> Array:
	return override_sample["rel"][n] if override_sample.has("rel") else model.rel_body(n, smp)

static func _direction(from: Array, to: Array) -> Vector3:
	var x := float(to[0]) - float(from[0])
	var y := float(to[1]) - float(from[1])
	var z := float(to[2]) - float(from[2])
	var d := sqrt(x * x + y * y + z * z)
	return Vector3(x / d, y / d, z / d) if d > 0.0 else Vector3.RIGHT

func _light_planet(n: String, to_sun: Vector3, drawn_rad: float) -> void:
	var is_point := drawn_rad < POINT_BELOW_RAD
	var surface := (meshes[n] as MeshInstance3D).material_override as ShaderMaterial
	surface.set_shader_parameter("to_sun", to_sun)
	surface.set_shader_parameter("point", 1.0 if is_point else 0.0)
	if AIR.has(n):
		var shell := (meshes[n] as MeshInstance3D).get_node("Air") as MeshInstance3D
		shell.visible = not is_point
		(shell.material_override as ShaderMaterial).set_shader_parameter("to_sun", to_sun)

## Rows bow, port (dorsal x bow), dorsal: the ecliptic pole made perpendicular to the bow.
static func hci_to_body(bow: PackedFloat64Array) -> Basis:
	var x := Vector3(bow[0], bow[1], bow[2]).normalized()
	var pole := Vector3(0, 0, 1)
	if absf(x.dot(pole)) > 0.98:
		pole = Vector3(0, 1, 0)
	var z := (pole - x * x.dot(pole)).normalized()
	var y := z.cross(x)
	return Basis(Vector3(x.x, y.x, z.x), Vector3(x.y, y.y, z.y), Vector3(x.z, y.z, z.z))   # columns -> rows give HCI -> body

static func dist_text(d: float) -> String:
	if d >= 0.1 * 9460730472580800.0:
		return "%.2f ly" % (d / 9460730472580800.0)
	if d >= 0.05 * 149597870700.0:
		return "%.2f AU" % (d / 149597870700.0)
	if d >= 1e9:
		return "%.2f million km" % (d / 1e9)
	if d >= 1e6:
		return "%s km" % WfFlightModel._num(roundf(d / 1e3))
	return "%.0f km" % (d / 1e3)
