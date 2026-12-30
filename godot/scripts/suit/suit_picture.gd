class_name WfSuitPicture
extends WfMenuPicture
## The suit taken apart: the six layers beside the suit (WfSuitStage) with a line to where each sits, and the drawing of what the chosen one does
## (WfSuitSection). A wide screen has the drawing on the right, a tall one under the suit.

const STAGE_SHARE_LYING := 0.50
const STAGE_SHARE_LOW := 0.62
const STAGE_SHARE_UPRIGHT := 0.56
const GAP_PX := 14.0
const LIST_WIDEST_PX := 176.0
const COLUMN_PX := 88.0
const ROW_LEAST_PX := 46.0
const CLOSE_LABEL_PX := 14.0
const OPEN_LINE_PX := 19.0

var stage: WfSuitStage
var section := WfSuitSection.new()
var chosen := ""
var open_values := []                   # what the suit's owners have not released, one line each
var _suit := Rect2()
var _places := {}

func _init(shown_on: WfSuitStage) -> void:
	stage = shown_on

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_places.clear()
	for place in places:
		_places[place.spot] = place
	var whole := chosen == ""
	var beside: Rect2
	if upright:
		var tall := area.size.y * (1.0 if whole else STAGE_SHARE_UPRIGHT)
		_suit = Rect2(area.position, Vector2(area.size.x, tall))
		beside = Rect2(area.position + Vector2(0, tall + GAP_PX), Vector2(area.size.x, area.size.y - tall - GAP_PX))
		_two_columns(places)
	else:
		var low := area.size.y < places.size() * ROW_LEAST_PX
		var wide := area.size.x * (0.72 if whole else STAGE_SHARE_LOW if low else STAGE_SHARE_LYING)
		_suit = Rect2(area.position + Vector2((area.size.x - wide) * 0.5 if whole else 0.0, 0), Vector2(wide, area.size.y))
		beside = Rect2(area.position + Vector2(wide + GAP_PX, CLOSE_LABEL_PX), Vector2(area.size.x - wide - GAP_PX, area.size.y - CLOSE_LABEL_PX))
		if low:
			_two_lists(places)
		else:
			_one_list(places)
	section.area = Rect2(beside.position, beside.size - Vector2(0, open_values.size() * OPEN_LINE_PX + (6.0 if not open_values.is_empty() else 0.0)))

func _two_columns(places: Array) -> void:
	var half := ceili(places.size() / 2.0)
	var row := _suit.size.y / half
	for i in places.size():
		var left := _suit.position.x if i < half else _suit.end.x - COLUMN_PX
		places[i].lay(Rect2(left, _suit.position.y + (i % half) * row, COLUMN_PX, minf(row, 80.0)), false)
	stage.lay(Rect2(_suit.position + Vector2(COLUMN_PX, 0), _suit.size - Vector2(2.0 * COLUMN_PX, 0)))

func _one_list(places: Array) -> void:
	var needed: float = places.reduce(func(most, place): return maxf(most, place.wide_needed()), 0.0)
	var wide := minf(needed, LIST_WIDEST_PX)
	var row := clampf(_suit.size.y / places.size(), 0.0, 74.0)
	var top := _suit.position.y + (_suit.size.y - row * places.size()) * 0.5
	for i in places.size():
		places[i].lay(Rect2(_suit.position.x, top + i * row, wide, minf(row, ROW_LEAST_PX)))
	stage.lay(Rect2(_suit.position + Vector2(wide + GAP_PX, 0), _suit.size - Vector2(wide + GAP_PX, 0)))

func _two_lists(places: Array) -> void:
	var half := ceili(places.size() / 2.0)
	var row := _suit.size.y / half
	var widths := [places.slice(0, half), places.slice(half)].map(func(list): return list.reduce(func(most, place): return maxf(most, place.wide_needed()), 0.0))
	for i in places.size():
		var left: float = _suit.position.x if i < half else _suit.end.x - widths[1]
		places[i].lay(Rect2(left, _suit.position.y + (i % half) * row, widths[i / half], row))
	stage.lay(Rect2(_suit.position + Vector2(widths[0], 0), _suit.size - Vector2(widths[0] + widths[1], 0)))

func _line_start(place: WfMenuPlace, to: Vector2) -> Vector2:
	var from := place.disc_middle()
	if upright or to.x < from.x:
		return from + Vector2(signf(to.x - from.x) * WfMenuPlace.DISC_PX, 0)
	return Vector2(place.position.x + place.wide_needed(), from.y)

func draw(on: CanvasItem) -> void:
	for id in _places:
		if stage.shows(id) and (chosen == "" or id == chosen):
			var place: WfMenuPlace = _places[id]
			var to := stage.place_of(id)
			var ink := WfMenuLook.CHOSEN if id == chosen else Color(WfMenuLook.EDGE, 0.55)
			WfMenuLook.join(on, _line_start(place, to), to, ink, true, 2.0 if id == chosen else 1.2)
			on.draw_circle(to, 3.0, ink, true, -1.0, true)
	if chosen == "":
		return
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.55), Color(WfMenuLook.LINE, 0.8), 10), section.area.grow(4.0))
	section.draw(on)
	var font := ThemeDB.fallback_font
	for i in open_values.size():
		var at := Vector2(section.area.position.x, section.area.end.y + 10.0 + i * OPEN_LINE_PX)
		on.draw_string(font, at + Vector2(0, font.get_ascent(WfMenuLook.NOTE_PX)), open_values[i], HORIZONTAL_ALIGNMENT_LEFT, section.area.size.x, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
