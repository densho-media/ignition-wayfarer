class_name WfGlancePicture
extends WfMenuPicture
## The whole ship in one picture (#445): what runs moves and is quiet in colour, what rests stands still, what is short is amber, what is broken
## is red and beats, what nobody knows is dashed. People stand at their ring, the visitor where they are. It draws what WfGlanceState tells.

const How := WfGlanceState.How
const SHIP_LIGHT := 0.52
const SHIP_LIGHT_IN_TROUBLE := 0.34
const DISC_ROW_PX := 68.0
const DISC_COLUMN_PX := 74.0
const DISC_GAP_PX := 10.0
const PLUME_SHARE := 0.13
const DUST_SHARE := 0.05
const ABOVE := ["engine", "power", "ring_a", "tanks"]
const BELOW := ["blades", "ring_b", "stores", "bow"]
const RING_LIGHTS := 5
const RING_TURN_S := 9.0
const PERSON_HEAD_PX := 2.6
const PEOPLE_OUTSIDE_THE_DISC_PX := 11.0
const PEOPLE_CLEAR_OF_THE_CROSS_PX := 6.0
const PERSON_APART_PX := 11.5
const EXHAUST := Color("a9d4ff")
const PLUME_LAYERS := 3
const DUST_ARCS := 3
const BLADE_LANES := 2

var state: WfGlanceState
var told := {}                          # part -> WfGlanceState.part()
var chosen := ""
var visitor_m := Vector3.INF
var _places := {}
var _to_screen := Transform2D()
static var _solids_m := {}              # part -> [Rect2 along the ship and up]

static func of(glanced: WfGlanceState, chosen_part: String, visitor: Vector3) -> WfGlancePicture:
	var picture := WfGlancePicture.new()
	picture.state = glanced
	picture.chosen = chosen_part
	picture.visitor_m = visitor
	for id in WfGlanceState.PARTS:
		picture.told[id] = glanced.part(id)
	return picture

func attach(backdrop: Control) -> void:
	backdrop.add_child(Ticker.new())

class Ticker:
	extends Node

	func _process(_dt: float) -> void:
		var sheet := get_parent().get_parent() as WfMenuSheet
		if sheet != null and sheet.is_visible_in_tree():
			sheet.map.queue_redraw()

func places() -> Array:
	var broken := has_trouble()
	return WfGlanceState.PARTS.map(func(id):
		var place := WfGlancePlace.of(id, told[id])
		place.is_chosen = id == chosen
		place.steps_back = broken and told[id]["how"] != How.BROKEN
		if id == "blades" and state.known("hot_loop.blades") != null:
			place.blades = int(state.known("hot_loop.blades"))
			place.blades_still = state.blades_still()
		return place)

func has_trouble() -> bool:
	return told.values().any(func(one): return one["how"] == How.BROKEN)

# where things are ---------------------------------------------------------------------------------------------------------------------------------

