extends SceneTree
## Check of the celestial renderer without a picture (#197): godot --headless --path godot --script res://scripts/celestial/check_celestial.gd
## Precision beside far bodies, light against real eclipses, truth labels, and the fixed limits on what is drawn and held.

const PIXEL_RAD := 0.00104            # 800 pixels over 45 degrees
const J2035 := 2464571.5
const SKY := Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0))

var failures := 0
var figures := {}
var view
var States

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	States = load("res://scripts/celestial/celestial_states.gd")
	var catalogue = load("res://scripts/solar/solar_catalogue.gd").from_file()
	view = load("res://scripts/celestial/celestial_view.gd").new().setup(catalogue)
	root.add_child(view)
	_precision()
	_light()
	_dates()
	_members()
	_small_bodies()
	_limits()
	_truth()
	print("celestial figures: ", JSON.stringify(figures))
	print("celestial renderer: %s" % ("PASS" if failures == 0 else "FAIL, %d problems" % failures))
	quit(1 if failures else 0)

func _expect(condition: bool, what: String) -> void:
	if not condition:
		failures += 1
		print("FAIL ", what)

func _beside(id: String, jd: float, way: Array, distance_m: float) -> PackedFloat64Array:
	var at: PackedFloat64Array = view.states.place(id, jd)
	return PackedFloat64Array([at[0] + way[0] * distance_m, at[1] + way[1] * distance_m, at[2] + way[2] * distance_m])

## Beside a body the drawn height follows a 1 m move of the eye, at every distance from the Sun; a float32 position could not.
func _precision() -> void:
	var worst_m := 0.0
	var worst_float32_m := 0.0
	for id in ["MOON", "MARS", "TRITON", "PLUTO", "ERIS", "SEDNA"]:
		var radius: float = WfCelestialLooks.radius(id, view.states.catalogue.bodies[id])["radius_m"]
		for metre in 40:
			var height := 25000.0 + metre
			var eye := _beside(id, J2035, [0.6, 0.0, 0.8], radius + height)
			view.place(eye, J2035, SKY, PIXEL_RAD)
			var half: Array = WfCelestialLooks.half_axes(id)
			if half == [1.0, 1.0, 1.0]:
				worst_m = maxf(worst_m, absf(float(view.shown[id]["height_m"]) - height))
			var there: PackedFloat64Array = view.states.place(id, J2035)
			var rounded := Vector3(eye[0], eye[1], eye[2]) - Vector3(there[0], there[1], there[2])
			worst_float32_m = maxf(worst_float32_m, absf(rounded.length() - radius - height))
	figures["height_error_m"] = worst_m
	figures["height_error_float32_m"] = worst_float32_m
	_expect(worst_m < 0.05, "a 25 km height beside a far body is held to 5 cm (%.4f m)" % worst_m)

func _light() -> void:
	var states = view.states
	var total_eclipse: float = WfSolarCatalogue.jd_tdb(2028, 12, 31, 16.0 + 53.0 / 60.0)["jd"]
	_expect(states.sun_share("MOON", total_eclipse) < 0.001, "the Moon is dark in the total eclipse of 2028-12-31")
	_expect(states.sun_share("MOON", total_eclipse + 0.25) > 0.999, "the Moon is lit again six hours later")
	_expect(states.sun_share("MOON", total_eclipse - 14.0) > 0.999, "the new Moon is not eclipsed")
	var noon: float = WfSolarCatalogue.jd_tdb(2035, 4, 15, 12.0)["jd"]          # the equation of time is near zero
	var longitude := _sub_point("EARTH", _to_sun("EARTH", noon), noon)
	figures["noon_longitude_deg"] = longitude.x
	_expect(absf(longitude.x) < 1.0, "at 12:00 the Sun stands over Greenwich (%.2f deg)" % longitude.x)
	var june := _sub_point("EARTH", _to_sun("EARTH", WfSolarCatalogue.jd_tdb(2035, 6, 21, 12.0)["jd"]), WfSolarCatalogue.jd_tdb(2035, 6, 21, 12.0)["jd"])
	_expect(absf(june.y - 23.4) < 0.15, "in June the Sun stands over the northern tropic (%.2f deg)" % june.y)
	for day in [0.0, 7.0, 14.0, 21.0]:
		var face := _sub_point("MOON", States.between(states.place("MOON", J2035 + day), states.place("EARTH", J2035 + day)), J2035 + day)
		_expect(absf(face.x) < 9.0 and absf(face.y) < 8.0, "the Moon keeps its near side to the Earth (%.1f, %.1f deg)" % [face.x, face.y])
	_expect(absf(States.irradiance(30.0 * WfSolarCatalogue.AU_M) - 1.0 / 900.0) < 1e-9, "sunlight falls with the square of the distance")
	var full := _magnitude_from_earth("JUPITER", J2035)
	_expect(full < -1.5 and full > -3.1, "Jupiter's brightness from the Earth is Jupiter's (%.1f)" % full)

