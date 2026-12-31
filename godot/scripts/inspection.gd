class_name WfInspection
extends RefCounted
## WF-7 (#91, #199): one inspection task carried by the ship session across the walk and the spacewalk. A worker selects it at the trunk
## work station, suits up at the trunk's EVA airlock connector, goes outside, moves along the handrail to its anchor, hands control to the
## drone, observes the selected Bow Shield fixture from behind its panel with the drone's sensor, takes control back, recovers the drone
## onto the suit and re-enters. Every step is stamped with the session clock and the result is kept in the session (WfSession.inspection,
## the page's sessionStorage), so it survives perspective switches and a reload; so do the places of suit and drone and the gas they used.
## Presentation and task state only: the motion is the walk's and EVA Operations' own physics, the target comes from the EVA
## package (data/simulations/wf_eva_ops.json), its component ID from the exported ship's manifest. SIMULATION_ONLY: FLIGHT_EVA is HOLD
## (45 O-07); the suit-up point and the task are PROTOTYPE, the finding is a visual check, never a load test.

const STEPS := ["select", "suit", "exit", "handrail", "handoff", "observe", "return", "recover", "reenter"]
const TAG := "InspectionTag"
const LABELS := {"select": "select the inspection at the work station", "suit": "suit up in the suit room", "exit": "go outside",
	"handrail": "reach the handrail anchor", "handoff": "hand control to the drone", "observe": "observe the component with the drone", "return": "take control back",
	"recover": "recover the drone onto the suit", "reenter": "re-enter at the airlock"}
const WORDS_COVER_IT_WITHIN_M := 4.0
const AIRLOCK_OPENING := "Crew_Connector_Airlock_EVA"   # the trunk's EVA airlock connector (rig dynamics.stages.trunk.openings)
const AIRLOCK_REACH_X_M := 3.5      # PROTOTYPE: the suit rack is worked from the trunk node, within this distance along the trunk
const REMEMBER_EVERY_S := 2.0

static func state() -> Dictionary:
	return WfSession.inspection

## A later step counts the earlier ones: a record kept from before a step existed stays valid.
static func done(step: String) -> bool:
	var steps: Dictionary = state().get("steps", {})
	return STEPS.slice(STEPS.find(step)).any(func(s): return steps.has(s))

static func done_count() -> int:
	return STEPS.filter(func(s): return done(s)).size()

static func selected() -> bool:
	return done("select")

static func active() -> bool:
	return selected() and not done("reenter")

static func complete() -> bool:
	return done("reenter")

static func next_step() -> String:
	if not selected():
		return "select"
	for s in STEPS:
		if not done(s):
			return s
	return ""

## Stamp a step with the session clock, in order only (a step out of order is not counted).
static func mark(step: String, extra := {}) -> bool:
	if done(step) or next_step() != step:
		return false
	var st := state()
	var steps: Dictionary = st.get("steps", {})
	steps[step] = snappedf(WfSession.clock_s, 0.01)
	st["steps"] = steps
	st.merge(extra, true)
	WfSession.inspection = st
	WfSession.publish()
	print("WF_INSPECTION step ", step, " clock ", steps[step])
	return true

static func set_flag(k: String, v) -> void:
	var st := state()
	st[k] = v
	WfSession.inspection = st
	WfSession.publish()

## The task's target: the Bow Shield panel fixture the ship's data picks for this inspection (EVA package `brow_inspection`), the same in
## either perspective. {} without it.
static func pick_target(pkg: Dictionary) -> Dictionary:
	if not pkg.has("brow_inspection"):
		return {}
	var site: Dictionary = pkg["brow_inspection"]
	return {"id": "BROW_FIX_%03d" % int(site["fixture"]), "label": "Bow Shield fixture %d" % int(site["fixture"]), "p": site["p"],
		"standoff": site["standoff"], "component": site["component"],
		"range_from_hatch_m": snappedf(WfEvaPkg.v(pkg["ship"]["route"]["hatch"]).distance_to(WfEvaPkg.v(site["standoff"])), 0.01)}

