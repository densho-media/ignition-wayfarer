class_name WfCelestialLabels
extends CanvasLayer
## Names beside the bodies a WfCelestialTour shows, its caption and its buttons.

const MOST_NAMES := 14
const NAME_SIZE := 15
const INK := Color(0.86, 0.92, 1.0, 0.92)
const QUIET := Color(0.70, 0.78, 0.88, 0.85)

var _tour: WfCelestialTour
var _paper: Control

func setup(tour: WfCelestialTour) -> WfCelestialLabels:
	_tour = tour
	_paper = Control.new()
	_paper.set_anchors_preset(Control.PRESET_FULL_RECT)
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_paper.draw.connect(_draw_names)
	add_child(_paper)
	var row := HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 18)
	row.grow_horizontal = Control.GROW_DIRECTION_BOTH
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	row.add_theme_constant_override("separation", 10)
	for entry in [["Back", func(): _tour.go_to(_tour.stop - 1)], ["Closer", func(): _tour.closer(0.6)], ["Farther", func(): _tour.closer(1.0 / 0.6)],
			["Next", func(): _tour.go_to(_tour.stop + 1)]]:
		var button := Button.new()
		button.text = entry[0]
		button.custom_minimum_size = Vector2(84, 48)
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(entry[1])
		row.add_child(button)
	add_child(row)
	return self

func queue_redraw() -> void:
	_paper.queue_redraw()

func _draw_names() -> void:
	var caption := _tour.caption()
	_write(Vector2(24, 40), caption["title"], 24, INK)
	var line_y := 64.0
	for line in caption["lines"]:
		_write(Vector2(24, line_y), line, NAME_SIZE, QUIET)
		line_y += ThemeDB.fallback_font.get_multiline_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, _caption_width(), NAME_SIZE).y
	var taken := []
	var by_size: Array = _tour.view.shown.values()
	by_size.sort_custom(func(a, b): return a["prominence"] > b["prominence"])
	for body in by_size:
		if body["radius_px"] < 0.45 * _paper.size.y:
			_name(body["id"], body["direction"], maxf(float(body["radius_px"]) * 0.75, 5.0), INK, taken)
	if _tour.view.populations.shown.is_empty():
		return
	for id in _tour.view.landmarks:
		var at := _name(id, _tour.view.landmarks[id], 6.0, QUIET, taken)
		if at.is_finite():
			_paper.draw_arc(at, 4.0, 0.0, TAU, 20, QUIET, 1.0, true)

## Writes a name beside a direction in the sky unless it is out of the picture or would cover another; returns where the body is.
func _name(id: String, direction: Vector3, beside_px: float, ink: Color, taken: Array) -> Vector2:
	if direction.z > -0.05 or taken.size() >= MOST_NAMES:
		return Vector2.INF
	var font := ThemeDB.fallback_font
	var text: String = _tour.view.states.catalogue.bodies[id]["name"]
	var body_at := _tour.camera.unproject_position(direction * 100.0)
	var at := body_at + Vector2(beside_px + 4.0, -beside_px)
	var box := Rect2(at - Vector2(2, NAME_SIZE), font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE) + Vector2(4, 4))
	var under_caption := box.position.y < 130 and box.position.x < 420
	if under_caption or not Rect2(Vector2.ZERO, _paper.size).encloses(box) or taken.any(func(other): return other.intersects(box)):
		return Vector2.INF
	taken.append(box)
	_write(at, text, NAME_SIZE, ink)
	return body_at

func _caption_width() -> float:
	return _paper.size.x - 48.0

func _write(at: Vector2, text: String, size: int, ink: Color) -> void:
	_paper.draw_multiline_string_outline(ThemeDB.fallback_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, _caption_width(), size, -1, 5, Color(0, 0, 0, 0.7))
	_paper.draw_multiline_string(ThemeDB.fallback_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, _caption_width(), size, -1, ink)
