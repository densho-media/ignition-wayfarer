class_name WfVoyage
extends WfFlightModel
## The voyage from the Luna Yard to any destination of data/simulations/wf_voyage_v1.json and back (#202): the same integrator, clock, warp
## and command rules as WfFlightModel, flown through the catalogue's Solar System (WfOrbitTracks) instead of the training flight's plan.
##
## The guidance is closed loop: it knows only where the ship is and where it wants to go, so it flies on from anything the visitor does. A leg
## is tugs out of the berth, a drift clear of the Yard, a turn, a burn, a coast when the cruise speed is reached, a flip, a braking burn that ends in the
## arrival orbit. Decisions fall only at the knots of the physics grid, so the same commands give the same flight at any warp.
## The Yard is a chosen place on a circle round the Moon, holding its attitude to the stars; the tugs' pull is the only force that is not
## gravity or the drive.

const VOYAGE_PATHS := ["res://generated/wf_voyage_v1.json", "res://../data/simulations/wf_voyage_v1.json"]
const VOYAGE_WARPS := [1.0, 10.0, 100.0, 1000.0, 10000.0, 100000.0, 1000000.0]
const STRIDES_S := [3600.0, 600.0]
const MOORED_STRIDE_S := 86400.0
const STRIDE_MAX_SHARE_OF_DISTANCE := 0.1
const STRIDE_MAX_SHARE_OF_LEG := 1.0 / 200.0
const TICK_BUDGET_US := 8000              # what one tick may spend on steps before the picture waits; the clock lags instead
const SAFE_ORBIT_LOW := 0.7
const SAFE_ORBIT_HIGH := 1.4
const LAST_STEPS_FROM_S := 1200.0
const LAST_STEPS_S := 15.0
const FAINTEST_PULL_M_S2 := 1e-10
const EARTH_MOON_AS_ONE_BEYOND_M := 4.5e10
const EARTH_MOON := "EARTH_MOON_BARYCENTRE"
const SPEED_BEYOND_SUN_FRAME_M_S := 5e4
const BURNING_CLEARANCE_RADII := 3.0
const NEAR_BODY_M := 5e9
const LEG_ROUNDS := 12
const FASTEST_BODY_M_S := 1e5
const SPEED_GROWTH := 1.2
const PEAK_SPEED_BRAKE_SHARE_MARGIN := 0.05
const COURSE_STEP_DEG := 5.0
const OPENING_SEARCH_DAYS := 800
const OPENING_STEP_DAYS := 2.0
const DAY_S := 86400.0
const SWEEP_SHOWN_DEG_S := 18.0           # nothing large turns faster than this on the screen: one orbit takes at least 20 s there
const SWEEP_MATTERS_FROM_RAD := 0.03
const IGNITION_WARP := 60.0
const IGNITION_SHOWN_S := 5.0
const FINAL_COUNT_S := 10.0              # the last seconds before the main engine lights run in real time
const APPROACH_SEEN_FROM_RAD := 0.002
const APPROACH_SHARE_PER_S := 1.0 / 3.0
const APPROACH_SLOWEST_WARP := 600.0
const WAIT_SHOWN_S := 8.0
const WAIT_SLOWEST_WARP := 1000.0
const WATCHING_WARP_I := 4
const STANDING := ["MOORED", "PORT"]
const SCENES := ["TURN", "BURN", "FLIP", "BRAKE"]
const LEAVING := ["TOW", "CLEAR", "TURN"]
const MOST_SKIPPED_STEPS := 4000
const UNDER_WAY := ["CLEAR", "TURN", "BURN", "COAST", "FLIP", "BRAKE"]
const STATE_FIELDS := ["t", "prev_t", "met", "throttle", "last_thrust", "cruise_m_s", "leg_s", "t_arrive", "turn_t0", "turn_t1", "clear_since", "tug_x", "tug_y", "tug_z"]
const VECTOR_FIELDS := ["s", "prev_s", "last_dir", "dir_before", "turn_from", "turn_to", "arrive_at", "arrive_along", "arrival_s"]
const TEXT_FIELDS := ["phase", "target", "port", "planned"]

var tracks: WfOrbitTracks
var guidance := {}
var yard := {}
var destinations := {}
var end_t := 0.0
var phase := "MOORED"
var target := ""
var port := "LUNA_YARD"
var planned := ""                        # the course decided at the chart table (WfChartTable), waiting for somebody at the helm
var paused := false
var cruise_m_s := 0.0                    # the speed this leg may reach and still keep the propellant to come home
var leg_s := 0.0                         # how long the leg still took at the last knot, where the next reckoning starts
var t_arrive := INF
var turn_t0 := 0.0
var turn_t1 := 0.0
var turn_from := PackedFloat64Array([1.0, 0.0, 0.0])
var turn_to := PackedFloat64Array([1.0, 0.0, 0.0])
var _turn_until_now := {}               # a turn that a new command cut short, shown until the command acts
var dir_before := PackedFloat64Array([1.0, 0.0, 0.0])
var arrive_at := PackedFloat64Array()    # arrival point from the body's centre, unit vector
var arrive_along := PackedFloat64Array() # direction of the arrival orbit's motion, unit vector
var clear_since := 0.0
var tug_x := 0.0
var tug_y := 0.0
var tug_z := 0.0
var tick_budget_us := TICK_BUDGET_US     # less where the rings share the tick (WfRingVoyage)
var last_port := {}                      # save() of the last time in port, for coming back after a mishap
var why_waiting := ""
var hit := ""
var warp_ended := false
var hurries_on := false                  # the visitor asked for the next part of the flight: the clock runs as fast as it can until that begins
var scene_hurried := false               # the visitor asked for more speed while the clock ran slower to show a turn, a burn or an arrival
var wait_until_t := 0.0                  # the clock runs fast to this moment, when the way to a destination opens
var _wait_warp := 1.0
var _scene_entered := false
var _neighbour := ""                     # the body that looks largest from the ship
var _radii_m := {}
var _sweep_limit := INF
var _sweep_known_for := []
var _source_ids: Array[String] = []      # the bodies that pull beside the Sun; the arrays below follow this order
var _source_gm := PackedFloat64Array()
var _pull_reach_m := PackedFloat64Array()
var _source_tracks: Array[PackedInt32Array] = []
var _placed_t := PackedFloat64Array()    # the moment each source's place below belongs to
var _place_x := PackedFloat64Array()
var _place_y := PackedFloat64Array()
var _place_z := PackedFloat64Array()
var _far_until := PackedFloat64Array()   # until then a source can neither pull, be hit, block the way nor shorten a stride
var _far_at_speed := 0.0                 # the ship speed up to which _far_until holds
var _watched := PackedInt32Array()
var _pulling := PackedInt32Array()
var _track_ids: Array[String] = []
var _track_span_s := PackedFloat64Array()
var _track_piece_index := PackedFloat64Array()
var _track_piece: Array[PackedFloat64Array] = []
var _pair := -1
var _earth := -1
var _moon := -1
var _largest_radius_m := 0.0
var _flown_to_t := NAN                   # where the last step ended; anything else means the ship was moved by other hands
var _flown_to_x := NAN
var _surveyed_t := NAN
var _surveyed_s := PackedFloat64Array()
var _sin_arrival := 0.0
var _cos_arrival := 0.0
var _goal := PackedFloat64Array()
var _goal_t := NAN
var _goal_target := ""
var _goal_at := PackedFloat64Array()
var _nearest_m := INF
var _yard_x := PackedFloat64Array()
var _yard_y := PackedFloat64Array()
var _yard_rate := 0.0
var _command_dir := PackedFloat64Array([1.0, 0.0, 0.0])
var _command_thrust := 0.0
var _event_t := INF
var _gain_m_s := 0.0
var _leg_left_s := INF

static func load_voyage() -> Dictionary:
	for p: String in VOYAGE_PATHS:
		var path: String = ProjectSettings.globalize_path("res://").path_join(p.trim_prefix("res://")) if p.contains("..") else p
		if FileAccess.file_exists(path):
			var d = JSON.parse_string(FileAccess.get_file_as_string(path))
			if d is Dictionary:
				return d
	return {}

func setup(scenario: Dictionary) -> WfFlightModel:
	return setup_with(scenario, WfSolarCatalogue.from_file())

