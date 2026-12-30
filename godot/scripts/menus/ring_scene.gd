class_name WfRingScene
extends RefCounted
## Ring A the way round the walk's map shows it (aft view), each compartment in the colour of the gas shown, each bulkhead open or shut, the
## pairs where they are. The sectors stand at their real angles; their nine compartments share the ring evenly, as stations on a line map do,
## because a sector is too short on the real ring to press. It reads the air model and the walk's circuit and changes nothing.

const BAND_PX := 15.0
const BULKHEAD_PX := 30.0
const CLEAR_PX := 20.0
const NAMES := {"A1": "Berths", "A2": "Workshop", "A3": "Garden"}
const PAIR_INKS := {"A": WfMenuLook.HERE, "B": Color("8fc7ff"), "C": Color("e7c3ff")}

var middle := Vector2.ZERO
var radius := 80.0
var shows_nh3 := true
var pairs := []                         # {"letter", "node", "route": the nodes they still walk through}
var _air: WfRingAir
var _reuse_ppm := 3.0
var _ppm_24h := 1.0
var _ppm_1h := 1.0
var _bulkheads := {}                    # "A1P" -> angle on the screen
var _rooms := {}                        # node -> [angle of one end, angle to the other]

func _init(of: WfSharedAir) -> void:
	_air = of.ring
	_reuse_ppm = of.reuse
	_ppm_24h = float(of.doc["smac"]["24h"])
	_ppm_1h = float(of.doc["smac"]["1h"])
	shows_nh3 = of.layer == "NH3"
	_spread_the_bulkheads(of.host.get("stages")["circuit"]["RING_A"])
	var ends := {}
	for edge in _air.edges:
		if str(edge["kind"]) == "door":
			for node in [int(edge["i"]), int(edge["j"])]:
				ends[node] = ends.get(node, []) + [_bulkheads[str(edge["id"]).trim_prefix("CIRC.")]]
	for node in ends:
		_rooms[node] = [ends[node][0], wrapf(ends[node][1] - ends[node][0], -PI, PI)]
	for letter in ["A", "B", "C"]:
		var one: Dictionary = of.people.filter(func(person): return str(person["pair"]) == letter)[-1]
		pairs.append({"letter": letter, "node": int(one["node"]), "route": (one["route"] as Array).duplicate()})

func _spread_the_bulkheads(circuit: Dictionary) -> void:
	var real := {}
	for door in circuit["doors"]:
		var at: Vector3 = WfLine.g(door["centre_m"]) - Vector3(circuit["centre_x_m"], 0, 0)
		real[str(door["id"]).trim_prefix("CIRC.")] = fposmod(atan2(at.y, -at.z) + PI, TAU)
	var first := {}
	for sector in NAMES:
		var sides := [real[sector + "N"], real[sector + "P"]]
		first[sector] = sides[0] + wrapf(sides[1] - sides[0], -PI, PI) * 0.5
	var turn := signf(wrapf(real["A1P"] - real["A1N"], -PI, PI))
	var share := TAU / real.size() * turn
	for sector in first:
		_bulkheads[sector + "N"] = first[sector] - share * 0.5
		_bulkheads[sector + "P"] = first[sector] + share * 0.5
	for id in real:
		if not _bulkheads.has(id):
			_bulkheads[id] = _between_two_sectors(real[id], first)

static func _between_two_sectors(angle: float, sectors: Dictionary) -> float:
	var middles: Array = sectors.values().map(func(sector): return sector + PI)
	return middles.reduce(func(near, one): return one if absf(wrapf(one - angle, -PI, PI)) < absf(wrapf(near - angle, -PI, PI)) else near)

func fit(within: Rect2, room_outside_px := 8.0) -> void:
	middle = within.get_center()
	radius = minf(within.size.x, within.size.y) * 0.5 - room_outside_px

static func _on_a_circle(angle: float) -> Vector2:
	return Vector2(cos(angle), sin(angle))

func bulkhead(id: String, out_px := 0.0) -> Vector2:
	return middle + _on_a_circle(_bulkheads[id]) * (radius + out_px)

func has_bulkhead(id: String) -> bool:
	return _bulkheads.has(id)

func room_angle(node: int) -> float:
	return _rooms[node][0] + _rooms[node][1] * 0.5

func room(id: String, out_px := 0.0) -> Vector2:
	return middle + _on_a_circle(room_angle(_air.index(id))) * (radius + out_px)

func spot(id: String) -> Vector2:
	return bulkhead(id) if _bulkheads.has(id) else room(id, -BAND_PX * 0.5) if _air.ids.has(id) else middle

