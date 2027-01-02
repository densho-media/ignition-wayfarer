class_name WfRingsWatch
extends RefCounted
## Passes a voyage's time in the rings' log (WfServiceLog) and stands still before the step that would harm people. How long the steps are and where
## time stops follow from the state alone, so a voyage at any pace ends with the same stocks. Limits: wf_rings_under_way.json
## (src/wayfarer/rings_under_way.py, data/ship_state.toml). It knows nothing of games or input.

const PACKAGE := "res://generated/wf_rings_under_way.json"
const DAY_S := WfRingProvisions.DAY_S
const NO_HURRY := 1 << 62
const AIR := "AIR"
const COOLING := "COOLING"
const WATER := "WATER"
const FOOD := "FOOD"

var doc := {}
var log: WfServiceLog
var provisions: WfRingProvisions
var headache_co2 := 0.0
var waits_for := ""                     # "AIR.A", "COOLING.B", "WATER.A", "FOOD"; "" while nobody would come to harm
var step_us := 0.0                      # what a step costs on this device, averaged
var _seen_a_day_ago := {}
var _falls_kg_s := {}

static func load_package(path := PACKAGE) -> WfRingsWatch:
	if not FileAccess.file_exists(path):
		return null
	var watch := WfRingsWatch.new()
	watch.doc = JSON.parse_string(FileAccess.get_file_as_string(path))
	return watch

func quiet_clock(headache_share: float) -> Dictionary:
	return WfServiceLog.quiet_clock(doc["clock"], headache_share)

func keep_over(rings_log: WfServiceLog, model: WfProvisionedServices, headache_share: float) -> void:
	log = rings_log
	provisions = model.provisions
	headache_co2 = headache_share
	waits_for = ""
	_seen_a_day_ago = {}
	_falls_kg_s = {}

## The rings' time goes on up to to_s, as far as until_us (Time.get_ticks_usec) has room for whole steps; without `at_least_one` perhaps not at all.
## False when it is not there yet.
func follow(to_s: float, until_us := NO_HURRY, at_least_one := true) -> bool:
	var has_gone_on := not at_least_one
	while log.now_s < to_s and not (has_gone_on and Time.get_ticks_usec() + step_us > until_us):
		has_gone_on = true
		var began := Time.get_ticks_usec()
		waits_for = harm_ahead()
		if waits_for != "":
			return false
		var ends_s: float = log.play.attempt.end_s
		log.advance_to(minf(to_s, ends_s))
		if to_s >= ends_s:
			_see_what_falls()
			var took := float(Time.get_ticks_usec() - began)
			step_us = lerpf(step_us, took, 0.1) if step_us > 0.0 else took
	return log.now_s >= to_s

## Who would come to harm in the step ahead (Ship._who_would_come_to_harm of ship_state.py); it is over once something turns it for the better.
func harm_ahead() -> String:
	log.next_event_s()
	var ahead := log.play.attempt
	var rs := log.rs
	var people: Dictionary = log.play.st["occ"]
	for i in WfRingServices.RINGS.size():
		var ring: String = WfRingServices.RINGS[i]
		if int(people[ring]) == 0:
			continue
		var o := i * WfRingServices.Y_RING
		var T := ahead.y1[o]
		if ahead.y1[o + 2] > ahead.y0[o + 2] and rs.x_co2(T, ahead.y1[o + 2]) >= headache_co2:
			return "%s.%s" % [AIR, ring]
		var gathered_J := float(rs.p["C"]) * (T - ahead.y0[o]) + rs.H_FG * (ahead.y1[o + 1] - ahead.y0[o + 1])
		if gathered_J > 0.0 and T >= float(rs.p["T_max"]) + float(doc["people_wait"]["over_warm_limit_K"]):
			return "%s.%s" % [COOLING, ring]
		var potable_kg := float(ahead.flows["pv"]["ring"][ring]["potable"])
		if potable_kg < float(log.play.st["pv"]["ring"][ring]["potable"]) and potable_kg < least_water_kg(ring):
			return "%s.%s" % [WATER, ring]
	return FOOD if float(ahead.flows["pv"]["food_store"]) < least_food_kg() else ""

func next_step_s() -> float:
	return float(doc["clock"]["quiet_stride_s" if log.play.is_quiet() else "careful_step_s"])

func least_water_kg(ring: String) -> float:
	return float(doc["people_wait"]["water_left_days"]) * _drunk_kg_d(ring)

func least_food_kg() -> float:
	return float(doc["people_wait"]["food_left_days"]) * _eaten_kg_d()

func water_days(ring: String) -> float:
	return _stock_kg(ring) / _drunk_kg_d(ring)

func food_days() -> float:
	return _stock_kg(FOOD) / _eaten_kg_d()

func _drunk_kg_d(ring: String) -> float:
	return DAY_S * int(log.play.st["occ"][ring]) * float(provisions.q["drink_nominal"])

func _eaten_kg_d() -> float:
	return log.play.st["occ"].values().reduce(func(sum, count): return sum + int(count), 0) * float(provisions.q["food_kg_d"])

## Ship seconds a second at which the time left until people would have to wait can still be followed.
func pace_limit() -> float:
	var slow: Dictionary = doc["slow_down"]
	return maxf(float(slow["slowest_s_per_s"]), time_left_s() / float(slow["shown_s"]))

## Until water or food run short at the rate of the last day; INF while neither falls. Air and heat change within hours and give no such notice.
func time_left_s() -> float:
	var left_s := INF
	for what in _falls_kg_s:
		if _falls_kg_s[what] > 0.0:
			left_s = minf(left_s, maxf(_stock_kg(what) - (least_food_kg() if what == FOOD else least_water_kg(what)), 0.0) / _falls_kg_s[what])
	return left_s

func _stock_kg(what: String) -> float:
	var pv: Dictionary = log.play.st["pv"]
	return float(pv["food_store"]) if what == FOOD else float(pv["ring"][what]["potable"])

func _see_what_falls() -> void:
	var at_s := float(log.play.st["t_s"])
	var gone_s := at_s - float(_seen_a_day_ago.get("t_s", -INF))
	if gone_s < DAY_S:
		return
	for what in [FOOD] + WfRingServices.RINGS:
		var now_kg := _stock_kg(what)
		if gone_s < INF:
			_falls_kg_s[what] = (float(_seen_a_day_ago[what]) - now_kg) / gone_s
		_seen_a_day_ago[what] = now_kg
	_seen_a_day_ago["t_s"] = at_s
