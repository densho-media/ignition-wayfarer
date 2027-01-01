class_name WfTourPointer
extends Control
## The Habitat Tour's pointer: a diamond on the next waypoint when it is in view, an arrow on the screen's edge towards it when it is not,
## with what it is and how far (straight line, metres). Display only; hidden with the guide. On a compact screen it
## stays between the text, the sticks and the buttons (WfTouch.marker_area).

const EDGE_PX := 46.0
const SMALLEST_AREA_PX := 24.0
const COLOR := Color(1.0, 0.78, 0.25)

var host                                  # the scene with a `tour` (WfExcursion, WfEvaOps)
var camera: Camera3D
var text_box := Rect2()                   # where the last words stand
var desktop_top_clear_px := EDGE_PX

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)

## Who leads the visitor here: the place picked on the map, the tour or flight, else the crew shift.
func _guide():
	if host == null:
		return null
	var picked = host.get("map_goal")
	if picked != null and picked.leads():
		return picked
	return host.tour if host.tour != null else host.get("worker")

func _process(_dt: float) -> void:
	queue_redraw()

func _draw() -> void:
	var guide = _guide()
	if guide == null or not guide.guide_on or camera == null:
		return
	var mentor = host.get("mentor")
	var w: Dictionary = mentor.pointer() if mentor != null and mentor.has_the_word() else guide.waypoint()
	if w.is_empty():
		return
	var target: Vector3 = guide.waypoint_world(w)
	var body = host.get("actor")
	var dist: float = body.global_position.distance_to(w["p"]) if body != null else camera.global_position.distance_to(target)
	var vp := get_viewport_rect().size
	if vp.x < 4.0 * EDGE_PX or vp.y < 4.0 * EDGE_PX:
		return
	var local := camera.global_transform.affine_inverse() * target
	if local.length() < 0.5:
		return
	if absf(local.z) < 0.05:
		local.z = 0.05
	var behind := local.z > 0.0
	var sp := camera.unproject_position(camera.global_transform * local)
	var inner := _marker_area(vp)
	if inner.size.x < SMALLEST_AREA_PX or inner.size.y < SMALLEST_AREA_PX:
		return
	var text := "%s · %d m%s%s" % [w["label"], int(round(float(w.get("distance_m", dist)))), w.get("note", ""), " · behind you" if behind else ""]
	var font := ThemeDB.fallback_font
	var fs := 15 if WfInput.compact() else 17
	var obstacles := _obstacles()
	var half_text := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x * 0.5
	if not behind and inner.has_point(sp) and not _covered(sp, half_text, obstacles):
		var d := 11.0
		var pts := PackedVector2Array([sp + Vector2(0, -d), sp + Vector2(d, 0), sp + Vector2(0, d), sp + Vector2(-d, 0)])
		draw_polyline(pts + PackedVector2Array([pts[0]]), COLOR, 3.0, true)
		_text(font, sp - Vector2(0, d + 14), text, fs, COLOR, obstacles)
		return
	var ctr := inner.get_center()
	var dir := sp - ctr
	if behind:
		dir = -dir
	if dir.length() < 1e-3:
		dir = Vector2(0, -1)
	dir = dir.normalized()
	var half := inner.size * 0.5
	var t := minf(half.x / maxf(absf(dir.x), 1e-6), half.y / maxf(absf(dir.y), 1e-6))
	var at := ctr + dir * t
	at = _beside_the_panels(at, half_text, obstacles, inner)
	var side := Vector2(-dir.y, dir.x)
	draw_colored_polygon(PackedVector2Array([at + dir * 14.0, at - dir * 8.0 + side * 11.0, at - dir * 8.0 - side * 11.0]), COLOR)
	var at_the_side := at.x < inner.position.x + 1.0 or at.x > inner.end.x - 1.0
	_text(font, at + Vector2(0, -26.0) if at_the_side else at - dir * 30.0, text, fs, COLOR, obstacles)

const MARK_ABOVE_PX := 34.0
const MARK_BELOW_PX := 44.0
const PANEL_GAP_PX := 6.0

