class_name WfSkyNames
extends CanvasLayer
## Names beside the bodies of a WfCelestialView, whatever camera looks at it, and what its dots stand for. Marks (where the
## ship goes, the Yard behind it) come first and get a ring while they are too small to see.

const MOST_NAMES := 9
const NAME_SIZE := 14
const EDGE_PX := 4.0
const SOLID_SHARE_OF_HULL := 0.75     # the ship fills its box this far from its spine
const INK := Color(0.86, 0.92, 1.0, 0.92)
const QUIET := Color(0.70, 0.78, 0.88, 0.8)
const TARGET := Color(0.95, 0.8, 0.3, 0.95)
const LARGEST_NAMED_SHARE := 0.45
const RINGED_BELOW_PX := 12.0

var marks := []                         # [{"id", "text", "dir", "radius_px"}, ...]
var keep_clear := Callable()            # returns the screen rects a name may not cover
var hull := AABB()                     # the ship: a body behind it gets no name
var hidden_toward := Callable()        # for an eye among the ship's parts: whether something stands before a direction
var _sky: WfCelestialView
var _paper: Control

func setup(sky: WfCelestialView) -> WfSkyNames:
	_sky = sky
	layer = -1
	_paper = Control.new()
	_paper.set_anchors_preset(Control.PRESET_FULL_RECT)
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_paper.draw.connect(_draw_names)
	add_child(_paper)
	return self

func _process(_dt: float) -> void:
	_paper.queue_redraw()

func dots_text() -> String:
	var dots := []
	for id in _sky.populations.shown:
		dots.append(WfCelestialTour.DOT_NAMES[id])
	return "Dots: estimated samples (%s), not known objects" % ", ".join(dots) if not dots.is_empty() else ""

func _draw_names() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var taken: Array = keep_clear.call() if keep_clear.is_valid() else []
	var kept_clear := taken.size()
	for mark in marks:
		_draw_mark(camera, mark, taken)
	var marked := marks.map(func(mark): return mark["id"])
	var bodies: Array = _sky.shown.values()
	var solid := hull
	solid.position *= Vector3(1.0, SOLID_SHARE_OF_HULL, SOLID_SHARE_OF_HULL)
	solid.size *= Vector3(1.0, SOLID_SHARE_OF_HULL, SOLID_SHARE_OF_HULL)
	bodies.sort_custom(func(a, b): return a["prominence"] > b["prominence"])
	for body in bodies:
		if taken.size() - kept_clear >= MOST_NAMES:
			break
		if not body["id"] in marked and not _behind(solid, camera, body["direction"]) and body["radius_px"] < LARGEST_NAMED_SHARE * _paper.size.y \
				and not (hidden_toward.is_valid() and hidden_toward.call(body["direction"])):
			_name(camera, str(_sky.states.catalogue.bodies[body["id"]]["name"]), body["direction"], maxf(float(body["radius_px"]) * 0.75, 5.0), INK, taken)

static func _behind(solid: AABB, camera: Camera3D, direction: Vector3) -> bool:
	return solid.has_volume() and solid.intersects_ray(camera.global_position, direction) != null

func _draw_mark(camera: Camera3D, mark: Dictionary, taken: Array) -> void:
	var body: Dictionary = _sky.shown.get(mark["id"], {})
	var radius_px := float(body.get("radius_px", mark.get("radius_px", 0.0)))
	var at := _name(camera, mark["text"], body.get("direction", mark["dir"]), maxf(minf(radius_px * 0.75, 0.3 * _paper.size.y), 9.0), TARGET, taken)
	if at.is_finite() and radius_px < RINGED_BELOW_PX:
		_paper.draw_arc(at, 11.0, 0.0, TAU, 28, TARGET, 1.5, true)

## Writes a name beside a direction unless it is out of the picture or would cover something; returns where the direction is on the screen.
func _name(camera: Camera3D, text: String, direction: Vector3, beside_px: float, ink: Color, taken: Array) -> Vector2:
	var place := camera.global_position + direction * 100.0
	if camera.is_position_behind(place):
		return Vector2.INF
	var font := ThemeDB.fallback_font
	var body_at := camera.unproject_position(place)
	var size := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE) + Vector2(4, 4)
	var picture := Rect2(Vector2.ONE * EDGE_PX, _paper.size - Vector2.ONE * 2.0 * EDGE_PX)
	for at: Vector2 in [body_at + Vector2(beside_px + 4.0, -beside_px), body_at + Vector2(-beside_px - 4.0 - size.x, -beside_px)]:
		var box := Rect2(at - Vector2(2, NAME_SIZE), size)
		if picture.encloses(box) and not taken.any(func(other): return other.intersects(box)):
			taken.append(box)
			_paper.draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE, 5, Color(0, 0, 0, 0.7))
			_paper.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE, ink)
			return body_at
	return Vector2.INF
