class_name WfRefugePowerPicture
extends WfMenuPicture
## Touch for the store of power: two stores on one side, what hangs on them on the other, and the three days under it with the twelve people.

const STORES := 2
const STORES_SHARE := 0.24
const TOP_TALL_PX := 400.0
const PLACE_TALL_PX := 48.0
const COLUMNS_FROM_WIDE_PX := 520.0
const DAYS_TALL_PX := 24.0
const FACES_TALL_PX := 62.0

var store: WfRefugeMachine
var _stores := Rect2()
var _loads: Array = []
var _bus_y := 0.0                       # between two rows, so that no line runs through a name
var _days := Rect2()
var _faces := Rect2()

func _init(of: WfRefugeMachine) -> void:
	store = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var foot := WfRefugeLook.GAUGE_TALL_PX + (FACES_TALL_PX if upright else 0.0)
	var top := Rect2(within.position, within.size - Vector2(0, foot + 10.0))
	_days = Rect2(within.position + Vector2(0, within.size.y - WfRefugeLook.GAUGE_TALL_PX), Vector2(within.size.x * (1.0 if upright else 0.5), WfRefugeLook.GAUGE_TALL_PX))
	_faces = Rect2(within.position + Vector2(0, within.size.y - foot), Vector2(within.size.x, FACES_TALL_PX)) if upright else \
		Rect2(within.position + Vector2(within.size.x * 0.53, within.size.y - WfRefugeLook.GAUGE_TALL_PX), Vector2(within.size.x * 0.47, WfRefugeLook.GAUGE_TALL_PX))
	_stores = Rect2(top.position, Vector2(top.size.x * STORES_SHARE, minf(top.size.y, TOP_TALL_PX)))
	_loads = places
	var right := Rect2(top.position + Vector2(top.size.x * (STORES_SHARE + 0.14), 0), Vector2(top.size.x * (0.86 - STORES_SHARE), _stores.size.y))
	var columns := 2 if right.size.x > COLUMNS_FROM_WIDE_PX * 0.6 else 1
	var rows := ceili(float(places.size()) / columns)
	var pitch := Vector2(right.size.x / columns, right.size.y / rows)
	_bus_y = right.position.y + pitch.y
	for i in places.size():
		var cell := right.position + pitch * Vector2(i / rows, i % rows)
		places[i].lay(Rect2(cell + Vector2(0, (pitch.y - PLACE_TALL_PX) * 0.5), Vector2(minf(pitch.x - 30.0, 190.0), PLACE_TALL_PX)))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	_draw_the_lines(on, now_s)
	_draw_the_stores(on)
	_draw_the_days(on)
	WfRefugeLook.the_twelve(on, _faces, store.people_feel())

func _draw_the_lines(on: CanvasItem, now_s: float) -> void:
	var runs := func(place: WfMenuPlace) -> bool: return store.stay.runs(place.spot)
	for place: WfMenuPlace in _loads.filter(func(one): return not runs.call(one)) + _loads.filter(runs):
		var ends := place.disc_middle() - Vector2(WfMenuPlace.DISC_PX + 5.0, 0)
		var bus := ends.x - 14.0
		var way := PackedVector2Array([Vector2(_stores.end.x + 2.0, _bus_y), Vector2(bus, _bus_y), Vector2(bus, ends.y), ends])
		WfMenuLook.flow(on, way, WfMenuLook.CHOSEN, runs.call(place), now_s)

func _draw_the_stores(on: CanvasItem) -> void:
	var tall := (_stores.size.y - 30.0) / STORES
	for i in STORES:
		var body := Rect2(_stores.position + Vector2(0, (tall + 8.0) * (STORES - 1 - i)), Vector2(_stores.size.x, tall))
		var has_failed: bool = i == 0 and store.one_has_failed()
		WfMachineLook.tank(on, body, store.store_share(i), WfMenuLook.WARNING if has_failed else WfMenuLook.EDGE, WfMenuLook.SHUT if has_failed else WfMenuLook.CHOSEN)
		if has_failed:
			WfMenuIcons.put(on, "close", body.get_center(), minf(body.size.x, body.size.y) * 0.6, WfMenuLook.WARNING)
		else:
			WfMenuIcons.put(on, "battery", body.get_center(), 30.0, WfMenuLook.INK)
	WfMenuLook.write(on, "%d kWh" % roundi(store.kwh_left()), Vector2(_stores.get_center().x, _stores.end.y - 8.0), WfMenuLook.NAME_PX, WfMenuLook.INK)

func _draw_the_days(on: CanvasItem) -> void:
	var planned: float = store.stay.planned_h()
	var hours: float = store.stay.hours()
	var ink := WfMachineLook.GOOD if store.people_feel() <= 0.0 else WfMenuLook.WARNING
	WfRefugeLook.gauge(on, _days, "Behind the shut door", "hour %d" % int(hours), [minf(store.dark_since_h, hours), hours], planned * 1.04, planned, "three days", ink)
