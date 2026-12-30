class_name WfKeyboardPicture
extends WfMenuPicture
## The controls as the keyboard they are on: every key that does something here carries its action's icon, the chosen one is amber, and under
## the board stands what it does and how to change it. Actions without a key wait beside the board.

signal chosen(index: int)

const WIDE_UNITS := 19.0
const ROWS_OF_KEYS := 6
const DETAIL_PX := 78.0
const LINES_PX := 236.0
const LARGEST_UNIT_PX := 56.0
const SMALLEST_UNIT_PX := 30.0
const KEY_GAP_PX := 4.0
const LOOSE_PX := 26.0
const CLUSTER := 15.6
const BOARD := [
	[0.0, 0.0, [[KEY_ESCAPE, 1.0], [0, 1.0], [KEY_F1, 1.0], [KEY_F2, 1.0], [KEY_F3, 1.0], [KEY_F4, 1.0], [0, 0.5], [KEY_F5, 1.0], [KEY_F6, 1.0], [KEY_F7, 1.0], [KEY_F8, 1.0], [0, 0.5], [KEY_F9, 1.0], [KEY_F10, 1.0], [KEY_F11, 1.0], [KEY_F12, 1.0]]],
	[0.0, 1.0, [[KEY_QUOTELEFT, 1.0], [KEY_1, 1.0], [KEY_2, 1.0], [KEY_3, 1.0], [KEY_4, 1.0], [KEY_5, 1.0], [KEY_6, 1.0], [KEY_7, 1.0], [KEY_8, 1.0], [KEY_9, 1.0], [KEY_0, 1.0], [KEY_MINUS, 1.0], [KEY_EQUAL, 1.0], [KEY_BACKSPACE, 2.0]]],
	[0.0, 2.0, [[KEY_TAB, 1.5], [KEY_Q, 1.0], [KEY_W, 1.0], [KEY_E, 1.0], [KEY_R, 1.0], [KEY_T, 1.0], [KEY_Y, 1.0], [KEY_U, 1.0], [KEY_I, 1.0], [KEY_O, 1.0], [KEY_P, 1.0], [KEY_BRACKETLEFT, 1.0], [KEY_BRACKETRIGHT, 1.0], [KEY_BACKSLASH, 1.5]]],
	[0.0, 3.0, [[KEY_CAPSLOCK, 1.75], [KEY_A, 1.0], [KEY_S, 1.0], [KEY_D, 1.0], [KEY_F, 1.0], [KEY_G, 1.0], [KEY_H, 1.0], [KEY_J, 1.0], [KEY_K, 1.0], [KEY_L, 1.0], [KEY_SEMICOLON, 1.0], [KEY_APOSTROPHE, 1.0], [KEY_ENTER, 2.25]]],
	[0.0, 4.0, [[KEY_SHIFT, 2.25], [KEY_Z, 1.0], [KEY_X, 1.0], [KEY_C, 1.0], [KEY_V, 1.0], [KEY_B, 1.0], [KEY_N, 1.0], [KEY_M, 1.0], [KEY_COMMA, 1.0], [KEY_PERIOD, 1.0], [KEY_SLASH, 1.0], [KEY_SHIFT, 2.75]]],
	[0.0, 5.0, [[KEY_CTRL, 1.5], [0, 1.25], [KEY_ALT, 1.25], [KEY_SPACE, 6.25], [KEY_ALT, 1.25], [0, 2.0], [KEY_CTRL, 1.5]]],
	[CLUSTER, 1.0, [[KEY_INSERT, 1.0], [KEY_HOME, 1.0], [KEY_PAGEUP, 1.0]]], [CLUSTER, 2.0, [[KEY_DELETE, 1.0], [KEY_END, 1.0], [KEY_PAGEDOWN, 1.0]]],
	[CLUSTER + 1.0, 4.0, [[KEY_UP, 1.0]]], [CLUSTER, 5.0, [[KEY_LEFT, 1.0], [KEY_DOWN, 1.0], [KEY_RIGHT, 1.0]]]]
const CAP_LETTERS := 5
const SHORT := {KEY_ESCAPE: "Esc", KEY_HOME: "Home", KEY_UP: "", KEY_DOWN: "", KEY_LEFT: "", KEY_RIGHT: "", KEY_BACKSPACE: "Back", KEY_CAPSLOCK: "Caps", KEY_INSERT: "Ins", KEY_DELETE: "Del", KEY_PAGEUP: "PgUp", KEY_PAGEDOWN: "PgDn",
	KEY_PERIOD: ".", KEY_COMMA: ",", KEY_MINUS: "-", KEY_EQUAL: "=", KEY_BRACKETLEFT: "[", KEY_BRACKETRIGHT: "]", KEY_SEMICOLON: ";", KEY_APOSTROPHE: "'", KEY_SLASH: "/", KEY_BACKSLASH: "\\", KEY_QUOTELEFT: "`"}
