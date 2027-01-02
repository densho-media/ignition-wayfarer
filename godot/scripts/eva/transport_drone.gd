class_name WfTransportDrone
extends RefCounted
## The transport drone (package `transport`, docs/EVA_OPERATIONS.md "Transport drone", PROTOTYPE, SIMULATION_ONLY): an open platform that comes
## to the astronaut, takes them standing in its foot restraints to a place outside the ship, lets them off and waits there. It flies on its own
## nitrogen, keeps to the flight lanes and leaves the rest to the astronaut. Its bed for repair parts is empty so far.

enum State { MOORED, COMING, RISING, RIDING, BACKING_OFF, WAITING, GOING_HOME }

const ACTION := "evaops.transport"
const LAYER_TRANSPORT := 4
const HELD_SPEED_MAX_M_S := 8.0
const LOCKED_M := 0.08
const LOCKS_OVER_S := 0.8
const SETS_OFF_AFTER_S := 1.2
const ASTRONAUT_IN_PLACE_M := 0.25
const ASTRONAUT_AT_REST_M_S := 0.06
const ASTRONAUT_FLIES_M_S := 0.5
const ASTRONAUT_NEEDS_M := 0.7
const FACING_ALIKE_RAD := 0.12
const NEAR_THE_ASTRONAUT_M := 7.0
const NEAR_THE_HATCH_M := 11.0
const NEAR_THE_CRADLE_M := 5.0
const LONG_STRETCH_FROM_M := 18.0
const TURNS_TO_THE_PLACE_WITHIN_M := 16.0
const BACKS_IN_FROM_M := 3.6
const LEAVES_DOWNWARD_M := 3.6
const LEAVES_AHEAD_M := 4.9
const NOT_THERE_WITHIN_M := 6.0
const LOOKS_FOR_ROOM_EVERY_M := 1.0
const SET_DOWN_WITHIN_M := 45.0
const RIDING_VIEW_M := 7.5
const GOES_HOME_BELOW := 0.55
const STICK_AT_REST := 0.05
const WAITS_STILL_M_S := 0.3
const LANES_TRIED := 6
const SIDESTEPS_M := [1.5, 3.0, 5.0, 8.0]
const PASSES_THE_ASTRONAUT_M := 3.4
const TRIES_AGAIN_AFTER_S := 4.0
const LOOKS_DOWN_RAD := 0.24
const TURNS_TO_THE_SIGHT_RAD_S := 0.15
const TIME_OUT_S := 240.0
const ANIMATION := "eva_mag_stand"

var ops
var spec: Dictionary
var lanes: WfTransportLanes
var flight: WfTransportFlight
var model: Node3D
var state := State.MOORED
var place := {}                      # {id, title, p, look}: where the ride goes
var refills_s := 0.0
var rides := 0
var _solid := StaticBody3D.new()
var _solid_shape := CollisionShape3D.new()
var _cradle := Transform3D.IDENTITY
var _set_down := Vector3.ZERO        # the drone's middle where the astronaut gets off
var _arrival_axes := Basis.IDENTITY
var _lock_middle := Vector3.ZERO     # its middle when the boots lock
var _lock_axes := Basis.IDENTITY
var _astronaut_way: Array = []       # where the astronaut flies first when there is no room for the drone; the last point is where they wait
var _in_state_s := 0.0
var _turns_to = null                 # Basis: the sight that the astronaut turns to after the drone has left
var _seat_from := Transform3D.IDENTITY
var _up := Vector3.UP
var _stops := false
var _next_place := {}
var _called_to := {}                 # a call that waits until the drone has filled up or stands free
var _after_the_bottles := false
var refused := ""
var _view_before_m := 0.0

