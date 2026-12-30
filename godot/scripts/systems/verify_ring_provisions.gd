extends SceneTree
## Headless check of the ring provisions alone (no scene, no ship): the packaged cases of src/wayfarer/ring_provisions.py replayed, closed
## ledgers, a ring with no provisions running at all ends in the ring services' own bits, and the service log carries the provisions: the same
## steps, one end for live play, replay and reload whatever people do.
##   godot --headless --path godot --script res://scripts/systems/verify_ring_provisions.gd [-- <folder with the packages>]
## Prints one WF_GODOT_RING_PROVISIONS line and quits.

const LEDGER_KG := 1e-6

var failures: Array = []

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var folder: String = args[0] if not args.is_empty() else "res://generated"
	var services := WfRingServices.load_package(folder + "/wf_ring_services.json")
	var package: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/wf_ring_provisions.json"))
	_check("the ring services reproduce their own proof", services.verified)
	var proof: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/wf_ring_provisions_cases.json"))["proof"]
	var t0 := Time.get_ticks_msec()
	var replayed := WfRingProvisions.verify(services, package, proof)
	var notes := {"replay_ms": Time.get_ticks_msec() - t0}
	for name in replayed:
		notes[name] = {"points": replayed[name]["points"], "worst_share_of_tolerance": replayed[name]["worst"]}
		for failure in (replayed[name]["failures"] as Array).slice(0, 5):
			_check("%s: %s" % [name, failure], false)
	_closed_ledgers(services, package)
	_no_exchange(services, package)
	for layout in package["layouts"]:
		_in_the_log(services, package, layout)
	print("WF_GODOT_RING_PROVISIONS ", JSON.stringify({"result": "PASS" if failures.is_empty() else "FAIL", "fails": failures, "notes": notes}, "", true, true))
	quit(0 if failures.is_empty() else 1)

func _check(what: String, ok: bool) -> void:
	if not ok:
		failures.append(what)

func _closed_ledgers(services: WfRingServices, package: Dictionary) -> void:
	var provisions := WfRingProvisions.with_layout(services, package, "farms")
	var pv := provisions.start()
	provisions.run_ahead(pv, {"A": 6, "B": 6}, 30.0)
	for row in provisions.ledgers(pv):
		_check("ledger %s" % row, absf(provisions.ledgers(pv)[row]) < LEDGER_KG)

func _no_exchange(services: WfRingServices, package: Dictionary) -> void:
	var provisions := WfRingProvisions.with_layout(services, package, "today")
	var plain := provisions.services.start()
	var coupled := provisions.services.start()
	var pv := provisions.start()
	for st in [plain, coupled]:
		for r in WfRingServices.RINGS:
			for machine in ["GARDEN", "WATER", "DRYER"]:
				provisions.services.set_on(st, r, machine, false)
	for _i in 24:
		provisions.services.step(plain, 300.0)
		provisions.step(coupled, pv, 300.0)
	_check("without exchange the air ends in the ring services' own bits", var_to_bytes(provisions.services.snapshot(plain)) == var_to_bytes(provisions.services.snapshot(coupled)))

func _in_the_log(services: WfRingServices, package: Dictionary, layout: String) -> void:
	var both := WfProvisionedServices.of(WfRingProvisions.with_layout(services, package, layout))
	var quiet := WfServiceLog.new(both, both.start())
	var stepped := both.start()
	quiet.advance_to(3.0 * WfRingProvisions.HOUR_S)
	for _i in 36:
		both.step(stepped, WfServiceLog.STEP_S)
	if quiet.events.is_empty():
		for key in WfRingProvisions.STOCKS:
			_check("%s: the log steps %s as the model does" % [layout, key], is_equal_approx(quiet.state()["pv"]["ring"]["A"][key], stepped["pv"]["ring"]["A"][key]))
		_check("%s: the log steps the air as the model does" % layout, is_equal_approx(quiet.state()["ring"]["A"]["m_w"], stepped["ring"]["A"]["m_w"]))
	var live := WfServiceLog.new(both, both.start())
	var bed: String = both.provisions.beds["A"][-1]["id"]
	for event in [["provide", ["wash", "A", 20.0]], ["switch", "A", "DRYER", false], ["provide", ["ahead", 9.0]], ["provide", ["swap", "A"]], ["provide", ["pick", "A", bed, 1]],
			["provide", ["lamps", "A", bed, 1]], ["switch", "A", "DRYER", true]]:
		live.advance_to(live.now_s + 1234.5)
		live.state()
		live.add(live.now_s, event[0], event.slice(1))
	live.advance_to(live.now_s + 7000.0)
	var reloaded := WfServiceLog.restore(both, live.save())
	var again := WfServiceLog.new(both, both.start())
	for entry in live.entries:
		again.add(entry[0], entry[2], entry.slice(3))
	again.advance_to(live.now_s)
	var bits := var_to_bytes(live.state()["pv"])
	_check("%s: a reload ends in other bits" % layout, var_to_bytes(reloaded.state()["pv"]) == bits)
	_check("%s: a replay ends in other bits" % layout, var_to_bytes(again.state()["pv"]) == bits)
	for source in [both.provisions.ledgers(live.state()["pv"]), {"water of the air": both.ledgers(live.state())["A.water_kg"]}]:
		for row in source:
			_check("%s: ledger %s after a visit is off by %s" % [layout, row, source[row]], absf(source[row]) < LEDGER_KG)
