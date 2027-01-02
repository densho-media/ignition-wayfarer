extends SceneTree
## Headless check of the rings on a voyage (no scene, no ship): the packaged voyages of src/wayfarer/rings_under_way.py flown on the service log's
## whole hours hold the same stocks and stop for the same people, and a voyage flown in great strides, one flown in small uneven ones, one put away
## and taken up again and one played again from its log end in the same bits.
##   godot --headless --path godot --script res://scripts/systems/verify_rings_under_way.gd [-- <folder with the packages>]
## Prints one WF_GODOT_RINGS_UNDER_WAY line and quits.

const LEDGER_KG := 1e-6
const FAST_TICK_S := 1.0e6 / 60.0
const SLOW_TICKS_S := [7000.0, 4150.5, 3600.0, 1234.5, 0.25]

var failures: Array = []
var notes := {}
var folder := "res://generated"
var model: WfProvisionedServices
var headache_share := 0.0
var cases := {}

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		folder = args[0]
	model = WfProvisionedServices.of(WfRingProvisions.load_package(WfRingServices.load_package(folder + "/wf_ring_services.json"), "farms", folder + "/wf_ring_provisions.json"))
	cases = JSON.parse_string(FileAccess.get_file_as_string(folder + "/wf_rings_under_way_cases.json"))
	headache_share = WfCabinAir.load_package(folder + "/wf_cabin_air.json").band_kpa("DEGRADED") * 1000.0 / float(model.p["P_Pa"])
	for case in cases["cases"]:
		_fly(case)
	_any_pace()
	print("WF_GODOT_RINGS_UNDER_WAY ", JSON.stringify({"result": "PASS" if failures.is_empty() else "FAIL", "fails": failures, "notes": notes}, "", true, true))
	quit(0 if failures.is_empty() else 1)

func _check(what: String, ok: bool) -> void:
	if not ok:
		failures.append(what)

func _rings(case := {}) -> WfRingsWatch:
	var watch := WfRingsWatch.load_package(folder + "/wf_rings_under_way.json")
	var people: Dictionary = cases["people"]
	var state := model.start({"A": people["ring_a"], "B": people["ring_b"]})
	for ring in WfRingServices.RINGS:
		model.set_on(state, ring, "GARDEN", false)
		var levels: Dictionary = cases["farms"]["ring_" + ring.to_lower()]
		for bed in levels:
			model.provisions.set_lamps(state["pv"], ring, bed, int(levels[bed]))
	state["pv"]["food_store"] = float(case.get("food_store_kg", state["pv"]["food_store"]))
	state["pv"]["init"]["food_store"] = state["pv"]["food_store"]
	watch.keep_over(WfServiceLog.new(model, state, WfServiceLog.STEP_S, watch.quiet_clock(headache_share)), model, headache_share)
	return watch

func _do(watch: WfRingsWatch, deed: Array) -> void:
	watch.log.add(watch.log.now_s, deed[0], deed.slice(1))

## Flies the case in strides of tick_s, a list taken in turn; `at` is told of every moment in `looks_s`.
func _voyage(watch: WfRingsWatch, case: Dictionary, ticks_s: Array, looks_s: Array, at: Callable) -> Array:
	var stops := []
	var deeds: Array = case["deeds"].duplicate()
	var looks := looks_s.duplicate()
	var k := 0
	while not looks.is_empty():
		var deed_s := float(deeds[0][0]) * WfRingProvisions.DAY_S if not deeds.is_empty() else INF
		var to_s := minf(minf(watch.log.now_s + float(ticks_s[k % ticks_s.size()]), deed_s), looks[0])
		k += 1
		if not watch.follow(to_s):
			stops.append([watch.log.now_s, watch.waits_for])
			if case["at_a_stop"].is_empty() or stops.size() > 9:
				break
			for deed in case["at_a_stop"]:
				_do(watch, deed)
		while not deeds.is_empty() and float(deeds[0][0]) * WfRingProvisions.DAY_S <= watch.log.now_s:
			_do(watch, deeds.pop_front().slice(1))
		if watch.log.now_s >= looks[0]:
			looks.pop_front()
			at.call(watch.log.state())
	return stops

