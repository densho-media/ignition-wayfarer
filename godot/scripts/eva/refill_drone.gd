class_name WfRefillDrone
extends RefCounted
## The personal drone's refill (package `refill`, PROTOTYPE): called while the backpack is worn, the companion drone leaves its socket with a
## full pair of bottles, flies the ship's lanes to the visitor on its own thrusters, changes the bottles and flies the used pair home, where
## the station charges both. Its thrusters draw on a flight bottle first and on its own vessels last, so the pair
## arrives full. For every other rule the drone stays parked: the visitor cannot steer it on this errand.

enum Stage { READY, LEAVING, COMING, BESIDE, CHANGING, HOMEWARD, SOCKET, LOADING }

const NEAR_M := 9.0
const TAG_PIXEL_SIZE := 0.0006
const FREE_SPHERE_M := 0.55
const REPLAN_EVERY_S := 3.0
const VISITOR_MOVED_M := 2.0
const LONG_STRETCH_M := 14.0
const STANDS_STILL_M_S := 0.3
const STICK_IS_OUT := 0.05
const STICK_AT_REST_S := 0.6
const GATE_SPEED_M_S := 0.3
const NEAR_SPEED_M_S := 0.8
const BESIDE_SPEED_M_S := 0.35
const AT_THE_GATE_M := 0.12
const SLOW_AT_THE_GATE_M_S := 0.04
const HOME_ACCOUNTS_FOR := 0.7
const LOST_AFTER_S := 240.0
const SIDE_RACK_M := 0.37
const FLIGHT_BOTTLE_M := 0.44
const FLIGHT_BOTTLE_AFT_M := 0.42
const DECK_RACK_M := 0.27
const EMPTIES_LEAVE_UNTIL := 0.5
const TURN_RATE_RAD_S := 0.15
const OWN_TURN_RATE_RAD_S := 0.5
const TAG := Color(0.55, 0.95, 0.85)
const TAG_FROM_M := 4.0

var ops
var spec: Dictionary
var stage := Stage.READY
var called_again := false
var refills := 0
var seconds_left := 0.0
var _flight: WfLaneFlight
var _flight_bottle: WfGasBottle
var _bottles: Array[WfGasBottle] = []
var pair_tank: WfN2Tank                  # the two bottles the drone carries for the backpack
var flight_tank: WfN2Tank                # the bottle it flies on
var _since := 0.0
var _replan_s := 0.0
var _planned_for := Vector3.INF
var _side := Vector3.BACK
var _stick_rests_s := 0.0
var _change := 0.0
var _seats_before: Array[Transform3D] = []
var _asked_to_wait := false
var _tag := Label3D.new()

func _init(o) -> void:
	ops = o
	spec = ops.pkg["refill"]
	_flight = WfLaneFlight.new(ops.drone, ops.drone_ctl, float(spec["turn_drift_m"]))
	var gas: Dictionary = ops.pkg["backpack"]["gas"]
	flight_tank = WfN2Tank.new("REFILL_FLIGHT_N2", "The drone's flight bottle", float(spec["flight_n2_kg"]), float(spec["flight_usable_kg"]), float(gas["feed_pa"]))
	pair_tank = WfN2Tank.new("REFILL_N2", "Bottles the drone carries", float(gas["n2_kg"]), float(gas["usable_kg"]), float(gas["feed_pa"]))
	for i in 2:
		_bottles.append(WfGasBottle.new(ops.backpack.bottle_length_m()))
		ops.smooth.picture_of(ops.drone).add_child(_bottles[i])
	_flight_bottle = WfGasBottle.new(FLIGHT_BOTTLE_M)
	_flight_bottle.transform = Transform3D(Basis(Vector3.BACK, PI * 0.5) * Basis(Vector3.UP, PI), Vector3(0, 0, FLIGHT_BOTTLE_AFT_M))
	ops.smooth.picture_of(ops.drone).add_child(_flight_bottle)
	_tag.font_size = 40
	_tag.fixed_size = true
	_tag.pixel_size = TAG_PIXEL_SIZE
	_tag.outline_size = 12
	_tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_tag.no_depth_test = true
	_tag.modulate = TAG
	_tag.position = Vector3(0, 0.7, 0)
	ops.smooth.picture_of(ops.drone).add_child(_tag)
	_rest()

