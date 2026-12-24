class_name WfSolarCatalogue
extends RefCounted
## Runtime reader of the sourced Solar System catalogue (#192): the same evaluation as tools/solar_catalogue.py, in float64.
## Positions are heliocentric ecliptic J2000 metres in PackedFloat64Array, the frame WfFlightModel flies in; form a difference before
## turning one into a Vector3. A date outside a body's validity returns {"ok": false, "error": ...}, never an extrapolated position.

const PATH := "res://solar/solar_catalogue_v1.json"
const AU_M := 149597870700.0
const JD_J2000 := 2451545.0
const DAYS_PER_CENTURY := 36525.0
const KEPLER_TOLERANCE_RAD := 1e-14
const KEPLER_MAX_STEPS := 60
const LEHMER_MULTIPLIER := 48271
const LEHMER_MODULUS := 2147483647
const DAYS_BEFORE_MONTH := [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
const DAYS_IN_MONTH := [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

var data := {}
var ok := false
var bodies := {}
var populations := {}

static func from_file(path := PATH) -> WfSolarCatalogue:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	return WfSolarCatalogue.new().setup(parsed if parsed is Dictionary else {})

func setup(source: Dictionary) -> WfSolarCatalogue:
	data = source
	ok = data.get("schema") == "WF_SOLAR_CATALOGUE" and int(data.get("version", 0)) == 1
	if ok:
		for body in data["bodies"]:
			bodies[body["id"]] = body
		for population in data["populations"]:
			populations[population["id"]] = population
	return self

## {"ok", "jd"} of a Gregorian calendar date, or {"ok": false, "error"} when there is no such date.
static func jd_tdb(year: int, month: int, day: int, hour := 0.0) -> Dictionary:
	var leap := year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
	var month_known := month >= 1 and month <= 12
	var days: int = 0 if not month_known else DAYS_IN_MONTH[month - 1] + (1 if leap and month == 2 else 0)
	if year < 1 or day < 1 or day > days or hour < 0.0 or hour >= 24.0:
		return {"ok": false, "error": "%d-%d-%d is not a calendar date" % [year, month, day]}
	var before := year - 1
	var ordinal: int = before * 365 + floori(before / 4.0) - floori(before / 100.0) + floori(before / 400.0) + DAYS_BEFORE_MONTH[month - 1] \
		+ (1 if leap and month > 2 else 0) + day
	return {"ok": true, "jd": ordinal + 1721424.5 + hour / 24.0}

## {"ok", "position_m", "max_error_m", "evidence"} of a body about the Sun.
func heliocentric(id: String, jd: float) -> Dictionary:
	var total := PackedFloat64Array([0.0, 0.0, 0.0])
	var error_m := 0.0
	var next = id
	while next != null:
		var problem := _why_not(next, jd)
		if problem != "":
			return {"ok": false, "error": problem}
		var part := about_centre(next, jd)
		for i in 3:
			total[i] += part[i]
		error_m += float(bodies[next]["max_error_m"])
		next = bodies[next]["centre"]
	return {"ok": true, "position_m": total, "max_error_m": error_m, "evidence": bodies[id]["evidence"]}

func _why_not(id: String, jd: float) -> String:
	if not bodies.has(id):
		return "%s is not in the catalogue" % id
	var valid: Array = bodies[id]["valid_jd_tdb"]
	return "" if jd >= valid[0] and jd <= valid[1] else "%s: the catalogue covers %s to %s" % [id, bodies[id]["valid"][0], bodies[id]["valid"][1]]

## Position about the body's own centre; the date must already be valid (heliocentric checks it).
func about_centre(id: String, jd: float) -> PackedFloat64Array:
	var body: Dictionary = bodies[id]
	if body.has("reflex"):
		var swing := about_centre(body["reflex"]["of"], jd)
		var share: float = body["reflex"]["mass_share"]
		return PackedFloat64Array([-share * swing[0], -share * swing[1], -share * swing[2]])
	if not body.has("orbit"):
		return PackedFloat64Array([0.0, 0.0, 0.0])
	var t := (jd - JD_J2000) / DAYS_PER_CENTURY
	return _ellipse(body["orbit"], t) if body["orbit"]["form"] == "ELLIPSE" else _series(body["orbit"], t)

## One drawn member of a statistical population. `inferred` is always true: never show it as a measured object.
func population_sample(id: String, index: int, jd: float) -> Dictionary:
	var member := population_member(id, index)
	if member.has("position_m"):
		return {"ok": true, "inferred": true, "position_m": member["position_m"]}
	var valid: Array = populations[id]["valid_jd_tdb"]
	if not (jd >= valid[0] and jd <= valid[1]):
		return {"ok": false, "error": "%s: the catalogue covers %s to %s" % [id, populations[id]["valid"][0], populations[id]["valid"][1]]}
	return {"ok": true, "inferred": true, "position_m": _ellipse(member["orbit"], (jd - JD_J2000) / DAYS_PER_CENTURY)}

## What a member is before any date: {"orbit"} in the catalogue's ELLIPSE form, or {"position_m"} for a population drawn at rest.
func population_member(id: String, index: int) -> Dictionary:
	var population: Dictionary = populations[id]
	var state := (int(population["seed"]) + 7919 * (index + 1)) % (LEHMER_MODULUS - 1) + 1
	var draw := []
	for i in 9:
		state = state * LEHMER_MULTIPLIER % LEHMER_MODULUS
		if i >= 3:
			draw.append(state / float(LEHMER_MODULUS))
	if population["form"] == "SHELL":
		var n := 3.0 - float(population["density_exponent"])
		var low := pow(population["distance_au"][0], n)
		var high := pow(population["distance_au"][1], n)
		var distance := AU_M * pow(low + draw[0] * (high - low), 1.0 / n)
		var z: float = 2.0 * draw[1] - 1.0
		var ring := sqrt(1.0 - z * z)
		return {"position_m": PackedFloat64Array([distance * ring * cos(TAU * draw[2]), distance * ring * sin(TAU * draw[2]), distance * z])}
	var a_m := AU_M * _quantile(population["a_au"], draw[0])
	var still := [0.0, 0.0]
	var turns_per_century := rad_to_deg(sqrt(float(population["gm_sun_m3_s2"]) / pow(a_m, 3.0))) * 86400.0 * DAYS_PER_CENTURY
	return {"orbit": {"a_m": [a_m], "mean_longitude_deg": [360.0 * draw[5], turns_per_century],
		"eccentricity": {"x": still, "y": still, "turning": _quantile(population["eccentricity"], draw[1]), "turn_deg": [360.0 * draw[4], 0.0]},
		"tilt": {"x": still, "y": still, "turning": tan(deg_to_rad(_quantile(population["inclination_deg"], draw[2])) / 2.0),
			"turn_deg": [360.0 * draw[3], 0.0]}}}

## The shape of an ellipse at a date, for drawing it whole or moving many members at once: {"a_m", "e", "along", "across" (unit vectors to
## perihelion and a quarter turn on), "mean_anomaly_rad", "rate_rad_day"}.
static func ellipse_shape(orbit: Dictionary, jd: float) -> Dictionary:
	var t := (jd - JD_J2000) / DAYS_PER_CENTURY
	var kh := _secular_vector(orbit["eccentricity"], t)
	var qp := _secular_vector(orbit["tilt"], t)
	var perihelion := atan2(kh[1], kh[0])
	return {"a_m": _polynomial(orbit["a_m"], t), "e": sqrt(float(kh[0]) * float(kh[0]) + float(kh[1]) * float(kh[1])),
		"along": _tilted(cos(perihelion), sin(perihelion), qp), "across": _tilted(-sin(perihelion), cos(perihelion), qp),
		"mean_anomaly_rad": wrapf(deg_to_rad(fmod(_polynomial(orbit["mean_longitude_deg"], t), 360.0)) - perihelion, -PI, PI),
		"rate_rad_day": deg_to_rad(float(orbit["mean_longitude_deg"][1])) / DAYS_PER_CENTURY}

static func _tilted(x: float, y: float, qp: Array) -> PackedFloat64Array:
	var q: float = qp[0]
	var p: float = qp[1]
	var s := 1.0 + p * p + q * q
	return PackedFloat64Array([((1.0 - p * p + q * q) * x + 2.0 * p * q * y) / s, (2.0 * p * q * x + (1.0 + p * p - q * q) * y) / s, (2.0 * q * y - 2.0 * p * x) / s])

static func _quantile(table: Array, u: float) -> float:
	var place := u * (table.size() - 1)
	var lower := mini(int(place), table.size() - 2)
	return table[lower] + (place - lower) * (table[lower + 1] - table[lower])

static func _polynomial(coefficients: Array, t: float) -> float:
	var value := 0.0
	for i in range(coefficients.size() - 1, -1, -1):
		value = value * t + float(coefficients[i])
	return value

static func _secular_vector(record: Dictionary, t: float) -> Array:
	var turn := deg_to_rad(float(record["turn_deg"][0]) + float(record["turn_deg"][1]) * t)
	var turning: float = record["turning"]
	return [_polynomial(record["x"], t) + turning * cos(turn), _polynomial(record["y"], t) + turning * sin(turn)]

static func _eccentric_anomaly(mean_anomaly: float, e: float) -> float:
	var m := wrapf(mean_anomaly, -PI, PI)
	var low := m - e
	var high := m + e
	var guess := m + 0.85 * e * signf(sin(m))
	for _k in KEPLER_MAX_STEPS:
		var excess := guess - e * sin(guess) - m
		if excess > 0.0:
			high = guess
		else:
			low = guess
		var following := guess - excess / (1.0 - e * cos(guess))
		if following < low or following > high:
			following = 0.5 * (low + high)
		if absf(following - guess) < KEPLER_TOLERANCE_RAD:
			return following
		guess = following
	return guess

static func _ellipse(orbit: Dictionary, t: float) -> PackedFloat64Array:
	var a_m := _polynomial(orbit["a_m"], t)
	var kh := _secular_vector(orbit["eccentricity"], t)
	var qp := _secular_vector(orbit["tilt"], t)
	var e := sqrt(float(kh[0]) * float(kh[0]) + float(kh[1]) * float(kh[1]))
	var perihelion := atan2(kh[1], kh[0])
	var anomaly := _eccentric_anomaly(deg_to_rad(fmod(_polynomial(orbit["mean_longitude_deg"], t), 360.0)) - perihelion, e)
	var along := a_m * (cos(anomaly) - e)
	var across := a_m * sqrt(1.0 - e * e) * sin(anomaly)
	var x := along * cos(perihelion) - across * sin(perihelion)
	var y := along * sin(perihelion) + across * cos(perihelion)
	var r := _tilted(x, y, qp)
	if not orbit.has("plane_axes"):
		return r
	var axes: Array = orbit["plane_axes"]
	var out := PackedFloat64Array([0.0, 0.0, 0.0])
	for i in 3:
		out[i] = float(axes[0][i]) * r[0] + float(axes[1][i]) * r[1] + float(axes[2][i]) * r[2]
	return out

static func _series(orbit: Dictionary, t: float) -> PackedFloat64Array:
	var longitude := deg_to_rad(_channel(orbit["longitude_deg"], t))
	var latitude := deg_to_rad(_channel(orbit["latitude_deg"], t))
	var distance := _channel(orbit["distance_m"], t)
	return PackedFloat64Array([distance * cos(latitude) * cos(longitude), distance * cos(latitude) * sin(longitude), distance * sin(latitude)])

static func _channel(channel: Dictionary, t: float) -> float:
	var total := _polynomial(channel["polynomial"], t)
	for term in channel["cosines"]:
		total += float(term[0]) * cos(deg_to_rad(fmod(float(term[1]) + float(term[2]) * t, 360.0)))
	return total
