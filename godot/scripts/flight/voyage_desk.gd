class_name WfVoyageDesk
extends Control
## Where to go: a chart of the Solar System (WfSolarChart) with every destination at its real place, and beside it what the chosen one takes
## from here and now, or why it cannot be reached yet. By touch, mouse or keys (arrows choose, Enter sets the course). It asks the flight for
## estimates and hands the choice back; it changes nothing itself.

signal course_wanted(id: String)
signal wait_wanted(id: String, days: int)
signal look_wanted(id: String)
signal closed

const ROW_PX := 46.0
const EDGE_PX := 12.0
const CARD_PX := 256.0
const CARD_WIDE_PX := 330.0
const CARD_TALL_PX := 350.0
const CARD_PAD_PX := 12.0
const WIDE_WINDOW_PX := 1100.0
const WORLD_PX := 26.0
const READING_PX := 24.0
const GAUGE_PX := 9.0
const NUMBERS_ROW_PX := 44.0
const CARD_LEAST_PX := 236.0
const CARD_LEAST_WITH_NUMBERS_PX := 292.0
const CARD_MOST_WITH_NUMBERS_PX := 340.0
const LITTLE_FUEL_SHARE := 0.1
const MUCH_FUEL_SHARE := 0.4
const BUTTON_FONT_PX := 14
const ICON_PX := 17
const PLAIN := Color("3b3f45")
const CHOSEN := WfMenuLook.CHOSEN
const REDRAWN_EVERY_S := 0.5

var voyage: WfVoyage
var chosen := ""
var plans := {}                         # id -> WfVoyage.estimate of the last round
var chart := WfSolarChart.new()
var _rows := {}                         # id -> {"button"}
var _card := Control.new()
var _world := WfWorldDisc.new()
var _name := Label.new()
var _region := Label.new()
var _question := Label.new()
var _scale_note := Label.new()
var _about := Label.new()
var _about_scroll := ScrollContainer.new()
var _go := Button.new()
var _look := Button.new()
var _close := Button.new()
var _numbers := Button.new()
var numbers_shown := false
var _next := 0
var _redrawn_s := 0.0
var _laid_out_for := []

func setup(model: WfVoyage) -> WfVoyageDesk:
	voyage = model
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	chart.setup(voyage)
	chart.plans = plans
	chart.looked_at.connect(choose)
	chart.picked.connect(_press_place)
	for id in voyage.destinations:
		_rows[id] = {"button": chart.places[id]}
	add_child(chart)
	add_child(_card)
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.draw.connect(_draw_card)
	_card.add_child(_world)
	for label in [WfMenuLook.words(_name, 20, WfMenuLook.INK), WfMenuLook.words(_region, 13, WfMenuLook.QUIET)]:
		_card.add_child(label)
	WfMenuLook.words(_question, 16, WfMenuLook.INK).text = "Where do you want to go?"
	WfMenuLook.words(_scale_note, WfMenuLook.NOTE_PX, WfMenuLook.SHUT).text = "Distances squeezed to fit"
	add_child(_question)
	add_child(_scale_note)
	_about_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_about.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_about_scroll.add_child(WfMenuLook.words(_about, 13, WfMenuLook.QUIET.lightened(0.25)))
	_card.add_child(_about_scroll)
	_button(_go, "Set course", _go_or_wait, "course")
	_button(_look, "Look ahead", func(): look_wanted.emit(chosen), "look")
	_button(_close, "", func(): closed.emit(), "close")
	_close.accessibility_name = "Close"
	_button(_numbers, "Numbers", _show_numbers, "ruler")
	chart.link_keys(_go)
	visible = false
	return self

func _button(button: Button, text: String, act: Callable, icon_name: String) -> void:
	button.text = text
	button.icon = WfMenuIcons.picture(icon_name)
	button.add_theme_constant_override("icon_max_width", ICON_PX)
	button.add_theme_constant_override("h_separation", 4)
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER if text == "" else HORIZONTAL_ALIGNMENT_LEFT
	button.add_theme_font_size_override("font_size", BUTTON_FONT_PX)
	_dress(button, PLAIN)
	button.pressed.connect(act)
	_card.add_child(button)

static func _dress(button: Button, edge: Color) -> void:
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		var bright: bool = look in ["hover", "pressed"]
		button.add_theme_stylebox_override(look, WfReviewGuide._box(Color("2c3036") if bright else Color("1d2024"), CHOSEN if look == "focus" else edge, 8, 6))
	for ink in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "icon_normal_color", "icon_hover_color", "icon_pressed_color", "icon_focus_color"]:
		button.add_theme_color_override(ink, WfMenuLook.INK)