const ARROW_ICONS := {KEY_UP: "up", KEY_DOWN: "down", KEY_LEFT: "previous", KEY_RIGHT: "next"}

var controls: Node                      # the WfInput autoload
var shown := []                         # indices into its ACTIONS, in the order of the keys Up and Down
var picked := 0
var what := ""
var lines: WfLinesPicture
var _pad := Control.new()
var _words := Label.new()
var _caps := []                         # {"key", "rect"}
var _on_key := {}                       # cap number -> [action indices]
var _loose := []                        # {"index", "rect"}
var _unit := 40.0
var _hovered := -1
var redraw := func(): pass

func _init(input: Node, indices: Array, pick: int, said: String, groups: Array) -> void:
	controls = input
	shown = indices
	picked = pick
	what = said
	lines = WfLinesPicture.new(groups)

func attach(backdrop: Control) -> void:
	_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_words.text = what
	backdrop.add_child(WfMenuLook.words(_words, 13, WfMenuLook.QUIET.lightened(0.2)))
	_pad.draw.connect(_draw_the_board)
	_pad.gui_input.connect(_on_input)
	_pad.mouse_exited.connect(_hover.bind(-1))
	backdrop.add_child(_pad)

## Whether a window has room for the board, what it says and the settings under it.
static func fits(window: Vector2) -> bool:
	return window.x >= WIDE_UNITS * SMALLEST_UNIT_PX + 60.0 and window.y >= ROWS_OF_KEYS * SMALLEST_UNIT_PX + DETAIL_PX + LINES_PX + 130.0

func arrange(places: Array, within: Rect2) -> void:
	area = within
	_unit = clampf(minf(within.size.x / WIDE_UNITS, (within.size.y - DETAIL_PX - LINES_PX - LOOSE_PX - 24.0) / ROWS_OF_KEYS), SMALLEST_UNIT_PX, LARGEST_UNIT_PX)
	var board := Vector2(WIDE_UNITS, ROWS_OF_KEYS) * _unit
	_pad.position = Vector2(within.get_center().x - board.x * 0.5, within.position.y)
	_pad.size = board + Vector2(0, LOOSE_PX + 10.0)
	_set_the_caps()
	var top := _pad.position.y + _pad.size.y + 8.0
	var own := places.filter(func(place): return place.spot == "picked")
	var own_wide: float = own.reduce(func(sum, place): return sum + place.wide_needed() + PLACE_GAP_PX, 0.0)
	var left := maxf(within.position.x + 330.0, within.end.x - own_wide)
	rows(own, Rect2(left, top + 6.0, within.end.x - left + PLACE_GAP_PX, DETAIL_PX))
	_words.position = Vector2(within.position.x + 62.0, top + 21.0)
	_words.size = Vector2(left - within.position.x - 82.0, DETAIL_PX - 21.0)
	var lines_top := top + DETAIL_PX + 12.0
	lines.arrange(places.filter(func(place): return place.spot != "picked"), Rect2(within.position.x, lines_top, within.size.x, maxf(within.end.y - lines_top, LINES_PX)))
	_pad.queue_redraw()

func _set_the_caps() -> void:
	_caps.clear()
	for row in BOARD:
		var x: float = row[0]
		for cap in row[2]:
			if cap[0] != 0:
				_caps.append({"key": cap[0], "rect": Rect2(Vector2(x, row[1]) * _unit, Vector2(cap[1], 1.0) * _unit).grow(-KEY_GAP_PX * 0.5)})
			x += cap[1]
	_on_key.clear()
	_loose.clear()
	var x := 0.0
	for index in shown:
		if not _put_on_its_keys(index):
			var wide := WfMenuLook.size_of(controls.ACTIONS[index].name, WfMenuLook.NOTE_PX).x + 34.0
			if x + wide <= _pad.size.x:
				_loose.append({"index": index, "rect": Rect2(x, ROWS_OF_KEYS * _unit + 8.0, wide, LOOSE_PX)})
			x += wide + 6.0

func _put_on_its_keys(index: int) -> bool:
	var found := false
	for bound in controls.events_of(controls.ACTIONS[index].id):
		if bound.t != "key":
			continue
		for i in _caps.size():
			var key: int = _caps[i]["key"]
			if key == int(bound.k) if bound.get("p", false) else controls.from_physical(key) == int(bound.k):
				_on_key.get_or_add(i, []).append(index)
				found = true
	return found

