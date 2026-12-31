class_name WfFlightCheck
extends Node
## WF-9 (#93) headless check (res://scenes/helm.tscn -- --training --check-flight): fly while exploring. Lives on the tree root (the scene changes
## under it); prints one WF_GODOT_FLIGHT line and quits.
##  A. The runtime flight replays the #88 headless flight: every scenario checkpoint (daily, arrival, end) within 1 m.
##  B. Warp leaves the physics unchanged: the same commands at warps 1x..100,000x in 60 Hz ticks give the bitwise state of one call.
##  C. The visitor's flight, by the helm's touch buttons (and one desktop key): depart the Earth parking orbit, warp, change throttle
##     and course in burn 1 (off the plan), hand the burns to guidance, walk away (helm -> walk) while Mars approaches, come back to
##     the helm, then after arrival go outside (EVA allowed only with the engines safe; refused while thrusting) and see Mars from the
##     hull, and come back again. On every return the mission time and the state equal an independent copy flown with the same commands
##     (bitwise), and the time moved at 1x while the visitor was away from the helm.
##  D. Reload: the flight saved as the page stores it (full-precision JSON) resumes bit for bit.
##  E. Distance test (Jupiter, 40 AU, 324 AU, 4.24 ly): the test marker 400 m ahead stays within 1 mm of its analytic path and never
##     jumps more than 1 mm between frames, while the naive float32 frame is off by metres at 4.24 ly; the ship never moves.
##  F. Cost: physics steps per tick, microseconds per step and per tick at 100,000x on this machine (relative numbers: SW/headless).

const WARP_MAX_I := 5
const TICKS_UNTIL_THE_SWITCH := 4.0
const COMMAND_JUMP_LIMIT_M := 0.01
var fails: Array = []
var notes := {}
var t0 := 0
var model: WfFlightModel = null
var tick_us: Array = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	t0 = Time.get_ticks_msec()
	_run()

