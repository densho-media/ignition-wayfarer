extends SceneTree
## Headless check of the service log alone (no scene, no ship): the module's own cases, then live play, warps, uneven frames, reloads and
## late entries, which must all end in the same bits. The cases come from src/wayfarer/service_log.py.
##   godot --headless --path godot --script res://scripts/systems/verify_service_log.gd
## Prints one WF_GODOT_SERVICE_LOG line and quits.

const CASES := "res://generated/wf_service_log_cases.json"

const HOUR_S := 3600.0
const TICK_S := 1.0 / 60.0

var rs: WfRingServices
var failures: Array = []

func _init() -> void:
	rs = WfRingServices.load_package()
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CASES))
	_check("the model reproduces its own proof", rs.verified)
	var worst := {"share_of_tolerance": 0.0, "event_s": 0.0}
	for case in doc["cases"]:
		_module_case(case, doc, worst)
		_same_bits(case)
	var out := {"result": "PASS" if failures.is_empty() else "FAIL", "fails": failures, "notes": {"cases": doc["cases"].size(), "against_the_module": worst}}
	print("WF_GODOT_SERVICE_LOG ", JSON.stringify(out, "", true, true))
	quit(0 if failures.is_empty() else 1)

func _check(what: String, ok: bool) -> void:
	if not ok:
		failures.append(what)

func _logged(case: Dictionary) -> WfServiceLog:
	var log := WfServiceLog.new(rs)
	for e in case["entries"]:
		log.add(float(e[0]), str(e[1]), e.slice(2))
	return log

func _bits(log: WfServiceLog) -> String:
	return var_to_bytes([log.state(), log.events]).hex_encode()

func _module_case(case: Dictionary, doc: Dictionary, worst: Dictionary) -> void:
	var log := _logged(case)
	for i in case["states"].size():
		log.advance_to((i + 1) * HOUR_S)
		var got := rs.snapshot(log.state())
		var want: Dictionary = case["states"][i]
		for r in WfRingServices.RINGS:
			for row in ["T", "m_w", "m_c", "pack"]:
				_compare(case["name"], float(got[row][r]), float(want[row][r]), doc["tolerance"], worst)
			_check("%s: breaker %s" % [case["name"], r], got["breaker"][r] == want["breaker"][r])
		_compare(case["name"], float(got["E"]), float(want["E"]), doc["tolerance"], worst)
		for key in want["acc"]:
			_compare(case["name"], float(got["acc"][key]), float(want["acc"][key]), doc["tolerance"], worst)
	_check("%s: number of events" % case["name"], log.events.size() == case["events"].size())
	for i in mini(log.events.size(), case["events"].size()):
		var a: Array = log.events[i]
		var b: Array = case["events"][i]
		worst["event_s"] = maxf(worst["event_s"], absf(float(a[0]) - float(b[0])))
		var what := str(b[2]) if b[2] is String else str(int(b[2]))
		_check("%s: event %d" % [case["name"], i], a[1] == b[1] and str(a[2]) == what and absf(float(a[0]) - float(b[0])) <= float(doc["crossing_s"]))

func _compare(name: String, got: float, want: float, tolerance: Dictionary, worst: Dictionary) -> void:
	var allowed := float(tolerance["abs"]) + float(tolerance["rel"]) * maxf(absf(got), absf(want))
	worst["share_of_tolerance"] = maxf(worst["share_of_tolerance"], absf(got - want) / allowed)
	_check("%s: a value outside the tolerance" % name, absf(got - want) <= allowed)

func _same_bits(case: Dictionary) -> void:
	var end_s := 8.0 * HOUR_S
	var whole := _logged(case)
	whole.advance_to(end_s)
	var want := _bits(whole)
	for warp in [3600.0, 100000.0, 1000000.0, 0.0]:
		var g := RandomNumberGenerator.new()
		g.seed = 7
		var log := _logged(case)
		while log.now_s < end_s:
			log.advance_to(minf(end_s, log.now_s + (warp * TICK_S if warp > 0.0 else g.randf_range(0.01, 900.0))))
		_check("%s: the end at warp %d" % [case["name"], warp], _bits(log) == want)
	var live := WfServiceLog.new(rs)
	var g := RandomNumberGenerator.new()
	g.seed = 11
	for e in case["entries"]:
		live.advance_to(g.randf_range(live.now_s, float(e[0])))
		live = WfServiceLog.restore(rs, live.save())
		live.advance_to(float(e[0]))
		live.next_event_s()
		live.add(float(e[0]), str(e[1]), e.slice(2))
		live = WfServiceLog.restore(rs, live.save())
	live.advance_to(end_s, 1)
	while not live.advance_to(end_s, 1):
		pass
	_check("%s: live play with reloads, in pieces" % case["name"], _bits(live) == want)
	var moment := float(case["entries"][case["entries"].size() / 2][0])
	var late := WfServiceLog.new(rs)
	for e in case["entries"]:
		if float(e[0]) != moment:
			late.add(float(e[0]), str(e[1]), e.slice(2))
	late.advance_to(end_s)
	for e in case["entries"]:
		if float(e[0]) == moment:
			late.add(float(e[0]), str(e[1]), e.slice(2))
	_check("%s: late entries" % case["name"], var_to_bytes(late.state()) == var_to_bytes(whole.state()))