func setup_with(scenario: Dictionary, catalogue: WfSolarCatalogue) -> WfVoyage:
	sc = scenario
	ok = not sc.is_empty() and catalogue.ok
	if not ok:
		return self
	h = 60.0
	guidance = sc["guidance"]
	yard = sc["yard"]
	c_light = float(sc["constants"]["c"])
	gm_sun = float(sc["gm_m3_s2"]["SUN"])
	thrust_n = float(sc["ship"]["thrust_n"])
	mdot = float(sc["ship"]["mdot_kg_s"])
	m_dry = float(sc["ship"]["dry_kg"])
	tracks = WfOrbitTracks.new().setup(catalogue, float(sc["epoch"]["jd_tdb"]))
	end_t = (float(sc["end"]["jd_tdb"]) - float(sc["epoch"]["jd_tdb"])) * DAY_S
	for d in sc["destinations"]:
		destinations[d["id"]] = d
	for id in sc["gm_m3_s2"]:
		if id != "SUN":
			_add_source(id, float(sc["gm_m3_s2"][id]))
	_add_source(EARTH_MOON, float(sc["gm_m3_s2"]["EARTH"]) + float(sc["gm_m3_s2"]["MOON"]))
	_pair = _source_ids.find(EARTH_MOON)
	_earth = _source_ids.find("EARTH")
	_moon = _source_ids.find("MOON")
	_largest_radius_m = maxf(_largest_radius_m, _radius_m("SUN"))
	var off_axis := deg_to_rad(float(guidance["arrival_off_axis_deg"]))
	_sin_arrival = sin(off_axis)
	_cos_arrival = cos(off_axis)
	var at := deg_to_rad(float(yard["phase_deg"]))
	_yard_x = PackedFloat64Array([cos(at), sin(at), 0.0])
	_yard_y = PackedFloat64Array([-sin(at), cos(at), 0.0])
	_yard_rate = sqrt(float(sc["gm_m3_s2"]["MOON"]) / pow(float(yard["orbit_radius_m"]), 3.0))
	reset()
	return self

func _add_source(id: String, gm: float) -> void:
	_source_ids.append(id)
	_source_gm.append(gm)
	_pull_reach_m.append(1.001 * sqrt(gm / FAINTEST_PULL_M_S2))
	_largest_radius_m = maxf(_largest_radius_m, _radius_m(id))
	_source_tracks.append(PackedInt32Array(tracks.chain(id).map(_track_number)))
	for places: PackedFloat64Array in [_place_x, _place_y, _place_z]:
		places.append(0.0)
	_placed_t.append(NAN)
	_far_until.append(-INF)

func _track_number(id: String) -> int:
	var at := _track_ids.find(id)
	if at < 0:
		at = _track_ids.size()
		_track_ids.append(id)
		_track_span_s.append(tracks.piece_s(id))
		_track_piece_index.append(NAN)
		_track_piece.append(PackedFloat64Array())
	return at

func reset() -> void:
	t = 0.0
	prev_t = 0.0
	met = 0.0
	s = yard_state(0.0) + PackedFloat64Array([float(sc["ship"]["m0_kg"]), 0.0, 0.0])
	prev_s = s.duplicate()
	log.clear()
	lag_ticks = 0
	warp_i = 0
	arrival_s = PackedFloat64Array()
	target = ""
	planned = ""
	paused = false
	wait_until_t = 0.0
	_moor()
	last_port = {}

func _moor() -> void:
	mode = "GUIDE"
	phase = "MOORED"
	port = "LUNA_YARD"
	throttle = 1.0
	last_thrust = 0.0
	_push(0.0)
	_hold_bow(_yard_y)

func _hold_bow(direction: PackedFloat64Array) -> void:
	last_dir = direction
	dir_before = direction
	turn_from = direction
	turn_to = direction
	turn_t0 = t
	turn_t1 = t

func _push(accel: float) -> void:
	tug_x = accel * _yard_y[0]
	tug_y = accel * _yard_y[1]
	tug_z = accel * _yard_y[2]

func copy() -> WfFlightModel:
	var other := WfVoyage.new().setup_with(sc, tracks.catalogue)
	other.restore(save())
	return other

# ----------------------------------------------------------------------------------------------------------------------- where things are

func yard_state(tt: float) -> PackedFloat64Array:
	var out := tracks.state("MOON", tt)
	var radius := float(yard["orbit_radius_m"])
	var c := cos(_yard_rate * tt) * radius
	var d := sin(_yard_rate * tt) * radius
	for i in 3:
		out[i] += c * _yard_x[i] + d * _yard_y[i]
		out[3 + i] += _yard_rate * (c * _yard_y[i] - d * _yard_x[i])
	return out

## How far that is, in the time light takes and in the time at the most speed this ship plans for.
func distance_felt(distance_m: float) -> String:
	var light_s := distance_m / float(sc["constants"]["c"])
	var share := float(guidance["cruise_share_of_c"])
	return "Light takes %s; at %.1f %% of light speed it is %s." % [span_text(light_s), share * 100.0, span_text(light_s / share)]

static func span_text(seconds: float) -> String:
	var hours := seconds / 3600.0
	if hours < 1.0:
		return "%d minutes" % maxi(1, roundi(seconds / 60.0))
	if hours < 48.0:
		return "%.1f hours" % hours
	return "%s days" % WfFlightModel._num(roundf(hours / 24.0)) if hours < 24.0 * 730.0 else "%s years" % WfFlightModel._num(roundf(seconds / (365.25 * DAY_S)))

## The world an eye sees where the flight reckons with a barycentre.
static func body_shown(id: String) -> String:
	return {"EARTH_MOON_BARYCENTRE": "EARTH", "PLUTO_BARYCENTRE": "PLUTO"}.get(id, id)

func body_place(id: String, tt: float) -> PackedFloat64Array:
	return PackedFloat64Array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0]) if id == "SUN" else tracks.state(id, tt)

func rel_body(name: String, smp: Dictionary) -> Array:
	var r: Array = smp["r"]
	var b := body_place(name, float(smp["t"]))
	return [b[0] - float(r[0]), b[1] - float(r[1]), b[2] - float(r[2])]

## From the ship to the Yard's berth, metres, ecliptic axes.
func rel_yard(smp: Dictionary) -> Array:
	var y := yard_state(float(smp["t"]))
	var r: Array = smp["r"]
	return [y[0] - float(r[0]), y[1] - float(r[1]), y[2] - float(r[2])]

func sample(tt := -1.0) -> Dictionary:
	if phase != "MOORED":
		return super(tt)
	var at := met if tt < 0.0 else tt
	var y := yard_state(at)
	return {"t": at, "r": [y[0], y[1], y[2]], "v": [y[3], y[4], y[5]], "m": s[6], "dv": s[7], "tau": lerpf(prev_s[8], s[8], clampf((at - prev_t) / maxf(t - prev_t, 1.0), 0.0, 1.0))}

func destination_place(id: String, tt: float) -> PackedFloat64Array:
	var d: Dictionary = destinations[id]
	if d["kind"] != "POINT":
		return body_place(d["body"], tt)
	var lon := deg_to_rad(float(d["longitude_deg"]))
	var lat := deg_to_rad(float(d["latitude_deg"]))
	var far := float(d["distance_au"]) * float(sc["constants"]["au_m"])
	return PackedFloat64Array([far * cos(lat) * cos(lon), far * cos(lat) * sin(lon), far * sin(lat), 0.0, 0.0, 0.0])

func yard_distance_m(smp: Dictionary) -> float:
	var way := rel_yard(smp)
	return _length3(way[0], way[1], way[2])

## The world that stands between the Yard and the ship, by name; "" when the way is free.
func hides_the_ship_from_the_yard(smp: Dictionary) -> String:
	var way := rel_yard(smp)
	for id in _worlds_that_may_stand_between():
		var there := rel_body(id, smp)
		var from_ship := PackedFloat64Array([-there[0], -there[1], -there[2]])
		var from_yard := PackedFloat64Array([way[0] - there[0], way[1] - there[1], way[2] - there[2]])
		if _closest_on_line(from_ship, from_yard) < _radius_m(id):
			return _with_article(id)
	return ""

func _worlds_that_may_stand_between() -> Array:
	var worlds := ["SUN", "EARTH", "MOON"]
	var beside := body_shown(_neighbour_id())
	return worlds if beside == "" or beside in worlds else worlds + [beside]

