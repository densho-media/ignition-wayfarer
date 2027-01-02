class_name WfShipPlan
extends RefCounted
## The ways through the whole ship in ship axes, from the packages every experience can read: the decks, crew tubes, trunk, helm room and suit
## room from the rig, the flight lanes outside from the spacewalk's tour. A place is {zone, p}. Computes no geometry of its own.

const OUTSIDE := "OUTSIDE"
const HELM := "HELM"
const SUITS := "AIRLOCK"
const REFUGE := "REFUGE"
const REFUGE_MIDDLE_R_M := 1.95
const TRUNK := "SHIP"
const JOIN_CANDIDATES := 14

static var _known: WfShipPlan = null

var stages: Dictionary
var suit_room := Vector3.ZERO
var _side_ways := {}
var _access := []
var _nodes: Array = []
var _links := {}
var _costs := {}

static func of_the_ship() -> WfShipPlan:
	if _known == null:
		_known = WfShipPlan.new()
	return _known

func _init() -> void:
	stages = WfSharedJson.read("res://generated/wf_sim_rig.json")["dynamics"]["stages"]
	for k in 2:
		var line: Array = stages["access" if k == 0 else "access_b"]["line"]
		_access.append(line.map(func(q): return WfLine.g(q["p"])) + [WfDeckWay.ladder_foot(self, k)])
	if stages.has("helm"):
		_side_ways[HELM] = (stages["helm"]["line"] as Array).map(func(q): return WfLine.g(q["p"]))
	var package := WfEvaPkg.load_package()
	if WfSuitRoomPlan.on():
		_side_ways[SUITS] = (WfSuitRoomPlan.plan()["trunk_passage"]["way"] as Array).map(func(q): return WfSuitRoomPlan.point(q["at_m"]))
	elif package.has("passage"):
		var port := Vector3.RIGHT * float(package["passage"]["x"])
		var outward := WfEvaPkg.v(package["ship"]["route"]["rail_up"]).normalized()
		_side_ways[SUITS] = [port, port + outward * float(package["passage"]["suit_up_r_m"])]
	if _side_ways.has(SUITS):
		suit_room = _side_ways[SUITS][-1]
	if WfStormPractice.on():
		var port := WfRefugeStorePlan.middle_of_the_port("refuge")
		_side_ways[REFUGE] = [port, port + WfRefugeStorePlan.outward("refuge") * REFUGE_MIDDLE_R_M]
	_read_the_flight_lanes(package.get("tour", {}))

func circuit(k: int) -> Dictionary:
	return stages["circuit"]["RING_" + "AB"[k]]

func ring_centre(k: int) -> Vector3:
	return Vector3(float(circuit(k)["centre_x_m"]), 0, 0)

func rings_centre() -> Vector3:
	return (ring_centre(0) + ring_centre(1)) * 0.5

func ring_radius_m(k: int) -> float:
	return float(circuit(k)["floor_radius_m"])

func access_way(k: int) -> Array:
	return _access[k]

func side_way(zone: String) -> Array:
	return _side_ways.get(zone, [])

## The straight part of the trunk between its openings.
func trunk_way() -> Array:
	var openings: Array = [_access[0][0], _access[1][0]]
	for zone in _side_ways:
		openings.append(_on_the_axis(_side_ways[zone][0]))
	openings.sort_custom(func(a, b): return a.x < b.x)
	return [openings[0], openings[-1]]

static func _on_the_axis(p: Vector3) -> Vector3:
	return Vector3(p.x, 0, 0)

static func ring_of(zone: String) -> int:
	if zone.begins_with("RING_") or zone.begins_with("ACCESS_"):
		return 1 if zone.ends_with("B") else 0
	return -1

# ---- the way from one place to another -------------------------------------------------------------------------------------------------------

func way(from: Dictionary, to: Dictionary) -> Array:
	if from["zone"] == OUTSIDE and to["zone"] == OUTSIDE:
		return _way_outside(from["p"], to["p"])
	if to["zone"] == OUTSIDE:
		return way(from, _the_suits()) + _way_outside(_hatch(), to["p"])
	if from["zone"] == OUTSIDE:
		return _way_outside(from["p"], _hatch()) + way(_the_suits(), to)
	return _way_inside(from, to)

func metres_outside(from: Dictionary, to: Dictionary) -> float:
	if from["zone"] == OUTSIDE:
		return WfDeckWay.length_m(_way_outside(from["p"], to["p"] if to["zone"] == OUTSIDE else _hatch()))
	return WfDeckWay.length_m(_way_outside(_hatch(), to["p"])) if to["zone"] == OUTSIDE else 0.0

