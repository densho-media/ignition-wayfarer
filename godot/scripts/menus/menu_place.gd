class_name WfMenuPlace
extends Button
## One thing to choose on a drawn menu: its icon in a disc and its name beside or under it. The disc is where the lines of the drawing end
## (disc_middle). `text` stays the button's plain name for keys, screen readers and checks; the drawing shows it as name and value.

enum Tone {PLAIN, MAIN, ON, OFF, BAD}

const DISC_PX := 19.0
const ICON_PX := 23.0
const GAP_PX := 9.0
const PAD_PX := 4.0
const DISC_TARGET_PX := 2.0 * (DISC_PX + PAD_PX)
const NOTE_WIDE_PX := 196.0
const PILL_PAD_PX := 12.0
const VALUE_AFTER := ": "
const DONE := "✓ "
const LETTER_PX := 15
const LONG_LETTERS_PX := 11
const FOCUS_RING_PX := 4.0
const BADGE_PX := 8.5

var icon_name := "dot"
var letters := ""                       # who or which one, in the disc instead of an icon
var wordless := false                   # only the disc; its name shows while it is pointed at
var badge := ""                         # a small amber icon on the disc: what a press does to the thing the disc stands for
var tone := Tone.PLAIN
var note := ""
var spot := ""                          # the part of the picture this belongs to
var beside := true

static func make(name: String, drawn_as: String, belongs_to := "", what := "", as_tone := Tone.PLAIN) -> WfMenuPlace:
	var place := WfMenuPlace.new()
	place.text = name
	place.icon_name = drawn_as
	place.spot = belongs_to
	place.note = what
	place.tone = as_tone
	place.clip_text = true
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		place.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	for ink in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_disabled_color", "font_hover_pressed_color"]:
		place.add_theme_color_override(ink, Color.TRANSPARENT)
	return place

func name_shown() -> String:
	return text.trim_prefix(DONE).get_slice(VALUE_AFTER, 0)

func note_shown() -> String:
	return note if note != "" or not text.contains(VALUE_AFTER) else text.substr(text.find(VALUE_AFTER) + VALUE_AFTER.length())

## Only the disc, around a point of the drawing.
func lay_disc(middle: Vector2) -> void:
	wordless = true
	lay(Rect2(middle - Vector2.ONE * DISC_TARGET_PX * 0.5, Vector2.ONE * DISC_TARGET_PX), false)

func lay(area: Rect2, words_beside := true) -> void:
	beside = words_beside
	position = area.position
	size = area.size
	queue_redraw()

func disc_middle() -> Vector2:
	return position + _disc()

func _disc() -> Vector2:
	return Vector2(DISC_PX + PAD_PX, size.y * 0.5) if beside else Vector2(size.x * 0.5, DISC_PX + PAD_PX)

## How wide it is with its name on one line.
func wide_needed() -> float:
	var note_wide := minf(WfMenuLook.size_of(note_shown(), WfMenuLook.NOTE_PX).x, NOTE_WIDE_PX) if note_shown() != "" else 0.0
	return 2.0 * DISC_PX + 2.0 * PAD_PX + GAP_PX + maxf(WfMenuLook.size_of(name_shown(), WfMenuLook.NAME_PX).x, note_wide) + 4.0 + (PILL_PAD_PX if tone == Tone.MAIN else 0.0)

func tall_for(wide: float) -> float:
	return maxf(2.0 * DISC_PX + 2.0 * PAD_PX, _words_size(wide - 2.0 * DISC_PX - PAD_PX * 2.0 - GAP_PX).y + 2.0 * PAD_PX)

func _words_size(wide: float) -> Vector2:
	var name_size := WfMenuLook.size_of(name_shown(), WfMenuLook.NAME_PX, wide)
	return name_size if note_shown() == "" else name_size + Vector2(0, WfMenuLook.size_of(note_shown(), WfMenuLook.NOTE_PX, wide).y)

func _notification(what: int) -> void:
	if what in [NOTIFICATION_MOUSE_ENTER, NOTIFICATION_MOUSE_EXIT, NOTIFICATION_FOCUS_ENTER, NOTIFICATION_FOCUS_EXIT]:
		z_index = 0
		queue_redraw()

