class_name WfTrainingConsole
extends WfMenuSheet
## A console of the trainings over the whole screen: a drawing of the machines, the ring or the power lines with its switches on it. A finger or
## the mouse presses a switch; the keys go from one to the next (arrows or the walking keys), Enter does it and Esc leaves. The training keeps
## its own order of choices (Use for the next one, Ops to do it). Display only: a choice is a place and what the training does for it.

signal pointed_at(index: int)
signal left_by_key

const LAYER := 60
const STEPS := {"player.move_left": SIDE_LEFT, "player.move_right": SIDE_RIGHT, "player.move_forward": SIDE_TOP, "player.move_back": SIDE_BOTTOM}
const TEXT_PX := 15
const LEAD_PX := 19
const TEXT_WIDE_WINDOW_PX := 17

var text := RichTextLabel.new()         # what a page has to read, beside its drawing
var _choices: Array = []
var _mouse_before := Input.MOUSE_MODE_VISIBLE

func _init() -> void:
	super()
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scroll.remove_child(words)
	_scroll.add_child(column)
	column.add_child(words)
	column.add_child(text)
	text.bbcode_enabled = true
	text.fit_content = true
	text.scroll_active = false
	text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	text.add_theme_color_override("default_color", WfMenuLook.INK)
	text.add_theme_constant_override("line_separation", 4)
	text.add_theme_constant_override("table_h_separation", 14)
	text.add_theme_constant_override("table_v_separation", 3)

func stand_over(hud: CanvasLayer) -> void:
	var over := CanvasLayer.new()
	over.layer = LAYER
	hud.add_child(over)
	over.add_child(self)

## choices: [place, what it does], in the order of Use.
func show_page(head: String, said: String, picture: WfMenuPicture, choices: Array) -> void:
	_show(head, said, picture, choices, false)
	text.visible = false

func show_reading(head: String, told: String, picture: WfMenuPicture, choices: Array) -> void:
	_show(head, "", picture, choices, true)
	text.text = told
	text.visible = true

func _show(head: String, said: String, picture: WfMenuPicture, choices: Array, to_read: bool) -> void:
	begin(head, said, picture, to_read)
	words.visible = not to_read
	_choices = choices.map(func(choice): return choice[0])
	for i in choices.size():
		var place := add(choices[i][0])
		place.pressed.connect(choices[i][1])
		place.focus_entered.connect(func(): pointed_at.emit(i))
	if not visible:
		_mouse_before = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		visible = true
	keep_layout()

func close() -> void:
	if visible:
		Input.mouse_mode = _mouse_before
	visible = false

func choose(index: int) -> void:
	if index < _choices.size() and not WfInput.uses_touch_labels() and is_inside_tree():
		(_choices[index] as WfMenuPlace).grab_focus()

func name_of(index: int) -> String:
	return _choices[index].text

func index_in_focus() -> int:
	return _choices.find(get_viewport().gui_get_focus_owner())

static func titled(head: String, body: String) -> String:
	return "[color=#%s]%s[/color]\n%s" % [WfMenuLook.CHOSEN.to_html(false), head, body]

## The one sentence a page is about, set larger than the rest.
static func lead(said: String) -> String:
	return "[font_size=%d]%s[/font_size]" % [LEAD_PX, said]

static func sentence(said: String) -> String:
	return said.left(1).to_upper() + said.substr(1)

static func quiet(said: String) -> String:
	return "[color=#%s]%s[/color]" % [WfMenuLook.QUIET.to_html(false), said]

## Rows of cells under a row of heads.
static func table(rows: Array) -> String:
	var cells := ""
	for i in rows.size():
		for cell in rows[i]:
			cells += "[cell]%s[/cell]" % (quiet(str(cell)) if i == 0 else str(cell))
	return "[table=%d]%s[/table]" % [rows[0].size(), cells]

func keep_layout() -> void:
	if not is_inside_tree():
		return
	var px := TEXT_PX if WfInput.compact() or size.x < 1100.0 else TEXT_WIDE_WINDOW_PX
	for kind in ["normal_font_size", "bold_font_size", "italics_font_size"]:
		text.add_theme_font_size_override(kind, px)
	var touch = WfInput.touch
	layout(touch.safe if WfInput.compact() else [0.0, 0.0, 0.0, touch.PAGE_FOOT_PX], touch.PAGE_ROW if WfInput.compact() else Vector2.ZERO)

func _process(_dt: float) -> void:
	if visible:
		map.queue_redraw()                  # what flows, flows

func _unhandled_input(e: InputEvent) -> void:
	if not visible or e is InputEventMouse:
		return
	if e.is_action_pressed("ui.cancel"):
		get_viewport().set_input_as_handled()
		left_by_key.emit()
		return
	for step in STEPS:
		if e.is_action_pressed(step, true):
			_step(STEPS[step])
			get_viewport().set_input_as_handled()
			return

func _step(side: Side) -> void:
	var now := index_in_focus()
	if now < 0:
		choose(0)
		return
	var beside := (_choices[now] as WfMenuPlace).find_valid_focus_neighbor(side)
	if beside != null:
		beside.grab_focus()
