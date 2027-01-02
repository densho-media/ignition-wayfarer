class_name WfTransportLanes
extends RefCounted
## The transport drone's ways round the ship: the tour's flight lanes, joined by its own way between the tanks at the hatch and its cradle
## (package `transport.ways`, src/wayfarer/eva_tour.py). Every way is one of the drone's middle, which keeps its clearance whichever way it turns.

const JOINED_FROM := 14

var ops
var nodes: Array = []
var hatch := -1
var moored := -1
var clearance_m := 2.2
var keeps_off := Vector3.INF          # the free astronaut, whom a way without them passes at a distance ...
var keeps_off_m := 0.0
var _links := {}

func _init(o, spec: Dictionary) -> void:
	ops = o
	clearance_m = float(spec["clearance_m"])
	var ways: Dictionary = spec["ways"]
	hatch = int(ways["hatch"])
	moored = int(ways["moored"])
	for row in ops.pkg["tour"]["nodes"] + ways["nodes"]:
		var n: PackedFloat64Array = row.split_floats(" ")
		_links[nodes.size()] = []
		nodes.append(Vector3(n[0], n[1], n[2]))
	var closed: Array = ways["closed"].map(func(i): return int(i))
	for row in ops.pkg["tour"]["edges"] + ways["edges"]:
		var e: PackedStringArray = row.split(" ")
		var a := int(e[0])
		var b := int(e[1])
		if a in closed or b in closed:
			continue
		_links[a].append(b)
		_links[b].append(a)

func is_clear(a: Vector3, b: Vector3) -> bool:
	return passes(a, b, keeps_off) >= keeps_off_m and ops.tour._clear(a, b, clearance_m)

static func passes(a: Vector3, b: Vector3, whom: Vector3) -> float:
	return INF if whom == Vector3.INF else Geometry3D.get_closest_point_to_segment(whom, a, b).distance_to(whom)

func has_room(p: Vector3) -> bool:
	return is_clear(p, p + Vector3(0.01, 0, 0))

## The same way, clear of somebody who floats there.
func way_round(whom: Vector3, distance_m: float, from_m: Vector3, to_m: Vector3) -> Array:
	keeps_off = whom
	keeps_off_m = distance_m
	var out := way(from_m, to_m)
	keeps_off = Vector3.INF
	keeps_off_m = 0.0
	return out

## The way of the drone's middle from one point to another, bends included; empty where the drone does not fit.
func way(from_m: Vector3, to_m: Vector3) -> Array:
	if from_m.distance_to(nodes[moored]) < 0.5:
		return _from_the_cradle(_corners(_before_the_cradle(), to_m))
	if to_m.distance_to(nodes[moored]) < 0.5:
		var home := _corners(from_m, _before_the_cradle())
		return [] if home.is_empty() else rounded(home + [nodes[moored]])
	return rounded(_corners(from_m, to_m))

func _corners(from_m: Vector3, to_m: Vector3) -> Array:
	if is_clear(from_m, to_m):
		return [from_m, to_m]
	var last := _joins(to_m)
	if last.is_empty():
		return []
	var found := _costs_to(last)
	var cost: Dictionary = found["cost"]
	var next: Dictionary = found["next"]
	var first := _joins(from_m, cost)
	if first.is_empty():
		return []
	var node: int = first.keys()[0]
	for i in first:
		if first[i] + cost[i] < first[node] + cost[node]:
			node = i
	var out := [from_m, nodes[node]]
	while next.has(node):
		node = next[node]
		out.append(nodes[node])
	return _straightened(out + [to_m])

func nearest_node_with_room(p: Vector3, within_m: float) -> Vector3:
	var nearest := nearest_nodes_with_room(p, 1, within_m)
	return Vector3.INF if nearest.is_empty() else nearest[0]