func _init(o) -> void:
	ops = o
	spec = ops.pkg["transport"]
	lanes = WfTransportLanes.new(ops, spec)
	flight = WfTransportFlight.new(spec, float(ops.pkg["gas"]["ve_m_s"]))
	var drawing := WfTransportDroneModel.new(spec)
	model = drawing.drone()
	ops.add_child(model)
	model.add_child(WfTransportJets.new(flight, drawing.nozzles))
	var out := WfEvaPkg.v(spec["cradle"]["out"]).normalized()
	_up = out
	var frame := Basis(out.cross(Vector3.RIGHT).normalized(), out, Vector3.RIGHT)
	_cradle = Transform3D(frame, (lanes.nodes[lanes.moored] as Vector3) - out * float(spec["centre_above_deck_m"]))
	var stand := drawing.cradle(float(spec["cradle"]["deck_above_tank_m"]))
	ops.add_child(stand)
	stand.global_transform = _cradle
	var deck := WfEvaPkg.v(spec["deck_m"])
	var box := BoxShape3D.new()
	box.size = Vector3(deck.x, 0.66, deck.z)
	_solid_shape.shape = box
	_solid_shape.position = Vector3(0, -0.33, 0)
	_solid.name = "TRANSPORT_DRONE"
	_solid.collision_layer = LAYER_TRANSPORT
	_solid.collision_mask = 0
	_solid.add_child(_solid_shape)
	ops.add_child(_solid)
	ops.suit.collision_mask |= LAYER_TRANSPORT
	ops.drone.collision_mask |= LAYER_TRANSPORT
	stow()

## Back in its cradle, full: at every fresh start of the training.
func stow() -> void:
	if engaged():
		_let_the_astronaut_go()
	state = State.MOORED
	place = {}
	_next_place = {}
	_called_to = {}
	_after_the_bottles = false
	_stops = false
	refills_s = 0.0
	flight.tank.training_reset()
	flight.carries_kg = 0.0
	flight.stand_at(_cradle)
	_solid_shape.disabled = false
	_draw()

# ---- what the map, the HUD and the other tools ask ---------------------------------------------------------------------------------------------

func riding() -> bool:
	return state == State.RIDING

## The astronaut and the drone have a common way: from the call until the boots are free again.
func engaged() -> bool:
	return state in [State.COMING, State.RISING, State.RIDING]

## A call waits until the drone has filled up or stands free.
func is_waited_for() -> bool:
	return not engaged() and not _called_to.is_empty()

func has_a_card() -> bool:
	return engaged() or is_waited_for()

func shown() -> bool:
	return state != State.MOORED

func position() -> Vector3:
	return flight.middle

## Where the rider's camera looks: along the course and a little down, where the ship goes by.
func course() -> Basis:
	return flight.axes * Basis(Vector3.RIGHT, LOOKS_DOWN_RAD)

## Why the drone cannot take the astronaut to a place now, in one sentence; "" when it can.
func can_ride_to(to: Dictionary) -> String:
	var why := _refusal_now()
	if why != "" or riding():
		return why
	var goal := WfEvaPkg.v(to["p"]) if to["p"] is Array else to["p"] as Vector3
	if goal.distance_to(ops.suit.global_position) < NOT_THERE_WITHIN_M:
		return "You are there already."
	if _set_down_at(goal) == Vector3.INF:
		return "The transport drone does not fit in there."
	return ""

func _refusal_now() -> String:
	if ops.ring_exit.on() or ops.airlock.inside():
		return "The transport drone waits outside the airlock."
	if ops.frame_mode != "DRIFT":
		return "The transport drone flies only while the ship drifts."
	if WfAssignments.under_way() != "" or WfInspection.active() or ops.scenario.running:
		return "Finish your task first, then the transport drone takes you anywhere."
	if ops.active != "suit":
		return "Steer the astronaut first (%s)." % ops.key("evaops.astronaut")
	if not ops.docked and not ops.drone_parked:
		return "Your own drone is out: dock it first (%s)." % ops.key("evaops.dock")
	return ""

