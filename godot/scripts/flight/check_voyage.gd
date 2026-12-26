extends SceneTree
## Headless check of the voyage (#202), without the ship model: godot --headless --path godot --script res://scripts/flight/check_voyage.gd
##   -- [--only=<part>,...]   parts: tracks, departure, ends, matrix, tour, warp, hands, mishap, store, reload, pace
## Prints one WF_GODOT_VOYAGE line. Encounters are measured against the catalogue itself, not against the tracks the flight uses.

const TRACK_ERROR_M := 200.0
const FLIP_RATE_DEG_S := 0.601
const MORE_THAN_ANY_LEG_S := 5.0 * 365.25 * 86400.0
const ESTIMATE_SHARE := 0.05
const MOST_SECONDS_FROM_GRID := 1.0

var fails := []
var notes := {}
var scenario := {}
var catalogue: WfSolarCatalogue
var share := [0, 1]                    # --share=<which>/<of>: a part's cases split over several runs

func _init() -> void:
	scenario = WfVoyage.load_voyage()
	catalogue = WfSolarCatalogue.from_file()
	var parts := ["tracks", "departure", "ends", "matrix", "tour", "warp", "hands", "mishap", "store", "reload", "pace"]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			parts = Array(a.substr(7).split(","))
		if a.begins_with("--share="):
			share = Array(a.substr(8).split("/")).map(func(x): return int(x))
	expect(not scenario.is_empty() and catalogue.ok, "the scenario and the catalogue load")
	for part in parts if fails.is_empty() else []:
		var began := Time.get_ticks_msec()
		call("_" + part)
		notes[part + "_s"] = snappedf((Time.get_ticks_msec() - began) / 1000.0, 0.1)
	print("WF_GODOT_VOYAGE ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "parts": parts, "fails": fails, "notes": notes}))
	quit(0 if fails.is_empty() else 1)

func expect(held: bool, what: String) -> bool:
	if not held and not what in fails:
		fails.append(what)
	return held

func fresh() -> WfVoyage:
	return WfVoyage.new().setup_with(scenario, catalogue)

func _mine(cases: Array) -> Array:
	return range(cases.size()).filter(func(i): return i % int(share[1]) == int(share[0])).map(func(i): return cases[i])

static func apart(a, b, from := 0) -> float:
	return sqrt(pow(float(a[from]) - float(b[from]), 2) + pow(float(a[from + 1]) - float(b[from + 1]), 2) + pow(float(a[from + 2]) - float(b[from + 2]), 2))

# ------------------------------------------------------------------------------------------------------------------------------- the pieces

func _tracks() -> void:
	var tracks := fresh().tracks
	var worst := {}
	for id in scenario["gm_m3_s2"]:
		if id == "SUN":
			continue
		for k in 60:
			var t := 137.31 * 86400.0 * k + 4321.0
			var got := tracks.state(id, t)
			var off := apart(got, catalogue.heliocentric(id, tracks.jd(t))["position_m"])
			worst[id] = maxf(worst.get(id, 0.0), off)
			var before := tracks.state(id, t - 30.0)
			var after := tracks.state(id, t + 30.0)
			for i in 3:
				expect(absf((after[i] - before[i]) / 60.0 - got[3 + i]) < 0.05, "%s: its speed is the slope of its place" % id)
	notes["track_error_m"] = worst
	for id in worst:
		expect(worst[id] < TRACK_ERROR_M, "%s: the track leaves the catalogue by %.0f m" % [id, worst[id]])

## A leg flown knot by knot, watched the whole way.
func fly(v: WfVoyage, id: String) -> Dictionary:
	var began := v.t
	var plan := v.estimate(id)
	var said := v.command_helm("go", id)
	if not expect(v.target == id, "%s accepts a course (%s)" % [id, said]):
		return {}
	var full := v.s[6]
	var record := {"estimate_days": plan["days"], "phases": [], "peak_km_s": 0.0, "nearest_sun_au": INF, "nearest": ["", INF], "turn_deg_s": 0.0, "throttle_full_s": 0.0}
	var bow := v.bow(v.t)
	var bow_t := v.t
	while v.phase != "PORT" and v.phase != "LOST" and v.t - began < MORE_THAN_ANY_LEG_S:
		var was_off := v.last_thrust == 0.0
		v.step()
		if record["phases"].is_empty() or record["phases"][-1] != v.phase:
			record["phases"].append(v.phase)
		if v.last_thrust > 0.0 and was_off:
			_watch_ignition(v, id)
		for part in 8:
			var at := lerpf(v.prev_t, v.t, (part + 1) / 8.0)
			var now := v.bow(at)
			if at - bow_t > 0.5:
				record["turn_deg_s"] = maxf(record["turn_deg_s"], rad_to_deg(WfVoyage._angle(bow, now)) / (at - bow_t))
			bow = now
			bow_t = at
		record["peak_km_s"] = maxf(record["peak_km_s"], WfVoyage._length3(v.s[3], v.s[4], v.s[5]) / 1000.0)
		record["nearest_sun_au"] = minf(record["nearest_sun_au"], WfVoyage._length3(v.s[0], v.s[1], v.s[2]) / WfSolarCatalogue.AU_M)
		_watch_neighbours(v, record)
	record["days"] = (v.t - began) / 86400.0
	record["propellant_t"] = (full - v.s[6]) / 1000.0
	if not expect(v.phase == "PORT" and v.port == id, "%s: the ship arrives (it is %s after %.0f days)" % [id, v.phase, record["days"]]):
		return record
	record["arrival"] = _arrival(v, id)
	expect(record["turn_deg_s"] < FLIP_RATE_DEG_S, "%s: the ship never turns faster than its flip rate (%.2f deg/s)" % [id, record["turn_deg_s"]])
	expect(absf(record["days"] - record["estimate_days"]) < ESTIMATE_SHARE * record["days"] + 2.0, "%s: arrives when it said (%.1f, not %.1f days)" % [id, record["days"], record["estimate_days"]])
	record["phases"] = " ".join(record["phases"])
	return record

func _watch_ignition(v: WfVoyage, id: String) -> void:
	var yard := v.yard_state(v.prev_t)
	var berth := PackedFloat64Array([yard[0] - v.prev_s[0], yard[1] - v.prev_s[1], yard[2] - v.prev_s[2]])
	var far := WfVoyage._length3(berth[0], berth[1], berth[2])
	expect(far >= float(scenario["yard"]["standoff_m"]) - 1.0, "%s: the engine lit %.0f km from the Yard" % [id, far / 1000.0])
	if far < 1e9 and v.phase == "BURN":
		var astern := PackedFloat64Array([-v.last_dir[0], -v.last_dir[1], -v.last_dir[2]])
		var off := rad_to_deg(WfVoyage._angle(astern, berth))
		notes["least_plume_angle_to_yard_deg"] = minf(notes.get("least_plume_angle_to_yard_deg", INF), off)
		expect(off > float(scenario["guidance"]["plume_half_angle_deg"]) - 3.0, "%s: the exhaust stood %.0f deg from the Yard" % [id, off])

func _watch_neighbours(v: WfVoyage, record: Dictionary) -> void:
	var starts := v.bodies_at_step_start()
	for id in starts:
		var from: PackedFloat64Array = starts[id]
		var to := v.tracks.state(id, v.t)
		var a := PackedFloat64Array([v.prev_s[0] - from[0], v.prev_s[1] - from[1], v.prev_s[2] - from[2]])
		var b := PackedFloat64Array([v.s[0] - to[0], v.s[1] - to[1], v.s[2] - to[2]])
		var radii := WfVoyage._closest_on_line(a, b) / v._radius_m(id)
		if radii < record["nearest"][1]:
			record["nearest"] = [id, radii]

func _arrival(v: WfVoyage, id: String) -> Dictionary:
	var d: Dictionary = scenario["destinations"].filter(func(x): return x["id"] == id)[0]
	var out := {"date": v.date_text()}
	var at := v.t_arrive
	var there := v.destination_place(id, at)
	if d["kind"] != "POINT":
		var truth: PackedFloat64Array = catalogue.heliocentric(d["body"], v.tracks.jd(at))["position_m"]
		out["body_off_catalogue_m"] = apart(there, truth)
		expect(out["body_off_catalogue_m"] < TRACK_ERROR_M, "%s stands where the catalogue has it" % id)
	var far := apart(v.arrival_s, there)
	out["distance_km"] = far / 1000.0
	expect(absf(far - float(d["radius_m"])) < 100.0, "%s: arrives %.3f km from the body, not %.0f" % [id, far / 1000.0, float(d["radius_m"]) / 1000.0])
	var speed := apart(v.arrival_s, there, 3)
	var wanted := sqrt(float(scenario["gm_m3_s2"][d["body"]]) / float(d["radius_m"])) if d["kind"] == "ORBIT" else 0.0
	out["speed_off_m_s"] = absf(speed - wanted)
	expect(out["speed_off_m_s"] < (1.0 if d["kind"] == "POINT" else 0.1), "%s: arrives at the orbit's speed (%.4f m/s off)" % [id, out["speed_off_m_s"]])
	if d["kind"] == "ORBIT":
		var low := far
		var high := far
		var turn_s := TAU * sqrt(pow(far, 3.0) / float(scenario["gm_m3_s2"][d["body"]]))
		var probe := v.copy() as WfVoyage
		while probe.t < at + minf(2.0 * turn_s, 40.0 * 86400.0):
			probe.step()
			var r := apart(probe.s, probe.destination_place(id, probe.t))
			low = minf(low, r)
			high = maxf(high, r)
		out["orbit_km"] = [low / 1000.0, high / 1000.0]
		expect(low > 0.8 * far and high < 1.25 * far, "%s: the arrival orbit holds (%.0f to %.0f km)" % [id, low / 1000.0, high / 1000.0])
	return out

func _short(record: Dictionary) -> String:
	if not record.has("arrival"):
		return str(record)
	return "%.1f d, %.0f t, %.0f km/s, sun %.2f AU, nearest %s %.1f R, turn %.2f deg/s, off %.4f m/s, %s" % [record["days"], record["propellant_t"], record["peak_km_s"],
		record["nearest_sun_au"], record["nearest"][0], record["nearest"][1], record["turn_deg_s"], record["arrival"]["speed_off_m_s"], record["phases"]]

# ------------------------------------------------------------------------------------------------------------------------------- the voyage

## Out of the berth: nothing but the tugs moves the ship until the Yard is far behind, straight ahead, without a jump.
func _departure() -> void:
	var v := fresh()
	expect(v.phase == "MOORED" and v.command_helm("throttle", 1.0) != "" and v.throttle == 1.0 and not v.thrusting(), "moored, the drive stays off")
	v.advance_to(5000.0)
	v.met = 4000.3
	var here: Array = v.sample()["r"]
	v.command_helm("go", "NEPTUNE")
	expect(apart(here, v.sample()["r"]) < 0.01, "casting off moves nothing")
	var lane := 0.0
	var ahead := 0.0
	var last := -1.0
	var bow := v.bow()
	var at := v.t
	while v.phase in ["MOORED", "TOW"]:
		v.step()
		while at < v.t:
			var rel := v.rel_yard(v.sample(at))
			var gone := PackedFloat64Array([-rel[0], -rel[1], -rel[2]])
			ahead = WfVoyage._dot(gone, bow)
			var beside := sqrt(maxf(0.0, WfVoyage._dot(gone, gone) - ahead * ahead))
			if ahead < 400.0:
				lane = maxf(lane, beside)
			expect(ahead >= last - 0.001, "the ship only moves out of the berth")
			last = ahead
			at += 1.0
	notes["berth_lane_m"] = lane
	notes["tow_s"] = v.t - 4001.0
	expect(lane < 1.5, "the ship leaves the berth %.2f m off its line" % lane)
	expect(v.command_helm("throttle", 0.5).contains("locked") and v.last_thrust == 0.0, "the drive stays locked beside the Yard")
	while v.phase == "CLEAR":
		expect(v.last_thrust == 0.0, "no thrust before the standoff")
		v.step()
	notes["clear_of_the_yard_h"] = (v.t - 4001.0) / 3600.0

func _wait_for(v: WfVoyage, id: String) -> int:
	var days := 0
	while not v.estimate(id)["ok"] and days < 400:
		v.advance_to(v.t + 86400.0)
		v.met = v.t
		days += 1
	return days

## Every destination from the Yard, and home again: what the ship keeps must bring it back.
func _ends() -> void:
	var rows := {}
	for d in _mine(scenario["destinations"].filter(func(x): return x["id"] != "LUNA_YARD")):
		var v := fresh()
		_wait_for(v, d["id"])
		var out := fly(v, d["id"])
		rows[d["id"]] = _short(out)
		if v.phase != "PORT":
			continue
		var wait := _wait_for(v, "LUNA_YARD")
		var back := fly(v, "LUNA_YARD")
		rows[d["id"] + " home"] = _short(back) + (", waited %d d" % wait if wait > 0 else "")
		rows[d["id"] + " left_t"] = snappedf((v.s[6] - v.m_dry) / 1000.0, 1.0)
		expect(v.command_helm("berth").contains("berth") and v.phase == "MOORED" and v.propellant_kg() == 0.0, "the tugs berth and refill the ship")
	notes["ends"] = rows

## The planets on other dates, some behind the Sun: a course is flown, or refused with the day it opens.
func _matrix() -> void:
	var flown := 0
	var refused := []
	var cases := []
	for days in [97.0, 411.0, 1203.0, 3650.0, 7700.0]:
		for id in ["MERCURY", "VENUS", "MARS", "JUPITER", "SATURN", "NEPTUNE", "ARROKOTH"]:
			cases.append([days, id])
	for case in _mine(cases):
		var days: float = case[0]
		var id: String = case[1]
		var v := fresh()
		v.advance_to(days * 86400.0)
		v.met = v.t
		var plan := v.estimate(id)
		if not plan["ok"]:
			refused.append("%s at day %d: %s" % [id, days, plan["why"]])
			var opens: int = plan["why"].get_slice("opens in ", 1).to_int()
			if not expect(opens > 0, "%s at day %d says when the way opens (%s)" % [id, days, plan["why"]]):
				continue
			v.advance_to((days + opens) * 86400.0)
			v.met = v.t
		var record := fly(v, id)
		flown += 1
		expect(float(record.get("nearest_sun_au", 1.0)) > 0.2, "%s at day %d keeps clear of the Sun" % [id, days])
		expect(record["nearest"][1] > 2.5, "%s at day %d keeps clear of %s (%.1f radii)" % [id, days, record["nearest"][0], record["nearest"][1]])
	notes["matrix"] = {"flown": flown, "refused_first": refused}

## Four places in a row without refuelling, then home.
func _tour() -> void:
	var v := fresh()
	var rows := []
	for id in ["MARS", "CERES", "SATURN", "PLUTO", "LUNA_YARD"]:
		while not v.estimate(id)["ok"] and v.t < 3.0e8:
			v.advance_to(v.t + 5.0 * 86400.0)
			v.met = v.t
		rows.append("%s %s" % [id, _short(fly(v, id))])
		if v.phase != "PORT":
			break
	notes["tour"] = rows
	notes["tour_left_t"] = (v.s[6] - v.m_dry) / 1000.0

## The same commands at different warps, and in one go, give the same bits; a command moves nothing that is shown.
func _warp() -> void:
	var commands := [[3000.0, "go", "MARS"], [1.2e5, "guide", null], [2.0e5, "yaw", 1.0], [2.0e5 + 40.0, "throttle", 0.5], [2.4e5, "guide", null], [3.0e5, "go", "JUPITER"]]
	var ends := 6.0e5
	var hashes := []
	var jump := 0.0
	for warp in [10000.0, 100000.0, 1000000.0]:
		var v := fresh()
		v.warp_i = v.warps().find(warp)
		var applied := []
		var next := 0
		while v.t < ends:
			while next < commands.size() and v.met >= commands[next][0]:
				var before: Array = v.sample()["r"]
				v.command_helm(commands[next][1], commands[next][2])
				jump = maxf(jump, apart(before, v.sample()["r"]))
				expect(v.t - v.met < MOST_SECONDS_FROM_GRID, "a command acts within a second")
				applied.append([v.t, commands[next][1], commands[next][2]])
				next += 1
			v.tick(1.0 / 60.0)
		var again := fresh()
		for c in applied:
			again.advance_to(c[0])
			again.met = c[0]
			again.command_helm(c[1], c[2])
		again.advance_to(v.t)
		hashes.append([warp, v.state_hash(), again.state_hash(), v.phase])
		expect(again.state_hash() == v.state_hash() and again.t == v.t, "warp %d: the same commands in one go give the same flight" % warp)
	notes["warp"] = {"hashes": hashes, "command_jump_m": jump}
	expect(jump < 0.02, "a command moved the ship shown by %.4f m" % jump)
	var v := fresh()
	v.command_helm("go", "MARS")
	v.warp_i = v.warps().size() - 1
	v.command_helm("pause")
	var held := v.state_hash()
	for i in 200:
		v.tick(1.0 / 60.0)
	expect(v.state_hash() == held and v.met == 0.0, "paused, nothing moves")
	v.command_helm("pause")
	var guard := 0
	while v.phase != "PORT" and guard < 100000:
		v.tick(1.0 / 60.0)
		guard += 1
	expect(v.phase == "PORT" and v.warp() == 1.0 and absf(v.met - v.t_arrive) < 1.0, "the arrival brings time back to 1x at the arrival")

## Steering by hand, badly, then handing back: the guidance still arrives; so does a change of mind and a return under way.
func _hands() -> void:
	var v := fresh()
	v.command_helm("go", "MARS")
	while v.phase != "BURN":
		v.step()
	v.advance_to(v.t + 30000.0)
	v.met = v.t
	for i in 9:
		v.command_helm("yaw", 1.0)
		v.advance_to(v.t + 60.0)
		v.met = v.t
	v.command_helm("throttle", 1.0)
	v.advance_to(v.t + 40000.0)
	v.met = v.t
	expect(v.mode == "HAND" and v.thrusting(), "the pilot has the controls")
	var astray := v.copy() as WfVoyage
	v.command_helm("guide")
	expect(v.mode == "GUIDE", "guidance takes over again")
	notes["after_hands"] = _short(fly(v, "MARS"))
	astray.command_helm("throttle", 0.0)
	notes["home_from_nowhere"] = _short(fly(astray, "LUNA_YARD"))
	var turned := fresh()
	turned.command_helm("go", "NEPTUNE")
	while turned.phase != "BRAKE":
		turned.step()
	turned.advance_to(turned.t + 5.0 * 86400.0)
	turned.met = turned.t
	notes["home_while_braking_for_neptune"] = _short(fly(turned, "LUNA_YARD"))

func _mishap() -> void:
	var v := fresh()
	fly(v, "MARS")
	var left := v.t_arrive
	v.met = v.t
	v.command_helm("throttle", 0.0)
	var mars := v.tracks.state("MARS", v.t)
	v.turn_to = WfVoyage._unit3(PackedFloat64Array([mars[0] - v.s[0], mars[1] - v.s[1], mars[2] - v.s[2]]))
	for i in 3:
		v.s[3 + i] = mars[3 + i]
	v.command_helm("throttle", 1.0)
	v.warp_i = 4
	for i in 600:
		v.tick(1.0 / 60.0)
	expect(v.phase == "LOST" and v.hit == "MARS" and v.warp() == 1.0, "flying into Mars ends the flight (%s)" % v.phase)
	v.command_helm("back")
	expect(v.phase == "PORT" and v.port == "MARS" and v.t == left, "back in the Mars orbit as it was left")
	var dry := fresh()
	fly(dry, "JUPITER")
	dry.met = dry.t
	dry.command_helm("throttle", 1.0)
	while dry.s[6] - dry.mdot * 7200.0 > dry.m_dry and dry.t < 1e9:
		dry.advance_to(dry.t + 3600.0)
	dry.advance_to(dry.t + 1e5)
	dry.met = dry.t
	expect(dry.s[6] >= dry.m_dry and dry.last_thrust == 0.0, "the drive stops when the tanks are empty")
	expect(not dry.estimate("LUNA_YARD")["ok"], "without propellant no course is offered")
	dry.command_helm("back")
	expect(dry.port == "JUPITER" and dry.estimate("LUNA_YARD")["ok"], "back at Jupiter there is a way home")

## Saved and restored through JSON in every phase, the flight goes on bit for bit.
func _store() -> void:
	var v := fresh()
	v.advance_to(1000.0)
	v.met = 700.0
	v.command_helm("go", "MARS")
	var seen := []
	var kept := []
	while v.phase != "PORT":
		if not v.phase in seen:
			seen.append(v.phase)
			v.step()
			v.met = lerpf(v.prev_t, v.t, 0.4)
			var back := fresh()
			expect(back.restore(JSON.parse_string(JSON.stringify(v.save(), "", true, true))), "%s: restores" % v.phase)
			expect(v.bow() == back.bow() and v.sample() == back.sample(), "%s: the restored ship is shown where it was" % v.phase)
			kept.append([v.phase, back])
		v.step()
	for pair in kept:
		pair[1].advance_to(v.t)
		expect(pair[1].state_hash() == v.state_hash() and pair[1].bow(v.t) == v.bow(v.t), "%s: the restored flight ends the same" % pair[0])
	notes["restored_in"] = " ".join(seen)
	notes["store_bytes"] = JSON.stringify(v.save()).length()
	expect(not fresh().restore({"source": "older"}), "a store of another scenario is refused")

## A command given right after a reload flies the same metres as without the reload, and the same story told twice ends in the same bits.
func _reload() -> void:
	var worst_m := 0.0
	for command in [["throttle", 0.0], ["yaw", 1.0], ["go", "JUPITER"]]:
		var ends := []
		for told_again in 2:
			var stayed := fresh()
			fly(stayed, "MARS")
			stayed.advance_to(stayed.t + 5000.0)
			stayed.met = lerpf(stayed.prev_t, stayed.t, 0.6)
			var reloaded := fresh()
			reloaded.restore(JSON.parse_string(JSON.stringify(stayed.save(), "", true, true)))
			for v in [stayed, reloaded]:
				v.command_helm(command[0], command[1])
			worst_m = maxf(worst_m, apart(stayed.s, reloaded.s))
			for v in [stayed, reloaded]:
				v.advance_to(v.t + 5.0 * 86400.0)
				ends.append(v.state_hash())
			worst_m = maxf(worst_m, apart(stayed.s, reloaded.s))
		expect(ends.count(ends[0]) == ends.size(), "%s right after a reload in the Mars port flies as without it" % command[0])
	notes["reload_error_m"] = worst_m
	expect(worst_m == 0.0, "a reload before a command moves the ship by %.1f m" % worst_m)

const FRAME_S := 1.0 / 60.0
const SHORTEST_ORBIT_SHOWN_S := 20.0

## At the fastest clock an orbit, a turn and an arrival can still be followed, and waiting for a way to open ends on its day.
func _pace() -> void:
	var v := fresh()
	_expect_orbits_to_last(v, "the Yard")
	v.command_helm("go", "MARS")
	var shown_s := {}
	var largest_growth := 0.0
	var seen := 0.0
	while v.phase != "PORT":
		v.warp_i = v.warps().size() - 1
		v.tick(FRAME_S)
		shown_s[v.phase] = shown_s.get(v.phase, 0.0) + FRAME_S
		if v.phase == "BRAKE" and seen > 0.0 and v.target_seen_rad() > 0.01:
			largest_growth = maxf(largest_growth, v.target_seen_rad() / seen)
		seen = v.target_seen_rad()
	notes["shown_s"] = shown_s
	notes["largest_growth_per_frame"] = largest_growth
	expect(shown_s["FLIP"] > 8.0, "the ship is seen to turn round (%.1f s)" % shown_s["FLIP"])
	expect(shown_s["BRAKE"] > 10.0, "Mars is seen to grow (%.1f s)" % shown_s["BRAKE"])
	expect(largest_growth < 1.05, "Mars does not appear in one step (%.2f)" % largest_growth)
	_expect_orbits_to_last(v, "Mars")
	var hurried := fresh()
	hurried.command_helm("go", "MARS")
	while hurried.phase != "FLIP":
		hurried.warp_i = 5
		hurried.tick(FRAME_S)
	expect(hurried.warp() < 100.0, "the clock slows for the turn")
	hurried.command_helm("warp", hurried.warp_i + 1)
	expect(hurried.warp() > 1000.0, "asking for more speed skips the slow turn")
	var early := fresh()
	early.command_helm("wait", 12)
	var ticks := 0
	while early.waiting() and ticks < 10000:
		early.tick(FRAME_S)
		ticks += 1
	notes["waited_s"] = ticks * FRAME_S
	expect(absf(early.met - 12.0 * 86400.0) < 1.0 and early.warp() == 1.0 and early.phase == "MOORED", "waiting ends on the day asked for")

func _expect_orbits_to_last(v: WfVoyage, where: String) -> void:
	v.warp_i = 0
	v.command_helm("warp", v.warps().size() - 1)
	for i in 30:
		v.tick(FRAME_S)
	var id := v._neighbour_id()
	var here := v.sample()
	var body := v.body_place(id, float(here["t"]))
	var away := PackedFloat64Array([here["r"][0] - body[0], here["r"][1] - body[1], here["r"][2] - body[2]])
	var past := PackedFloat64Array([here["v"][0] - body[3], here["v"][1] - body[4], here["v"][2] - body[5]])
	var orbit_s := TAU * WfVoyage._length3(away[0], away[1], away[2]) / WfVoyage._length3(past[0], past[1], past[2])
	notes["orbit_shown_s_" + id] = orbit_s / v.warp()
	expect(orbit_s / v.warp() >= SHORTEST_ORBIT_SHOWN_S, "one turn round %s takes %.1f s" % [where, orbit_s / v.warp()])
	expect(orbit_s / v.warp() < 2.0 * SHORTEST_ORBIT_SHOWN_S, "the clock still runs fast at %s" % where)
	v.warp_i = 0
