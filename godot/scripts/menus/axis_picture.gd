class_name WfAxisPicture
extends WfMenuPicture
## A drawing along one line (a ship, a way) with the places around it, each joined to its own spot: above and below on a wide screen, in a
## column beside the drawing, which then stands upright, on a tall one.

const COLUMN_SHARE := 0.30
const COLUMN_AT_MOST_PX := 150.0
const COLUMN_GAP_PX := 22.0
const JOIN_INK := Color(WfMenuLook.CHOSEN, 0.75)
const SPOT_PX := 3.5
const ROOM_FOR_LINES_PX := 22.0

var drawing := Rect2()                  # where the ship or way itself is drawn
var _joins := []                        # [WfMenuPlace, spot]

## Where a named spot is within the drawing: along it (0 at the stern or start, 1 at the bow or goal) and across it (1 above, -1 below).
func spot_at(_name: String) -> Vector2:
	return Vector2(0.5, 0.0)

var _pointed := []                      # [spot, icon] of the one place this picture is about

func point_at(name: String, icon: String) -> void:
	_pointed = [name, icon]

func on_screen(along_and_across: Vector2) -> Vector2:
	if upright:
		return Vector2(drawing.get_center().x - along_and_across.y * drawing.size.x * 0.5, drawing.end.y - along_and_across.x * drawing.size.y)
	return Vector2(drawing.position.x + along_and_across.x * drawing.size.x, drawing.get_center().y - along_and_across.y * drawing.size.y * 0.5)

## Upright, a spot shows on the side that faces the places.
func spot(name: String) -> Vector2:
	var at := spot_at(name)
	return on_screen(Vector2(at.x, -absf(at.y)) if upright else at)

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_joins = places.map(func(place): return [place, place.spot])
	if upright:
		_arrange_beside(places)
	else:
		_arrange_above_and_below(places)

func _arrange_beside(places: Array) -> void:
	var wide := minf(area.size.x * COLUMN_SHARE, COLUMN_AT_MOST_PX)
	drawing = Rect2(area.position, Vector2(wide, area.size.y))
	var order := places.duplicate()
	order.sort_custom(func(a, b): return spot(a.spot).y < spot(b.spot).y)
	var left := drawing.end.x + COLUMN_GAP_PX
	var room := area.end.x - left
	var heights: Array = order.map(func(place): return place.tall_for(room))
	var tops := _part(order.map(func(place): return spot(place.spot).y), heights, area.position.y, area.end.y)
	for i in order.size():
		order[i].lay(Rect2(left, tops[i], room, heights[i]))

func _arrange_above_and_below(places: Array) -> void:
	var above := []
	var below := []
	drawing = area
	var order := places.duplicate()
	order.sort_custom(func(a, b): return spot_at(a.spot).x < spot_at(b.spot).x)
	for place in order:
		var across := spot_at(place.spot).y
		(above if across > 0.0 or (across == 0.0 and above.size() <= below.size()) else below).append(place)
	var widths := [above, below].map(func(side): return fitting(side.map(func(place): return place.wide_needed() + PLACE_GAP_PX), area.size.x))
	var heights := [_tallest(above, widths[0]), _tallest(below, widths[1])]
	drawing = Rect2(area.position + Vector2(0, heights[0] + ROOM_FOR_LINES_PX), area.size - Vector2(0, heights[0] + heights[1] + 2.0 * ROOM_FOR_LINES_PX))
	_fit_drawing()
	_lay_row(above, widths[0], drawing.position.y - ROOM_FOR_LINES_PX - heights[0], heights[0])
	_lay_row(below, widths[1], drawing.end.y + ROOM_FOR_LINES_PX, heights[1])

## A drawing with a shape of its own takes less than the whole band.
func _fit_drawing() -> void:
	pass

static func _tallest(side: Array, widths: Array) -> float:
	return range(side.size()).reduce(func(most, i): return maxf(most, side[i].tall_for(widths[i])), 0.0)

func _lay_row(side: Array, widths: Array, top: float, tall: float) -> void:
	var wishes := range(side.size()).map(func(i): return spot(side[i].spot).x - WfMenuPlace.DISC_PX + widths[i] * 0.5)
	var lefts := _part(wishes, widths, area.position.x, area.end.x)
	for i in side.size():
		side[i].lay(Rect2(lefts[i], top, widths[i], tall))

## Stretches of given lengths, each as near to its wish as the others and the two ends allow; returns where they begin.
static func _part(wishes: Array, lengths: Array, from: float, to: float) -> Array:
	var begins := []
	var free := from
	for i in wishes.size():
		begins.append(maxf(float(wishes[i]) - float(lengths[i]) * 0.5, free))
		free = begins[i] + float(lengths[i])
	free = to
	for i in range(wishes.size() - 1, -1, -1):
		begins[i] = maxf(minf(begins[i], free - float(lengths[i])), from)
		free = begins[i]
	return begins

func draw(on: CanvasItem) -> void:
	draw_scene(on)
	if not _pointed.is_empty():
		_draw_the_pointer(on)
	for join in _joins:
		var place: WfMenuPlace = join[0]
		if not is_instance_valid(place):
			continue
		var to := spot(join[1])
		var from := place.disc_middle()
		from += Vector2(-WfMenuPlace.DISC_PX, 0) if upright else Vector2(0, WfMenuPlace.DISC_PX * signf(to.y - from.y))
		WfMenuLook.join(on, from, to, JOIN_INK, upright)
		on.draw_circle(to, SPOT_PX + 2.0, WfMenuLook.SPACE, true, -1.0, true)
		on.draw_circle(to, SPOT_PX, WfMenuLook.CHOSEN, true, -1.0, true)

func _draw_the_pointer(on: CanvasItem) -> void:
	var to := spot(_pointed[0])
	var out := Vector2(1, 0) if upright else Vector2(0, -1 if to.y <= drawing.get_center().y else 1)
	var at := to + out * (drawing.size.x if upright else drawing.size.y) * 0.62
	at = at.clamp(area.position + Vector2.ONE * 24.0, area.end - Vector2.ONE * 24.0)
	on.draw_line(to, at, WfMenuLook.CHOSEN, 1.8, true)
	on.draw_circle(to, SPOT_PX, WfMenuLook.CHOSEN, true, -1.0, true)
	on.draw_circle(at, 22.0, WfMenuLook.CHOSEN, true, -1.0, true)
	WfMenuIcons.put(on, _pointed[1], at, 27.0, WfMenuLook.ON_CHOSEN)

func draw_scene(_on: CanvasItem) -> void:
	pass
