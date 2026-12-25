class_name WfVoyageDesk
extends PanelContainer
## Where to go: every destination with its time and propellant from here and now, and why it cannot be reached yet. By touch, mouse or keys
## (arrows choose, Enter sets the course). It asks the flight for estimates and hands the choice back; it changes nothing itself.

signal course_wanted(id: String)
signal wait_wanted(id: String, days: int)
signal look_wanted(id: String)
signal closed

const ROW_PX := 46.0
const WIDEST_PX := 560.0
const EDGE_PX := 12.0
const NUMBERS_PX := 150.0
const PLAIN := Color("3b3f45")
const CHOSEN := Color("f0a030")
const TEXT := Color(0.90, 0.94, 1.0)
const QUIET := Color(0.70, 0.77, 0.86)

var voyage: WfVoyage
var chosen := ""
var plans := {}                         # id -> WfVoyage.estimate of the last round
var _rows := {}                         # id -> {"button", "numbers"}
var _about := Label.new()
var _go := Button.new()
var _look := Button.new()
var _scroll := ScrollContainer.new()
var _next := 0
var _laid_out_for := Vector2.ZERO

func setup(model: WfVoyage) -> WfVoyageDesk:
	voyage = model
	add_theme_stylebox_override("panel", WfReviewGuide._box(Color(0.07, 0.08, 0.10, 1.0), Color("4a5663"), 12, 14))
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	add_child(column)
	column.add_child(_text(Label.new(), "Where do you want to go?", 19, TEXT))
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.follow_focus = true
	column.add_child(_scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 4)
	_scroll.add_child(list)
	for id in voyage.destinations:
		list.add_child(_row(id))
	_about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text(_about, "", 14, TEXT)
	column.add_child(_about)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 8)
	column.add_child(buttons)
	_button(_go, "Set course", _go_or_wait)
	_button(_look, "Look ahead", func(): look_wanted.emit(chosen))
	var close := Button.new()
	_button(close, "Close", func(): closed.emit())
	for button in [_go, _look, close]:
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		buttons.add_child(button)
	visible = false
	return self

static func _text(label: Label, text: String, size: int, ink: Color) -> Label:
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", ink)
	return label

static func _dress(button: Button, edge: Color) -> void:
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		var bright: bool = look in ["hover", "pressed"]
		button.add_theme_stylebox_override(look, WfReviewGuide._box(Color("2c3036") if bright else Color("1d2024"), CHOSEN if look == "focus" else edge, 8, 8))

## The one button that moves the visit on: large and in the colour of what is chosen.
static func dress_main(button: Button) -> void:
	button.add_theme_font_size_override("font_size", 21)
	button.add_theme_color_override("font_color", Color("141518"))
	for look in ["font_hover_color", "font_pressed_color", "font_focus_color"]:
		button.add_theme_color_override(look, Color("141518"))
	for look in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(look, WfReviewGuide._box(CHOSEN.lightened(0.15) if look == "hover" else CHOSEN, CHOSEN, 12, 10))

func _go_or_wait() -> void:
	var days := _days_to_wait()
	if days > 0:
		wait_wanted.emit(chosen, days)
	else:
		course_wanted.emit(chosen)

func _days_to_wait() -> int:
	return int(plans.get(chosen, {}).get("opens_in_days", 0)) if voyage.phase in WfVoyage.STANDING else 0

func _button(button: Button, text: String, act: Callable) -> void:
	button.text = text
	button.custom_minimum_size = Vector2(0, ROW_PX)
	button.add_theme_font_size_override("font_size", 15)
	_dress(button, PLAIN)
	button.pressed.connect(act)

func _row(id: String) -> Button:
	var d: Dictionary = voyage.destinations[id]
	var row := Button.new()
	_button(row, "%s  ·  %s" % [d["name"], d["region"]], _press_row.bind(id))
	row.alignment = HORIZONTAL_ALIGNMENT_LEFT
	row.clip_text = true
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.focus_entered.connect(choose.bind(id))
	var numbers := _text(Label.new(), "", 14, QUIET)
	numbers.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	numbers.offset_left = -NUMBERS_PX
	numbers.offset_right = -10.0
	numbers.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	numbers.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	numbers.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(numbers)
	_rows[id] = {"button": row, "numbers": numbers}
	return row

