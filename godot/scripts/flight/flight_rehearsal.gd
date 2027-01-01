class_name WfFlightRehearsal
extends RefCounted
## When each part of the flight begins. A copy of the voyage flies the same steps ahead of the visitor, a few in every picture, so a countdown
## ends on the moment the part really begins. Whatever changes the course starts it anew; the visitor's own flight is only read.

const BUDGET_US := 1500
const MOST_STEPS := 40000
const CHANGES_THE_FLIGHT := ["go", "guide", "throttle", "yaw", "pitch", "back", "berth"]

var begins: Array = []                   # [phase, mission time], in the order they come
var done := false
var steps := 0
var _ahead: WfVoyage = null
var _flown_by: WfVoyage = null
var _course := []

func follow(voyage: WfVoyage) -> void:
	var course := [voyage.target, voyage.phase == "HAND", _last_change(voyage)]
	if voyage != _flown_by or course != _course or _missed_a_part(voyage):
		_flown_by = voyage
		_course = course
		_begin()
	_fly_on()

## The next part after this moment: [phase, mission time], or [] while it is not known yet.
func next_part(now: float) -> Array:
	for part in begins:
		if part[1] > now:
			return part
	return []

func begin_of(phase: String, now: float) -> float:
	for part in begins:
		if part[0] == phase and part[1] > now:
			return part[1]
	return NAN

func _begin() -> void:
	begins = []
	steps = 0
	done = _flown_by.target == "" or not _flown_by.phase in WfVoyage.UNDER_WAY + ["TOW"]
	_ahead = null if done else _flown_by.copy() as WfVoyage
	if _ahead != null:
		_ahead.log.clear()

func _fly_on() -> void:
	var began := Time.get_ticks_usec()
	while not done and Time.get_ticks_usec() - began < BUDGET_US:
		_ahead.step()
		steps += 1
		for entry in _ahead.log:
			if entry[1] == "phase":
				begins.append([entry[2], float(entry[0])])
		_ahead.log.clear()
		done = _ahead.phase in ["PORT", "LOST"] or steps >= MOST_STEPS
	if done:
		_ahead = null

## True when the flight is in a part that the copy did not foresee.
func _missed_a_part(voyage: WfVoyage) -> bool:
	return done and not begins.is_empty() and voyage.phase in WfVoyage.UNDER_WAY and next_part(voyage.met).is_empty()

static func _last_change(voyage: WfVoyage) -> Array:
	for i in range(voyage.log.size() - 1, -1, -1):
		if voyage.log[i][1] in CHANGES_THE_FLIGHT:
			return voyage.log[i]
	return []