func _run() -> void:
	model = WfSession.flight
	if model == null or not model.ok:
		fail("no flight scenario")
		return _end()
	_replay_vs_88()
	_warp_invariance()
	var h = await _scene("helm")
	if h == null:
		return _end()
	model.reset()
	model.warp_i = 0
	var plan: Dictionary = model.plan
	var t_ign := float(plan["t_ign"])
	var t_b1 := t_ign + float(plan["tau1"])
	var t_arr := float(plan["t_arr"])
	notes["phase_start"] = model.phase_name()
	if model.dist_to("EARTH") > 4.0e8 or model.thrusting():
		fail("the flight does not start in the Earth parking orbit (%s, Earth %.0f km)" % [model.phase_name(), model.dist_to("EARTH") / 1e3])
	# ---- C1: warp by the touch buttons to the burn
	for i in WARP_MAX_I:
		if not await press(h, "helm.warp_up"):
			return _end()
	if model.warp() != 100000.0:
		fail("Warp + x5 set %sx, not 100,000x" % model.warp())
	var waited := await _until(func(): return model.met >= t_ign + 3600.0, 60.0)
	notes["to_burn_1_wall_s"] = waited
	if not model.thrusting():
		fail("burn 1 is not thrusting an hour after ignition (%s)" % model.phase_name())
	# EVA is refused while the engine thrusts
	await press(h, "helm.outside")
	await _ticks(20)
	if WfSession.perspective != "helm":
		fail("the helm let the visitor outside while the engine thrusts")
	notes["eva_hold"] = h.message
	# ---- C2: throttle and course in burn 1 (two taps down, two taps left), then one desktop key down
	await press(h, "helm.warp_down")
	await press(h, "helm.warp_down")                       # 1,000x: the commands land within the burn
	for i in 2:
		await press(h, "helm.throttle_down")
		await press(h, "helm.yaw_left")
	await key("helm.throttle_down")
	notes["helm_after_change"] = {"throttle": model.throttle, "yaw_deg": model.yaw_deg, "deviated": model.deviated}
	if absf(model.throttle - 0.7) > 1e-9 or model.yaw_deg != 2.0 or not model.deviated:
		fail("throttle/course did not change as pressed (throttle %.2f, yaw %.1f)" % [model.throttle, model.yaw_deg])
	for i in 2:
		await press(h, "helm.warp_up")
	await _until(func(): return model.met >= t_b1 + 1800.0, 60.0)
	var off_b1: Array = model.off_nominal()
	notes["off_nominal_after_burn_1_km"] = off_b1[0] / 1e3
	if off_b1[0] < 1e5:
		fail("the throttle/course change did not move the ship off the plan (%.1f km)" % (off_b1[0] / 1e3))
	await press(h, "helm.guide")
	if model.mode != "GUIDE":
		fail("Guide did not hand the burns to guidance (%s)" % model.mode)
	# ---- C3: walk away (Inside), with the copy that must match on return
	var mars_leave := model.dist_to("MARS")
	var ref := model.copy()
	var met_leave := model.met
	var ticks_leave := Engine.get_physics_frames()
	await press(h, "helm.inside")
	var w = await _scene("interior", h)
	if w == null:
		return _end()
	await _ticks(240)
	var mars_walk := model.dist_to("MARS")
	notes["walk"] = {"mars_leave_km": mars_leave / 1e3, "mars_after_4s_km": mars_walk / 1e3, "line": WfSession.flight_line()}
	if not (mars_walk < mars_leave):
		fail("Mars did not come closer while the visitor walked (%.0f -> %.0f km)" % [mars_leave / 1e3, mars_walk / 1e3])
	if not w.hud_status.text.contains("Flight T+"):
		fail("the walk does not show the flight line")
	# back to the helm by its touch button
	if not await press_any(w, "exc.helm"):
		return _end()
	h = await _scene("helm", w)
	if h == null:
		return _end()
	_compare(ref, met_leave, ticks_leave, "walk")
	# ---- C4: let it arrive, then outside: Mars from the hull
	for i in WARP_MAX_I:
		await press(h, "helm.warp_up")
	await _until(func(): return model.mode == "ORBIT", 120.0)
	await _ticks(10)
	var arr := _arrival()
	notes["arrival"] = arr
	if float(arr["pos_err_m"]) > 1000.0 or float(arr["vel_err_m_s"]) > 1.0:
		fail("guidance arrived %.1f m, %.3f m/s from the arrival point" % [arr["pos_err_m"], arr["vel_err_m_s"]])
	if model.thrusting():
		fail("the engine still thrusts in the Mars orbit")
	if model.warp() != 1.0:
		fail("the arrival did not bring the time warp back to 1x (%sx)" % model.warp())
	await press(h, "helm.warp_up")
	await press(h, "helm.warp_up")                         # 100x in the Mars orbit
	ref = model.copy()
	met_leave = model.met
	ticks_leave = Engine.get_physics_frames()
	await press(h, "helm.outside")
	var ops = await _scene("exterior", h)
	if ops == null:
		return _end()
	await _ticks(60)
	ops.opening.skip()
	await _ticks(2)
	if ops.solar == null or not ops.solar.shown.has("MARS"):
		fail("outside, the solar view is missing")
	else:
		var m: Dictionary = ops.solar.shown["MARS"]
		notes["eva_mars"] = {"dist_km": float(m["dist_m"]) / 1e3, "ang_deg": rad_to_deg(float(m["ang_rad"])),
			"drawn_m": (ops.solar.get_node("Body_MARS") as Node3D).scale.x}
		if float(m["ang_rad"]) < deg_to_rad(5.0):
			fail("Mars is not a large disc from the hull in the 20,000 km orbit (%.2f deg)" % rad_to_deg(float(m["ang_rad"])))
	if not await press_any(ops, "evaops.helm"):
		return _end()
	h = await _scene("helm", ops)
	if h == null:
		return _end()
	_compare(ref, met_leave, ticks_leave, "spacewalk")
	notes["switches"] = WfSession.switches.duplicate()
	# ---- D: reload
	_reload()
	# ---- E: distance test, four places, 300 frames each, by the More menu button
	await _distance(h)
	# ---- F: cost at 100,000x from a fresh flight in the burn (the most expensive steps: thrust and four gravity sources)
	model.reset()
	model.warp_i = WARP_MAX_I
	tick_us.clear()
	var lag0 := model.lag_ticks
	var steps0 := model.steps_total
	for i in 300:
		var a := Time.get_ticks_usec()
		await get_tree().physics_frame
		tick_us.append(Time.get_ticks_usec() - a)
	notes["cost_100000x"] = {"steps_per_tick": float(model.steps_total - steps0) / 300.0, "step_us": snappedf(model.step_us, 0.1),
		"lag_ticks": model.lag_ticks - lag0, "tick_wall_us_median": _median(tick_us), "fps_scene": h.fps,
		"evidence": "SW (headless container CPU; relative only)"}
	_end()

