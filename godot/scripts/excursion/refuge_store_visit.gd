class_name WfRefugeStoreVisit
extends Node3D
## From the trunk into the storm refuge and the storeroom and back (#452, WfRefugeStorePlan). Weightless the visitor floats in hand over hand;
## with the drive on the aft wall is the floor and the trunk ladder leads to both ports. Each way is a loop: on or back, it ends in the trunk.
## The storeroom's leaf turns as it is built and waits while a body is in its swing. Presentation only.

const LADDER := "SPINE_LADDER"
const ROOMS := {"REFUGE": "refuge", "STORE": "store"}
const TITLES := {"REFUGE": "Refuge", "STORE": "Storeroom"}
const COLORS := {"REFUGE": Color(1.0, 0.74, 0.30), "STORE": Color(0.80, 0.86, 0.90)}
const HATCH := "Storeroom_Hatch"
const BODY_HEIGHT_M := 1.0
const REACH_S := 1.2
const WORKS_THE_HATCH_WITHIN_M := 2.1
const SEES_WITHIN_M := 12.0
const BEGINS_BEFORE_THE_REFUGE_M := 0.9
const DRIVE_MODE := "LOW_THRUST"
const LADDER_GAZE_TILT := 0.45

var host: WfExcursion
var hatch_wanted_open := false
var storm: WfStormInside = null
var _sees_outside_m := 0.0

static func of(host_: WfExcursion, by_name: Dictionary) -> WfRefugeStoreVisit:
	return WfRefugeStoreVisit.new(host_, by_name) if WfRefugeStorePlan.on() and not WfExcursion.training_requested() else null

func _init(p_host: WfExcursion, by_name: Dictionary) -> void:
	host = p_host
	name = "RefugeStoreVisit"
	_hang_the_leaf(by_name)
	lay_the_ways(false)
	for line_id in ROOMS:
		_mark_the_port(line_id)
	storm = WfStormInside.of(host)
	if storm != null:
		add_child(storm)

func lay_the_ways(under_thrust_now: bool) -> void:
	var dt := 1.0 / Engine.physics_ticks_per_second
	host.lines[LADDER] = WfRefugeStoreWay.of(LADDER, WfRefugeStorePlan.plan()["ladder"], dt)
	for line_id in ROOMS:
		var way := WfRefugeStoreWay.of(line_id, WfRefugeStorePlan.way(ROOMS[line_id], under_thrust_now), dt)
		host.lines[line_id] = way
		var rail: WfLine = host.lines[LADDER if under_thrust_now else "BOARD"]
		rail.marks[line_id] = rail.nearest_s(way.p[0])

## Where the walk begins when a start switch asks for it.
func begin() -> void:
	if WfTrial.on(WfRefugeStorePlan.STARTS_UNDER_THRUST):
		start_under_thrust()
	elif WfTrial.on(WfRefugeStorePlan.STARTS_BESIDE_THEM):
		host._trunk_at("BOARD", float(host.lines["BOARD"].marks["REFUGE"]) + BEGINS_BEFORE_THE_REFUGE_M)

func start_under_thrust(mode := DRIVE_MODE) -> void:
	lay_the_ways(true)
	host._trunk_at(LADDER, 0.0, mode)

func under_thrust() -> bool:
	return host.ctl != null and host.ctl.drive_on

func _home() -> String:
	return LADDER if under_thrust() else "BOARD"

# ---- the ports and the leaf ------------------------------------------------------------------------------------------------------------------

## The package has the leaf shut; its hinge joins the walk's closures, which count from the open pose.
func _hang_the_leaf(by_name: Dictionary) -> void:
	var leaf: Dictionary = WfRefugeStorePlan.room("store")["leaf"]
	var hinge := Node3D.new()
	hinge.name = HATCH + "_Pivot"
	hinge.position = WfLine.g(leaf["hinge_m"])
	host.frames["STATIONARY"]["node"].add_child(hinge)
	var opens := deg_to_rad(float(leaf["opens_deg"]))
	var axis := WfLine.g(leaf["axis"]).normalized()
	for record in host.manifest["nodes"]:
		if record["source_name"] == leaf["source_name"] and by_name.has(record["node"]):
			by_name[record["node"]].reparent(hinge, true)
	for part: Node3D in hinge.get_children():
		part.transform = Transform3D(Basis(axis, opens)) * part.transform
	host.closures[HATCH] = {"node": hinge, "binding": {"kind": "turn", "closed_angle_rad": -opens}, "axis": axis, "base": hinge.position, "value": 0.0, "target": 0.0}

