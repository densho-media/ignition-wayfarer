extends SceneTree
## Issue #185, run by integrator_bench.py: the runtime flight model (Now) against the one before #185 (Before), in one Godot process.

const TICK_S := 1.0 / 60.0
const HOUR_S := 3600.0
const COMMANDS := [["throttle", 0.6], ["yaw", 2.0], ["pitch", -1.0], ["throttle", 0.85], ["guide", null]]
var out := {}

func _init() -> void:
	var sc := WfFlightModel.load_scenario()
	out["replay_cost"] = _replay_cost(sc)
	out["drift"] = _drift(sc)
	out["tick_cost_100000x"] = _tick_cost(sc)
	out["warp_and_commands"] = _warp_and_commands(sc)
	out["response"] = _response(sc)
	out["guided_arrival"] = {"before": _guided_arrival(BeforeFlightModel.new().setup(sc)), "now": _guided_arrival(WfFlightModel.new().setup(sc))}
	out["reload"] = _reload(sc)
	print("WF_INTEGRATOR_BENCH " + JSON.stringify(out))
	quit()

func _models(sc: Dictionary) -> Dictionary:
	return {"before": BeforeFlightModel.new().setup(sc), "now": WfFlightModel.new().setup(sc)}

func _median(a: Array) -> float:
	var b := a.duplicate()
	b.sort()
	return float(b[b.size() / 2])

func _distance(a, b, at := 0) -> float:
	var q := 0.0
	for i in 3:
		q += pow(float(a[at + i]) - float(b[at + i]), 2)
	return sqrt(q)

func _phase_of(m, tt: float) -> String:
	return str(m.phase_at(tt)["phase"])

func _replay_cost(sc: Dictionary) -> Dictionary:
	var us := {"before": [], "now": []}
	var steps := {}
	for i in 7:
		var ms := _models(sc)
		for k in ms:
			var a := Time.get_ticks_usec()
			ms[k].advance_to(float(ms[k].plan["t_end"]))
			us[k].append(Time.get_ticks_usec() - a)
			steps[k] = ms[k].steps_total
	var r := {}
	for k in us:
		r[k] = {"steps": steps[k], "flight_ms": _median(us[k]) / 1e3, "flight_ms_min_max": [us[k].min() / 1e3, us[k].max() / 1e3], "us_per_step": _median(us[k]) / steps[k]}
	return r

func _drift(sc: Dictionary) -> Dictionary:
	var ms := _models(sc)
	ms["converged"] = BeforeFlightModel.new().setup(sc)
	ms["converged"].h = 15.0
	var worst := {}
	var tt := 0.0
	while tt < float(ms["now"].plan["t_end"]):
		var smp := {}
		for k in ms:
			ms[k].advance_to(tt)
			smp[k] = ms[k].sample(tt)
		var ph := _phase_of(ms["now"], tt)
		for pair in [["now", "before"], ["now", "converged"], ["before", "converged"]]:
			var key := "%s_vs_%s" % pair
			var w: Dictionary = worst.get_or_add(key, {}).get_or_add(ph, {"m": 0.0, "m_s": 0.0, "kg": 0.0, "delta_v_m_s": 0.0, "clock_s": 0.0})
			var a: Dictionary = smp[pair[0]]
			var b: Dictionary = smp[pair[1]]
			w["m"] = maxf(w["m"], _distance(a["r"], b["r"]))
			w["m_s"] = maxf(w["m_s"], _distance(a["v"], b["v"]))
			w["kg"] = maxf(w["kg"], absf(a["m"] - b["m"]))
			w["delta_v_m_s"] = maxf(w["delta_v_m_s"], absf(a["dv"] - b["dv"]))
			w["clock_s"] = maxf(w["clock_s"], absf(a["tau"] - b["tau"]))
		tt += 97.0
	return worst

func _tick_cost(sc: Dictionary) -> Dictionary:
	var r := {}
	var t_ign := float(sc["plan"]["t_ign"])
	for leg in [["burn", t_ign, false, 40], ["coast", 200000.0, false, 200], ["mars_orbit", float(sc["plan"]["t_arr"]) + 60.0, false, 200], ["guided_off_plan", 100000.0, true, 200]]:
		var us := {"before": [], "now": []}
		var steps := {"before": 0, "now": 0}
		var lag := {"before": 0, "now": 0}
		for rep in 3:
			var ms := _models(sc)
			for k in ms:
				var m = ms[k]
				m.advance_to(leg[1])
				m.met = leg[1]
				if leg[2]:
					m.command_helm("throttle", 0.7)
					m.command_helm("guide")
				m.warp_i = 5
				var n0: int = m.steps_total
				for i in leg[3]:
					var a := Time.get_ticks_usec()
					m.tick(TICK_S)
					us[k].append(Time.get_ticks_usec() - a)
				steps[k] += m.steps_total - n0
				lag[k] += m.lag_ticks
		r[leg[0]] = {}
		for k in us:
			us[k].sort()
			r[leg[0]][k] = {"tick_us_median": us[k][us[k].size() / 2], "tick_us_p95": us[k][int(us[k].size() * 0.95)], "steps_per_tick": float(steps[k]) / us[k].size(), "lag_ticks": lag[k]}
	return r

