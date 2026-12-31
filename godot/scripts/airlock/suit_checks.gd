class_name WfSuitChecks
extends WfTrainingConsole
## The checks before the airlock as one drawing of the suit: a press shows a check and why it is made, the bright place goes on. Which checks
## there are is training content (PROTOTYPE); the suit's real pressures, supplies and leak rate are OPEN, so none is shown.

signal released
signal climbs_out

const CHECKS := [
	{"spot": WfSuitCheckPicture.BACK, "icon": "shut", "name": "Back shut", "what": "The back you climbed in through is shut and its latch holds.", "why": "It is the only way in, and the largest opening of the suit."},
	{"spot": WfSuitCheckPicture.OXYGEN, "icon": "tank", "name": "Oxygen flows", "what": "Oxygen from your own pack reaches the helmet.", "why": "From here the hose of the stand comes off, and you breathe what you carry."},
	{"spot": WfSuitCheckPicture.LEAK, "icon": "readings", "name": "Suit stays tight", "what": "The suit swells a little, and nothing gets out.", "why": "A leak found here costs a minute. Outside it costs the oxygen for the way back."}]
const OPEN_VALUES := "How much oxygen, pressure and leak this suit really has is still open, so no figures are shown."

var suit := 0
var leads_to := "To the airlock"
var back_open := 1.0
var passed := []
var _testing := -1
var _tested_s := 0.0
var _check_s := 1.0
var _drawn := WfSuitCheckPicture.new()
var _shown := -1

func begin_for(p_suit: int, check_s: float) -> void:
	suit = p_suit
	_check_s = check_s
	passed.clear()
	_testing = -1
	_shown = -1
	_lay_out()

func ready_to_go() -> bool:
	return passed.size() == CHECKS.size()

func testing() -> bool:
	return _testing >= 0

func step(dt: float) -> void:
	if not visible or _testing < 0:
		return
	_tested_s += dt
	if _tested_s < _check_s:
		return
	passed.append(CHECKS[_testing]["spot"])
	_testing = _testing + 1 if _testing + 1 < CHECKS.size() else -1
	_tested_s = 0.0
	_shown = _testing
	_lay_out()

## What Use does: the bright place.
func go_on() -> void:
	if ready_to_go():
		released.emit()
	elif not testing():
		_testing = passed.size()
		_tested_s = 0.0
		_shown = _testing
		_lay_out()

func go_on_label() -> String:
	return "" if testing() else leads_to if ready_to_go() else "Check the suit"

func explain(check: int) -> void:
	_shown = check
	_lay_out()

func _lay_out() -> void:
	_drawn = WfSuitCheckPicture.new()
	_drawn.back_open = back_open
	_drawn.passed = passed
	_drawn.testing = CHECKS[_testing]["spot"] if testing() else ""
	var choices := []
	for i in CHECKS.size():
		var done: bool = CHECKS[i]["spot"] in passed
		var tone := WfMenuPlace.Tone.ON if i == _testing or i == _shown else WfMenuPlace.Tone.PLAIN
		choices.append([WfMenuPlace.make((WfMenuPlace.DONE if done else "") + CHECKS[i]["name"], CHECKS[i]["icon"], CHECKS[i]["spot"], "", tone), explain.bind(i)])
	choices.append([WfMenuPlace.make("Climb out", "back"), climbs_out.emit])
	if go_on_label() != "":
		choices.append([WfMenuPlace.make(go_on_label(), "outside" if ready_to_go() else "run", "", "", WfMenuPlace.Tone.MAIN), go_on])
	show_page("Suit %d" % (suit + 1), _words(), _drawn, choices)
	choose(choices.size() - 1)

func _words() -> String:
	if _shown >= 0:
		return "%s %s" % [CHECKS[_shown]["what"], CHECKS[_shown]["why"]]
	return "Tight and breathing. The stand lets go." if ready_to_go() else "You are in. Three checks before you go. " + OPEN_VALUES