## Sunlight at a place: `share` of what falls on the Earth's distance, `lit` the part of the Sun's disc no world covers.
func sunlight(smp: Dictionary) -> Dictionary:
	var sun := rel_body("SUN", smp)
	var sun_m := _length3(sun[0], sun[1], sun[2])
	var sun_rad := asin(minf(1.0, _radius_m("SUN") / sun_m))
	var out := {"share": pow(float(sc["constants"]["au_m"]) / sun_m, 2.0), "lit": 1.0, "shaded_by": ""}
	for id in _worlds_that_may_stand_between():
		if id == "SUN":
			continue
		var there := rel_body(id, smp)
		var far := _length3(there[0], there[1], there[2])
		var seen_rad := asin(minf(1.0, _radius_m(id) / far))
		var apart := _angle(PackedFloat64Array(sun), PackedFloat64Array(there))
		var covered := clampf((sun_rad + seen_rad - apart) / (2.0 * minf(sun_rad, seen_rad)), 0.0, 1.0) * minf(1.0, pow(seen_rad / sun_rad, 2.0))
		if far < sun_m and 1.0 - covered < out["lit"]:
			out["lit"] = 1.0 - covered
			out["shaded_by"] = _with_article(id)
	out["share"] *= out["lit"]
	return out

func _with_article(id: String) -> String:
	return ("the %s" if id in ["MOON", "SUN"] else "%s") % tracks.catalogue.bodies.get(id, {"name": "Sun"})["name"]

func target_name() -> String:
	return str(destinations[target]["name"]) if target != "" else str(destinations[port]["name"]) if port != "" else "The Sun"

func target_distance_m() -> float:
	var smp := sample()
	var id := target if target != "" else port
	var there := destination_place(id, float(smp["t"])) if id != "" else PackedFloat64Array([0.0, 0.0, 0.0])
	return sqrt(pow(there[0] - float(smp["r"][0]), 2) + pow(there[1] - float(smp["r"][1]), 2) + pow(there[2] - float(smp["r"][2]), 2))

func target_speed_m_s() -> float:
	var smp := sample()
	var id := target if target != "" else port
	var there := destination_place(id, float(smp["t"])) if id != "" else PackedFloat64Array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
	return sqrt(pow(there[3] - float(smp["v"][0]), 2) + pow(there[4] - float(smp["v"][1]), 2) + pow(there[5] - float(smp["v"][2]), 2))

# --------------------------------------------------------------------------------------------------------------------------------- physics

## The same Hermite pieces as WfOrbitTracks.state, places only; tracks on one time grid share the weights.
func _place_sources(which: PackedInt32Array, tt: float) -> void:
	var span := 0.0
	var index := 0.0
	var w := 0.0
	var h10 := 0.0
	var h11 := 0.0
	for i in which:
		if _placed_t[i] == tt:
			continue
		var x := 0.0
		var y := 0.0
		var z := 0.0
		for track in _source_tracks[i]:
			if _track_span_s[track] != span:
				span = _track_span_s[track]
				index = floorf(tt / span)
				var u := tt / span - index
				w = u * u * (3.0 - 2.0 * u)
				h10 = u * (1.0 - u) * (1.0 - u) * span
				h11 = u * u * (u - 1.0) * span
			if _track_piece_index[track] != index:
				_track_piece[track] = tracks.piece(_track_ids[track], int(index))
				_track_piece_index[track] = index
			var p := _track_piece[track]
			x += p[0] + w * (p[6] - p[0]) + h10 * p[3] + h11 * p[9]
			y += p[1] + w * (p[7] - p[1]) + h10 * p[4] + h11 * p[10]
			z += p[2] + w * (p[8] - p[2]) + h10 * p[5] + h11 * p[11]
		_place_x[i] = x
		_place_y[i] = y
		_place_z[i] = z
		_placed_t[i] = tt

func _earth_and_moon_are_one(x: float, y: float, z: float, tt: float) -> bool:
	_place_sources(PackedInt32Array([_pair]), tt)
	return _length3(_place_x[_pair] - x, _place_y[_pair] - y, _place_z[_pair] - z) > EARTH_MOON_AS_ONE_BEYOND_M

func _is_left_out(i: int, pair_as_one: bool) -> bool:
	return (i == _pair) != pair_as_one and (i == _pair or i == _earth or i == _moon)

## Every body at the start of a step that can matter until its end: which ones pull, how near the nearest is, and the gravity here.
func _survey() -> void:
	var x := s[0]
	var y := s[1]
	var z := s[2]
	var speed := _length3(s[3], s[4], s[5])
	if t != _flown_to_t or x != _flown_to_x or speed > _far_at_speed:
		_far_until.fill(-INF)
		_far_at_speed = SPEED_GROWTH * speed + 1.0
	_surveyed_t = t
	_surveyed_s = s
	var pair_as_one := _earth_and_moon_are_one(x, y, z, t)
	_watched.clear()
	for i in _source_ids.size():
		if _far_until[i] <= t and not _is_left_out(i, pair_as_one):
			_watched.append(i)
	_place_sources(_watched, t)
	_pulling.clear()
	var ship_may_reach_m := 10.0 * STRIDES_S[0] * (SPEED_GROWTH * _far_at_speed + SPEED_BEYOND_SUN_FRAME_M_S) + NEAR_BODY_M + 4.0 * _largest_radius_m
	_nearest_m = _length3(x, y, z)
	for i in _watched:
		var d := _length3(_place_x[i] - x, _place_y[i] - y, _place_z[i] - z)
		_nearest_m = minf(_nearest_m, d)
		if _source_gm[i] / (d * d) > FAINTEST_PULL_M_S2:
			_pulling.append(i)
			continue
		var spare_m := d - maxf(ship_may_reach_m, _pull_reach_m[i])
		if spare_m > 0.0:
			_far_until[i] = t + spare_m / (SPEED_GROWTH * _far_at_speed + FASTEST_BODY_M_S)
	_evaluate_gravity(t, x, y, z)

## Where the bodies that could be hit, or stand in the way, were when the step began.
func bodies_at_step_start() -> Dictionary:
	var out := {}
	_place_sources(_watched, _surveyed_t)
	for i in _watched:
		out[_source_ids[i]] = PackedFloat64Array([_place_x[i], _place_y[i], _place_z[i]])
	return out

func _largest_in_the_sky(from: PackedFloat64Array, tt: float) -> String:
	var largest := 0.0
	var id := ""
	var pair_as_one := _earth_and_moon_are_one(from[0], from[1], from[2], tt)
	_place_sources(PackedInt32Array(range(_source_ids.size())), tt)
	for i in _source_ids.size():
		if _is_left_out(i, pair_as_one):
			continue
		var d := _length3(_place_x[i] - from[0], _place_y[i] - from[1], _place_z[i] - from[2])
		if _radius_m(_source_ids[i]) > largest * d:
			largest = _radius_m(_source_ids[i]) / d
			id = _source_ids[i]
	return id

static func _length3(x: float, y: float, z: float) -> float:
	return sqrt(x * x + y * y + z * z)

func _evaluate_gravity(tt: float, x: float, y: float, z: float) -> void:
	_place_sources(_pulling, tt)
	var d2 := x * x + y * y + z * z
	var d := sqrt(d2)
	var k := gm_sun / (d2 * d)
	var ax := -k * x
	var ay := -k * y
	var az := -k * z
	var rate_sq := k
	var phi := -gm_sun / d
	for i in _pulling:
		var dx := x - _place_x[i]
		var dy := y - _place_y[i]
		var dz := z - _place_z[i]
		d2 = dx * dx + dy * dy + dz * dz
		d = sqrt(d2)
		var gm := _source_gm[i]
		k = gm / (d2 * d)
		ax -= k * dx
		ay -= k * dy
		az -= k * dz
		rate_sq += k
		phi -= gm / d
	_gx = ax + tug_x
	_gy = ay + tug_y
	_gz = az + tug_z
	_field_rate_sq = rate_sq
	_potential = phi

