class_name WfExteriorTour
extends RefCounted
## The flight round the whole ship (the default start of Explore Exterior): stops along the hull, the way to each through the package's flight lanes, and
## travel assist, which flies that way on the backpack's own thrusters. Any order counts and any stick input takes the controls back.
## Stops, lanes, speeds and clearances come from the package (`tour`, src/wayfarer/eva_tour.py). PROTOTYPE training flight; FLIGHT_EVA HOLD.

const FLIGHT_SPHERE_M := 2.2
const TIGHT_SPHERE_M := 1.0
const JOIN_CANDIDATES := 14
const HAZARD_MARGIN_M := 1.5
const HAZARD_SAMPLE_M := 3.0
const TURN_DRIFT_M := 0.6
const TRACK_TIME_S := 12.0
const TRACK_SPEED_MAX_M_S := 0.1
const TURN_RATE_RAD_S := 0.08
const FACING_COS := 0.985
const SPEED_WHILE_TURNING_M_S := 0.12
const CORNER_GAS_FACTOR := 1.8
const HATCH_SLOW_RADIUS_M := 12.0
const ARRIVE_M := 2.5
const ARRIVE_SPEED_M_S := 0.35
const HOOP_HIDDEN_WITHIN_M := 14.0
const FAST_STOP_SHORT_M := 5.0
const FAST_AGAIN_AFTER_S := 4.0
const FAST_STEP_S := 1.0 / 30.0
const STICK_TAKES_OVER := 0.3
const HOOP_RADIUS_M := 2.5
const HOOP_SEEN_FROM_M := 160.0
const LABEL_PIXEL_SIZE := 0.0006
const STILL_AT_THE_STOP_M := 5.0
const HOME_CHECK_EVERY_S := 10.0

var host                              # WfEvaOps
var spec: Dictionary
var checkpoints: Array = []           # {id, title, caption, kind, p, look, node, marker, done_s}
var suggested := 0
var guide_on := false
var touring := false
var travelling := false
var fast := false
var time_runs_fast := true               # the visitor's choice; `fast` is what runs now
var viewing := -1                        # the stop the astronaut has come to and looks at
var way_home_kg := 0.0
var view_facing := Basis.IDENTITY         # how the view stands at the stop: past the astronaut to the part
var speed_index := 1
var way: Array = []
var leg := 1
var flown_m := 0.0
var started_s := 0.0
var finished_s := -1.0
var _nodes: Array = []
var _links := {}
var _costs := {}
var _last_pos := Vector3.INF
var _up := Vector3.UP
var _replan_s := 0.0
var _setting_off := false
var _stick_let_go_here := false
var _fast_again_s := 0.0
var _home_check_s := 0.0
var _revisiting := false
var _times := 1.0
var _normal_ticks := Engine.physics_ticks_per_second

func _init(h) -> void:
	host = h
	spec = host.pkg["tour"]
	speed_index = int(spec["start_speed"])
	for row in spec["nodes"]:
		var n: PackedFloat64Array = row.split_floats(" ")
		_links[_nodes.size()] = []
		_nodes.append(Vector3(n[0], n[1], n[2]))
	for row in spec["edges"]:
		var e: PackedStringArray = row.split(" ")
		_links[int(e[0])].append(int(e[1]))
		_links[int(e[1])].append(int(e[0]))
	for s in spec["stops"]:
		checkpoints.append({"id": s["id"], "title": s["title"], "caption": s["caption"], "kind": "home" if s["id"] == "HOME" else "point",
			"p": WfEvaPkg.v(s["p"]), "look": WfEvaPkg.v(s["look"]), "node": int(s["node"])})
	_up = host.world.rail_up

func start() -> void:
	touring = true
	guide_on = true
	started_s = WfSession.clock_s
	finished_s = -1.0
	flown_m = 0.0
	suggested = 0
	viewing = -1
	_revisiting = false
	for cp in checkpoints:
		cp.erase("done_s")
		if not cp.has("marker"):
			cp["marker"] = _hoop(cp)
	_refresh()
	_plan()

