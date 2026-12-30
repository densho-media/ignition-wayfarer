class_name WfDaysAhead
extends RefCounted
## Days in seconds for a panel whose story is slower than the ring's air: the live ring's water, waste and food go ahead in whole hours while its
## air and heat wait.

const TURNS_A_SECOND := 8.0

var days_a_second := 1.0
var _owed_days := 0.0

static func at_pace(days: float) -> WfDaysAhead:
	var pace := WfDaysAhead.new()
	pace.days_a_second = days
	return pace

func go(live: WfLiveRing, frame_s: float) -> void:
	_owed_days += minf(frame_s, WfLiveRing.LONGEST_FRAME_S) * days_a_second
	var turn_h := maxi(int(days_a_second * 24.0 / TURNS_A_SECOND), 1)
	if _owed_days * 24.0 >= turn_h:
		var hours := floori(_owed_days * 24.0)
		_owed_days -= hours / 24.0
		live.provide(["ahead", hours / 24.0])

func in_words() -> String:
	return "1 s = %d days" % roundi(days_a_second) if days_a_second > 1.0 else "1 s = %d h" % roundi(days_a_second * 24.0)
