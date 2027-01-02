class_name WfGlancePlace
extends WfMenuPlace
## One part of the ship on the picture of the whole ship (WfGlancePicture): a disc whose colour, size, edge and movement tell how the part is,
## so that it reads without colours too. The part as it is drawn on the ship can be pressed as well.

const How := WfGlanceState.How
const RADIUS_PX := {How.RUNS: 17.0, How.RESTS: 15.0, How.SHORT: 21.0, How.BROKEN: 25.0, How.UNKNOWN: 17.0}
const AROUND_PX := 4.0
const LEAST_TARGET_PX := 46.0
const EDGE_DASHES := 9
const SPOKES_FROM_DEG := [150.0, 30.0, -90.0]
const INKS := {How.RUNS: WfMachineLook.GOOD, How.RESTS: WfMenuLook.SHUT, How.SHORT: WfMenuLook.CHOSEN, How.BROKEN: WfMenuLook.WARNING, How.UNKNOWN: WfMenuLook.QUIET}

var told: Dictionary
var is_chosen := false
var steps_back := false                 # something else is broken, and this is not
var blades := -1                        # how many the radiators have; drawn in place of an icon
var blades_still: Array = []
var on_the_ship: Array = []             # Rect2 on the map where the part itself is drawn

static func of(id: String, told_of_it: Dictionary) -> WfGlancePlace:
	var place := WfGlancePlace.new()
	place.dress(WfGlanceState.NAMES[id], told_of_it["icon"], id)
	place.told = told_of_it
	place.tone = {How.BROKEN: Tone.BAD, How.SHORT: Tone.ON, How.RESTS: Tone.OFF}.get(told_of_it["how"], Tone.PLAIN)
	return place

func dress(name_: String, drawn_as: String, belongs_to: String) -> void:
	text = name_
	accessibility_name = name_
	icon_name = drawn_as
	spot = belongs_to
	wordless = true
	clip_text = true
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		add_theme_stylebox_override(look, StyleBoxEmpty.new())
	for ink_of_words in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_disabled_color", "font_hover_pressed_color"]:
		add_theme_color_override(ink_of_words, Color.TRANSPARENT)

func how() -> WfGlanceState.How:
	return told["how"]

func ink() -> Color:
	return INKS[how()]

func radius() -> float:
	return RADIUS_PX[how()]

func target_px() -> float:
	return maxf(LEAST_TARGET_PX, 2.0 * (radius() + AROUND_PX))

func stand_at(middle: Vector2) -> void:
	lay(Rect2(middle - Vector2.ONE * target_px() * 0.5, Vector2.ONE * target_px()), false)

func disc_middle() -> Vector2:
	return position + size * 0.5

func _has_point(at: Vector2) -> bool:
	return Rect2(Vector2.ZERO, size).has_point(at) or on_the_ship.any(func(area): return area.has_point(at + position))

static func beat(seconds: float) -> float:
	return 1.0 if WfMachineLook.is_calm() else 0.5 + 0.5 * sin(seconds * TAU * 0.7)

func _process(_dt: float) -> void:
	if is_visible_in_tree():
		queue_redraw()

func _draw() -> void:
	var at := size * 0.5
	var seconds := WfMachineLook.seconds()
	var r := radius()
	var touched := is_hovered() or has_focus()
	var drawn := Color(ink(), 0.55) if steps_back and not touched and not is_chosen else ink()
	if how() == How.BROKEN:
		for ring in 2:
			var spread := fposmod(seconds * 0.7 + ring * 0.5, 1.0) if not WfMachineLook.is_calm() else 0.25 + ring * 0.35
			draw_arc(at, r + spread * r * 0.9, 0.0, TAU, 48, Color(drawn, 0.8 * (1.0 - spread)), 2.5, true)
	draw_circle(at, r + 2.0, WfMenuLook.SPACE, true, -1.0, true)
	draw_circle(at, r, drawn if how() == How.BROKEN else WfMenuLook.LIFTED if touched else WfMenuLook.RAISED, true, -1.0, true)
	match how():
		How.UNKNOWN:
			for i in EDGE_DASHES:
				draw_arc(at, r, TAU * i / EDGE_DASHES, TAU * (i + 0.55) / EDGE_DASHES, 6, drawn, 1.8, true)
			WfMenuLook.write(self, "?", at, 20, drawn, 0)
		How.SHORT:
			draw_arc(at, r, 0.0, TAU, 48, Color(drawn, 0.3), 4.0, true)
			var left: float = told["left"] if told["left"] >= 0.0 else 0.25 + 0.12 * beat(seconds)
			draw_arc(at, r, -PI * 0.5, -PI * 0.5 + TAU * left, 40, drawn, 4.0, true)
			_draw_the_sign(at, r, drawn)
		How.RUNS:
			draw_arc(at, r, 0.0, TAU, 40, Color(drawn, 0.45), 1.6, true)
			draw_arc(at, r, seconds * 1.2, seconds * 1.2 + 1.3, 12, drawn, 2.4, true)
			_draw_the_sign(at, r, drawn)
		How.RESTS:
			draw_arc(at, r, 0.0, TAU, 40, drawn, 1.4, true)
			_draw_the_sign(at, r, drawn)
		How.BROKEN:
			_draw_the_sign(at, r, WfMenuLook.SPACE)
			_draw_a_cross(at + Vector2(0.78, -0.78) * r)
	if is_chosen or has_focus():
		draw_arc(at, r + 5.0, 0.0, TAU, 48, WfMenuLook.INK, 2.0, true)
	if touched and not is_chosen:
		_draw_the_name_under(at)

func _draw_the_sign(at: Vector2, r: float, drawn: Color) -> void:
	if blades <= 0:
		WfMenuIcons.put(self, icon_name, at, r * 1.25, drawn)
		return
	for i in blades:
		var out := Vector2.from_angle(-deg_to_rad(SPOKES_FROM_DEG[i % SPOKES_FROM_DEG.size()]))
		var is_still := i + 1 in blades_still
		if is_still:
			for dash in 3:
				draw_line(at + out * r * (0.24 + dash * 0.2), at + out * r * (0.34 + dash * 0.2), drawn, 2.0, true)
		else:
			draw_line(at + out * r * 0.22, at + out * r * 0.78, drawn, 5.0, true)
	draw_circle(at, r * 0.14, drawn, true, -1.0, true)

func _draw_a_cross(at: Vector2) -> void:
	draw_circle(at, 9.0, WfMenuLook.INK, true, -1.0, true)
	for side in [-1.0, 1.0]:
		draw_line(at + Vector2(-3.4, -3.4 * side), at + Vector2(3.4, 3.4 * side), WfMenuLook.SPACE, 2.6, true)