func arrange(all: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_places = {}
	for place in all:
		_places[place.spot] = place
	var ship := within.grow_individual(-DISC_COLUMN_PX, 0, -DISC_COLUMN_PX, 0) if upright else within.grow_individual(0, -DISC_ROW_PX, 0, -DISC_ROW_PX)
	var long := ship.size.y if upright else ship.size.x
	if upright:
		ship = ship.grow_individual(0, -long * DUST_SHARE, 0, -long * PLUME_SHARE)
	else:
		ship = ship.grow_individual(-long * PLUME_SHARE, 0, -long * DUST_SHARE, 0)
	_to_screen = WfShipDrawing.fit(ship, upright)
	_lay_side(ABOVE, 1.0)
	_lay_side(BELOW, -1.0)
	for id in _places:
		_places[id].on_the_ship = solids_m(id).map(on_screen)

func _lay_side(ids: Array, side: float) -> void:
	var here := ids.filter(func(id): return _places.has(id))
	here.sort_custom(func(a, b): return _along(spot(a)) < _along(spot(b)))
	var long := here.map(func(id): return _places[id].target_px() + DISC_GAP_PX)
	var from := _along(area.position)
	var begins := WfAxisPicture._part(here.map(func(id): return _along(spot(id))), long, from, _along(area.end))
	var half_ship := WfShipDrawing.reach_m().size.y * 0.5 * _scale()
	var out := (half_ship + DISC_ROW_PX * 0.5) if not upright else maxf(half_ship + DISC_COLUMN_PX * 0.5, minf(area.size.x * 0.5 - DISC_COLUMN_PX * 0.5, half_ship + DISC_COLUMN_PX))
	var middle := _to_screen * WfShipDrawing.reach_m().get_center()
	for i in here.size():
		var along: float = begins[i] + long[i] * 0.5
		_places[here[i]].stand_at(Vector2(middle.x - side * out, along) if upright else Vector2(along, middle.y - side * out))

func _along(at: Vector2) -> float:
	return at.y if upright else at.x

func _scale() -> float:
	return _to_screen.x.length()

func on_screen(area_m: Rect2) -> Rect2:
	return Rect2(_to_screen * area_m.position, Vector2.ZERO).expand(_to_screen * area_m.end)

static func solids_m(id: String) -> Array:
	if _solids_m.is_empty():
		_read_the_solids()
	return _solids_m.get(id, [])

static func _read_the_solids() -> void:
	var reach := WfShipDrawing.reach_m()
	var pkg := WfEvaPkg.load_package()
	_solids_m = {"blades": [], "power": [], "ring_a": [], "ring_b": [], "tanks": [], "stores": [], "engine": [], "bow": []}
	if pkg.is_empty():
		return
	for box in pkg["ship"]["solids"]["boxes"]:
		var id := "blades" if str(box["id"]).begins_with("Radiator_Blade_") else "power" if str(box["id"]).begins_with("Radiator_Zone_L2_") else ""
		if id != "":
			var edges := WfShipDrawing._box(box)
			_solids_m[id].append(Rect2(edges[1][0], edges[0][1] - edges[1][0]))
	for disc in pkg["ship"]["solids"]["discs"]:
		var r := float(disc["r"][1])
		var band := Rect2(disc["x"][0], -r, float(disc["x"][1]) - float(disc["x"][0]), 2.0 * r)
		match str(disc["id"]):
			"Habitat_Ring_A": _solids_m["ring_a"] = [band]
			"Habitat_Ring_B": _solids_m["ring_b"] = [band]
			"Thrust_Deck": _solids_m["stores"] = [Rect2(band.end.x, -2.0, 6.0, 4.0)]
	for tank in pkg["tank_names"]:
		var r := float(tank["radius_m"])
		_solids_m["tanks"].append(Rect2(tank["a"][0], float(tank["a"][1]) - r, float(tank["b"][0]) - float(tank["a"][0]), 2.0 * r))
	var blades_from: float = _solids_m["blades"].reduce(func(least, blade): return minf(least, blade.position.x), INF)
	var tanks_to: float = _solids_m["tanks"].reduce(func(most, tank): return maxf(most, tank.end.x), -INF)
	_solids_m["engine"] = [Rect2(reach.position.x, reach.position.y * 0.6, blades_from - reach.position.x, reach.size.y * 0.6)]
	_solids_m["bow"] = [Rect2(tanks_to, reach.position.y, reach.end.x - tanks_to, reach.size.y)]

static func whole_m(id: String) -> Rect2:
	var solids := solids_m(id)
	return solids.reduce(func(all, one): return all.merge(one), solids[0]) if not solids.is_empty() else Rect2()

## Where the line from a part's disc ends on the ship: the edge of the part that faces its disc.
func spot(id: String) -> Vector2:
	var whole := whole_m(id)
	if id == "stores":
		return _to_screen * whole.get_center()
	return _to_screen * Vector2(whole.get_center().x, whole.get_center().y + whole.size.y * (0.38 if id in ABOVE else -0.38))

# the drawing --------------------------------------------------------------------------------------------------------------------------------------

func draw(on: CanvasItem) -> void:
	var seconds := WfMachineLook.seconds()
	_draw_the_exhaust(on, seconds)
	WfShipDrawing.put(on, _to_screen, SHIP_LIGHT_IN_TROUBLE if has_trouble() else SHIP_LIGHT)
	_draw_the_dust_field(on, seconds)
	_tint(on, [whole_m("engine")], told["engine"]["how"], seconds)
	_tint(on, [whole_m("tanks")], told["tanks"]["how"], seconds)
	_tint(on, solids_m("power"), told["power"]["how"], seconds)
	_draw_the_blades(on, seconds)
	_draw_the_wires(on, seconds)
	_draw_the_rings(on, seconds)
	_join_the_discs(on)
	_draw_the_visitor(on, seconds)

func _tint(on: CanvasItem, solids: Array, how: WfGlanceState.How, seconds: float) -> void:
	if how in [How.RUNS, How.RESTS]:
		return
	var ink: Color = WfGlancePlace.INKS[how]
	for solid in solids:
		var drawn := on_screen(solid)
		if how == How.UNKNOWN:
			_dash_around(on, drawn, ink)
			continue
		on.draw_rect(drawn, Color(ink, 0.22 + 0.30 * WfGlancePlace.beat(seconds) if how == How.BROKEN else 0.16))
		on.draw_rect(drawn, Color(ink, 0.9 if how == How.BROKEN else 0.6), false, 2.0 if how == How.BROKEN else 1.0)

func _dash_around(on: CanvasItem, drawn: Rect2, ink: Color) -> void:
	var corners := [drawn.position, Vector2(drawn.end.x, drawn.position.y), drawn.end, Vector2(drawn.position.x, drawn.end.y)]
	for i in 4:
		on.draw_dashed_line(corners[i], corners[(i + 1) % 4], ink, 1.4, 5.0)

func _draw_the_exhaust(on: CanvasItem, seconds: float) -> void:
	var thrust = state.known("engine.thrust_N")
	if thrust == null or float(thrust) <= 0.0:
		return
	var engine := whole_m("engine")
	var strength := float(state.known("engine.limit_share")) if state.known("engine.limit_share") != null else 1.0
	var long_m := (area.size.y if upright else area.size.x) * PLUME_SHARE / _scale() * strength
	for layer in PLUME_LAYERS:
		var thin := 1.0 - layer * 0.28
		var flicker := 1.0 + 0.06 * sin(seconds * 23.0 + layer * 2.0)
		var half := engine.size.y * 0.26 * thin
		var from := engine.position.x + engine.size.x * 0.25
		var tip := engine.position.x - long_m * flicker * (1.0 - layer * 0.2)
		var shape := PackedVector2Array([_to_screen * Vector2(from, half), _to_screen * Vector2(from, -half), _to_screen * Vector2(tip, -half * 0.12), _to_screen * Vector2(tip, half * 0.12)])
		var bright := Color(EXHAUST.lerp(Color.WHITE, layer * 0.4), 0.28 + layer * 0.16)
		on.draw_polygon(shape, PackedColorArray([bright, bright, Color(bright, 0.0), Color(bright, 0.0)]))

func _draw_the_dust_field(on: CanvasItem, seconds: float) -> void:
	var how: WfGlanceState.How = told["bow"]["how"]
	if how == How.RESTS:
		return
	var bow := whole_m("bow")
	var ink: Color = WfMenuLook.AIR if how == How.RUNS else WfGlancePlace.INKS[how]
	for i in DUST_ARCS:
		var ahead := 3.0 + i * 4.0
		var arc := PackedVector2Array()
		for j in 25:
			var across := j / 12.0 - 1.0
			arc.append(_to_screen * Vector2(bow.end.x + ahead - 9.0 * across * across, across * bow.size.y * 0.5))
		if how == How.RUNS:
			on.draw_polyline(arc, Color(ink, 0.25 + 0.45 * (0.5 + 0.5 * sin(seconds * 3.0 + i * 1.6))), 1.8, true)
		elif i == 0:
			WfMenuLook.dashes(on, arc, ink, 2.0, 4.0)

func _draw_the_blades(on: CanvasItem, seconds: float) -> void:
	var still := state.blades_still()
	var blades := solids_m("blades")
	if told["blades"]["how"] == How.UNKNOWN:
		_tint(on, blades, How.UNKNOWN, seconds)
		return
	for i in blades.size():
		if i + 1 in still:
			_tint(on, [blades[i]], How.BROKEN, seconds)
			_cross_out(on, on_screen(blades[i]))
			continue
		for lane in BLADE_LANES:
			var near: float = blades[i].get_center().y + blades[i].size.y * (lane - 0.5) * 0.5
			var from := Vector2(blades[i].position.x + 4.0, near)
			var to := Vector2(blades[i].end.x - 4.0, near)
			WfMenuLook.flow(on, PackedVector2Array([_to_screen * (from if lane == 0 else to), _to_screen * (to if lane == 0 else from)]), WfMenuLook.COOLANT, true, seconds)

func _cross_out(on: CanvasItem, drawn: Rect2) -> void:
	var half := Vector2.ONE * minf(drawn.size.x, drawn.size.y) * 0.32
	var middle := drawn.get_center()
	for side in [-1.0, 1.0]:
		on.draw_line(middle - Vector2(half.x, half.y * side), middle + Vector2(half.x, half.y * side), WfMenuLook.SPACE, 7.0, true)
		on.draw_line(middle - Vector2(half.x, half.y * side), middle + Vector2(half.x, half.y * side), WfMenuLook.WARNING, 3.6, true)

## The plants feed the rings, the tank coolers and the field at the bow.
func _draw_the_wires(on: CanvasItem, seconds: float) -> void:
	if told["power"]["how"] == How.UNKNOWN:
		return
	var from := Vector2(whole_m("power").get_center().x, 0.0)
	var ink: Color = WfMenuLook.CHOSEN if told["power"]["how"] == How.SHORT else WfMenuLook.SUN
	var ring := whole_m("ring_a").position.x
	var tanks := whole_m("tanks")
	var bow := whole_m("bow")
	WfMenuLook.flow(on, _way([from, Vector2(ring, 0.0)]), ink, true, seconds)
	WfMenuLook.flow(on, _way([Vector2(tanks.position.x, 0.0), Vector2(tanks.get_center().x, 0.0)]), ink, told["tanks"]["how"] == How.RUNS, seconds)
	WfMenuLook.flow(on, _way([Vector2(tanks.get_center().x, 0.0), Vector2(bow.get_center().x, 0.0)]), ink, told["bow"]["how"] == How.RUNS, seconds)

func _way(points_m: Array) -> PackedVector2Array:
	return PackedVector2Array(points_m.map(func(point): return _to_screen * (point as Vector2)))

func _draw_the_rings(on: CanvasItem, seconds: float) -> void:
	for ring in ["A", "B"]:
		var id := "ring_%s" % (ring as String).to_lower()
		var how: WfGlanceState.How = told[id]["how"]
		_tint(on, solids_m(id), how, seconds)
		if how != How.UNKNOWN:
			_turn_the_ring(on, whole_m(id), 1.0 if ring == "A" else -1.0, WfGlancePlace.INKS[how], seconds)
		_draw_the_people(on, id, ring)

func _turn_the_ring(on: CanvasItem, band: Rect2, way: float, ink: Color, seconds: float) -> void:
	for i in RING_LIGHTS:
		var turned := TAU * (float(i) / RING_LIGHTS + way * seconds / RING_TURN_S)
		if sin(turned) > 0.0:
			var at := _to_screen * Vector2(band.get_center().x, band.get_center().y + cos(turned) * band.size.y * 0.46)
			on.draw_circle(at, maxf(band.size.x * _scale() * 0.30, 1.8), ink, true, -1.0, true)

func _draw_the_people(on: CanvasItem, id: String, ring: String) -> void:
	if not _places.has(id):
		return
	var place: WfGlancePlace = _places[id]
	var people := state.people_in(ring)
	var away := (Vector2.LEFT if upright else Vector2.UP) * (1.0 if id in ABOVE else -1.0)
	var out_px := place.radius() + PEOPLE_OUTSIDE_THE_DISC_PX + (PEOPLE_CLEAR_OF_THE_CROSS_PX if place.how() == How.BROKEN else 0.0)
	var ink := WfMenuLook.WARNING if state.suffers(ring) else WfMenuLook.INK
	for i in people:
		var at := place.disc_middle() + away.rotated((i - (people - 1) * 0.5) * PERSON_APART_PX / out_px) * out_px
		on.draw_circle(at + Vector2(0, -3.0), PERSON_HEAD_PX, ink, true, -1.0, true)
		on.draw_line(at + Vector2(-2.6, 3.0), at + Vector2(2.6, 3.0), ink, 3.6, true)

func _join_the_discs(on: CanvasItem) -> void:
	for id in _places:
		var place: WfGlancePlace = _places[id]
		var to := spot(id)
		var at := place.disc_middle()
		var from := at + (to - at).normalized() * place.radius()
		var ink := WfMenuLook.INK if id == chosen else Color(place.ink(), 1.0 if place.how() == How.BROKEN else 0.6 if not place.steps_back else 0.35)
		WfMenuLook.join(on, from, to, WfMenuLook.SPACE, upright, 4.5)
		WfMenuLook.join(on, from, to, ink, upright, 2.4 if place.how() == How.BROKEN or id == chosen else 1.4)
		on.draw_circle(to, 2.8, ink, true, -1.0, true)

func _draw_the_visitor(on: CanvasItem, seconds: float) -> void:
	if visitor_m == Vector3.INF:
		return
	var at := _to_screen * Vector2(visitor_m.x, visitor_m.y)
	on.draw_arc(at, 7.0 + 3.0 * WfGlancePlace.beat(seconds), 0.0, TAU, 32, Color(Color.WHITE, 0.7), 1.6, true)
	on.draw_circle(at, 4.6, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_circle(at, 3.4, Color.WHITE, true, -1.0, true)
