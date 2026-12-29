class_name WfStopLine
extends Control
## The walk's stops as one line with stations, in the colour of the ring or trunk each lies in: what kind of place it is, what was seen, and
## the one the way is shown to. A press on a station shows the way there.

signal chosen(index: int)

const ICONS := {"Berths": "berths", "Workshop": "workshop", "Garden": "leaf"}
const ICON_OF_KIND := {"lap": "lap", "drum": "ladder", "trunk": "float", "deck": "down", "back": "flag"}
const ROW_PX := 35.0
const ROW_COMPACT_PX := 25.5
const TALL_PX := 480.0
const WIDE_PX := 286.0
const WIDE_COMPACT_PX := 240.0
const FOOT_PX := 20.0
const PAD_PX := 8.0

var stops := []                         # [{"title", "icon", "line": Color, "done", "shown"}]
var foot := ""
var _rows: Array[Button] = []
var _room_px := INF

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_PASS

func show_stops(now: Array, below: String) -> void:
	if now == stops and below == foot:
		return
	stops = now
	foot = below
	while _rows.size() < stops.size():
		_add_row(_rows.size())
	for i in _rows.size():
		_rows[i].visible = i < stops.size()
		if i < stops.size():
			_rows[i].accessibility_name = stops[i]["title"]
	fit()

func _add_row(i: int) -> void:
	var row := Button.new()
	row.focus_mode = Control.FOCUS_NONE
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		row.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	row.pressed.connect(func(): chosen.emit(i))
	row.mouse_entered.connect(queue_redraw)
	row.mouse_exited.connect(queue_redraw)
	add_child(row)
	_rows.append(row)

func _row_px() -> float:
	return minf(ROW_COMPACT_PX if WfInput.compact() and _room_px < TALL_PX else ROW_PX, (_room_px - 2.0 * PAD_PX - (FOOT_PX if foot != "" else 0.0)) / maxi(stops.size(), 1))

## In a window with less room the stations stand closer together.
func fit(room_px := _room_px) -> void:
	_room_px = room_px
	var wide := WIDE_COMPACT_PX if WfInput.compact() else WIDE_PX
	size = Vector2(wide, stops.size() * _row_px() + 2.0 * PAD_PX + (FOOT_PX if foot != "" else 0.0))
	for i in stops.size():
		_rows[i].position = Vector2(0, PAD_PX + i * _row_px())
		_rows[i].size = Vector2(wide, _row_px())
	queue_redraw()

func _station(i: int) -> Vector2:
	return Vector2(PAD_PX + _row_px() * 0.42 + 2.0, PAD_PX + (i + 0.5) * _row_px())

func _draw() -> void:
	draw_style_box(WfMenuLook.box(Color(WfMenuLook.SPACE, 0.82), WfMenuLook.LINE, 10), Rect2(Vector2.ZERO, size))
	for i in stops.size() - 1:
		draw_line(_station(i), _station(i + 1), Color(stops[i + 1]["line"], 0.9), 3.0, true)
	for i in stops.size():
		_draw_station(i)
	if foot != "":
		draw_circle(Vector2(_station(0).x, size.y - PAD_PX - 8.0), 4.0, WfLearning.POINT_COLOR, true, -1.0, true)
		draw_string(ThemeDB.fallback_font, Vector2(_station(0).x + 18.0, size.y - PAD_PX - 4.0), foot, HORIZONTAL_ALIGNMENT_LEFT, size.x - 40.0, 12, WfLearning.POINT_COLOR)

func _draw_station(i: int) -> void:
	var stop: Dictionary = stops[i]
	var at := _station(i)
	var disc := _row_px() * 0.39
	if stop["shown"] or _rows[i].is_hovered():
		draw_style_box(WfMenuLook.box(Color(WfMenuLook.LIFTED, 0.95), WfMenuLook.CHOSEN if stop["shown"] else WfMenuLook.LINE, 8), Rect2(3, at.y - _row_px() * 0.5 + 1.0, size.x - 6.0, _row_px() - 2.0))
	var fill: Color = WfMenuLook.CHOSEN if stop["shown"] else WfReviewGuide.C_OK if stop["done"] else WfMenuLook.RAISED
	draw_circle(at, disc, fill, true, -1.0, true)
	draw_arc(at, disc, 0.0, TAU, 32, fill if stop["shown"] or stop["done"] else stop["line"], 1.6, true)
	WfMenuIcons.put(self, stop["icon"], at, disc * 1.4, WfMenuLook.SPACE if stop["shown"] or stop["done"] else WfMenuLook.INK)
	var px := 13 if WfInput.compact() else 15
	draw_string(ThemeDB.fallback_font, Vector2(at.x + disc + 9.0, at.y + px * 0.36), stop["title"], HORIZONTAL_ALIGNMENT_LEFT, size.x - at.x - disc - 14.0, px,
		WfMenuLook.CHOSEN if stop["shown"] else WfMenuLook.QUIET if stop["done"] else WfMenuLook.INK)

static func icon_of(checkpoint: Dictionary) -> String:
	return ICONS.get(checkpoint.get("short", ""), ICON_OF_KIND.get(checkpoint["kind"], "dot"))