# ---- what the rest of the spacewalk asks ------------------------------------------------------------------------------------------------------

func under_way() -> bool:
	return stage not in [Stage.READY, Stage.LOADING]

func on_its_way_here() -> bool:
	return stage in [Stage.LEAVING, Stage.COMING, Stage.BESIDE, Stage.CHANGING] or called_again

func is_beside() -> bool:
	return stage in [Stage.BESIDE, Stage.CHANGING]

func worth_a_call() -> bool:
	return ops.backpack.worn and not ops.transport.engaged() and not on_its_way_here() and ops.backpack.tank.fraction() < float(spec["full_above_fraction"])

func distance_m() -> float:
	return ops.drone.global_position.distance_to(ops.suit.global_position)

## Time may run fast while the visitor floats still, hands off, and the drone is on a long stretch of its way here.
func is_waited_for() -> bool:
	return stage == Stage.COMING and _flight.left_m() > LONG_STRETCH_M and _stick_rests_s > STICK_AT_REST_S \
		and _suit_speed_m_s() < STANDS_STILL_M_S and not ops.map_is_open()

func status() -> String:
	match stage:
		Stage.LEAVING, Stage.COMING:
			return "Drone %d m · %s" % [roundi(distance_m()), _clock(seconds_left)]
		Stage.BESIDE:
			return "Drone is here"
		Stage.CHANGING:
			return "Changing bottles"
	if called_again:
		return "Drone comes again"
	return "Drone flies home" if under_way() else "Drone loads bottles" if stage == Stage.LOADING else ""

static func _clock(s: float) -> String:
	return "%d s" % (ceili(s / 5.0) * 5) if s < 90.0 else "%d min" % roundi(s / 60.0)

func _suit_speed_m_s() -> float:
	return ops.rail.hand_speed_m_s if ops.rail.on() else ops.suit.linear_velocity.length()

# ---- the call -------------------------------------------------------------------------------------------------------------------------------

func call_it() -> bool:
	var why := _refusal()
	if why != "":
		ops.say(why, false)
		return false
	if stage != Stage.READY:
		called_again = true
		ops.say("Your drone takes full bottles from the station and comes again.")
		return true
	return _set_off()

func _refusal() -> String:
	if "transport" in ops and ops.transport != null and ops.transport.riding():
		return "You are riding the transport drone. Call your own drone when you fly by yourself again."
	if ops.frame_mode != "DRIFT":
		return "The drone flies only while the ship drifts."
	if on_its_way_here():
		return "Your drone is already on its way to you."
	if not worth_a_call():
		return "Your bottles are still full."
	return ""

func _set_off() -> bool:
	var out: Array = ops.tour.route(_gate(), ops.suit.global_position)
	var speed := _affordable_speed_m_s(out)
	if speed <= 0.0:
		ops.say("You are too far away or too fast for your drone's own nitrogen. Brake, or come closer to the ship.", false)
		return false
	_flight.speed_m_s = speed
	seconds_left = _flight.cost(out, speed, float(spec["loaded_drone_kg"]))["s"]
	_take_the_load()
	ops._drone_passenger(false)
	ops.place_drone(ops.drone_station.in_the_socket())
	_enter(Stage.LEAVING)
	_asked_to_wait = false
	ops.say("Your drone brings full nitrogen bottles: %s. %s" % [_clock(seconds_left),
		"Time runs faster while you wait here." if ops.tour.time_runs_fast else "You can fly on, it follows you."])
	return true

func _affordable_speed_m_s(out: Array) -> float:
	var back := out.duplicate()
	back.reverse()
	var matching_kg: float = float(spec["loaded_drone_kg"]) * 2.0 * ops.suit.linear_velocity.length() / (ops.drone.ve * ops.drone.alloc.gas_efficiency())
	for speed in spec["speeds_m_s"]:
		var out_kg: float = _flight.cost(out, speed, float(spec["loaded_drone_kg"]))["kg"] + matching_kg
		var back_kg: float = _flight.cost(back, speed, _homeward_kg())["kg"]
		if (out_kg + back_kg) * float(spec["flight_margin"]) < ops.drone_gas.usable() + flight_tank.usable():
			return speed
	return 0.0

