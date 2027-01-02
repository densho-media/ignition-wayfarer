class_name WfFlightCorner
extends WfCornerMap
## The corner map of a flying ship: the solar map and, smaller beside it, the ship as it stands in space (WfShipStance). Both are seen from
## the same side, so the ship in its picture points the way its arrow points on the map. A press on either opens its large map.

signal wants_the_chart_table

const MAP_PX := 238.0
const SHIP_PX := 172.0
const WORDS_LINE_PX := 18.0
const PHONE_MAP_PX := 100.0
const PHONE_SHIP_PX := 88.0
const TURN_DRAWN_EVERY_S := 0.04
const TURN_SEEN_RAD := 0.004
const STILL_DRAWN_EVERY_S := 1.0
const FRAME_PX := 2.0
const WORDS_PX := 13
const PHONE_WORDS_PX := 11

var map: WfFlightMap
var map_button := Button.new()
var map_hint := WfKeyText.label(14, Color.WHITE, false)
var stance := WfShipStance.new()
var words: Array[Label] = [Label.new(), Label.new(), Label.new()]
var _back := Panel.new()
var _shown_bow := Vector3.ZERO

func _init(g: WfMapGuide, solar_map: WfFlightMap) -> void:
	super(g)
	map = solar_map
	_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_back.add_theme_stylebox_override("panel", WfMenuLook.box(Color(0.012, 0.02, 0.038, 0.88), WfMenuLook.LINE, NEAR_A_CORNER))
	add_child(_back)
	move_child(_back, 0)
	add_child(map)
	map_button.focus_mode = Control.FOCUS_NONE
	map_button.accessibility_name = "Open the chart table"
	for look in ["normal", "pressed", "focus", "disabled"]:
		map_button.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	map_button.add_theme_stylebox_override("hover", WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, NEAR_A_CORNER))
	map_button.pressed.connect(func(): wants_the_chart_table.emit())
	add_child(map_button)
	add_child(map_hint)
	picture.accessibility_name = "Open the map of the ship"
	for look in ["normal", "pressed", "focus"]:
		picture.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	picture.add_theme_stylebox_override("hover", WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, NEAR_A_CORNER))
	picture.add_child(stance)
	for line in words:
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		add_child(line)
	for mark in [_you, _next, _way]:
		mark.visible = false
	hologram.show_about(1.0, -1)
	stance.stand(eye)
	place(position)

func room() -> Vector2:
	var compact: bool = WfInput.compact()
	var side := PHONE_MAP_PX if compact else MAP_PX
	var ship := PHONE_SHIP_PX if compact else SHIP_PX
	return Vector2(ship + (side if _map_is_shown() else 0.0), side + GAP_PX + (PHONE_ROW_PX if compact else ROW_PX))

func _map_is_shown() -> bool:
	return map != null and map.visible

func place(at: Vector2) -> void:
	if map == null:
		return
	position = at
	size = room()
	var compact: bool = WfInput.compact()
	var side := PHONE_MAP_PX if compact else MAP_PX
	var ship := PHONE_SHIP_PX if compact else SHIP_PX
	var ship_x := size.x - ship
	_back.size = Vector2(size.x, side)
	map.small = compact
	map.size = Vector2(side, side)
	map_button.visible = map.visible
	map_button.size = map.size
	var line_px := WORDS_LINE_PX if not compact else 16.0
	var lines := 1 if compact else words.size()
	picture.position = Vector2(ship_x, FRAME_PX)
	picture.size = Vector2(ship - FRAME_PX, side - lines * line_px - 6.0)
	stance.size = picture.size
	stance.small = compact
	for i in words.size():
		words[i].visible = i < lines
		WfMenuLook.words(words[i], PHONE_WORDS_PX if compact else WORDS_PX if i == 0 else WfMenuLook.NOTE_PX, WfMenuLook.INK if i == 0 else WfMenuLook.QUIET)
		words[i].position = Vector2(ship_x, picture.size.y + FRAME_PX + i * line_px)
		words[i].size = Vector2(ship, line_px)
	controls.add_theme_font_size_override("font_size", 14)
	_say_the_keys()
	var density := maxf(get_viewport().get_screen_transform().get_scale().x, 1.0) if is_inside_tree() else 1.0
	sub.size = Vector2i(picture.size * density)
	picture.icon = sub.get_texture()
	_shown_bow = Vector3.ZERO

func _say_the_keys() -> void:
	if map == null:
		return
	var compact: bool = WfInput.compact()
	var row_y := _back.size.y + GAP_PX
	open_hint.visible = not compact
	map_hint.visible = not compact and map.visible and not map_button.disabled and not WfInput.uses_touch_labels()
	controls.text = "Controls" if WfInput.uses_touch_labels() or compact else "Controls  %s" % WfInput.label("ui.codex")
	if compact:
		controls.size = Vector2(PHONE_SIDE_PX, PHONE_ROW_PX)
		controls.position = Vector2(size.x - controls.size.x, row_y)
		return
	map_hint.text = WfKeyText.rich("[%s] Chart table" % WfInput.label("helm.table"))
	map_hint.position = Vector2(4, row_y + 8.0)
	open_hint.text = WfKeyText.rich(TOUCH_HINT if WfInput.uses_touch_labels() else "[%s] Ship map" % WfInput.label(guide.map_action()) if map.visible else "[%s] Map" % WfInput.label(guide.map_action()))
	open_hint.position = Vector2(4.0 + (map_hint.get_combined_minimum_size().x + 14.0 if map_hint.visible else 0.0), row_y + 8.0)
	controls.size = Vector2(0, ROW_PX)
	controls.size.x = controls.get_combined_minimum_size().x
	controls.position = Vector2(size.x - controls.size.x, row_y)

func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	_drawn_s += dt
	var heading: WfHeading = guide.heading()
	var turned := heading.bow.angle_to(_shown_bow) > TURN_SEEN_RAD if _shown_bow != Vector3.ZERO else true
	if _drawn_s < (TURN_DRAWN_EVERY_S if turned else STILL_DRAWN_EVERY_S):
		return
	_drawn_s = 0.0
	_shown_bow = heading.bow
	hologram.basis = WfShipStance.ECLIPTIC_UPRIGHT * heading.ship_to_ecliptic
	stance.show_heading(heading)
	var told := heading.words(WfInput.compact())
	for i in words.size():
		words[i].text = told[i] if i < told.size() else ""
	sub.render_target_update_mode = SubViewport.UPDATE_ONCE
