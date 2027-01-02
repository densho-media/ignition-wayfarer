class_name WfWalkPlace
extends RefCounted
## Where the visitor stood in the walk, kept in the ship session (WfSession.walk) so that the helm, a spacewalk, another page or a reload
## leads back to it. On a ring's deck it is the nearest free spot of the walking circuit, away from the doors, which stand closed again; a
## crew tube leads to its ring's deck; the trunk rail and the helm seat are kept as they are. The station and the trainings keep no place.

const DOOR_LEAF_CLEAR_M := 0.9

static func of(host: WfExcursion) -> Dictionary:
	if host._training() or host.ctl == null or host.ctl.busy() or host.ctl.mode != "COAST":
		return {}
	if host.move == "WALK":
		return _on_deck(host.walk_zone, host.actor.global_position, host.loco.heading)
	if host.move == "FLOAT":
		return {"on": "RAIL", "s": host.lines["BOARD"].nearest_s(host.actor.global_position)}
	if host.line.zone != "SHIP":
		return {"on": host.line.zone}
	if host.line.id == WfHelmVisit.LINE_ID:
		return {"on": "HELM"} if host.helm_visit.inside() else {"on": "RAIL", "s": float(host.lines["BOARD"].marks[WfHelmVisit.LINE_ID])}
	if host.line.id == WfAirlockVisit.LINE_ID:
		return {"on": WfAirlockVisit.LINE_ID} if host.airlock_visit.inside() else {"on": "RAIL", "s": float(host.lines["BOARD"].marks[WfAirlockVisit.LINE_ID])}
	if host.refuge_store != null and host.refuge_store.on_the_way():
		return {"on": "RAIL", "s": host.refuge_store.rail_s()}
	return {"on": "RAIL", "s": host.ls} if host.where() == "trunk" else {}

static func _on_deck(zone: String, at: Vector3, heading: Vector3) -> Dictionary:
	return {"on": zone, "at": [at.x, at.y, at.z], "heading": [heading.x, heading.y, heading.z]}

static func vector(of_place: Dictionary, field: String) -> Vector3:
	var q: Array = of_place.get(field, [])
	return Vector3(q[0], q[1], q[2]) if q.size() == 3 else Vector3.INF

## The point of ring k's walking circuit nearest `at` where no door leaf stands.
static func free_spot(host: WfExcursion, k: int, at: Vector3) -> Vector3:
	var doors: Array = host.circ_doors.values().filter(func(d): return int(d["ring"]) == k).map(func(d): return WfLine.g(d["rec"]["centre_m"]))
	var best := Vector3.INF
	for q in host.stages["circuit"]["RING_" + "AB"[k]]["circuit_m"]:
		var spot := WfLine.g(q)
		if best != Vector3.INF and spot.distance_squared_to(at) >= best.distance_squared_to(at):
			continue
		if doors.all(func(door): return _across_the_deck_m(spot, door) > DOOR_LEAF_CLEAR_M):
			best = spot
	return best

static func _across_the_deck_m(a: Vector3, b: Vector3) -> float:
	var outward := Vector3(0.0, a.y, a.z).normalized()
	if b.dot(outward) < 0.0:
		return INF
	return (b - a).slide(outward).length()
