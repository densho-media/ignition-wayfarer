class_name WfRefugeLook
## What the pictures of the refuge share: fast particles, a bar with the mark that matters on it, and the twelve people.

const PARTICLE := Color("ffb0e0")
const GAUGE_TALL_PX := 52.0
const BAR_TALL_PX := 10.0
const LEAST_BAR_PX := 4.0
const PEOPLE := 12
const HEAD_WIDE := 3.5                  # of its radius: one person beside the next
const HEAD_TALL := 4.6
const HEAD_AT_MOST_PX := 26.0

static func in_msv(msv: Array) -> String:
	return "%d to %d mSv" % [roundi(msv[0]), roundi(msv[1])] if msv[1] >= 0.5 else "0 mSv"

static func ink_of_dose(most_msv: float, allowed_msv: float) -> Color:
	return WfMachineLook.GOOD if most_msv <= allowed_msv else WfMenuLook.CHOSEN if most_msv <= 2.0 * allowed_msv else WfMenuLook.WARNING

static func particle(on: CanvasItem, at: Vector2, ahead: Vector2, px := 2.6) -> void:
	on.draw_line(at - ahead * px * 4.0, at, Color(PARTICLE, 0.4), px * 0.8, true)
	on.draw_circle(at, px, PARTICLE, true, -1.0, true)

## A name and a number over a bar from `least` (drawn solid) to `most` (drawn pale), with one mark and what it stands for under it.
static func gauge(on: CanvasItem, within: Rect2, named: String, says: String, span: Array, ends_at: float, mark: float, mark_named: String, ink: Color) -> void:
	var font := ThemeDB.fallback_font
	on.draw_string(font, within.position + Vector2(0, 13), named, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NAME_PX, WfMenuLook.INK)
	on.draw_string(font, within.position + Vector2(0, 13), says, HORIZONTAL_ALIGNMENT_RIGHT, within.size.x, WfMenuLook.NAME_PX, ink)
	var bar := Rect2(within.position + Vector2(0, 20), Vector2(within.size.x, BAR_TALL_PX))
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.LINE, 5, 1), bar)
	var reaches := func(value: float) -> float: return bar.size.x * clampf(value / ends_at, 0.0, 1.0)
	if span[1] > 0.0:
		on.draw_style_box(WfMenuLook.box(Color(ink, 0.45), Color.TRANSPARENT, 5, 0), Rect2(bar.position, Vector2(maxf(reaches.call(span[1]), LEAST_BAR_PX), BAR_TALL_PX)))
		on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 5, 0), Rect2(bar.position, Vector2(maxf(reaches.call(span[0]), LEAST_BAR_PX), BAR_TALL_PX)))
	var at := bar.position.x + float(reaches.call(mark))
	on.draw_line(Vector2(at, bar.position.y - 3.0), Vector2(at, bar.end.y + 3.0), WfMenuLook.INK, 2.0, true)
	var half := WfMenuLook.size_of(mark_named, WfMenuLook.NOTE_PX).x * 0.5
	WfMenuLook.write(on, mark_named, Vector2(clampf(at, bar.position.x + half, bar.end.x - half), bar.end.y + 10.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

## Gauges beside each other, or under each other where it is narrow.
static func places_for(within: Rect2, count: int, upright: bool) -> Array:
	var gap := 26.0
	var wide := within.size.x if upright else (within.size.x - gap * (count - 1)) / count
	return range(count).map(func(i): return Rect2(within.position + (Vector2(0, GAUGE_TALL_PX * i) if upright else Vector2((wide + gap) * i, 0)), Vector2(wide, GAUGE_TALL_PX)))

static func tall_of(count: int, upright: bool) -> float:
	return GAUGE_TALL_PX * (count if upright else 1)

static func the_twelve(on: CanvasItem, within: Rect2, feels: float) -> void:
	var across := 1
	var head := 0.0
	for columns in [3, 4, 6, 12]:
		var px := minf(within.size.x / columns / HEAD_WIDE, within.size.y / (PEOPLE / columns) / HEAD_TALL)
		if px > head:
			head = px
			across = columns
	head = minf(head, HEAD_AT_MOST_PX)
	var pitch := Vector2(HEAD_WIDE, HEAD_TALL) * head
	var first := within.get_center() - pitch * Vector2(across - 1, PEOPLE / across - 1) * 0.5 - Vector2(0, head * 0.9)
	for i in PEOPLE:
		WfMachineLook.person(on, first + pitch * Vector2(i % across, i / across), head, feels)
