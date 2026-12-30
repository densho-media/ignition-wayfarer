class_name WfSuitView
extends WfTrainingConsole
## A space suit taken apart layer by layer and put back together (#394). Any suit stand opens it with `WfSuitView.open_over(hud, climb_in)`;
## `climb_in` is what the stand does with a visitor who is ready to go, and left out where nobody can go out from there. For each layer the drawing shows what it
## keeps out or in, and with the layer beside the suit what happens without it. It holds no state of the ship.

signal closed

const WHOLE := -1
const PERSPECTIVE := "exterior"         # whose package carries the suit

var climb_in := Callable()
var layer := WHOLE                      # the chosen one, in the order of WfSuitLayers
var off := false                        # it has been taken off and floats beside the suit
var together_again := false
var stage := WfSuitStage.new()
var _main := 0
var _second := -1

static func open_over(hud: CanvasLayer, on_climb_in := Callable()) -> WfSuitView:
	var view := WfSuitView.new()
	view.climb_in = on_climb_in
	view.stand_over(hud)
	view._open()
	return view

func _init() -> void:
	super()
	name = "SuitView"
	left_by_key.connect(leave)

func _open() -> void:
	show_page("Space suit", "Bringing the suit ...", WfMenuPicture.new(), [_closing()])
	if not await WfPacks.ensure(PERSPECTIVE):
		leave()
		return
	if not is_inside_tree():
		return
	add_child(stage)
	move_child(stage, 0)
	show_state()

func is_open() -> bool:
	return visible and not is_queued_for_deletion()

func leave() -> void:
	if not is_open():
		return
	close()
	closed.emit()
	get_parent().queue_free()

func at_the_end() -> bool:
	return layer == WfSuitLayers.count() - 1 and off

# what can be done ---------------------------------------------------------------------------------------------------------------------------------

func look_at_layer(index: int) -> void:
	layer = index
	off = false
	together_again = false
	show_state()

func take_off() -> void:
	off = true
	show_state()

func put_back() -> void:
	off = false
	show_state()

func put_together() -> void:
	layer = WHOLE
	off = false
	together_again = true
	show_state()

func _climb_in() -> void:
	var goes := climb_in
	leave()
	goes.call()

## Use and Ops of the walk, for a hand on the keys.
func use() -> void:
	_press_choice(_main)

func ops() -> void:
	_press_choice(_second)

func _press_choice(index: int) -> void:
	if index >= 0 and index < _choices.size():
		(_choices[index] as WfMenuPlace).pressed.emit()

# what is shown ------------------------------------------------------------------------------------------------------------------------------------

func show_state() -> void:
	var picture := WfSuitPicture.new(stage)
	var choices := range(WfSuitLayers.count()).map(func(i): return [_place_of(i), look_at_layer.bind(i)])
	_main = choices.size()
	_second = -1
	if layer == WHOLE:
		choices.append_array(_choices_of_the_whole_suit())
		stage.show_suit(0, false, together_again, together_again)
		show_page("Space suit", _words_of_the_whole_suit(), picture, choices)
	else:
		var row: Dictionary = WfSuitLayers.ALL[layer]
		picture.chosen = row["id"]
		picture.section.layer = row["id"]
		picture.section.there = not off
		picture.section.calm = WfWebPage.reduced_motion()
		picture.open_values = row.get("open", []).map(func(value): return "%s: open" % value[1]) if not off else []
		choices.append_array(_choices_of_the_layer())
		stage.show_suit(layer + 1 if off else layer, off, row.get("seen_from_behind", false), false)
		show_page(("Without the %s" % row["name"].to_lower()) if off else row["name"], row["without" if off else "with"], picture, choices)
	choose(_main)

func _place_of(index: int) -> WfMenuPlace:
	var row: Dictionary = WfSuitLayers.ALL[index]
	var tones := WfMenuPlace.Tone
	var gone := layer != WHOLE and (index < layer or index == layer and off)
	return WfMenuPlace.make(row["name"], row["icon"], row["id"], "", tones.ON if index == layer else tones.OFF if gone else tones.PLAIN)

func _words_of_the_whole_suit() -> String:
	if not stage.ok and stage.is_node_ready():
		return "The suit's model is missing here. Its six layers can still be read."
	if together_again:
		return "All six layers are on again. The backpack is the door: it stands open for you."
	return "Six layers keep you alive outside. Take them off one by one."

func _choices_of_the_whole_suit() -> Array:
	if not together_again:
		return [_choice("Take it apart", "part_out", look_at_layer.bind(0), WfMenuPlace.Tone.MAIN), _closing()]
	_second = _main + 1 if climb_in.is_valid() else _main
	var again := _choice("Take it apart again", "again", look_at_layer.bind(0))
	return ([_choice("Climb in", "part_in", _climb_in, WfMenuPlace.Tone.MAIN)] if climb_in.is_valid() else []) + [again, _closing()]

func _choices_of_the_layer() -> Array:
	var is_body: bool = WfSuitLayers.ALL[layer]["id"] == WfSuitLayers.BODY
	if not off:
		return [_choice("Step out" if is_body else "Take it off", "part_out", take_off, WfMenuPlace.Tone.MAIN), _closing()]
	_second = _main + 1
	var onward := _choice("Put it all back on", "part_in", put_together, WfMenuPlace.Tone.MAIN) if at_the_end() \
		else _choice("Next: %s" % WfSuitLayers.ALL[layer + 1]["name"].to_lower(), "next", look_at_layer.bind(layer + 1), WfMenuPlace.Tone.MAIN)
	return [onward, _choice("Step back in" if is_body else "Put it back", "part_in", put_back), _closing()]

func _choice(said: String, icon: String, what: Callable, tone := WfMenuPlace.Tone.PLAIN) -> Array:
	return [WfMenuPlace.make(said, icon, "", "", tone), what]

func _closing() -> Array:
	return [WfMenuPlace.make("Close", "close", CLOSE), leave]
