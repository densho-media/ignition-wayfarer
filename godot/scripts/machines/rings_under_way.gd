class_name WfRingsUnderWay
extends RefCounted
## The rings aboard a voyage (WfRingVoyage): the one live ring of every machine panel, carried along by the flight's clock. The rings keep their own
## time and `ahead_s` ties it to mission time. At the Luna Yard only the visitor's own time passes in them: nobody aboard waits weeks for a departure there.

const AHEAD_KEPT_AS := "ahead_s"
const AT_MOST_US := 5000.0
const BAYS := {WfRingsWatch.AIR: "Air bay", WfRingsWatch.COOLING: "Heat bay", WfRingsWatch.WATER: "Water bay", WfRingsWatch.FOOD: "Pantry"}
const NEEDS := {WfRingsWatch.AIR: ["CO2"], WfRingsWatch.COOLING: ["CHX", "HP"], WfRingsWatch.WATER: ["WATER"], WfRingsWatch.FOOD: []}
const POWER_BAY := "Power bay"

var live := WfLiveRing.new()
var watch: WfRingsWatch = WfRingsWatch.load_package()
var ahead_s := NAN

func _init() -> void:
	live.watch = watch
	WfSession.keeping.connect(keep)

func can_follow() -> bool:
	return watch != null

func board(met_s: float) -> bool:
	if not live.ready():
		for ring in WfRingServices.RINGS:
			WfFoodBeds.join(live, ring)
		if not live.load_once():
			return false
	if is_nan(ahead_s):
		ahead_s = float(WfSession.habitat.get(WfLiveRing.KEPT_AS, {}).get(AHEAD_KEPT_AS, watch.log.now_s - met_s))
	return true

func stay_at_the_yard(dt_s: float, met_s: float) -> void:
	if live.ready():
		watch.follow(watch.log.now_s + dt_s)
		ahead_s = watch.log.now_s - met_s

func follow(met_s: float, until_us := WfRingsWatch.NO_HURRY, at_least_one := true) -> bool:
	return watch.follow(met_s + ahead_s, until_us, at_least_one)

func waits_for() -> String:
	return watch.waits_for if watch != null and live.ready() else ""

func pace_limit() -> float:
	return watch.pace_limit() if live.ready() else INF

## What the steps of the next ship_s seconds will cost of a tick.
func needs_us(ship_s: float) -> float:
	return minf(ceilf(ship_s / watch.next_step_s()) * watch.step_us, AT_MOST_US)

func record() -> Dictionary:
	return {"layout": live.layout, "log": live.as_they_are().save(), AHEAD_KEPT_AS: ahead_s}

func put_back(kept: Dictionary) -> void:
	if WfServiceLog.goes_on(str(kept.get("log", ""))) and live.ready():
		live.take_up(kept["log"])
		ahead_s = float(kept[AHEAD_KEPT_AS])

func keep() -> void:
	live.keep_in_session()
	if live.ready() and live.was_touched() and not is_nan(ahead_s):
		WfSession.habitat[WfLiveRing.KEPT_AS][AHEAD_KEPT_AS] = ahead_s

# ---- while people wait ---------------------------------------------------------------------------------------------------------------------

func short_of() -> String:
	return waits_for().get_slice(".", 0)

func ring_waiting() -> String:
	return waits_for().get_slice(".", 1) if "." in waits_for() else ""

## The machine that should help stands dark although it is switched on.
func is_unpowered() -> bool:
	return NEEDS[short_of()].any(func(id): return live.feed(ring_waiting(), id) == "DARK")

func why() -> String:
	var ring := ring_waiting()
	match short_of():
		WfRingsWatch.AIR:
			return "The air of ring %s goes stale. Its CO₂ trap %s." % [ring, _stands_still("CO2", "cannot keep up")]
		WfRingsWatch.COOLING:
			return "Ring %s gets too hot for people. Its cooling %s." % [ring, _stands_still("HP", "cannot keep up")]
		WfRingsWatch.WATER:
			return "Ring %s has clean water for one more day. Its membranes %s." % [ring, _stands_still("WATER", "are clogged")]
		WfRingsWatch.FOOD:
			return "The stores hold food for one more day."
	return ""

func _stands_still(equipment: String, otherwise: String) -> String:
	match live.feed(ring_waiting(), equipment):
		"DARK": return "has no power" if equipment != "WATER" else "have no power"
		"": return "stands still" if equipment != "WATER" else "stand still"
	return otherwise

## The bay with the machine that helps, as a place on the map; {} where the ship has none.
func helps_at() -> Dictionary:
	var ring := ring_waiting() if ring_waiting() != "" else WfRingServices.RINGS[0]
	var bay: String = POWER_BAY if is_unpowered() else BAYS[short_of()]
	for place in WfShipPlaces.all():
		if place["zone"] == "RING_" + ring and place["title"] == bay:
			return place
	return {}