func _draw() -> void:
	var touched := is_hovered() or has_focus()
	var at := _disc()
	if touched and beside:
		draw_style_box(WfMenuLook.box(Color(WfMenuLook.LIFTED, 0.9), WfMenuLook.CHOSEN if has_focus() else WfMenuLook.LINE, 10), Rect2(Vector2.ZERO, size))
	if tone == Tone.MAIN and beside:
		draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN.lightened(0.15) if is_hovered() else WfMenuLook.CHOSEN, WfMenuLook.INK if has_focus() else WfMenuLook.CHOSEN, 23), Rect2(Vector2.ZERO, size))
	var ring: Color = {Tone.PLAIN: WfMenuLook.EDGE, Tone.MAIN: WfMenuLook.CHOSEN, Tone.ON: WfMenuLook.CHOSEN, Tone.OFF: WfMenuLook.LINE, Tone.BAD: WfMenuLook.WARNING}[tone]
	var ink: Color = {Tone.PLAIN: WfMenuLook.INK, Tone.MAIN: WfMenuLook.ON_CHOSEN, Tone.ON: WfMenuLook.CHOSEN, Tone.OFF: WfMenuLook.SHUT, Tone.BAD: WfMenuLook.WARNING}[tone]
	draw_circle(at, DISC_PX, WfMenuLook.CHOSEN if tone == Tone.MAIN else WfMenuLook.LIFTED if touched else WfMenuLook.RAISED, true, -1.0, true)
	draw_arc(at, DISC_PX, 0.0, TAU, 40, ring if not touched else WfMenuLook.CHOSEN, 1.6, true)
	if letters == "":
		WfMenuIcons.put(self, icon_name, at, ICON_PX, ink)
	else:
		WfMenuLook.write(self, letters, at, LETTER_PX if letters.length() == 1 else LONG_LETTERS_PX, ink, 0)
	if text.begins_with(DONE):
		_draw_the_tick(at + Vector2(0.72, -0.72) * DISC_PX)
	if badge != "":
		var corner := at + Vector2(0.78, -0.78) * DISC_PX
		draw_circle(corner, BADGE_PX, WfMenuLook.CHOSEN, true, -1.0, true)
		WfMenuIcons.put(self, badge, corner, BADGE_PX * 1.5, WfMenuLook.ON_CHOSEN)
	if has_focus() and not beside:
		draw_arc(at, DISC_PX + FOCUS_RING_PX, 0.0, TAU, 40, WfMenuLook.INK, 1.6, true)
	if not wordless:
		_draw_words()
	elif touched:
		_draw_the_name_under(at)

func _draw_the_name_under(at: Vector2) -> void:
	z_index = 1
	var wide := WfMenuLook.size_of(text, WfMenuLook.NOTE_PX).x + 14.0
	var left := clampf(at.x - wide * 0.5, -global_position.x + 4.0, get_viewport_rect().size.x - global_position.x - wide - 4.0)
	var plate := Rect2(left, at.y + DISC_PX + 6.0, wide, 21.0)
	draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.CHOSEN, 6), plate)
	WfMenuLook.write(self, text, plate.get_center(), WfMenuLook.NOTE_PX, WfMenuLook.INK, 0)

func _draw_the_tick(at: Vector2) -> void:
	draw_circle(at, 7.0, WfReviewGuide.C_OK, true, -1.0, true)
	draw_polyline(PackedVector2Array([at + Vector2(-3, 0), at + Vector2(-0.8, 2.4), at + Vector2(3.2, -2.2)]), WfMenuLook.SPACE, 1.6, true)

func _draw_words() -> void:
	var font := ThemeDB.fallback_font
	var name_px := WfMenuLook.NAME_PX
	var note_px := WfMenuLook.NOTE_PX
	var name_ink := WfMenuLook.QUIET if tone == Tone.OFF else WfMenuLook.ON_CHOSEN if tone == Tone.MAIN and beside else WfMenuLook.INK
	var note_ink := WfMenuLook.CHOSEN if tone == Tone.ON else WfMenuLook.WARNING if tone == Tone.BAD else Color(WfMenuLook.ON_CHOSEN, 0.75) if tone == Tone.MAIN and beside else WfMenuLook.QUIET
	var left := 2.0 * DISC_PX + PAD_PX + GAP_PX if beside else 0.0
	var wide := size.x - left - (PAD_PX if beside else 0.0)
	var words := _words_size(wide)
	var top := (size.y - words.y) * 0.5 if beside else 2.0 * DISC_PX + PAD_PX + 3.0
	var aligned := HORIZONTAL_ALIGNMENT_LEFT if beside else HORIZONTAL_ALIGNMENT_CENTER
	draw_multiline_string(font, Vector2(left, top + font.get_ascent(name_px)), name_shown(), aligned, wide, name_px, -1, name_ink)
	if note_shown() != "":
		var under := top + WfMenuLook.size_of(name_shown(), name_px, wide).y
		draw_multiline_string(font, Vector2(left, under + font.get_ascent(note_px)), note_shown(), aligned, wide, note_px, -1, note_ink)
