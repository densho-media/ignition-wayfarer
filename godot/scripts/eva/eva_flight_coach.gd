class_name WfFlightCoach
extends RefCounted
## A first visitor's three short lines for easy flight on a touch screen: fly, turn, let go. The first stays until it is done, the
## others until they are done or read, and none comes again.

const FLY_FOR_S := 1.5
const TURN_FOR_S := 0.8
const STILL_M_S := 0.1
const READ_AFTER_S := 8.0

static var learned := {}

var _done_s := {"fly": 0.0, "turn": 0.0}
var _shown_s := {"turn": 0.0, "stop": 0.0}
var _was_fast := false

func watch(t_in: Vector3, r_in: Vector3, speed_m_s: float, flies: bool, dt: float) -> void:
	if learned.has("fly"):
		for what in ["turn", "stop"]:
			if not learned.has(what):
				_shown_s[what] += dt
				if _shown_s[what] >= READ_AFTER_S:
					learned[what] = true
				break
	if not flies or t_in == Vector3.ZERO and r_in == Vector3.ZERO and not _was_fast:
		return
	_count("fly", t_in, FLY_FOR_S, dt)
	_count("turn", r_in, TURN_FOR_S, dt)
	_was_fast = _was_fast or speed_m_s > 0.5
	if _was_fast and t_in == Vector3.ZERO and speed_m_s < STILL_M_S:
		learned["stop"] = true
		_was_fast = false

func _count(what: String, stick: Vector3, long_enough_s: float, dt: float) -> void:
	if stick != Vector3.ZERO:
		_done_s[what] += dt
		if _done_s[what] >= long_enough_s:
			learned[what] = true

func line(goal: String, holds: bool, fly_there: String) -> String:
	if not learned.has("fly"):
		return "%sLeft thumb up: fly to %s." % ["You hold the rail. " if holds else "", goal] + (" Or press %s." % fly_there if fly_there != "" else "")
	if not learned.has("turn"):
		return "Right thumb: turn. You fly where you look."
	return "" if learned.has("stop") else "Lift your thumbs and you stop."