func _mark_the_port(line_id: String) -> void:
	var port: Dictionary = WfRefugeStorePlan.room(ROOMS[line_id])["port"]
	var middle := WfRefugeStorePlan.middle_of_the_port(ROOMS[line_id])
	var out := WfRefugeStorePlan.outward(ROOMS[line_id])
	var across := Vector3.RIGHT.cross(out)
	var wall_m := float(host.stages["trunk"]["clear_radius_m"]) - 0.015
	var r := float(port["clear_radius_m"])
	var rim := []
	for i in 48:
		var a := TAU * i / 48.0
		var side := r * sin(a)
		rim.append(middle + Vector3.RIGHT * r * cos(a) + across * side + out * sqrt(wall_m * wall_m - side * side))
	var band := MeshInstance3D.new()
	band.mesh = WfShipMap.tube_mesh(rim, 0.022, true)
	band.material_override = host._sign_material(COLORS[line_id])
	add_child(band)
	var tag := Label3D.new()
	tag.text = TITLES[line_id]
	tag.font_size = 48
	tag.pixel_size = 0.0018
	tag.outline_size = 12
	tag.modulate = COLORS[line_id]
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position = middle + out * wall_m * 0.8
	tag.add_to_group(WfExcursion.SIGN_GROUP)
	add_child(tag)

func _physics_process(_dt: float) -> void:
	if host.ctl == null:
		return
	var leaf: Dictionary = host.closures[HATCH]
	leaf["target"] = float(hatch_wanted_open) if _leaf_can_turn() else leaf["value"]

func _leaf_can_turn() -> bool:
	return not _on("STORE") or (host.line as WfRefugeStoreWay).is_clear_of_the_leaf(host.ls)

## How far the body may go along its way, either way: the loop passes the hatch twice, and while the leaf turns its whole swing stays free.
func free_stretch() -> Array:
	if storm != null and storm.holds_the_visitor():
		return storm.free_stretch()
	var free := [0.0, host.line.length()]
	if storeroom_is_open() or not _on("STORE"):
		return free
	var turning: bool = host.closures[HATCH]["value"] > 0.0
	for shut: Array in (host.line as WfRefugeStoreWay).swings() if turning else WfRefugeStorePlan.hatch_stops_m(under_thrust()):
		if host.ls < (shut[0] + shut[1]) * 0.5:
			free[1] = minf(free[1], shut[0])
		else:
			free[0] = maxf(free[0], shut[1])
	return free

func _process(_dt: float) -> void:
	if host.camera == null:
		return
	if _sees_outside_m == 0.0:
		_sees_outside_m = host.camera.far
	if in_a_room():
		host.camera.far = SEES_WITHIN_M
	elif on_the_way():
		host.camera.far = _sees_outside_m
	if under_thrust() and host.tour != null:
		host.tour.guide_on = false

# ---- where the visitor is ---------------------------------------------------------------------------------------------------------------------

func _on(line_id: String) -> bool:
	return host.move == "LINE" and host.line.id == line_id

func has_line(line_id: String) -> bool:
	return line_id == LADDER or ROOMS.has(line_id)

func on_the_way() -> bool:
	return host.move == "LINE" and has_line(host.line.id)

func in_a_room() -> bool:
	return on_the_way() and (host.line as WfRefugeStoreWay).phase_at(host.ls) == "room"

func place() -> String:
	return ROOMS[host.line.id] if in_a_room() else "trunk"

## The place on the trunk's rail that leads back here; the visit itself is not kept.
func rail_s() -> float:
	return float(host.lines["BOARD"].marks.get(host.line.id, 0.0))

## The walk's own single stop before a hatch does not serve a way that passes it twice: free_stretch() holds the body instead.
func hatch_open() -> bool:
	return true

func storeroom_is_open() -> bool:
	return host.closures[HATCH]["value"] >= 0.999 and hatch_wanted_open

