class_name WfActionsPicture
extends WfMenuPicture
## The controls as what a player can do: groups of actions, moving first, each with its icon, its name, what it does and, as a small chip,
## the player's own key or controller input for it. Never a keyboard: nobody's keyboard or controller is known. The chosen action stands at
## the foot with everything about it and the buttons that change it.

signal chosen(index: int)
signal moved_to(scrolled: float)

const TAB := "tab"
const PICKED := "picked"
const COLUMN_PX := 330.0
const COLUMN_GAP_PX := 18.0
const COLUMNS_AT_MOST := 3
const CARD_PX := 56.0
const CARD_GAP_PX := 4.0
const HEAD_PX := 32.0
const GROUP_GAP_PX := 12.0
const DISC_PX := 15.0
const WORDS_LEFT_PX := 44.0
const CHIP_PX := 24.0
const CHIP_PAD_PX := 8.0
const CHIPS_AT_MOST := 2
const CHIPS_SHARE := 0.42
const DOES_LINES := 2
const MORE_PX := 26.0
const PRESS_SLIP_PX := 8.0
const WORDS_BESIDE_BUTTONS_PX := 320.0
const DETAIL_WORDS_PX := 62.0
const TITLE_PX := 15
const NO_INPUT := "not set"

var controls: Node                      # the WfInput autoload
var groups := []                        # [name, icon, [index into its ACTIONS]]
var picked := 0
var scrolled := 0.0
var _scroll := ScrollContainer.new()
var _pad := Control.new()
var _more := Control.new()
var _words := Label.new()
var _heads := []                        # {"group", "rect"}
var _cards := []                        # {"index", "rect", "column"}, in the order of the keys
var _hovered := -1
var _pressed_at := Vector2.INF
var _detail := Rect2()

func _init(input: Node, shown: Array, pick: int, scrolled_to: float) -> void:
	controls = input
	groups = shown
	picked = pick
	scrolled = scrolled_to

func attach(backdrop: Control) -> void:
	var action: Dictionary = controls.ACTIONS[picked]
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pad.mouse_filter = Control.MOUSE_FILTER_PASS
	_pad.draw.connect(_draw_the_actions)
	_pad.gui_input.connect(_on_input)
	_pad.mouse_exited.connect(_hover.bind(-1))
	_scroll.add_child(_pad)
	_scroll.get_v_scroll_bar().value_changed.connect(_on_scrolled)
	backdrop.add_child(_scroll)
	_more.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_more.draw.connect(_draw_more_below)
	backdrop.add_child(_more)
	_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_words.text = action.what
	backdrop.add_child(WfMenuLook.words(_words, 13, WfMenuLook.QUIET.lightened(0.2)))

func arrange(places: Array, within: Rect2) -> void:
	area = within
	var tabs_tall := rows(places.filter(func(place): return place.spot == TAB), within)
	var own := places.filter(func(place): return place.spot == PICKED)
	var own_wide: float = own.reduce(func(sum, place): return sum + place.wide_needed() + PLACE_GAP_PX, 0.0)
	var beside := within.size.x - own_wide >= WORDS_BESIDE_BUTTONS_PX
	var buttons_wide := own_wide if beside else within.size.x
	var buttons_tall := rows(own, Rect2(0, 0, buttons_wide, 0))
	var detail_tall := maxf(DETAIL_WORDS_PX, buttons_tall) if beside else DETAIL_WORDS_PX + buttons_tall + ROW_GAP_PX
	_detail = Rect2(within.position.x, within.end.y - detail_tall, within.size.x, detail_tall)
	rows(own, Rect2(within.end.x - buttons_wide, _detail.position.y if beside else _detail.end.y - buttons_tall, buttons_wide + (PLACE_GAP_PX if beside else 0.0), 0))
	_words.position = _detail.position + Vector2(WORDS_LEFT_PX + 12.0, 22.0)
	_words.size = Vector2(within.size.x - (own_wide if beside else 0.0) - WORDS_LEFT_PX - 24.0, DETAIL_WORDS_PX - 22.0)
	var top := within.position.y + tabs_tall + ROW_GAP_PX
	_scroll.position = Vector2(within.position.x, top)
	_scroll.size = Vector2(within.size.x, maxf(_detail.position.y - 12.0 - top, CARD_PX))
	_lay_the_groups(within.size.x - WfMenuSheet.SCROLL_BAR_PX)
	_more.position = Vector2(_scroll.position.x, _scroll.position.y + _scroll.size.y - MORE_PX)
	_more.size = Vector2(_scroll.size.x - WfMenuSheet.SCROLL_BAR_PX, MORE_PX)
	_keep_the_place.call_deferred()

func _lay_the_groups(wide: float) -> void:
	var columns := clampi(floori((wide + COLUMN_GAP_PX) / (COLUMN_PX + COLUMN_GAP_PX)), 1, COLUMNS_AT_MOST)
	var column_wide := (wide - COLUMN_GAP_PX * (columns - 1)) / columns
	var ends := PackedFloat32Array()
	ends.resize(columns)
	_heads.clear()
	_cards.clear()
	for group in groups:
		var column := 0
		for i in columns:
			if ends[i] < ends[column] - 1.0:
				column = i
		var at := Vector2(column * (column_wide + COLUMN_GAP_PX), ends[column])
		_heads.append({"group": group, "rect": Rect2(at, Vector2(column_wide, HEAD_PX))})
		at.y += HEAD_PX
		for index in group[2]:
			_cards.append({"index": index, "column": column, "rect": Rect2(at, Vector2(column_wide, CARD_PX))})
			at.y += CARD_PX + CARD_GAP_PX
		ends[column] = at.y + GROUP_GAP_PX
	_pad.custom_minimum_size = Vector2(0, Array(ends).max() - GROUP_GAP_PX)
	_pad.queue_redraw()

func _keep_the_place() -> void:
	if not _scroll.is_inside_tree():
		return
	await _scroll.get_tree().process_frame
	if not is_instance_valid(_scroll) or not _scroll.is_inside_tree():
		return
	var to := scrolled
	for card in _cards.filter(func(one): return one["index"] == picked):
		var rect: Rect2 = card["rect"]
		to = clampf(to, rect.end.y + MORE_PX - _scroll.size.y, rect.position.y - HEAD_PX)
	_scroll.scroll_vertical = maxi(roundi(to), 0)
	_more.queue_redraw()

func _on_scrolled(to: float) -> void:
	scrolled = to
	moved_to.emit(to)
	_more.queue_redraw()

## The action beside the chosen one in the next column, or the chosen one where there is none.
func beside_picked(step: int) -> int:
	var here: Dictionary = _cards.filter(func(card): return card["index"] == picked).front()
	var there := _cards.filter(func(card): return card["column"] == here["column"] + step)
	there.sort_custom(func(a, b): return absf(a["rect"].position.y - here["rect"].position.y) < absf(b["rect"].position.y - here["rect"].position.y))
	return there.front()["index"] if not there.is_empty() else picked

func draw(on: CanvasItem) -> void:
	var action: Dictionary = controls.ACTIONS[picked]
	on.draw_line(_detail.position + Vector2(0, -7), Vector2(_detail.end.x, _detail.position.y - 7.0), WfMenuLook.LINE, 1.0)
	var disc := _detail.position + Vector2(24.0, DETAIL_WORDS_PX * 0.5)
	on.draw_circle(disc, 22.0, WfMenuLook.CHOSEN, true, -1.0, true)
	WfMenuIcons.put(on, WfMenuIcons.of_action(action.id), disc, 28.0, WfMenuLook.ON_CHOSEN)
	on.draw_string(ThemeDB.fallback_font, _words.position + Vector2(0, -5.0), _title_that_fits(action), HORIZONTAL_ALIGNMENT_LEFT, _words.size.x, TITLE_PX, WfMenuLook.CHOSEN)

func _title_that_fits(action: Dictionary) -> String:
	var every_device := "%s:  %s" % [action.name, controls.label_by_device(action.id)]
	if WfMenuLook.size_of(every_device, TITLE_PX).x <= _words.size.x:
		return every_device
	return "%s:  %s" % [action.name, " or ".join(controls.inputs_in_use(action.id))]

func _draw_the_actions() -> void:
	for head in _heads:
		_draw_a_head(head["group"], head["rect"])
	for card in _cards:
		_draw_an_action(card["index"], card["rect"])

func _draw_a_head(group: Array, rect: Rect2) -> void:
	WfMenuIcons.put(_pad, group[1], rect.position + Vector2(16, HEAD_PX * 0.5), 20.0, WfMenuLook.HERE)
	_pad.draw_string(ThemeDB.fallback_font, rect.position + Vector2(WORDS_LEFT_PX, HEAD_PX * 0.5 + 5.0), group[0], HORIZONTAL_ALIGNMENT_LEFT, rect.size.x - WORDS_LEFT_PX, 15, WfMenuLook.HERE)

func _draw_an_action(index: int, rect: Rect2) -> void:
	var action: Dictionary = controls.ACTIONS[index]
	var is_picked := index == picked
	var bright := is_picked or index == _hovered
	_pad.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED if bright else WfMenuLook.RAISED, WfMenuLook.CHOSEN if bright else WfMenuLook.LINE, 8, 2 if is_picked else 1), rect)
	var middle := rect.position + Vector2(WORDS_LEFT_PX * 0.5 + 1.0, CARD_PX * 0.5)
	_pad.draw_circle(middle, DISC_PX, WfMenuLook.CHOSEN if is_picked else WfMenuLook.SPACE, true, -1.0, true)
	WfMenuIcons.put(_pad, WfMenuIcons.of_action(action.id), middle, 20.0, WfMenuLook.ON_CHOSEN if is_picked else WfMenuLook.INK)
	var words_right := _draw_the_inputs(action.id, rect) - 8.0
	var words_at := rect.position.x + WORDS_LEFT_PX
	var font := ThemeDB.fallback_font
	var does := does_shortly(action)
	var does_size := font.get_multiline_string_size(does, HORIZONTAL_ALIGNMENT_LEFT, words_right - words_at, WfMenuLook.NOTE_PX, DOES_LINES)
	var name_tall := font.get_height(WfMenuLook.NAME_PX)
	var top := rect.position.y + (CARD_PX - name_tall - does_size.y) * 0.5
	_pad.draw_string(font, Vector2(words_at, top + font.get_ascent(WfMenuLook.NAME_PX)), action.name, HORIZONTAL_ALIGNMENT_LEFT, words_right - words_at, WfMenuLook.NAME_PX, WfMenuLook.INK)
	_pad.draw_multiline_string(font, Vector2(words_at, top + name_tall + font.get_ascent(WfMenuLook.NOTE_PX)), does, HORIZONTAL_ALIGNMENT_LEFT, words_right - words_at, WfMenuLook.NOTE_PX, DOES_LINES, WfMenuLook.QUIET)

## What an action does in one sentence: the first of its description, so the rest waits until it is chosen.
static func does_shortly(action: Dictionary) -> String:
	return str(action.what).get_slice(". ", 0).trim_suffix(".")

## The inputs of an action as chips at the right end of its card; returns where they begin.
func _draw_the_inputs(id: String, rect: Rect2) -> float:
	var inputs: Array = controls.inputs_in_use(id).slice(0, CHIPS_AT_MOST)
	var right := rect.end.x - 10.0
	var font := ThemeDB.fallback_font
	if inputs.is_empty():
		var wide := WfMenuLook.size_of(NO_INPUT, WfMenuLook.NOTE_PX).x
		_pad.draw_string(font, Vector2(right - wide, rect.get_center().y + 4.0), NO_INPUT, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.SHUT)
		return right - wide
	var widest := rect.size.x * CHIPS_SHARE
	var begins := right
	var tall := inputs.size() * CHIP_PX + (inputs.size() - 1) * 2.0
	for i in inputs.size():
		var wide := clampf(WfMenuLook.size_of(inputs[i], 13).x + 2.0 * CHIP_PAD_PX, CHIP_PX, widest)
		var chip := Rect2(right - wide, rect.get_center().y - tall * 0.5 + i * (CHIP_PX + 2.0), wide, CHIP_PX)
		_pad.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE, WfMenuLook.EDGE, 6), chip)
		_pad.draw_string(font, Vector2(chip.position.x + 2.0, chip.get_center().y + 4.7), inputs[i], HORIZONTAL_ALIGNMENT_CENTER, wide - 4.0, 13, WfMenuLook.INK)
		begins = minf(begins, chip.position.x)
	return begins

func _draw_more_below() -> void:
	if _pad.size.y - _scroll.size.y - _scroll.scroll_vertical < CARD_PX * 0.5:
		return
	for i in 8:
		_more.draw_rect(Rect2(0, MORE_PX * i / 8.0, _more.size.x, MORE_PX / 8.0 + 0.5), Color(WfMenuLook.SPACE, 0.35 + 0.08 * i))
	var said := "More below"
	var wide := WfMenuLook.size_of(said, 13).x
	var middle := Vector2(_more.size.x * 0.5, MORE_PX * 0.55)
	WfMenuLook.write(_more, said, middle, 13, WfMenuLook.CHOSEN)
	WfMenuIcons.put(_more, "down", middle + Vector2(wide * 0.5 + 14.0, 0), 15.0, WfMenuLook.CHOSEN)

func _action_at(at: Vector2) -> int:
	for card in _cards:
		if card["rect"].has_point(at):
			return card["index"]
	return -1

func _on_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(_action_at(event.position))
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_pressed_at = event.global_position
		elif event.global_position.distance_to(_pressed_at) < PRESS_SLIP_PX and _action_at(event.position) >= 0:
			chosen.emit(_action_at(event.position))

func _hover(index: int) -> void:
	if index != _hovered:
		_hovered = index
		_pad.queue_redraw()
