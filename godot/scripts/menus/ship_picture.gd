class_name WfShipPicture
extends WfAxisPicture
## The ship itself with places on it: what can be done stands beside the part of the ship where it happens.

const LINES_CLEAR_OF_THE_SHIP_PX := 6.0

func spot_at(name: String) -> Vector2:
	var ship := WfShipDrawing.reach_m()
	var at := WfShipDrawing.spot_m(name)
	return Vector2((at.x - ship.position.x) / ship.size.x, at.y / (ship.size.y * 0.5))

func _fit_drawing() -> void:
	var ship := WfShipDrawing.reach_m().size
	var fitted := ship * minf(drawing.size.x / ship.x, (drawing.size.y - LINES_CLEAR_OF_THE_SHIP_PX) / ship.y)
	drawing = Rect2(drawing.get_center() - fitted * 0.5, fitted)

func _arrange_beside(places: Array) -> void:
	super(places)
	var ship := WfShipDrawing.reach_m().size
	var fitted := Vector2(ship.y, ship.x) * minf(drawing.size.x / ship.y, drawing.size.y / ship.x)
	drawing = Rect2(drawing.position + Vector2(drawing.size.x - fitted.x, 0.0) * 0.5 + Vector2(0, (drawing.size.y - fitted.y) * 0.5), fitted)

func draw_scene(on: CanvasItem) -> void:
	WfShipDrawing.put(on, WfShipDrawing.fit(drawing, upright))