func _magnitude_from_earth(id: String, jd: float) -> float:
	view.place(_beside("EARTH", jd, [0.0, 0.0, 1.0], 2.0e7), jd, SKY, PIXEL_RAD)
	return view.shown[id]["magnitude"]

func _to_sun(id: String, jd: float) -> PackedFloat64Array:
	return States.between(view.states.place(id, jd), PackedFloat64Array([0.0, 0.0, 0.0]))

## Longitude and latitude, degrees, of the ground under a direction.
func _sub_point(id: String, direction: PackedFloat64Array, jd: float) -> Vector2:
	var axes: PackedFloat64Array = view.states.axes(id, jd)
	var on := []
	for k in 3:
		on.append((direction[0] * axes[3 * k] + direction[1] * axes[3 * k + 1] + direction[2] * axes[3 * k + 2]) / States.length(direction))
	return Vector2(rad_to_deg(atan2(on[1], on[0])), rad_to_deg(asin(on[2])))

func _dates() -> void:
	view.place(_beside("EARTH", J2035, [1.0, 0.0, 0.0], 5.0e7), 2459000.5, SKY, PIXEL_RAD)
	_expect("ENCKE" in view.out_of_date and not view.shown.has("ENCKE"), "a body outside its dates is left out and named")
	view.place(_beside("EARTH", J2035, [1.0, 0.0, 0.0], 5.0e7), 2480000.5, SKY, PIXEL_RAD)
	_expect(view.shown.is_empty() and view.out_of_date.size() == view.stats()["catalogue"], "after 2060 nothing is drawn at a guessed place")
	_expect(not view.populations.shown.has("MAIN_BELT"), "after 2060 no moving population is drawn")

## The orbit each dot carries to the GPU, worked there in float32, against the catalogue's own float64 place.
func _members() -> void:
	var worst := 0.0
	for id in ["MAIN_BELT", "KUIPER_BELT", "SCATTERED_DISC"]:
		var valid: Array = view.states.catalogue.populations[id]["valid_jd_tdb"]
		var reference: float = 0.5 * (valid[0] + valid[1])
		for index in 60:
			var shape := WfSolarCatalogue.ellipse_shape(view.states.catalogue.population_member(id, index)["orbit"], reference)
			for jd in [valid[0], J2035, valid[1]]:
				var carried := PackedFloat32Array([shape["a_m"] / WfSolarCatalogue.AU_M, shape["e"], shape["mean_anomaly_rad"], shape["rate_rad_day"], jd - reference])
				var turn := WfSolarCatalogue._eccentric_anomaly(wrapf(carried[2] + carried[3] * carried[4], -PI, PI), carried[1])
				var real: PackedFloat64Array = view.states.catalogue.population_sample(id, index, jd)["position_m"]
				var off := 0.0
				for k in 3:
					var drawn: float = carried[0] * ((cos(turn) - carried[1]) * shape["along"][k] + sqrt(1.0 - carried[1] * carried[1]) * sin(turn) * shape["across"][k])
					off += pow(drawn - real[k] / WfSolarCatalogue.AU_M, 2.0)
				worst = maxf(worst, sqrt(off) / (States.length(real) / WfSolarCatalogue.AU_M))
	figures["member_error_share"] = worst
	_expect(worst < 1e-4, "a dot stands within 0.01 %% of its distance of the catalogue's place (%.7f)" % worst)

## A small body is drawn as a solid shape in front of the worlds, so it must never be that large while another world stands before it.
func _small_bodies() -> void:
	for id in view.states.catalogue.bodies:
		var body: Dictionary = view.states.catalogue.bodies[id]
		if not WfCelestialLooks.of(id).get("lumpy", false) or body["kind"] != "moon":
			continue
		var radius: float = WfCelestialLooks.radius(id, body)["radius_m"]
		var shape_within: float = radius / (WfCelestialView.SHAPE_FROM_PX * 0.0005)
		var clear: float = States.length(view.states._from_centre(id, J2035)) - float(view.states.catalogue.bodies[body["centre"]]["radius_m"])
		_expect(shape_within < clear, "%s turns into a shape only nearer than the gap to its planet" % id)