func step() -> void:
	var limit := end_t
	if phase == "MOORED":
		prev_t = t
		prev_s = s
		t = minf(_grid_after(t, MOORED_STRIDE_S), limit)
		var at := yard_state(t)
		s = at + PackedFloat64Array([s[6], s[7], s[8] + (t - prev_t) * (1.0 - _clock_loss(at))])
		steps_total += 1
		return
	if phase == "LOST":
		prev_t = t
		prev_s = s
		t = _grid_after(t, h)
		return
	_survey()
	_decide()
	if phase == "LOST":
		return
	var tn := minf(_next_knot(), limit)
	var dt := tn - t
	var thrust := 0.0 if s[6] - mdot * dt <= m_dry else _command_thrust
	if phase == "BURN" and thrust > 0.0:
		thrust = minf(thrust, _gain_m_s / (thrust_n / s[6] * dt))
	if thrust > 0.0:
		thrust *= _steer_no_faster_than_the_ship_turns(dt)
	dir_before = last_dir
	if thrust > 0.0:
		last_dir = _command_dir
		port = ""
	prev_t = t
	prev_s = s
	s = _integrate(t, s, dt, last_dir, thrust)
	t = tn
	last_thrust = thrust
	steps_total += 1
	_flown_to_t = t
	_flown_to_x = s[0]
	var reach_m := _length3(s[0] - prev_s[0], s[1] - prev_s[1], s[2] - prev_s[2])
	if _nearest_m <= 2.0 * (reach_m + _largest_radius_m) + SPEED_BEYOND_SUN_FRAME_M_S * dt:
		_look_for_impact()

## Keeps the commanded direction within what the ship can turn in a step; returns the share of the thrust that still points as asked.
func _steer_no_faster_than_the_ship_turns(dt: float) -> float:
	var most := deg_to_rad(float(guidance["turn_rate_deg_s"])) * dt
	var asked := _angle(last_dir, _command_dir)
	if asked <= most:
		return 1.0
	_command_dir = _turned(last_dir, _command_dir, most / asked)
	return maxf(0.0, cos(asked - most))

func _clock_loss(at: PackedFloat64Array) -> float:
	return (gm_sun / _length3(at[0], at[1], at[2]) + 0.5 * (at[3] * at[3] + at[4] * at[4] + at[5] * at[5])) / (c_light * c_light)

func _next_knot() -> float:
	var speed := _length3(s[3], s[4], s[5]) + SPEED_BEYOND_SUN_FRAME_M_S
	var tn := _grid_after(t, h)
	for stride in STRIDES_S:
		if stride * stride * _field_rate_sq <= STRIDE_MAX_FIELD_ANGLE_RAD * STRIDE_MAX_FIELD_ANGLE_RAD \
				and speed * stride <= STRIDE_MAX_SHARE_OF_DISTANCE * _nearest_m and stride <= STRIDE_MAX_SHARE_OF_LEG * _leg_left_s:
			tn = _grid_after(t, stride)
			break
	return minf(tn, _event_t) if _event_t > t else tn

## A pass through a body, found on the straight line of the step as the body sees it.
func _look_for_impact() -> void:
	var starts := bodies_at_step_start()
	starts["SUN"] = PackedFloat64Array([0.0, 0.0, 0.0])
	for id in starts:
		var from: PackedFloat64Array = starts[id]
		var radius := _radius_m(id)
		var a := PackedFloat64Array([prev_s[0] - from[0], prev_s[1] - from[1], prev_s[2] - from[2]])
		var reach := _length3(s[0] - prev_s[0], s[1] - prev_s[1], s[2] - prev_s[2])
		if _length3(a[0], a[1], a[2]) > 2.0 * (reach + radius) + SPEED_BEYOND_SUN_FRAME_M_S * (t - prev_t):
			continue
		var to := body_place(id, t)
		var b := PackedFloat64Array([s[0] - to[0], s[1] - to[1], s[2] - to[2]])
		if _closest_on_line(a, b) < radius:
			hit = id
			phase = "LOST"
			last_thrust = 0.0
			warp_ended = true
			log.append([t, "lost", id])
			return

func _radius_m(id: String) -> float:
	if not _radii_m.has(id):
		var shown := body_shown(id)
		_radii_m[id] = float(WfCelestialLooks.radius(shown, tracks.catalogue.bodies[shown])["radius_m"])
	return _radii_m[id]

static func _closest_on_line(a: PackedFloat64Array, b: PackedFloat64Array) -> float:
	var d := WfCelestialStates.between(a, b)
	var long_sq := _dot(d, d)
	var u := clampf(-_dot(a, d) / long_sq, 0.0, 1.0) if long_sq > 0.0 else 0.0
	return _length3(a[0] + u * d[0], a[1] + u * d[1], a[2] + u * d[2])

static func _dot(a: PackedFloat64Array, b: PackedFloat64Array) -> float:
	return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

# ------------------------------------------------------------------------------------------------------------------------------- guidance

## What the ship does from this knot on. A phase that is over hands on to the next at once.
func _decide() -> void:
	for _k in UNDER_WAY.size():
		var before := phase
		_command_thrust = 0.0
		_event_t = INF
		_leg_left_s = INF
		match phase:
			"TOW": _tow()
			"CLEAR": _drift_clear()
			"TURN": _after_turn("BURN")
			"BURN": _burn()
			"COAST": _coast()
			"FLIP": _after_turn("BRAKE")
			"BRAKE": _brake()
			"HAND": _by_hand()
		if phase == before:
			return

func _tow() -> void:
	var y := yard_state(t)
	var speed := _length3(s[3] - y[3], s[4] - y[4], s[5] - y[5])
	var pull := float(yard["tug_force_n"]) / s[6]
	var left := float(yard["tow_speed_m_s"]) - speed
	if left < 0.5 * pull:
		_push(0.0)
		_evaluate_gravity(t, s[0], s[1], s[2])
		_enter("CLEAR")
		return
	_push(pull)
	_evaluate_gravity(t, s[0], s[1], s[2])
	_event_t = t + ceilf(left / pull)

func _enter(next: String) -> void:
	phase = next
	clear_since = t
	scene_hurried = false
	_scene_entered = next in SCENES
	log.append([t, "phase", next])
	log = log.slice(-200)

func _drift_clear() -> void:
	var leg := _leg_now()
	var u := _unit3(leg["to_gain"])
	why_waiting = why_not_ignite(u)
	if why_waiting == "":
		_turn(u, "TURN")

func _turn(to: PackedFloat64Array, next: String) -> void:
	turn_from = last_dir
	turn_to = to
	turn_t0 = t
	turn_t1 = t + ceilf(rad_to_deg(_angle(turn_from, to)) / float(guidance["turn_rate_deg_s"]))
	_enter(next)

func _after_turn(next: String) -> void:
	if t < turn_t1:
		_event_t = turn_t1
		return
	last_dir = turn_to
	dir_before = turn_to
	if next == "BRAKE":
		_plan_arrival()
	_enter(next)

## Why the main engine may not light with the bow along u; "" when it may.
func why_not_ignite(u: PackedFloat64Array) -> String:
	var y := yard_state(t)
	var to_yard := PackedFloat64Array([y[0] - s[0], y[1] - s[1], y[2] - s[2]])
	var yard_m := _length3(to_yard[0], to_yard[1], to_yard[2])
	if yard_m < float(yard["standoff_m"]):
		return "The Yard is %s behind. The main engine stays locked until %s." % [dist_text(yard_m), dist_text(float(yard["standoff_m"]))]
	var plume := deg_to_rad(float(guidance["plume_half_angle_deg"]))
	var astern := PackedFloat64Array([-u[0], -u[1], -u[2]])
	if yard_m < NEAR_BODY_M and _angle(astern, to_yard) < plume:
		return "The Yard is in the way of the exhaust."
	var starts := bodies_at_step_start()
	for id in starts:
		var there: PackedFloat64Array = starts[id]
		var to := PackedFloat64Array([there[0] - s[0], there[1] - s[1], there[2] - s[2]])
		var d := _length3(to[0], to[1], to[2])
		if d > NEAR_BODY_M:
			continue
		var seen := asin(minf(1.0, _radius_m(id) / d))
		if id == "MOON" and _angle(astern, to) < plume + seen:
			return "The Moon is in the way of the exhaust."
		if _angle(u, to) < asin(minf(1.0, BURNING_CLEARANCE_RADII * _radius_m(id) / d)):
			return "%s is in the way ahead." % tracks.catalogue.bodies[id]["name"]
	return ""

func _leg_now() -> Dictionary:
	var leg := _leg(target, s, t, leg_s)
	leg_s = leg["time_s"]
	_leg_left_s = leg_s
	return leg

func _burn() -> void:
	var leg := _leg_now()
	if _brake_due(leg, s[6]) <= 0.0:
		_turn(_astern_of(leg), "FLIP")
		return
	var gain: PackedFloat64Array = leg["to_gain"]
	var size := _length3(gain[0], gain[1], gain[2])
	if float(leg["peak_m_s"]) >= float(leg["cap_m_s"]) and size < 0.01 * thrust_n / s[6] * h:
		_enter("COAST")
		return
	_command_dir = _unit3(gain)
	_command_thrust = 1.0
	_gain_m_s = size

