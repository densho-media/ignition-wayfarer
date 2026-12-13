class_name WfInspection
extends RefCounted
## WF-7 (#91): one inspection task carried by the ship session across the walk and the spacewalk. A worker selects it at the trunk work
## station, suits up at the trunk's EVA airlock connector, goes outside, hands control to the drone, observes the selected component with
## the drone's sensor, takes control back, recovers the drone onto the suit and re-enters. Every step is stamped with the session clock
## and the result is kept in the session (WfSession.inspection, the page's sessionStorage), so it survives perspective switches and a
## reload. Presentation and task state only: the motion is the walk's and EVA Operations' own physics, the target comes from the EVA
## package (data/simulations/wf_eva_ops.json), its component ID from the exported ship's manifest. SIMULATION_ONLY: FLIGHT_EVA is HOLD
## (45 O-07); the suit-up point and the task are PROTOTYPE, the finding is a visual check, never a load test.

const STEPS := ["select", "suit", "exit", "handoff", "observe", "return", "recover", "reenter"]
const LABELS := {"select": "select the inspection at the work station", "suit": "suit up at the EVA airlock", "exit": "go outside",
	"handoff": "hand control to the drone", "observe": "observe the component with the drone", "return": "take control back",
	"recover": "recover the drone onto the suit", "reenter": "re-enter at the airlock"}
const AIRLOCK_OPENING := "Crew_Connector_Airlock_EVA"   # the trunk's EVA airlock connector (rig dynamics.stages.trunk.openings)
const AIRLOCK_REACH_X_M := 3.5      # PROTOTYPE: the suit rack is worked from the trunk node, within this distance along the trunk
const STANDOFF_M := 1.6             # the drone observes from the protected aft side, this far aft of the fixture (eva_check's stand-off)
const COMPONENT_PREFIX := "Brow_Panel_Fixtures"   # the exported fixture sets on the Brow's aft face (manifest component IDs)
const PATH_CLEAR_M := 0.6           # the straight drone leg from the hatch must pass the Brow truss members by this much

static func state() -> Dictionary:
	return WfSession.inspection

static func done(step: String) -> bool:
	return (state().get("steps", {}) as Dictionary).has(step)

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

## The task's target: the Brow panel fixture nearest the EVA hatch whose straight drone leg from the hatch to its aft stand-off clears
## the Brow truss. Pure geometry from the EVA package, the same answer in either perspective. {} without a package.
static func pick_target(pkg: Dictionary) -> Dictionary:
	if pkg.is_empty():
		return {}
	var hatch := WfEvaPkg.v(pkg["ship"]["route"]["holds"]["airlock"]["p"])
	var sh: Dictionary = pkg["ship"]["shield"]
	var r_m := float(sh.get("truss_member_radius_m", 0.2))
	var best := {}
	var bd := INF
	for i in sh["fixtures"].size():
		var p := WfEvaPkg.v(sh["fixtures"][i])
		var stand := p - Vector3.RIGHT * STANDOFF_M
		var d := hatch.distance_to(stand)
		if d >= bd:
			continue
		var clear := true
		for seg in sh["truss_segments"]:
			var a := WfEvaPkg.v(seg[0])
			var b := WfEvaPkg.v(seg[1])
			var cp := Geometry3D.get_closest_points_between_segments(hatch, stand, a, b)
			if (cp[0] as Vector3).distance_to(cp[1]) < r_m + PATH_CLEAR_M:
				clear = false
				break
		if clear:
			bd = d
			best = {"id": "BROW_FIX_%03d" % i, "label": "Bow Shield panel fixture %d (aft face)" % i, "p": [p.x, p.y, p.z],
				"standoff": [stand.x, stand.y, stand.z], "range_from_hatch_m": snappedf(d, 0.01)}
	return best

## Selected at the work station: the target and the time.
static func select(pkg: Dictionary) -> String:
	var t := pick_target(pkg)
	if t.is_empty():
		return "No inspection available: the EVA package is missing from this build."
	WfSession.inspection = {"target": t}
	mark("select")
	return "INSPECTION SELECTED at ship time %s: %s, visual check by the drone from the aft side (the Bow Shield is serviced only from aft). Suit up at the EVA airlock at the forward end of the trunk." % [
		WfSession.clock_text(), t["label"]]

static func target() -> Dictionary:
	return state().get("target", {})

static func result() -> Dictionary:
	return state().get("result", {})

## The walk's line of the task: what is next.
static func walk_goal(host) -> String:
	var t := target()
	var mv := "%s/%s" % [host.key("player.move_forward"), host.key("player.move_back")]
	match next_step():
		"suit":
			return "INSPECTION %s. Float forward along the trunk (%s) to the EVA airlock at its forward end (yellow tag), stop holding the rail and press %s to suit up." % [
				t.get("label", ""), mv, host.key("exc.use")]
		"exit":
			return "SUITED. At the EVA airlock press %s to go outside (the drone rides docked on your back)." % host.key("exc.use")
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