## Calls the drone and rides to a place. False, with the reason said and kept in `refused`, when it cannot.
func ride_to(to: Dictionary) -> bool:
	refused = can_ride_to(to)
	if refused != "":
		ops.say(refused, false)
		return false
	if riding():
		_next_place = to
		_stops = true
		flight.set_way(flight.way_to_a_stop())
		ops.say("New goal: %s." % to["title"])
		return true
	if engaged():
		place = to
		_shows_the_place_as_next()
		_choose_the_set_down()
		return true
	if ops.refill_drone.is_beside():
		_called_to = to
		_after_the_bottles = true
		ops.say("The transport drone comes as soon as your bottles are changed.")
		return true
	if refills_s > 0.0 or state == State.BACKING_OFF or state == State.GOING_HOME and flight.tank.fraction() < GOES_HOME_BELOW:
		_comes_later(to)
		return true
	place = to
	if not _meets_the_astronaut():
		place = {}
		return _refuses("There is no room for the transport drone here. Fly away from the ship a little and call it again.")
	_choose_the_set_down()
	if not _has_nitrogen_for_it():
		place = {}
		_astronaut_way = []
		if flight.tank.fraction() > 0.99:
			return _refuses("%s is too far for the transport drone." % to["title"])
		_go_home()
		_comes_later(to)
		return true
	_begin_the_call()
	return true

func _refuses(why: String) -> bool:
	refused = why
	ops.say(why, false)
	return false

func _shows_the_place_as_next() -> void:
	ops.tour.choose(ops.flight_goal.stop_of(place["id"]))

func _comes_later(to: Dictionary) -> void:
	_called_to = to
	ops.say("The transport drone comes back in a moment." if state == State.BACKING_OFF else "The transport drone fills up with nitrogen first, then it comes.")

func _answers_the_call() -> void:
	if _called_to.is_empty():
		return
	var to := _called_to
	_called_to = {}
	_after_the_bottles = false
	ride_to(to)

func ride_to_the_next_stop() -> void:
	var cp: Dictionary = ops.tour.checkpoints[ops.tour.suggested]
	ride_to({"id": cp["id"], "title": cp["title"], "p": cp["p"], "look": cp["look"]})

const STAYS_USABLE := ["evaops.map", "evaops.details", "evaops.camera", "evaops.fast", "evaops.guide", "evaops.training", "evaops.scenario", "evaops.reset",
	"evaops.checkpoint", "evaops.frame", "evaops.vertical", "evaops.look_around"]

## While it carries the astronaut or comes for them, every other tool waits.
func takes(id: String) -> bool:
	if id == ACTION:
		if engaged():
			call_off()
		elif not _called_to.is_empty():
			_called_to = {}
			_after_the_bottles = false
			ops.say("Called off.")
		else:
			ride_to_the_next_stop()
		return true
	if not engaged() or id in STAYS_USABLE:
		return false
	if id == "evaops.go":
		call_off()
	else:
		ops.say("The transport drone has you. %s first." % ops.key(ACTION), false)
	return true

## The visitor wants off: riding, it brakes and lets go there; before that, the call ends.
func call_off() -> void:
	if riding():
		if not _stops:
			_stops = true
			_next_place = {}
			flight.set_way(flight.way_to_a_stop())
			ops.say("It stops. You get off here.")
		return
	_let_the_astronaut_go()
	ops.suit_ctl.hold_pos = false
	ops.say("Called off. The transport drone waits.")
	if state == State.RISING:
		_back_off()
	else:
		flight.set_way(flight.way_to_a_stop())
		_enter(State.WAITING)
	place = {}

func buttons() -> Array:
	return [[ACTION, button_label(), "primary_game"]]

func button_label() -> String:
	if riding():
		return "Get off"
	return "Call it off" if has_a_card() else "Ride there"

func header() -> String:
	return "TRANSPORT DRONE · %s" % _goal()

func _goal() -> String:
	return str((_called_to if is_waited_for() else place).get("title", ""))

func card() -> String:
	if riding():
		return "%s\n%s\n%s gets you off · %s map · %s all keys" % [header(), brief(), ops.key(ACTION), ops.key("evaops.map"), ops.key("evaops.details")]
	return "%s\n%s\n%s calls it off" % [header(), brief(), ops.key(ACTION)]

