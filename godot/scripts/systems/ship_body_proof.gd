class_name WfShipBodyProof
extends RefCounted
## Engine, blades and power as one body against the Python ship state (#444): the hot loop's own proof, the calm voyage bit for bit the plain
## one, and one lost blade followed to Mars through the eased engine, the later arrival, the short power and the cooler rings; then the repair,
## a frozen blade, a visit kept in the middle of a step and the way back to the last port. run() is the same natively and in the browser.

const SAME_LOOP_SHARE := 1e-9
const SAME_ROW_SHARE := 2e-5
const SAME_RING_K := 0.5                 # the reference steps the rings in hours, this check in 300 s
const RING_STEP_S := 300.0
const HOUR_S := 3600.0
const DAY_S := 86400.0
const REPAIRED_AFTER_H := 2.0

var fails := []
var notes := {}
var _folder := ""
var _numbers := {}
var _lost := {}
var _scenario := {}
var _catalogue: WfSolarCatalogue
var _plain: WfVoyage
var _kept_after_the_blade := {}

func run(folder := "res://generated") -> Dictionary:
	_folder = folder
	_numbers = WfShipBody.load_numbers()
	_lost = _numbers["proof"]["lost_blade"]
	_scenario = WfVoyage.load_voyage()
	_catalogue = WfSolarCatalogue.from_file()
	_hot_loop()
	_calm_voyage()
	_lost_blade()
	_repair()
	_frozen_blade()
	_kept_visit()
	_back_to_port()
	return {"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}

func _expect(held: bool, what: String) -> void:
	if not held:
		fails.append(what)

func _ship() -> WfShipBody:
	return WfShipBody.new().setup_with(_scenario, _catalogue)

static func _apart(a: float, b: float) -> float:
	return absf(a - b) / maxf(absf(b), 1e-30) if a != b else 0.0

func _hot_loop() -> void:
	var loop: WfHotLoop = _ship().loop
	var worst := 0.0
	for row: Dictionary in _numbers["proof"]["hot_loop"]:
		match row["event"][0]:
			"engine": loop.pass_time(float(row["event"][1]) * float(loop.heat["drive_W"]), float(row["event"][2]))
			"blade_stops": loop.stop_a_blade()
			"blades_start": loop.start_all_blades()
		var want: Dictionary = row["after"]
		for pair: Array in [[loop.blades_fed, want["blades_fed"]], [loop.loop_k, want["loop_K"]], [loop.shut_k, want["shut_K"]], [loop.frozen, float(want["frozen"])],
				[loop.given_j, want["given_J"]], [loop.radiated_j, want["radiated_J"]], [loop.held_j, want["held_J"]]]:
			worst = maxf(worst, _apart(pair[0], pair[1]))
	_expect(worst < SAME_LOOP_SHARE, "the hot loop leaves its proof by %s" % worst)
	_expect(absf(loop.unaccounted_j()) < SAME_LOOP_SHARE * loop.given_j, "the hot loop loses heat")
	notes["hot_loop_worst_share"] = worst

func _calm_voyage() -> void:
	_plain = WfVoyage.new().setup_with(_scenario, _catalogue)
	var body := _ship()
	var us := []
	var arrived := []
	for voyage: WfVoyage in [_plain, body]:
		voyage.command_helm("go", _lost["destination"])
		var began := Time.get_ticks_usec()
		arrived.append(_fly_to_the_end(voyage))
		us.append(snappedf(float(Time.get_ticks_usec() - began) / voyage.steps_total, 0.1))
	_expect(body.s == _plain.s and body.t == _plain.t and body.steps_total == _plain.steps_total, "the calm voyage is not the plain one bit for bit")
	_expect(arrived == [_lost["calm_arrives_s"], _lost["calm_arrives_s"]], "the calm voyages arrive at %s" % [arrived])
	_expect(body.power.switched_off().is_empty(), "the calm voyage switches something off")
	notes["step_us"] = {"plain": us[0], "with_the_body": us[1]}

# --------------------------------------------------------------------------------------------------------------- one cause, followed to the end

func _rings() -> Array:
	var ring_services := WfRingServices.load_package(_folder + "/wf_ring_services.json")
	var services := WfProvisionedServices.of(WfRingProvisions.load_package(ring_services, _numbers["farms"]["layout"], _folder + "/wf_ring_provisions.json"))
	services.p["ship_W"] = {"A": 0.0, "B": 0.0}
	var st := services.start({"A": _numbers["people"]["ring_a"], "B": _numbers["people"]["ring_b"]})
	for ring: String in WfRingServices.RINGS:
		services.set_on(st, ring, "GARDEN", false)
		var levels: Dictionary = _numbers["farms"]["ring_%s" % ring.to_lower()]
		for bed: String in levels:
			services.provisions.set_lamps(st["pv"], ring, bed, int(levels[bed]))
	return [services, st]

func _rings_follow(ship: WfShipBody, services: WfProvisionedServices, st: Dictionary, to_s: float) -> void:
	while float(st["t_s"]) < to_s:
		var at_s := float(st["t_s"])
		ship.power.feed_the_rings(services, st)
		services.step(st, minf(minf((floorf(at_s / RING_STEP_S) + 1.0) * RING_STEP_S, ship.power.next_change_after(at_s)), to_s) - at_s)
		st["log"] = []

## Mission time of the arrival: the step that finds the ship in port has already passed on.
func _fly_to_the_end(voyage: WfVoyage) -> float:
	while not voyage.phase in ["PORT", "LOST"]:
		voyage.step()
	return voyage.prev_t if voyage.phase == "PORT" else INF

func _fly_until(ship: WfShipBody, to_s: float) -> void:
	while ship.t < to_s and not ship.phase in ["PORT", "LOST"]:
		ship.step()
	ship.met = minf(to_s, ship.t)

func _lost_blade() -> void:
	var ship := _ship()
	var rings := _rings()
	var services: WfProvisionedServices = rings[0]
	var st: Dictionary = rings[1]
	var happened: Array = (_lost["happened"] as Array).duplicate()
	var columns: Array = _lost["columns"]
	var worst := {}
	for row: Array in _lost["rows"]:
		var at_s := roundf(float(row[0]) * HOUR_S)
		_fly_until(ship, at_s)
		_rings_follow(ship, services, st, at_s)
		while not happened.is_empty() and absf(float(happened[0][0]) - at_s) < 4.0:
			_do(ship, happened.pop_front())
		var got := {"thrust_N": ship.thrust_now_n(), "mass_t": float(ship.sample(ship.met)["m"]) / 1e3, "loop_K": ship.loop_k_now(),
			"power_needed_W": ship.power.needed_w(), "power_available_W": ship.power.available_w(ship.blades_fed_share())}
		_expect(ship.phase == row[1], "%s h: %s instead of %s" % [row[0], ship.phase, row[1]])
		for name: String in got:
			var off := _apart(got[name], row[columns.find(name)])
			worst[name] = maxf(worst.get(name, 0.0), off)
			_expect(off < SAME_ROW_SHARE, "%s h: %s is %s, reference %s" % [row[0], name, got[name], row[columns.find(name)]])
		for ring: String in WfRingServices.RINGS:
			var name := "ring_%s_C" % ring.to_lower()
			var off_k := absf(float(st["ring"][ring]["T"]) - 273.15 - float(row[columns.find(name)]))
			worst[name] = maxf(worst.get(name, 0.0), off_k)
			_expect(off_k < SAME_RING_K, "%s h: %s is %.2f K off" % [row[0], name, off_k])
		if at_s == 0.0:
			ship.command_helm("go", _lost["destination"])
	var arrives_s := _fly_to_the_end(ship)
	_expect(arrives_s == float(_lost["arrives_s"]), "with a lost blade the ship arrives at %s, reference %s" % [arrives_s, _lost["arrives_s"]])
	_expect(ship.log.filter(func(entry: Array) -> bool: return entry[1] == "phase").map(func(entry: Array) -> Array: return [entry[0], entry[2]]) == _lost["phases"],
		"the phases of the voyage with a lost blade differ")
	notes["worst_apart"] = worst
	_tell_the_chain()

func _do(ship: WfShipBody, entry: Array) -> void:
	ship.met = float(entry[0])
	match entry[1]:
		"switched_off": _expect(not ship.power.switched_off().has(entry[2]), "%s is off before the blade stops" % entry[2])
		"blade_stops":
			_expect(ship.stop_the_pumps_of_a_blade() == "", "the blade cannot be stopped")
			_expect(ship.power.switched_off() == ["COMFORT", "COOLERS"], "the ship switches %s off" % [ship.power.switched_off()])
			_kept_after_the_blade = ship.save()
		"loads_off": ship.loads_off(entry[2])
		"loads_back": _expect(ship.loads_back(entry[2]) == "", "%s cannot come back" % entry[2])

## The one cause in the numbers a reader can follow: before the blade stops, and at the end of the hours after it.
func _tell_the_chain() -> void:
	var columns: Array = _lost["columns"]
	var stopped_h := float(_lost["happened"].filter(func(entry: Array) -> bool: return entry[1] == "blade_stops")[0][0]) / HOUR_S
	var before: Array = _lost["rows"].filter(func(row: Array) -> bool: return row[0] < stopped_h and row[1] == "BURN")[-1]
	var after: Array = _lost["rows"].filter(func(row: Array) -> bool: return row[0] > stopped_h + 12.0)[0]
	notes["reference_before_and_after"] = {"columns": columns, "before": before, "after": after}
	notes["arrives_day"] = [snappedf(float(_lost["calm_arrives_s"]) / DAY_S, 0.01), snappedf(float(_lost["arrives_s"]) / DAY_S, 0.01)]
	for name: String in ["thrust_N", "power_available_W", "ring_a_C", "ring_b_C"]:
		_expect(float(after[columns.find(name)]) < float(before[columns.find(name)]), "%s does not fall" % name)
	_expect(float(_lost["arrives_s"]) > float(_lost["calm_arrives_s"]) + DAY_S, "the arrival does not move")

# ---------------------------------------------------------------------------------------------------------------------------- the ways on

func _with_a_lost_blade(hours: float) -> WfShipBody:
	var ship := _ship()
	_expect(ship.restore(JSON.parse_string(JSON.stringify(_kept_after_the_blade))), "the kept voyage does not come back")
	_fly_until(ship, ship.met + hours * HOUR_S)
	return ship

func _repair() -> void:
	var ship := _with_a_lost_blade(REPAIRED_AFTER_H)
	_expect(ship.protected and ship.engine_limit < 1.0, "the engine did not ease itself")
	_expect(ship.loads_back("COMFORT") == "" and ship.loads_back("COOLERS") == "POWER", "two blades carry all loads")
	_expect(ship.start_the_pumps_again() == "", "the blade cannot be repaired")
	_expect(ship.engine_limit == 1.0 and ship.loads_back("COOLERS") == "" and ship.power.switched_off().is_empty(), "the repaired ship is not whole")
	var arrives_s := _fly_to_the_end(ship)
	_expect(arrives_s < float(_lost["arrives_s"]) - DAY_S, "the repaired ship arrives at %s (%s)" % [arrives_s, ship.phase])
	notes["repaired_after_2_h_arrives_day"] = snappedf(arrives_s / DAY_S, 0.01)

func _frozen_blade() -> void:
	var ship := _with_a_lost_blade(0.0)
	while ship.loop.frozen == 0.0 and ship.phase != "PORT":
		ship.step()
	notes["a_shut_blade_freezes_after_h"] = snappedf((ship.t - float(_lost["happened"][0][0])) / HOUR_S, 0.1)
	ship.met = ship.t
	_expect(ship.start_the_pumps_again() == "FROZEN", "a frozen blade starts again")
	_expect(ship.stop_the_pumps_of_a_blade() == "" and ship.stop_the_pumps_of_a_blade() == "LAST_BLADE", "the last blade can be stopped")

func _kept_visit() -> void:
	var ship := _with_a_lost_blade(0.01)
	ship.step()
	ship.met = ship.prev_t + 1.0
	var again := ship.copy() as WfShipBody
	for each: WfShipBody in [ship, again]:
		each.ease_the_engine()
		_fly_until(each, each.met + DAY_S)
	_expect(JSON.stringify(ship.save()) == JSON.stringify(again.save()), "a kept visit goes on differently")
	var plain := WfVoyage.new().setup_with(_scenario, _catalogue)
	plain.command_helm("go", _lost["destination"])
	while plain.phase != "BURN" or plain.t < DAY_S:
		plain.step()
	plain.met = plain.t
	var body := _ship()
	_expect(body.restore(plain.save()) and body.s == plain.s, "a voyage kept before the ship had a body does not come back")
	_expect(body.loop_k_now() > float(body.loop.heat["clock_waits_K"]) + 1000.0 and body.power.load_state == "LOW_THRUST", "the burning engine of a kept voyage is cold")
	_expect(plain.restore(body.save()), "a voyage with a body does not go on without one")

func _back_to_port() -> void:
	var ship := _with_a_lost_blade(1.0)
	ship.command_helm("back")
	_expect(ship.phase == "MOORED" and not ship.a_blade_is_shut() and ship.engine_limit == 1.0 and ship.power.switched_off().is_empty(), "back at the Yard the ship is not whole")
