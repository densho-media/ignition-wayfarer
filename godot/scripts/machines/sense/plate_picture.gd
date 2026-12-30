class_name WfSensePlatePicture
extends WfMenuPicture
## One part of the ship from close by, with the fibres that feel it: the reading of each that was asked, the crack once it is found, and the
## crawler at work.

const EDGE_SHARE := 0.10
const CRACK := [Vector2(-0.5, 0.10), Vector2(-0.32, -0.06), Vector2(-0.18, 0.05), Vector2(0.0, -0.04), Vector2(0.16, 0.08), Vector2(0.33, -0.05), Vector2(0.5, 0.03)]
const LEGS := 3
const CRAWLER_SCALE := 2.4

var room: WfSenseRoom
var _plate := Rect2()

func _init(of: WfSenseRoom) -> void:
	room = of

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	var tall := minf(within.size.y, within.size.x * (0.9 if upright else 0.42))
	_plate = Rect2(within.position.x, within.get_center().y - tall * 0.5, within.size.x, tall).grow_individual(-within.size.x * EDGE_SHARE * 0.5, 0, -within.size.x * EDGE_SHARE * 0.5, 0)
	for place in places:
		place.lay_disc(spot_px(int(place.spot)))

func spot_px(i: int) -> Vector2:
	var cells := Vector2(room.SPOTS_ACROSS, room.SPOTS_DOWN)
	return _plate.position + _plate.size * (Vector2(room._cell(i)) + Vector2.ONE * 0.5) / cells

func draw(on: CanvasItem) -> void:
	on.draw_style_box(WfMenuLook.box(Color("202a36"), WfMenuLook.EDGE, 16, 2), _plate)
	if room.beat != "spot":
		_draw_from_close_by(on, _plate.get_center())
		return
	for row in room.SPOTS_DOWN:
		var y := spot_px(row * room.SPOTS_ACROSS).y
		on.draw_line(Vector2(_plate.position.x, y), Vector2(_plate.end.x, y), Color(WfMachineLook.GOOD, 0.35), 2.0, true)
	for i in room.felt:
		WfSenseShipPicture.waves(on, spot_px(i), room.felt[i], _plate.size.y * 0.30)

func _draw_from_close_by(on: CanvasItem, at: Vector2) -> void:
	on.draw_line(Vector2(_plate.position.x, at.y), Vector2(_plate.end.x, at.y), Color(WfMachineLook.GOOD, 0.35), 5.0, true)
	WfSenseShipPicture.waves(on, at, room.strain(), _plate.size.y * 0.44)
	_draw_the_crack(on, at)
	if room.beat in ["sent", "mended"]:
		_draw_the_crawler(on, at)

func _crack_px() -> float:
	return room.crack * minf(_plate.size.x, _plate.size.y * 2.2)

func _draw_the_crack(on: CanvasItem, at: Vector2) -> void:
	var points := PackedVector2Array(CRACK.map(func(p): return at + p * _crack_px()))
	on.draw_polyline(points, WfMenuLook.SPACE, 11.0, true)
	on.draw_polyline(points, WfMenuLook.WARNING, 3.6, true)
	var closed := points.slice(0, 1 + ceili(room.mended * (points.size() - 1)))
	if closed.size() > 1:
		on.draw_polyline(closed, WfMenuLook.QUIET, 15.0, true)

func _draw_the_crawler(on: CanvasItem, at: Vector2) -> void:
	var here := at + Vector2(lerpf(-0.5, 0.5, room.mended) * _crack_px(), -20.0)
	on.draw_set_transform(here, 0.0, Vector2.ONE * CRAWLER_SCALE)
	var stride := 0.0 if WfMachineLook.is_calm() or room.beat == "mended" else sin(WfMachineLook.seconds() * 9.0) * 3.0
	for i in LEGS:
		for side in [-1.0, 1.0]:
			var hip := Vector2((i - 1) * 9.0, side * 5.0)
			on.draw_polyline(PackedVector2Array([hip, hip + Vector2(stride * side, side * 9.0), hip + Vector2(stride * side + 3.0, side * 15.0)]), WfMenuLook.INK, 2.0, true)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.CHOSEN, WfMenuLook.SPACE, 6, 1), Rect2(-16, -8, 32, 16))
	on.draw_circle(Vector2(11, 0), 3.0, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_set_transform(Vector2.ZERO)