func _press_row(id: String) -> void:
	choose(id)
	(_go if not _go.disabled else _look).grab_focus()

func open() -> void:
	visible = true
	for id in voyage.destinations:
		_reckon(id)
	choose(voyage.target if voyage.target != "" else chosen if chosen != "" else "MARS" if voyage.port != "MARS" else "LUNA_YARD")
	layout()
	(_rows[chosen]["button"] as Button).grab_focus()
	await get_tree().process_frame
	layout()
	_show_chosen()

func _show_chosen() -> void:
	_scroll.ensure_control_visible(_rows[chosen]["button"])

func close() -> void:
	visible = false

func choose(id: String) -> void:
	chosen = id
	for other in _rows:
		_dress(_rows[other]["button"], CHOSEN if other == id else PLAIN)
	_tell()

func _reckon(id: String) -> void:
	plans[id] = voyage.estimate(id)
	var plan: Dictionary = plans[id]
	(_rows[id]["numbers"] as Label).text = _numbers(plan)

static func _numbers(plan: Dictionary) -> String:
	if plan["ok"]:
		return "%s · %s t" % [WfVoyage.days_text(plan["days"]), WfFlightModel._num(roundf(plan["propellant_t"]))]
	if plan.get("opens_in_days", 0) > 0:
		return "opens in %d days" % plan["opens_in_days"]
	return "here" if plan["why"] == "You are here." else "not now"

func _process(_dt: float) -> void:
	if not visible:
		return
	var ids := voyage.destinations.keys()
	_next = (_next + 1) % ids.size()
	_reckon(ids[_next])
	if ids[_next] == chosen:
		_tell()
	layout()

func _tell() -> void:
	var d: Dictionary = voyage.destinations[chosen]
	var plan: Dictionary = plans.get(chosen, {})
	var days := _days_to_wait()
	_go.disabled = not plan.get("ok", false) and days == 0
	_go.text = "Wait %d days" % days if days > 0 else "Set course"
	_dress(_go, PLAIN if _go.disabled else CHOSEN)
	var stops := {"ORBIT": "Stops in an orbit %s from its centre: %s." % [WfFlightModel.dist_text(float(d["radius_m"])), d["why"]],
		"HOLD": "Stops %s away: %s." % [WfFlightModel.dist_text(float(d["radius_m"])), d["why"]], "POINT": "Stops at %s." % d["why"]}
	var line: String = stops[d["kind"]]
	if plan.get("ok", false):
		line = "%s away, up to %s km/s. " % [WfFlightModel.dist_text(plan["distance_m"]), WfFlightModel._num(roundf(float(plan["peak_m_s"]) / 1000.0))] + line
	elif plan.get("why", "") != "":
		line = plan["why"] + " " + line
	if d.has("region_note"):
		line = "%s %s %s" % [d["region_note"], voyage.distance_felt(plan["distance_m"]) if plan.has("distance_m") else "", line]
	_about.text = line

func layout() -> void:
	var picture := get_viewport_rect().size
	var top := float(WfInput.touch.text_top()) if WfInput.compact() else EDGE_PX
	var wide := minf(WIDEST_PX, picture.x - 2.0 * EDGE_PX)
	_about.custom_minimum_size = Vector2(wide - 32.0, 0.0)
	_scroll.custom_minimum_size.x = wide - 32.0
	var other := get_combined_minimum_size().y - _scroll.custom_minimum_size.y
	var rows := _rows.size() * (ROW_PX + 4.0)
	_scroll.custom_minimum_size.y = clampf(picture.y - top - EDGE_PX - other - 24.0, 2.0 * ROW_PX, rows)
	size = Vector2(wide, get_combined_minimum_size().y)
	position = Vector2((picture.x - wide) / 2.0, maxf(top, (picture.y - size.y) / 2.0))
	if visible and picture != _laid_out_for:
		_laid_out_for = picture
		get_tree().process_frame.connect(_show_chosen, CONNECT_ONE_SHOT | CONNECT_DEFERRED)
