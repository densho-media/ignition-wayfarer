class_name WfMachineOpened
extends WfMenuPicture
## Open: the parts drawn out of their case, in the order in which things pass through them. The strokes between two parts have the colour of what
## the first hands to the second.

const DRAW_OUT_S := 0.7
const PART_TALL_PX := 50.0
const PART_WIDE_PX := 128.0
const CASE_PX := 26.0

var machine: WfMachine
var _places: Array = []
var _out := 0.0                         # 0 in the case, 1 drawn out

func _init(of: WfMachine, already_out: bool) -> void:
	machine = of
	_out = 1.0 if already_out or WfMachineLook.is_calm() else 0.0

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_places = places
	_lay()

func draw_out(frame_s: float) -> void:
	if _out < 1.0:
		_out = minf(_out + frame_s / DRAW_OUT_S, 1.0)
		_lay()

func _spread() -> float:
	return ease(_out, -2.0)

func _middle(i: int) -> Vector2:
	var along := ((i + 0.5) / _places.size() - 0.5) * _spread()
	return area.get_center() + (Vector2(0, along * (area.size.y - 2.0 * CASE_PX)) if upright else Vector2(along * (area.size.x - 2.0 * CASE_PX), 0))

func _lay() -> void:
	for i in _places.size():
		var at := _middle(i)
		_places[i].wordless = _out < 1.0
		if upright:
			_places[i].lay(Rect2(at.x - WfMenuPlace.DISC_TARGET_PX * 0.5, at.y - PART_TALL_PX * 0.5, minf(area.end.x - at.x + 20.0, 190.0), PART_TALL_PX))
		else:
			var wide := minf(PART_WIDE_PX, (area.size.x - 2.0 * CASE_PX) / _places.size())
			_places[i].lay(Rect2(at.x - wide * 0.5, at.y - WfMenuPlace.DISC_TARGET_PX * 0.5, wide, WfMenuPlace.DISC_TARGET_PX + 40.0), false)

func draw(on: CanvasItem) -> void:
	_draw_the_halves(on)
	if _out < 1.0:
		return
	var now_s := WfMachineLook.seconds()
	var parts := machine.parts()
	var ahead := Vector2.DOWN if upright else Vector2.RIGHT
	var clear := ahead * (WfMenuPlace.DISC_PX + 5.0)
	var first: Vector2 = _places[0].disc_middle()
	WfMenuLook.flow(on, PackedVector2Array([first - ahead * _gap() * 0.5, first - clear]), machine.in_ink(), true, now_s)
	for i in parts.size():
		var from: Vector2 = _places[i].disc_middle()
		var to: Vector2 = _places[i + 1].disc_middle() - clear if i + 1 < parts.size() else from + ahead * _gap() * 0.5
		WfMenuLook.flow(on, PackedVector2Array([from + clear, to]), parts[i].hands_on, true, now_s)

func _gap() -> float:
	return (area.size.y if upright else area.size.x) / _places.size() - 10.0

## The case, slid apart into two ends.
func _draw_the_halves(on: CanvasItem) -> void:
	var open := _spread()
	var middle := area.get_center()
	for side in [-1.0, 1.0]:
		var half: Vector2 = Vector2(minf(area.size.x * 0.5, 120.0), CASE_PX * 0.5) if upright else Vector2(CASE_PX * 0.5, minf(area.size.y * 0.5, 90.0))
		var reach := (area.size.y if upright else area.size.x) * 0.5 - CASE_PX * 0.5
		var at: Vector2 = middle + (Vector2(0, side) if upright else Vector2(side, 0)) * lerpf(CASE_PX * 1.5, reach, open)
		on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 9, 2), Rect2(at - half, half * 2.0))