func _coast() -> void:
	var leg := _leg_now()
	var wait := _brake_due(leg, s[6])
	if wait <= 0.0:
		_turn(_astern_of(leg), "FLIP")
	else:
		_event_t = t + ceilf(wait)

static func _astern_of(leg: Dictionary) -> PackedFloat64Array:
	var v := _unit3(leg["closing"])
	return PackedFloat64Array([-v[0], -v[1], -v[2]])

## Seconds until the ship must turn round to stop in time at this speed; 0 or less: now.
func _brake_due(leg: Dictionary, mass: float) -> float:
	var c: float = leg["closing_m_s"]
	if c <= 0.0:
		return INF
	var accel := float(guidance["brake_share"]) * thrust_n / mass
	var flip_s := ceilf(180.0 / float(guidance["turn_rate_deg_s"])) + float(guidance["settle_s"])
	return (float(leg["distance_m"]) - c * c / (2.0 * accel)) / c - flip_s

## The way still to go to a destination, as the arrival point sees it: a straight line at a speed that gains on it, burn first, brake last.
## The destination's motion until then is taken from the catalogue, so the ship aims ahead of a planet. The arrival point stands on the near
## side of the body, off the line of approach, on the side the Sun lights; the orbit carries the ship onward past the body.
func _leg(id: String, y: PackedFloat64Array, tt: float, guess_s := 0.0) -> Dictionary:
	var d: Dictionary = destinations[id]
	var x0 := y[0]
	var y0 := y[1]
	var z0 := y[2]
	var vx := y[3]
	var vy := y[4]
	var vz := y[5]
	var accel := thrust_n / y[6]
	var brake := (float(guidance["brake_share"]) + PEAK_SPEED_BRAKE_SHARE_MARGIN) * accel
	var radius := float(d["radius_m"])
	var is_point: bool = d["kind"] == "POINT"
	var speed_there := sqrt(float(sc["gm_m3_s2"].get(d["body"], 0.0)) / radius) if d["kind"] == "ORBIT" else 0.0
	var body := destination_place(id, tt)
	var lx := body[0] - x0
	var ly := body[1] - y0
	var lz := body[2] - z0
	var distance := sqrt(lx * lx + ly * ly + lz * lz)
	var time_s := guess_s if guess_s > 0.0 else 2.0 * sqrt(distance / accel)
	var ux := 1.0
	var uy := 0.0
	var uz := 0.0
	if distance > 0.0:
		ux = lx / distance
		uy = ly / distance
		uz = lz / distance
	for k in LEG_ROUNDS:
		var ends := minf(tt + time_s, end_t)
		body = destination_place(id, ends)
		var bx := body[0]
		var by := body[1]
		var bz := body[2]
		var atx := ux
		var aty := uy
		var atz := uz
		var alx := ux
		var aly := uy
		var alz := uz
		if not is_point:
			var on := -bx * ux + -by * uy + -bz * uz
			var sx := -bx - on * ux
			var sy := -by - on * uy
			var sz := -bz - on * uz
			var size := sqrt(sx * sx + sy * sy + sz * sz)
			if size > 0.0:
				sx /= size
				sy /= size
				sz /= size
			else:
				sx = 1.0
				sy = 0.0
				sz = 0.0
			atx = _sin_arrival * sx - _cos_arrival * ux
			aty = _sin_arrival * sy - _cos_arrival * uy
			atz = _sin_arrival * sz - _cos_arrival * uz
			alx = _cos_arrival * sx + _sin_arrival * ux
			aly = _cos_arrival * sy + _sin_arrival * uy
			alz = _cos_arrival * sz + _sin_arrival * uz
		var cx := vx - body[3] - speed_there * alx
		var cy := vy - body[4] - speed_there * aly
		var cz := vz - body[5] - speed_there * alz
		var span := ends - tt
		lx = bx + radius * atx - (vx - cx) * span - x0
		ly = by + radius * aty - (vy - cy) * span - y0
		lz = bz + radius * atz - (vz - cz) * span - z0
		distance = sqrt(lx * lx + ly * ly + lz * lz)
		if distance > 0.0:
			ux = lx / distance
			uy = ly / distance
			uz = lz / distance
		else:
			ux = 1.0
			uy = 0.0
			uz = 0.0
		var c := cx * ux + cy * uy + cz * uz
		var cap := maxf(cruise_m_s, c)
		var peak := sqrt((2.0 * distance + c * c / accel) / (1.0 / accel + 1.0 / brake)) if distance > 0.0 else 0.0
		var speed := minf(peak, cap)
		var coast_m := maxf(0.0, distance - (speed * speed - c * c) / (2.0 * accel) - speed * speed / (2.0 * brake))
		var next_s := absf(speed - c) / accel + speed / brake + coast_m / maxf(speed, 1.0)
		if absf(next_s - time_s) < 1.0 or k == LEG_ROUNDS - 1:
			return {"distance_m": distance, "ahead": PackedFloat64Array([ux, uy, uz]), "closing": PackedFloat64Array([cx, cy, cz]), "closing_m_s": c, "peak_m_s": peak,
				"cap_m_s": cap, "speed_m_s": speed, "to_gain": PackedFloat64Array([speed * ux - cx, speed * uy - cy, speed * uz - cz]), "time_s": next_s,
				"coast_s": coast_m / maxf(speed, 1.0), "at": PackedFloat64Array([atx, aty, atz]), "along": PackedFloat64Array([alx, aly, alz])}
		time_s = next_s
	return {}

func _plan_arrival() -> void:
	var leg := _leg(target, s, t)
	arrive_at = leg["at"]
	arrive_along = leg["along"]
	t_arrive = t + ceilf(2.0 * float(leg["distance_m"]) / maxf(float(leg["closing_m_s"]), 1.0))
	for _k in 8:
		var goal := arrival_goal(t_arrive)
		var line := PackedFloat64Array([0.0, 0.0, 0.0])
		var closing := PackedFloat64Array([0.0, 0.0, 0.0])
		for i in 3:
			closing[i] = s[3 + i] - goal[3 + i]
			line[i] = goal[i] - goal[3 + i] * (t_arrive - t) - s[i]
		t_arrive = t + ceilf(2.0 * _length3(line[0], line[1], line[2]) / maxf(_length3(closing[0], closing[1], closing[2]), 1.0))

func arrival_goal(tt: float) -> PackedFloat64Array:
	if tt == _goal_t and target == _goal_target and arrive_at == _goal_at:
		return _goal
	var d: Dictionary = destinations[target]
	var goal := destination_place(target, tt)
	var speed := sqrt(float(sc["gm_m3_s2"].get(d["body"], 0.0)) / float(d["radius_m"])) if d["kind"] == "ORBIT" else 0.0
	for i in 3:
		goal[i] += float(d["radius_m"]) * arrive_at[i]
		goal[3 + i] += speed * arrive_along[i]
	_goal = goal
	_goal_t = tt
	_goal_target = target
	_goal_at = arrive_at
	return goal

func _brake() -> void:
	var left := t_arrive - t
	_leg_left_s = left
	if left < 0.5:
		_arrive_or_try_again()
		return
	_event_t = minf(t_arrive, t + LAST_STEPS_S) if left <= LAST_STEPS_FROM_S else t_arrive
	var goal := arrival_goal(t_arrive)
	var a := PackedFloat64Array([0.0, 0.0, 0.0])
	var g := PackedFloat64Array([_gx, _gy, _gz])
	for i in 3:
		var miss := goal[i] - (s[i] + s[3 + i] * left + 0.5 * g[i] * left * left)
		var miss_speed := goal[3 + i] - (s[3 + i] + g[i] * left)
		a[i] = 6.0 * miss / (left * left) - 2.0 * miss_speed / left
	var size := _length3(a[0], a[1], a[2])
	if size > 0.0:
		_command_dir = _unit3(a)
		_command_thrust = minf(1.0, size * s[6] / thrust_n)

func arrival_error() -> Array:
	var goal := arrival_goal(t_arrive)
	return [_length3(s[0] - goal[0], s[1] - goal[1], s[2] - goal[2]), _length3(s[3] - goal[3], s[4] - goal[4], s[5] - goal[5])]