func kept() -> Dictionary:
	var seen := {}
	for cp in checkpoints:
		if is_done(cp):
			seen[cp["id"]] = cp["done_s"]
	return {"done": seen, "flown_m": flown_m, "started_s": started_s}

## Goes on with a round the session kept, from the hatch the visitor comes out of; one that was complete begins anew.
func take_up(was: Dictionary) -> void:
	var seen: Dictionary = was.get("done", {})
	if seen.is_empty() or seen.size() >= checkpoints.size():
		return
	for cp in checkpoints:
		if seen.has(cp["id"]):
			cp["done_s"] = float(seen[cp["id"]])
	flown_m = float(was["flown_m"])
	started_s = float(was["started_s"])
	suggested = _first_open_from(0)
	_refresh()
	_plan()

func stop_touring() -> void:
	stop_travel()
	touring = false
	guide_on = false
	_refresh()

# ---- stops -----------------------------------------------------------------------------------------------------------------------------------

func _hoop(cp: Dictionary) -> Node3D:
	var root := Node3D.new()
	var axis := ((cp["look"] as Vector3) - (cp["p"] as Vector3)).normalized()
	var ring := MeshInstance3D.new()
	var mesh := TorusMesh.new()
	mesh.inner_radius = HOOP_RADIUS_M - 0.06
	mesh.outer_radius = HOOP_RADIUS_M + 0.06
	mesh.rings = 40
	mesh.ring_segments = 6
	ring.mesh = mesh
	ring.basis = host.world._basis_y(axis)
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.visibility_range_end = HOOP_SEEN_FROM_M
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = paint
	root.add_child(ring)
	var label := Label3D.new()
	label.font_size = 48
	label.fixed_size = true
	label.pixel_size = LABEL_PIXEL_SIZE
	label.outline_size = 12
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.visibility_range_end = HOOP_SEEN_FROM_M * 0.5
	label.position = Vector3(0, HOOP_RADIUS_M + 0.8, 0)
	root.add_child(label)
	host.add_child(root)
	root.global_position = cp["p"]
	return root

