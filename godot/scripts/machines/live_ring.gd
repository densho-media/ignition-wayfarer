class_name WfLiveRing
extends RefCounted
## The air, heat, water and power of the rings as the visitor's machines find and leave them: one state for every machine panel, on the ring
## services' own model and log (WfRingServices, WfServiceLog), kept in the session. It is loaded when the first panel opens. The engineer's
## lesson and the trainings have their own copies.

const KEPT_AS := "live_ring"
const HOUR_S := 3600.0
const STEPS_A_FRAME := 2
const LONGEST_FRAME_S := 0.1

const HEADACHE := "DEGRADED"
const KELVIN_AT_0_C := 273.15
const PACES_H_S := [1.0, 0.5, 0.2, 0.1]
const WARMS_AT_MOST_K_S := 3.0
const TEMPERATURE := 0
const CO2 := 2
const HEAT_PUMP_DRAWS := 11
const REJECTED := 12

enum Waits {FOR_NOTHING, FOR_AIR, FOR_COOLING}

var model: WfRingServices = null
var log: WfServiceLog = null
var cabin: WfCabinAir = null
var _saved_as_of := []

func ready() -> bool:
	return log != null

func was_touched() -> bool:
	return WfSession.habitat.has(KEPT_AS)

func load_once() -> bool:
	if ready():
		return true
	model = WfRingServices.load_package()
	cabin = WfCabinAir.load_package()
	if model == null or cabin == null or not model.verified or not cabin.verified:
		return false
	if was_touched():
		log = WfServiceLog.restore(model, WfSession.habitat[KEPT_AS])
		return true
	var state := model.start()
	for i in WfLifeLesson.SETTLE_STEPS:
		model.step(state, WfLifeLesson.SETTLE_STEP_S)
	log = WfServiceLog.new(model, state)
	return true

func switch(ring: String, equipment: String, on: bool) -> void:
	log.add(log.now_s, "switch", [ring, equipment, on])

func is_on(ring: String, equipment: String) -> bool:
	return bool(log.play.st["ring"][ring]["on"][equipment])

func co2_share(ring: String) -> float:
	var air := log.glance(ring)
	return model.x_co2(air[0], air[2])

func share_at_kpa(kpa: float) -> float:
	return kpa * 1000.0 / float(model.p["P_Pa"])

func operate(operation: String, arguments: Array) -> void:
	log.add(log.now_s, operation, arguments)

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

## Ship time waits when people would come to harm, until a visitor has turned it for the better.
func waits() -> Waits:
	for ring in _rings_with_people():
		if co2_share(ring) >= headache_share() and rate(ring, CO2) > 0.0:
			return Waits.FOR_AIR
		if celsius(ring) >= hottest_borne_c() and rate(ring, TEMPERATURE) > 0.0:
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
	log.advance_to(log.now_s + minf(frame_s, LONGEST_FRAME_S) * rate, STEPS_A_FRAME)

func keep_in_session() -> void:
	if not ready() or log.entries.is_empty():
		return
	var as_of := [log.now_s, log.entries.size()]
	if as_of != _saved_as_of:
		_saved_as_of = as_of
		WfSession.habitat[KEPT_AS] = log.save()