func _arrive_or_try_again() -> void:
	var off := arrival_error()
	if (off[0] > float(guidance["arrival_tolerance_m"]) or off[1] > float(guidance["arrival_tolerance_m_s"])) and not _orbit_is_safe():
		_enter("CLEAR")
		return
	arrival_s = s.duplicate()
	_enter("PORT")
	port = target
	target = ""
	last_thrust = 0.0
	warp_ended = true
	_remember_port()

## Whether the ship, engines off, goes round the body it came for without coming near its surface or drifting far off.
func _orbit_is_safe() -> bool:
	var d: Dictionary = destinations[target]
	if d["kind"] != "ORBIT":
		return false
	var there := destination_place(target, t)
	var r := PackedFloat64Array([s[0] - there[0], s[1] - there[1], s[2] - there[2]])
	var v := PackedFloat64Array([s[3] - there[3], s[4] - there[4], s[5] - there[5]])
	var gm := float(sc["gm_m3_s2"][d["body"]])
	var energy := 0.5 * _dot(v, v) - gm / _length3(r[0], r[1], r[2])
	if energy >= 0.0:
		return false
	var spin := WfCelestialStates._cross(r, v)
	var half_length := -gm / (2.0 * energy)
	var stretch := sqrt(maxf(0.0, 1.0 - _dot(spin, spin) / (gm * half_length)))
	return half_length * (1.0 - stretch) > SAFE_ORBIT_LOW * float(d["radius_m"]) and half_length * (1.0 + stretch) < SAFE_ORBIT_HIGH * float(d["radius_m"])

func _remember_port() -> void:
	last_port = {}
	last_port = save()

func _by_hand() -> void:
	if t < turn_t1:
		_event_t = turn_t1
		return
	last_dir = turn_to
	_command_dir = turn_to
	_command_thrust = throttle

static func _unit3(v: PackedFloat64Array) -> PackedFloat64Array:
	var size := _length3(v[0], v[1], v[2])
	return PackedFloat64Array([v[0] / size, v[1] / size, v[2] / size]) if size > 0.0 else PackedFloat64Array([1.0, 0.0, 0.0])

static func _angle(a: PackedFloat64Array, b: PackedFloat64Array) -> float:
	return atan2(_length3(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]), _dot(a, b))

# ------------------------------------------------------------------------------------------------------------------------- choosing a course

func propellant_left_kg() -> float:
	return maxf(0.0, float(sample()["m"]) - m_dry)

func speed_left_m_s(mass := -1.0) -> float:
	return float(sc["ship"]["ve_m_s"]) * log((s[6] if mass < 0.0 else mass) / m_dry)

## A flight to a destination if it began now: {"ok", "why", "days", "propellant_t", "peak_m_s", "distance_m"}.
func estimate(id: String) -> Dictionary:
	if id == port and phase in ["MOORED", "PORT"] or (id == "LUNA_YARD" and phase == "MOORED"):
		return {"ok": false, "why": "You are here."}
	if phase == "LOST":
		return {"ok": false, "why": "The ship is lost."}
	var before := cruise_m_s
	cruise_m_s = _cruise_for(id)
	var leg := _leg(id, s, t) if cruise_m_s > 0.0 else {}
	cruise_m_s = before
	if leg.is_empty():
		return {"ok": false, "why": "Too little propellant to stop there."}
	var gain: PackedFloat64Array = leg["to_gain"]
	var used := s[6] * (1.0 - exp(-(_length3(gain[0], gain[1], gain[2]) + float(leg["speed_m_s"])) / float(sc["ship"]["ve_m_s"])))
	var out := {"ok": true, "why": "", "days": float(leg["time_s"]) / DAY_S, "propellant_t": used / 1000.0, "peak_m_s": leg["speed_m_s"],
		"distance_m": leg["distance_m"], "burn_days": _speeding_up_s(leg) / DAY_S, "coast_days": float(leg["coast_s"]) / DAY_S}
	if t + float(leg["time_s"]) > end_t:
		return {"ok": false, "why": "It would arrive after %s, where the catalogue ends." % sc["end"]["date"]}
	if _sun_in_the_way(s, destination_place(id, minf(t + float(leg["time_s"]), end_t))):
		var days := _opening_days(id, float(leg["time_s"]))
		return {"ok": false, "opens_in_days": days, "why": "The Sun is in the way. " + ("The way opens in %d days." % days if days > 0 else "Choose another place first.")}
	return out

## How long the engine speeds the ship up on a leg reckoned from here.
func _speeding_up_s(leg: Dictionary) -> float:
	return absf(float(leg["speed_m_s"]) - float(leg["closing_m_s"])) * s[6] / thrust_n

## The fastest cruise that still leaves the propellant to come home, or on the way home, to stop.
func _cruise_for(id: String) -> float:
	var home := id == "LUNA_YARD"
	var budget := speed_left_m_s() * float(guidance["homebound_propellant_share" if home else "outbound_propellant_share"])
	var speed := float(guidance["cruise_share_of_c"]) * c_light
	var before := cruise_m_s
	for _k in 40:
		cruise_m_s = speed
		var leg := _leg(id, s, t)
		var gain: PackedFloat64Array = leg["to_gain"]
		if _length3(gain[0], gain[1], gain[2]) + float(leg["speed_m_s"]) <= budget:
			cruise_m_s = before
			return speed
		speed *= 0.93
	cruise_m_s = before
	return 0.0

func _sun_in_the_way(from: PackedFloat64Array, to: PackedFloat64Array) -> bool:
	var ends := minf(_length3(from[0], from[1], from[2]), _length3(to[0], to[1], to[2]))
	return _closest_on_line(from.slice(0, 3), to.slice(0, 3)) < minf(float(guidance["sun_clearance_au"]) * float(sc["constants"]["au_m"]), 0.99 * ends)

func _opening_days(id: String, time_s: float) -> int:
	var here := destinations[port] as Dictionary if port != "" else {}
	if here.is_empty() or here["kind"] == "POINT":
		return 0
	var days := OPENING_STEP_DAYS
	while days < OPENING_SEARCH_DAYS:
		var leaves := t + days * DAY_S
		if leaves + time_s < end_t and not _sun_in_the_way(body_place(here["body"], leaves), destination_place(id, leaves + time_s)):
			return int(days)
		days += OPENING_STEP_DAYS
	return 0

func _go(id: String) -> String:
	if not destinations.has(id):
		return ""
	var plan_now := estimate(id)
	if not plan_now["ok"]:
		return plan_now["why"]
	_cut_step_for_command()
	if phase != "MOORED":
		_hold_bow(bow(t))
	cruise_m_s = _cruise_for(id)
	target = id
	planned = ""
	leg_s = 0.0
	mode = "GUIDE"
	hit = ""
	var line := "Course set for %s: about %s." % [destinations[id]["name"], days_text(float(plan_now["days"]))]
	if phase == "MOORED":
		_remember_port()
		_enter("TOW")
		return line + " Tugs are taking the ship out."
	if phase == "TOW":
		return line
	_enter("CLEAR")
	return line

static func days_text(days: float) -> String:
	if days >= 700.0:
		return "%.1f years" % (days / 365.25)
	return "%d days" % roundi(days) if days >= 3.0 else "%.1f days" % days

# ------------------------------------------------------------------------------------------------------------------------------------ helm

func command_helm(what: String, value = null) -> String:
	var line := ""
	wait_until_t = 0.0
	match what:
		"warp":
			return _set_warp(int(value))
		"wait":
			return _wait_days(int(value))
		"pause":
			paused = not paused
			return "Paused." if paused else "Time runs again."
		"back":
			return _back_to_port()
		"go":
			line = _go(str(value))
		"guide":
			line = _go(target) if target != "" else "Choose where to go first."
		"berth":
			line = _berth()
		"skip":
			line = _skip_ahead()
		"onward":
			line = _go_on()
		"throttle", "yaw", "pitch":
			line = _take_the_controls(what, float(value))
		"steer":
			return _turn_the_bow_by(value)
	log.append([t, what, value])
	log = log.slice(-200)
	return line

func _why_nobody_steers() -> String:
	if phase == "LOST":
		return "The ship is lost."
	if phase == "MOORED" and target == "":
		return "Choose where to go first. Then the tugs take the ship out and the engine may light."
	if phase in ["MOORED", "TOW"]:
		return "The tugs have the ship. You can steer once it drifts clear of the Yard."
	return ""

