class_name WfTransportCheck
extends RefCounted
## The part of the EVA Operations check that rides the transport drone (EVA_ONLY=transport): from the hatch to every stop, off on the way,
## called off, back to its cradle, and every refusal. Run by WfEvaCheck.

const LONGEST_RIDE_S := 260.0
const LOOKS_EVERY_STEPS := 6
const RIDER_MOVES_MOST_M := 0.02
const NEAR_THE_STOP_M := 6.0
const MAP_REDRAWS_WITHIN_STEPS := 180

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
	for part: Array in [["STOPS", _to_every_stop], ["ON_THE_WAY", _gets_off_on_the_way], ["CALLED_OFF", _is_called_off_and_fills_up],
			["REFILL", _comes_from_the_map_during_a_refill], ["REFUSES", _refuses]]:
		if _wanted(part[0]):
			await (part[1] as Callable).call()
	check._clear()
	ops.start_free(false)
	await check._steps(5)

## EVA_TRANSPORT=STOPS,REFILL runs a part, so that parts can run beside each other.
func _wanted(part: String) -> bool:
	var parts := OS.get_environment("EVA_TRANSPORT")
	return parts == "" or part in parts.split(",")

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

func _is_called_off_and_fills_up() -> void:
	await _is_called_off()
	await _fills_up_first()

func _fills_up_first() -> void:
	drone.flight.tank.draw(drone.flight.tank.usable() * 0.8)
	var called := drone.ride_to(_stop(6))
	var s := await _watched(func(): return drone.engaged())
	check._ok("transport_fills_up_first", called and s > 0.0 and drone.flight.tank.fraction() == 1.0, {"s": snappedf(s, 0.1)})

## The map's button while the refill drone comes, changes the bottles or flies home: the map closes and the ride begins each time.
func _comes_from_the_map_during_a_refill() -> void:
	var seen := {}
	for stage: WfRefillDrone.Stage in [WfRefillDrone.Stage.COMING, WfRefillDrone.Stage.CHANGING, WfRefillDrone.Stage.HOMEWARD]:
		await _start()
		ops.suit.max_contact_speed = 0.0
		ops.backpack.tank.draw(ops.backpack.tank.usable() * 0.6)
		ops.refill_drone.call_it()
		await _watched(func(): return ops.refill_drone.stage == stage)
		await check._steps(60)
		var map_closed := await _presses_ride_on_the_map(_stop(2))
		var nearest_m := INF
		var began: float = ops.t_sim
		while not drone.riding() and ops.t_sim - began < LONGEST_RIDE_S:
			await check._steps(1)
			nearest_m = minf(nearest_m, _drones_apart_m())
		var rode := drone.riding()
		var came_s: float = ops.t_sim - began
		while drone.riding() and ops.t_sim - began < 2.0 * LONGEST_RIDE_S:
			await check._steps(1)
			nearest_m = minf(nearest_m, _drones_apart_m())
		var off_m: float = ops.suit.global_position.distance_to(ops.tour.checkpoints[2]["p"])
		var refills: int = ops.refill_drone.refills
		if stage == WfRefillDrone.Stage.COMING:
			await _watched(func(): return ops.refill_drone.refills > refills)
		seen[WfRefillDrone.Stage.keys()[stage]] = {"map_closed": map_closed, "rode": rode, "came_s": snappedf(came_s, 0.1), "off_m": snappedf(off_m, 0.1),
			"drones_apart_m": snappedf(nearest_m, 0.1), "contact_m_s": ops.suit.max_contact_speed, "full": ops.backpack.tank.fraction() > 0.9}
		ops.refill_drone.forget()
	var as_wanted := seen.values().filter(func(s): return s["map_closed"] and s["rode"] and s["off_m"] < NEAR_THE_STOP_M and s["full"] and s["contact_m_s"] == 0.0)
	check._ok("transport_from_the_map_during_a_refill", as_wanted.size() == seen.size(), seen)

func _drones_apart_m() -> float:
	return ops.drone.global_position.distance_to(drone.flight.middle) if ops.refill_drone.under_way() else INF

func _presses_ride_on_the_map(to: Dictionary) -> bool:
	ops.do_action("evaops.map")
	ops.ship_map.pick(to["id"])
	await check._steps(5)
	ops.ship_map.ride.pressed.emit()
	return not ops.ship_map.visible

func _map_keeps_the_reason() -> void:
	await _start()
	await _presses_ride_on_the_map(_stop(9))
	await check._steps(MAP_REDRAWS_WITHIN_STEPS)
	check._ok("transport_map_keeps_the_reason", ops.ship_map.visible and ops.ship_map.no_ride.visible and ops.ship_map.no_ride.text == drone.can_ride_to(_stop(9)),
		{"said": ops.ship_map.no_ride.text})
	ops.ship_map.close_map()

func _refuses() -> void:
	await _map_keeps_the_reason()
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
