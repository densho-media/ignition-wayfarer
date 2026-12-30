class_name WfChartTable
extends Control
## The chart table of the navigation room (#383): people stand round the Solar System as it is today (WfSolarChart), pick a place and see what
## the course costs (WfCourseGauges), with the view ahead through the EYE behind them and the ship's state beside. The course is only
## decided here: it waits in the voyage (WfVoyage.planned) until somebody flies it from the helm. The host says what the EYE sees.

signal course_kept(id: String)
signal closed

const EDGE_PX := 12.0
const CARD_PX := 292.0
const CARD_WIDE_PX := 350.0
const CARD_TALL_PX := 470.0
const CARD_UPRIGHT_PX := 344.0
const WIDE_WINDOW_PX := 1100.0
const PAD_PX := 12.0
const WORLD_PX := 20.0
const HEAD_PX := 50.0
const GAUGE_ROW_PX := 38.0
const SHIP_ROW_PX := 40.0
const SHIP_ROW_SHORT_PX := 26.0
const BUTTON_PX := 46.0
const WINDOW_SHARE := 0.32
const MARK_PX := 9.0
const TABLE_TOP_SHARE := 0.30
const RIM := 1.045
const TABLE_THICK_PX := 11.0
const PEOPLE_ALONG_THE_FAR_RIM := [-0.72, -0.36, 0.33, 0.70]
const PERSON_SHARE_OF_TABLE := 0.115
const PERSON := Color("18222f")
const TABLE_TOP := Color("0a1019")
const REDRAWN_EVERY_S := 0.5

var voyage: WfVoyage
var chosen := ""
var plans := {}
var chart := WfSolarChart.new()
var ahead := WfEyeWindow.new()
var see := Callable()                    # (id) -> {"from", "toward", "text", "marked"}: what the EYE has before it, or {} where no sky is drawn
var keep := Button.new()
var _room := Control.new()
var _ahead_text := Label.new()
var _card := Control.new()
var _world := WfWorldDisc.new()
var _name := Label.new()
var _region := Label.new()
var _why := Label.new()
var _state := Label.new()
var _gauges := WfCourseGauges.new()
var _close := Button.new()
var _marked := false
var _next := 0
var _redrawn_s := 0.0
var _laid_out_for := []

func setup(model: WfVoyage) -> WfChartTable:
	voyage = model
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	add_child(ahead)
	_room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_room.draw.connect(_draw_the_room)
	add_child(_room)
	add_child(WfMenuLook.words(_ahead_text, 13, WfMenuLook.INK))
	_ahead_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ahead_text.add_theme_color_override("font_outline_color", WfMenuLook.SPACE)
	_ahead_text.add_theme_constant_override("outline_size", 5)
	chart.setup(voyage)
	chart.plans = plans
	chart.looked_at.connect(choose)
	chart.picked.connect(_press_place)
	add_child(chart)
	_fill_the_card()
	chart.link_keys(keep)
	return self

