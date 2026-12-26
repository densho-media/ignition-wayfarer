class_name WfDelayExercise
extends WfPlacesExercise
## A question to the Earth (#253): three faults run on while the question and its answer cross the distance at the speed of light.

const SHOWN_FOR_S := 9.0

func _get_ready() -> void:
	_stand_there()

func _run_lasts_s() -> float:
	return SHOWN_FOR_S

func _answer_after_s() -> float:
	return 2.0 * voyage.light_time_to_earth_s()

func _outcome() -> Dictionary:
	return {"answer_s": _answer_after_s()}

func _faults() -> Array:
	return numbers["faults"]

func _too_late(answer_s: float) -> Array:
	return _faults().filter(func(fault): return answer_s > float(fault["limit_s"]))

func _card_ask() -> Dictionary:
	return {"words": "Three things break at once, and you ask the Earth what to do. Where is the ship? Set now: %s." % place_name(),
		"use": "Send the question", "ops": "Other place", "bars": _bars_of_the_tries(), "certainty": "Made-up faults. The time each one leaves comes from the ship's own models."}

func _card_run() -> Dictionary:
	var out := run_share() < 0.5
	return {"words": "Your question is on its way to the Earth." if out else "The Earth answered at once. The answer is on its way back.", "use": "Skip ahead",
		"bars": [["Question" if out else "Answer", fposmod(run_share() * 2.0, 1.0), span(run_share() * _answer_after_s()), -1.0]] + _fault_bars(run_share() * _answer_after_s())}

func _fault_bars(passed_s: float) -> Array:
	return _faults().map(func(fault): return [fault["name"], minf(1.0, passed_s / float(fault["limit_s"])), span(fault["limit_s"]), 1.0])

func _card_result() -> Dictionary:
	return super().merged({"bars": _fault_bars(_this_try()["answer_s"]),
		"certainty": "Physics: nothing is faster than light. The planets move, so the distances change. Bars: how much of the time each fault leaves is gone."}, true)

func _result_words() -> String:
	var did := _this_try()
	var late := _too_late(did["answer_s"]).size()
	var told := ["All three can wait for advice.", "One of the three could not wait for it.", "Two of the three could not wait for it.", "None of the three could wait for it."]
	return "At %s the answer comes after %s. %s%s" % [place_name(int(did["option"])), span(did["answer_s"]), told[late],
		"" if late == 0 else " Out here the crew decides, and the Earth hears of it later."]

func _bar(did: Dictionary) -> Array:
	return [_heading(int(did["option"])), float(_too_late(did["answer_s"]).size()) / _faults().size(), "%s, %d too late" % [span(did["answer_s"]), _too_late(did["answer_s"]).size()], -1.0]

static func span(seconds: float) -> String:
	if seconds < 10.0:
		return "%.1f s" % seconds
	if seconds < 100.0:
		return "%d s" % roundi(seconds)
	if seconds < 5400.0:
		return "%d min" % roundi(seconds / 60.0)
	return "%.1f h" % (seconds / 3600.0) if seconds < 48.0 * 3600.0 else "%d days" % roundi(seconds / WfVoyage.DAY_S)

func _readings() -> Array:
	return ["The Earth is %s away" % WfFlightModel.dist_text(voyage.light_time_to_earth_s() * voyage.c_light), "Light takes %s one way" % span(voyage.light_time_to_earth_s())]
