class_name WfLiveRing
extends RefCounted
## The air, heat, power, water, waste and food of the rings as the visitor's machines find and leave them: one state for every machine panel, on
## the ring services with their provisions (WfProvisionedServices) and their log (WfServiceLog), kept in the session. It is loaded when the
## first panel opens. The engineer's lesson and the trainings have their own copies.
## On a voyage that carries the rings along (WfRingsUnderWay) the flight's clock passes their time. A panel then looks ahead on a copy at its own pace:
## what the visitor does there is done to the rings as well, the days it skips are not.

const KEPT_AS := "live_ring"
const HOUR_S := 3600.0
const STEPS_A_FRAME := 2
const LONGEST_FRAME_S := 0.1

const RIPENS_WITHIN_DAYS := 1.0         # PROTOTYPE
const HEADACHE := "DEGRADED"
const KELVIN_AT_0_C := 273.15
const PACES_H_S := [1.0, 0.5, 0.2, 0.1]
const WARMS_AT_MOST_K_S := 3.0
const TEMPERATURE := 0
const VAPOUR := 1
const CO2 := 2
const HEAT_PUMP_DRAWS := 11
const REJECTED := 12

const ONLY_AHEAD := ["ahead", "release"]  # events of a panel's own days, and the gas of a fire practice

enum Waits {FOR_NOTHING, FOR_AIR, FOR_COOLING}

var layout := "today"                   # of wf_ring_provisions.json, chosen before the first load; a kept state keeps its own
var opening: Array = []                 # how bays leave a new ring, as callables (model, state); they come before the air settles
var farms_in: Array = []                # the rings whose farm bays are open (WfFoodBeds)
var model: WfProvisionedServices = null
var provisions: WfRingProvisions = null
var log: WfServiceLog = null
var cabin: WfCabinAir = null
var unwatched_s_per_s := 1.0             # ship seconds in a second while no panel shows them
var watch: WfRingsWatch = null           # passes the voyage's time; null while every open panel moves the one clock
var _as_they_are: WfServiceLog = null    # the rings themselves while `log` is a panel's look ahead
var _saved_as_of := []

## The rings of the ship under the visitor's feet.
static func aboard() -> WfLiveRing:
	return (WfSession.flight as WfRingVoyage).rings.live if WfSession.flight is WfRingVoyage else WfLiveRing.new()

func is_ahead() -> bool:
	return _as_they_are != null

## The log of the rings as they are, also while a panel looks ahead.
func as_they_are() -> WfServiceLog:
	return _as_they_are if is_ahead() else log

func look_ahead() -> void:
	if watch != null and not is_ahead():
		_as_they_are = log
		log = WfServiceLog.new(model, log.state())

func back_to_now() -> void:
	if is_ahead():
		log = _as_they_are
		_as_they_are = null

func ready() -> bool:
	return log != null

func was_touched() -> bool:
	return WfSession.habitat.get(KEPT_AS) is Dictionary

func load_once() -> bool:
	if ready():
		return true
	var kept: Dictionary = WfSession.habitat[KEPT_AS] if was_touched() else {}
	layout = kept.get("layout", layout)
	provisions = WfRingProvisions.load_package(WfRingServices.load_package(), layout)
	cabin = WfCabinAir.load_package()
	if provisions == null or cabin == null or not provisions.services.verified or not cabin.verified:
		return false
	model = WfProvisionedServices.of(provisions)
	if not kept.is_empty():
		take_up(kept["log"])
		return true
	var state := model.start()
	for left_by_a_bay in opening:
		left_by_a_bay.call(model, state)
	for i in WfLifeLesson.SETTLE_STEPS:
		model.step(state, WfLifeLesson.SETTLE_STEP_S)
	log = WfServiceLog.new(model, state, WfServiceLog.STEP_S, _quiet_clock())
	_watch_over_it()
	return true

## A saved log goes on, in whole hours or not as this voyage passes time.
func take_up(saved: String) -> void:
	_as_they_are = null
	log = WfServiceLog.restore(model, saved)
	if log.quiet.is_empty() != (watch == null):
		log = WfServiceLog.new(model, log.state(), WfServiceLog.STEP_S, _quiet_clock())
	_watch_over_it()

func _quiet_clock() -> Dictionary:
	return watch.quiet_clock(headache_share()) if watch != null else {}

func _watch_over_it() -> void:
	if watch != null:
		watch.keep_over(log, model, headache_share())

func switch(ring: String, equipment: String, on: bool) -> void:
	operate("switch", [ring, equipment, on])

func is_on(ring: String, equipment: String) -> bool:
	return bool(log.play.st["ring"][ring]["on"][equipment])

func co2_share(ring: String) -> float:
	var air := log.glance(ring)
	return model.x_co2(air[0], air[2])

func share_at_kpa(kpa: float) -> float:
	return kpa * 1000.0 / float(model.p["P_Pa"])

## What people do with water, waste and food: an event of WfProvisionedServices.provide(), such as ["swap", "A"].
func provide(event: Array) -> void:
	if event[0] in ONLY_AHEAD:
		look_ahead()
	operate("provide", [event])

## What the crew does in the days a panel skips; on a voyage those days have not come yet.
func provide_in_days_ahead(event: Array) -> void:
	look_ahead()
	log.add(log.now_s, "provide", [event])

## The stocks, membranes, plantings and counters at the last boundary of the log, at most one step old.
func stocks(ring: String) -> Dictionary:
	return log.play.st["pv"]["ring"][ring]

func counted(ring: String) -> Dictionary:
	return log.play.st["pv"]["acc"][ring]

