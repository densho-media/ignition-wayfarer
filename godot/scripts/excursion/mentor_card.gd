class_name WfMentorCard
extends PanelContainer
## What the engineer says: a few words, a comparison in bars when there is one, and on a keyboard the two things to do next (a touch screen
## has its buttons). It stands low in the free band of a phone, so the engineer and the equipment stay in view above it.

const WIDE_PX := 470.0
const LANDSCAPE_SHARE := 0.46
const EDGE_PX := 18.0
const STATUS_ROW_PX := 44.0
const DESKTOP_FONT := 17
const COMPACT_FONTS := [16, 15, 14, 13]
const ROW_PX := 24.0
const KEYS_GAP_PX := 5
const BESIDE_THE_CARD_SHARE := 0.24
const PLACINGS_UNTIL_THE_TEXT_HAS_ITS_SIZE := 3
const BACK := Color(0.02, 0.04, 0.08, 0.90)
const EDGE := Color(0.95, 0.62, 0.16)
const INK := Color(0.96, 0.97, 0.98)
const QUIET := Color(0.70, 0.77, 0.86)
const TRACK := Color(1.0, 1.0, 1.0, 0.13)
const BAR := Color(0.36, 0.66, 1.0)
const LIMIT := Color(1.0, 0.42, 0.30)

var text := RichTextLabel.new()
var chart := Control.new()
var rows: Array = []              # [name, share 0..1, value text, limit share or -1]
var words := ""
var _shown := ""
var _placed_for: Array = []
var _placed_size := Vector2.ZERO
var _placings := 0

func _init() -> void:
	var back := StyleBoxFlat.new()
	back.bg_color = BACK
	back.border_color = EDGE
	back.border_width_left = 3
	back.set_corner_radius_all(6)
	back.set_content_margin_all(12.0)
	add_theme_stylebox_override("panel", back)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	text.bbcode_enabled = true
	text.fit_content = true
	text.scroll_active = false
	text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	text.add_theme_color_override("default_color", INK)
	chart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	chart.draw.connect(_draw_chart)
	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", 8)
	box.add_child(text)
	box.add_child(chart)
	add_child(box)
	visible = false

func show_words(speaker: String, said: String, actions: String, certainty: String, bars: Array) -> void:
	words = said
	var out := "[color=#%s][b]%s[/b][/color]\n%s" % [EDGE.to_html(false), speaker, said]
	if certainty != "":
		out += "\n[color=#%s]%s[/color]" % [QUIET.to_html(false), certainty]
	if actions != "":
		out += "\n[font_size=%d] [/font_size]\n" % KEYS_GAP_PX + WfKeyText.rich(actions)
	if out != _shown:
		_shown = out
		text.text = out
	rows = bars
	chart.visible = not rows.is_empty()
	chart.custom_minimum_size.y = ROW_PX * rows.size()
	chart.queue_redraw()
	visible = true

func place(screen: Vector2) -> void:
	if not visible or _stands_right(screen):
		return
	_set_in_place(screen)
	_placed_size = size

## The same words in the same room keep their place: fitting them anew lays the text out in every font size of the list.
func _stands_right(screen: Vector2) -> bool:
	var wanted := [screen, WfInput.compact(), WfPagePanel.free_band(screen, self) if WfInput.compact() else Rect2(), _shown, rows.size()]
	if wanted != _placed_for:
		_placed_for = wanted
		_placings = 0
	_placings += 1
	return _placings > PLACINGS_UNTIL_THE_TEXT_HAS_ITS_SIZE and size == _placed_size

func _set_in_place(screen: Vector2) -> void:
	if not WfInput.compact():
		_fit(DESKTOP_FONT, WIDE_PX)
		position = Vector2(screen.x - size.x - EDGE_PX, screen.y - size.y - STATUS_ROW_PX)
		return
	var band := _band_above_the_stick(screen)
	var wide := band.size.x if screen.y > screen.x else maxf(band.size.x * LANDSCAPE_SHARE, 300.0)
	for px in COMPACT_FONTS:
		_fit(px, wide - 27.0)
		if size.y <= band.size.y:
			break
	position = Vector2(band.position.x, band.end.y - size.y)

func _band_above_the_stick(screen: Vector2) -> Rect2:
	var band := WfPagePanel.free_band(screen, self)
	band.end.y = minf(band.end.y, WfInput.touch.stick_top() - WfPagePanel.MARGIN)
	return band

func _fit(font_px: int, inner_px: float) -> void:
	for style in ["normal_font_size", "bold_font_size"]:
		text.add_theme_font_size_override(style, font_px)
	text.custom_minimum_size.x = inner_px
	chart.custom_minimum_size.x = inner_px
	reset_size()

func _draw_chart() -> void:
	var font := get_theme_default_font()
	var px := clampi(text.get_theme_font_size("normal_font_size") - 1, 12, 15)
	var name_px := 0.0
	var value_px := 0.0
	for r in rows:
		name_px = maxf(name_px, font.get_string_size(r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px).x)
		value_px = maxf(value_px, font.get_string_size(r[2], HORIZONTAL_ALIGNMENT_LEFT, -1, px).x)
	var x0 := name_px + 10.0
	var wide := chart.size.x - x0 - value_px - 10.0
	for i in rows.size():
		var r: Array = rows[i]
		var y := ROW_PX * i
		var base := y + ROW_PX * 0.5 + px * 0.36
		chart.draw_string(font, Vector2(0.0, base), r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px, INK)
		var track := Rect2(x0, y + ROW_PX * 0.5 - 5.0, wide, 10.0)
		chart.draw_rect(track, TRACK)
		var limit: float = r[3]
		var over := limit >= 0.0 and float(r[1]) >= limit
		chart.draw_rect(Rect2(track.position, Vector2(wide * clampf(r[1], 0.0, 1.0), 10.0)), LIMIT if over else BAR)
		if limit >= 0.0:
			chart.draw_rect(Rect2(x0 + wide * limit - 1.0, y + ROW_PX * 0.5 - 8.0, 2.0, 16.0), LIMIT)
		chart.draw_string(font, Vector2(chart.size.x - value_px, base), r[2], HORIZONTAL_ALIGNMENT_LEFT, -1, px, INK)

## A view (WfLine.vehicle axes) turned aside on a phone held sideways, so what it shows stands beside the card and not behind it.
static func beside_the_card(view: Dictionary, upright: bool) -> Dictionary:
	if view.is_empty() or not WfInput.compact() or upright:
		return view
	var eye := WfLine.g(view["eye"])
	var target := WfLine.g(view["target"])
	var over := (target - eye).cross(-view.get("up", Vector3.UP)).normalized() * eye.distance_to(target) * BESIDE_THE_CARD_SHARE * 2.0
	return view.merged({"target": WfLine.vehicle(target + over)}, true)