func brief() -> String:
	var times := int(Engine.time_scale)
	var fast := " · time ×%d" % times if times > 1 else ""
	if riding():
		if _stops:
			return "It stops"
		return "%d m to go · %.1f m/s%s" % [roundi(flight.remaining_m()), flight.moves_m_s.length(), fast]
	if _after_the_bottles:
		return "Your bottles are changed first: let go of the %s" % WfInput.movers()
	if is_waited_for() and state == State.WAITING:
		return "It cannot pass you here: fly a little aside"
	if is_waited_for():
		return "It fills up with nitrogen first%s" % fast if state != State.BACKING_OFF else "It comes back in a moment"
	if state == State.RISING:
		return "It comes up under your boots: keep still"
	return "It comes to you: %d m away%s" % [roundi(flight.remaining_m()), fast]

func compact_card() -> String:
	return "%s\n%s" % [("Riding to: %s" if riding() else "Transport drone to: %s") % _goal(), brief()]

func waypoint() -> Dictionary:
	if riding():
		return {"p": _set_down, "label": str(place["title"]), "distance_m": flight.remaining_m(), "note": ""}
	return {"p": flight.middle, "label": "Transport drone", "distance_m": flight.middle.distance_to(ops.suit.global_position), "note": ""}

func record() -> Dictionary:
	return {"state": State.keys()[state], "to": place.get("id", ""), "left_m": snappedf(flight.remaining_m(), 0.1), "v": snappedf(flight.moves_m_s.length(), 0.01),
		"n2": snappedf(flight.tank.fraction(), 0.001), "rides": rides}

# ---- the plan ----------------------------------------------------------------------------------------------------------------------------------

## The rider's mass centre from the drone's middle, in the drone's axes.
func _rider_offset() -> Vector3:
	return WfEvaPkg.v(spec["feet_m"]) + ops.body_offset() - Vector3(0, float(spec["centre_above_deck_m"]), 0)

func _suit_axes() -> Basis:
	return ops.suit.global_transform.basis.orthonormalized()

## Where the drone's boots plate meets the astronaut: where they float, or the nearest place on their way out that has room for it.
func _meets_the_astronaut() -> bool:
	var here: Vector3 = ops.suit.global_position
	var now := _suit_axes()
	var middle := here - now * _rider_offset()
	_astronaut_way = [here]
	if lanes.has_room(middle):
		var below := middle - now.y * float(spec["waits_below_m"])
		if lanes.is_clear(below, middle):
			var way := lanes.way(flight.middle, below)
			if not way.is_empty() and _keeps_below(way, here):
				_meet_at(middle, now, way)
				return true
		if _backs_in_at(middle, [here]):
			return true
	return _meets_along([here, lanes.nodes[lanes.hatch]]) or _meets_along(_way_out_from(here)) or _meets_past_a_corner(here)

## From between tanks and struts, where no straight flight leads out: to an open lane directly or after one sidestep.
func _meets_past_a_corner(here: Vector3) -> bool:
	var lanes_near := lanes.nearest_nodes_with_room(here, LANES_TRIED)
	if lanes_near.any(func(node): return _meets_along([here, node])):
		return true
	for step_m in SIDESTEPS_M:
		for side: Vector3 in _all_round():
			var corner: Vector3 = here + side * step_m
			if ops.tour._clear(here, corner, ASTRONAUT_NEEDS_M) and lanes_near.any(func(node): return _meets_along([here, corner, node])):
				return true
	return false

static func _all_round() -> Array:
	var out := []
	for x in [-1, 0, 1]:
		for y in [-1, 0, 1]:
			for z in [-1, 0, 1]:
				if x != 0 or y != 0 or z != 0:
					out.append(Vector3(x, y, z).normalized())
	return out

func _keeps_below(way: Array, here: Vector3) -> bool:
	var least := (way[-1] as Vector3).distance_to(here) - 0.05
	return range(1, way.size()).all(func(i): return WfTransportLanes.passes(way[i - 1], way[i], here) >= least)

func _way_out_from(here: Vector3) -> Array:
	var node := lanes.nearest_node_with_room(here, INF)
	var index: int = lanes.nodes.find(node)
	return ops.tour.path_to({"p": node, "node": index}) if index >= 0 and index < (ops.pkg["tour"]["nodes"] as Array).size() else [here, node]