func draw(on: CanvasItem) -> void:
	lines.draw(on)
	var action: Dictionary = controls.ACTIONS[_hovered if _hovered >= 0 else picked]
	var at := Vector2(area.position.x + 28.0, _words.position.y + 8.0)
	on.draw_circle(at, 24.0, WfMenuLook.CHOSEN, true, -1.0, true)
	WfMenuIcons.put(on, WfMenuIcons.of_action(action.id), at, 30.0, WfMenuLook.ON_CHOSEN)
	on.draw_string(ThemeDB.fallback_font, _words.position + Vector2(0, -5.0), "%s   %s" % [action.name, controls.label_all(action.id)], HORIZONTAL_ALIGNMENT_LEFT, _words.size.x, 15, WfMenuLook.CHOSEN)

func _draw_the_board() -> void:
	for i in _caps.size():
		_draw_a_cap(_caps[i], _on_key.get(i, []))
	for loose in _loose:
		var is_picked: bool = loose["index"] == picked
		_pad.draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN if is_picked else WfMenuLook.SPACE, WfMenuLook.CHOSEN if is_picked else WfMenuLook.LINE, 6), loose["rect"])
		var ink := WfMenuLook.ON_CHOSEN if is_picked else WfMenuLook.QUIET
		WfMenuIcons.put(_pad, WfMenuIcons.of_action(controls.ACTIONS[loose["index"]].id), loose["rect"].position + Vector2(14, LOOSE_PX * 0.5), 17.0, ink)
		_pad.draw_string(ThemeDB.fallback_font, loose["rect"].position + Vector2(26, 17.5), controls.ACTIONS[loose["index"]].name, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, ink)

func _draw_a_cap(cap: Dictionary, actions: Array) -> void:
	var rect: Rect2 = cap["rect"]
	var used := not actions.is_empty()
	var is_picked := picked in actions
	var is_hovered := _hovered in actions
	var needed: bool = actions.any(func(index): return controls.essential(controls.ACTIONS[index].id) and not "ui" in controls.ACTIONS[index].ctx)
	var edge := WfMenuLook.CHOSEN if is_picked or is_hovered or needed else WfMenuLook.EDGE if used else Color(WfMenuLook.LINE, 0.55)
	_pad.draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN if is_picked else WfMenuLook.LIFTED if used else Color(WfMenuLook.RAISED, 0.5), edge, 6), rect)
	var ink := WfMenuLook.ON_CHOSEN if is_picked else WfMenuLook.QUIET if used else Color(WfMenuLook.SHUT, 0.55)
	var name := _cap_name(cap["key"])
	if used:
		_pad.draw_string(ThemeDB.fallback_font, rect.position + Vector2(4, 11), name, HORIZONTAL_ALIGNMENT_LEFT, rect.size.x - 4.0, 10, ink)
		var index: int = picked if is_picked else _hovered if is_hovered else actions[0]
		WfMenuIcons.put(_pad, WfMenuIcons.of_action(controls.ACTIONS[index].id), rect.get_center() + Vector2(0, 4.0 if name != "" else 0.0), minf(_unit * 0.55, 27.0), WfMenuLook.ON_CHOSEN if is_picked else WfMenuLook.INK)
	elif ARROW_ICONS.has(cap["key"]):
		WfMenuIcons.put(_pad, ARROW_ICONS[cap["key"]], rect.get_center(), 14.0, ink)
	else:
		WfMenuLook.write(_pad, name, rect.get_center(), 11, ink)

func _cap_name(key: int) -> String:
	var printed: int = controls.from_physical(key)
	var name: String = SHORT[printed] if SHORT.has(printed) else OS.get_keycode_string(printed)
	return name if name.length() <= CAP_LETTERS else SHORT.get(key, OS.get_keycode_string(key))

func _action_at(at: Vector2) -> int:
	for i in _caps.size():
		if _on_key.has(i) and _caps[i]["rect"].has_point(at):
			var actions: Array = _on_key[i]
			return actions[(actions.find(picked) + 1) % actions.size()]
	for loose in _loose:
		if loose["rect"].has_point(at):
			return loose["index"]
	return -1

func _on_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(_action_at(event.position))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _action_at(event.position) >= 0:
		chosen.emit(_action_at(event.position))

func _hover(index: int) -> void:
	if index == _hovered:
		return
	_hovered = index
	_words.text = what if index < 0 else controls.ACTIONS[index].what
	_pad.queue_redraw()
	redraw.call()
