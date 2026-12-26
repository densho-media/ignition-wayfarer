class_name WfFlightExercise
extends WfHelmExercise
## The five short exercises on distance and speed (#253): a first burn, a question to the Earth, sunlight far out, the propellant to come home
## and a grain of dust. Each lets the visitor set one thing, shows what follows and keeps the earlier tries beside it. They run as short
## assignments (WfAssignments) on a WfPracticeVoyage; their numbers come from src/wayfarer/flight_exercises.py.

const MOST_BARS_ON_A_PHONE := 3

var voyage: WfPracticeVoyage
var numbers := {}
var option := 0
var run_s := 0.0
var _calm := WfWebPage.reduced_motion()

static func asked() -> WfFlightExercise:
	match WfAssignments.under_way():
		"burn": return WfBurnExercise.new()
		"delay": return WfDelayExercise.new()
		"sunlight": return WfSunlightExercise.new()
		"return": return WfReturnExercise.new()
		"dust": return WfDustExercise.new()
	return null

static func available() -> bool:
	return WfSession.flight is WfVoyage and WfSession.flight.ok and not WfPracticeVoyage.load_exercises().is_empty()

func _begin() -> void:
	numbers = WfPracticeVoyage.load_exercises()[WfAssignments.under_way()]
	var own := WfSession.flight as WfVoyage
	voyage = WfPracticeVoyage.new()
	voyage.setup_with(own.sc, own.tracks.catalogue)
	kept.merge({"tries": [], "option": _first_option(), "beat": "ask"})
	option = int(kept["option"])
	beat = "result" if kept["beat"] == "result" and not _tries().is_empty() else "ask"
	_get_ready()

func keep() -> void:
	super()
	kept["option"] = option

func flown() -> WfVoyage:
	return voyage

func _tries() -> Array:
	return kept["tries"]

func _this_try() -> Dictionary:
	return _tries().back()

# --------------------------------------------------------------------------------------------------------- what each exercise fills in

func _options() -> int:
	return 1

func _first_option() -> int:
	return 0

## Puts the ship where the next try begins.
func _get_ready() -> void:
	pass

func _run_lasts_s() -> float:
	return 1.0

func _run_begins() -> void:
	pass

func _run_on() -> void:
	pass

func _run_ends() -> void:
	pass

## What the try came to, as numbers that outlast a reload.
func _outcome() -> Dictionary:
	return {}

func _result_words() -> String:
	return ""

func _bar(_try: Dictionary) -> Array:
	return []

# ------------------------------------------------------------------------------------------------------------------------------- each step

func _physics_process(dt: float) -> void:
	voyage.tick(dt)
	if beat != "run":
		return
	run_s += dt
	_run_on()
	if run_s >= _run_lasts_s():
		_finish_the_run()

func run_share() -> float:
	return clampf(run_s / _run_lasts_s(), 0.0, 1.0)

func _finish_the_run() -> void:
	run_s = _run_lasts_s()
	_run_ends()
	var done := _outcome().merged({"option": option})
	kept["tries"] = _tries().filter(func(before): return int(before["option"]) != option) + [done]
	beat = "result"
	WfAssignments.finish(_result_words())

func use() -> void:
	match beat:
		"ask":
			beat = "run"
			run_s = 0.0
			_run_begins()
		"run": _finish_the_run()
		"result":
			_choose(_next_untried())
			beat = "ask"

func ops() -> void:
	match beat:
		"ask": _choose((option + 1) % _options())
		"result": _helm.end_practice()

func _choose(which: int) -> void:
	option = which
	_get_ready()

func _next_untried() -> int:
	var tried := _tries().map(func(before): return int(before["option"]))
	for further in range(1, _options()):
		if not (option + further) % _options() in tried:
			return (option + further) % _options()
	return (option + 1) % _options()

# ------------------------------------------------------------------------------------------------------------------------------- the card

func _bars_of_the_tries() -> Array:
	var shown := _tries()
	if WfInput.compact():
		shown = shown.slice(-MOST_BARS_ON_A_PHONE)
	shown = shown.duplicate()
	shown.sort_custom(func(a, b): return a["option"] < b["option"])
	return shown.map(_bar)

func _card_result() -> Dictionary:
	return {"words": _result_words(), "use": "Try another", "ops": _leaving(), "bars": _bars_of_the_tries()}

func readings() -> String:
	return "\n".join(["TRAINING · %s" % WfAssignments.title()] + _readings())

func _readings() -> Array:
	return []

func record() -> Dictionary:
	return {"beat": beat, "option": option, "tries": _tries()}

static func grouped(x: float) -> String:
	return WfFlightModel._num(roundf(x))

## Three digits at most: 1,361, 51.2 or 0.015.
static func short_number(x: float) -> String:
	if x >= 100.0:
		return grouped(x)
	return String.num(x, 1 if x >= 1.0 else 1 - floori(log(x) / log(10.0)) if x > 0.0 else 0)