func _fill_the_card() -> void:
	add_child(_card)
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.draw.connect(_draw_the_card)
	WfMenuLook.words(_name, 20, WfMenuLook.INK)
	WfMenuLook.words(_region, 13, WfMenuLook.QUIET)
	WfMenuLook.words(_why, 15, WfMenuLook.INK).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	WfMenuLook.words(_state, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	for part in [_world, _name, _region, _why, _gauges, _state, keep, _close]:
		_card.add_child(part)
	keep.add_theme_constant_override("icon_max_width", 20)
	keep.add_theme_constant_override("h_separation", 7)
	keep.pressed.connect(keep_the_course)
	WfVoyageDesk._dress(_close, WfVoyageDesk.PLAIN)
	_close.icon = WfMenuIcons.picture("close")
	_close.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_close.add_theme_constant_override("icon_max_width", 17)
	_close.accessibility_name = "Close"
	_close.pressed.connect(func(): closed.emit())

# deciding --------------------------------------------------------------------------------------------------------------------------------------

func open() -> void:
	visible = true
	if chart.voyage != voyage:
		chart.follow(voyage)
	for id in voyage.destinations:
		plans[id] = WfCoursePlan.reckon(voyage, id)
	choose(voyage.planned if voyage.planned != "" else voyage.target if voyage.target != "" else "MARS" if voyage.port != "MARS" else "LUNA_YARD")
	_laid_out_for = []
	layout()
	(chart.places[chosen] as Button).grab_focus()

func close() -> void:
	visible = false

func choose(id: String) -> void:
	chosen = id
	chart.choose(id)
	ahead.look_again()
	_tell()

## The first press shows a world; Enter on it goes on to the button that keeps the course.
func _press_place(id: String) -> void:
	choose(id)
	if not WfInput.uses_touch_labels() and not keep.disabled:
		keep.grab_focus()

func keep_the_course() -> void:
	voyage.planned = chosen
	_tell()
	course_kept.emit(chosen)

func _process(dt: float) -> void:
	if not visible:
		return
	var ids := voyage.destinations.keys()
	_next = (_next + 1) % ids.size()
	plans[ids[_next]] = WfCoursePlan.reckon(voyage, ids[_next])
	if ids[_next] == chosen:
		_tell()
	_redrawn_s += dt
	if _redrawn_s > REDRAWN_EVERY_S:
		_redrawn_s = 0.0
		chart.refresh()
	_look_ahead(dt)
	layout()

func _look_ahead(dt: float) -> void:
	var seen: Dictionary = see.call(chosen) if see.is_valid() else {}
	ahead.visible = not seen.is_empty()
	_ahead_text.text = seen.get("text", "")
	if ahead.visible:
		ahead.look(dt, seen["from"], seen["toward"])
	if _marked != seen.get("marked", false):
		_marked = not _marked
		_room.queue_redraw()

func _unhandled_input(e: InputEvent) -> void:
	if visible and e.is_action_pressed("ui.cancel"):
		get_viewport().set_input_as_handled()
		closed.emit()

# what is chosen --------------------------------------------------------------------------------------------------------------------------------

func _tell() -> void:
	var plan: Dictionary = plans[chosen]
	var world := chart.world_of(chosen)
	_name.text = voyage.destinations[chosen]["name"]
	_region.text = voyage.destinations[chosen]["region"]
	_world.visible = world != ""
	if _world.visible:
		_world.show_world(world if chosen != "LUNA_YARD" else "MOON", WORLD_PX * (0.55 if world == "SATURN" else 1.0))
	_why.text = plan.get("why", "")
	_why.visible = _why.text != ""
	_gauges.show_course(voyage, plans, chosen)
	_state.text = _state_words()
	_dress_the_button(plan)
	_card.queue_redraw()

func _dress_the_button(plan: Dictionary) -> void:
	var waits := voyage.planned == chosen
	var flies := voyage.target == chosen and voyage.phase in WfVoyage.UNDER_WAY
	keep.disabled = waits or flies or not WfCoursePlan.can_wait_at_the_helm(voyage, plan)
	keep.text = "Waits at the helm" if waits else "The helm flies it" if flies else "Send to the helm"
	keep.icon = WfMenuIcons.picture("flag" if waits or flies else "helm")
	if keep.disabled:
		WfVoyageDesk._dress(keep, WfMenuLook.HERE if waits or flies else WfVoyageDesk.PLAIN)
		keep.add_theme_font_size_override("font_size", 16)
	else:
		WfVoyageDesk.dress_main(keep, 16)
	keep.add_theme_color_override("font_disabled_color", WfMenuLook.HERE if waits or flies else WfMenuLook.SHUT)
	keep.add_theme_color_override("icon_disabled_color", WfMenuLook.HERE if waits or flies else WfMenuLook.SHUT)
	WfVoyageDesk._stand_in_the_middle(keep)

func _state_words() -> String:
	var full_kg := float(voyage.sc["ship"]["m0_kg"]) - voyage.m_dry
	var where := "At %s" % ("the Luna Yard" if voyage.port == "LUNA_YARD" else voyage.target_name()) if voyage.phase in WfVoyage.STANDING else "To %s" % voyage.target_name() if voyage.target != "" else "Under way"
	return "%s · tanks %d %% · blades %s" % [where, roundi(voyage.propellant_left_kg() / full_kg * 100.0), "hot" if voyage.thrusting() else "cold"]

# the picture -----------------------------------------------------------------------------------------------------------------------------------

func layout() -> void:
	var picture := get_viewport_rect().size
	var compact := WfInput.compact()
	var asked := [picture, compact, WfInput.touch.safe]
	if asked == _laid_out_for:
		return
	_laid_out_for = asked
	var safe: Array = WfInput.touch.safe if compact else [0.0, 0.0, 0.0, 0.0]
	var top := float(WfInput.touch.text_top()) if compact else EDGE_PX
	var left := float(safe[0]) + EDGE_PX
	var right := picture.x - float(safe[2]) - EDGE_PX
	var bottom := picture.y - float(safe[3]) - EDGE_PX
	var stage := Rect2()
	if picture.y > picture.x:
		var tall := minf(CARD_UPRIGHT_PX, (bottom - top) * 0.55)
		_card.position = Vector2(left, bottom - tall)
		_card.size = Vector2(right - left, tall)
		stage = Rect2(left, top, right - left, _card.position.y - top - EDGE_PX)
	else:
		var wide := CARD_WIDE_PX if picture.x > WIDE_WINDOW_PX else CARD_PX
		var tall := bottom - top if compact else minf(CARD_TALL_PX, bottom - top)
		_card.size = Vector2(wide, tall)
		_card.position = Vector2(right - wide, top if compact else (picture.y - tall) * 0.5)
		var stage_top := float(safe[1]) + EDGE_PX * 0.5
		stage = Rect2(left, stage_top, _card.position.x - left - EDGE_PX, bottom - stage_top - (0.0 if compact else 36.0))
	_set_the_room(stage)
	_lay_the_card(compact)
	queue_redraw()

func _set_the_room(stage: Rect2) -> void:
	ahead.position = stage.position
	ahead.size = Vector2(stage.size.x, stage.size.y * WINDOW_SHARE)
	ahead.look_again()
	_ahead_text.size = Vector2(ahead.size.x, 20.0)
	_ahead_text.position = stage.position + Vector2(0.0, ahead.size.y * 0.5 - MARK_PX - 24.0)
	var table_top := stage.position.y + stage.size.y * TABLE_TOP_SHARE
	var room := Rect2(stage.position.x, table_top, stage.size.x, stage.end.y - table_top - TABLE_THICK_PX)
	chart.size = room.size / RIM
	chart.position = room.get_center() - chart.size * 0.5
	_room.position = Vector2.ZERO
	_room.size = size
	_room.queue_redraw()

func _lay_the_card(compact: bool) -> void:
	var inner := _card.size.x - 2.0 * PAD_PX
	_world.position = Vector2(PAD_PX + WORLD_PX * 1.3, PAD_PX + WORLD_PX)
	_world.light_from(Vector2(-1.0, -0.4))
	_name.position = Vector2(PAD_PX + WORLD_PX * 2.8, PAD_PX - 5.0)
	_region.position = _name.position + Vector2(0, 26)
	_close.visible = not compact
	_close.size = Vector2(36, 36)
	_close.position = Vector2(_card.size.x - 44.0, 8.0)
	keep.position = Vector2(PAD_PX, _card.size.y - PAD_PX - BUTTON_PX)
	keep.size = Vector2(inner, BUTTON_PX)
	WfVoyageDesk._stand_in_the_middle(keep)
	_state.position = Vector2(PAD_PX, keep.position.y - 24.0)
	var room := _ship_area().position.y - PAD_PX - HEAD_PX
	_gauges.position = Vector2(PAD_PX, PAD_PX + HEAD_PX)
	_gauges.size = Vector2(inner, minf(room, WfCourseGauges.ROWS * GAUGE_ROW_PX * 1.8))
	_why.position = _gauges.position
	_why.size = Vector2(inner, 60.0)

func _ship_area() -> Rect2:
	var ship_px := SHIP_ROW_PX if _card.size.y >= CARD_UPRIGHT_PX else SHIP_ROW_SHORT_PX
	return Rect2(PAD_PX, keep.position.y - 26.0 - ship_px, _card.size.x - 2.0 * PAD_PX, ship_px)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), WfMenuLook.SPACE)

