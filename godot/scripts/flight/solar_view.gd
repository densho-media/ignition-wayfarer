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
		sm.radial_segments = 32
		sm.rings = 16
		mi.mesh = sm
		var mat := StandardMaterial3D.new()
		mat.albedo_color = COLORS[n]
		if n == "SUN":
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.albedo_color = COLORS[n] * 1.0
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.name = "Body_" + n
		add_child(mi)
		meshes[n] = mi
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
		sun_light = DirectionalLight3D.new()
		sun_light.name = "SunLight"
		sun_light.light_energy = 1.6
		sun_light.shadow_enabled = false
		add_child(sun_light)

func _process(_dt: float) -> void:
	refresh()

## Place every body for the current flight sample (or the distance test's sample).
func refresh() -> void:
	if model == null or not model.ok:
		return
	var smp := override_sample if not override_sample.is_empty() else model.sample()
	var bow := model.bow(float(smp["t"])) if override_sample.is_empty() else PackedFloat64Array(override_sample.get("bow", [1, 0, 0]))
	basis_body = hci_to_body(bow)
	for n in meshes:
		var rel: Array = override_sample["rel"][n] if override_sample.has("rel") else model.rel_body(n, smp)
		var d := sqrt(float(rel[0]) * float(rel[0]) + float(rel[1]) * float(rel[1]) + float(rel[2]) * float(rel[2]))
		var dir_hci := Vector3(float(rel[0]) / d, float(rel[1]) / d, float(rel[2]) / d)     # unit: float32 is plenty for a direction
		var b := basis_body * dir_hci                                                           # body axes (bow, port, dorsal)
		var g := Vector3(b.x, b.z, -b.y)                                                        # Godot axes of the imported ship
		var radius := float(model.sc["radii_m"][n])
		var ang := atan2(radius, d)
		var drawn := maxf(ang, min_px_rad)
		var mi: MeshInstance3D = meshes[n]
		mi.position = g * range_m
		mi.scale = Vector3.ONE * (range_m * tan(drawn))
		shown[n] = {"dir": g, "dist_m": d, "ang_rad": ang}
		if labels.has(n):
			var l: Label3D = labels[n]
			l.position = g * range_m + Vector3(0, range_m * tan(drawn) * 1.3 + range_m * 0.012, 0)
			l.text = "%s  %s" % [NAMES[n], dist_text(d)]
		if n == "SUN" and sun_light != null:
			sun_light.look_at_from_position(Vector3.ZERO, -g, Vector3.UP if absf(g.y) < 0.99 else Vector3.RIGHT)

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