func _meets_along(route: Array) -> bool:
	var flown := [route[0]]
	for i in range(1, route.size()):
		var from: Vector3 = route[i - 1]
		var to: Vector3 = route[i]
		if not ops.tour._clear(from, to, ASTRONAUT_NEEDS_M):
			return false
		var steps := maxi(1, ceili(from.distance_to(to) / LOOKS_FOR_ROOM_EVERY_M))
		for k in range(1, steps + 1):
			var at := from.lerp(to, float(k) / steps)
			if lanes.has_room(at) and _backs_in_at(at, flown):
				return true
		flown.append(to)
	return false

## It comes along its lane and backs in under the astronaut, who looks out along the way it came.
func _backs_in_at(middle: Vector3, astronaut_flies: Array) -> bool:
	var way := lanes.way(flight.middle, middle)
	if way.size() < 2:
		return false
	var before: Vector3 = way[-2]
	var outward := (before - middle).normalized()
	var length := minf(BACKS_IN_FROM_M, before.distance_to(middle))
	if length < BACKS_IN_FROM_M:
		return false
	var axes := _looking(outward, middle)
	var wait_at := middle + axes * _rider_offset()
	if not ops.tour._clear(astronaut_flies[-1], wait_at, ASTRONAUT_NEEDS_M):
		return false
	way[-1] = middle + outward * length
	_astronaut_way = astronaut_flies + [wait_at]
	_meet_at(middle, axes, way)
	return true

func _meet_at(middle: Vector3, axes: Basis, way: Array) -> void:
	_lock_middle = middle
	_lock_axes = axes
	flight.set_way(way)

func _set_down_at(goal: Vector3) -> Vector3:
	return goal if lanes.has_room(goal) else lanes.nearest_node_with_room(goal, SET_DOWN_WITHIN_M)

func _choose_the_set_down() -> void:
	_set_down = _set_down_at(place["p"])

func _has_nitrogen_for_it() -> bool:
	var cradle: Vector3 = lanes.nodes[lanes.moored]
	var kg: float = flight.cost(flight.way, 0.0)["kg"] + flight.cost(lanes.way(_lock_middle, _set_down), ops.suit.total_mass())["kg"] \
		+ flight.cost(lanes.way(_set_down, cradle), 0.0)["kg"]
	return kg * float(spec["return_margin"]) < flight.tank.usable()

func _begin_the_call() -> void:
	ops.hud.begin()
	ops.refill_drone.comes_after_the_ride()
	_shows_the_place_as_next()
	ops.tour.stop_travel()
	ops.tour.look_around()
	ops.let_go_for_flight()
	ops.stick_view.leads = false
	ops.suit_ctl.mode = WfEvaControl.Mode.ASSIST
	ops.suit_ctl.hold_pos = false
	_view_before_m = ops.cam_dist
	_solid_shape.disabled = true
	var seconds: float = flight.cost(flight.way, 0.0)["s"]
	ops.say("The transport drone comes%s: about %d s." % [" from its cradle on the tank" if state == State.MOORED else "", roundi(seconds / 5.0 + 1.0) * 5])
	_enter(State.COMING)

func _enter(s: State) -> void:
	state = s
	_in_state_s = 0.0

# ---- one step ----------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	_in_state_s += dt
	if _after_the_bottles and not ops.refill_drone.is_beside():
		_answers_the_call()
	match state:
		State.MOORED:
			_fill_up(dt)
			return
		State.COMING:
			_come(dt)
		State.RISING:
			_rise(dt)
		State.RIDING:
			_ride(dt)
		State.BACKING_OFF:
			flight.turn(dt, flight.axes)
			if flight.fly(dt, float(spec["near_speed_m_s"])):
				_wait_or_go_home()
		State.WAITING:
			flight.fly(dt, float(spec["near_speed_m_s"]))
			flight.turn(dt, _looking(flight.axes.z, flight.middle))
			if is_waited_for() and not _after_the_bottles and _in_state_s > TRIES_AGAIN_AFTER_S:
				_go_home()
		State.GOING_HOME:
			_fly_home(dt)
	_solid_shape.disabled = engaged() or state == State.BACKING_OFF
	_draw()

