class_name WfEvaRefillCheck
extends RefCounted
## The personal drone's refill in the headless check: it reaches a visitor beside the ship and at its far end, at rest and drifting, changes
## the bottles with every kilogram accounted for, touches nothing and is back in its socket for the next call.

const STOPS := ["TANKS", "RINGS", "CANYON", "STERN"]
const LONGEST_S := 1500.0
const FULL_FROM := 0.99

var check: WfEvaCheck
var ops

func _init(c: WfEvaCheck) -> void:
	check = c
	ops = c.ops

func run() -> void:
	WfEasyFlight.on = true
	ops.start_free(false)
	ops.refill()
	ops.start_tour()
	check._clear()
	await check._steps(5)
	ops.do_action("evaops.help")
	check._ok("refill_refused_while_full", not ops.refill_drone.under_way(), {"said": ops.messages[-1]["t"]})
	for id in STOPS:
		if _wanted(id):
			await _brings_bottles_to(id, Vector3.ZERO)
	if _wanted("DRIFTING"):
		await _brings_bottles_to("TANKS", Vector3(0.0, 0.0, -0.4))
	if _wanted("STICK"):
		await _waits_for_the_stick()
	check._clear()
	WfEasyFlight.on = false

## EVA_REFILL=TANKS,STICK runs a part, so that parts can run beside each other.
func _wanted(part: String) -> bool:
	var parts := OS.get_environment("EVA_REFILL")
	return parts == "" or part in parts.split(",")

func _strand(id: String, drift: Vector3) -> void:
	var stop: Dictionary = ops.tour.checkpoints.filter(func(cp): return cp["id"] == id)[0]
	ops.let_go_for_flight()
	ops.suit_ctl.hold_pos = false
	ops.easy.coasting["suit"] = drift != Vector3.ZERO
	ops._set_body(ops.suit, Transform3D(Basis.IDENTITY, stop["p"]), drift, Vector3.ZERO)
	ops.backpack.tank.draw(ops.backpack.tank.usable() * 0.9)
	ops.drone.max_contact_speed = 0.0
	await check._steps(5)

func _brings_bottles_to(id: String, drift: Vector3) -> void:
	await _strand(id, drift)
	var tank: WfN2Tank = ops.backpack.tank
	var began: float = ops.t_sim
	var before: int = ops.refill_drone.refills
	ops.do_action("evaops.help")
	var hurried := false
	while ops.refill_drone.refills == before and ops.refill_drone.on_its_way_here() and ops.t_sim - began < LONGEST_S:
		await check._steps(10)
		_trace()
		hurried = hurried or Engine.time_scale > 1.0
	var came_s: float = ops.t_sim - began
	var full := tank.fraction()
	var out_kg := _last_flight_kg()
	var own_left := INF
	while ops.refill_drone.stage != WfRefillDrone.Stage.READY and ops.t_sim - began < LONGEST_S * 2.0:
		await check._steps(10)
		_trace()
		if ops.refill_drone.under_way():
			own_left = ops.drone.usable_kg()
	check._ok("refill_%s%s" % [id.to_lower(), "_drifting" if drift != Vector3.ZERO else ""],
		full > FULL_FROM and ops.refill_drone.stage == WfRefillDrone.Stage.READY and ops.drone.max_contact_speed == 0.0 and Engine.time_scale == 1.0,
		{"came_s": snappedf(came_s, 1.0), "out_kg": out_kg, "back_s": snappedf(ops.t_sim - began, 1.0), "drone_used_kg": _last_flight_kg(), "own_left_kg": own_left, "hurried": hurried,
		"touched_m_s": ops.drone.max_contact_speed, "with": ops.drone.contact_with, "said": ops.messages[-1]["t"], "full": full})

var _traced_at_s := 0.0

func _trace() -> void:
	if not check.trace or ops.t_sim - _traced_at_s < 2.0:
		return
	_traced_at_s = ops.t_sim
	var r: WfRefillDrone = ops.refill_drone
	print("REFILL t=%.0f cf %s ct %s sum %.1f w %.3f %s at %s v %s to visitor %.1f leg %d of %s gas %.3f dv %.1f contacts %d" % [ops.t_sim, ops.drone.cmd_f.snappedf(0.1), ops.drone.cmd_t.snappedf(0.01), ops.drone.alloc.duty_sum() * ops.drone.alloc.thrust_n, ops.drone.angular_velocity.length(), WfRefillDrone.Stage.keys()[r.stage],
		ops.drone.global_position, ops.drone.linear_velocity, r.distance_m(), r._flight.leg, r._flight.way, ops.drone.usable_kg(), ops.drone.dv_left(), ops.drone.contacts])

var _used_before_kg := 0.0

func _last_flight_kg() -> float:
	var used: float = ops.drone.gas_used_kg - _used_before_kg
	_used_before_kg = ops.drone.gas_used_kg
	return snappedf(used, 0.001)

func _waits_for_the_stick() -> void:
	await _strand("TANKS", Vector3.ZERO)
	ops.do_action("evaops.help")
	await check._until(func(): return ops.refill_drone.stage == WfRefillDrone.Stage.BESIDE, LONGEST_S)
	check.flies_by_the_view = true
	check.t_in = Vector3(0, 0, 0.4)
	await check._steps(1200)
	var waited: bool = ops.refill_drone.stage in [WfRefillDrone.Stage.BESIDE, WfRefillDrone.Stage.COMING]
	check._clear()
	var took := await check._until(func(): return ops.backpack.tank.fraction() > FULL_FROM, 300.0)
	check._ok("refill_waits_for_the_stick", waited and took >= 0.0, {"after_s": took})
	ops.refill_drone.forget()