func _draw_the_card() -> void:
	_card.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.94), WfMenuLook.LINE, 12), Rect2(Vector2.ZERO, _card.size))
	if not _world.visible:
		_card.draw_arc(_world.position, WORLD_PX * 0.6, 0.0, TAU, 32, WfMenuLook.CHOSEN, 1.5, true)
		_card.draw_circle(_world.position, 3.0, WfMenuLook.CHOSEN, true, -1.0, true)
	WfShipDrawing.put(_card, WfShipDrawing.fit(_ship_area(), false))

## The far side of the room: the EYE's window, the people before it, and the table they stand round with its near side free for the visitor.
func _draw_the_room() -> void:
	_room.draw_rect(Rect2(ahead.position, ahead.size), WfMenuLook.EDGE, false, 1.5)
	if _marked:
		_room.draw_arc(ahead.position + ahead.size * 0.5, MARK_PX, 0.0, TAU, 32, WfMenuLook.CHOSEN, 1.5, true)
	var middle := chart.position + chart.size * 0.5
	var half := chart._rim() * RIM
	for along in PEOPLE_ALONG_THE_FAR_RIM:
		_draw_a_person(middle + Vector2(along * half.x, -sqrt(1.0 - along * along) * half.y), half.x * 2.0 * PERSON_SHARE_OF_TABLE, -signf(along))
	_room.draw_colored_polygon(WfMenuLook.ellipse(middle + Vector2(0, TABLE_THICK_PX), half).slice(1), WfMenuLook.RAISED)
	_room.draw_polyline(WfMenuLook.ellipse(middle + Vector2(0, TABLE_THICK_PX), half), WfMenuLook.LINE, 1.2, true)
	_room.draw_colored_polygon(WfMenuLook.ellipse(middle, half).slice(1), TABLE_TOP)
	_room.draw_polyline(WfMenuLook.ellipse(middle, half), WfMenuLook.EDGE, 1.8, true)

func _draw_a_person(at_the_rim: Vector2, wide: float, looks: float) -> void:
	var shoulders := at_the_rim + Vector2(0, -wide * 0.62)
	var head := shoulders + Vector2(looks * wide * 0.05, -wide * 0.36)
	var body := PackedVector2Array([at_the_rim + Vector2(-wide * 0.36, wide * 0.4)])
	for i in 13:
		var turn := PI + PI * i / 12.0
		body.append(shoulders + Vector2(cos(turn) * wide * 0.5, wide * 0.24 + sin(turn) * wide * 0.27))
	body.append(at_the_rim + Vector2(wide * 0.36, wide * 0.4))
	_room.draw_colored_polygon(body, PERSON)
	_room.draw_polyline(body, WfMenuLook.EDGE, 1.2, true)
	_room.draw_circle(head, wide * 0.21, PERSON, true, -1.0, true)
	_room.draw_arc(head, wide * 0.21, 0.0, TAU, 28, WfMenuLook.EDGE, 1.2, true)
