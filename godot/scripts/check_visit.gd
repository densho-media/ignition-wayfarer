class_name WfVisitCheck
extends WfJourneyCheck
## #442 headless check (-- --check-visit --tour): a visit written for the page's store goes on in a game that starts from nothing, inside and
## outside, with its voyage, rings and missions. A record with parts of an older or another ship, or damaged anywhere, opens the game all the
## same and names what is left out. The menu leads to a new visit. Prints one WF_GODOT_VISIT line and quits.

const WRONG_VALUES := [null, 7, "x", [], {}, {"x": "y"}, [null], true, -1e300]
const RANDOM_DAMAGES := 400
const OPENED_DAMAGED := 3
const FLOWN_AWAY_M := 12.0

func _run() -> void:
	WfSession.fly("voyage")
	voyage = WfSession.flight
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	var record := _a_full_visit(walk)
	walk = await _opens(record, "interior", "excursion", walk)
	if walk == null:
		return _end()
	_goes_on(walk, record)
	_names_what_it_leaves_out(record)
	_survives_damage_anywhere(record)
	walk = await _opens_damaged(record, walk)
	var ops = await _goes_on_outside(walk)
	if ops != null:
		await _starts_anew(ops)
	_end()

func _a_full_visit(walk) -> String:
	for checkpoint in walk.tour.checkpoints:
		if checkpoint["id"] == SEEN:
			checkpoint["done_s"] = WfSession.clock_s
	var circuit: Array = walk.stages["circuit"]["RING_B"]["circuit_m"]
	var at := WfLine.g(circuit[circuit.size() / 3])
	WfSession.keeping.emit()
	voyage.command_helm("go", "MARS")
	_fly_until("CLEAR")
	WfSession.clock_s = 86400.5
	WfSession.walk = {"on": "RING_B", "at": [at.x, at.y, at.z], "heading": [1.0, 0.0, 0.0]}
	WfSession.first_shift = {"begun_s": 4.0, "ended_s": 1500.0}
	WfSession.worker = {"done": {"trunk": 5.0}, "profile": {"3": [1.0, 2.0, 3.0, 4.0]}, "catch": {}, "log": {}}
	WfSession.spacewalk = {"done": {"HOME": 4.0}, "flown_m": 12.0, "started_s": 1.0}
	WfSession.habitat.merge({"suit_worn": 1, "atlas": ["A1"], "map_goal": "HELM", "tried": {"x": true}, "ring_match": {"way": "", "water_kg": 3.0, "slower_rpm": 0.0}}, true)
	var live := WfLiveRing.new()
	WfFoodBeds.join(live)
	if live.load_once():
		live.pass_time(0.1, 3600.0)
		WfSession.habitat["live_ring"] = {"layout": live.layout, "log": live.log.save()}
	else:
		fail("the rings' machines did not load")
	WfSession.assignments = {"done": {"ball": 2}}
	var record := JSON.stringify(JSON.parse_string(WfSession.record()), "", true, true)
	notes["record_bytes"] = record.length()
	return record

## A game that starts from nothing and finds `record` in the page's store.
func _opens(record: String, perspective: String, scene: String, old):
	WfSession.leave_for(perspective, func():
		WfSession.take_up_visit({})
		WfSession.assignments = {}
		WfSession.take_up_record(record)
		WfSession.goes_on_in = perspective)
	var opened = await _scene(scene, old)
	await _ticks(60)
	return opened