func _homeward_kg() -> float:
	return float(spec["loaded_drone_kg"]) - pair_tank.n2_kg + ops.backpack.tank.n2_kg

func _take_the_load() -> void:
	ops.drone.carried_kg = float(spec["empty_pair_kg"]) + float(spec["flight_bottle_kg"])
	ops.drone.onboard = [ops.drone_gas, flight_tank, pair_tank]
	ops.drone.feeds = [flight_tank, ops.drone_gas]
	ops.drone_ctl.rate_max = TURN_RATE_RAD_S
	var own := WfEvaPkg.v(ops.pkg["drone"]["inertia_kg_m2"])
	var load_kg := float(spec["full_pair_kg"])
	var beside: float = load_kg * SIDE_RACK_M * SIDE_RACK_M
	var length_m: float = ops.backpack.bottle_length_m()
	var along: float = load_kg * length_m * length_m / 12.0
	ops.drone.inertia_t = Basis.from_scale(own + Vector3(along, beside + along, beside))

# ---- the flight -----------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	_watch_the_stick(dt)
	if stage == Stage.READY:
		return
	_since += dt
	if under_way():
		var near := distance_m() < float(ops.pkg["drone"]["proximity_m"])
		ops.drone.alloc = ops.a_near if near else ops.a_free
	match stage:
		Stage.LEAVING:
			if _hold_at_the_gate():
				_enter(Stage.COMING)
				_plan(ops.suit.global_position)
		Stage.COMING:
			_come(dt)
		Stage.BESIDE:
			_stay_beside()
		Stage.CHANGING:
			_change_bottles(dt)
		Stage.HOMEWARD:
			_fly_home()
		Stage.SOCKET:
			if _hold_at_the_gate():
				ops.drone_station.draw_in()
				_enter(Stage.LOADING)
		Stage.LOADING:
			if _since > float(spec["load_s"]) and not ops.transport.engaged():
				_loaded()

func _watch_the_stick(dt: float) -> void:
	_stick_rests_s = 0.0 if ops.stick_out > STICK_IS_OUT else _stick_rests_s + dt

func _enter(next: Stage) -> void:
	stage = next
	_since = 0.0
	_replan_s = 0.0
	_planned_for = Vector3.INF

func _gate() -> Vector3:
	return ops.world.station["socket"] + ops.world.station["out"] * WfDroneOps.SOCKET_GATE_M

func _hold_at_the_gate() -> bool:
	var inward: Vector3 = -ops.world.station["out"]
	var off: float = ops.drone_ctl.step_goto(_gate(), Vector3.ZERO, inward, GATE_SPEED_M_S, ops.world.rail_up)
	return off < AT_THE_GATE_M and ops.drone.linear_velocity.length() < SLOW_AT_THE_GATE_M_S

func _plan(goal: Vector3) -> void:
	_flight.take(ops.tour.route(ops.drone.global_position, goal))
	_planned_for = goal
	_replan_s = REPLAN_EVERY_S

func _come(dt: float) -> void:
	var visitor: Vector3 = ops.suit.global_position
	if distance_m() < NEAR_M and _free(ops.drone.global_position, _place_beside()):
		_enter(Stage.BESIDE)
		return
	_replan_s -= dt
	if _replan_s <= 0.0:
		if visitor.distance_to(_planned_for) > VISITOR_MOVED_M or _flight.left_m() < VISITOR_MOVED_M:
			_plan(visitor)
		_replan_s = REPLAN_EVERY_S
		if _must_turn_back():
			_go_home("Your drone's own nitrogen only lasts for its way home. Stop, then call it again.")
			return
	seconds_left = _flight.left_m() / maxf(_flight.speed_m_s, 0.1) + _flight.speed_m_s / ops.drone_ctl.braking_m_s2() * 0.5
	_flight.ends_with = ops.suit.linear_velocity
	_flight.step(ops.world.rail_up)

func _must_turn_back() -> bool:
	if _since > LOST_AFTER_S + 2.0 * seconds_left:
		return true
	var straight := [ops.drone.global_position, _gate()]
	var need: float = _flight.cost(straight, float(spec["speeds_m_s"][-1]), ops.drone.total_mass())["kg"] / HOME_ACCOUNTS_FOR
	return ops.drone.usable_kg() < need * float(spec["flight_margin"])