func _the_suits() -> Dictionary:
	return {"zone": SUITS, "p": suit_room}

func _hatch() -> Vector3:
	return _hatch_stop

func _way_inside(from: Dictionary, to: Dictionary) -> Array:
	var ring := ring_of(from["zone"])
	if ring >= 0 and ring == ring_of(to["zone"]) and from["zone"] == to["zone"] and str(from["zone"]).begins_with("RING_"):
		return WfDeckWay.round_the_ring(self, ring, from["p"], to["p"])
	var there := _from_the_trunk(to)
	var here := _from_the_trunk(from)
	var together := 0
	while together < mini(here.size(), there.size()) - 1 and (here[together] as Vector3).is_equal_approx(there[together]):
		together += 1
	var back := here.slice(maxi(together - 1, 0))
	back.reverse()
	return back + there.slice(together)

## From the trunk's axis out to a place.
func _from_the_trunk(place: Dictionary) -> Array:
	var zone := str(place["zone"])
	var at: Vector3 = place["p"]
	var ring := ring_of(zone)
	if ring < 0:
		return [_on_the_axis(at)] if not _side_ways.has(zone) else [_on_the_axis(_side_ways[zone][0])] + _up_to(_side_ways[zone], at)
	if zone.begins_with("ACCESS_"):
		return _up_to(_access[ring], at)
	return _access[ring] + WfDeckWay.round_the_ring(self, ring, _access[ring][-1], at)

## The part of a way before the point of it nearest a place, then the place.
static func _up_to(way_points: Array, at: Vector3) -> Array:
	var nearest := 0
	for i in way_points.size():
		if (way_points[i] as Vector3).distance_squared_to(at) < (way_points[nearest] as Vector3).distance_squared_to(at):
			nearest = i
	return way_points.slice(0, maxi(nearest, 1)) + [at]

# ---- outside -----------------------------------------------------------------------------------------------------------------------------------

var _hatch_stop := Vector3.ZERO

func _read_the_flight_lanes(tour: Dictionary) -> void:
	for row in tour.get("nodes", []):
		var n: PackedFloat64Array = row.split_floats(" ")
		_links[_nodes.size()] = []
		_nodes.append(Vector3(n[0], n[1], n[2]))
	for row in tour.get("edges", []):
		var e: PackedStringArray = row.split(" ")
		_links[int(e[0])].append(int(e[1]))
		_links[int(e[1])].append(int(e[0]))
	for stop in tour.get("stops", []):
		if stop["id"] == "HOME":
			_hatch_stop = WfEvaPkg.v(stop["p"])

func _way_outside(a: Vector3, b: Vector3) -> Array:
	if _nodes.is_empty():
		return [a, b]
	var to_goal := _costs_to(_nearest_node(b))
	var node := _best_join(a, to_goal["cost"])
	var points := [a, _nodes[node]]
	while to_goal["next"].has(node):
		node = to_goal["next"][node]
		points.append(_nodes[node])
	return points if (points[-1] as Vector3).is_equal_approx(b) else points + [b]

func _nearest_node(p: Vector3) -> int:
	var best := 0
	for i in _nodes.size():
		if p.distance_squared_to(_nodes[i]) < p.distance_squared_to(_nodes[best]):
			best = i
	return best

func _best_join(p: Vector3, cost: Dictionary) -> int:
	var order := range(_nodes.size())
	order.sort_custom(func(a, b): return p.distance_squared_to(_nodes[a]) < p.distance_squared_to(_nodes[b]))
	order = order.slice(0, JOIN_CANDIDATES)
	var length_by := func(i: int) -> float: return p.distance_to(_nodes[i]) + float(cost.get(i, INF))
	return order.reduce(func(best, i): return i if length_by.call(i) < length_by.call(best) else best, order[0])

func _costs_to(node: int) -> Dictionary:
	if not _costs.has(node):
		_costs[node] = cheapest_ways(node, _nodes, _links)
	return _costs[node]

static func cheapest_ways(node: int, nodes: Array, links: Dictionary) -> Dictionary:
	var cost := {node: 0.0}
	var next := {}
	var open := {node: true}
	while not open.is_empty():
		var here := -1
		for i in open:
			if here < 0 or cost[i] < cost[here]:
				here = i
		open.erase(here)
		for j in links[here]:
			var c: float = cost[here] + (nodes[here] as Vector3).distance_to(nodes[j])
			if c < float(cost.get(j, INF)):
				cost[j] = c
				next[j] = here
				open[j] = true
	return {"cost": cost, "next": next}