func _goes_on(walk, record: String) -> void:
	var kept: Dictionary = JSON.parse_string(record)
	_expect(WfSession.left_out == "", "a visit of this game goes on whole (%s)" % WfSession.left_out)
	_expect(WfSession.clock_s >= 86400.5 and WfSession.clock_s < 86410.0, "the ship time goes on (%.1f)" % WfSession.clock_s)
	_expect(walk.move == "WALK" and walk.walk_zone == "RING_B", "the visitor stands in ring B again (%s)" % walk.walk_zone)
	_expect(walk.tour.kept()["done"].has(SEEN), "the places seen are still seen")
	_expect((WfSession.flight as WfVoyage).phase == "CLEAR" and WfSession.flight.met >= float(kept["flight_days"]) * 86400.0, "the voyage goes on (%s)" % WfSession.flight.phase)
	_expect(WfAssignments.times_done("ball") == 2, "the missions done are still done")
	_expect(int(WfSession.habitat["suit_worn"]) == 1 and WfSession.habitat.has("live_ring"), "the suit and the rings are as they were left")
	_expect(WfLiveRing.new().load_once(), "the rings' machines go on from the kept log")
	voyage = WfSession.flight

func _names_what_it_leaves_out(record: String) -> void:
	for case in [["flight", func(d): d["flight"]["source"] = "another ship", "voyage"],
			["walk", func(d): d["walk"] = {"on": "RAIL"}, "place inside"],
			["worker", func(d): d["worker"]["done"] = [1], "first shift"],
			["spacewalk", func(d): d["spacewalk"].erase("flown_m"), "stops outside"],
			["live_ring", func(d): d["habitat"]["live_ring"]["log"] = "not a log", "air and machines"],
			["ring_match", func(d): d["habitat"]["ring_match"].erase("way"), "balance"],
			["tour", func(d): d["habitat"]["tour"]["walked"] = 3, "places seen"],
			["done", func(d): d["assignments"]["done"] = "all", "missions"]]:
		var changed: Dictionary = JSON.parse_string(record)
		case[1].call(changed)
		var read := _read(JSON.stringify(changed, "", true, true))
		_expect(read.left_out.size() == 1 and case[2] in read.in_words(), "only %s is left out and named (%s)" % [case[0], read.in_words()])
		_expect(read.visit["perspective"] == "interior" and read.visit["clock_s"] == 86400.5, "the rest goes on without %s" % case[0])
	var other_shift: Dictionary = _read(JSON.stringify(JSON.parse_string(record).merged({"worker": 1}, true))).visit
	_expect(not other_shift.has("first_shift"), "a shift without its steps does not go on")
	for text in ["{broken", "7", record.left(record.length() / 2), JSON.stringify({"schema": 99, "clock_s": 1.0})]:
		_expect(_read(text).damaged and _read(text).visit.is_empty(), "'%s' is no visit" % text.left(12))
	_expect(not _read("").damaged and _read("").in_words() == "", "no record is nothing to speak of")
	var without_own: Dictionary = JSON.parse_string(record)
	without_own["assignments"] = {"under_way": "ball", "free": 3}
	_expect(_read(JSON.stringify(without_own)).visit["assignments"]["free"]["perspective"] == "interior", "a mission whose own visit is lost can still end")

func _read(text: String) -> WfVisitRecord:
	return WfVisitRecord.read(text, voyage.source_hash())

func _survives_damage_anywhere(record: String) -> void:
	var chance := RandomNumberGenerator.new()
	chance.seed = 442
	var named := 0
	for i in RANDOM_DAMAGES:
		var read := _read(_damaged(record, chance))
		named += int(not read.left_out.is_empty())
		_expect(read.visit.is_empty() or read.visit.has_all(["clock_s", "perspective", "habitat", "flight", "assignments"]), "damage %d leaves a whole visit" % i)
	notes["damages_named"] = named

func _damaged(record: String, chance: RandomNumberGenerator) -> String:
	var d = JSON.parse_string(record)
	for part in ["flight", "habitat", "walk", "worker", "assignments", "spacewalk"]:
		_damage(d[part], chance)
	return JSON.stringify(d, "", true, true)

func _damage(into, chance: RandomNumberGenerator) -> void:
	while (into is Dictionary or into is Array) and not into.is_empty():
		var key = into.keys()[chance.randi() % into.size()] if into is Dictionary else chance.randi() % into.size()
		if (into[key] is Dictionary or into[key] is Array) and chance.randf() < 0.75:
			into = into[key]
			continue
		into[key] = WRONG_VALUES[chance.randi() % WRONG_VALUES.size()]
		return

