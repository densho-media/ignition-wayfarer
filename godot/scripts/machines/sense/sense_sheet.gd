class_name WfSenseSheet
extends WfMachineSheet
## The panel of a room with something to do (WfSenseRoom): it shows the room's page, and makes way while things happen in the room.

var room: WfSenseRoom
var _in_the_room := {}                  # what Use does while the panel is away

func open_at(of: WfMachine) -> void:
	machine = of
	room = of as WfSenseRoom
	if not room.turned.is_connected(show_state):
		room.turned.connect(show_state)
		room.leaves.connect(leave)
	room.go_to(room.first_beat())

func show_state() -> void:
	var now := room.shown()
	_in_the_room = now if now.has("use") else {}
	if now.has("use"):
		super.close()
	else:
		_show_choices(now["head"], now["said"], now["picture"], now["choices"])

func press_the_main() -> void:
	if _in_the_room.is_empty():
		super()
	else:
		_in_the_room["does"].call()

func main_place() -> WfMenuPlace:
	return _main[0]

func main_name() -> String:
	return super() if _in_the_room.is_empty() else _in_the_room["use"]

func close() -> void:
	super()
	if room != null:
		room.beat = ""
		room.put_away()

func turn_to(_next: Page) -> void:
	step_back()

func step_back() -> void:
	leave()

func _process(dt: float) -> void:
	if room == null or room.beat == "":
		return
	room.step(dt)
	if visible:
		map.queue_redraw()
		keep_layout()