func port_in_reach() -> String:
	if not _on(_home()) or host.branch_to >= 0.0 or host.ctl.busy():
		return ""
	for line_id in ROOMS:
		if absf(host.ls - float(host.line.marks[line_id])) < REACH_S:
			return line_id
	return ""

func hatch_in_reach() -> bool:
	return _on("STORE") and in_a_room() and _leaf_can_turn() \
		and host.actor.global_position.distance_to(WfRefugeStorePlan.middle_of_the_port("store") + WfRefugeStorePlan.outward("store") * _leaf_r_m()) < WORKS_THE_HATCH_WITHIN_M

func _leaf_r_m() -> float:
	var hinge: Array = WfRefugeStorePlan.room("store")["leaf"]["hinge_m"]
	return WfLine.g(hinge).dot(WfRefugeStorePlan.outward("store"))

## Where the eyes look on the way; going back round a room they look the way the body goes.
func gaze() -> Vector3:
	var way := host.line as WfRefugeStoreWay
	var ahead := way.gaze_at(host.ls)
	if way.id == LADDER:
		return ahead + Vector3.RIGHT * LADDER_GAZE_TILT * signf(host.lv)
	return -ahead if host.lv < 0.0 and in_a_room() else ahead

# ---- what the visitor does --------------------------------------------------------------------------------------------------------------------

func use() -> String:
	if storm != null and storm.use_label() != "":
		return storm.use()
	var port := port_in_reach()
	if port != "":
		if port == "STORE":
			hatch_wanted_open = true
		host.branch_line = port
		host.branch_to = float(host.line.marks[port])
		return "branch " + port
	if hatch_in_reach():
		hatch_wanted_open = not hatch_wanted_open
		return "open the hatch" if hatch_wanted_open else "shut the hatch"
	return ""

func use_label() -> String:
	if storm != null and storm.use_label() != "":
		return storm.use_label()
	var port := port_in_reach()
	if port != "":
		return "Use · into the %s" % TITLES[port].to_lower()
	if hatch_in_reach():
		return "Use · %s the hatch" % ("shut" if hatch_wanted_open else "open")
	return ""

## The ways' own ends; true where the line is this visit's.
func changes_line(cmd: float) -> bool:
	if not on_the_way():
		return false
	if _on(LADDER):
		if host.branch_to >= 0.0 and absf(host.ls - host.branch_to) < 1e-6 and absf(host.lv) < 1e-9:
			var into := host.branch_line
			host.branch_to = -1.0
			host.branch_line = "ACCESS_B"
			host.enter_line(into, 0.0)
		return true
	if host.ls <= 1e-6 and cmd < 0.0 or host.ls >= host.line.length() - 1e-6 and cmd > 0.0:
		var from := host.line.id
		if from == "STORE":
			hatch_wanted_open = false
		host.enter_line(_home(), float(host.lines[_home()].marks[from]))
	return true

# ---- words -----------------------------------------------------------------------------------------------------------------------------------

func on_the_rail_to_it() -> String:
	return "Into the %s." % TITLES[host.branch_line].to_lower() if ROOMS.has(host.branch_line) else ""

func goal_text() -> String:
	return "The engines push: the floor is toward the stern" if under_thrust() else ""

func step_text() -> String:
	if storm != null and storm.step_text() != "":
		return storm.step_text()
	var on := host.key("player.move_forward")
	if _on(LADDER):
		return _ladder_step(on)
	if _on("STORE") and not storeroom_is_open():
		if hatch_wanted_open:
			return "The storeroom's hatch is opening."
		return "The hatch is shut. Press %s: open it." % host.key("exc.use") if hatch_in_reach() else "The hatch is shut."
	if in_a_room():
		return "Hold %s: %s and out again." % [on, "walk round" if under_thrust() else "pull yourself round"]
	return "Hold %s: %s." % [on, "climb on, head first through the port" if under_thrust() else "float on, head first through the port"]

func _ladder_step(on: String) -> String:
	var port := port_in_reach()
	if port != "":
		return "Press %s: into the %s." % [host.key("exc.use"), TITLES[port].to_lower()]
	return "Hold %s: climb to the next port." % on