## Selected at the work station: the target and the time.
static func select(pkg: Dictionary) -> String:
	var t := pick_target(pkg)
	if t.is_empty():
		return "No inspection available: the EVA package is missing from this build."
	t["yard_scan"] = WfFirstShift.scan_seen(int(pkg["brow_inspection"]["fixture"]))
	WfSession.inspection = {"target": t}
	mark("select")
	return "INSPECTION SELECTED at ship time %s: %s, a visual check by the drone. Suit up in the suit room beside the EVA airlock, forward in the trunk." % [
		WfSession.clock_text(), known_as(t)]

## The target in words, with where the visitor has seen it before.
static func known_as(t: Dictionary) -> String:
	var scan := str(t.get("yard_scan", ""))
	return "%s, %s" % [t["label"], WfFirstShift.SEEN_AT_THE_YARD[scan]] if scan != "" else str(t["label"])

static func yard_record() -> String:
	return WfFirstShift.YARD_RECORD.get(target().get("yard_scan", ""), "")

static func target() -> Dictionary:
	return state().get("target", {})

static func result() -> Dictionary:
	return state().get("result", {})

## The walk's line of the task: what is next.
static func walk_goal(host) -> String:
	var t := target()
	var mv := "%s/%s" % [host.key("player.move_forward"), host.key("player.move_back")]
	match next_step():
		"suit" when WfFirstShift.under_way():
			return "First shift · %s: suit up in the suit room" % t.get("label", "")
		"suit":
			return "INSPECTION %s. Float forward along the trunk (%s) to the suit room beside the EVA airlock (yellow tag) and press %s: climb into a suit there." % [
				t.get("label", ""), mv, host.key("exc.use")]
		"exit":
			return "SUITED for the inspection. In the EVA airlock press %s to go on (the drone waits outside at the station)." % host.key("exc.use")
		"reenter", "handoff", "observe", "return", "recover":
			return "INSPECTION still outside: %s. Outside continues it." % LABELS[next_step()]
	return ""

static func walk_lines() -> Array:
	var out: Array = []
	if not selected():
		return out
	for s in STEPS:
		out.append("%s %s" % ["[x]" if done(s) else "[ ]", LABELS[s]])
	return out

static func rail_goal(ops) -> String:
	if done("exit") and ops.drone_station.waits_for_the_astronaut() and next_step() != "reenter":
		return ops.pkg["exit"]["hold"]
	match next_step():
		"handrail":
			return ops.pkg["first_flight"]["surface_goal"]
		"reenter":
			return ops.pkg["exit"]["hold"]
	return ""

## The pointer's mark outside: the handrail, the fixture while the drone is out for it, then the way back.
static func waypoint(ops) -> Dictionary:
	if not active() or not done("exit"):
		return {}
	var goal := rail_goal(ops)
	if goal != "":
		var h: Dictionary = ops.world.hold_by_id(goal)
		return {"p": h["p"], "label": "Handrail" if next_step() == "handrail" and not ops.drone_parked else "Hatch", "distance_m": absf(WfRailGrip.place_of(h) - ops.rail.place()) if ops.rail.on() else absf(h["p"].x - ops.suit.hold_anchor.x)
			if ops.suit.held else ops.suit.global_position.distance_to(h["p"])}
	if next_step() == "observe" and not ops.docked:
		var p := WfEvaPkg.v(target()["p"])
		return {"p": p, "label": str(target()["label"]), "distance_m": ops.drone.global_position.distance_to(p)}
	if next_step() == "recover" and ops.active == "drone":
		return {"p": ops.suit.global_position, "label": "Astronaut", "distance_m": ops.drone.global_position.distance_to(ops.suit.global_position)}
	return {}