## The visitor rides off with the transport drone: turns round and brings full bottles to where they get off.
func comes_after_the_ride() -> void:
	if stage in [Stage.LEAVING, Stage.COMING]:
		called_again = true
		_set_off_home()

func _go_home(why: String) -> void:
	ops.say(why, false)
	_set_off_home()

func _set_off_home() -> void:
	_enter(Stage.HOMEWARD)
	_flight.ends_with = Vector3.ZERO
	_plan(_gate())
	for speed in spec["speeds_m_s"]:
		_flight.speed_m_s = speed
		if _flight.cost(_flight.way, speed, ops.drone.total_mass())["kg"] * float(spec["flight_margin"]) < ops.drone.usable_kg():
			break

func _fly_home() -> void:
	if ops.drone.global_position.distance_to(_gate()) < 1.0:
		_enter(Stage.SOCKET)
	elif _since > LOST_AFTER_S * 3.0:
		forget()
		_enter(Stage.LOADING)
		ops.say("Your drone lost its way and starts again from its socket.", false)
	else:
		_flight.step(ops.world.rail_up)

# ---- beside the visitor ---------------------------------------------------------------------------------------------------------------------

func _pack() -> Transform3D:
	return ops.backpack.model.global_transform.orthonormalized()

func _place_beside() -> Vector3:
	return _pack() * (_side * float(spec["change_from_m"]))

## Behind the backpack where that is free, else over it or beside it.
func _choose_the_side() -> void:
	var pack := _pack()
	for side: Vector3 in [Vector3.FORWARD, Vector3(0, 1, -1).normalized(), Vector3(1, 0, -1).normalized(), Vector3(-1, 0, -1).normalized(), Vector3.UP, Vector3.LEFT, Vector3.RIGHT]:
		_side = side
		if _free(pack.origin + pack.basis * side * NEAR_SIDE_M, _place_beside()):
			return
	_side = Vector3.FORWARD

const NEAR_SIDE_M := 1.0

func _free(a: Vector3, b: Vector3) -> bool:
	return WfFlightTube.is_free(ops.get_world_3d().direct_space_state, a, b, FREE_SPHERE_M, WfEvaWorld.LAYER_WORLD)

func _stay_beside() -> void:
	if distance_m() > NEAR_M * 1.6:
		_enter(Stage.COMING)
		return
	if not _asked_to_wait:
		_asked_to_wait = true
		if ops.tour.travelling:
			ops.tour.stop_travel()
			ops.suit_ctl.hold_pos = not ops.easy.flies(ops.suit_ctl)
			ops.suit_ctl.hold_point = ops.suit.global_position
		ops.say("Your drone is here. Let go of the %s, it changes your bottles." % WfInput.movers())
	var off := _hold_beside()
	var differs: float = (ops.drone.linear_velocity - ops.suit.linear_velocity).length()
	if off < float(spec["change_within_m"]) and differs < float(spec["change_speed_m_s"]) and _stick_rests_s > STICK_AT_REST_S:
		_begin_the_change()

func _hold_beside() -> float:
	var pack := _pack()
	var from_pack: Vector3 = ops.drone.global_position - pack.origin
	if _replan_s <= 0.0:
		_choose_the_side()
		_replan_s = 1.0
	_replan_s -= ops.get_physics_process_delta_time()
	var place := _place_beside()
	var side := pack.basis * _side
	var target := place
	if from_pack.normalized().dot(side) < 0.5 and from_pack.length() < 2.0 * float(spec["change_from_m"]) + 1.0:
		var round_it := (from_pack - side * from_pack.dot(side)).normalized()
		target = pack.origin + (round_it + side * 0.7).normalized() * 2.4
	var speed := BESIDE_SPEED_M_S if from_pack.length() < 3.0 else NEAR_SPEED_M_S
	ops.drone_ctl.step_goto(target, ops.suit.linear_velocity, pack.origin - ops.drone.global_position, speed, pack.basis.y)
	return ops.drone.global_position.distance_to(place)

