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
var desktop_top_clear_px := EDGE_PX

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)

func _process(_dt: float) -> void:
	queue_redraw()

func _draw() -> void:
	if host == null or host.tour == null or not host.tour.guide_on or camera == null:
		return
	var w: Dictionary = host.tour.waypoint()
	if w.is_empty():
		return
	var target: Vector3 = host.tour.waypoint_world(w)
	var dist := camera.global_position.distance_to(target)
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
	var text := "%s · %d m%s" % [w["label"], int(round(float(w.get("distance_m", dist)))), w.get("note", "")]
	var font := ThemeDB.fallback_font
	var fs := 15 if WfInput.compact() else 17
	if not behind and inner.has_point(sp):
		var d := 11.0
		var pts := PackedVector2Array([sp + Vector2(0, -d), sp + Vector2(d, 0), sp + Vector2(0, d), sp + Vector2(-d, 0)])
		draw_polyline(pts + PackedVector2Array([pts[0]]), COLOR, 3.0, true)
		_text(font, sp + Vector2(0, d + 18), text, fs)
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
	var side := Vector2(-dir.y, dir.x)
	draw_colored_polygon(PackedVector2Array([at + dir * 14.0, at - dir * 8.0 + side * 11.0, at - dir * 8.0 - side * 11.0]), COLOR)
	_text(font, at - dir * 30.0, text, fs)

func _marker_area(vp: Vector2) -> Rect2:
	if WfInput.compact():
		var free: Rect2 = WfInput.touch.marker_area()
		return Rect2(free.position + Vector2(EDGE_PX * 0.5, 20.0), free.size - Vector2(EDGE_PX, 56.0))
	return Rect2(Vector2(EDGE_PX, desktop_top_clear_px), Vector2(vp.x - 2.0 * EDGE_PX, vp.y - EDGE_PX - desktop_top_clear_px))

func _text(font: Font, centre: Vector2, text: String, fs: int, color := COLOR) -> void:
	var size := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	var at := centre - Vector2(size.x * 0.5, -size.y * 0.25)
	at.x = clampf(at.x, 6.0, get_viewport_rect().size.x - size.x - 6.0)
	draw_rect(Rect2(at - Vector2(5, size.y * 0.85), size + Vector2(10, 6)), Color(0, 0, 0, 0.55))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, color)