## The one button that moves the visit on: large and in the colour of what is chosen.
static func dress_main(button: Button, font_px := 21) -> void:
	button.add_theme_font_size_override("font_size", font_px)
	for ink in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "icon_normal_color", "icon_hover_color", "icon_pressed_color", "icon_focus_color"]:
		button.add_theme_color_override(ink, WfMenuLook.ON_CHOSEN)
	for look in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(look, WfReviewGuide._box(CHOSEN.lightened(0.15) if look == "hover" else CHOSEN, WfMenuLook.INK if look == "focus" else CHOSEN, 10, 6))

# choosing --------------------------------------------------------------------------------------------------------------------------------------

func _go_or_wait() -> void:
	var days := _days_to_wait()
	if days > 0:
		wait_wanted.emit(chosen, days)
	else:
		course_wanted.emit(chosen)

func _days_to_wait() -> int:
	return int(plans.get(chosen, {}).get("opens_in_days", 0)) if voyage.phase in WfVoyage.STANDING else 0

## The first press shows a world; Enter on it goes on to the course.
func _press_place(id: String) -> void:
	choose(id)
	if not WfInput.uses_touch_labels():
		(_go if not _go.disabled else _look).grab_focus()

func open() -> void:
	visible = true
	if chart.voyage != voyage:
		chart.follow(voyage)
	for id in voyage.destinations:
		_reckon(id)
	choose(voyage.planned if voyage.planned != "" else voyage.target if voyage.target != "" else chosen if chosen != "" else "MARS" if voyage.port != "MARS" else "LUNA_YARD")
	_laid_out_for = []
	layout()
	(_rows[chosen]["button"] as Button).grab_focus()

func _show_numbers() -> void:
	numbers_shown = not numbers_shown
	_tell()
	_laid_out_for = []
	layout()

func close() -> void:
	visible = false

func choose(id: String) -> void:
	chosen = id
	chart.choose(id)
	_tell()

func _reckon(id: String) -> void:
	plans[id] = voyage.estimate(id)

func _process(dt: float) -> void:
	if not visible:
		return
	var ids := voyage.destinations.keys()
	_next = (_next + 1) % ids.size()
	_reckon(ids[_next])
	if ids[_next] == chosen:
		_tell()
	_redrawn_s += dt
	if _redrawn_s > REDRAWN_EVERY_S:
		_redrawn_s = 0.0
		chart.refresh()
	layout()

# what the chosen one takes ---------------------------------------------------------------------------------------------------------------------

func _tell() -> void:
	var d: Dictionary = voyage.destinations[chosen]
	var plan: Dictionary = plans.get(chosen, {})
	var days := _days_to_wait()
	_name.text = d["name"]
	_region.text = _in_words(plan) if plan.get("ok", false) else d["region"]
	_numbers.visible = plan.get("ok", false)
	_numbers.text = "Hide numbers" if numbers_shown else "Numbers"
	var world := chart.world_of(chosen)
	_world.visible = world != ""
	if _world.visible:
		_world.show_world(world if chosen != "LUNA_YARD" else "MOON", WORLD_PX * (0.72 if world == "SATURN" else 1.0))
	_go.disabled = not plan.get("ok", false) and days == 0
	_go.text = "Wait %d days" % days if days > 0 else "Set course"
	_go.icon = WfMenuIcons.picture("clock" if days > 0 else "course")
	if _go.disabled:
		_dress(_go, PLAIN)
	else:
		dress_main(_go, BUTTON_FONT_PX)
	for button in [_go, _look]:
		_stand_in_the_middle(button)
	_about.text = _about_words(d, plan)
	_card.queue_redraw()

func _in_words(plan: Dictionary) -> String:
	var share := float(plan["propellant_t"]) / _full_tanks_t()
	return "%s, uses %s fuel" % [WfVoyage.days_text(plan["days"]), "little" if share < LITTLE_FUEL_SHARE else "much" if share > MUCH_FUEL_SHARE else "some"]

func _full_tanks_t() -> float:
	return (float(voyage.sc["ship"]["m0_kg"]) - voyage.m_dry) / 1000.0

