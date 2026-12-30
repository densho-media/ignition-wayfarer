class_name WfMenuLook
## The colours and small shared drawing of the drawn menus (WfMenuMap, WfVoyageDesk, WfKeyboardMap, WfStopLine): amber is what is chosen or
## comes next, green is where the ship or the visitor is, grey is shut. A line always joins two things that belong together.

const SPACE := Color("05070b")
const RAISED := Color("131a24")
const LIFTED := Color("1b2532")
const LINE := Color("34445a")
const EDGE := Color("5a6e88")
const INK := Color("e6edf5")
const QUIET := Color("9ba9b9")
const SHUT := Color("6c7888")
const CHOSEN := Color("f0a030")
const ON_CHOSEN := Color("14100a")
const HERE := Color(0.6, 1.0, 0.85)
const WARNING := Color("ff7f73")
const SUN := Color(1.0, 0.93, 0.7)
const AIR := Color("9fd6e6")
const COOLANT := Color("6f9df0")
const NOTE_PX := 12
const NAME_PX := 14
const TITLE_PX := 20

static func words(label: Label, px: int, ink: Color) -> Label:
	label.add_theme_font_size_override("font_size", px)
	label.add_theme_color_override("font_color", ink)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label

static func size_of(text: String, px: int, wide := -1.0) -> Vector2:
	var font := ThemeDB.fallback_font
	return font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, wide, px) if wide > 0.0 else font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px)

static func write(on: CanvasItem, text: String, middle: Vector2, px: int, ink: Color, outline_px := 4) -> void:
	var font := ThemeDB.fallback_font
	var wide := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	if outline_px > 0:
		on.draw_string_outline(font, middle + Vector2(-wide * 0.5, px * 0.36), text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, outline_px, SPACE)
	on.draw_string(font, middle + Vector2(-wide * 0.5, px * 0.36), text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ink)

## A line from one mark to another with a soft bend, so lines that leave a row side by side stay apart.
static func join(on: CanvasItem, from: Vector2, to: Vector2, ink: Color, sideways := false, wide := 1.5) -> void:
	var bend := Vector2((to.x - from.x) * 0.55, 0) if sideways else Vector2(0, (to.y - from.y) * 0.55)
	var points := PackedVector2Array()
	for i in 17:
		points.append(from.bezier_interpolate(from + bend, to - bend, to, i / 16.0))
	on.draw_polyline(points, ink, wide, true)

static func dashes(on: CanvasItem, points: PackedVector2Array, ink: Color, wide: float, dash_px: float) -> void:
	var walked := 0.0
	for i in points.size() - 1:
		var step := points[i].distance_to(points[i + 1])
		if fposmod(walked, 2.0 * dash_px) < dash_px:
			on.draw_line(points[i], points[i + 1], ink, wide, true)
		walked += step

## What moves along a pipe or a wire: short strokes that travel while it flows and stand grey while it does not.
static func flow(on: CanvasItem, way: PackedVector2Array, ink: Color, flows: bool, seconds: float) -> void:
	on.draw_polyline(way, Color(ink, 0.28) if flows else LINE, FLOW_WIDE_PX, true)
	if not flows:
		return
	var long := 0.0
	for i in way.size() - 1:
		long += way[i].distance_to(way[i + 1])
	var at := fposmod(seconds * FLOW_PX_S, FLOW_EVERY_PX)
	while at < long:
		var from := along(way, at)
		var to := along(way, minf(at + FLOW_STROKE_PX, long))
		on.draw_line(from, to, ink, FLOW_WIDE_PX, true)
		at += FLOW_EVERY_PX

const FLOW_WIDE_PX := 2.4
const FLOW_PX_S := 26.0
const FLOW_EVERY_PX := 17.0
const FLOW_STROKE_PX := 6.0

static func along(way: PackedVector2Array, walked: float) -> Vector2:
	for i in way.size() - 1:
		var step := way[i].distance_to(way[i + 1])
		if walked <= step:
			return way[i].lerp(way[i + 1], walked / maxf(step, 0.001))
		walked -= step
	return way[-1]

## A person or a pair on a drawing: a filled disc with their letter, hollow while they are on their way.
static func person(on: CanvasItem, letter: String, at: Vector2, ink: Color, on_the_way := false) -> void:
	on.draw_circle(at, PERSON_PX + 1.5, SPACE, true, -1.0, true)
	if on_the_way:
		on.draw_arc(at, PERSON_PX, 0.0, TAU, 28, ink, 1.6, true)
	else:
		on.draw_circle(at, PERSON_PX, ink, true, -1.0, true)
	write(on, letter, at, NOTE_PX, ink if on_the_way else ON_CHOSEN, 0)

const PERSON_PX := 9.5

static func ellipse(middle: Vector2, half: Vector2, corners := 96) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in corners + 1:
		points.append(middle + Vector2(cos(TAU * i / corners), sin(TAU * i / corners)) * half)
	return points

## A plain button of a map or a bar in the look of the menus, with its icon before its words.
static func dress(button: Button, icon_name: String, is_main := false) -> void:
	button.icon = WfMenuIcons.picture(icon_name)
	button.add_theme_constant_override("icon_max_width", 20)
	button.add_theme_constant_override("h_separation", 7)
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		var bright: bool = look in ["hover", "pressed"]
		var made := box(CHOSEN.lightened(0.15) if is_main and bright else CHOSEN if is_main else LIFTED if bright else Color(RAISED, 0.94), CHOSEN if is_main or bright else LINE, 10)
		made.set_content_margin_all(10.0)
		button.add_theme_stylebox_override(look, made)
	for ink in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "icon_normal_color", "icon_hover_color", "icon_pressed_color", "icon_focus_color"]:
		button.add_theme_color_override(ink, ON_CHOSEN if is_main else INK)

static func box(fill: Color, edge: Color, corner := 8, edge_px := 1) -> StyleBoxFlat:
	var look := StyleBoxFlat.new()
	look.bg_color = fill
	look.border_color = edge
	look.set_border_width_all(edge_px)
	look.set_corner_radius_all(corner)
	return look
