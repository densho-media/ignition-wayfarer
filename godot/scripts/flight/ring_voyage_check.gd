class_name WfRingVoyageCheck
extends RefCounted
## #443 headless check of a voyage that carries the rings along (WfRingVoyage), on the session's own flight and live ring, without a scene: the way to
## Saturn and two weeks there, flown at the highest speed and slowly, end with the same stocks; what a panel looks ahead to stays there and what the visitor does
## in it holds; the voyage slows and stops before people come to harm and goes on once the machine is put right; the last port comes back with
## its rings; a kept visit goes on with them. Prints one WF_GODOT_RING_VOYAGE line and quits.

const TICK_S := 1.0 / 60.0
const DAY_S := 86400.0
const TO := "SATURN"
const SLOW_WARP_I_BELOW_TOP := 1
const MOST_TICKS := 60000
const STOPS_BY_DAY := 90.0
const HOUR_OF_MEALS_KG := 1.0
const COMPARED_DAYS := 40.0
const DEEDS := [[12.0, "switch", ["A", "DRYER", false]], [15.5, "switch", ["A", "DRYER", true]], [30.0, "provide", [["swap", "A"]]], [30.0, "provide", [["swap", "B"]]]]

var fails: Array = []
var notes := {}

func run(tree: SceneTree) -> void:
	expect(WfSession.flight is WfRingVoyage, "the session flies the voyage that carries the rings along")
	if fails.is_empty():
		_any_speed()
		_looks_ahead()
		_stops_before_harm()
		_back_at_the_port()
		_goes_on_after_a_reload()
	print("WF_GODOT_RING_VOYAGE ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}, "", true, true))
	tree.quit(0 if fails.is_empty() else 1)

func expect(what: bool, said: String) -> void:
	if not what:
		fails.append(said)

func _leaves_the_yard() -> WfRingVoyage:
	WfSession.take_up_visit({})
	var voyage: WfRingVoyage = WfSession.flight
	voyage.command_helm("go", TO)
	return voyage

func _live() -> WfLiveRing:
	return (WfSession.flight as WfRingVoyage).rings.live

func _bits() -> PackedByteArray:
	return var_to_bytes(_live().as_they_are().state())

func _hurry(voyage: WfRingVoyage, below_top := 0) -> void:
	voyage.scene_hurried = true
	voyage.warp_i = maxi(voyage.warp_i, voyage.warps().size() - 1 - below_top)

## Flies until `ends` says so, with the deeds done in the very second they are due.
func _fly(voyage: WfRingVoyage, below_top: int, deeds: Array, ends: Callable) -> Dictionary:
	var to_do := deeds.duplicate()
	var told := {"ticks": 0, "longest_tick_ms": 0.0, "over_8_ms": 0, "highest_warp": 0.0}
	while int(told["ticks"]) < MOST_TICKS and not ends.call():
		_hurry(voyage, below_top)
		var due_s := float(to_do[0][0]) * DAY_S if not to_do.is_empty() else COMPARED_DAYS * DAY_S if voyage.met < COMPARED_DAYS * DAY_S else INF
		var began := Time.get_ticks_usec()
		voyage.tick(minf(TICK_S, (due_s - voyage.met) / voyage.warp()))
		var took_ms := (Time.get_ticks_usec() - began) * 0.001
		told["ticks"] += 1
		told["longest_tick_ms"] = maxf(told["longest_tick_ms"], took_ms)
		told["over_8_ms"] += int(took_ms > 8.0)
		told["highest_warp"] = maxf(told["highest_warp"], voyage.warp())
		while not to_do.is_empty() and voyage.met >= float(to_do[0][0]) * DAY_S - 1e-6 and voyage.rings.follow(voyage.met):
			_live().operate(to_do[0][1], to_do[0][2])
			to_do.pop_front()
	return told

func _any_speed() -> void:
	var ends := []
	for below_top in [0, SLOW_WARP_I_BELOW_TOP]:
		var voyage := _leaves_the_yard()
		voyage.tick(TICK_S)
		var food_before := WfFoodBeds.stored_kg(_live())
		var bricks_before := float(_live().stocks("A")["brick_s"])
		var told := _fly(voyage, below_top, DEEDS, func(): return voyage.met >= COMPARED_DAYS * DAY_S or voyage.phase == "LOST")
		expect(voyage.phase == "PORT", "the ship is at %s with %s below the highest speed, not %s on day %.1f (%s)" % [TO, below_top, voyage.phase, voyage.met / DAY_S, voyage.rings.why()])
		voyage.rings.follow(voyage.met)
		told["days"] = voyage.met / DAY_S
		told["food_kg"] = WfFoodBeds.stored_kg(_live())
		told["eaten_kg"] = food_before - float(told["food_kg"])
		told["waste_kg"] = float(_live().stocks("A")["brick_s"]) - bricks_before
		told["ring_hours_behind"] = (voyage.met + voyage.rings.ahead_s - _live().log.now_s) / 3600.0
		notes["speed_%d" % below_top] = told
		expect(told["eaten_kg"] > 0.0 and told["waste_kg"] > 0.0, "food goes and waste comes on the way")
		ends.append([voyage.met, _bits()])
	expect(ends[0][0] == ends[1][0], "both ships are at the same moment")
	expect(ends[0][1] == ends[1][1], "a fast and a slow voyage end with the same stocks")

func _looks_ahead() -> void:
	var voyage := _leaves_the_yard()
	_fly(voyage, 0, [], func(): return voyage.met > 3.0 * DAY_S)
	voyage.warp_i = 0
	voyage.rings.follow(voyage.met)
	var live := _live()
	var food := WfFoodBeds.stored_kg(live)
	var now_s := live.log.now_s
	for _i in 120:
		live.pass_time(TICK_S, 3600.0)
	WfFoodBeds.let_days_go_by(live, 7.0)
	live.switch("A", "DRYER", false)
	expect(live.is_ahead() and live.log.now_s > now_s + 3600.0, "a panel looks ahead at its own pace")
	expect(WfFoodBeds.stored_kg(live) < food - 50.0, "a week passes in the pantry's panel")
	expect(live.as_they_are().now_s == now_s, "the rings' own time does not follow the panel")
	live.back_to_now()
	expect(absf(WfFoodBeds.stored_kg(live) - food) < HOUR_OF_MEALS_KG and live.log.now_s == now_s, "the days of a panel are gone when it closes")
	expect(not live.is_on("A", "DRYER"), "what the visitor switched in the panel stays switched")
	voyage.tick(TICK_S)
	expect(absf(live.log.now_s - now_s - TICK_S) < 1e-3, "at 1x the rings pass the visitor's own time")

func _stops_before_harm() -> void:
	var voyage := _leaves_the_yard()
	_fly(voyage, 0, [], func(): return voyage.people_wait() or voyage.met > STOPS_BY_DAY * DAY_S)
	notes["stop"] = {"day": voyage.met / DAY_S, "why": voyage.rings.why(), "at": voyage.rings.helps_at().get("title", "")}
	expect(voyage.people_wait() and voyage.rings.short_of() == WfRingsWatch.WATER, "without fresh membranes the voyage stops for water")
	expect(voyage.warp() == 1.0 and voyage.stop.is_shown(), "the clock is back at 1x and the page says why")
	expect(voyage.rings.helps_at().get("title", "") == "Water bay", "the page leads to the water bay")
	var met := voyage.met
	var ring := voyage.rings.ring_waiting()
	expect(voyage.rings.watch.water_days(ring) >= 1.0, "nobody has gone short of water")
	expect("Ship time waits" in voyage.command_helm("warp", 5), "the helm says that ship time waits")
	voyage.tick(TICK_S)
	expect(voyage.met == met, "ship time stands")
	_live().provide(["swap", ring])
	voyage.tick(TICK_S)
	expect(not voyage.people_wait() and not voyage.stop.is_shown(), "fresh membranes let ship time go on")
	_fly(voyage, 0, [], func(): return voyage.met > met + DAY_S)
	expect(voyage.met > met + DAY_S, "the voyage goes on")

func _back_at_the_port() -> void:
	var voyage := _leaves_the_yard()
	voyage.tick(TICK_S)
	var food := WfFoodBeds.stored_kg(_live())
	_fly(voyage, 0, [], func(): return voyage.met > 5.0 * DAY_S)
	expect(WfFoodBeds.stored_kg(_live()) < food - 50.0, "five days of food are eaten")
	voyage.command_helm("back")
	expect(voyage.phase == "MOORED" and absf(WfFoodBeds.stored_kg(_live()) - food) < HOUR_OF_MEALS_KG, "the last port comes back with its stocks")
	var now_s := _live().log.now_s
	voyage.command_helm("wait", 30)
	for _i in 600:
		voyage.tick(TICK_S)
	expect(voyage.met > DAY_S and absf(_live().log.now_s - now_s - 600 * TICK_S) < 1e-3, "a wait at the Yard takes nothing from the stores")

func _goes_on_after_a_reload() -> void:
	var voyage := _leaves_the_yard()
	_fly(voyage, 0, DEEDS.slice(0, 1), func(): return voyage.met > 14.0 * DAY_S)
	voyage.warp_i = 0
	voyage.rings.follow(voyage.met)
	WfSession.keeping.emit()
	var kept := WfSession.record()
	var bits := _bits()
	notes["record_kB"] = kept.length() / 1024.0
	WfSession.take_up_visit({})
	WfSession.take_up_record(kept)
	expect(WfSession.left_out == "", "the kept visit is taken up whole: " + WfSession.left_out)
	voyage = WfSession.flight
	expect(voyage.rings.board(voyage.met) and _bits() == bits, "the rings of a kept visit go on in the same bits")
	var goes_on_at := voyage.met + voyage.rings.ahead_s
	expect(absf(goes_on_at - _live().log.now_s) < 1e-3, "their time still belongs to the voyage's")
