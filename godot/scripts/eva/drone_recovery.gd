class_name WfDroneRecovery
extends RefCounted
## The assignment in which the companion drone has come loose and drifts off (#252): the visitor holds the rail at the hatch, flies the drone
## back or calls it, and sees what the way home cost. The motion, the gas and the docking are EVA Operations' own. SIMULATION_ONLY.

const ADRIFT_AFT_M := 9.0
const ADRIFT_ABOVE_M := 6.0
const DRIFTS_AT_M_S := 0.08

static func on_exterior(ops) -> void:
	if not WfAssignments.running("drone"):
		return
	ops.scenario.first_goal = ""
	ops.tour.guide_on = true
	ops.undock()
	var up: Vector3 = ops.world.rail_up
	var away := (Vector3.LEFT * ADRIFT_AFT_M + up * ADRIFT_ABOVE_M).normalized()
	var adrift: Transform3D = ops.drone.global_transform
	adrift.origin = ops.suit.global_position + Vector3.LEFT * ADRIFT_AFT_M + up * ADRIFT_ABOVE_M
	ops.place_drone(adrift, away * DRIFTS_AT_M_S)
	ops.easy.coasting["drone"] = true
	WfSession.assignments["drone_left"] = {"gas_kg": ops.drone_gas.usable(), "at_s": ops.t_sim}
	ops._checkpoint()

static func step(ops) -> void:
	if not WfAssignments.running("drone") or WfAssignments.finished() or not ops.docked:
		return
	var left: Dictionary = WfSession.assignments["drone_left"]
	WfAssignments.finish_outside("The drone is back on your suit. Its way home took %d seconds and %d g of nitrogen, %d %% of what it had." % [roundi(ops.t_sim - left["at_s"]),
		_spent_g(ops), roundi((1.0 - ops.drone_gas.usable() / left["gas_kg"]) * 100.0)])

static func _spent_g(ops) -> int:
	return roundi((WfSession.assignments["drone_left"]["gas_kg"] - ops.drone_gas.usable()) * 1000.0)

static func waypoint(ops) -> Dictionary:
	if ops.docked:
		return {}
	var steered: bool = ops.active == "drone"
	return {"p": ops.suit.global_position if steered else ops.drone.global_position, "label": "Astronaut" if steered else "Drone",
		"distance_m": ops.drone.global_position.distance_to(ops.suit.global_position)}

static func card(ops) -> String:
	var head := "%s · %d g of nitrogen spent\n" % [WfAssignments.title().to_upper(), _spent_g(ops)]
	if ops.dops.mode == WfDroneOps.Mode.RETURN_ASTRONAUT:
		return head + "It flies home and docks on your back%s. Keep hold of the rail." % WfInspection.time_note(ops)
	if ops.active == "drone":
		return head + "Fly it toward yourself, slowly: stopping costs as much as starting. %s lets it dock by itself." % ops.key("evaops.dock")
	return head + "The drone drifts away behind you. Steer it (%s), or call it home (%s)." % [ops.key("evaops.drone"), ops.key("evaops.dock")]