## From beyond the Oort Cloud down to a surface and past every stop: counts stay inside the limits and nothing is worked out twice.
func _limits() -> void:
	var most := {"drawn": 0, "slots": 0, "maps": 0, "map_bytes": 0, "members_drawn": 0, "members_held": 0, "lines": 0}
	var placing_ms := []
	for goal in ["EARTH", "PHOBOS", "SATURN", "MIRANDA", "PLUTO", "EROS"]:
		var radius: float = WfCelestialLooks.radius(goal, view.states.catalogue.bodies[goal])["radius_m"]
		var farthest := 9.0e4 * WfSolarCatalogue.AU_M
		for step in 160:
			var distance := farthest * pow(radius * 1.8 / farthest, step / 159.0)
			var eye := _beside(goal, J2035, [0.48, 0.64, 0.6], distance)
			var started := Time.get_ticks_usec()
			view.place(eye, J2035, SKY, PIXEL_RAD)
			placing_ms.append((Time.get_ticks_usec() - started) / 1000.0)
			var now: Dictionary = view.stats()
			for key in most:
				most[key] = maxi(most[key], now[key])
	placing_ms.sort()
	most["placing_ms_median"] = placing_ms[placing_ms.size() / 2]
	most["placing_ms_p95"] = placing_ms[int(placing_ms.size() * 0.95)]
	most["placing_ms_slowest"] = placing_ms[-1]
	figures["most"] = most
	var chunks := 0
	for id in WfCelestialPopulations.LAYERS:
		chunks += int(WfCelestialPopulations.LAYERS[id]["chunks"])
	_expect(most["drawn"] <= WfCelestialView.MAX_BODIES and most["drawn"] < view.stats()["catalogue"], "never the whole catalogue (%d of %d)" % [most["drawn"], view.stats()["catalogue"]])
	_expect(most["slots"] <= WfCelestialView.MAX_BODIES * 2, "bodies reuse their nodes (%d)" % most["slots"])
	_expect(most["maps"] <= WfCelestialView.MAX_MAPS, "at most %d maps are held (%d)" % [WfCelestialView.MAX_MAPS, most["maps"]])
	_expect(most["map_bytes"] <= 40_000_000, "the maps held stay under 40 MB (%d)" % most["map_bytes"])
	_expect(most["members_held"] <= chunks * WfCelestialPopulations.MEMBERS_PER_CHUNK, "the samples have a fixed size (%d)" % most["members_held"])
	var before: int = view.stats()["evaluations"]
	for again in 30:
		view.place(_beside("EROS", J2035, [0.48, 0.64, 0.6], 60000.0 - again), J2035, SKY, PIXEL_RAD)
	_expect(view.stats()["evaluations"] == before, "a still date works out no place twice")
	var least_moving := 999
	for day in 30:
		var started_at: int = view.stats()["evaluations"]
		var jd: float = J2035 + 1.0 + day * 0.01
		view.place(_beside("JUPITER", jd, [0.48, 0.64, 0.6], 6.0e8), jd, SKY, PIXEL_RAD)
		least_moving = mini(least_moving, view.stats()["evaluations"] - started_at)
	figures["bodies_worked_out_per_moving_frame"] = least_moving
	_expect(least_moving < 40, "a running date works out only what is near or due (%d of 61)" % least_moving)

func _truth() -> void:
	view.place(PackedFloat64Array([0.0, -100.0 * WfSolarCatalogue.AU_M, 60.0 * WfSolarCatalogue.AU_M]), J2035, SKY, PIXEL_RAD)
	for id in view.populations.shown:
		_expect(view.populations.shown[id]["evidence"] in ["SAMPLE_STATISTICS", "INFERRED"] and not view.shown.has(id), "%s is shown as a sample" % id)
	_expect(view.populations.shown.has("KUIPER_BELT"), "the Kuiper Belt shows from 117 AU")
	_expect(view.landmarks.has("NEPTUNE") and not view.shown.has("NEPTUNE"), "from there Neptune is marked, not drawn brighter than it is")
	_expect(not WfCelestialLooks.radius("ERIS", view.states.catalogue.bodies["ERIS"])["measured"], "a radius the catalogue leaves open is marked as an estimate")
	for id in view.shown:
		_expect(view.shown[id]["enlarged"] == (view.shown[id]["radius_px"] < WfCelestialView.DISC_ALL_PX), "%s says whether it is drawn larger than it is" % id)
	for id in view.states.catalogue.bodies:
		if view.states.catalogue.bodies[id]["kind"] != "barycentre":
			_expect(WfCelestialLooks.LOOKS.has(id), "%s has a look" % id)
			_expect(WfCelestialLooks.map_path(id) == "" or ResourceLoader.exists(WfCelestialLooks.map_path(id)), "%s has its map" % id)