func nearest_nodes_with_room(p: Vector3, most: int, within_m := INF) -> Array:
	var order := range(nodes.size()).filter(func(i): return i != moored and not _links[i].is_empty() and p.distance_to(nodes[i]) < within_m)
	order.sort_custom(func(a, b): return p.distance_squared_to(nodes[a]) < p.distance_squared_to(nodes[b]))
	var out := []
	for i in order:
		if has_room(nodes[i]):
			out.append(nodes[i])
			if out.size() == most:
				break
	return out

func _before_the_cradle() -> Vector3:
	return nodes[moored - 1]

func _from_the_cradle(rest: Array) -> Array:
	return [] if rest.is_empty() else rounded([nodes[moored]] + rest)

## The nodes a point is joined to in a straight flight, each with its distance.
func _joins(p: Vector3, reached = null) -> Dictionary:
	var order := range(nodes.size()).filter(func(i): return i != moored and not _links[i].is_empty() and (reached == null or reached.has(i)))
	order.sort_custom(func(a, b): return p.distance_squared_to(nodes[a]) < p.distance_squared_to(nodes[b]))
	var out := {}
	for i in order.slice(0, JOINED_FROM):
		if p.distance_to(nodes[i]) < 0.05 or is_clear(p, nodes[i]):
			out[i] = p.distance_to(nodes[i])
	return out

func _costs_to(last: Dictionary) -> Dictionary:
	var cost: Dictionary = last.duplicate()
	var next := {}
	var open: Dictionary = last.duplicate()
	while not open.is_empty():
		var here: int = open.keys()[0]
		for i in open:
			if cost[i] < cost[here]:
				here = i
		open.erase(here)
		for j in _links[here]:
			var c: float = cost[here] + (nodes[here] as Vector3).distance_to(nodes[j])
			if c < float(cost.get(j, INF)):
				cost[j] = c
				next[j] = here
				open[j] = true
	return {"cost": cost, "next": next}

const BENDS_BEGIN_AT_M := [14.0, 9.0, 5.0, 2.5, 1.2]
const TIGHTEST_BEND_M := 0.4
const NO_BEND_RAD := 0.02
const POINTS_IN_A_BEND := 12

## Each bend becomes a curve, as wide as the drone fits through: it keeps its speed there and saves nitrogen.
func rounded(points: Array) -> Array:
	if points.size() < 3:
		return points
	var out := [points[0]]
	for i in range(1, points.size() - 1):
		var bend: Vector3 = points[i]
		var before: Vector3 = points[i - 1] - bend
		var after: Vector3 = points[i + 1] - bend
		if (-before).angle_to(after) > NO_BEND_RAD:
			out.append_array(_curve(bend, before, after))
	return out + [points[-1]]

func _curve(bend: Vector3, before: Vector3, after: Vector3) -> Array:
	var longest := minf(before.length(), after.length()) * 0.48
	for begins_at_m in BENDS_BEGIN_AT_M:
		var curve := _curve_from(minf(begins_at_m, longest), bend, before, after)
		if range(1, curve.size()).all(func(k): return is_clear(curve[k - 1], curve[k])):
			return curve
	return _curve_from(minf(TIGHTEST_BEND_M, longest), bend, before, after)

func _curve_from(begins_at_m: float, bend: Vector3, before: Vector3, after: Vector3) -> Array:
	var from := bend + before.normalized() * begins_at_m
	var to := bend + after.normalized() * begins_at_m
	var out := []
	for k in POINTS_IN_A_BEND + 1:
		var share := float(k) / POINTS_IN_A_BEND
		out.append(from.lerp(bend, share).lerp(bend.lerp(to, share), share))
	return out

func _straightened(points: Array) -> Array:
	var out := [points[0]]
	var i := 0
	while i < points.size() - 1:
		var j := points.size() - 1
		while j > i + 1 and not is_clear(points[i], points[j]):
			j -= 1
		if (points[j] as Vector3).distance_to(out[-1]) > 0.05:
			out.append(points[j])
		i = j
	return out
