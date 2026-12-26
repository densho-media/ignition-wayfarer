class_name WfBurnExercise
extends WfFlightExercise
## A first burn for whoever takes the helm (#253): how long the main engine runs, and what that buys. Flown by the helm's own flight model.
## A training burn; it is not the ship's historic First Ignition.

const COURSE_FOR := "MARS"
const SHOWN_FOR_S := 9.0

var _ready_to_light := {}
var _lit := {}

func _options() -> int:
	return (numbers["hours"] as Array).size()

func _first_option() -> int:
	return 1

func _hours(which := option) -> int:
	return int(numbers["hours"][which])

func _length(which := option) -> String:
	return "1 hour" if _hours(which) == 1 else "%d hours" % _hours(which)

func _get_ready() -> void:
	if _ready_to_light.is_empty():
		voyage.fly_to_the_ignition(COURSE_FOR)
		_ready_to_light = voyage.save()
	else:
		voyage.restore(_ready_to_light)
	voyage.burn_ends_t = INF
	voyage.paused = true
	_lit = voyage.sample()

func _run_lasts_s() -> float:
	return SHOWN_FOR_S

func _run_begins() -> void:
	voyage.burn_ends_t = voyage.t + _hours() * 3600.0
	voyage.pace = _hours() * 3600.0 / SHOWN_FOR_S
	voyage.paused = false

func _run_on() -> void:
	if voyage.met < voyage.burn_ends_t:
		run_s = minf(run_s, SHOWN_FOR_S * 0.999)

func _run_ends() -> void:
	voyage.pace = 1.0
	while voyage.t < voyage.burn_ends_t or voyage.phase == "BURN":
		voyage.step()
	voyage.met = voyage.burn_ends_t

func engine_share() -> float:
	return voyage.last_thrust if beat == "run" else 0.0

func _gained_m_s() -> float:
	return float(voyage.sample()["dv"]) - float(_lit["dv"])

func _burned_kg() -> float:
	return float(_lit["m"]) - float(voyage.sample()["m"])

func _pull_g() -> float:
	return voyage.thrust_n / float(voyage.sample()["m"]) / float(numbers["standard_gravity_m_s2"])

func _outcome() -> Dictionary:
	return {"gained_m_s": _gained_m_s(), "burned_kg": _burned_kg(), "stop_s": _seconds_to_stop()}

func _seconds_to_stop() -> float:
	return float(voyage.sample()["m"]) * (1.0 - exp(-_gained_m_s() / float(voyage.sc["ship"]["ve_m_s"]))) / voyage.mdot

func _card_ask() -> Dictionary:
	return {"words": "The ship is clear of the Yard and points along its course. How long should the engine run? Set now: %s." % _length(),
		"use": "Light the engine", "ops": "Other length", "bars": _bars_of_the_tries(), "certainty": "A training burn. It is not the ship's First Ignition."}

func _card_run() -> Dictionary:
	return {"words": "The engine pushes softly: things fall toward the stern with %.2f of their weight on Earth. But it does not stop pushing." % _pull_g(), "use": "Skip ahead",
		"bars": [["Burn", run_share(), _length(), -1.0], ["Speed gained", _gained_m_s() / _most_m_s(), _km_s(_gained_m_s()), -1.0]]}

func _card_result() -> Dictionary:
	return super().merged({"certainty": "Our flight model with this ship's masses and thrust. Target: no engine has shown such a fast exhaust yet."})

func _result_words() -> String:
	var did := _this_try()
	return "%s: %s faster, for %s t of propellant. To stop again, the engine must burn almost as long once more. Our cruise takes %d days of this." % [
		_length(int(did["option"])), _km_s(did["gained_m_s"]), short_number(float(did["burned_kg"]) / 1000.0), roundi(float(numbers["full_burn_s"]) / WfVoyage.DAY_S)]

func _most_m_s() -> float:
	return voyage.thrust_n / float(_lit["m"]) * float((numbers["hours"] as Array).max()) * 3600.0

static func _km_s(speed_m_s: float) -> String:
	return "%s km/s" % short_number(speed_m_s / 1000.0)

func _bar(did: Dictionary) -> Array:
	return [_length(int(did["option"])), float(did["gained_m_s"]) / _most_m_s(), _km_s(did["gained_m_s"]), -1.0]

func _readings() -> Array:
	return ["Engine %s" % ("on" if engine_share() > 0.0 else "off"), "The Yard is %s away" % WfFlightModel.dist_text(voyage.yard_distance_m(voyage.sample()))]
