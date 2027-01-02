class_name WfStormWayPicture
extends WfMenuPicture
## The middle of the ship, large, with the refuge and the places a warning can find somebody in; with a way, the line from there to the refuge.

const MARGIN_M := 9.0
const LEAST_M := Vector2(76.0, 62.0)
const REFUGE_PX := 15.0
const SHADE := 0.55

var _way: Array = []
var _spots := {}                        # name -> Vector2, metres along the ship and up
var _window := Control.new()            # cuts the drawing of the whole ship to the part shown

static func of_the_starts() -> WfStormWayPicture:
	var made := WfStormWayPicture.new()
	for start in WfStormPractice.STARTS:
		made._spots[start["at"]] = _spot_of(start["at"])
	return made

static func of_a_way(way: Array) -> WfStormWayPicture:
	var made := WfStormWayPicture.new()
	made._way = way.map(_flat)
	return made

static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.y)

static func _spot_of(name: String) -> Vector2:
	match name:
		"helm_room": return _flat(WfShipPlaces.by_id(WfShipPlan.HELM)["p"])
		"spine": return Vector2(float(WfStormPractice.package()["starts_at"]["storm-spine"]), 0.0)
		"RINGS": return _flat(WfShipPlaces.by_id(name)["p"])
	return WfShipDrawing.spot_m(name)

func attach(backdrop: Control) -> void:
	_window.clip_contents = true
	_window.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_window.draw.connect(_draw_the_ship)
	backdrop.add_child(_window)

## The names of the places lie on the ship itself, so it steps back behind them.
func _draw_the_ship() -> void:
	WfShipDrawing.put(_window, _metres_to_screen().translated(-_window.position))
	_window.draw_rect(Rect2(Vector2.ZERO, _window.size), Color(WfMenuLook.SPACE, SHADE))

func _shown_m() -> Rect2:
	var refuge := _flat(WfShipPlaces.by_id(WfStormPractice.REFUGE)["p"])
	var box := Rect2(refuge, Vector2.ZERO)
	for p in _way + _spots.values():
		box = box.expand(p)
	box = box.grow(MARGIN_M)
	return Rect2(box.get_center() - box.size.max(LEAST_M) * 0.5, box.size.max(LEAST_M))

func _metres_to_screen() -> Transform2D:
	var shown := _shown_m()
	var room := Vector2(_window.size.y, _window.size.x) if upright else _window.size
	var k := minf(room.x / shown.size.x, room.y / shown.size.y)
	var axes := Transform2D(Vector2(0, -k), Vector2(-k, 0), Vector2.ZERO) if upright else Transform2D(Vector2(k, 0), Vector2(0, -k), Vector2.ZERO)
	return axes.translated(_window.position + _window.size * 0.5 - axes * shown.get_center())

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x * 1.15
	_window.position = within.position
	_window.size = within.size
	_window.queue_redraw()
	var taken: Array[Rect2] = [Rect2(_metres_to_screen() * _flat(WfShipPlaces.by_id(WfStormPractice.REFUGE)["p"]), Vector2.ZERO).grow(REFUGE_PX + 6.0)]
	for place in places:
		var wide: float = minf(place.wide_needed(), within.size.x * 0.5)
		var box := Vector2(wide, place.tall_for(wide))
		var spot: Vector2 = _metres_to_screen() * _spots[place.spot]
		var laid := _free_box(spot - Vector2(WfMenuPlace.DISC_PX + WfMenuPlace.PAD_PX, box.y * 0.5), box, taken)
		taken.append(laid)
		place.lay(laid)

func _free_box(wish: Vector2, box: Vector2, taken: Array[Rect2]) -> Rect2:
	var best := Rect2(wish, box)
	for step in range(0, 60):
		for way in [-1.0, 1.0]:
			var tried := Rect2((wish + Vector2(0, way * step * 8.0)).clamp(area.position, area.end - box), box)
			if not taken.any(func(other): return other.intersects(tried)):
				return tried
	return best

func draw(on: CanvasItem) -> void:
	var at := _metres_to_screen()
	var refuge := at * _flat(WfShipPlaces.by_id(WfStormPractice.REFUGE)["p"])
	if _way.size() > 1:
		var line := PackedVector2Array(_way.map(func(p): return at * p))
		on.draw_polyline(line, Color(WfMenuLook.SPACE, 0.8), 7.0, true)
		on.draw_polyline(line, WfMenuLook.CHOSEN, 3.5, true)
		on.draw_circle(line[0], 7.0, WfMenuLook.SPACE, true, -1.0, true)
		on.draw_circle(line[0], 5.5, WfMenuLook.HERE, true, -1.0, true)
		WfMenuLook.write(on, "You", line[0] + Vector2(0, -16.0), WfMenuLook.NAME_PX, WfMenuLook.HERE)
	on.draw_circle(refuge, REFUGE_PX, WfMenuLook.CHOSEN, true, -1.0, true)
	WfMenuIcons.put(on, "shut", refuge, REFUGE_PX * 1.3, WfMenuLook.ON_CHOSEN)
	WfMenuLook.write(on, "Refuge", refuge + Vector2(0, REFUGE_PX + 11.0), WfMenuLook.NAME_PX, WfMenuLook.CHOSEN)
