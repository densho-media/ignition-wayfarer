class_name WfCelestialStates
extends RefCounted
## Where every catalogue body is, how it is turned, and how the Sun lights it, on one date (#197). Float64 throughout: numbers stay in
## float arrays, and a caller subtracts its own place before making a Vector3. A body is worked out once per date and then remembered.

const OBLIQUITY_RAD := 84381.448 / 3600.0 * PI / 180.0
const SUN_MAGNITUDE_AT_1_AU := -26.74

var catalogue: WfSolarCatalogue
var evaluations := 0
var _parts := {}        # id -> {"jd", "from_centre"}
var _places := {}       # id -> {"jd", "place"}
var _turns := {}        # id -> {"jd", "axes"}

func setup(from: WfSolarCatalogue) -> WfCelestialStates:
	catalogue = from
	return self

func covers(id: String, jd: float) -> bool:
	var next = id
	while next != null:
		var valid: Array = catalogue.bodies[next]["valid_jd_tdb"]
		if not (jd >= valid[0] and jd <= valid[1]):
			return false
		next = catalogue.bodies[next]["centre"]
	return true

## Heliocentric ecliptic J2000 metres; the date must be covered.
func place(id: String, jd: float) -> PackedFloat64Array:
	var known: Dictionary = _places.get(id, {})
	if known.get("jd", NAN) == jd:
		return known["place"]
	var total := _from_centre(id, jd).duplicate()
	var centre = catalogue.bodies[id]["centre"]
	if centre != null:
		var there := place(centre, jd)
		for i in 3:
			total[i] += there[i]
	_places[id] = {"jd": jd, "place": total}
	return total

func remembered_place(id: String) -> PackedFloat64Array:
	return _places[id]["place"] if _places.has(id) else PackedFloat64Array()

func _from_centre(id: String, jd: float) -> PackedFloat64Array:
	var known: Dictionary = _parts.get(id, {})
	if known.get("jd", NAN) == jd:
		return known["from_centre"]
	evaluations += 1
	var part := catalogue.about_centre(id, jd)
	_parts[id] = {"jd": jd, "from_centre": part}
	return part

## The body's axes in the ecliptic frame as nine floats: prime meridian, a quarter turn east of it, north pole.
func axes(id: String, jd: float) -> PackedFloat64Array:
	var known: Dictionary = _turns.get(id, {})
	if known.get("jd", NAN) == jd:
		return known["axes"]
	var spin = catalogue.bodies[id].get("spin")
	var turned := _spin_axes(spin, jd) if spin != null else _facing_axes(id, jd)
	_turns[id] = {"jd": jd, "axes": turned}
	return turned

static func _spin_axes(spin: Dictionary, jd: float) -> PackedFloat64Array:
	var days := jd - WfSolarCatalogue.JD_J2000
	var t := days / WfSolarCatalogue.DAYS_PER_CENTURY
	var ra := deg_to_rad(float(spin["pole_ra_deg"][0]) + float(spin["pole_ra_deg"][1]) * t)
	var dec := deg_to_rad(float(spin["pole_dec_deg"][0]) + float(spin["pole_dec_deg"][1]) * t)
	var meridian := deg_to_rad(fmod(float(spin["meridian_deg"][0]) + float(spin["meridian_deg"][1]) * days, 360.0))
	var pole := _to_ecliptic(cos(dec) * cos(ra), cos(dec) * sin(ra), sin(dec))
	var node := _to_ecliptic(-sin(ra), cos(ra), 0.0)
	return _around_pole(pole, node, meridian)