func _fly(case: Dictionary) -> void:
	var watch := _rings(case)
	var want: Array = case["looks"]
	var tells := {"worst_share": 0.0, "worst_K": 0.0, "looks": 0}
	var began := Time.get_ticks_msec()
	var looks_s := want.map(func(look): return float(look["t_s"]))
	if case["at_a_stop"].is_empty() and not case["stops"].is_empty():
		looks_s.append(float(case["days"]) * WfRingProvisions.DAY_S)
	var stops := _voyage(watch, case, [FAST_TICK_S], looks_s, func(state):
		if int(tells["looks"]) < want.size():
			_compare(want[tells["looks"]], state, tells)
		tells["looks"] += 1)
	tells["ms"] = Time.get_ticks_msec() - began
	tells["step_us"] = roundi(watch.step_us)
	tells["stops"] = stops
	notes[case["name"]] = tells
	_check("%s: %d looks, the module %d" % [case["name"], tells["looks"], want.size()], int(tells["looks"]) == want.size())
	_check("%s: the stocks are off by a share of %s" % [case["name"], tells["worst_share"]], tells["worst_share"] <= float(cases["tolerance"]["stocks_share"]))
	_check("%s: the cabins are off by %s K" % [case["name"], tells["worst_K"]], tells["worst_K"] <= float(cases["tolerance"]["temperature_K"]))
	_check("%s: people wait at %s, the module %s" % [case["name"], stops, case["stops"]], stops.size() == case["stops"].size() \
		and range(stops.size()).all(func(i): return stops[i][1] == case["stops"][i][1] and absf(stops[i][0] - float(case["stops"][i][0])) <= float(cases["tolerance"]["stop_s"])))
	var ledgers := model.provisions.ledgers(watch.log.state()["pv"])
	for row in ledgers:
		_check("%s: ledger %s is off by %s" % [case["name"], row, ledgers[row]], absf(ledgers[row]) < LEDGER_KG)

func _compare(want: Dictionary, state: Dictionary, tells: Dictionary) -> void:
	_share(want["food_store"], state["pv"]["food_store"], 1.0, tells)
	for ring in want["ring"]:
		var rr: Dictionary = state["pv"]["ring"][ring]
		for key in want["ring"][ring]:
			if key == "T":
				tells["worst_K"] = maxf(tells["worst_K"], absf(float(want["ring"][ring]["T"]) - float(state["ring"][ring]["T"])))
			elif key == "plants":
				var dry := 0.0
				for bed in rr["beds"].values():
					for planting in bed["plantings"]:
						dry += float(planting["dry"])
				_share(want["ring"][ring]["plants"], dry, 1.0, tells)
			elif rr.has(key):
				_share(want["ring"][ring][key], rr[key], float(model.provisions.q["potable_start"]) if key != "slime" else 1.0, tells)

## Off by a share of what there is, or of a full tank where there is hardly anything.
func _share(want: float, got: float, at_least: float, tells: Dictionary) -> void:
	tells["worst_share"] = maxf(tells["worst_share"], absf(want - got) / maxf(absf(want), at_least))

func _any_pace() -> void:
	var case: Dictionary = cases["cases"][0].duplicate()
	var looks := [float(case["days"]) * WfRingProvisions.DAY_S]
	var ends := {}
	var logs := {}
	for pace in {"fast": [FAST_TICK_S], "slow": SLOW_TICKS_S}:
		var watch := _rings()
		_voyage(watch, case, [FAST_TICK_S] if pace == "fast" else SLOW_TICKS_S, looks, func(_state): pass)
		logs[pace] = watch.log
		ends[pace] = var_to_bytes(watch.log.state())
	_check("a slow and a fast voyage end with the same stocks, bit for bit", ends["slow"] == ends["fast"])
	var again := _rings().log
	for entry in logs["fast"].entries:
		again.add(entry[0], entry[2], entry.slice(3))
	again.advance_to(looks[0])
	_check("a voyage played again from its log ends in the same bits", var_to_bytes(again.state()) == ends["fast"])
	var halfway := _rings()
	var first_part := case.duplicate()
	_voyage(halfway, first_part, [FAST_TICK_S], [17.37 * WfRingProvisions.DAY_S], func(_state): pass)
	var taken_up := WfRingsWatch.load_package(folder + "/wf_rings_under_way.json")
	taken_up.keep_over(WfServiceLog.restore(model, halfway.log.save()), model, headache_share)
	var later := case.duplicate()
	later["deeds"] = case["deeds"].filter(func(deed): return float(deed[0]) > 17.37)
	_voyage(taken_up, later, [FAST_TICK_S], looks, func(_state): pass)
	_check("a voyage put away and taken up again ends in the same bits", var_to_bytes(taken_up.log.state()) == ends["fast"])