func _fill_up(dt: float) -> void:
	if refills_s <= 0.0:
		return
	refills_s = maxf(0.0, refills_s - dt)
	if refills_s <= 0.0:
		flight.tank.training_reset()
		_answers_the_call()

func _come(dt: float) -> void:
	var from_the_astronaut := flight.middle.distance_to(_lock_middle)
	var limit := minf(_limit_near_the_ship(), flight.slows_towards(from_the_astronaut - NEAR_THE_ASTRONAUT_M, float(spec["near_speed_m_s"])))
	var here := flight.fly(dt, limit)
	var target := _lock_axes if flight.remaining_m() < TURNS_TO_THE_PLACE_WITHIN_M else _looking(flight.ahead(), flight.middle)
	var off := flight.turn(dt, target)
	if here and off < FACING_ALIKE_RAD and _astronaut_waits():
		_enter(State.RISING)

func _astronaut_waits() -> bool:
	return _astronaut_way.size() <= 1 and ops.suit.global_position.distance_to(_astronaut_way[0]) < ASTRONAUT_IN_PLACE_M \
		and ops.suit.linear_velocity.length() < ASTRONAUT_AT_REST_M_S and WfEvaBody.rotation_vector(_suit_axes(), _lock_axes).length() < FACING_ALIKE_RAD

func _rise(dt: float) -> void:
	var now := _suit_axes()
	flight.turn(dt, now)
	var goal: Vector3 = ops.suit.global_position - now * _rider_offset()
	if flight.close_in(dt, goal, float(spec["rise_speed_m_s"])) < LOCKED_M:
		_lock_the_boots()
	elif _in_state_s > TIME_OUT_S:
		call_off()

func _lock_the_boots() -> void:
	_seat_from = flight.deck().affine_inverse() * (ops.suit.global_transform as Transform3D).orthonormalized()
	ops.suit.held = true
	ops.suit.carried_speed_max_m_s = HELD_SPEED_MAX_M_S
	ops.hold_id = ""
	ops.view_is_chosen = false
	flight.carries_kg = ops.suit.total_mass()
	_enter(State.RIDING)
	_carry_the_astronaut()
	_set_off()
	rides += 1
	ops.say("Boots locked. Off to: %s. Look around on the way." % place["title"])
	ops.scenario_event("transport:on")

func _set_off() -> void:
	_stops = false
	var way := lanes.way(flight.middle, _set_down)
	flight.set_way(way if way.size() > 1 else [flight.middle, flight.middle])
	_arrival_axes = _axes_at_the_place()

## The rider looks at what the place shows, if the drone can then leave them; else out along the way it came.
func _axes_at_the_place() -> Basis:
	_turns_to = null
	if place.has("look") and _set_down.distance_to(place["p"]) < 0.1:
		var facing := _looking(((place["look"] as Vector3) - (place["p"] as Vector3)).normalized(), _set_down)
		if _can_leave(facing):
			return facing
		_turns_to = facing
	var way := flight.way
	return _looking(((way[-2] as Vector3) - (way[-1] as Vector3)).normalized(), _set_down) if way.size() > 1 else flight.axes

func _can_leave(axes: Basis) -> bool:
	return _way_off(axes, _set_down, _set_down + axes * _rider_offset(), PASSES_THE_ASTRONAUT_M + 0.3) != Vector3.ZERO

func _ride(dt: float) -> void:
	if _in_state_s > SETS_OFF_AFTER_S:
		var there := flight.fly(dt, _limit_near_the_ship())
		var target := flight.axes if _stops else _arrival_axes if flight.remaining_m() < TURNS_TO_THE_PLACE_WITHIN_M else _looking(flight.ahead(), flight.middle)
		var off := flight.turn(dt, target)
		if there and _stops and not _next_place.is_empty():
			place = _next_place
			_next_place = {}
			_shows_the_place_as_next()
			_choose_the_set_down()
			_set_off()
		elif there and off < FACING_ALIKE_RAD:
			_get_off()
			return
	_carry_the_astronaut()

