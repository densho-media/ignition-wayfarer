class_name WfWelcomePicture
extends WfScreenPicture
## The first look at the controls: the small screen, and beside it what each part does, joined to its place on the screen.

const ROW_PX := 54.0

var explained := []                     # [control id, icon, name, what it does]

func _init(real_px: Vector2, seen: Array, told: Array) -> void:
	super(real_px, seen, [])
	explained = told
	explained.sort_custom(func(a, b): return _height_of(a[0]) < _height_of(b[0]))
	picked = -1

## The rows follow the controls down the screen, so their lines do not cross.
func _height_of(id: String) -> float:
	for control in controls:
		if control["id"] == id:
			return control["rect"].get_center().y * 10.0 - control["rect"].get_center().x
	return INF

func attach(backdrop: Control) -> void:
	_pad.draw.connect(_draw_the_screen)
	backdrop.add_child(_pad)

func arrange(_places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_set_screen(Rect2(within.position, Vector2(within.size.x * (0.36 if upright else 0.5), within.size.y)))

func draw(on: CanvasItem) -> void:
	var left := small.end.x + 40.0
	var wide := area.end.x - left - 48.0
	var row := minf(area.size.y / explained.size(), ROW_PX if not upright else 84.0)
	var top := area.position.y + maxf((minf(area.size.y, small.size.y) - row * explained.size()) * 0.5, 0.0)
	for i in explained.size():
		var told: Array = explained[i]
		var at := Vector2(left + 17.0, top + row * (i + 0.5))
		_join_to_the_screen(on, told[0], at - Vector2(17.0, 0))
		on.draw_circle(at, 17.0, WfMenuLook.RAISED, true, -1.0, true)
		on.draw_arc(at, 17.0, 0.0, TAU, 36, WfMenuLook.CHOSEN, 1.6, true)
		WfMenuIcons.put(on, told[1], at, 21.0, WfMenuLook.INK)
		_write_row(on, Vector2(at.x + 26.0, at.y), wide, told)

func _write_row(on: CanvasItem, at: Vector2, wide: float, told: Array) -> void:
	var font := ThemeDB.fallback_font
	var what_size := WfMenuLook.size_of(told[3], WfMenuLook.NOTE_PX + 1, wide)
	var top := at.y - (what_size.y + 19.0) * 0.5
	on.draw_string(font, Vector2(at.x, top + font.get_ascent(WfMenuLook.NAME_PX)), told[2], HORIZONTAL_ALIGNMENT_LEFT, wide, WfMenuLook.NAME_PX, WfMenuLook.CHOSEN)
	on.draw_multiline_string(font, Vector2(at.x, top + 19.0 + font.get_ascent(WfMenuLook.NOTE_PX + 1)), told[3], HORIZONTAL_ALIGNMENT_LEFT, wide, WfMenuLook.NOTE_PX + 1, -1, WfMenuLook.INK)

func _join_to_the_screen(on: CanvasItem, id: String, from: Vector2) -> void:
	for control in controls:
		if control["id"] == id:
			var rect: Rect2 = control["rect"]
			var to := small.position + on_small(rect.get_center())
			to.x = small.position.x + on_small(rect.end).x if id != "look" else to.x + 32.0
			WfMenuLook.join(on, from, to, Color(WfMenuLook.CHOSEN, 0.75), true)
			on.draw_circle(to, 2.5, WfMenuLook.CHOSEN, true, -1.0, true)
			return
