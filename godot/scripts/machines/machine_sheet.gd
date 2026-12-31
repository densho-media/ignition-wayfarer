class_name WfMachineSheet
extends WfTrainingConsole
## The panel of any machine (WfMachine): Touch (the lever, the dial and the people), Open (its parts) and a part's reason. A finger, the mouse
## or the keys; Use does what the marked place does, Esc goes a step back.

signal left

enum Page {TOUCH, OPEN, PART}

const ALL_SEEN := -1

var machine: WfMachine
var live: WfLiveRing
var page := Page.TOUCH
var part := 0
var _seen := {}
var _main: Array = []
var _levers: Array = []
var _pulled := 0
var _drawn_as := ""

func _init(shared: WfLiveRing) -> void:
	super()
	live = shared
	left_by_key.connect(step_back)

func open_at(of: WfMachine) -> void:
	machine = of
	page = Page.TOUCH
	_seen.clear()
	_pulled = 0
	show_state()

func leave() -> void:
	close()
	left.emit()

func step_back() -> void:
	match page:
		Page.TOUCH: leave()
		Page.OPEN: turn_to(Page.TOUCH)
		Page.PART: turn_to(Page.OPEN)

func turn_to(next: Page) -> void:
	page = next
	show_state()

func press_the_main() -> void:
	_main[1].call()

func main_name() -> String:
	return _main[0].text

func show_state() -> void:
	match page:
		Page.TOUCH:
			_show_the_levers(_pulled)
		Page.OPEN:
			_show_the_parts()
		Page.PART:
			var shown: WfMachinePart = machine.parts()[part]
			_show_choices(shown.name, shown.why, WfReasonPicture.new(shown), [
				[WfMenuPlace.make("Next part" if _next_unseen() != ALL_SEEN else "All parts", "next", "", "", WfMenuPlace.Tone.MAIN), _go_on],
				[WfMenuPlace.make("Back", "back"), turn_to.bind(Page.OPEN)]])

func _show_the_levers(in_focus: int) -> void:
	_drawn_as = machine.state_now()
	_levers = machine.levers()
	var stays := mini(_pulled, _levers.size() - 1)
	if in_focus == _pulled:
		in_focus = stays
	_pulled = stays
	var choices := range(_levers.size()).map(func(i): return [_levers[i][0], pull.bind(i)])
	_show_choices(machine.name, machine.said(), machine.touch_picture(), choices + [[WfMenuPlace.make("Open it", "part_out"), turn_to.bind(Page.OPEN)]] + machine.more_to_touch(leave) + _panel_beside())
	_main = choices[_pulled]
	choose(in_focus)

func _panel_beside() -> Array:
	var beside := machine.turns_to()
	return [[beside[0], open_at.bind(beside[1])]] if not beside.is_empty() else []

func _show_the_parts() -> void:
	var parts := machine.parts()
	var choices := []
	for i in parts.size():
		choices.append([WfMenuPlace.make(("✓ " if _seen.has(i) else "") + parts[i].name, parts[i].icon, "part %d" % i), look_at_part.bind(i)])
	var back := [WfMenuPlace.make("Put it together", "part_in"), turn_to.bind(Page.TOUCH)]
	if _next_unseen() == ALL_SEEN:
		back[0].tone = WfMenuPlace.Tone.MAIN
	else:
		choices[_next_unseen()][0].tone = WfMenuPlace.Tone.ON
	_show_choices(machine.name, machine.opened_says(), machine.opened_picture(not _seen.is_empty()), choices + [back])

func _show_choices(head: String, said_now: String, picture: WfMenuPicture, choices: Array) -> void:
	var marked := choices.find_custom(func(choice): return choice[0].tone in [WfMenuPlace.Tone.MAIN, WfMenuPlace.Tone.ON])
	_main = choices[marked]
	show_page(head, said_now, picture, choices + [[WfMenuPlace.make("Close", "close", CLOSE), leave]])
	if not WfInput.uses_touch_labels():
		tell_keys("[Left arrow] [Right arrow] choose   [%s] do it   [Esc] %s" % [WfInput.label("exc.use"), "close" if page == Page.TOUCH else "back"])
	choose(marked)

func look_at_part(i: int) -> void:
	part = i
	_seen[i] = true
	turn_to(Page.PART)

func _next_unseen() -> int:
	for i in machine.parts().size():
		if not _seen.has(i):
			return i
	return ALL_SEEN

func _go_on() -> void:
	if _next_unseen() == ALL_SEEN:
		turn_to(Page.OPEN)
	else:
		look_at_part(_next_unseen())

func pull(lever: int) -> void:
	_pulled = machine.lever_after(lever)
	_levers[lever][1].call()
	show_state()

func _is_being_pressed() -> bool:
	return _choices.any(func(place): return place.button_pressed)

func _process(dt: float) -> void:
	super(dt)
	if live.ready():
		_let_time_pass(dt)
	if not visible:
		return
	if page == Page.TOUCH:
		if _drawn_as != machine.state_now() and not _is_being_pressed():
			_show_the_levers(maxi(index_in_focus(), 0))
		elif words.text != machine.said():
			words.text = machine.said()
	elif page == Page.OPEN:
		(map.picture as WfMachineOpened).draw_out(dt)
	keep_layout()

func _let_time_pass(dt: float) -> void:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING or visible and machine.waits():
		return
	var is_watched := visible and page == Page.TOUCH
	if not is_watched or not machine.goes_its_own_pace(dt):
		live.pass_time(dt, machine.pace_h_s() * WfLiveRing.HOUR_S if is_watched else live.unwatched_s_per_s)

func _unhandled_input(e: InputEvent) -> void:
	super(e)
	if visible and e.is_action_pressed("exc.ops"):
		get_viewport().set_input_as_handled()
		if page == Page.TOUCH:
			turn_to(Page.OPEN)
		else:
			step_back()