## The exterior's card: the next step and the controls that do it.
static func card(ops) -> String:
	var t := target()
	var head := "INSPECTION %d/%d · %s\n" % [done_count(), STEPS.size(), t.get("label", "")]
	if ops.drone_station.waits_for_the_astronaut() and next_step() != "reenter":
		return head + ("Take the drone from its socket: %s." % ops.key("evaops.dock") if ops.drone_station.in_reach() and ops.suit.held
			else "The drone waits at the station beside the hatch. Go back there along the rail (%s)." % ops.key("evaops.go"))
	match next_step():
		"exit":
			return head + "Go out along the rail to the station: %s." % ops.key("evaops.go")
		"handrail":
			var there: String = ops.world.hold_by_id(rail_goal(ops))["label"]
			if not ops.suit.held:
				return head + "Fly to the rail and take hold (%s) at %s." % [ops.key("evaops.grab"), there]
			return head + "Go along the rail to %s: %s takes you there hand over hand, or move forward yourself." % [there, ops.key("evaops.go")]
		"handoff":
			if ops.active != "drone":
				return head + "Hand control to the drone: %s. You keep hold of the rail." % ops.key("evaops.drone")
			return head + "Release the drone from your back: %s." % ops.key("evaops.dock")
		"observe":
			if ops.active != "drone" or ops.docked:
				return head + "Take the drone (%s)%s." % [ops.key("evaops.drone"), " and release it (%s)" % ops.key("evaops.dock") if ops.docked else ""]
			if ops.dops.mode == WfDroneOps.Mode.TO_SITE:
				return head + "The drone flies behind the Bow Shield to the fixture%s. Your stick takes over, %s stops it." % [time_note(ops), ops.key("evaops.go")]
			if ops.inspects(t["id"]):
				return head + "The fixture is in view%s. Observe it: %s." % [": " + WfFirstShift.SEEN_AT_THE_YARD[t["yard_scan"]] if t.get("yard_scan", "") != "" else "", ops.key("evaops.interact")]
			return head + "Send the drone to the fixture (%s), or fly it there yourself: nose on it, within 2.5 m." % ops.key("evaops.go")
		"return":
			return head + "Observed. Take control back: %s." % ops.key("evaops.astronaut")
		"recover":
			if drone_was_put_back(ops):
				return head + "A restart put the drone back. Release it (%s) and let it dock by itself (%s)." % [ops.key("evaops.dock"), ops.key("evaops.dock")]
			if ops.dops.mode == WfDroneOps.Mode.RETURN_ASTRONAUT:
				return head + "The drone comes back and docks on your suit%s. Keep hold of the rail." % time_note(ops)
			return head + "Recover the drone: %s sends it back to dock on your suit." % ops.key("evaops.dock")
		"reenter":
			if ops.suit.held and ops.hold_id == ops.world.exit_hold["id"] and ops.airlock.open_behind():
				if ops.docked:
					return head + "At the station. Stow the drone in its socket: %s." % ops.key("evaops.dock")
				return head + ("Drone stowed. Back into the airlock along the rail: %s." % ops.key("evaops.go") if ops.drone_parked else "The drone flies to its socket.")
			if ops.suit.held and ops.hold_id == ops.world.exit_hold["id"]:
				return head + "At the hatch with the drone on your back. Go inside: %s." % ops.key("evaops.exit")
			return head + "Drone recovered. Go back along the rail to the hatch: %s." % ops.key("evaops.go")
	return head

static func sends_the_drone(ops) -> bool:
	return active() and next_step() == "observe" and not ops.docked and not ops.inspects(target().get("id", ""))

static func drone_was_put_back(ops) -> bool:
	return active() and next_step() == "recover" and ops.docked and not ops.docked_by_flight

static func time_note(ops) -> String:
	return " (time ×%d)" % int(ops.pkg["tour"]["fast_forward"]) if ops.tour.fast else ""

