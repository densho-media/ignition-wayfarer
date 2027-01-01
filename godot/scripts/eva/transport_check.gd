class_name WfTransportCheck
extends RefCounted
## The part of the EVA Operations check that rides the transport drone (EVA_ONLY=transport): from the hatch to every stop, off on the way,
## called off, back to its cradle, and every refusal. Run by WfEvaCheck.

const LONGEST_RIDE_S := 260.0
const LOOKS_EVERY_STEPS := 6
const RIDER_MOVES_MOST_M := 0.02

var check: WfEvaCheck
var ops
var drone: WfTransportDrone
var touched: Array = []
var bumped := {}

func _init(c: WfEvaCheck) -> void:
	check = c
	ops = c.ops
	drone = ops.transport

func run() -> void:
	await _start()
	await _to_every_stop()
	await _gets_off_on_the_way()
	await _is_called_off()
	await _fills_up_first()
	await _refuses()
	check._clear()
	ops.start_free(false)
	await check._steps(5)

func _start() -> void:
	ops.start_free(false)
	ops.refill()
	ops.start_tour()
	ops.tour.wait_before_the_hatch()
	ops.suit.max_contact_speed = 0.0
	await check._steps(5)

func _stop(i: int) -> Dictionary:
	var cp: Dictionary = ops.tour.checkpoints[i]
	return {"id": cp["id"], "title": cp["title"], "p": cp["p"], "look": cp["look"]}

## The drone with its rider is a ball that never touches the ship; in its cradle it may.
func _touches_the_ship() -> bool:
	return drone.flight.middle.distance_to(drone.lanes.nodes[drone.lanes.moored]) > 3.0 and not WfFlightTube.is_free(ops.get_world_3d().direct_space_state,
		drone.flight.middle, drone.flight.middle + Vector3(0.01, 0, 0), float(drone.spec["body_radius_m"]), WfEvaWorld.LAYER_WORLD)

func _watched(done: Callable, max_s := LONGEST_RIDE_S) -> float:
	var began: float = ops.t_sim
	var n := 0
	while not done.call() and ops.t_sim - began < max_s:
		await check._steps(1)
		n += 1
		if ops.suit.max_contact_speed > 0.0 and bumped.is_empty():
			bumped = {"at": ops.suit.global_position.snappedf(0.1), "with": ops.suit.contact_with, "state": drone.record()}
		if n % LOOKS_EVERY_STEPS == 0 and _touches_the_ship():
			touched.append([drone.record()["state"], drone.place.get("id", ""), drone.flight.middle.snappedf(0.1)])
	return ops.t_sim - began if done.call() else -1.0

func _to_every_stop() -> void:
	var rides := []
	var whole := 0
	var most_slip := 0.0
	var short := false
	for i in ops.tour.checkpoints.size():
		var to := _stop(i)
		var gas: float = drone.flight.tank.n2_kg
		if not drone.ride_to(to):
			rides.append({"to": to["id"], "refused": drone.can_ride_to(to)})
			continue
		var came_s := await _watched(func(): return drone.riding())
		var began: float = ops.t_sim
		var ticks := Time.get_ticks_msec()
		while drone.riding() and ops.t_sim - began < LONGEST_RIDE_S:
			await _watched(func(): return not drone.riding(), 1.0)
			if drone.riding() and drone._in_state_s > 1.5:
				var seat: Vector3 = drone.flight.deck() * (WfEvaPkg.v(drone.spec["feet_m"]) + ops.body_offset())
				most_slip = maxf(most_slip, seat.distance_to(ops.suit.global_position) - drone.flight.moves_m_s.length() * 0.04)
		short = short or drone.flight.gas_short
		var is_there: bool = ops.suit.global_position.distance_to(to["p"]) < float(ops.pkg["tour"]["reach_m"])
		whole += int(is_there)
		await check._steps(120)
		rides.append({"to": to["id"], "came_s": snappedf(came_s, 0.1), "ride_s": snappedf(ops.t_sim - began - 2.0, 0.1), "kg": snappedf(gas - drone.flight.tank.n2_kg, 0.1),
			"off_m": snappedf(ops.suit.global_position.distance_to(to["p"]), 0.1), "there": is_there, "viewing": ops.tour.record()["viewing"], "ms": Time.get_ticks_msec() - ticks})
	check._ok("transport_to_every_stop", whole == ops.tour.checkpoints.size() and ops.tour.complete(), {"rides": rides})
	check._ok("transport_keeps_clear", touched.is_empty() and ops.suit.max_contact_speed == 0.0, {"touched": touched.slice(0, 8), "of": touched.size(), "contact_m_s": ops.suit.max_contact_speed, "with": ops.suit.contact_with, "bumped": bumped})
	check._ok("transport_rider_stays_in_place", most_slip < RIDER_MOVES_MOST_M, {"most_m": snappedf(most_slip, 0.001)})
	check._ok("transport_nitrogen", not short and absf(drone.flight.tank.ledger_error()) < 1e-6, {"ledger": drone.flight.tank.ledger_error()})

func _gets_off_on_the_way() -> void:
	await _start()
	drone.ride_to(_stop(6))
	await _watched(func(): return drone.riding())
	await _watched(func(): return drone.flight.moves_m_s.length() > 2.0)
	ops.do_action(WfTransportDrone.ACTION)
	var s := await _watched(func(): return not drone.riding(), 60.0)
	check._ok("transport_stops_on_the_way", s > 0.0 and not ops.suit.held and ops.suit.linear_velocity.length() < 0.1 and Engine.time_scale == 1.0,
		{"s": snappedf(s, 0.1), "v": ops.suit.linear_velocity.length(), "state": drone.record()["state"]})
	await _watched(func(): return drone.state == WfTransportDrone.State.WAITING, 40.0)
	var again := drone.ride_to(_stop(0))
	var came := await _watched(func(): return drone.riding(), 60.0)
	check._ok("transport_comes_again_from_near", again and came > 0.0 and came < 45.0, {"came_s": snappedf(came, 0.1)})

func _is_called_off() -> void:
	await _start()
	drone.ride_to(_stop(1))
	await check._steps(120)
	check.t_in = Vector3(0, 0, 1)
	await check._steps(3)
	check.t_in = Vector3.ZERO
	check._ok("transport_stick_calls_it_off", not drone.engaged() and not ops.suit.held and Engine.time_scale == 1.0, drone.record())

func _fills_up_first() -> void:
	drone.flight.tank.draw(drone.flight.tank.usable() * 0.8)
	var called := drone.ride_to(_stop(6))
	var s := await _watched(func(): return drone.engaged())
	check._ok("transport_fills_up_first", called and s > 0.0 and drone.flight.tank.fraction() == 1.0, {"s": snappedf(s, 0.1)})

func _refuses() -> void:
	await _start()
	var why := {"there": drone.can_ride_to(_stop(9))}
	ops.set_frame("BURN_HP")
	why["thrust"] = drone.can_ride_to(_stop(1))
	ops.set_frame("DRIFT")
	await _start()
	ops.start_free(false)
	ops.undock()
	why["own_drone_out"] = drone.can_ride_to(_stop(1))
	ops.start_free(false)
	why["docked"] = drone.can_ride_to(_stop(1))
	check._ok("transport_refusals", why["there"] != "" and why["thrust"] != "" and why["own_drone_out"] != "" and why["docked"] == "", why)