# --------------------------------------------------------------------------------------------------------------------------- parts
func _replay_vs_88() -> void:
	var m := WfFlightModel.new().setup(model.sc)
	var worst := 0.0
	var rows := []
	for cp in model.sc["checkpoints"]:
		var tt := float(cp["t_s"])
		m.advance_to(tt)
		if m.t != tt:
			fail("the grid does not reach checkpoint %.0f s" % tt)
			continue
		var e := 0.0
		for i in 3:
			e += pow(m.s[i] - float(cp["r"][i]), 2)
		worst = maxf(worst, sqrt(e))
		rows.append([tt, snappedf(sqrt(e), 1e-5), snappedf(m.s[6] - float(cp["m_kg"]), 1e-6)])
	notes["replay_vs_88"] = {"worst_m": worst, "rows": rows, "state_hash_88": model.sc["source"]["state_hash"], "steps": m.steps_total,
		"step_us": snappedf(m.step_us, 0.1)}
	if worst > 1.0:
		fail("the runtime flight departs from #88 by %.3f m" % worst)

## The same commands, issued as the visitor would (as soon as the flight reaches their time) while 60 Hz ticks run at a warp profile,
## then replayed in one call at the times they acted from: the state must be bitwise the same. Done for three warp profiles. Each
## command must act within a second of mission time and leave the ship shown where it was.
func _warp_invariance() -> void:
	var t_ign := float(model.plan["t_ign"])
	var cmds := [[t_ign + 7200.0, "throttle", 0.6], [t_ign + 7230.0, "yaw", 2.0], [t_ign + 30000.0, "guide", null]]
	var end := t_ign + 40000.0
	var out := {}
	var jump_m := 0.0
	var delay_s := 0.0
	for w in [[1.0, 3.0], [1000.0, 2.0], [100000.0, 1.0]]:       # [warp, wall seconds at that warp], then 100,000x to the end
		var b := WfFlightModel.new().setup(model.sc)
		b.met = t_ign + 7199.0 if w[0] == 1.0 else 0.0           # 1x from just before the first command (1x from the epoch is 6 h)
		b.advance_to(b.met)
		b.warp_i = WfFlightModel.WARPS.find(w[0])
		var left: float = w[1]
		var applied := []
		var ci := 0
		var ticks := 0
		while b.t < end and ticks < 400000:
			while ci < cmds.size() and b.met >= cmds[ci][0]:
				var before: Array = b.sample()["r"]
				b.command_helm(cmds[ci][1], cmds[ci][2])
				var after: Array = b.sample()["r"]
				for k in 3:
					jump_m = maxf(jump_m, absf(float(after[k]) - float(before[k])))
				delay_s = maxf(delay_s, b.t - b.met)
				applied.append([b.t, cmds[ci][1], cmds[ci][2]])
				ci += 1
			b.tick(1.0 / 60.0)
			ticks += 1
			left -= 1.0 / 60.0
			if left <= 0.0 and b.warp_i != WfFlightModel.WARPS.size() - 1:
				b.warp_i = WfFlightModel.WARPS.size() - 1
		var a := WfFlightModel.new().setup(model.sc)
		for c in applied:
			a.advance_to(c[0])
			a.met = c[0]
			a.command_helm(c[1], c[2])
		a.advance_to(b.t)
		out[str(w[0])] = {"ticks": ticks, "applied_at": applied.map(func(c): return c[0]), "hash": b.state_hash(), "one_call": a.state_hash()}
		if a.state_hash() != b.state_hash() or applied.size() != cmds.size():
			fail("warp %sx: the ticked flight differs from the same commands in one call" % w[0])
	out["command_jump_m"] = jump_m
	out["command_delay_s"] = delay_s
	if jump_m > COMMAND_JUMP_LIMIT_M or delay_s > WfFlightModel.COMMAND_GRID_S:
		fail("a helm command moved the ship shown by %.4f m or acted %.1f s late" % [jump_m, delay_s])
	notes["warp_invariance"] = out