## The exterior opened: count the egress, bring suit and drone back to where they were left, mark the target for the eye.
static func on_exterior(ops) -> void:
	if not active():
		return
	if state().get("egress", false) and not ops.airlock.inside():
		mark("exit")
	var planned := pick_target(ops.pkg)
	if not done("observe") and not planned.is_empty() and planned["id"] != target().get("id", ""):
		set_flag("target", planned)
	var t := target()
	if t.is_empty():
		return
	ops.scenario.first_goal = ""
	ops.tour.guide_on = true
	if ops.start_kind != WfAirlockPassage.START:
		_restore(ops)
	var hung := ops.get_node_or_null(TAG) as Node
	if hung != null:
		hung.free()
	var tag := Label3D.new()
	tag.name = TAG
	tag.text = "INSPECT\n" + str(t["label"])
	tag.font_size = 40
	tag.pixel_size = 0.004
	tag.modulate = Color(1.0, 0.82, 0.35)
	tag.outline_size = 8
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position = WfEvaPkg.v(t["p"]) + ops.world.rail_up * 0.45
	tag.visibility_range_begin = WORDS_COVER_IT_WITHIN_M
	ops.add_child(tag)
	_count_control_back(ops)
	ops.say("INSPECTION: %s. Next: %s." % [known_as(t), LABELS[next_step()]])

static func _count_control_back(ops) -> void:
	if next_step() == "return" and ops.active == "suit":
		mark("return")

## Where suit and drone are and how much gas they have left, kept so that going inside or a reload does not dock the drone or refill it.
static func _remember(ops) -> void:
	var left := WfDroneStation.kept(ops)
	left["hold"] = ops.hold_id if ops.suit.held else ""
	set_flag("outside", left)

static func _restore(ops) -> void:
	var was: Dictionary = state().get("outside", {})
	if was.is_empty():
		ops.rail.settle_at_the_anchor()
		return
	WfDroneStation.give_back(ops, was)
	if str(was["hold"]).begins_with("ANC_"):
		ops.hold_id = str(was["hold"])
	ops.rail.settle_at_the_anchor()
	WfDroneStation.place_as_left(ops, was)

## Every physics step outside: the control changes and the docking are counted when they happen.
static func step_exterior(ops) -> void:
	if active() and next_step() == "exit" and ops.airlock.open_behind() and ops.suit.held and ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0:
		mark("exit")
	if not active() or not done("exit"):
		return
	if fposmod(ops.t_sim, REMEMBER_EVERY_S) < ops.get_physics_process_delta_time():
		_remember(ops)
	match next_step():
		"handrail":
			if ops.suit.held and ops.hold_id == rail_goal(ops) and ops.rail.moving == 0 and not ops.drone_parked:
				mark("handrail")
				ops.say("You hold the rail at %s. Hand control to the drone (%s)." % [ops.world.hold_by_id(ops.hold_id)["label"], ops.key("evaops.drone")])
		"handoff":
			if ops.active == "drone" and not ops.docked:
				mark("handoff", {"drone_gas_kg_at_release": snappedf(ops.drone_gas.usable(), 0.0001)})
		"return":
			_count_control_back(ops)
		"recover":
			if ops.docked and ops.docked_by_flight:
				var g0 := float(state().get("drone_gas_kg_at_release", ops.drone_gas.usable()))
				mark("recover", {"drone_gas_used_kg": snappedf(maxf(0.0, g0 - ops.drone_gas.usable()), 0.0001)})
				if WfAssignments.running("fixture"):
					WfAssignments.finish_outside(seen())
				else:
					ops.say("Drone recovered and docked on your suit. Go back along the rail to the hatch (%s)." % ops.key("evaops.go"))