func _warp_and_commands(sc: Dictionary) -> Dictionary:
	var r := {"flights": 0, "commands": 0, "warp_changes": 0, "ticks": 0, "replays_bitwise_equal": 0, "clock_error_max_s": 0.0, "clock_backward_ticks": 0,
		"position_jump_at_command_max_m": 0.0, "velocity_jump_at_command_max_m_s": 0.0, "position_step_error_up_to_10x_max_m": 0.0, "command_delay_max_s": 0.0}
	for seed_i in 24:
		var rng := RandomNumberGenerator.new()
		rng.seed = 185 + seed_i
		var m := WfFlightModel.new().setup(sc)
		var start: float = [20000.0, 40000.0, 85000.0, 300000.0, 712000.0, 760000.0][seed_i % 6]
		m.advance_to(start)
		m.met = start
		var applied := []
		for i in 1500:
			if rng.randf() < 0.02:
				m.command_helm("warp", rng.randi_range(0, 5))
				r["warp_changes"] += 1
			if rng.randf() < 0.01:
				var c: Array = COMMANDS[rng.randi_range(0, COMMANDS.size() - 1)]
				var before := m.sample()
				var n := m.log.size()
				m.command_helm(c[0], c[1])
				if m.log.size() > n or m.log.size() == 200:
					var after := m.sample()
					r["commands"] += 1
					r["position_jump_at_command_max_m"] = maxf(r["position_jump_at_command_max_m"], _distance(before["r"], after["r"]))
					r["velocity_jump_at_command_max_m_s"] = maxf(r["velocity_jump_at_command_max_m_s"], _distance(before["v"], after["v"]))
					if m.mode != "ORBIT":
						r["command_delay_max_s"] = maxf(r["command_delay_max_s"], m.t - m.met)
					applied.append([m.t, c[0], c[1], m.mode])
			var a := m.sample()
			var met0 := m.met
			var dt := TICK_S * m.warp()
			m.tick(TICK_S)
			r["ticks"] += 1
			r["clock_error_max_s"] = maxf(r["clock_error_max_s"], absf(m.met - met0 - dt))
			r["clock_backward_ticks"] += int(m.met < met0)
			if dt < 0.2:
				var b := m.sample()
				var by_velocity := []
				for k in 3:
					by_velocity.append(a["r"][k] + 0.5 * (a["v"][k] + b["v"][k]) * dt)
				r["position_step_error_up_to_10x_max_m"] = maxf(r["position_step_error_up_to_10x_max_m"], _distance(by_velocity, b["r"]))
		var replay := WfFlightModel.new().setup(sc)
		for c in applied:
			replay.advance_to(c[0])
			if replay.mode != "ORBIT":
				replay.met = c[0]
			replay.command_helm(c[1], c[2])
		replay.advance_to(m.t)
		r["flights"] += 1
		r["replays_bitwise_equal"] += int(replay.state_hash() == m.state_hash())
	return r

func _response(sc: Dictionary) -> Dictionary:
	var r := {}
	for warp_i in 6:
		var delays := {"before": [], "now": []}
		for i in 40:
			var ms := _models(sc)
			for k in ms:
				var m = ms[k]
				var start := 30000.0 + 37.7 * i
				m.advance_to(start)
				m.met = start
				m.warp_i = warp_i
				m.tick(TICK_S)
				m.command_helm("throttle", 0.5)
				delays[k].append(m.t - m.met)
		r["%dx" % int(WfFlightModel.WARPS[warp_i])] = {"before": {"mission_s_max": delays["before"].max(), "wall_s_max": delays["before"].max() / WfFlightModel.WARPS[warp_i]},
			"now": {"mission_s_max": delays["now"].max(), "wall_s_max": delays["now"].max() / WfFlightModel.WARPS[warp_i]}}
	return r

func _guided_arrival(m) -> Dictionary:
	var start := 40000.0
	m.advance_to(start)
	m.met = start
	m.command_helm("throttle", 0.7)
	m.command_helm("yaw", 2.0)
	m.advance_to(100000.0)
	m.met = 100000.0
	m.command_helm("guide")
	m.advance_to(float(m.plan["t_arr"]))
	var tg: Dictionary = m.plan["target"]
	return {"position_error_m": _distance(m.arrival_s, tg["r"]), "velocity_error_m_s": _distance([m.arrival_s[3], m.arrival_s[4], m.arrival_s[5]], tg["v"]), "propellant_t": (float(m.plan["departure"]["m_kg"]) - m.arrival_s[6]) / 1e3}

func _reload(sc: Dictionary) -> Dictionary:
	var m := WfFlightModel.new().setup(sc)
	m.advance_to(200123.0)
	m.met = 200123.0
	m.command_helm("throttle", 0.5)
	m.tick(100.0)
	var back := WfFlightModel.new().setup(sc)
	var restored := back.restore(JSON.parse_string(JSON.stringify(m.save(), "", true, true)))
	var old := BeforeFlightModel.new().setup(sc)
	old.advance_to(200123.0)
	old.met = 200123.0
	var from_old := WfFlightModel.new().setup(sc)
	var old_restored := from_old.restore(JSON.parse_string(JSON.stringify(old.save(), "", true, true)))
	for x in [m, back]:
		x.command_helm("guide")
		x.advance_to(400000.0)
	from_old.advance_to(400000.0)
	old.advance_to(400000.0)
	return {"restored": restored, "same_later": back.state_hash() == m.state_hash(), "save_from_before_restores": old_restored, "save_from_before_drift_m": _distance(from_old.sample(400000.0)["r"], old.sample(400000.0)["r"])}
