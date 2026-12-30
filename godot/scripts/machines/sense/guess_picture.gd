class_name WfSenseGuessPicture
extends WfMenuPicture
## A ball over its plumb line and the three places on the deck where it might land. It does not tell which.

const SIDE_SHARE := 0.27
const PLACE_PX := Vector2(96.0, 78.0)

var _deck_y := 0.0
var _reach_px := 0.0

func arrange(places: Array, within: Rect2) -> void:
	area = within
	_deck_y = within.end.y - PLACE_PX.y - 14.0
	_reach_px = minf(within.size.x * SIDE_SHARE, 190.0)
	for place in places:
		place.lay(Rect2(area.get_center().x + float(place.spot) * _reach_px - PLACE_PX.x * 0.5, _deck_y + 12.0, PLACE_PX.x, PLACE_PX.y), false)

func draw(on: CanvasItem) -> void:
	var middle := area.get_center().x
	var ball := Vector2(middle, area.position.y + 26.0)
	on.draw_line(Vector2(middle - _reach_px * 1.7, _deck_y), Vector2(middle + _reach_px * 1.7, _deck_y), WfMenuLook.EDGE, 3.0, true)
	on.draw_line(ball, Vector2(middle, _deck_y), Color(WfMenuLook.CHOSEN, 0.8), 1.6, true)
	for side in [-1.0, 1.0]:
		WfMenuLook.dashes(on, _bow(ball, Vector2(middle + side * _reach_px, _deck_y)), WfMenuLook.LINE, 1.6, 8.0)
	on.draw_circle(ball, 13.0, Color(0.90, 0.32, 0.12), true, -1.0, true)

static func _bow(from: Vector2, to: Vector2) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in 49:
		var share := i / 48.0
		points.append(Vector2(lerpf(from.x, to.x, share * share), lerpf(from.y, to.y, share)))
	return points
