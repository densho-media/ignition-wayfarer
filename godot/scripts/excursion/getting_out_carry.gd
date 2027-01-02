class_name WfGettingOutCarry
extends RefCounted
## Bringing the practice dummy from behind the lock through the gallery to the airlock: where both are, what holds the dummy and what the engine
## does. Every number comes from the package (src/wayfarer/getting_out.py); here is only the order of things.

enum Thrust {OFF, COMING, ON, EASED}

const STOPS := ["LOCK_DOOR", "BEND", "MOUTH", "HALFWAY", "AIRLOCK"]
const OUT := "OUT"

var c := {}
var stop := 0
var on_the_line := false
var on_the_rail := false
var engine := Thrust.OFF
var ending := ""
var told := ""

func _init(carry: Dictionary) -> void:
	c = carry

func here() -> String:
	return STOPS[stop]

func can_do() -> Array:
	if ending != "":
		return []
	match engine:
		Thrust.COMING: return ["wait"] if on_the_rail else ["push on", "hold", "to the rail"]
		Thrust.ON: return ["untie", "ease"]
		Thrust.EASED: return ["push gently", "push hard"]
	return ["push hard", "push gently"] if on_the_line else ["push hard", "push gently", "tie the line"]

func do(what: String) -> void:
	told = what
	match what:
		"tie the line": on_the_line = true
		"to the rail": on_the_rail = true
		"wait": engine = Thrust.ON
		"ease": engine = Thrust.EASED
		"hold": _falls("HAND_SLIPS")
		"push on": _falls("FALLS_ON_THE_WAY")
		"untie": _falls("UNTIED_TOO_SOON")
		"push hard", "push gently": _push(what == "push hard")

func _falls(why: String) -> void:
	engine = Thrust.ON
	on_the_rail = false
	ending = why

func _push(hard: bool) -> void:
	on_the_rail = false
	if hard or not on_the_line:
		ending = "BUMPS" if on_the_line else "DRIFTS_AWAY"
		stop += 1
		return
	stop += 1
	if here() == "HALFWAY":
		engine = Thrust.COMING
	elif here() == "AIRLOCK":
		ending = OUT

func stop_m(index: int) -> float:
	return float(c["stops_m"][STOPS[index]])