func _compare(ref: WfFlightModel, met_leave: float, ticks_leave: int, where: String) -> void:
	ref.advance_to(model.t)
	var same := ref.state_hash() == model.state_hash() and ref.t == model.t
	var ticks := Engine.get_physics_frames() - ticks_leave
	var expect := met_leave + ticks / 60.0
	if model.warp() != 1.0:
		fail("back from the %s, time still runs at %sx" % [where, model.warp()])
	notes["return_from_" + where] = {"met_left_s": met_leave, "met_back_s": model.met, "ticks_away": ticks, "warp": model.warp(),
		"met_expected_s": expect, "lag_ticks": model.lag_ticks, "hash": model.state_hash(), "ref_hash": ref.state_hash(), "same": same}
	if not same:
		fail("back from the %s, the trajectory differs from the same commands flown without leaving" % where)
	if model.met < met_leave or (model.mode != "ORBIT" and absf(model.met - expect) > TICKS_UNTIL_THE_SWITCH * ref.warp() / 60.0 + model.h and model.lag_ticks == 0):
		fail("back from the %s, the mission time %.0f s does not match %.0f s (left at %.0f s)" % [where, model.met, expect, met_leave])

func _arrival() -> Dictionary:
	var tg: Dictionary = model.plan["target"]
	# the state at the arrival time: what the guidance aimed for (the flight has moved on into the orbit since)
	var dr := 0.0
	var dv := 0.0
	var s := model.arrival_s if not model.arrival_s.is_empty() else model.s
	for i in 3:
		dr += pow(float(s[i]) - float(tg["r"][i]), 2)
		dv += pow(float(s[3 + i]) - float(tg["v"][i]), 2)
	# the orbit: periapsis from the state relative to Mars
	var mi := WfFlightModel.BODY_NAMES.find("MARS")
	var b := model.body_state(mi, model.t)
	var r := Vector3(model.s[0] - b[0], model.s[1] - b[1], model.s[2] - b[2])
	var v := Vector3(model.s[3] - b[3], model.s[4] - b[4], model.s[5] - b[5])
	var mu := float(model.bodies[mi]["gm"])
	var en := v.length_squared() / 2.0 - mu / r.length()
	var hh := r.cross(v).length()
	var e := sqrt(maxf(0.0, 1.0 + 2.0 * en * hh * hh / (mu * mu)))
	var a := -mu / (2.0 * en) if en < 0.0 else INF
	return {"pos_err_m": sqrt(dr), "vel_err_m_s": sqrt(dv), "periapsis_km": a * (1.0 - e) / 1e3 if en < 0.0 else -1.0, "e": e,
		"propellant_t": model.propellant_kg() / 1e3, "plan_propellant_t": 129.04}

func _reload() -> void:
	var saved := JSON.stringify(model.save(), "", true, true)
	var back := WfFlightModel.new().setup(model.sc)
	var d = JSON.parse_string(saved)
	if not (d is Dictionary and back.restore(d)):
		fail("the saved flight does not restore")
		return
	var same_now := back.state_hash() == model.state_hash()
	var x := model.copy()
	x.advance_to(model.t + 86400.0)
	back.advance_to(model.t + 86400.0)
	notes["reload"] = {"same_now": same_now, "same_after_a_day": back.state_hash() == x.state_hash(), "bytes": saved.length()}
	if not same_now or back.state_hash() != x.state_hash():
		fail("the flight restored from the page store is not the same flight")