func _refresh() -> void:
	for i in checkpoints.size():
		var cp: Dictionary = checkpoints[i]
		if not cp.has("marker"):
			continue
		var c := WfHabitatTour.COLOR_DONE if is_done(cp) else (WfHabitatTour.COLOR_NEXT if i == suggested else WfHabitatTour.COLOR_OPEN)
		var root: Node3D = cp["marker"]
		((root.get_child(0) as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = c
		var label := root.get_child(1) as Label3D
		label.modulate = c
		label.visible = not WfInput.compact()
		label.text = ("%s · done" % cp["title"]) if is_done(cp) else str(cp["title"])
	_show_the_hoops()

## A small screen shows only the ring of the next stop; the ring at hand leaves the picture to the ship.
func _show_the_hoops() -> void:
	for i in checkpoints.size():
		var cp: Dictionary = checkpoints[i]
		if cp.has("marker"):
			(cp["marker"] as Node3D).visible = touring and guide_on and viewing < 0 and (i == suggested or cp["kind"] != "home" and not WfInput.compact()) \
				and host.suit.global_position.distance_to(cp["p"]) > HOOP_HIDDEN_WITHIN_M

func is_done(cp: Dictionary) -> bool:
	return float(cp.get("done_s", -1.0)) >= 0.0

func done_count() -> int:
	return checkpoints.filter(func(cp): return is_done(cp)).size()

func resting() -> bool:
	return complete() and not _revisiting

func complete() -> bool:
	return done_count() == checkpoints.size()

func _available(_cp: Dictionary) -> bool:
	return true

func _first_open_from(i: int) -> int:
	for j in checkpoints.size():
		var n := (i + j) % checkpoints.size()
		if not is_done(checkpoints[n]) and (checkpoints[n]["kind"] != "home" or done_count() == checkpoints.size() - 1):
			return n
	return checkpoints.size() - 1

## The next key: at a stop it flies on, on the way it offers another one.
func next_suggestion() -> void:
	if viewing >= 0 and not travelling and not complete():
		toggle_travel()
		return
	choose(_first_open_from(suggested + 1))

func choose(i: int) -> void:
	if i < 0 or i >= checkpoints.size():
		return
	if not touring:
		start()
	stop_travel()
	viewing = -1
	suggested = i
	_revisiting = complete()
	_refresh()
	_plan()

func toggle_guide() -> void:
	guide_on = not guide_on
	_refresh()

func _tick_stops(p: Vector3) -> void:
	for i in checkpoints.size():
		var cp: Dictionary = checkpoints[i]
		if is_done(cp) or p.distance_to(cp["p"]) > float(spec["reach_m"]):
			continue
		if cp["kind"] == "home" and done_count() < checkpoints.size() - 1:
			continue
		cp["done_s"] = snappedf(WfSession.clock_s, 0.01)
		if complete():
			finished_s = WfSession.clock_s
			host.say(summary())
		else:
			if not travelling and not host.transport.engaged():
				_look_at_stop(i)
		_refresh()

# ---- the way there ---------------------------------------------------------------------------------------------------------------------------

func _clear(a: Vector3, b: Vector3, radius: float) -> bool:
	if not WfFlightTube.is_free(host.get_world_3d().direct_space_state, a, b, radius, WfEvaWorld.LAYER_WORLD):
		return false
	var n := int(ceil(a.distance_to(b) / HAZARD_SAMPLE_M))
	for i in range(1, n + 1):
		if not host.world.hazard_at(a.lerp(b, float(i) / n), HAZARD_MARGIN_M, false).is_empty():
			return false
	return true

func _costs_to(node: int) -> Dictionary:
	if _costs.has(node):
		return _costs[node]
	_costs[node] = WfShipPlan.cheapest_ways(node, _nodes, _links)
	return _costs[node]

func _join(p: Vector3, cost: Dictionary) -> int:
	var order := range(_nodes.size())
	order.sort_custom(func(a, b): return p.distance_squared_to(_nodes[a]) < p.distance_squared_to(_nodes[b]))
	for radius in [FLIGHT_SPHERE_M, TIGHT_SPHERE_M]:
		var best := -1
		var best_cost := INF
		for i in order.slice(0, JOIN_CANDIDATES):
			var c := p.distance_to(_nodes[i]) + float(cost.get(i, INF))
			if c < best_cost and _clear(p, _nodes[i], radius):
				best = i
				best_cost = c
		if best >= 0:
			return best
	return order[0]

func path_to(cp: Dictionary) -> Array:
	var p: Vector3 = host.suit.global_position
	if _clear(p, cp["p"], FLIGHT_SPHERE_M):
		return [p, cp["p"]]
	return _leave_early(_pull_tight(_through_the_lanes(p, int(cp["node"]))))

## The way between any two points round the ship, through the flight lanes where no straight flight is free.
func route(from: Vector3, to: Vector3) -> Array:
	if _clear(from, to, FLIGHT_SPHERE_M):
		return [from, to]
	var anywhere := {}
	for i in _nodes.size():
		anywhere[i] = 0.0
	return _pull_tight(_through_the_lanes(from, _join(to, anywhere)) + [to])

func _through_the_lanes(p: Vector3, goal_node: int) -> Array:
	var to_goal := _costs_to(goal_node)
	var node := _join(p, to_goal["cost"])
	var pts := [p, _nodes[node]]
	while to_goal["next"].has(node):
		node = to_goal["next"][node]
		pts.append(_nodes[node])
	return pts

func _pull_tight(pts: Array) -> Array:
	var out := [pts[0]]
	var i := 0
	while i < pts.size() - 1:
		var j := pts.size() - 1
		while j > i + 1 and not _clear(pts[i], pts[j], FLIGHT_SPHERE_M):
			j -= 1
		out.append(pts[j])
		i = j
	return out

const LEAVES_EARLY_AT := [0.15, 0.2, 0.3, 0.45, 0.65]

## On the first way of the tour, turns off the first stretch as early as the next bend stands clear from it: the visitor sees where it goes.
func _leave_early(pts: Array) -> Array:
	if pts.size() < 3 or done_count() > 0:
		return pts
	for share in LEAVES_EARLY_AT:
		var early: Vector3 = (pts[0] as Vector3).lerp(pts[1], share)
		if _clear(early, pts[2], FLIGHT_SPHERE_M):
			pts[1] = early
			break
	return pts

func _plan() -> void:
	way = path_to(checkpoints[suggested])
	leg = 1
	_replan_s = 0.0

func remaining_m() -> float:
	return _length_m(way, leg)

func _length_m(pts: Array, from_leg: int) -> float:
	if pts.size() < 2:
		return 0.0
	var d := host.suit.global_position.distance_to(pts[from_leg]) as float
	for i in range(from_leg, pts.size() - 1):
		d += (pts[i] as Vector3).distance_to(pts[i + 1])
	return d

func speed_m_s() -> float:
	return float(spec["speeds_m_s"][speed_index])

## What the rest of the way costs at the chosen speed: seconds and kilograms of nitrogen.
func cost() -> Dictionary:
	return _cost_of(way, leg)

func _cost_of(pts: Array, from_leg: int) -> Dictionary:
	var length := _length_m(pts, from_leg)
	var accel := _accel()
	var top := minf(speed_m_s(), sqrt(accel * maxf(length, 0.0)))
	if top <= 0.0:
		return {"s": 0.0, "kg": 0.0}
	var dv := 2.0 * top
	var seconds := length / top + top / accel
	for i in range(from_leg, pts.size() - 1):
		var slow := _corner_speed(pts, i)
		var turned: float = 2.0 * slow * sin(_turn(pts, i) * 0.5)
		dv += 2.0 * maxf(top - slow, 0.0) + turned * CORNER_GAS_FACTOR
		seconds += pow(maxf(top - slow, 0.0), 2.0) / (accel * maxf(top, 0.01))
	var mass: float = host.suit.total_mass()
	var ve: float = host.suit.ve * host.suit.alloc.gas_efficiency()
	return {"s": seconds, "kg": mass * (1.0 - exp(-dv / ve))}

# ---- travel assist ---------------------------------------------------------------------------------------------------------------------------

func _accel() -> float:
	return float(host.pkg["assist"]["autopilot_brake_fraction"]) * host.suit_ctl.min_force() / host.suit.total_mass()

func _turn(pts: Array, i: int) -> float:
	var before: Vector3 = (pts[i] as Vector3) - (pts[i - 1] as Vector3)
	var after: Vector3 = (pts[i + 1] as Vector3) - (pts[i] as Vector3)
	return before.angle_to(after)

func _corner_speed(pts: Array, i: int) -> float:
	var change := sqrt(8.0 * 2.0 * _accel() * TURN_DRIFT_M)
	return minf(speed_m_s(), change / maxf(2.0 * sin(_turn(pts, i) * 0.5), 1e-3))

func _planned_speed(distance_to_leg: float) -> float:
	var accel := _accel()
	var v := 0.0
	for i in range(way.size() - 2, leg - 1, -1):
		var length: float = (way[i] as Vector3).distance_to(way[i + 1])
		v = minf(_corner_speed(way, i), sqrt(v * v + 2.0 * accel * length))
	var top := speed_m_s()
	if host.suit.global_position.distance_to(host.world.hatch) < HATCH_SLOW_RADIUS_M:
		top = minf(top, float(spec["speeds_m_s"][0]))
	return minf(top, sqrt(v * v + 2.0 * accel * maxf(distance_to_leg, 0.0)))

func toggle_travel() -> bool:
	if travelling:
		stop_travel()
		host.say("Stopping. You have the controls.")
		host.suit_ctl.hold_pos = not host.easy.flies(host.suit_ctl)
		host.suit_ctl.hold_point = host.suit.global_position
		return true
	if not host.backpack.worn:
		host.say("Travel assist needs the flight backpack: put it on at the station (%s)." % host.key("evaops.backpack"), false)
		return false
	if host.frame_mode != "DRIFT":
		host.say("Travel assist works only while the ship drifts.", false)
		return false
	if not touring:
		start()
	_plan()
	if cost()["kg"] > host.backpack.tank.usable():
		host.say("Not enough nitrogen for this way at %.1f m/s: choose a slower speed (%s) or call your drone for full bottles (%s)." % [speed_m_s(),
			host.key("evaops.speed"), host.key("evaops.help")], false)
		return false
	host.view_is_chosen = false
	host.let_go_for_flight()
	viewing = -1
	travelling = true
	_setting_off = true
	_fast_again_s = 0.0
	_refresh()
	host.suit_ctl.hold_pos = false
	host.suit_ctl.mode = WfEvaControl.Mode.ASSIST
	host.say("Flying to: %s. The yellow ring marks the place." % checkpoints[suggested]["title"] if done_count() == 0 else
		"Flying to: %s. Your %s take over at any time." % [checkpoints[suggested]["title"], WfInput.movers()])
	return true

func stop_travel() -> void:
	travelling = false
	fast = false
	_apply_time()

func next_speed() -> void:
	speed_index = (speed_index + 1) % (spec["speeds_m_s"] as Array).size()
	var c := cost()
	host.say("Travel speed %.1f m/s: about %d min and %.2f kg of nitrogen from here." % [speed_m_s(), ceili(c["s"] / 60.0), c["kg"]])

func toggle_fast() -> void:
	time_runs_fast = not time_runs_fast
	_fast_again_s = 0.0
	if not time_runs_fast:
		release_time()
	host.say("Long stretches run at %d times the speed. Near a stop time runs normally." % int(spec["fast_forward"]) if time_runs_fast
		else "Time runs normally all the way.")

## Time runs fast on the long stretches by itself and drops back near a stop, at a contact and inside a keep-out zone.
func pace(dt: float, body: WfEvaBody, long_stretch: bool, times := float(spec["fast_forward"])) -> void:
	if body.contacts > 0 or bool(host.hazard_now[body.kind].get("inside", false)):
		_fast_again_s = FAST_AGAIN_AFTER_S
	_fast_again_s = maxf(0.0, _fast_again_s - dt)
	var wanted := time_runs_fast and long_stretch and _fast_again_s <= 0.0
	if wanted != fast or fast and times != _times:
		fast = wanted
		_times = times
		_apply_time()

func _apply_time() -> void:
	var scale := _times if fast else 1.0
	if Engine.time_scale == scale:
		return
	Engine.time_scale = scale
	Engine.physics_ticks_per_second = roundi(scale / FAST_STEP_S) if fast else _normal_ticks

func release_time() -> void:
	fast = false
	_apply_time()

func takes_stick(t_in: Vector3, r_in: Vector3) -> bool:
	return maxf(t_in.length(), r_in.length()) > STICK_TAKES_OVER

## The frame of the present stretch: ahead along it, up away from the ship.
func course() -> Basis:
	return _facing(((way[leg] as Vector3) - (way[leg - 1] as Vector3)).normalized())

## A stop's words leave when the visitor flies on by hand after having let the stick go there.
func leave_the_stop(t_in: Vector3) -> void:
	if viewing < 0 or complete():
		_stick_let_go_here = false
	elif t_in == Vector3.ZERO:
		_stick_let_go_here = true
	elif _stick_let_go_here and t_in.length() > STICK_TAKES_OVER:
		viewing = -1
		_refresh()

func fly(dt: float) -> void:
	var body: WfEvaBody = host.suit
	var ctl: WfEvaControl = host.suit_ctl
	var p := body.global_position
	var from: Vector3 = way[leg - 1]
	var to: Vector3 = way[leg]
	var last := leg == way.size() - 1
	var along := (to - from).normalized()
	var to_go := (to - p).dot(along)
	if last and p.distance_to(to) < ARRIVE_M and body.linear_velocity.length() < ARRIVE_SPEED_M_S:
		_arrive()
		return
	if not last:
		var turn_change := 2.0 * body.linear_velocity.length() * sin(_turn(way, leg) * 0.5)
		if to_go < clampf(body.linear_velocity.length() * turn_change / (4.0 * _accel()), 0.2, 1.5):
			leg += 1
			return
	var off_line := (to - p) - along * to_go
	var correction := (off_line / TRACK_TIME_S).limit_length(TRACK_SPEED_MAX_M_S)
	var speed := _planned_speed(to_go) if to_go > 0.0 else -minf(TRACK_SPEED_MAX_M_S, -to_go / TRACK_TIME_S)
	var facing := _facing(along)
	_setting_off = _setting_off and body.global_transform.basis.z.dot(along) < FACING_COS
	if _setting_off:
		speed = minf(speed, SPEED_WHILE_TURNING_M_S)
	body.cmd_f = ctl.velocity_force(along * speed + correction)
	body.cmd_t = ctl.attitude_torque(facing, TURN_RATE_RAD_S)
	pace(dt, body, _setting_off or remaining_m() > FAST_STOP_SHORT_M)

func _facing(forward: Vector3) -> Basis:
	var out := Vector3(0, host.suit.global_position.y, host.suit.global_position.z)
	if out.length() > 1.0 and absf(out.normalized().dot(forward)) < 0.9:
		_up = out.normalized()
	elif absf(_up.dot(forward)) > 0.95:
		_up = Vector3.RIGHT if absf(forward.x) < 0.9 else host.world.rail_up
	var x := _up.cross(forward).normalized()
	return Basis(x, forward.cross(x), forward)

func _arrive() -> void:
	var arrived_at := suggested
	var cp: Dictionary = checkpoints[arrived_at]
	stop_travel()
	_revisiting = false
	host.suit_ctl.hold_pos = true
	host.suit_ctl.hold_point = cp["p"]
	view_facing = _facing_the_part(cp)
	host.suit_ctl.face(view_facing, TURN_RATE_RAD_S)
	suggested = _first_open_from(suggested)
	_look_at_stop(arrived_at)
	host.frame_view()
	_plan()

## The transport drone let the astronaut off: at a stop of the round this is an arrival like any other.
func brought_to(id: String, looking: Basis) -> void:
	var stops := checkpoints.filter(func(cp): return cp["id"] == id)
	if not touring or stops.is_empty() or host.suit.global_position.distance_to(stops[0]["p"]) > float(spec["reach_m"]):
		_plan()
		return
	_revisiting = false
	view_facing = looking
	_look_at_stop(checkpoints.find(stops[0]))
	host.frame_view()
	_plan()

func _facing_the_part(cp: Dictionary) -> Basis:
	return _facing(((cp["look"] as Vector3) - (cp["p"] as Vector3)).normalized())

## Straight to a stop, at rest and facing its part (the still pictures).
func stand_at(i: int) -> void:
	var cp: Dictionary = checkpoints[i]
	host.place_suit(Transform3D(Basis.IDENTITY, cp["p"]))
	view_facing = _facing_the_part(cp)
	host.place_suit(Transform3D(view_facing, cp["p"]))
	host.suit_ctl.hold_pos = false
	_look_at_stop(i)

## The round starts where the astronaut floats free before the open hatch, both in the picture.
func wait_before_the_hatch() -> void:
	var hatch: Dictionary = checkpoints[-1]
	host.place_suit(Transform3D(_facing_the_part(hatch), hatch["p"]))
	host.eye.look_toward((hatch["look"] as Vector3) - (hatch["p"] as Vector3), host.suit_frame().basis)
	_plan()

## The stop's name and what it is for stay on the card until the visitor flies on.
func _look_at_stop(i: int) -> void:
	viewing = i
	if suggested == i and not complete():
		suggested = _first_open_from(i)
	_refresh()

## The visitor stays and looks for themselves; from here on flying by hand is offered.
func look_around() -> void:
	viewing = -1
	_refresh()

func _tick_home(dt: float) -> void:
	_home_check_s -= dt
	if _home_check_s > 0.0:
		return
	_home_check_s = HOME_CHECK_EVERY_S
	way_home_kg = _cost_of(path_to(checkpoints[-1]), 1)["kg"]

func step(dt: float) -> void:
	if not touring:
		return
	var p: Vector3 = host.suit.global_position
	if _last_pos != Vector3.INF and finished_s < 0.0 and p.distance_to(_last_pos) < 1.0:
		flown_m += p.distance_to(_last_pos)
	_last_pos = p
	_tick_stops(p)
	_show_the_hoops()
	_tick_home(dt)
	if viewing >= 0 and p.distance_to(checkpoints[viewing]["p"]) > float(spec["reach_m"]) + STILL_AT_THE_STOP_M:
		viewing = -1
		_refresh()
	if not travelling and not host.transport.engaged():
		_replan_s += dt
		if _replan_s > 1.0:
			if is_done(checkpoints[suggested]) and not complete():
				suggested = _first_open_from(suggested)
				_refresh()
			_plan()

# ---- pointer and words -----------------------------------------------------------------------------------------------------------------------

func waypoint() -> Dictionary:
	if WfAssignments.running("drone"):
		return WfDroneRecovery.waypoint(host)
	if host.transport.engaged():
		return host.transport.waypoint()
	if host.flight_goal.needs_the_backpack():
		return host.flight_goal.waypoint()
	if not touring:
		if WfInspection.active():
			return WfInspection.waypoint(host)
		return host.scenario.waypoint_of_the_drone() if host.active == "drone" and not host.scenario.running else host.scenario.waypoint()
	if resting() or viewing >= 0 or way.size() < 2 or host.way_in.on or host.airlock.inside():
		return {}
	var c := cost()
	return {"p": way[leg], "label": str(checkpoints[suggested]["title"]), "distance_m": remaining_m(),
		"note": "" if WfInput.compact() else " · %s · %.2f kg" % [_minutes(c["s"]), c["kg"]]}

func waypoint_world(w: Dictionary) -> Vector3:
	return w["p"]

static func _minutes(s: float) -> String:
	return "%d s" % roundi(s) if s < 90.0 else "%d min" % roundi(s / 60.0)

func header() -> String:
	if resting():
		return "FLIGHT ROUND THE SHIP COMPLETE"
	return "FLIGHT ROUND THE SHIP %d / %d · next: %s" % [done_count(), checkpoints.size(), checkpoints[suggested]["title"]]

func card() -> String:
	if viewing >= 0:
		return _stop_card()
	if resting():
		return summary()
	var k = func(id): return host.key(id)
	if travelling:
		var doing := "Flying there at up to %.1f m/s" % speed_m_s()
		return "%s\n%s · time ×%d · %s stops · %s speed · %s %s" % [header(), doing, int(spec["fast_forward"]) if fast else 1, k.call("evaops.go"),
			k.call("evaops.speed"), k.call("evaops.fast"), "normal time" if time_runs_fast else "fast time"]
	return "%s\n%s fly there · %s another stop · %s map · or fly yourself with the %s" % [header(), k.call("evaops.go"),
		k.call("evaops.next"), k.call("evaops.map"), WfInput.movers()]

func _stop_card() -> String:
	var cp: Dictionary = checkpoints[viewing]
	var out := "%s\n%s" % [str(cp["title"]).to_upper(), cp["caption"]]
	if complete():
		return out + "\n" + summary()
	if WfInput.compact():
		return out
	return out + "\nStop %d of %d · %s next stop: %s" % [viewing + 1, checkpoints.size(), host.key("evaops.next"), checkpoints[suggested]["title"]]

func summary() -> String:
	return "FLIGHT ROUND THE SHIP COMPLETE: %d stops, %.0f m flown in %d min, %.2f kg of nitrogen left." % [checkpoints.size(), flown_m,
		int(maxf(finished_s - started_s, 0.0) / 60.0), host.backpack.tank.usable()]

func record() -> Dictionary:
	return {"touring": touring, "done": done_count(), "of": checkpoints.size(), "suggested": checkpoints[suggested]["id"], "travelling": travelling,
		"viewing": checkpoints[viewing]["id"] if viewing >= 0 else "", "fast": fast, "left_m": snappedf(remaining_m(), 0.1), "flown_m": snappedf(flown_m, 0.1), "guide": guide_on, "complete": complete()}
