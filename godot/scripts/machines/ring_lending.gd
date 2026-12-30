class_name WfRingLending
extends RefCounted
## What one ring does for the other, told at its air unit on the one live ring (WfLiveRing): it lends the other ring its fan, or it keeps all twelve
## alone while the other ring is shut down. A practice; the session remembers how far it has come.

enum Beat {NONE, BROKEN, LENT, GATHERED, ALONE}

const KEPT_AS := "rings_helping"
const FAN := "CO2.FAN"
const SHELF := "SHELF"
const CREW := 12
const LOOKS_AHEAD_DAYS := 30
const LOOKS_AHEAD_BY_S := 10800.0
const LOOKS_AGAIN_H := 24.0

var live: WfLiveRing
var mine: String
var theirs: String
var _water_days := 0
var _looked_ahead_at_h := -INF

func _init(of: WfLiveRing, ring: String) -> void:
	live = of
	mine = ring
	theirs = "A" if ring == "B" else "B"

func _story() -> Dictionary:
	return WfSession.habitat.get(KEPT_AS, {})

func beat() -> Beat:
	var story := _story()
	return int(story["beat"]) as Beat if live.ready() and story.get("mine", "") == mine else Beat.NONE

func _begin(first: Beat, more := {}) -> void:
	WfSession.habitat[KEPT_AS] = {"mine": mine, "beat": first, "home": {"A": live.people("A"), "B": live.people("B")}}.merged(more)

func _go_on_to(next: Beat) -> void:
	_story()["beat"] = next

func _part_at(slot: String) -> String:
	var parts: Dictionary = live.log.play.st["parts"]
	for id in parts:
		if parts[id]["at"] == slot:
			return id
	return ""

func has_a_fan(ring: String) -> bool:
	return _part_at("%s.%s" % [ring, FAN]) != ""

func has_a_broken_fan(ring: String) -> bool:
	var part := _part_at("%s.%s" % [ring, FAN])
	return part != "" and not live.log.play.st["parts"][part]["ok"]

func is_shut_down(ring: String) -> bool:
	return beat() == Beat.ALONE and ring == theirs

func _everybody_to(ring: String) -> void:
	live.operate("occupants", WfRingServices.RINGS.map(func(one): return CREW if one == ring else 0))

func _everybody_home() -> void:
	live.operate("occupants", WfRingServices.RINGS.map(func(ring): return int(_story()["home"][ring])))

# A fan for the other ring ---------------------------------------------------------------------------------------------------------------------

func break_their_fan() -> void:
	_begin(Beat.BROKEN)
	live.operate("fail", [_part_at("%s.%s" % [theirs, FAN])])

func lend_our_fan() -> void:
	live.operate("move", [_part_at("%s.%s" % [theirs, FAN]), SHELF])
	live.operate("move", [_part_at("%s.%s" % [mine, FAN]), "%s.%s" % [theirs, FAN]])
	_go_on_to(Beat.LENT)

func gather_with_them() -> void:
	_everybody_to(theirs)
	_go_on_to(Beat.GATHERED)

## The mended fan comes from the other ring and stays here: the rings' parts are the same.
func mend_and_come_home() -> void:
	var mended := _part_at(SHELF)
	live.operate("repair", [mended])
	live.operate("move", [mended, "%s.%s" % [mine, FAN]])
	_everybody_home()
	WfSession.habitat.erase(KEPT_AS)

# One ring alone -------------------------------------------------------------------------------------------------------------------------------

func live_alone() -> void:
	_begin(Beat.ALONE, {"was_on": _machines_running(theirs), "lamps": _farm_lamps(theirs)})
	_everybody_to(mine)
	for id in _story()["was_on"]:
		live.switch(theirs, id, false)
	for bed in _story()["lamps"]:
		WfFoodBeds.set_level(live, bed, 0, theirs)

func open_the_other_ring() -> void:
	for id in _story()["was_on"]:
		live.switch(theirs, id, true)
	for bed in _story()["lamps"]:
		WfFoodBeds.set_level(live, bed, int(_story()["lamps"][bed]), theirs)
	_everybody_home()
	WfSession.habitat.erase(KEPT_AS)

## The farm lamps follow the level of their beds, not a switch of their own (WfProvisionedServices).
func _machines_running(ring: String) -> Array:
	return live.model.equipment.map(func(e): return str(e["id"])).filter(func(id): return live.is_on(ring, id) and not id in live.provisions.q["lamp_W"])

func _farm_lamps(ring: String) -> Dictionary:
	var levels := {}
	for bed in live.provisions.beds[ring]:
		var level := WfFoodBeds.level(live, bed["id"], ring)
		if bed["lamp"] != WfFoodBeds.RESTS_AT_FIRST and level > 0:
			levels[bed["id"]] = level
	return levels

## Whole days until this ring's clean water no longer covers a day, by the water model itself.
func water_lasts_days() -> int:
	var now_h := live.log.now_s / WfLiveRing.HOUR_S
	if absf(now_h - _looked_ahead_at_h) >= LOOKS_AGAIN_H:
		_looked_ahead_at_h = now_h
		_water_days = _days_of_water_ahead()
	return _water_days

func _days_of_water_ahead() -> int:
	var pv: Dictionary = live.log.play.st["pv"].duplicate(true)
	var a_day_kg := live.people(mine) * (float(live.provisions.q["wash"]) + float(live.provisions.q["drink_nominal"])) * WfRingProvisions.DAY_S
	for day in LOOKS_AHEAD_DAYS:
		if float(pv["ring"][mine]["potable"]) < a_day_kg:
			return day
		live.provisions.run_ahead(pv, {mine: live.people(mine), theirs: live.people(theirs)}, 1.0, LOOKS_AHEAD_BY_S)
	return LOOKS_AHEAD_DAYS

# What the panel offers and says ---------------------------------------------------------------------------------------------------------------

## [name, icon, what it does] of the story's next step.
func next_step() -> Array:
	match beat():
		Beat.BROKEN: return ["Send our fan over", "fan", lend_our_fan]
		Beat.LENT: return ["All twelve go to ring %s" % theirs, "people", gather_with_them]
		Beat.GATHERED: return ["Mend the old fan, come home", "again", mend_and_come_home]
		Beat.ALONE: return ["Open ring %s again" % theirs, "run", open_the_other_ring]
	return []

func offers() -> Array:
	if not live.ready() or not _story().is_empty() or [mine, theirs].any(func(ring): return not has_a_fan(ring) or has_a_broken_fan(ring)):
		return []
	return [["Lend a fan to ring %s" % theirs, "fan", break_their_fan], ["Shut ring %s down" % theirs, "shut", live_alone]]

func said() -> String:
	match beat():
		Beat.BROKEN: return "Practice: ring %s's fan is broken. CO₂ gathers there. Our fan fits." % theirs
		Beat.LENT: return "Ring %s breathes again. Now CO₂ gathers here." % theirs
		Beat.GATHERED: return "One ring holds all twelve. Same parts in both, so each can save the other."
		Beat.ALONE: return "Ring %s is shut down. Ring %s keeps all twelve alive. Clean water lasts about %d days." % [theirs, mine, water_lasts_days()]
	return ""