func _opens_damaged(record: String, walk):
	var chance := RandomNumberGenerator.new()
	for i in OPENED_DAMAGED:
		chance.seed = i
		walk = await _opens(_damaged(record, chance), "interior", "excursion", walk)
		if walk == null:
			return null
		_expect(walk.actor != null and walk.move != "", "the walk opens from damaged record %d" % i)
		WfLiveRing.new().load_once()
	voyage = WfSession.flight
	return walk

func _goes_on_outside(walk):
	var ops = await _opens(JSON.stringify({"schema": 1}), "exterior", "exterior", walk)
	if ops == null:
		return null
	var beside_the_hatch := ops.suit_frame() as Transform3D
	var away := beside_the_hatch.translated(ops.world.rail_up * FLOWN_AWAY_M)
	ops.let_go_for_flight()
	ops.place_suit(away)
	ops.backpack.tank.draw(ops.backpack.tank.usable() * 0.25)
	await _ticks(5)
	WfSession.keeping.emit()
	var gas: float = ops.backpack.tank.usable()
	var record := WfSession.record()
	ops = await _opens(record, "exterior", "exterior", ops)
	if ops == null:
		return null
	var off_m: float = ops.suit_frame().origin.distance_to(away.origin)
	notes["outside_again"] = {"off_m": snappedf(off_m, 0.01), "gas_kg": [snappedf(gas, 0.001), snappedf(ops.backpack.tank.usable(), 0.001)]}
	_expect(WfSession.left_out == "" and off_m < SAME_PLACE_M, "the astronaut is where they were (%.1f m off)" % off_m)
	_expect(absf(ops.backpack.tank.usable() - gas) < gas * 0.05, "the backpack has the gas it had left")
	var in_the_hull: Dictionary = JSON.parse_string(record)
	in_the_hull["spacewalk"]["at"]["p"] = _on_the_hull(ops)
	ops = await _opens(JSON.stringify(in_the_hull), "exterior", "exterior", ops)
	if ops != null:
		_expect(ops.suit_frame().origin.distance_to(beside_the_hatch.origin) < SAME_PLACE_M, "a place inside the ship leads back before the hatch")
	return ops

func _on_the_hull(ops) -> Array:
	var from: Vector3 = ops.suit_frame().origin
	var hit: Dictionary = ops.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, Vector3(from.x, 0.0, 0.0), WfEvaWorld.LAYER_WORLD))
	_expect(not hit.is_empty(), "the hull is under the astronaut")
	var at: Vector3 = hit.get("position", Vector3.ZERO)
	return [at.x, at.y, at.z]

func _starts_anew(ops) -> void:
	WfSession.assignments = {"done": {"ball": 1}}
	WfSession.walk = {"on": "HELM"}
	WfInput.touch._open("settings")
	for label in ["Your visit", "Start anew", "Keep my visit", "Start anew", "Yes, start anew"]:
		if not _press_in_the_menu(label):
			return
	ops = await _scene("exterior", ops)
	if ops == null:
		return
	await _ticks(30)
	_expect(not get_tree().paused and WfSession.assignments.is_empty() and WfSession.walk.is_empty() and WfSession.clock_s < 60.0, "nothing of the old visit is left")
	_expect((WfSession.flight as WfVoyage).phase == "MOORED" and ops.tour.done_count() == 0, "the ship is at its berth and the round begins anew")
	_expect(WfSession.arrival_line() == "A new visit begins.", "the visitor reads that a new visit begins (%s)" % WfSession.arrival_line())

func _press_in_the_menu(label: String) -> bool:
	for place in WfInput.touch.panel_buttons.places():
		if place.text == label or label in place.text:
			place.pressed.emit()
			return true
	fail("the menu has no '%s'" % label)
	return false

func _end() -> void:
	print("WF_GODOT_VISIT " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
