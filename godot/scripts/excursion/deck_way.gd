class_name WfDeckWay
extends RefCounted
## The way round a ring's deck along its walking circuit, in the index pose, for every guide of the walk (the tour, the crew shift).

const MARKER_AHEAD_M := 6.0

static func circuit_points(host, k: int) -> Array:
	return (host.stages["circuit"]["RING_" + "AB"[k]]["circuit_m"] as Array).map(func(q): return WfLine.g(q))

## The spot of ring k's walking circuit nearest the middle of a room's deck; Vector3.INF for a sector the ring does not have.
static func room_middle(host, k: int, sector: int) -> Vector3:
	var boxes: Array = (host.stages["circuit"]["RING_" + "AB"[k]]["boxes"] as Array).filter(func(q): return q.get("sector") != null and int(q["sector"]) == sector)
	if boxes.is_empty():
		return Vector3.INF
	var middle: Vector3 = boxes.reduce(func(sum: Vector3, q): return sum + WfLine.g(q["centre_m"]), Vector3.ZERO) / boxes.size()
	return circuit_points(host, k).reduce(func(best: Vector3, q: Vector3): return q if q.distance_squared_to(middle) < best.distance_squared_to(middle) else best, Vector3.INF)

## Where the landing well of ring k's ladder opens onto the passage.
static func ladder_foot(host, k: int) -> Vector3:
	return _landing_points(host, k)[-1]

static func _landing_points(host, k: int) -> Array:
	return (host.stages["circuit"]["RING_" + "AB"[k]]["landing_m"] as Array).map(func(q): return WfLine.g(q))

## The room the ring's only way up to the trunk stands in.
static func ladder_room(host, k: int) -> String:
	var circuit: Dictionary = host.stages["circuit"]["RING_" + "AB"[k]]
	return WfRooms.name_of(circuit, "%s%d" % ["AB"[k], int(circuit["landing_sector"])])

## The ring's other two landing ladders, whose hatches stay shut because only the landing sector has a crew tube: {foot, faces}, facing the
## climber's place; the landing sector stands at the top (z = 0), and its ladder at the well's end away from the middle.
static func shut_ladders(host, k: int) -> Array:
	var foot: Vector3 = _landing_points(host, k)[0]
	var faces := Vector3(0.0, 0.0, -signf(foot.z))
	return [1, 2].map(func(turns: int):
		var round_by := TAU / WfRooms.SECTORS * turns
		return {"foot": foot.rotated(Vector3.RIGHT, round_by), "faces": faces.rotated(Vector3.RIGHT, round_by)})

## On a deck the marker keeps a few steps ahead on the walking circuit, since the straight line to the other side crosses the ring's middle.
static func waypoint(host, k: int, goal: Vector3, label: String) -> Dictionary:
	var way := round_the_ring(host, k, host.actor.global_position, goal)
	return {"p": _point_along(way, MARKER_AHEAD_M), "frame": host.frames[host.ring_ids[k]], "label": label, "distance_m": length_m(way)}

static func world_place(w: Dictionary) -> Vector3:
	var f: Dictionary = w["frame"]
	return (f["node"] as Node3D).global_transform * ((w["p"] as Vector3) - (f["rest"] as Vector3))

## The shorter way round ring k's walking circuit from a to b.
static func round_the_ring(host, k: int, a: Vector3, b: Vector3) -> Array:
	var pts := circuit_points(host, k)
	var n := pts.size()
	var i := _nearest_index(pts, a)
	var last := _nearest_index(pts, b)
	var onward := (last - i + n) % n
	var step := 1 if onward <= n - onward else -1
	var out := [a]
	while i != last:
		i = (i + step + n) % n
		out.append(pts[i])
	out.append(b)
	return out

static func length_m(way: Array) -> float:
	var d := 0.0
	for i in range(1, way.size()):
		d += (way[i] as Vector3).distance_to(way[i - 1])
	return d

static func _nearest_index(pts: Array, at: Vector3) -> int:
	var best := 0
	for i in pts.size():
		if (pts[i] as Vector3).distance_squared_to(at) < (pts[best] as Vector3).distance_squared_to(at):
			best = i
	return best

static func _point_along(way: Array, along_m: float) -> Vector3:
	var left := along_m
	for i in range(1, way.size()):
		var a: Vector3 = way[i - 1]
		var b: Vector3 = way[i]
		var step_m := a.distance_to(b)
		if step_m > left:
			return a.lerp(b, left / step_m)
		left -= step_m
	return way[-1]