## A line from a room that leaves the ring at once and never crosses it: down to a height (an upright screen), or across to a point on the right.
func way_down(id: String, over: float) -> PackedVector2Array:
	var from := _beside_the_room(id)
	if from.y > middle.y:
		return PackedVector2Array([from, Vector2(from.x, over)])
	var left := middle.x - radius - CLEAR_PX
	return PackedVector2Array([from, Vector2(left, from.y), Vector2(left, over)])

func way_across(id: String, to: Vector2) -> PackedVector2Array:
	var from := _beside_the_room(id)
	if from.x > middle.x - radius * 0.4:
		return PackedVector2Array([from, Vector2(to.x - 34.0, from.y), Vector2(to.x - 34.0, to.y), to])
	var under := middle.y + radius + CLEAR_PX * 0.6
	return PackedVector2Array([from, Vector2(from.x, under), Vector2(to.x - 26.0, under), Vector2(to.x - 26.0, to.y), to])

## On the outer edge of a room, a little below or beside its middle, where the pairs stand.
func _beside_the_room(id: String) -> Vector2:
	var angle := room_angle(_air.index(id))
	var down := signf(cos(angle)) if absf(cos(angle)) > 0.3 else -1.0
	return middle + _on_a_circle(angle + 0.24 * down) * (radius + 1.0)

func _colour(node: int) -> Color:
	return WfExcursionMap._nh3_colour(_air.ppm(node), _reuse_ppm, _ppm_24h, _ppm_1h) if shows_nh3 else \
		WfExcursionMap._co2_colour(_air.x(node), float(_air.p["co2_target"]), float(_air.p["co2_max"]))

func draw(on: CanvasItem) -> void:
	for node in _rooms:
		var span: float = _rooms[node][1]
		var gap := 0.035 * signf(span)
		on.draw_arc(middle, radius - BAND_PX * 0.5, _rooms[node][0] + gap, _rooms[node][0] + span - gap, 18, _colour(node), BAND_PX, true)
		var id := str(_air.ids[node])
		var inward := middle + _on_a_circle(room_angle(node)) * (radius - BAND_PX - (17.0 if radius < 130.0 else 24.0))
		var value := "%.1f" % _air.ppm(node) if shows_nh3 else "%.2f" % (100.0 * _air.x(node))
		WfMenuLook.write(on, value, inward, 11 if radius < 130.0 else 13, _colour(node))
		if NAMES.has(id):
			WfMenuLook.write(on, id, middle + _on_a_circle(room_angle(node)) * (radius - BAND_PX * 0.5), 11, WfMenuLook.SPACE, 0)
	for id in _bulkheads:
		_draw_bulkhead(on, id)
	_draw_pairs(on)

func _draw_bulkhead(on: CanvasItem, id: String) -> void:
	var out := _on_a_circle(_bulkheads[id])
	var door_open: bool = _air.open["CIRC." + id]
	var inner := middle + out * (radius - BULKHEAD_PX * 0.72)
	var outer := middle + out * (radius + BULKHEAD_PX * 0.2)
	if door_open:
		on.draw_line(inner, inner.lerp(outer, 0.22), WfMenuLook.INK, 3.0, true)
		on.draw_line(outer.lerp(inner, 0.22), outer, WfMenuLook.INK, 3.0, true)
	else:
		on.draw_line(inner, outer, WfMenuLook.INK, 3.0, true)

func _draw_pairs(on: CanvasItem) -> void:
	var taken := {}
	for pair in pairs:
		var n: int = taken.get(pair["node"], 0)
		taken[pair["node"]] = n + 1
		var ink: Color = PAIR_INKS[pair["letter"]]
		var on_the_way: bool = not pair["route"].is_empty()
		if on_the_way:
			_draw_the_walk(on, pair, ink)
		WfMenuLook.person(on, pair["letter"], middle + _on_a_circle(room_angle(pair["node"])) * (radius + WfMenuLook.PERSON_PX + 5.0 + n * 21.0), ink, on_the_way)

## Along the ring, room by room, just inside it.
func _draw_the_walk(on: CanvasItem, pair: Dictionary, ink: Color) -> void:
	var way := PackedVector2Array()
	var angle := room_angle(pair["node"])
	var inside := radius - BAND_PX - 5.0
	for node in pair["route"]:
		var turn := wrapf(room_angle(node) - angle, -PI, PI)
		for i in 13:
			way.append(middle + _on_a_circle(angle + turn * i / 12.0) * inside)
		angle += turn
	WfMenuLook.flow(on, way, ink, true, Time.get_ticks_msec() * 0.001)
	on.draw_circle(way[-1], 3.5, ink, true, -1.0, true)
