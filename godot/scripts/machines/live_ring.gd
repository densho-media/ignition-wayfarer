class_name WfLiveRing
extends RefCounted
## The air, heat, water and power of the rings as the visitor's machines find and leave them: one state for every machine panel, on the ring
## services' own model and log (WfRingServices, WfServiceLog), kept in the session. It is loaded when the first panel opens. The engineer's
## lesson and the trainings have their own copies.

const KEPT_AS := "live_ring"
const HOUR_S := 3600.0
const STEPS_A_FRAME := 2
const LONGEST_FRAME_S := 0.1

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
