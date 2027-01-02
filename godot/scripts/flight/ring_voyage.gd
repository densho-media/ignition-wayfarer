class_name WfRingVoyage
extends WfVoyage
## A voyage that carries the rings along (#443): the flight goes first and the rings follow to its mission time in the same tick, in the steps their
## state asks for. Where people would come to harm the clock stands until somebody turns it for the better, or the last port is taken up
## again with the rings as they were there. Off by itself: --with-living-rings.

const SWITCH := "living-rings"
const RINGS_KEPT_AS := "rings"
const FLIGHT_AT_LEAST_US := 1000
const HURRIES := ["warp", "wait", "skip", "onward"]

var rings := WfRingsUnderWay.new()
var stop := WfRingsStop.new(self)
var _port_waits_for_rings := false
var _people_wait := ""

static func or_without() -> WfVoyage:
	return WfRingVoyage.new() if WfTrial.on(SWITCH) else WfVoyage.new()

func tick(dt: float) -> void:
	if not ok or paused or not rings.can_follow():
		super(dt)
		return
	if phase == "MOORED":
		super(dt)
		rings.stay_at_the_yard(dt, met)
		return
	if not rings.board(met):
		super(dt)
		return
	var ends_us := Time.get_ticks_usec() + TICK_BUDGET_US
	if not _rings_are_here(ends_us, true):
		lag_ticks += 1
		return
	tick_budget_us = maxi(ends_us - Time.get_ticks_usec() - int(rings.needs_us(dt * warp())), FLIGHT_AT_LEAST_US)
	super(dt)
	tick_budget_us = TICK_BUDGET_US
	_rings_are_here(ends_us, false)

func _rings_are_here(until_us: int, at_least_one: bool) -> bool:
	var are_here := rings.follow(met, until_us, at_least_one)
	if are_here and _port_waits_for_rings:
		_port_waits_for_rings = false
		last_port[RINGS_KEPT_AS] = rings.record()
	var waited := _people_wait
	_people_wait = rings.waits_for()
	if _people_wait != "":
		warp_i = 0
		hurries_on = false
		wait_until_t = 0.0
		if waited == "":
			stop.show_why()
	elif waited != "":
		stop.close()
	return are_here

func people_wait() -> bool:
	return _people_wait != ""

func warp() -> float:
	return super() if phase == "MOORED" else minf(super(), rings.pace_limit())

func command_helm(what: String, value = null) -> String:
	if people_wait() and what in HURRIES:
		stop.show_why()
		return "Ship time waits. " + rings.why()
	return super(what, value)

func _remember_port() -> void:
	super()
	_port_waits_for_rings = true

func _back_to_port() -> String:
	var line := super()
	if last_port.has(RINGS_KEPT_AS):
		rings.put_back(last_port[RINGS_KEPT_AS])
	_port_waits_for_rings = false
	_people_wait = ""
	stop.close()
	return line