## The drone's Use: true when it was this task's observation (or a refusal for another fixture).
static func drone_observe(ops, h: Dictionary) -> bool:
	if not active() or next_step() != "observe":
		return false
	var t := target()
	if h.get("id", "") != t.get("id", ""):
		ops.say("That is %s; the selected inspection is %s (yellow tag)." % [h.get("label", ""), t.get("label", "")], false)
		return true
	var f: Transform3D = ops.drone_frame()
	var p: Vector3 = h["p"]
	var comp := WfSession.part_at(p, str(t["component"]))
	if comp.is_empty():
		comp = WfSession.part_at(p)
	var res := {"target": t["id"], "label": t["label"], "component_id": comp.get("id", ""), "component_node": comp.get("node", ""),
		"component_assembly": comp.get("assembly", ""), "range_m": snappedf(f.origin.distance_to(p), 0.01),
		"off_nose_deg": snappedf(rad_to_deg((-f.basis.orthonormalized().z).angle_to((p - f.origin).normalized())), 0.1),
		"clock_s": snappedf(WfSession.clock_s, 0.01), "ship_time": WfSession.clock_text(),
		"finding": "fixture and the panel behind it in view, no visible damage (visual check; no load test)"}
	mark("observe", {"result": res})
	var seen: String = "no visible damage (visual check, no load test). " + yard_record() if yard_record() != "" else "%.2f m away (%s): %s." % [res["range_m"], res["component_id"], res["finding"]]
	ops.say("OBSERVED %s: %s Take control back (%s)." % [t["label"], seen, ops.key("evaops.astronaut")])
	return true

## Inside pressed outside: the re-entry counts when the drone is recovered and the astronaut holds the hatch.
static func on_exterior_exit(ops) -> void:
	if not active() or not done("exit"):
		return
	var at_the_hatch: bool = ops.docked and ops.suit.held and ops.hold_id == ops.world.exit_hold["id"]
	var ready: bool = next_step() == "reenter" and (at_the_hatch or ops.airlock.inside() and ops.drone_parked)
	_remember(ops)
	set_flag("reentering", ready)

static func seen() -> String:
	return "%s shows no damage from %.1f m away. The drone is back on your suit and used %d g of nitrogen." % [result()["label"], result()["range_m"],
		roundi(float(state()["drone_gas_used_kg"]) * 1000.0)]

static func wants_hatch() -> bool:
	return active() and state().get("egress", false)

## The walk opens at the EVA airlock when the visitor comes back in from this task.
static func wants_airlock() -> bool:
	return selected() and state().get("egress", false) and (state().get("reentering", false) or active())

## The walk opened at the airlock after the exterior: the re-entry counts if it was ready, then the suit comes off.
static func on_interior() -> void:
	if state().get("egress", false) and state().get("reentering", false) and mark("reenter"):
		set_flag("egress", false)

static func back_inside_line() -> String:
	if complete():
		var r := result()
		return "BACK INSIDE at ship time %s, suit off. Logged: %s, %s. The yellow marker leads %s." % [WfSession.clock_text(), r.get("label", ""), r.get("finding", ""),
			"to the helm: take the ship out" if WfFirstShift.under_way() else "down to ring A, where the systems engineer works"]
	return "Inside, still suited: the inspection is open (%s). Outside continues it." % LABELS[next_step()]

## The work station's line for a logged inspection.
static func station_text() -> String:
	var r := result()
	if r.is_empty():
		return ""
	var st: Dictionary = state().get("steps", {})
	return " INSPECTION LOG: %s (%s) observed by drone at %s, range %.2f m: %s. Out %s, back in %s." % [r.get("label", ""), r.get("component_id", ""),
		r.get("ship_time", ""), float(r.get("range_m", 0.0)), r.get("finding", ""), _t(st.get("exit", 0.0)), _t(st.get("reenter", 0.0)) if st.has("reenter") else "(still outside)"]

static func _t(s) -> String:
	var i := int(s)
	return "%02d:%02d:%02d" % [i / 3600, (i / 60) % 60, i % 60]

static func record() -> Dictionary:
	return {"steps": state().get("steps", {}), "next": next_step(), "target": target().get("id", ""), "result": result()}
