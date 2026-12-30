extends SceneTree
## Headless check of the ring provisions alone (no scene, no ship): the packaged cases of src/wayfarer/ring_provisions.py replayed, closed
## ledgers, and a ring with no provisions running at all ends in the ring services' own bits.
##   godot --headless --path godot --script res://scripts/systems/verify_ring_provisions.gd [-- <folder with the two packages>]
## Prints one WF_GODOT_RING_PROVISIONS line and quits.

const LEDGER_KG := 1e-6

var failures: Array = []

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var folder: String = args[0] if not args.is_empty() else "res://generated"
	var services := WfRingServices.load_package(folder + "/wf_ring_services.json")
	var package: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/wf_ring_provisions.json"))
	_check("the ring services reproduce their own proof", services.verified)
	var t0 := Time.get_ticks_msec()
	var replayed := WfRingProvisions.verify(services, package)
	var notes := {"replay_ms": Time.get_ticks_msec() - t0}
	for name in replayed:
		notes[name] = {"points": replayed[name]["points"], "worst_share_of_tolerance": replayed[name]["worst"]}
		for failure in (replayed[name]["failures"] as Array).slice(0, 5):
			_check("%s: %s" % [name, failure], false)
	_closed_ledgers(services, package)
	_no_exchange(services, package)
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
