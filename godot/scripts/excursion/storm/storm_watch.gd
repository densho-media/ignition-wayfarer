class_name WfStormWatch
extends CanvasLayer
## Keeps the storm practice going through the walk and the spacewalk: gives the warning, counts the time where the visitor is, lets the days
## behind the refuge's door pass in seconds and shows both. It lives beside the scenes, as a child of WfSession.

const WARNS_AFTER_S := 1.5
const PASSES_IN_S := 12.0
const BELOW_THE_PANELS := 30
const BAR_PX := 5.0
const SCREEN_MARGIN_PX := 24.0
const ABOVE_THE_STICK_PX := 190.0
const PASSING_AT_MOST_PX := Vector2(620.0, 300.0)

var _face := Control.new()
var _doses := WfStormDosePicture.new()
var _here_s := 0.0
var _warned := false

func _init() -> void:
	layer = BELOW_THE_PANELS
	process_mode = Node.PROCESS_MODE_PAUSABLE
	_face.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_face.draw.connect(_draw_the_storm)
	add_child(_face)

func _physics_process(dt: float) -> void:
	_face.visible = WfStormPractice.under_way() and WfStormPractice.beat() in [WfStormPractice.ON_THE_WAY, WfStormPractice.SHELTERED]
	if not WfStormPractice.under_way() or WfSession._leaving_for != "" or WfSession.perspective == "":
		_here_s = 0.0
		_warned = false
		return
	match WfStormPractice.beat():
		WfStormPractice.WARNING: _warn(dt)
		WfStormPractice.ON_THE_WAY: WfStormPractice.spend(place_now(), dt / 3600.0)
		WfStormPractice.SHELTERED: _let_the_days_pass(dt)
	_face.queue_redraw()

func _warn(dt: float) -> void:
	_here_s += dt
	if _warned:
		WfStormPractice.go()
	elif _here_s > WARNS_AFTER_S and not WfInput.touch.is_modal() and not WfInput.overlay.is_modal():
		_warned = true
		WfStormPages.open(WfInput.touch, WfStormPages.WARNING)

func _let_the_days_pass(dt: float) -> void:
	if not WfStormInside.door_stands_shut():
		return
	var left_h := WfStormPractice.hours_left()
	WfStormPractice.spend("refuge", minf(WfStormPractice.lasts_h() * dt / PASSES_IN_S, left_h))
	if WfStormPractice.hours_left() <= 0.0:
		WfStormPractice.end_the_storm()
		WfInput.touch.open_assignments()

static func place_now() -> String:
	return "outside" if WfSession.perspective == "exterior" else WfStormInside.place_now()

func _draw_the_storm() -> void:
	if WfStormPractice.beat() == WfStormPractice.ON_THE_WAY:
		var left := WfStormPractice.share_of_the_warning_left()
		var wide := _face.size.x
		_face.draw_rect(Rect2(0, 0, wide, BAR_PX), WfMenuLook.WARNING if left <= 0.0 else Color(WfMenuLook.SPACE, 0.6))
		_face.draw_rect(Rect2(0, 0, wide * left, BAR_PX), WfMenuLook.SUN)
		return
	var box := _passing_box()
	_face.draw_style_box(WfMenuLook.box(Color(WfMenuLook.SPACE, 0.88), WfMenuLook.LINE, 12), box)
	WfMenuLook.write(_face, _day_words(), box.position + Vector2(box.size.x * 0.5, 22.0), WfMenuLook.TITLE_PX, WfMenuLook.INK, 0)
	_doses.arrange([], box.grow_individual(-16.0, -42.0, -16.0, -12.0))
	_doses.draw(_face)

func _passing_box() -> Rect2:
	var room := _face.size - Vector2.ONE * 2.0 * SCREEN_MARGIN_PX
	var box := room.min(PASSING_AT_MOST_PX)
	var under_it := ABOVE_THE_STICK_PX if WfInput.compact() and _face.size.y > _face.size.x else SCREEN_MARGIN_PX
	return Rect2(Vector2((_face.size.x - box.x) * 0.5, _face.size.y - box.y - under_it), box)

func _day_words() -> String:
	return "Day %d of %d" % [mini(floori(WfStormPractice.sheltered_h() / 24.0) + 1, roundi(WfStormPractice.lasts_h() / 24.0)), roundi(WfStormPractice.lasts_h() / 24.0)]
