class_name WfScreenPicture
extends WfLinesPicture
## The screen in the visitor's hands, drawn small with every control where it really is: a press on one tells what it does. Beside it the
## settings hang on their lines (WfLinesPicture).

const SCREEN_SHARE := 0.37
const WORDS_TALL_PX := 74.0
const UPRIGHT_SCREEN_TALL_PX := 236.0
const GAP_PX := 18.0
const NEAR_PX := 60.0

var screen_px := Vector2.ZERO           # the real screen
var controls := []                      # [{"id", "name", "rect", "icon", "what"}] on the real screen
var picked := 0
var tell_picked := Callable()
var small := Rect2()
var _pad := Control.new()
var _name := Label.new()
var _words := Label.new()

func _init(real_px: Vector2, seen: Array, lines: Array, first := 0) -> void:
	super(lines)
	screen_px = real_px
	controls = seen
	picked = clampi(first, 0, maxi(seen.size() - 1, 0))

func attach(backdrop: Control) -> void:
	if controls.is_empty():
		return
	_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	backdrop.add_child(WfMenuLook.words(_name, WfMenuLook.NAME_PX, WfMenuLook.CHOSEN))
	backdrop.add_child(WfMenuLook.words(_words, 13, WfMenuLook.INK))
	_pad.gui_input.connect(_press)
	_pad.draw.connect(_draw_the_screen)
	backdrop.add_child(_pad)
	_tell()

func arrange(places: Array, within: Rect2) -> void:
	if controls.is_empty():
		super(places, within)
		return
	var stands := within.size.y > within.size.x
	if stands:
		_set_screen(Rect2(within.position, Vector2(within.size.x * 0.42, UPRIGHT_SCREEN_TALL_PX)))
		_set_words(Rect2(small.end.x + GAP_PX, small.position.y, within.end.x - small.end.x - GAP_PX, small.size.y))
		var under := UPRIGHT_SCREEN_TALL_PX + GAP_PX
		super(places, Rect2(within.position + Vector2(0, under), within.size - Vector2(0, under)))
		return
	var wide := within.size.x * SCREEN_SHARE
	_set_screen(Rect2(within.position, Vector2(wide, within.size.y - WORDS_TALL_PX)))
	_set_words(Rect2(within.position.x, small.end.y + 8.0, wide, WORDS_TALL_PX - 8.0))
	beside = wide + GAP_PX * 1.6
	super(places, within)

func _set_screen(room: Rect2) -> void:
	var fitted := screen_px * minf(room.size.x / screen_px.x, room.size.y / screen_px.y)
	small = Rect2(room.position, fitted)
	_pad.position = small.position
	_pad.size = small.size
	_pad.queue_redraw()

func _set_words(room: Rect2) -> void:
	_name.position = room.position
	_words.position = room.position + Vector2(0, 21)
	_words.size = room.size - Vector2(0, 21)

func on_small(real: Vector2) -> Vector2:
	return real * small.size.x / screen_px.x

func _press(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		return
	var nearest := NEAR_PX
	for i in controls.size():
		var rect: Rect2 = controls[i]["rect"]
		var at := Rect2(on_small(rect.position), on_small(rect.size))
		var far: float = event.position.distance_to(at.get_center()) if not at.has_point(event.position) else 0.0
		if far < nearest:
			nearest = far
			picked = i
	_tell()

func _tell() -> void:
	_name.text = controls[picked]["name"]
	_words.text = controls[picked]["what"]
	_pad.queue_redraw()
	if tell_picked.is_valid():
		tell_picked.call(picked)

func _draw_the_screen() -> void:
	_pad.draw_style_box(WfMenuLook.box(Color("0a1018"), WfMenuLook.EDGE, 9, 2), Rect2(Vector2.ZERO, small.size))
	for i in controls.size():
		_draw_control(controls[i], i == picked)

func _draw_control(control: Dictionary, is_picked: bool) -> void:
	var rect := Rect2(on_small(control["rect"].position), on_small(control["rect"].size))
	var edge := WfMenuLook.CHOSEN if is_picked else WfMenuLook.EDGE
	var icon_px := clampf(minf(rect.size.x, rect.size.y) * 0.82, 13.0, 26.0)
	if control["id"] in ["stick", "rstick"]:
		_pad.draw_circle(rect.get_center(), rect.size.x * 0.5, Color(edge, 0.22), true, -1.0, true)
		_pad.draw_arc(rect.get_center(), rect.size.x * 0.5, 0.0, TAU, 40, edge, 1.6, true)
	elif control["id"] == "look":
		_draw_the_drag(rect, edge)
	else:
		_pad.draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN if is_picked else WfMenuLook.LIFTED, edge, 4), rect)
	var on_amber: bool = is_picked and not control["id"] in ["stick", "rstick", "look"]
	WfMenuIcons.put(_pad, control["icon"], rect.get_center(), icon_px, WfMenuLook.ON_CHOSEN if on_amber else WfMenuLook.CHOSEN if is_picked else WfMenuLook.INK)

func _draw_the_drag(rect: Rect2, ink: Color) -> void:
	var middle := rect.get_center()
	for turn in 4:
		var out := Vector2.from_angle(TAU * turn / 4.0)
		var tip := middle + out * 30.0
		_pad.draw_line(middle + out * 17.0, tip, ink, 1.6, true)
		for side in [2.5, -2.5]:
			_pad.draw_line(tip, tip + out.rotated(side) * 6.0, ink, 1.6, true)