func _carry_the_astronaut() -> void:
	var stands := Transform3D(Basis.IDENTITY, WfEvaPkg.v(spec["feet_m"]) + ops.body_offset())
	ops.suit.carried_to = flight.deck() * _seat_from.interpolate_with(stands, smoothstep(0.0, 1.0, _in_state_s / LOCKS_OVER_S))

func _get_off() -> void:
	var stopped_on_the_way := _stops
	_let_the_astronaut_go()
	ops.suit_ctl.hold_pos = true
	ops.suit_ctl.hold_point = ops.suit.global_position
	ops.suit_ctl.face(_suit_axes())
	var at := place
	_back_off()
	if stopped_on_the_way:
		ops.say("You are free. The transport drone waits near you.")
	else:
		ops.tour.brought_to(str(at["id"]), _arrival_axes)
		var left: float = ops.suit.global_position.distance_to(at["p"])
		ops.say("%s. You are free." % at["title"] if left < NOT_THERE_WITHIN_M
			else "It fits no closer. %s is %d m from here: fly the rest yourself." % [at["title"], roundi(left)])
	place = {}
	ops.scenario_event("transport:off")

func _let_the_astronaut_go() -> void:
	ops.suit.held = false
	ops.suit.carried_to = null
	ops.suit.carried_speed_max_m_s = WfEvaBody.CARRIED_SPEED_MAX_M_S
	ops.suit.linear_velocity = Vector3.ZERO
	ops.suit.angular_velocity = Vector3.ZERO
	flight.carries_kg = 0.0
	ops.tour.release_time()
	if _view_before_m > 0.0:
		ops.cam_dist = _view_before_m
		_view_before_m = 0.0

## The first straight metres away from the rider, down from under the boots or on ahead, to where a way home is open.
func _way_off(axes: Basis, from: Vector3, astronaut: Vector3, passes_at_m := PASSES_THE_ASTRONAUT_M) -> Vector3:
	for off in [-axes.y * LEAVES_DOWNWARD_M, axes.z * LEAVES_AHEAD_M]:
		if lanes.is_clear(from, from + off) and not _way_home_from(from + off, astronaut, passes_at_m).is_empty():
			return off
	return Vector3.ZERO

func _back_off() -> void:
	var off := _way_off(flight.axes, flight.middle, ops.suit.global_position)
	var clear_of_them := flight.middle + off
	var way := [flight.middle, clear_of_them]
	var far := float(spec["backs_off_m"])
	var sides := [-flight.axes.z - flight.axes.y * 0.3, flight.axes.x, -flight.axes.x, -flight.axes.y, flight.axes.z]
	var waits := sides.map(func(side): return clear_of_them + (side as Vector3).normalized() * far).filter(func(p): return off != Vector3.ZERO and lanes.is_clear(clear_of_them, p))
	for p in waits:
		if not _way_home_from(p).is_empty():
			way.append(p)
			break
	flight.set_way(lanes.rounded(way))
	_enter(State.BACKING_OFF)

## Where the drone could only leave straight ahead, the astronaut turns to the sight once it has gone.
func _show_the_place() -> void:
	if _turns_to != null and ops.tour.viewing >= 0 and ops.stick_out < STICK_AT_REST and not ops.suit.held:
		ops.tour.view_facing = _turns_to
		ops.suit_ctl.face(_turns_to, TURNS_TO_THE_SIGHT_RAD_S)
	_turns_to = null

func _wait_or_go_home() -> void:
	_show_the_place()
	var is_in_the_way := flight.middle.distance_to(lanes.nodes[lanes.hatch]) < NEAR_THE_HATCH_M
	if is_in_the_way or flight.tank.fraction() < GOES_HOME_BELOW:
		_go_home()
	else:
		_enter(State.WAITING)
		_answers_the_call()

func _go_home() -> void:
	if state == State.MOORED:
		refills_s = float(spec["refill_s"])
		return
	var way := _way_home_from(flight.middle)
	if way.is_empty():
		_enter(State.WAITING)
		return
	flight.set_way(way)
	_enter(State.GOING_HOME)

