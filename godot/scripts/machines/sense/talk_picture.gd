class_name WfSenseTalkPicture
extends WfMenuPicture
## The ship's computer and the Robocrat side by side, each with its own answer to the same question.

const WORDS_PX := 17
const BUBBLE_PAD := Vector2(14.0, 9.0)
const TAIL_PX := 12.0

var room: WfSenseRoom

func _init(of: WfSenseRoom) -> void:
	room = of

func draw(on: CanvasItem) -> void:
	var px := clampf(minf(area.size.x * 0.09, area.size.y * 0.16), 16.0, 76.0)
	for side in [0, 1]:
		var middle := Vector2(area.position.x + area.size.x * (0.25 + 0.5 * side), minf(area.get_center().y + px * 0.8, area.end.y - px * 1.1 - 32.0))
		if side == 0:
			_draw_the_computer(on, middle, px)
		else:
			WfSenseRobocrat.head(on, middle, px)
		WfMenuLook.write(on, ["Ship's computer", "Robocrat"][side], middle + Vector2(0, px * 1.1 + 18.0), WfMenuLook.NAME_PX, WfMenuLook.QUIET, 0)
		if room.talk >= 0:
			_say(on, room.ASKED[room.talk][2 + side], middle - Vector2(0, px * 1.4), WfMenuLook.QUIET if side == 0 else WfSenseRobocrat.EYES)

func _draw_the_computer(on: CanvasItem, middle: Vector2, px: float) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 6, 2), Rect2(middle - Vector2(px * 1.3, px), Vector2(px * 2.6, px * 1.8)))
	for i in 3:
		on.draw_line(middle + Vector2(-px * 0.9, px * (0.36 * i - 0.5)), middle + Vector2(px * [0.7, 0.2, 0.5][i], px * (0.36 * i - 0.5)), WfMenuLook.SHUT, 2.0, true)

func _say(on: CanvasItem, words: String, tail: Vector2, ink: Color) -> void:
	var room_px := area.size.x * 0.46 - 2.0 * BUBBLE_PAD.x
	var size := WfMenuLook.size_of(words, WORDS_PX, minf(room_px, WfMenuLook.size_of(words, WORDS_PX).x + 2.0))
	var bubble := Rect2(tail - Vector2(size.x * 0.5 + BUBBLE_PAD.x, size.y + 2.0 * BUBBLE_PAD.y + TAIL_PX), size + 2.0 * BUBBLE_PAD)
	on.draw_colored_polygon(PackedVector2Array([tail, tail + Vector2(-8, -TAIL_PX - 1.0), tail + Vector2(8, -TAIL_PX - 1.0)]), ink)
	on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 12, 0), bubble)
	on.draw_multiline_string(ThemeDB.fallback_font, bubble.position + BUBBLE_PAD + Vector2(0, ThemeDB.fallback_font.get_ascent(WORDS_PX)), words, HORIZONTAL_ALIGNMENT_CENTER, size.x, WORDS_PX, -1, WfMenuLook.ON_CHOSEN)
