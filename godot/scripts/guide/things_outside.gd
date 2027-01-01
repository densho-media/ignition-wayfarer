class_name WfThingsOutside
extends WfThings
## The things of the spacewalk: the parts of the ship the flight round it stops at, the airlock, the equipment station with its drone, the fixtures
## to check and the way in through a ring.

const STOPS_SEEN_FROM_M := 170.0
const NEAR_THINGS_SEEN_FROM_M := 25.0
const FIXTURES_SEEN_FROM_M := 8.0
const SURFACE_BEFORE_IT_M := 4.0

var ops: WfEvaOps

func _init(of: WfEvaOps) -> void:
	ops = of
	for cp in ops.tour.checkpoints:
		if cp["kind"] != "home":
			_gather_the_stop(cp)
	_near("airlock", "Main airlock", "go inside", "inside", ops.world.exit_hold["p"])
	_near("station", "Equipment station", "drone and nitrogen", "tank", ops.world.station["rack"])
	for hold in ops.world.holds:
		if hold["kind"] in WfEvaWorld.FIXTURES:
			_near(hold["id"], "Fixture", "check it", "inspect", hold["p"]).seen_from_m = FIXTURES_SEEN_FROM_M
	var drone := _near("drone", "Drone", "steer it", "drone", Vector3.ZERO)
	drone.follows = func(): return ops.drone.global_position
	drone.shown_if = func(): return ops.active == "suit" and not ops.docked and not ops.drone_parked and not ops.refill_drone.under_way()

func _gather_the_stop(cp: Dictionary) -> void:
	var stop := add(WfThing.make(cp["id"], "stop", cp["title"], "fly closer", "look", WfThing.SHIP, cp["p"]))
	stop.seen_from_m = STOPS_SEEN_FROM_M
	stop.shown_if = func(): return not _is_next_or_here(cp)
	stop.tried_if = func(): return ops.tour.is_done(cp)

## The pointer already names the next stop, and the words on the screen the one the visitor is at.
func _is_next_or_here(cp: Dictionary) -> bool:
	return ops.tour.checkpoints.find(cp) in [ops.tour.suggested, ops.tour.viewing]

func _near(id: String, title: String, invites: String, icon: String, at: Vector3) -> WfThing:
	var thing := add(WfThing.make(id, "station", title, invites, icon, WfThing.SHIP, at))
	thing.seen_from_m = NEAR_THINGS_SEEN_FROM_M
	return thing

func _body() -> Vector3:
	return ops.suit.global_position if ops.active == "suit" else ops.drone.global_position

func from_m(thing: WfThing) -> float:
	return _body().distance_to(thing.here())

func is_hidden(thing: WfThing) -> bool:
	var to := thing.here()
	var hit := ops.ray(ops.cam.global_position, to)
	return not hit.is_empty() and (hit["position"] as Vector3).distance_to(to) > SURFACE_BEFORE_IT_M

func at_hand() -> WfThing:
	if ops.active == "drone":
		var target := ops._inspect_target()
		return by_id(target["id"]) if not target.is_empty() else null
	if ops.suit.held and ops._holds_fixture():
		return by_id(ops.hold_id)
	return null

func rests() -> bool:
	return ops.map_is_open() or ops.opening.is_on() or ops.airlock.inside() or ops.ring_exit.on() or ops.scenario.running or ops.transport.engaged() or ops.way_in.on \
		or ops.tour.touring and not ops.tour.guide_on