## The room an arrow or a diamond takes with its words.
func _mark_box(at: Vector2, half_text: float) -> Rect2:
	var x := clampf(at.x, half_text + PANEL_GAP_PX, maxf(get_viewport_rect().size.x - half_text - PANEL_GAP_PX, half_text + PANEL_GAP_PX))
	return Rect2(x - half_text, at.y - MARK_ABOVE_PX, 2.0 * half_text, MARK_ABOVE_PX + MARK_BELOW_PX)

func _covered(at: Vector2, half_text: float, obstacles: Array) -> bool:
	var box := _mark_box(at, half_text)
	return obstacles.any(func(r): return box.intersects(r))

## Slides an edge mark along the screen's edge to the nearest place no panel covers.
func _beside_the_panels(at: Vector2, half_text: float, obstacles: Array, inner: Rect2) -> Vector2:
	if not _covered(at, half_text, obstacles):
		return at
	var best := at
	var best_d := INF
	var edge := 2.0 * (inner.size.x + inner.size.y)
	for i in int(edge / 16.0):
		var q := _on_edge(inner, i * 16.0)
		if q.distance_to(at) < best_d and not _covered(q, half_text, obstacles):
			best = q
			best_d = q.distance_to(at)
	return best

func _on_edge(r: Rect2, along: float) -> Vector2:
	if along < r.size.x:
		return r.position + Vector2(along, 0)
	along -= r.size.x
	if along < r.size.y:
		return Vector2(r.end.x, r.position.y + along)
	along -= r.size.y
	if along < r.size.x:
		return r.end - Vector2(along, 0)
	return Vector2(r.position.x, r.end.y - (along - r.size.x))

func _marker_area(vp: Vector2) -> Rect2:
	if WfInput.compact():
		var free: Rect2 = WfInput.touch.marker_area()
		return Rect2(free.position + Vector2(EDGE_PX * 0.5, 20.0), free.size - Vector2(EDGE_PX, 56.0))
	return Rect2(Vector2(EDGE_PX, desktop_top_clear_px), Vector2(vp.x - 2.0 * EDGE_PX, vp.y - EDGE_PX - desktop_top_clear_px))

func _obstacles() -> Array:
	if host.has_method("pointer_obstacles"):
		return host.pointer_obstacles()
	return WfInput.touch.occupied() if WfInput.compact() else []

const TEXT_MARGIN_PX := Vector2(5.0, 3.0)

## The nearest place beside or under the panels for words that would lie over one.
func _clear_of(box: Rect2, obstacles: Array) -> Vector2:
	var screen := Rect2(Vector2.ZERO, get_viewport_rect().size)
	var best := box.position
	var nearest := INF
	var hit := obstacles.filter(func(r): return box.intersects(r))
	for r: Rect2 in hit:
		for place: Vector2 in [Vector2(r.end.x + PANEL_GAP_PX, box.position.y), Vector2(box.position.x, r.end.y + PANEL_GAP_PX),
				Vector2(r.position.x - box.size.x - PANEL_GAP_PX, box.position.y)]:
			var moved := Rect2(place, box.size)
			var away := place.distance_to(box.position)
			if away < nearest and screen.encloses(moved) and not obstacles.any(func(o): return moved.intersects(o)):
				nearest = away
				best = place
	return best

func _text(font: Font, centre: Vector2, text: String, fs: int, color := COLOR, obstacles := []) -> void:
	var size := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	var at := centre - Vector2(size.x * 0.5, -size.y * 0.25)
	at.x = clampf(at.x, 6.0, get_viewport_rect().size.x - size.x - 6.0)
	var to_box := Vector2(TEXT_MARGIN_PX.x, size.y * 0.85)
	text_box = Rect2(at - to_box, size + 2.0 * TEXT_MARGIN_PX)
	text_box.position = _clear_of(text_box, obstacles)
	at = text_box.position + to_box
	draw_rect(text_box, Color(0, 0, 0, 0.55))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, color)
