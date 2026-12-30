class_name WfMakingSheet
extends WfMachineSheet
## The panel of the machines, and of the making rooms (WfMakingRoom): the work step by step, and the rule behind it as a picture.

const NOTHING_TO_PRESS := "watch"

var _drawn: WfMenuPicture = null        # kept while a room is open: what moves on it goes on when the page changes

func open_at(of: WfMachine) -> void:
	if machine is WfMakingRoom:
		(machine as WfMakingRoom).changed.disconnect(show_state)
	if of is WfMakingRoom:
		(of as WfMakingRoom).changed.connect(show_state)
		_drawn = of.touch_picture()
	super(of)

func _room() -> WfMakingRoom:
	return machine as WfMakingRoom

func turn_to(next: Page) -> void:
	if _room() != null:
		next = Page.PART if page == Page.TOUCH and next != Page.TOUCH else Page.TOUCH
	super(next)

func press_the_main() -> void:
	if not _main.is_empty():
		super()

func main_name() -> String:
	return super() if not _main.is_empty() else NOTHING_TO_PRESS

func show_state() -> void:
	if _room() == null:
		super()
	elif page == Page.TOUCH:
		_drawn_as = machine.state_now()
		var work := _room().choices()
		_show_the_room(_room().said(), _drawn, work + [[WfMenuPlace.make("The rule", "why"), turn_to.bind(Page.PART)]], not work.is_empty())
	else:
		var rule := _room().rule()
		_show_the_room(rule.name + ". " + rule.why, WfReasonPicture.new(rule), [WfMakingRoom.next_step("Back", "back", turn_to.bind(Page.TOUCH))], true)

func _show_the_room(said_now: String, picture: WfMenuPicture, places: Array, has_a_next_step: bool) -> void:
	var marked := maxi(places.find_custom(func(choice): return choice[0].tone == WfMenuPlace.Tone.MAIN), 0)
	_main = places[marked] if has_a_next_step else []
	show_page(machine.name, said_now, picture, places + [[WfMenuPlace.make("Close", "close", CLOSE), leave]])
	if not WfInput.uses_touch_labels():
		tell_keys("[Left arrow] [Right arrow] choose   [%s] do it   [Esc] %s" % [WfInput.label("exc.use"), "close" if page == Page.TOUCH else "back"])
	choose(marked)

func _process(dt: float) -> void:
	if visible and _room() != null and page == Page.TOUCH:
		_room().pass_seconds(dt)
	super(dt)

func _let_time_pass(dt: float) -> void:
	if not visible or _room() == null:
		super(dt)
	elif live.waits() == WfLiveRing.Waits.FOR_NOTHING:
		live.pass_time(dt, 1.0)
