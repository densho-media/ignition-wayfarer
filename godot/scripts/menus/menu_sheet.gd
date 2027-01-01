class_name WfMenuSheet
extends Control
## A whole-screen menu: a title, a few words, and the drawn map of what can be chosen (WfMenuMap). Close stands in the upper right corner,
## places that belong to no part of the picture in a row at the foot. The same on a phone, held either way, and on a desktop.

const EDGE_PX := 14.0
const CLOSE := "close"
const CLOSE_PX := 46.0
const TITLE_ROW_PX := 30.0
const HEAD_GAP_PX := 8.0
const WORDS_AT_MOST_SHARE := 0.42
const WIDEST_PX := 1180.0
const WORDS_PX := 13
const READ_PX := 16
const SCROLL_BAR_PX := 12.0              # words that only just fit would wrap once their bar shows

var title := Label.new()
var words := Label.new()
var map := WfMenuMap.new()
var reads := false                      # the words are what this sheet is for, the picture stands beside them
var keys := WfKeyText.label(13, WfMenuLook.QUIET)      # what the keyboard does here, at the foot of a desktop window
var _scroll := ScrollContainer.new()
var _laid_out_for := []

func _init() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	WfMenuLook.words(title, WfMenuLook.TITLE_PX, WfMenuLook.INK)
	WfMenuLook.words(words, WORDS_PX, WfMenuLook.QUIET.lightened(0.25))
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.add_child(words)
	map.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(map.backdrop)
	add_child(map)
	add_child(title)
	add_child(_scroll)
	keys.visible = false
	add_child(keys)
	visible = false

func begin(head: String, said: String, picture: WfMenuPicture, to_read := false) -> void:
	for place in map.places():
		place.queue_free()
	title.text = head
	words.text = said
	reads = to_read
	words.add_theme_font_size_override("font_size", READ_PX if reads else WORDS_PX)
	words.add_theme_color_override("font_color", WfMenuLook.INK if reads else WfMenuLook.QUIET.lightened(0.25))
	map.show_picture(picture)
	keys.visible = false
	_laid_out_for = []

func add(place: WfMenuPlace) -> WfMenuPlace:
	map.add_child(place)
	_laid_out_for = []
	return place

func tell_keys(said: String) -> void:
	keys.text = WfKeySymbols.rich(said, 12)
	keys.visible = true

## page_row: what the web page keeps in the upper left corner (its Exit and Full screen buttons).
func layout(safe: Array, page_row: Vector2) -> void:
	var asked := [size, safe, page_row, words.text, map.places().size()]
	if asked == _laid_out_for:
		return
	_laid_out_for = asked
	var left := float(safe[0]) + EDGE_PX
	var right := size.x - float(safe[2]) - EDGE_PX
	var margin := maxf((right - left - WIDEST_PX) * 0.5, 0.0)
	left += margin
	right -= margin
	var top := float(safe[1]) + EDGE_PX * 0.6
	var bottom := size.y - float(safe[3]) - EDGE_PX
	var upright := size.y > size.x
	keys.position = Vector2(left + 80.0, size.y - 34.0)
	keys.size = Vector2(right - left - 80.0, 24.0)
	var places := map.places()
	var close := places.filter(func(place): return place.spot == CLOSE)
	for place in close:
		place.lay(Rect2(right - CLOSE_PX, top, CLOSE_PX, CLOSE_PX), false)
	var head_left := left if upright else maxf(left, float(safe[0]) + page_row.x + EDGE_PX if page_row != Vector2.ZERO else left)
	var head_top := top + (page_row.y if upright else 0.0)
	title.position = Vector2(head_left, head_top)
	var head_right := right if upright else right - CLOSE_PX - EDGE_PX
	var foot_places := places.filter(func(place): return place.spot == "")
	var foot_tall := WfMenuPicture.rows(foot_places, Rect2(left, 0, right - left, 0))
	WfMenuPicture.rows(foot_places, Rect2(left, bottom - foot_tall, right - left, foot_tall))
	var middle_bottom := bottom - foot_tall - (EDGE_PX if foot_tall > 0.0 else 0.0)
	var drawn := places.filter(func(place): return place.spot != "" and place.spot != CLOSE)
	var words_top := head_top + TITLE_ROW_PX
	if reads:
		_lay_words_and_picture(Rect2(left, maxf(words_top, top + CLOSE_PX) + HEAD_GAP_PX, right - left, 0), middle_bottom, drawn, upright)
	else:
		var words_tall := 0.0 if words.text == "" else minf(_words_tall(head_right - head_left), (middle_bottom - words_top) * WORDS_AT_MOST_SHARE)
		_scroll.position = Vector2(head_left, words_top)
		_scroll.size = Vector2(head_right - head_left, words_tall)
		var picture_top := maxf(words_top + words_tall, top + (0.0 if upright else CLOSE_PX)) + HEAD_GAP_PX
		map.picture.arrange(drawn, Rect2(left, picture_top, right - left, middle_bottom - picture_top))
	map.queue_redraw()

func _words_tall(wide: float) -> float:
	var line := WfMenuLook.size_of("A", WORDS_PX).y
	return WfMenuLook.size_of(words.text, WORDS_PX, wide - SCROLL_BAR_PX).y / line * (line + words.get_theme_constant("line_spacing")) + 2.0

func _lay_words_and_picture(from: Rect2, bottom: float, drawn: Array, upright: bool) -> void:
	var tall := bottom - from.position.y
	if upright:
		var picture_tall := minf(tall * 0.32, 200.0)
		map.picture.arrange(drawn, Rect2(from.position, Vector2(from.size.x, picture_tall)))
		_scroll.position = from.position + Vector2(0, picture_tall + EDGE_PX)
		_scroll.size = Vector2(from.size.x, tall - picture_tall - EDGE_PX)
	else:
		_scroll.position = from.position
		_scroll.size = Vector2(from.size.x * 0.52, tall)
		map.picture.arrange(drawn, Rect2(from.position + Vector2(from.size.x * 0.55, 0), Vector2(from.size.x * 0.45, tall)))

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), WfMenuLook.SPACE)
