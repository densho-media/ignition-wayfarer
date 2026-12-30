class_name WfAtlasSheet
extends WfTrainingConsole
## The Atlas as a picture: both rings with the explored bays lit and the rules beside them, and each rule as a scene in which a visitor tries to
## break it. Any rule can be picked up, met or not. Use does what the marked place does, Esc goes a step back.

signal left

var atlas: WfAtlas
var points: WfAtlasPoints
var rule: WfAtlasRule = null            # null: the map of the rings
var tried := WfAtlasRule.NO_TRY
var _has_tried := {}
var _picked := {}
var _is_met_in_its_bay := false
var _main: Array = []

func _init(of: WfAtlas, stands_among: WfAtlasPoints) -> void:
	super()
	atlas = of
	points = stands_among
	left_by_key.connect(step_back)

func open_at_the_map() -> void:
	_is_met_in_its_bay = false
	_picked.clear()
	_show_the_map()

func open_at_rule(shown: WfAtlasRule) -> void:
	pick_up(shown)
	_is_met_in_its_bay = true
	_show_the_rule()

func leave() -> void:
	close()
	left.emit()

func step_back() -> void:
	if tried != WfAtlasRule.NO_TRY:
		attempt(tried)
	elif rule != null and not _is_met_in_its_bay:
		_show_the_map()
	else:
		leave()

func press_the_main() -> void:
	_main[1].call()

func main_name() -> String:
	return _main[0].text

func pick_up(shown: WfAtlasRule) -> void:
	rule = shown
	tried = WfAtlasRule.NO_TRY
	_has_tried.clear()
	_picked[shown] = true
	_show_the_rule()

## Trying the same thing again lets go of it.
func attempt(i: int) -> void:
	tried = WfAtlasRule.NO_TRY if tried == i else i
	_has_tried[i] = true
	_show_the_rule()

func _show_the_map() -> void:
	rule = null
	tried = WfAtlasRule.NO_TRY
	var choices := []
	for i in atlas.rules.size():
		var shown: WfAtlasRule = atlas.rules[i]
		var place := WfMenuPlace.make(shown.name, shown.icon, WfAtlasMapPicture.spot_of(shown), shown.room.left(1).to_upper() + shown.room.substr(1),
			WfMenuPlace.Tone.ON if atlas.is_met(shown) else WfMenuPlace.Tone.PLAIN if atlas.can_be_met(shown) else WfMenuPlace.Tone.OFF)
		choices.append([place, pick_up.bind(shown)])
	var next := atlas.rules.find_custom(func(shown): return not _picked.has(shown))
	_show_choices("Atlas", "Pick up a rule and try to break it. It lights up once you meet it in its own bay.", WfAtlasMapPicture.new(atlas, points), choices, maxi(next, 0))

func _show_the_rule() -> void:
	var choices := []
	for i in rule.tries.size():
		var one: Dictionary = rule.tries[i]
		choices.append([WfMenuPlace.make(one["name"], one["icon"], "", "", WfMenuPlace.Tone.ON if tried == i else WfMenuPlace.Tone.PLAIN), attempt.bind(i)])
	choices.append([WfMenuPlace.make("Done", "back"), leave] if _is_met_in_its_bay else [WfMenuPlace.make("Put it back", "back"), _show_the_map])
	var next := range(rule.tries.size()).filter(func(i): return not _has_tried.has(i))
	var marked: int = next[0] if not next.is_empty() else choices.size() - 1
	if tried != marked:
		choices[marked][0].tone = WfMenuPlace.Tone.MAIN
	var said: String = rule.says if tried == WfAtlasRule.NO_TRY else rule.tries[tried]["said"]
	_show_choices(rule.name, said + "\n" + atlas.where_to_meet(rule), WfAtlasRulePicture.new(rule, tried), choices, marked)

func _show_choices(head: String, said_now: String, picture: WfMenuPicture, choices: Array, marked: int) -> void:
	_main = choices[marked]
	show_page(head, said_now, picture, choices + [[WfMenuPlace.make("Close", "close", CLOSE), leave]])
	if not WfInput.uses_touch_labels():
		tell_keys("[Left arrow] [Right arrow] choose   [%s] do it   [Esc] %s" % [WfInput.label("exc.use"), "close" if rule == null else "back"])
	choose(marked)

func _process(dt: float) -> void:
	super(dt)
	if visible:
		keep_layout()