## A body with no published spin here: a moon keeps one face to its centre, anything else gets a fixed, made-up attitude.
func _facing_axes(id: String, jd: float) -> PackedFloat64Array:
	if catalogue.bodies[id]["kind"] == "moon":
		var part := _from_centre(id, jd)
		var inward := _unit(PackedFloat64Array([-part[0], -part[1], -part[2]]))
		var east := _unit(PackedFloat64Array([-inward[1], inward[0], 0.0]))
		var up := _cross(inward, east)
		return PackedFloat64Array([inward[0], inward[1], inward[2], east[0], east[1], east[2], up[0], up[1], up[2]])
	var turn := float(absi(hash(id)) % 1000) / 1000.0 * TAU
	var lean := 0.5 * sin(3.0 * turn)
	var pole := PackedFloat64Array([sin(lean) * cos(turn), sin(lean) * sin(turn), cos(lean)])
	return _around_pole(pole, _unit(PackedFloat64Array([-sin(turn), cos(turn), 0.0])), 2.0 * turn)

static func _around_pole(pole: PackedFloat64Array, node: PackedFloat64Array, turn: float) -> PackedFloat64Array:
	var beside := _cross(pole, node)
	var out := PackedFloat64Array()
	for i in 3:
		out.append(cos(turn) * node[i] + sin(turn) * beside[i])
	for i in 3:
		out.append(-sin(turn) * node[i] + cos(turn) * beside[i])
	out.append_array(pole)
	return out

static func _to_ecliptic(x: float, y: float, z: float) -> PackedFloat64Array:
	return PackedFloat64Array([x, cos(OBLIQUITY_RAD) * y + sin(OBLIQUITY_RAD) * z, cos(OBLIQUITY_RAD) * z - sin(OBLIQUITY_RAD) * y])

static func _cross(a: PackedFloat64Array, b: PackedFloat64Array) -> PackedFloat64Array:
	return PackedFloat64Array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])

static func length(v: PackedFloat64Array) -> float:
	return sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])

static func _unit(v: PackedFloat64Array) -> PackedFloat64Array:
	var size := length(v)
	return PackedFloat64Array([v[0] / size, v[1] / size, v[2] / size])

static func between(from: PackedFloat64Array, to: PackedFloat64Array) -> PackedFloat64Array:
	return PackedFloat64Array([to[0] - from[0], to[1] - from[1], to[2] - from[2]])

## Sunlight at a distance from the Sun, 1 at 1 AU.
static func irradiance(sun_distance_m: float) -> float:
	return pow(WfSolarCatalogue.AU_M / sun_distance_m, 2.0)

## The share of the Sun's disc a moon sees past the body it circles: 1 in full light, 0 in full shadow.
func sun_share(id: String, jd: float) -> float:
	var body: Dictionary = catalogue.bodies[id]
	if body["kind"] != "moon":
		return 1.0
	var here := place(id, jd)
	var to_centre := between(here, place(body["centre"], jd))
	var sun_distance := length(here)
	var centre_distance := length(to_centre)
	var towards := -(to_centre[0] * here[0] + to_centre[1] * here[1] + to_centre[2] * here[2]) / (sun_distance * centre_distance)
	if towards <= 0.0:
		return 1.0
	var apart := acos(minf(towards, 1.0))
	var blocker := asin(minf(float(catalogue.bodies[body["centre"]]["radius_m"]) / centre_distance, 1.0))
	var sun := asin(float(catalogue.bodies["SUN"]["radius_m"]) / sun_distance)
	return smoothstep(blocker - sun, blocker + sun, apart)

## Visual magnitude of a sunlit sphere (Lambert phase): 6.5 is the faintest star a dark-adapted eye sees.
static func magnitude(radius_m: float, albedo: float, sun_distance_m: float, eye_distance_m: float, phase_rad: float) -> float:
	var phase := (sin(phase_rad) + (PI - phase_rad) * cos(phase_rad)) / PI
	var share := albedo * maxf(phase, 1e-6) * pow(radius_m / eye_distance_m, 2.0) * irradiance(sun_distance_m)
	return SUN_MAGNITUDE_AT_1_AU - 2.5 * log(maxf(share, 1e-60)) / log(10.0)