func _about_words(d: Dictionary, plan: Dictionary) -> String:
	if plan.get("ok", false) and not numbers_shown:
		return ""
	var stops := {"ORBIT": "Stops in an orbit %s from its centre: %s." % [WfFlightModel.dist_text(float(d["radius_m"])), d["why"]],
		"HOLD": "Stops %s away: %s." % [WfFlightModel.dist_text(float(d["radius_m"])), d["why"]], "POINT": "Stops at %s." % d["why"]}
	var parts := [plan.get("why", ""), d.get("region_note", ""), voyage.distance_felt(plan["distance_m"]) if d.has("region_note") and plan.has("distance_m") else "", stops[d["kind"]]]
	return " ".join(parts.filter(func(part): return part != ""))

func _readings() -> Array:
	var plan: Dictionary = plans.get(chosen, {})
	if not plan.get("ok", false) or not numbers_shown:
		return []
	return [["clock", WfVoyage.days_text(plan["days"])], ["ruler", WfFlightModel.dist_text(plan["distance_m"])],
		["speed", "%s km/s" % WfFlightModel._num(roundf(float(plan["peak_m_s"]) / 1000.0))], ["tank", "%s t" % WfFlightModel._num(roundf(plan["propellant_t"]))]]

func _draw_card() -> void:
	var inner := _card.size.x - 2.0 * CARD_PAD_PX
	_card.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.94), WfMenuLook.LINE, 12), Rect2(Vector2.ZERO, _card.size))
	if _world.visible and voyage.destinations[chosen]["kind"] == "ORBIT":
		_draw_the_orbit()
	elif not _world.visible:
		_draw_the_far_shell()
	var readings := _readings()
	var top := _readings_top()
	for i in readings.size():
		var at := Vector2(CARD_PAD_PX + (i % 2) * inner * 0.5, top + (i / 2) * READING_PX)
		WfMenuIcons.put(_card, readings[i][0], at + Vector2(9, READING_PX * 0.5), 18.0, WfMenuLook.QUIET)
		_card.draw_string(ThemeDB.fallback_font, at + Vector2(24, READING_PX * 0.5 + 5.0), readings[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, WfMenuLook.INK)
	if not readings.is_empty():
		_draw_the_tanks(Rect2(CARD_PAD_PX, top + 2.0 * READING_PX + 5.0, inner, GAUGE_PX))

## The orbit it stops in, round the world in the corner of the card.
func _draw_the_orbit() -> void:
	var round_it := WfMenuLook.ellipse(Vector2.ZERO, Vector2(WORLD_PX * 1.42, WORLD_PX * 0.5), 48)
	var path := PackedVector2Array()
	for p in round_it:
		path.append(_world.position + p.rotated(-0.35))
	_card.draw_polyline(path, Color(CHOSEN, 0.8), 1.4, true)
	_card.draw_circle(path[4], 3.0, WfMenuLook.HERE, true, -1.0, true)

## Nothing stands there to draw: the Sun, small, and the shell that nobody has seen.
func _draw_the_far_shell() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(chosen)
	for i in 90:
		_card.draw_circle(_world.position + Vector2.from_angle(dice.randf() * TAU) * WORLD_PX * dice.randf_range(0.72, 1.05), dice.randf_range(0.5, 1.0), Color(WfMenuLook.QUIET, dice.randf_range(0.3, 0.8)))
	_card.draw_circle(_world.position, 2.5, WfMenuLook.SUN, true, -1.0, true)
	_card.draw_circle(_world.position + Vector2(0.62, -0.62) * WORLD_PX, 3.0, WfMenuLook.HERE, true, -1.0, true)

## The tanks from empty to full: what stays, and in amber what this way takes.
func _draw_the_tanks(bar: Rect2) -> void:
	var full_t := _full_tanks_t()
	var left_t := voyage.propellant_left_kg() / 1000.0
	var takes_t := float(plans[chosen]["propellant_t"])
	_card.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE, WfMenuLook.LINE, 4), bar)
	var px := (bar.size.x - 4.0) / full_t
	var stays := Rect2(bar.position + Vector2(2, 2), Vector2(maxf(left_t - takes_t, 0.0) * px, bar.size.y - 4.0))
	_card.draw_rect(stays, WfMenuLook.EDGE)
	_card.draw_rect(Rect2(Vector2(stays.end.x, stays.position.y), Vector2(maxf(minf(takes_t, left_t) * px, 2.0), stays.size.y)), CHOSEN)

# where everything stands -----------------------------------------------------------------------------------------------------------------------

func _readings_top() -> float:
	return CARD_PAD_PX + 2.0 * WORLD_PX + 10.0 + (NUMBERS_ROW_PX + 4.0 if _numbers.visible else 0.0)

