class_name WfWalkGoal
extends RefCounted
## Leads the walk to the place picked on the map (WfMapGoal), along the same decks, ladders and rails as the tour: into a room, the helm or
## the suit room. A place outside leads to the suits; the spacewalk takes the goal over from there (WfFlightGoal).

const REACH_M := 3.0

var host
var guide_on := true

func _init(h) -> void:
	host = h

func leads() -> bool:
	return WfMapGoal.is_set() and not host._training() and not host._held_by_a_place()

func is_elsewhere_inside() -> bool:
	return leads() and goal_zone() != WfShipPlan.SUITS

func target() -> Dictionary:
	return WfShipPlaces.by_id("SUITS") if WfMapGoal.is_outside() else WfMapGoal.place()

func zone_here() -> String:
	if host.move == "WALK":
		return host.walk_zone
	if host.move == "FLOAT":
		return WfShipPlan.TRUNK
	if host.line.zone != "SHIP":
		return "ACCESS_" + str(host.line.zone).right(1)
	return host.line.id if host.line.id in [WfShipPlan.HELM, WfShipPlan.SUITS] else WfShipPlan.TRUNK

func goal_zone() -> String:
	return target()["zone"]

func side_line() -> String:
	return goal_zone() if goal_zone() in [WfShipPlan.HELM, WfShipPlan.SUITS] else ""

func wants_ring(k: int) -> bool:
	return WfShipPlan.ring_of(goal_zone()) == k

func step() -> void:
	if leads() and _is_there():
		host.say("You are here: %s." % WfShipPlaces.title_in_full(WfMapGoal.place()))
		WfMapGoal.forget()

func _is_there() -> bool:
	if WfMapGoal.is_outside() or zone_here() != goal_zone():
		return false
	match goal_zone():
		WfShipPlan.HELM: return host.helm_visit.inside()
		WfShipPlan.SUITS: return host.airlock_visit.inside()
		WfShipPlan.TRUNK: return host.where() == "trunk" and (target()["id"] == "TRUNK" or host.actor.global_position.distance_to(target()["p"]) <= REACH_M)
		"RING_A", "RING_B": return host.actor.global_position.distance_to(target()["p"]) <= REACH_M
	return host.ls > float(host.line.marks["hold"])

# ---- where the next stretch leads ------------------------------------------------------------------------------------------------------------

func waypoint() -> Dictionary:
	var here := zone_here()
	var at: Dictionary = target()
	if here.begins_with("RING_"):
		var k := WfShipPlan.ring_of(here)
		return WfDeckWay.waypoint(host, k, at["p"], at["title"]) if here == goal_zone() \
			else WfDeckWay.waypoint(host, k, WfDeckWay.ladder_foot(host, k), "Ladder to the trunk")
	if here.begins_with("ACCESS_"):
		var down := wants_ring(WfShipPlan.ring_of(here))
		var line: WfLine = host.lines[here]
		return {"p": line.at(line.length() if down else float(line.marks["port"]))[0], "frame": host._frame_pivot(),
			"label": "Ring %s's deck" % here.right(1) if down else "Opening to the trunk"}
	if here != WfShipPlan.TRUNK:
		return {}
	if side_line() != "":
		return _in_the_trunk(host.lines["BOARD"].at(float(host.lines["BOARD"].marks[side_line()]))[0], at["title"])
	var ring := WfShipPlan.ring_of(goal_zone())
	return _in_the_trunk(host.opening_point(ring), "Ring %s's opening" % "AB"[ring]) if ring >= 0 else _in_the_trunk(at["p"], at["title"])

func _in_the_trunk(p: Vector3, label: String) -> Dictionary:
	return {"p": p, "frame": host.frames["STATIONARY"], "label": label}

func waypoint_world(w: Dictionary) -> Vector3:
	return WfDeckWay.world_place(w)

# ---- words -----------------------------------------------------------------------------------------------------------------------------------

func goal_text() -> String:
	var words := "To: %s" % WfShipPlaces.title_in_full(WfMapGoal.place())
	if WfMapGoal.is_outside():
		words += " · first the suits and the airlock"
	return words if WfInput.compact() else "%s   %s stop guiding" % [words, host.key("exc.next")]

func deck_step() -> String:
	return "" if zone_here() == goal_zone() else "Follow the marker to the ladder, then press %s to climb to the trunk." % host.key("exc.use")