# ---- changing the bottles -------------------------------------------------------------------------------------------------------------------

func _begin_the_change() -> void:
	_enter(Stage.CHANGING)
	_change = 0.0
	ops.suit.thrust_enabled = false
	_seats_before.assign(_bottles.map(func(b): return b.transform))

func _change_bottles(dt: float) -> void:
	_hold_beside()
	_change = minf(1.0, _change + dt / float(spec["change_s"]))
	_draw_the_change()
	if _change >= 1.0:
		_changed()

func _draw_the_change() -> void:
	var pack: Transform3D = ops.backpack.model.global_transform
	var drone: Transform3D = ops.drone.global_transform
	var out := smoothstep(0.0, EMPTIES_LEAVE_UNTIL, _change)
	var into := smoothstep(EMPTIES_LEAVE_UNTIL, 0.95, _change)
	for i in 2:
		(ops.backpack.bottles[i] as Node3D).global_transform = (pack * ops.backpack.seat(i)).interpolate_with(drone * _deck_rack(i), out)
		_bottles[i].global_transform = (drone * _seats_before[i]).interpolate_with(pack * ops.backpack.seat(i), into)

func _changed() -> void:
	var tank: WfN2Tank = ops.backpack.tank
	tank.change_places_with(pair_tank)
	var full: Array[WfGasBottle] = _bottles.duplicate()
	for i in 2:
		_bottles[i] = ops.backpack.bottles[i]
		_bottles[i].reparent(ops.smooth.picture_of(ops.drone), false)
		_bottles[i].transform = _deck_rack(i)
		ops.backpack.seat_bottle(i, full[i])
	ops.suit.thrust_enabled = true
	refills += 1
	ops.say("Full again: %.1f kg of nitrogen. Your drone takes the used bottles home." % tank.usable())
	ops.scenario_event("refilled")
	_set_off_home()

# ---- at the station -------------------------------------------------------------------------------------------------------------------------

func _take_full_bottles() -> void:
	ops.drone_gas.exchange_for_full()
	flight_tank.exchange_for_full()
	pair_tank.exchange_for_full()

func _loaded() -> void:
	_take_full_bottles()
	_rest()
	if called_again:
		called_again = false
		if ops.backpack.worn:
			_set_off()

func _rest() -> void:
	stage = Stage.READY
	ops.drone.carried_kg = 0.0
	ops.drone.onboard = [ops.drone_gas]
	ops.drone.feeds = [ops.drone_gas]
	ops.drone_ctl.rate_max = OWN_TURN_RATE_RAD_S
	ops.drone.inertia_t = Basis.from_scale(WfEvaPkg.v(ops.pkg["drone"]["inertia_kg_m2"]))
	for i in 2:
		_bottles[i].transform = _side_rack(i)

func show_what_is_drawn() -> void:
	for bottle in _bottles:
		bottle.visible = ops.drone_parked and ops.backpack.worn
		bottle.show_share(pair_tank.fraction())
	_flight_bottle.visible = _bottles[0].visible
	_flight_bottle.show_share(flight_tank.fraction())
	_tag.visible = under_way() and distance_m() > TAG_FROM_M
	if _tag.visible:
		_tag.text = "Your drone · %d m" % roundi(distance_m())

## Back in the socket at once, when a restart or the backpack's return ends the errand.
func forget() -> void:
	called_again = false
	if stage == Stage.READY:
		return
	if stage == Stage.CHANGING:
		ops.suit.thrust_enabled = true
		for i in 2:
			ops.backpack.seat_bottle(i, ops.backpack.bottles[i])
	_take_full_bottles()
	_rest()
	ops.park_drone()
	ops.drone_station.forget()

static func _along_the_drone() -> Basis:
	return Basis(Vector3.RIGHT, PI * 0.5)

func _side_rack(i: int) -> Transform3D:
	var side := -1.0 if i == 0 else 1.0
	return Transform3D(Basis(Vector3.BACK, side * PI * 0.5) * _along_the_drone(), Vector3(side * SIDE_RACK_M, 0, 0))

func _deck_rack(i: int) -> Transform3D:
	return Transform3D(_along_the_drone(), Vector3(0, DECK_RACK_M if i == 0 else -DECK_RACK_M, 0))