func _distance(h) -> void:
	var res := []
	var ship_xf: Transform3D = h.ship.global_transform if h.ship != null else Transform3D.IDENTITY
	for i in WfDistanceTest.CASES.size():
		if not await press_menu(h, "helm.test"):
			return
		await _ticks(300)
		var r: Dictionary = h.test.record() if h.test != null else {}
		r["marker_drawn"] = [snappedf(h.marker.position.x, 0.0001), snappedf(h.marker.position.y, 0.0001), snappedf(h.marker.position.z, 0.0001)]
		res.append(r)
		if r.is_empty() or float(r["max_err_m"]) > 0.001 or float(r["max_jump_m"]) > 0.001:
			fail("distance test %s: the local marker is off by %s m (jump %s m)" % [r.get("case", "?"), r.get("max_err_m", "?"), r.get("max_jump_m", "?")])
		if h.ship != null and not h.ship.global_transform.is_equal_approx(ship_xf):
			fail("distance test %s: the ship moved" % r.get("case", "?"))
	await press_menu(h, "helm.test")                        # back to the flight
	notes["distance"] = res
	if res.size() == 4 and float(res[3]["naive_err_m"]) < 1.0:
		fail("at 4.24 ly the naive float32 frame should be off by metres (%.3f m): the test is not testing" % float(res[3]["naive_err_m"]))
	if h.test != null:
		fail("the distance test did not hand back to the flight")

# ------------------------------------------------------------------------------------------------------------------------- helpers
func _scene(persp: String, old = null):
	for i in 60 * 120:
		await get_tree().physics_frame
		var cs := get_tree().current_scene
		if cs == null or cs == old or WfSession.perspective != persp:
			continue
		if persp == "helm" and cs.has_method("touch_state") and cs.get("model") != null:
			return cs
		if persp == "interior" and cs is WfExcursion and cs.actor != null:
			return cs
		if persp == "exterior" and cs is WfEvaOps and cs.hud != null:
			return cs
	fail("the %s perspective did not open" % persp)
	return null

## A button of the touch controls (action, utility row or More), then pressed.
func press(h, id: String) -> bool:
	return await press_any(h, id)

func press_any(scene, id: String) -> bool:
	var ts: Dictionary = scene.touch_state()
	var all: Array = []
	for k in ["actions", "utility", "menu"]:
		for a in ts.get(k, []):
			all.append(a[0])
	if not id in all:
		fail("no touch button for %s (%s)" % [id, all])
		return false
	WfInput.trigger(id)
	await _ticks(3)
	return true

func press_menu(h, id: String) -> bool:
	var ts: Dictionary = h.touch_state()
	if not id in ts.get("menu", []).map(func(a): return a[0]):
		fail("no More-menu entry for %s" % id)
		return false
	WfInput.trigger(id)
	await _ticks(3)
	return true

func key(id: String) -> void:
	var evs: Array = WfInput.events_of(id).filter(func(d): return str(d.get("t", "")) == "key")
	if evs.is_empty():
		fail("no desktop key is bound to %s" % id)
		return
	notes["key_" + id] = WfInput.describe(evs[0])
	for down in [true, false]:
		var e: InputEventKey = WfInput.to_event(evs[0])
		e.pressed = down
		Input.parse_input_event(e)
		await _ticks(1)
	await _ticks(2)

func _until(cond: Callable, max_s: float) -> float:
	for i in int(max_s * 60.0):
		if cond.call():
			return i / 60.0
		await get_tree().physics_frame
	return -1.0

func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

static func _median(a: Array) -> float:
	if a.is_empty():
		return 0.0
	var b := a.duplicate()
	b.sort()
	return float(b[b.size() / 2])

func fail(s: String) -> void:
	fails.append(s)
	push_warning("FLIGHT check: " + s)

func _end() -> void:
	var out := {"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1), "physics_frames": Engine.get_physics_frames()}
	print("WF_GODOT_FLIGHT " + JSON.stringify(out))
	get_tree().quit(0 if fails.is_empty() else 1)
