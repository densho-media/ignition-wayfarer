class_name WfBayFronts
extends RefCounted
## The fronts of the opened ring bays: parked overhead while the rings turn steadily, down and latched whenever they do not. The crew leaves the bays then and stays out of them (WfRingCrew). A front waits for whoever stands in its bay, unless the bay is sealed on purpose (WfRingExitRoom, WfFireDrill). Display only, PROTOTYPE values.

const TRAVEL_S := 3.0
const LATCHED := 1.0
const UNDER_THE_FRONT_M := WfExcursion.WALK_RADIUS_M - 0.05

var bays: Array = []

var _host: WfExcursion
var _left_by_the_visitor := {}

func _init(host: WfExcursion, by_source: Dictionary) -> void:
	_host = host
	for ring in 2:
		for rec in host.stages["circuit"]["RING_" + "AB"[ring]].get("bays", []):
			if rec["state"] == "open":
				bays.append(_bay(ring, rec, by_source))

func _bay(ring: int, rec: Dictionary, by_source: Dictionary) -> Dictionary:
	var leaves := []
	for leaf in rec["front"]["leaves"]:
		var node: Node3D = by_source.get(str(leaf["name"]))
		if node == null:
			push_error("RING-BAYS: front leaf %s is not in the package" % leaf["name"])
			continue
		leaves.append({"node": node, "parked": node.basis, "shut_scale": 1.0 / float(leaf["parked_scale"])})
	return {"id": rec["id"], "map_name": rec["map_name"], "name": rec["name"], "ring": ring, "rec": rec, "leaves": leaves, "colliders": [], "shut": 0.0, "sealed": false}

func build(builder: WfExcursionBuild) -> void:
	for bay in bays:
		for q in bay["rec"]["front"]["boxes"]:
			var axes: Array = q["axes"].map(func(axis): return WfExcursionBuild.g(axis))
			var collider := builder.box(WfExcursionBuild.g(q["centre_m"]), axes, Vector3(q["half_m"][0], q["half_m"][1], q["half_m"][2]))
			WfExcursionBuild.set_enabled(collider, false)
			bay["colliders"].append(collider)

func begin() -> void:
	for bay in bays:
		set_shut(bay, LATCHED if wanted_shut() else 0.0)

func step(dt: float) -> void:
	if not _left_by_the_visitor.is_empty() and not (_host._at_a_console() and visitor_stands_in(_left_by_the_visitor)):
		_left_by_the_visitor = {}
	for bay in bays:
		var goal := LATCHED if bay["sealed"] or wanted_shut() and not is_occupied(bay) else 0.0
		if bay["shut"] != goal:
			set_shut(bay, move_toward(bay["shut"], goal, dt / TRAVEL_S))

func seal(bay: Dictionary, sealed: bool) -> void:
	bay["sealed"] = sealed

## The visitor at a panel walks backwards out of the bay before its front comes down; closing the panel ends it.
func walk_out_of(bay: Dictionary) -> void:
	_left_by_the_visitor = bay

func is_being_left(bay: Dictionary) -> bool:
	return _left_by_the_visitor == bay

func way_out() -> Vector3:
	return Vector3.ZERO if _left_by_the_visitor.is_empty() else Vector3.LEFT

func at(ring: int, place: Vector3) -> Dictionary:
	for bay in bays:
		if _stands_in(bay, ring, place, 0.0):
			return bay
	return {}

func here() -> Dictionary:
	return at(WfFrames.ring_index(_host.walk_zone), _host.actor.global_position) if _host.move == "WALK" else {}

func beside() -> Dictionary:
	if _host.move != "WALK":
		return {}
	for bay in bays:
		if bay["ring"] == WfFrames.ring_index(_host.walk_zone) and _alongside(bay, _host.actor.global_position):
			return bay
	return {}

func all_latched() -> bool:
	return bays.all(func(bay): return bay["shut"] == LATCHED)

func waits_for(ring: int, place: Vector3) -> bool:
	return bays.any(func(bay): return _stands_in(bay, ring, place, UNDER_THE_FRONT_M))

func wanted_shut() -> bool:
	return _host.ctl.ring_state != "ROTATING" or _host.ctl.queue.has("RINGS_SPIN_DOWN")

func is_occupied(bay: Dictionary) -> bool:
	return visitor_stands_in(bay) or somebody_else_stands_in(bay)

func visitor_stands_in(bay: Dictionary) -> bool:
	return _host.move == "WALK" and _stands_in(bay, WfFrames.ring_index(_host.walk_zone), _host.actor.global_position, UNDER_THE_FRONT_M)

func somebody_else_stands_in(bay: Dictionary) -> bool:
	return _host.mentor != null and _host.mentor.people().any(func(person: WfDeckPerson): return _stands_in(bay, person.ring, person.here(), UNDER_THE_FRONT_M))

func _stands_in(bay: Dictionary, ring: int, at: Vector3, short_of_the_front_m: float) -> bool:
	var circuit: Dictionary = _host.stages["circuit"]["RING_" + "AB"[bay["ring"]]]
	return ring == bay["ring"] and at.x - float(circuit["centre_x_m"]) > float(bay["rec"]["u_m"][0]) - short_of_the_front_m and _alongside(bay, at)

func _alongside(bay: Dictionary, at: Vector3) -> bool:
	var circuit: Dictionary = _host.stages["circuit"]["RING_" + "AB"[bay["ring"]]]
	var t: Array = bay["rec"]["t_rad"]
	var angle := atan2(at.y, -at.z) - float(circuit["phase_rad"])
	return absf(angle_difference(angle, (float(t[0]) + float(t[1])) * 0.5)) <= (float(t[1]) - float(t[0])) * 0.5

func set_shut(bay: Dictionary, shut: float) -> void:
	bay["shut"] = shut
	for leaf in bay["leaves"]:
		var out := lerpf(1.0, leaf["shut_scale"], shut)
		(leaf["node"] as Node3D).basis = (leaf["parked"] as Basis) * Basis.from_scale(Vector3(1.0, out, out))
	for collider in bay["colliders"]:
		WfExcursionBuild.set_enabled(collider, shut > 0.0)