func _way_home_from(from: Vector3, astronaut: Vector3 = ops.suit.global_position, passes_at_m := PASSES_THE_ASTRONAUT_M) -> Array:
	return lanes.way_round(astronaut, passes_at_m, from, lanes.nodes[lanes.moored])

func _fly_home(dt: float) -> void:
	var cradle: Vector3 = lanes.nodes[lanes.moored]
	if _astronaut_is_ahead():
		flight.set_way(flight.way_to_a_stop())
		_enter(State.WAITING)
		return
	var there := flight.fly(dt, minf(_limit_near_the_ship(), flight.slows_towards(flight.middle.distance_to(cradle) - NEAR_THE_CRADLE_M, float(spec["near_speed_m_s"]))))
	var off := flight.turn(dt, _cradle.basis if flight.remaining_m() < TURNS_TO_THE_PLACE_WITHIN_M else _looking(flight.ahead(), flight.middle))
	if there and off < 0.02:
		flight.stand_at(_cradle)
		refills_s = float(spec["refill_s"]) * (1.0 - flight.tank.fraction())
		_enter(State.MOORED)

func _astronaut_is_ahead() -> bool:
	var stops_at: Vector3 = flight.way_to_a_stop()[-1]
	return WfTransportLanes.passes(flight.middle, stops_at, ops.suit.global_position) < PASSES_THE_ASTRONAUT_M - 0.3

func _limit_near_the_ship() -> float:
	return flight.slows_towards(flight.middle.distance_to(lanes.nodes[lanes.hatch]) - NEAR_THE_HATCH_M, float(spec["near_speed_m_s"]) * 1.5)

## Nose along a direction, deck away from the ship.
func _looking(forward: Vector3, at: Vector3) -> Basis:
	var out := Vector3(0, at.y, at.z)
	if out.length() > 1.0 and absf(out.normalized().dot(forward)) < 0.9:
		_up = out.normalized()
	elif absf(_up.dot(forward)) > 0.95:
		_up = Vector3.RIGHT if absf(forward.x) < 0.9 else flight.axes.y
	var x := _up.cross(forward).normalized()
	return Basis(x, forward.cross(x), forward)

func _draw() -> void:
	model.global_transform = flight.deck()
	_solid.global_transform = flight.deck()

# ---- the astronaut while the drone comes -------------------------------------------------------------------------------------------------------

func steers_the_suit() -> bool:
	return engaged()

## Stays where the drone will meet them, or flies there first; any push on the stick takes the controls back.
func fly_the_suit(t_in: Vector3) -> void:
	if riding():
		return
	if t_in.length() > WfExteriorTour.STICK_TAKES_OVER:
		call_off()
		return
	var suit: WfEvaBody = ops.suit
	if WfEasyFlight.on:
		suit.alloc.strength = float(ops.easy.spec["thruster_strength"])
	if _astronaut_way.size() > 1 and suit.global_position.distance_to(_astronaut_way[0]) < ASTRONAUT_IN_PLACE_M:
		_astronaut_way.pop_front()
	ops.suit_ctl.step_goto(_astronaut_way[0], Vector3.ZERO, -_lock_axes.z, ASTRONAUT_FLIES_M_S, _lock_axes.y)

## Time runs fast on the long stretches, slower on the ride than on the drone's way to the astronaut.
func pace(dt: float) -> void:
	var long := flight.remaining_m() > LONG_STRETCH_FROM_M and not _stops
	if is_waited_for():
		long = state in [State.MOORED, State.GOING_HOME] and ops.stick_out < STICK_AT_REST and ops.suit.linear_velocity.length() < WAITS_STILL_M_S
	if state == State.COMING:
		long = long and _astronaut_way.size() <= 1
	ops.tour.pace(dt, ops.suit, long, float(spec["fast_forward_riding" if riding() else "fast_forward_coming"]))

func view_distance_m(now_m: float, dt: float) -> float:
	return lerpf(now_m, RIDING_VIEW_M, minf(1.0, dt * 1.5))
