class_name WfClockReached
extends RefCounted
## How fast the mission clock really runs on this device: the mission time gained against the time that passed for the visitor, so also what
## slow pictures cost when Godot leaves out physics steps.

const MEASURED_OVER_S := 2.0
const FALLS_SHORT_BELOW := 0.9
const LEAST_SHOWN := 0.1

var share := 1.0                         # of the time warp that is set
var _what_runs := []
var _met := 0.0
var _at_us := 0
var _gained_s := 0.0
var _asked_s := 0.0
var _measured_s := 0.0

## Once per picture. `what_runs` names the flight and its setting: another one begins a new measurement.
func look(met: float, warp: float, what_runs: Array, now_us := Time.get_ticks_usec()) -> void:
	if what_runs != _what_runs or met < _met:
		_what_runs = what_runs
		share = 1.0
		_begin()
	else:
		var passed_s := (now_us - _at_us) * 1e-6
		_measured_s += passed_s
		_asked_s += passed_s * warp
		_gained_s += met - _met
		if _measured_s >= MEASURED_OVER_S:
			share = _gained_s / _asked_s
			_begin()
	_met = met
	_at_us = now_us

func _begin() -> void:
	_gained_s = 0.0
	_asked_s = 0.0
	_measured_s = 0.0

## " (this device reaches 440,000×)", or "" while the clock keeps up.
func note(warp: float) -> String:
	var reached := share * warp
	return " (this device reaches %s×)" % speed_text(reached) if reached < minf(FALLS_SHORT_BELOW * warp, WfVoyage.one_digit(warp)) else ""

static func speed_text(warp: float) -> String:
	if warp < LEAST_SHOWN:
		return "less than %.1f" % LEAST_SHOWN
	if warp < 10.0:
		return "%.1f" % warp
	return WfFlightModel._num(snappedf(warp, pow(10.0, floorf(log(warp) / log(10.0) + 1e-9) - 1.0)))