func _take_the_controls(what: String, value: float) -> String:
	var held := _why_nobody_steers()
	if held != "":
		return held
	_cut_step_for_command()
	if what == "throttle" and value > 0.0:
		var y := yard_state(t)
		var yard_m := _length3(y[0] - s[0], y[1] - s[1], y[2] - s[2])
		if yard_m < float(yard["standoff_m"]):
			return "The main engine stays locked until the Yard is %s behind (now %s)." % [
				dist_text(float(yard["standoff_m"])), dist_text(yard_m)]
	if phase != "HAND":
		_hand_over()
	if what == "throttle":
		throttle = clampf(snappedf(value, 0.05), 0.0, 1.0)
		return "You have the controls. Throttle %d %%." % roundi(throttle * 100.0)
	_begin_a_turn_of(COURSE_STEP_DEG * value if what == "yaw" else 0.0, COURSE_STEP_DEG * value if what == "pitch" else 0.0)
	return "You have the controls. Turning %d° %s." % [int(COURSE_STEP_DEG), {"yaw": "left" if value > 0.0 else "right", "pitch": "up" if value > 0.0 else "down"}[what]]

func _hand_over() -> void:
	throttle = last_thrust
	mode = "HAND"
	turn_to = bow(t)
	turn_t1 = t
	_hold_bow(turn_to)
	phase = "HAND"

## A stick turns the bow a little (degrees to the left and up) at the ship's own turn rate, and again for as long as it is held.
func _turn_the_bow_by(left_up_deg: Vector2) -> String:
	var held := _why_nobody_steers()
	if held != "":
		return held
	_cut_step_for_command()
	if phase != "HAND":
		_hand_over()
	_begin_a_turn_of(left_up_deg.x, left_up_deg.y)
	return ""

func _begin_a_turn_of(left_deg: float, up_deg: float) -> void:
	var from := bow(t)
	yaw_deg = left_deg
	pitch_deg = up_deg
	var to := _offset(from)
	yaw_deg = 0.0
	pitch_deg = 0.0
	_turn_until_now = {"from": turn_from, "to": turn_to, "t0": turn_t0, "t1": turn_t1, "until": t}
	turn_from = from
	turn_to = to
	turn_t0 = t
	turn_t1 = t + ceilf(rad_to_deg(_angle(from, to)) / float(guidance["turn_rate_deg_s"]))

func _berth() -> String:
	if phase != "PORT" or port != "LUNA_YARD":
		return "Only from the holding orbit at the Moon."
	t = ceilf(met) + float(yard["berthing_s"])
	met = t
	prev_t = t
	s = yard_state(t) + PackedFloat64Array([float(sc["ship"]["m0_kg"]), s[7], s[8] + float(yard["berthing_s"])])
	prev_s = s.duplicate()
	target = ""
	_moor()
	last_port = {}
	return "Two days later: tugs brought the ship to its berth and the tanks are full."

## Runs the departure on to its next part. The flight takes the same steps as when somebody waits; only the watching is left out.
func _skip_ahead() -> String:
	if not phase in LEAVING:
		return ""
	var before := phase
	var steps := 0
	while phase == before and steps < MOST_SKIPPED_STEPS:
		step()
		steps += 1
	met = minf(prev_t + 0.5 * COMMAND_GRID_S, t)
	warp_i = 0
	return "On to the next part: %s." % phase_name().to_lower() if phase != before else "Still waiting. %s" % why_waiting

## What the voyage that ended here was like, from the log: {"days", "turned", "by_hand"}, or {} when its beginning is no longer in it.
func flown() -> Dictionary:
	var told := {"days": 0.0, "turned": false, "by_hand": false}
	var ended_t := t
	var here := false
	for i in range(log.size() - 1, -1, -1):
		var entry: Array = log[i]
		if entry[1] != "phase":
			continue
		if entry[2] in STANDING:
			if here:
				return told
			here = true
			ended_t = float(entry[0])
		elif here:
			told["days"] = (ended_t - float(entry[0])) / DAY_S
			told["turned"] = told["turned"] or entry[2] == "FLIP"
			told["by_hand"] = told["by_hand"] or entry[2] == "HAND"
	return told if here and float(told["days"]) > 0.0 and log[0][1] == "phase" else {}

## The next part of the flight, shown from its beginning. Under way the same steps are flown; only the clock runs faster.
func _go_on() -> String:
	paused = false
	if phase in LEAVING:
		var line := _skip_ahead()
		warp_i = WATCHING_WARP_I
		return line
	if phase in UNDER_WAY:
		scene_hurried = true
		hurries_on = not (phase == "BRAKE" and hurries_on)
		warp_i = warps().size() - 1
	return ""

func _back_to_port() -> String:
	if last_port.is_empty():
		reset()
		return "Back at the Yard."
	var kept := last_port
	restore(kept)
	last_port = kept
	warp_i = 0
	return "Back at %s, as you left it." % destinations[port]["name"]

func _cut_step_for_command() -> void:
	var t_command := ceilf(met / COMMAND_GRID_S) * COMMAND_GRID_S
	if phase == "LOST" or t_command <= prev_t or t_command >= t:
		return
	if phase == "MOORED":
		var tau := func(at: float) -> float: return lerpf(prev_s[8], s[8], (at - prev_t) / (t - prev_t))
		var tau_now: float = tau.call(met)
		s = yard_state(t_command) + PackedFloat64Array([s[6], s[7], tau.call(t_command)])
		prev_t = met
		prev_s = yard_state(met) + PackedFloat64Array([s[6], s[7], tau_now])
	else:
		_survey_step_start()
		s = _integrate(prev_t, prev_s, t_command - prev_t, last_dir, last_thrust)
	t = t_command

func _survey_step_start() -> void:
	var step_end_t := t
	var step_end_s := s
	t = prev_t
	s = prev_s
	_survey()
	t = step_end_t
	s = step_end_s
	_flown_to_t = NAN

func warps() -> Array:
	return VOYAGE_WARPS

func tick(dt: float) -> void:
	if not ok or paused:
		return
	var want := minf(met + dt * warp(), end_t)
	if waiting():
		want = minf(want, wait_until_t)
	var steps := 0
	var began := Time.get_ticks_usec()
	warp_ended = false
	while t < want and not warp_ended and Time.get_ticks_usec() - began < tick_budget_us:
		_scene_entered = false
		step()
		steps += 1
		if _scene_entered:
			var before := met
			met = minf(prev_t + 0.5 * COMMAND_GRID_S, t)
			if hurries_on:
				hurries_on = false
				warp_i = WATCHING_WARP_I
			if shows_a_scene():
				want = met
			else:
				met = before
	if steps > 0:
		var each := (Time.get_ticks_usec() - began) / float(steps)
		step_us = lerpf(step_us, each, 0.1) if step_us > 0.0 else each
	if warp_ended:
		hurries_on = false
		warp_i = 0
		met = prev_t
	elif t < want:
		lag_ticks += 1
		met = t
	else:
		met = want
	if wait_until_t > 0.0 and met >= wait_until_t:
		wait_until_t = 0.0
		warp_i = 0

func warp() -> float:
	return _wait_warp if waiting() else minf(warps()[warp_i], pace_limit())

func waiting() -> bool:
	return wait_until_t > met

func _wait_days(days: int) -> String:
	if days <= 0 or not phase in STANDING:
		return ""
	paused = false
	wait_until_t = met + days * DAY_S
	_wait_warp = maxf(WAIT_SLOWEST_WARP, days * DAY_S / WAIT_SHOWN_S)
	return "Waiting %d days for the way to open." % days

func _set_warp(i: int) -> String:
	hurries_on = false
	if i > warp_i and shows_a_scene():
		scene_hurried = true
	var fastest := warps().size() - 1
	while phase in STANDING and fastest > 0 and warps()[fastest - 1] >= _sweep_pace():
		fastest -= 1
	var line := super(mini(i, fastest))
	return line if i <= fastest else line + ". One turn round %s takes %d s; time runs no faster here." % [_neighbour_name(), roundi(360.0 / SWEEP_SHOWN_DEG_S)]

## Whether the clock runs slower than asked so that a turn, the start of a burn or the arrival can be seen.
func shows_a_scene() -> bool:
	return phase in SCENES and not scene_hurried and _scene_pace() < warps()[warp_i]

## The most warp at which the picture can still be followed. It moves the clock only: the steps of the flight are the same at any pace.
func pace_limit() -> float:
	if scene_hurried:
		return minf(_sweep_pace(), _approach_pace() if hurries_on else INF)
	return minf(_sweep_pace(), _scene_pace())

