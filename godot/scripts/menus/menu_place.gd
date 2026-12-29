class_name WfMenuPlace
extends Button
## One thing to choose on a drawn menu: its icon in a disc and its name beside or under it. The disc is where the lines of the drawing end
## (disc_middle). `text` stays the button's plain name for keys, screen readers and checks; the drawing shows it as name and value.

enum Tone {PLAIN, MAIN, ON, OFF}

const DISC_PX := 19.0
const ICON_PX := 23.0
const GAP_PX := 9.0
const PAD_PX := 4.0
const NOTE_WIDE_PX := 196.0
const PILL_PAD_PX := 12.0
const VALUE_AFTER := ": "
const DONE := "✓ "

var icon_name := "dot"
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
		queue_redraw()

func _draw() -> void:
	var touched := is_hovered() or has_focus()
	var at := _disc()
	if touched and beside:
		draw_style_box(WfMenuLook.box(Color(WfMenuLook.LIFTED, 0.9), WfMenuLook.CHOSEN if has_focus() else WfMenuLook.LINE, 10), Rect2(Vector2.ZERO, size))
	if tone == Tone.MAIN and beside:
		draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN.lightened(0.15) if is_hovered() else WfMenuLook.CHOSEN, WfMenuLook.INK if has_focus() else WfMenuLook.CHOSEN, 23), Rect2(Vector2.ZERO, size))
	var ring: Color = {Tone.PLAIN: WfMenuLook.EDGE, Tone.MAIN: WfMenuLook.CHOSEN, Tone.ON: WfMenuLook.CHOSEN, Tone.OFF: WfMenuLook.LINE}[tone]
	var ink: Color = {Tone.PLAIN: WfMenuLook.INK, Tone.MAIN: WfMenuLook.ON_CHOSEN, Tone.ON: WfMenuLook.CHOSEN, Tone.OFF: WfMenuLook.SHUT}[tone]
	draw_circle(at, DISC_PX, WfMenuLook.CHOSEN if tone == Tone.MAIN else WfMenuLook.LIFTED if touched else WfMenuLook.RAISED, true, -1.0, true)
	draw_arc(at, DISC_PX, 0.0, TAU, 40, ring if not touched else WfMenuLook.CHOSEN, 1.6, true)
	WfMenuIcons.put(self, icon_name, at, ICON_PX, ink)
	if text.begins_with(DONE):
		_draw_the_tick(at + Vector2(0.72, -0.72) * DISC_PX)
	_draw_words()

func _draw_the_tick(at: Vector2) -> void:
	draw_circle(at, 7.0, WfReviewGuide.C_OK, true, -1.0, true)
	draw_polyline(PackedVector2Array([at + Vector2(-3, 0), at + Vector2(-0.8, 2.4), at + Vector2(3.2, -2.2)]), WfMenuLook.SPACE, 1.6, true)

func _draw_words() -> void:
	var font := ThemeDB.fallback_font
	var name_px := WfMenuLook.NAME_PX
	var note_px := WfMenuLook.NOTE_PX
	var name_ink := WfMenuLook.QUIET if tone == Tone.OFF else WfMenuLook.ON_CHOSEN if tone == Tone.MAIN and beside else WfMenuLook.INK
	var note_ink := WfMenuLook.CHOSEN if tone == Tone.ON else WfMenuLook.QUIET
	var left := 2.0 * DISC_PX + PAD_PX + GAP_PX if beside else 0.0
	var wide := size.x - left - (PAD_PX if beside else 0.0)
	var words := _words_size(wide)
	var top := (size.y - words.y) * 0.5 if beside else 2.0 * DISC_PX + PAD_PX + 3.0
	var aligned := HORIZONTAL_ALIGNMENT_LEFT if beside else HORIZONTAL_ALIGNMENT_CENTER
	draw_multiline_string(font, Vector2(left, top + font.get_ascent(name_px)), name_shown(), aligned, wide, name_px, -1, name_ink)
	if note_shown() != "":
		var under := top + WfMenuLook.size_of(name_shown(), name_px, wide).y
		draw_multiline_string(font, Vector2(left, under + font.get_ascent(note_px)), note_shown(), aligned, wide, note_px, -1, note_ink)
