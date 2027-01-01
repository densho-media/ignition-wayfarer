class_name WfBaysCheck
extends RefCounted
## Every opened ring bay on both rings (-- --check-bays): in from the corridor on foot, against its far wall and side walls, its name on the
## map, and out; then the rings stop: a front waits for the visitor inside, latches behind them and blocks the way. Prints WF_GODOT_BAYS.

const LEG_S := 20.0
const STEPS_IN_S := 4.0
const PUSH_TICKS := 90
const PUSH_REACH_M := 0.12
const SMOOTH_M := 0.10
const JUST_INSIDE_M := 0.20
const ACROSS_THE_BAY := [0.5, 0.3, 0.7, 0.15, 0.85]
const RINGS_STOP_S := 60.0
const BESIDE_THE_BAY_M := 4.0
const CREW_LEAVES_WITHIN_S := 6.0

var h: WfExcursion
var fails: Array = []
var notes := {"entered": [], "from_the_corridor": []}
var _way_in_rad := 0.0
var _rooms_served_from_the_corridor := []

func run(host: WfExcursion) -> void:
	h = host
	await _ticks(20)
	for ring in ["RING_A", "RING_B"]:
		var line: WfLine = h.lines["ACCESS_" + ring.right(1)]
		h.enter_line(line.id, line.length())
		h.enter_walk(ring)
		for bay in h.bay_fronts.bays.filter(func(b): return b["ring"] == WfFrames.ring_index(ring)):
			await _visit(bay)
			await _named_beside(bay)
		await _map_names(ring)
	if h.bay_fronts.bays.is_empty():
		fails.append("no bay is open")
	else:
		await _latch(h.bay_fronts.bays[-1])
	print("WF_GODOT_BAYS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _visit(bay: Dictionary) -> void:
	var walls: Array = bay["rec"]["u_m"]
	if not await _walk_in(bay):
		if _serves_from_the_corridor(bay):
			notes["from_the_corridor"].append("%s %s" % [bay["id"], bay["name"]])
			return
		fails.append("%s cannot be walked into; the visitor stands at %s" % [bay["id"], _place(bay)])
		return
	notes["entered"].append("%s %s" % [bay["id"], bay["name"]])
	for way: Vector3 in [Vector3.RIGHT, _round_the_ring(), -_round_the_ring()]:
		h.walk_override = way
		await _ticks(PUSH_TICKS)
		h.walk_override = Vector3.INF
		await _ticks(10)
		var at := _place(bay)
		if at.x > float(walls[1]) - WfExcursion.WALK_RADIUS_M + PUSH_REACH_M:
			fails.append("%s: the visitor went through its far wall to u %.2f" % [bay["id"], at.x])
		if not _on_the_deck():
			fails.append("%s: the visitor left the deck pushing %s" % [bay["id"], way])
		if h.bay_fronts.here().is_empty() and at.x > float(walls[0]):
			fails.append("%s: the visitor went through a side wall to %s" % [bay["id"], at])
			return
	await _walk_to(_at(bay, _just_inside_u(bay), _way_in_rad), 0.15)
	if not await _walk_to(_at(bay, _lane_u(), _way_in_rad), 0.2):
		fails.append("%s: no way out again" % bay["id"])
	if h.max_jump > SMOOTH_M:
		fails.append("%s: the body jumped %.2f m, %s" % [bay["id"], h.max_jump, h.max_jump_at])

## A furnished room may fill its bay up to the front in the middle, so the way in is where the furniture leaves one.
func _walk_in(bay: Dictionary) -> bool:
	var t: Array = bay["rec"]["t_rad"]
	for share: float in ACROSS_THE_BAY:
		var beside := lerpf(float(t[0]), float(t[1]), share)
		await _stand_beside(bay, beside)
		await _walk_to(_at(bay, _just_inside_u(bay), beside), 0.15, STEPS_IN_S)
		if h.bay_fronts.here().get("id", "") == bay["id"]:
			_way_in_rad = beside
			return true
	return false

## A cupboard fills its bay up to the front: its panel answers a visitor in the corridor, one panel for all the bays of a room.
func _serves_from_the_corridor(bay: Dictionary) -> bool:
	var i := h._learning_in_reach()
	if i >= 0 and h.learning.is_machine(i) and h.bay_fronts.beside() == bay:
		_rooms_served_from_the_corridor.append(bay["map_name"])
	return bay["map_name"] in _rooms_served_from_the_corridor

func _map_names(ring: String) -> void:
	var expected := {}
	for bay in h.bay_fronts.bays:
		if bay["ring"] == WfFrames.ring_index(ring):
			expected[bay["map_name"]] = true
	var named := WfShipPlaces.all().filter(func(place): return str(place["id"]).begins_with("BAY_") and place["zone"] == ring).map(func(place): return place["title"])
	notes["map_" + ring] = named
	if named.is_empty() or named.any(func(room): return not expected.has(room)) or not expected.keys().all(func(room): return room in named):
		fails.append("the map names %s on %s, which are not %s" % [named, ring, expected.keys()])

func _named_beside(bay: Dictionary) -> void:
	var place := WfShipPlaces.by_id("BAY_" + str(bay["id"]))
	if not place.is_empty() and h.actor.global_position.distance_to(place["p"]) > BESIDE_THE_BAY_M:
		fails.append("the map shows %s %.1f m from where the visitor stands in front of it" % [bay["id"], h.actor.global_position.distance_to(place["p"])])

func _latch(bay: Dictionary) -> void:
	var t: Array = bay["rec"]["t_rad"]
	var middle := (float(t[0]) + float(t[1])) * 0.5
	await _walk_in(bay)
	if h.ctl.mode != "COAST" or h.ctl.request("DOCKED").get("refused", false):
		fails.append("the rings cannot be stopped from %s" % h.ctl.mode)
		return
	await _ticks(int((WfBayFronts.TRAVEL_S + 0.5) * Engine.physics_ticks_per_second))
	if bay["shut"] != 0.0:
		fails.append("the front came down on the visitor in %s" % bay["id"])
	var still_open := func(): return h.bay_fronts.bays.filter(func(b): return b != bay and b["shut"] < WfBayFronts.LATCHED)
	await _until(func(): return still_open.call().is_empty(), CREW_LEAVES_WITHIN_S)
	var others: Array = still_open.call()
	if not others.is_empty():
		fails.append("fronts still open while the rings stop: %s" % str(others.map(func(b): return b["id"])))
	await _walk_to(_at(bay, _lane_u(), middle), 0.2)
	await _until(h.bay_fronts.all_latched, WfBayFronts.TRAVEL_S + 1.0)
	if not h.bay_fronts.all_latched():
		fails.append("the front does not latch behind the visitor")
	h.walk_override = Vector3.RIGHT
	await _ticks(PUSH_TICKS)
	h.walk_override = Vector3.INF
	notes["against_the_front_u_m"] = snappedf(_place(bay).x, 0.01)
	if not h.bay_fronts.here().is_empty():
		fails.append("the visitor went through the latched front")
	var trunk: WfLine = h.lines["BOARD"]
	h.enter_line("BOARD", float(trunk.marks["HELM"]) + 0.8)
	h.cmd_override = 0.0
	await _until(func(): return h.ctl.spin_frac == 0.0, RINGS_STOP_S)
	await _ticks(int((WfBayFronts.TRAVEL_S + 0.5) * Engine.physics_ticks_per_second))
	notes["rings_after"] = h.ctl.ring_state
	if h.ctl.spin_frac != 0.0 or not h.bay_fronts.all_latched():
		fails.append("the rings stand still with an open bay")

func _stand_beside(bay: Dictionary, t_rad: float) -> void:
	var at := _at(bay, _lane_u(), t_rad)
	var up := (Vector3(at.x, 0, 0) - at).normalized()
	h.actor.global_transform = Transform3D(Basis(up.cross(Vector3.RIGHT), up, Vector3.RIGHT).orthonormalized(), at)
	h.actor.linear_velocity = Vector3.ZERO
	await _ticks(30)
	h.max_jump = 0.0

func _circuit(bay: Dictionary) -> Dictionary:
	return h.stages["circuit"]["RING_" + "AB"[bay["ring"]]]

func _lane_u() -> float:
	var corridor: Array = h.stages["circuit"]["RING_A"]["segments"].filter(func(q): return q["kind"] == "corridor" and not q.has("room"))
	return (float(corridor[0]["u_m"][0]) + float(corridor[0]["u_m"][1])) * 0.5

func _just_inside_u(bay: Dictionary) -> float:
	return float(bay["rec"]["u_m"][0]) + JUST_INSIDE_M

func _at(bay: Dictionary, u: float, t: float) -> Vector3:
	var angle := t + float(_circuit(bay)["phase_rad"])
	var r := float(_circuit(bay)["floor_radius_m"]) - 0.9
	return Vector3(float(_circuit(bay)["centre_x_m"]) + u, r * sin(angle), -r * cos(angle))

func _place(bay: Dictionary) -> Vector2:
	var p := h.actor.global_position
	return Vector2(p.x - float(_circuit(bay)["centre_x_m"]), rad_to_deg(angle_difference(float(_circuit(bay)["phase_rad"]), atan2(p.y, -p.z))))

func _round_the_ring() -> Vector3:
	return h.actor.up_now.cross(Vector3.RIGHT).normalized()

func _on_the_deck() -> bool:
	var p := h.actor.global_position
	var r := Vector2(p.y, p.z).length()
	return r < float(h.stages["circuit"][h.walk_zone]["floor_radius_m"]) and r > float(h.stages["circuit"][h.walk_zone]["floor_radius_m"]) - 1.6

func _walk_to(target: Vector3, within: float, at_most_s := LEG_S) -> bool:
	var arrived := func():
		var d := target - h.actor.global_position
		d -= h.actor.up_now * d.dot(h.actor.up_now)
		h.walk_override = d.normalized()
		return d.length() < within
	var ok := await _until(arrived, at_most_s)
	h.walk_override = Vector3.INF
	return ok

func _until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * Engine.physics_ticks_per_second):
		if done.call():
			return true
		await h.get_tree().physics_frame
	return done.call()

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame
