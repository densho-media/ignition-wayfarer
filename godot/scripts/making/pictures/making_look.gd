class_name WfMakingLook
## Drawing the pictures of the making rooms share.

const STOCK := Color("b9c4d2")
const CHIPS := Color("8b95a3")
const ARROW_HEAD := 0.34
const DASH_CORNERS := 360

static func arrow(on: CanvasItem, from: Vector2, to: Vector2, ink: Color, wide: float) -> void:
	var along := to - from
	if along.length() < 2.0:
		return
	var head := along.normalized() * minf(along.length() * ARROW_HEAD, wide * 4.0)
	var side := head.orthogonal() * 0.62
	on.draw_line(from, to - head * 0.8, ink, wide, true)
	on.draw_colored_polygon(PackedVector2Array([to, to - head + side, to - head - side]), ink)

static func plate(on: CanvasItem, area: Rect2, ink: Color, fill := 0.0) -> void:
	on.draw_style_box(WfMenuLook.box(Color(ink, fill), ink, 10, 2), area)

## Two parts of an area side by side, or one over the other when it is held upright; `share` is the first one's.
static func halves(area: Rect2, share: float, gap: float) -> Array:
	if area.size.y > area.size.x:
		var tall := (area.size.y - gap) * share
		return [Rect2(area.position, Vector2(area.size.x, tall)), Rect2(area.position + Vector2(0, tall + gap), Vector2(area.size.x, area.size.y - tall - gap))]
	var wide := (area.size.x - gap) * share
	return [Rect2(area.position, Vector2(wide, area.size.y)), Rect2(area.position + Vector2(wide + gap, 0), Vector2(area.size.x - wide - gap, area.size.y))]

static func dashed_ring(on: CanvasItem, middle: Vector2, radius: float, ink: Color) -> void:
	WfMenuLook.dashes(on, WfMenuLook.ellipse(middle, Vector2.ONE * radius, DASH_CORNERS), ink, 1.6, 7.0)

## A ring seen along its bore, as far round as `share`.
static func sleeve(on: CanvasItem, middle: Vector2, bore_px: float, outer_px: float, ink: Color, share := 1.0) -> void:
	if share > 0.0:
		on.draw_arc(middle, (bore_px + outer_px) * 0.5, -PI * 0.5, -PI * 0.5 + TAU * share, 96, ink, outer_px - bore_px, true)

static func moved(outline: Array, middle: Vector2, px_a_metre: float, by := Vector2.ZERO) -> PackedVector2Array:
	var points := PackedVector2Array()
	for p in outline:
		points.append(middle + (Vector2(p[0], p[1]) + by) * px_a_metre)
	return points