func readout() -> Dictionary:
	return provisions.readout(log.play.st["pv"], log.play.st["occ"])

## {vapour kg/s, co2 kg/s taken by plants, heat_W bound} of the step under way.
func giving(ring: String) -> Dictionary:
	return _under_way().flows["given"][ring]

func people(ring: String) -> int:
	return int(log.play.st["occ"][ring])

func operate(operation: String, arguments: Array) -> void:
	if is_ahead() and _holds_now_too(operation, arguments):
		_as_they_are.add(_as_they_are.now_s, operation, arguments)
	log.add(log.now_s, operation, arguments)

## Not the days of a panel, nor a harvest that has not ripened yet.
func _holds_now_too(operation: String, arguments: Array) -> bool:
	if operation != "provide":
		return true
	var event: Array = arguments[0]
	if event[0] == "pick":
		var ages := [log, _as_they_are].map(func(of): return float(of.play.st["pv"]["ring"][event[1]]["beds"][event[2]]["plantings"][event[3]]["age_days"]))
		return absf(ages[0] - ages[1]) <= RIPENS_WITHIN_DAYS
	return not event[0] in ONLY_AHEAD

func celsius(ring: String) -> float:
	return log.glance(ring)[0] - KELVIN_AT_0_C

func is_too_warm(ring: String) -> bool:
	return log.glance(ring)[0] > float(model.p["T_max"])

func is_stale(ring: String) -> bool:
	return co2_share(ring) > float(model.p["co2_max"])

func headache_share() -> float:
	return share_at_kpa(cabin.band_kpa(HEADACHE))

func hottest_borne_c() -> float:
	return float(model.p["T_max"]) + WfServiceLog.RANGE_K - KELVIN_AT_0_C

## The step the model is trying from here on: who runs on what, and how fast everything changes.
func _under_way() -> WfServiceLog.Attempt:
	log.next_event_s()
	return log.play.attempt

## "BUS", "PACK" or "DARK"; "" when it is switched off.
func feed(ring: String, equipment: String) -> String:
	var fed = _under_way().plan["run"][ring][equipment]
	return "" if fed == null else fed

func has_power(ring: String, equipment: String) -> bool:
	return feed(ring, equipment) in ["BUS", "PACK"]

func line_is_live(bus: String) -> bool:
	return bool(_under_way().plan["live"][bus])

func line_is_closed(bus: String) -> bool:
	return bool(_under_way().st["breaker"][bus])

func lines_are_tied() -> bool:
	return bool(log.play.st["tie"])

## A row of the ring (TEMPERATURE, CO2, REJECTED), per second.
func rate(ring: String, row: int) -> float:
	return _under_way().k0[WfRingServices.RINGS.find(ring) * WfRingServices.Y_RING + row]

func needs_W() -> Dictionary:
	return model.demand_now(log.play.st)

func battery_kwh() -> float:
	return float(log.play.st["E"]) / 3.6e6

func pack_lasts_h(ring: String) -> float:
	var i := WfRingServices.RINGS.find(ring)
	var draws_W := -_under_way().k0[WfServiceLog.STORES + 1 + i]
	return float(log.play.st["pack"][ring]) / draws_W / HOUR_S if draws_W > 0.0 else INF

func _rings_with_people() -> Array:
	return WfRingServices.RINGS.filter(func(ring): return int(log.play.st["occ"][ring]) > 0)

## Heat the ring's air gains, its vapour counted in: a cooler that starts again dries hot air first, and its temperature falls later.
func gathers_heat_W(ring: String) -> float:
	return rate(ring, TEMPERATURE) * float(model.p["C"]) + rate(ring, VAPOUR) * model.H_FG

## Ship time waits when people would come to harm, until a visitor has turned it for the better.
func waits() -> Waits:
	for ring in _rings_with_people():
		if co2_share(ring) >= headache_share() and rate(ring, CO2) > 0.0:
			return Waits.FOR_AIR
		if celsius(ring) >= hottest_borne_c() and gathers_heat_W(ring) > 0.0:
			return Waits.FOR_COOLING
	return Waits.FOR_NOTHING

## Ship hours in a second of an open panel: fewer while the ring warms so fast that nobody could follow it.
func pace_h_s() -> float:
	var warms_K_h: float = _rings_with_people().map(func(ring): return absf(rate(ring, TEMPERATURE))).max() * HOUR_S
	for pace in PACES_H_S:
		if warms_K_h * pace <= WARMS_AT_MOST_K_S:
			return pace
	return PACES_H_S[-1]

func pace_in_words() -> String:
	if waits() != Waits.FOR_NOTHING:
		return "waits"
	var pace := pace_h_s()
	return "1 s = %d h" % roundi(pace) if pace >= 1.0 else "1 s = %d min" % roundi(pace * 60.0)

## frame_s of the visitor's time at a rate of ship seconds a second.
func pass_time(frame_s: float, rate: float) -> void:
	if watch != null:
		if rate <= 1.0:
			return
		look_ahead()
	log.advance_to(log.now_s + minf(frame_s, LONGEST_FRAME_S) * rate, STEPS_A_FRAME)

func keep_in_session() -> void:
	if not ready():
		return
	var kept := as_they_are()
	if kept.entries.is_empty() and (watch == null or kept.now_s == float(kept.marks[0]["st"]["t_s"])):
		return
	var as_of := [kept.now_s, kept.entries.size()]
	if as_of != _saved_as_of:
		_saved_as_of = as_of
		WfSession.habitat[KEPT_AS] = {"layout": layout, "log": kept.save()}