func layout() -> void:
	var picture := get_viewport_rect().size
	var compact := WfInput.compact()
	var asked := [picture, compact, WfInput.touch.safe, _readings().size(), _numbers.visible, _about.text]
	if asked == _laid_out_for:
		return
	var same_window: bool = not _laid_out_for.is_empty() and _laid_out_for[0] == picture
	_laid_out_for = asked
	var safe: Array = WfInput.touch.safe if compact else [0.0, 0.0, 0.0, 0.0]
	var top := float(WfInput.touch.text_top()) if compact else EDGE_PX
	var left := float(safe[0]) + EDGE_PX
	var right := picture.x - float(safe[2]) - EDGE_PX
	var bottom := picture.y - float(safe[3]) - EDGE_PX
	if picture.y > picture.x:
		var tall := clampf(bottom - top - 28.0 - (right - left) - 16.0, CARD_LEAST_WITH_NUMBERS_PX if numbers_shown else CARD_LEAST_PX, CARD_MOST_WITH_NUMBERS_PX if numbers_shown else CARD_LEAST_PX)
		_card.position = Vector2(left, bottom - tall)
		_card.size = Vector2(right - left, tall)
		_question.position = Vector2(left, top)
		_set_chart(Rect2(left, top + 28.0, right - left, _card.position.y - top - 36.0))
		_scale_note.position = Vector2(right - _scale_note.get_combined_minimum_size().x, _card.position.y - 22.0)
	else:
		var wide := CARD_WIDE_PX if picture.x > WIDE_WINDOW_PX else CARD_PX
		var tall := bottom - top if compact else minf(CARD_TALL_PX, bottom - top)
		_card.size = Vector2(wide, tall)
		_card.position = Vector2(right - wide, top if compact else (picture.y - tall) * 0.5)
		var foot := bottom if compact else bottom - 40.0
		_set_chart(Rect2(left, float(safe[1]) + EDGE_PX, _card.position.x - left - EDGE_PX, foot - float(safe[1]) - EDGE_PX))
		_question.position = Vector2(left, foot - 24.0) if compact else Vector2(left + 8.0, EDGE_PX)
		_scale_note.position = Vector2(_card.position.x - EDGE_PX - _scale_note.get_combined_minimum_size().x, foot - 18.0)
	_fill_card(compact)
	if not same_window:
		chart._way_shown = 0.0
	queue_redraw()

func _set_chart(area: Rect2) -> void:
	chart.position = area.position
	chart.size = area.size

func _fill_card(compact: bool) -> void:
	var inner := _card.size.x - 2.0 * CARD_PAD_PX
	_world.position = Vector2(CARD_PAD_PX + WORLD_PX * 1.36, CARD_PAD_PX + WORLD_PX)
	_world.light_from(Vector2(-1.0, -0.4))
	_name.position = Vector2(CARD_PAD_PX + WORLD_PX * 2.9, CARD_PAD_PX + 2.0)
	_region.position = _name.position + Vector2(0, 27)
	_close.visible = not compact
	_close.size = Vector2(36, 36)
	_close.position = Vector2(_card.size.x - 44.0, 8.0)
	var buttons_top := _card.size.y - CARD_PAD_PX - ROW_PX
	_go.position = Vector2(CARD_PAD_PX, buttons_top)
	_go.size = Vector2(inner * 0.5 - 4.0, ROW_PX)
	_look.position = Vector2(CARD_PAD_PX + inner * 0.5 + 4.0, buttons_top)
	_look.size = _go.size
	for button in [_go, _look]:
		_stand_in_the_middle(button)
	_numbers.position = Vector2(CARD_PAD_PX, CARD_PAD_PX + 2.0 * WORLD_PX + 10.0)
	_numbers.size = Vector2(minf(inner, 148.0), NUMBERS_ROW_PX)
	_stand_in_the_middle(_numbers)
	var about_top := _readings_top() + (READING_PX * ceilf(_readings().size() / 2.0) + 4.0) + (GAUGE_PX + 8.0 if _readings().size() > 1 else 0.0)
	_about_scroll.position = Vector2(CARD_PAD_PX, about_top)
	_about_scroll.size = Vector2(inner, buttons_top - about_top - 6.0)

## Icon and words together in the middle of a button.
static func _stand_in_the_middle(button: Button) -> void:
	var words := button.get_theme_constant("icon_max_width") + button.get_theme_constant("h_separation") + WfMenuLook.size_of(button.text, button.get_theme_font_size("font_size")).x
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		button.get_theme_stylebox(look).content_margin_left = maxf((button.size.x - words) * 0.5, 6.0)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), WfMenuLook.SPACE)