## The exterior's card: the next step, the target's range from the drone and the controls that do it.
static func card(ops) -> String:
	var t := target()
	var tp := WfEvaPkg.v(t.get("p", [0, 0, 0]))
	var head := "INSPECTION %d/%d · %s · ship time %s\n" % [(state().get("steps", {}) as Dictionary).size(), STEPS.size(), t.get("label", ""), WfSession.clock_text()]
	match next_step():
		"handoff":
			return head + "Hand control to the drone (%s), then release it from your back (%s). You stay holding the hatch." % [ops.key("evaops.drone"), ops.key("evaops.dock")]
		"observe":
			if ops.active != "drone" or ops.docked:
				return head + "Take the drone (%s), release it (%s) and fly it to the yellow-tagged fixture." % [ops.key("evaops.drone"), ops.key("evaops.dock")]
			var d: float = ops.drone.global_position.distance_to(tp)
			return head + "Fly the drone to the fixture's aft side (yellow tag, %.1f m away), nose toward it within 2.5 m, then %s to observe." % [d, ops.key("evaops.interact")]
		"return":
			return head + "Observed. Take control back: %s." % ops.key("evaops.astronaut")
		"recover":
			return head + "Recover the drone: %s sends it back to dock on your suit." % ops.key("evaops.dock")
		"reenter":
			return head + "Drone recovered. Holding the hatch, go back inside: %s." % ops.key("evaops.exit")
	return head

## The exterior opened: count the egress, mark the target for the eye.
static func on_exterior(ops) -> void:
	if not active():
		return
	if state().get("egress", false):
		mark("exit")
	var t := target()
	if t.is_empty():
		return
	var tag := Label3D.new()
	tag.text = "INSPECT\n" + str(t["label"])
	tag.font_size = 40
	tag.pixel_size = 0.004
	tag.modulate = Color(1.0, 0.82, 0.35)
	tag.outline_size = 8
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.no_depth_test = true
	tag.position = WfEvaPkg.v(t["p"]) - Vector3.RIGHT * 0.4
	ops.add_child(tag)
	ops.say("INSPECTION %s: hand control to the drone (%s) and release it (%s). Ship time %s." % [t["label"], ops.key("evaops.drone"),
		ops.key("evaops.dock"), WfSession.clock_text()])

## Every physics step outside: the control changes and the docking are counted when they happen.
static func step_exterior(ops) -> void:
	if not active() or not done("exit"):
		return
	match next_step():
		"handoff":
			if ops.active == "drone" and not ops.docked:
				mark("handoff", {"drone_gas_kg_at_release": snappedf(ops.drone_gas.usable(), 0.0001)})
		"return":
			if ops.active == "suit":
				mark("return")
		"recover":
			if ops.docked:
				var g0 := float(state().get("drone_gas_kg_at_release", ops.drone_gas.usable()))
				mark("recover", {"drone_gas_used_kg": snappedf(g0 - ops.drone_gas.usable(), 0.0001)})
				ops.say("Drone recovered and docked on your suit. Holding the hatch, go back inside (%s)." % ops.key("evaops.exit"))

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
	var comp := WfSession.part_at(p, COMPONENT_PREFIX)
	if comp.is_empty():
		comp = WfSession.part_at(p)
	var res := {"target": t["id"], "label": t["label"], "component_id": comp.get("id", ""), "component_node": comp.get("node", ""),
		"component_assembly": comp.get("assembly", ""), "range_m": snappedf(f.origin.distance_to(p), 0.01),
		"off_nose_deg": snappedf(rad_to_deg((-f.basis.orthonormalized().z).angle_to((p - f.origin).normalized())), 0.1),
		"clock_s": snappedf(WfSession.clock_s, 0.01), "ship_time": WfSession.clock_text(),
		"finding": "post and target flange in view, no visible damage (visual check from the aft side; no load test)"}
	mark("observe", {"result": res})
	ops.say("OBSERVED %s at %.2f m (%s): %s. Take control back (%s)." % [t["label"], res["range_m"], res["component_id"], res["finding"], ops.key("evaops.astronaut")])
	return true

## Inside pressed outside: the re-entry counts when the drone is recovered and the astronaut holds the hatch.
static func on_exterior_exit(ops) -> void:
	if not active() or not done("exit"):
		return
	var ready: bool = next_step() == "reenter" and ops.docked and ops.suit.held and ops.hold_id == "HOLD_AIRLOCK"
	set_flag("reentering", ready)

static func wants_hatch() -> bool:
	return active() and state().get("egress", false)

## The walk opens at the EVA airlock when the visitor comes back in from this task.
static func wants_airlock() -> bool:
	return selected() and state().get("egress", false) and (state().get("reentering", false) or active())

## The walk opened at the airlock after the exterior: the re-entry counts if it was ready, then the suit comes off.
static func on_interior(host) -> void:
	if not selected() or not state().get("egress", false):
		return
	if state().get("reentering", false) and mark("reenter"):
		set_flag("egress", false)
		var r := result()
		host.say("BACK INSIDE at ship time %s, suit off. Inspection logged: %s %s, %s. The work station keeps the record." % [WfSession.clock_text(),
			r.get("label", ""), r.get("component_id", ""), r.get("finding", "")])
	elif active():
		host.say("Inside, still suited: the inspection is open (%s). Outside continues it." % LABELS[next_step()])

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
