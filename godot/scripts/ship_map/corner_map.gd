class_name WfCornerMap
extends Control
## The ship map kept small in a corner of every experience: the same hologram and view as the opened map (WfShipMap), with you, the place you
## are heading for and the way there. Under it stand the key that opens the map and the button to the controls. A press on it opens it.

signal wants_open

const GROUP := "corner_map"
const WIDE_PX := 238.0
const PICTURE_PX := 190.0
const ROW_PX := 40.0
const PHONE_SIDE_PX := 112.0
const PHONE_ROW_PX := 44.0
const GAP_PX := 6.0
const NEAR_A_CORNER := 8
const NEARER := 0.82
const DRAWN_EVERY_S := 0.12
const WAY_EVERY_S := 1.0
const MARK_SHARE := 0.022
const WAY_SHARE := 0.007
const TOUCH_HINT := "Tap: map"

var guide: WfMapGuide
var picture := Button.new()
var controls := Button.new()
var open_hint := WfKeyText.label(14, Color.WHITE, false)
var sub := SubViewport.new()
var eye: Camera3D
var hologram: WfShipHologram
var _you := _mark(WfShipMap.YOU_COLOR)
var _next := _mark(WfHabitatTour.COLOR_NEXT)
var _way := MeshInstance3D.new()
var _drawn_s := 0.0
var _way_s := 0.0
var _way_to := ""

func _init(g: WfMapGuide) -> void:
	guide = g
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	sub.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(sub)
	eye = WfShipView.eye_in(sub)
	hologram = WfShipHologram.new()
	_way.material_override = WfShipHologram._plain(WfHabitatTour.COLOR_NEXT)
	for drawn in [hologram, _way, _next, _you]:
		sub.add_child(drawn)
	_dress_the_picture()
	WfMenuLook.dress(controls, "keys")
	controls.focus_mode = Control.FOCUS_NONE
	controls.accessibility_name = "Controls"
	controls.pressed.connect(WfInput.open_controls)
	add_child(controls)
	add_child(open_hint)
	place(Vector2.ZERO)

func _dress_the_picture() -> void:
	picture.focus_mode = Control.FOCUS_NONE
	picture.accessibility_name = "Open the map"
	picture.expand_icon = true
	picture.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for look in ["normal", "hover", "pressed", "focus"]:
		var frame := WfMenuLook.box(Color(0.012, 0.02, 0.038), WfMenuLook.EDGE if look == "hover" else WfMenuLook.LINE, NEAR_A_CORNER)
		frame.set_content_margin_all(2.0)
		picture.add_theme_stylebox_override(look, frame)
	picture.pressed.connect(func(): wants_open.emit())
	add_child(picture)

static func _mark(colour: Color) -> MeshInstance3D:
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 12
	ball.rings = 6
	var shown := MeshInstance3D.new()
	shown.mesh = ball
	var paint := WfShipHologram._plain(colour)
	paint.no_depth_test = true
	paint.render_priority = 1
	shown.material_override = paint
	return shown

static func size_here() -> Vector2:
	return Vector2(PHONE_SIDE_PX, PHONE_SIDE_PX + GAP_PX + PHONE_ROW_PX) if WfInput.compact() else Vector2(WIDE_PX, PICTURE_PX + GAP_PX + ROW_PX)

func place(at: Vector2) -> void:
	position = at
	size = size_here()
	var compact: bool = WfInput.compact()
	picture.size = Vector2(size.x, PHONE_SIDE_PX if compact else PICTURE_PX)
	controls.add_theme_font_size_override("font_size", 14)
	_say_the_keys()
	var density := maxf(get_viewport().get_screen_transform().get_scale().x, 1.0) if is_inside_tree() else 1.0
	sub.size = Vector2i((picture.size - Vector2(4, 4)) * density)
	picture.icon = sub.get_texture()

func _ready() -> void:
	add_to_group(GROUP)
	WfInput.bindings_changed.connect(_say_the_keys)
	place(position)

func _say_the_keys() -> void:
	var row_y := picture.size.y + GAP_PX
	open_hint.visible = not WfInput.compact()
	if WfInput.compact():
		controls.text = "Controls"
		controls.position = Vector2(0, row_y)
		controls.size = Vector2(size.x, PHONE_ROW_PX)
		return
	open_hint.text = WfKeyText.rich("%s Map" % (TOUCH_HINT if WfInput.uses_touch_labels() else "[%s]" % WfInput.label(guide.map_action())))
	open_hint.position = Vector2(4, row_y + 8.0)
	controls.text = "Controls" if WfInput.uses_touch_labels() else "Controls  %s" % WfInput.label("ui.codex")
	controls.size = Vector2(0, ROW_PX)
	controls.size.x = controls.get_combined_minimum_size().x
	controls.position = Vector2(size.x - controls.size.x, row_y)

func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	_drawn_s += dt
	_way_s += dt
	if _drawn_s < DRAWN_EVERY_S:
		return
	_drawn_s = 0.0
	_look()
	sub.render_target_update_mode = SubViewport.UPDATE_ONCE

func _look() -> void:
	var area: WfShipView.Area = guide.starts_with() if WfShipView.chosen_area < 0 else WfShipView.chosen_area
	var angle: Dictionary = WfShipView.ANGLES[WfShipView.chosen_angle]
	var from_m: float = WfShipView.FROM_M[area]
	eye.fov = WfShipView.fov_deg(area) * (1.0 if area == WfShipView.Area.SHIP and WfShipView.chosen_angle == 0 else NEARER)
	_you.position = guide.here()["p"]
	eye.transform = WfShipView.pose(WfShipView.focus(area, from_m, _you.position, angle["yaw"]), angle["yaw"], angle["pitch"], from_m)
	hologram.show_about(WfShipView.hull_share(from_m), WfShipView.ring_of(area))
	var goal := WfShipPlaces.by_id(guide.next_id())
	_next.visible = not goal.is_empty()
	_way.visible = _next.visible
	for mark: MeshInstance3D in [_you, _next]:
		mark.scale = Vector3.ONE * MARK_SHARE * from_m * tan(deg_to_rad(eye.fov) * 0.5) / tan(deg_to_rad(WfShipView.FOV_DEG) * 0.5)
	if goal.is_empty():
		_way_to = ""
		return
	_next.position = goal["p"]
	if _way_s > WAY_EVERY_S or _way_to != goal["id"]:
		_way_s = 0.0
		_way_to = goal["id"]
		var points := guide.way_to(goal)
		_way.mesh = WfShipMap.tube_mesh(points, WAY_SHARE * from_m) if points.size() > 1 else null