func _scene_pace() -> float:
	if phase == "TURN" and met < turn_t1 and turn_t1 - met <= FINAL_COUNT_S:
		return 1.0
	if met < turn_t1 and (met >= turn_t0 or _still_in_the_turn_before(met)):
		return SWEEP_SHOWN_DEG_S / float(guidance["turn_rate_deg_s"])
	if phase in ["BURN", "BRAKE"] and met - clear_since < IGNITION_WARP * IGNITION_SHOWN_S:
		return IGNITION_WARP
	return _approach_pace()

func _approach_pace() -> float:
	if phase == "BRAKE" and target_seen_rad() > APPROACH_SEEN_FROM_RAD:
		return maxf(APPROACH_SLOWEST_WARP, (t_arrive - met) * APPROACH_SHARE_PER_S)
	return INF

func target_seen_rad() -> float:
	var d: Dictionary = destinations.get(target, {"kind": "POINT"})
	if d["kind"] == "POINT":
		return 0.0
	var there := body_place(d["body"], t)
	return _radius_m(d["body"]) / _length3(there[0] - s[0], there[1] - s[1], there[2] - s[2])

func _neighbour_id() -> String:
	if not _surveyed_s.is_empty():
		_neighbour = _largest_in_the_sky(_surveyed_s, _surveyed_t)
		_surveyed_s = PackedFloat64Array()
	return "MOON" if phase == "MOORED" else _neighbour if _neighbour != "" else str(destinations[port]["body"]) if port != "" and destinations[port]["kind"] != "POINT" else ""

func _neighbour_name() -> String:
	var id := body_shown(_neighbour_id())
	return _with_article(id)

func _sweep_pace() -> float:
	var id := _neighbour_id()
	if _sweep_known_for != [t, id]:
		_sweep_known_for = [t, id]
		_sweep_limit = _sweep_limit_beside(id) if id != "" else INF
	return _sweep_limit

func _sweep_limit_beside(id: String) -> float:
	var there := body_place(id, t)
	var away := PackedFloat64Array([s[0] - there[0], s[1] - there[1], s[2] - there[2]])
	var past := PackedFloat64Array([s[3] - there[3], s[4] - there[4], s[5] - there[5]])
	var across := WfCelestialStates._cross(away, past)
	var far_sq := _dot(away, away)
	var sweep_rad_s := _length3(across[0], across[1], across[2]) / far_sq
	var matters := pow(minf(1.0, _radius_m(id) / sqrt(far_sq) / SWEEP_MATTERS_FROM_RAD), 2.0)
	var limit := deg_to_rad(SWEEP_SHOWN_DEG_S) / maxf(sweep_rad_s * matters, 1e-12)
	return maxf(1.0, one_digit(limit))

static func one_digit(x: float) -> float:
	var place := pow(10.0, floorf(log(x) / log(10.0) + 1e-9))
	return floorf(x / place + 1e-9) * place

# ---------------------------------------------------------------------------------------------------------------------------- presentation

func bow(tt := -1.0) -> PackedFloat64Array:
	var at := met if tt < 0.0 else tt
	if turn_t1 > turn_t0 and at <= turn_t1 and at >= turn_t0:
		return _turned(turn_from, turn_to, (at - turn_t0) / (turn_t1 - turn_t0))
	if _still_in_the_turn_before(at):
		return _turned(_turn_until_now["from"], _turn_until_now["to"], clampf((at - _turn_until_now["t0"]) / (_turn_until_now["t1"] - _turn_until_now["t0"]), 0.0, 1.0))
	if phase in ["MOORED", "TOW", "CLEAR", "LOST"] or t <= prev_t:
		return last_dir
	return _turned(dir_before, last_dir, clampf((at - prev_t) / (t - prev_t), 0.0, 1.0))

func _still_in_the_turn_before(at: float) -> bool:
	return at < turn_t0 and _turn_until_now.get("until", NAN) == turn_t0 and _turn_until_now["t1"] > _turn_until_now["t0"]

## Part of the way from a to b on the shortest turn; a turn about face goes round by the ecliptic pole.
static func _turned(a: PackedFloat64Array, b: PackedFloat64Array, share: float) -> PackedFloat64Array:
	var angle := _angle(a, b)
	if angle < 1e-12:
		return b
	var axis := WfCelestialStates._cross(a, b)
	if _length3(axis[0], axis[1], axis[2]) < 1e-9:
		axis = PackedFloat64Array([0.0, 0.0, 1.0])
	axis = _unit3(axis)
	var beside := WfCelestialStates._cross(axis, a)
	var out := PackedFloat64Array([0.0, 0.0, 0.0])
	for i in 3:
		out[i] = cos(share * angle) * a[i] + sin(share * angle) * beside[i]
	return _unit3(out)

func phase_name() -> String:
	var there := target_name()
	match phase:
		"MOORED": return "MOORED AT THE LUNA YARD"
		"TOW": return "TUGS TAKE THE SHIP OUT"
		"CLEAR": return "DRIFTING, ENGINE LOCKED" if last_port.get("texts", {}).get("phase", "") == "MOORED" else "WAITING FOR A CLEAR COURSE"
		"TURN": return "TURNING TO THE COURSE"
		"BURN": return "BURN FOR %s" % there.to_upper()
		"COAST": return "COAST TO %s" % there.to_upper()
		"FLIP": return "TURNING ROUND TO BRAKE"
		"BRAKE": return "BRAKING FOR %s" % there.to_upper()
		"PORT": return {"ORBIT": "%s ORBIT", "HOLD": "BESIDE %s", "POINT": "%s REACHED"}[destinations[port]["kind"]] % there.to_upper()
		"HAND": return "YOU HAVE THE CONTROLS"
		"LOST": return "SHIP LOST"
	return phase

func thrusting() -> bool:
	return ok and last_thrust > 0.0

func starts_a_burn_within(_span_s: float) -> bool:
	return phase in ["TURN", "FLIP"]

func under_tow() -> bool:
	return phase == "TOW"

func off_nominal() -> Array:
	return [0.0, 0.0]

func propellant_kg() -> float:
	return float(sc["ship"]["m0_kg"]) - float(sample()["m"])

## Days until the guidance expects to arrive, NAN when it is not flying anywhere.
func days_left() -> float:
	if target == "" or not phase in UNDER_WAY:
		return NAN
	return (t_arrive - met) / DAY_S if phase == "BRAKE" else (t + leg_s - met) / DAY_S

func date_text(at_s := met) -> String:
	var unix := Time.get_unix_time_from_datetime_string(str(sc["epoch"]["date"])) + int(at_s)
	var d := Time.get_date_dict_from_unix_time(unix)
	return "%d-%02d-%02d" % [d["year"], d["month"], d["day"]]

# ---------------------------------------------------------------------------------------------------------------------------- persistence

func save() -> Dictionary:
	var numbers := PackedFloat64Array()
	for field in STATE_FIELDS:
		numbers.append(get(field))
	var vectors := {}
	for field in VECTOR_FIELDS:
		vectors[field] = _enc(get(field))
	var texts := {}
	for field in TEXT_FIELDS:
		texts[field] = get(field)
	return {"numbers": _enc(numbers), "vectors": vectors, "texts": texts, "warp_i": warp_i, "mode": mode, "hit": hit, "log": log.slice(-50),
		"last_port": last_port, "source": source_hash()}

func source_hash() -> String:
	return JSON.stringify(sc).md5_text().substr(0, 16)

func restore(d: Dictionary) -> bool:
	if not ok or str(d.get("source", "")) != source_hash():
		return false
	var numbers := _dec(d.get("numbers", ""))
	if numbers.size() != STATE_FIELDS.size() or _dec(d.get("vectors", {}).get("s", "")).size() != 9:
		return false
	for i in STATE_FIELDS.size():
		set(STATE_FIELDS[i], numbers[i])
	for field in VECTOR_FIELDS:
		set(field, _dec(d["vectors"].get(field, "")))
	for field in TEXT_FIELDS:
		set(field, str(d["texts"].get(field, "")))
	warp_i = clampi(int(d.get("warp_i", 0)), 0, warps().size() - 1)
	mode = str(d.get("mode", "GUIDE"))
	hit = str(d.get("hit", ""))
	log = d.get("log", [])
	last_port = d.get("last_port", {})
	paused = false
	wait_until_t = 0.0
	scene_hurried = false
	_neighbour = ""
	_surveyed_s = PackedFloat64Array()
	_flown_to_t = NAN
	return true
