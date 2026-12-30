class_name WfLiveRing
extends RefCounted
## The air, heat, power, water, waste and food of the rings as the visitor's machines find and leave them: one state for every machine panel, on
## the ring services with their provisions (WfProvisionedServices) and their log (WfServiceLog), kept in the session. It is loaded when the
## first panel opens. The engineer's lesson and the trainings have their own copies.

const KEPT_AS := "live_ring"
const HOUR_S := 3600.0
const STEPS_A_FRAME := 2
const LONGEST_FRAME_S := 0.1

var layout := "today"                   # of wf_ring_provisions.json, chosen before the first load; a kept state keeps its own
var opening: Array = []                 # how bays leave a new ring, as callables (model, state); they come before the air settles
var model: WfProvisionedServices = null
var provisions: WfRingProvisions = null
var log: WfServiceLog = null
var cabin: WfCabinAir = null
var _saved_as_of := []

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
		log = WfServiceLog.restore(model, kept["log"])
		return true
	var state := model.start()
	for left_by_a_bay in opening:
		left_by_a_bay.call(model, state)
	for i in WfLifeLesson.SETTLE_STEPS:
		model.step(state, WfLifeLesson.SETTLE_STEP_S)
	log = WfServiceLog.new(model, state)
	return true

func switch(ring: String, equipment: String, on: bool) -> void:
	log.add(log.now_s, "switch", [ring, equipment, on])

## What people do with water, waste and food: an event of WfProvisionedServices.provide(), such as ["swap", "A"].
func provide(event: Array) -> void:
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
	return log.play.attempt.flows["given"][ring] if log.play.attempt != null else {"vapour": 0.0, "co2": 0.0, "heat_W": 0.0}

func people(ring: String) -> int:
	return int(log.play.st["occ"][ring])

func has_power(ring: String, equipment: String) -> bool:
	return is_on(ring, equipment) and (log.play.attempt == null or WfRingServices._powered(log.play.attempt.plan["run"][ring], equipment))

func is_on(ring: String, equipment: String) -> bool:
	return bool(log.play.st["ring"][ring]["on"][equipment])

func co2_share(ring: String) -> float:
	var air := log.glance(ring)
	return model.x_co2(air[0], air[2])

func share_at_kpa(kpa: float) -> float:
	return kpa * 1000.0 / float(model.p["P_Pa"])

## frame_s of the visitor's time at a rate of ship seconds a second.
func pass_time(frame_s: float, rate: float) -> void:
	log.advance_to(log.now_s + minf(frame_s, LONGEST_FRAME_S) * rate, STEPS_A_FRAME)

func keep_in_session() -> void:
	if not ready() or log.entries.is_empty():
		return
	var as_of := [log.now_s, log.entries.size()]
	if as_of != _saved_as_of:
		_saved_as_of = as_of
		WfSession.habitat[KEPT_AS] = {"layout": layout, "log": log.save()}
