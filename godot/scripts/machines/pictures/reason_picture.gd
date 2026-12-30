class_name WfReasonPicture
extends WfMenuPicture
## Why a part is there: the same scene twice, with the part and without it.

const GAP_PX := 14.0
const MARK_PX := 12.0

var part: WfMachinePart
var _with := Rect2()
var _without := Rect2()

func _init(of: WfMachinePart) -> void:
	part = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	super.arrange(places, within)
	area.size.y = minf(within.size.y, within.size.x * 1.5 if upright else within.size.x * 0.34)
	area.position.y += (within.size.y - area.size.y) * 0.5
	var half := Vector2(area.size.x, (area.size.y - GAP_PX) * 0.5) if upright else Vector2((area.size.x - GAP_PX) * 0.5, area.size.y)
	_with = Rect2(area.position, half)
	_without = Rect2(area.end - half, half)

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	for with_it in [true, false]:
		var half := _with if with_it else _without
		var ink := WfMachineLook.GOOD if with_it else WfMenuLook.WARNING
		on.draw_style_box(WfMenuLook.box(Color(ink, 0.05), Color(ink, 0.7), 14, 2), half)
		part.reason.call(on, half.grow_individual(-12.0, -14.0, -12.0, -14.0), with_it, now_s)
		_draw_the_mark(on, half.position + Vector2.ONE * (MARK_PX + 7.0), with_it, ink)

func _draw_the_mark(on: CanvasItem, at: Vector2, with_it: bool, ink: Color) -> void:
	on.draw_circle(at, MARK_PX, ink, true, -1.0, true)
	if with_it:
		on.draw_polyline(PackedVector2Array([at + Vector2(-5, 0), at + Vector2(-1.4, 4.2), at + Vector2(5.4, -3.8)]), WfMenuLook.SPACE, 2.6, true)
	else:
		on.draw_line(at + Vector2(-4.4, -4.4), at + Vector2(4.4, 4.4), WfMenuLook.SPACE, 2.6, true)
		on.draw_line(at + Vector2(4.4, -4.4), at + Vector2(-4.4, 4.4), WfMenuLook.SPACE, 2.6, true)
