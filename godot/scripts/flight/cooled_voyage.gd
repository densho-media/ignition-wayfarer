class_name WfCooledVoyage
extends WfVoyage
## A voyage whose engine is only as strong as its cooling (WfHotLoop). Losing a blade takes its share of both the lithium and the cooling away;
## at the highest temperature the engine eases itself, thrust and propellant flow together, so guidance and arrival time follow from the flight.

var loop: WfHotLoop
var engine_limit := 1.0                  # share of full thrust the flight may use
var protected := false                   # the engine eased itself at the limit
var _engine_limit_in_step := 1.0
var _heat_w_in_step := 0.0
var _heated_from_t := 0.0
var _arrival_known_for := []
var _arrival_met := INF

func reset() -> void:
	super()
	loop.start_at(loop.coldest_k)
	protected = false
	_engine_limit_in_step = 1.0
	_heat_w_in_step = 0.0
	_heated_from_t = t
	_limit_engine(1.0)

func engine_share() -> float:
	return last_thrust * engine_limit

func drive_heat_w() -> float:
	return engine_share() * float(loop.heat["drive_W"])

# ------------------------------------------------------------------------------------------------------------------------------------- heat

func _loop_now() -> WfHotLoop:
	return loop.part_way(_heat_w_in_step, met - _heated_from_t) if met > _heated_from_t and met < t else loop

func loop_k_now() -> float:
	return _loop_now().loop_k

func shut_k_now() -> float:
	return _loop_now().shut_k

func a_blade_is_shut() -> bool:
	return loop.a_blade_is_shut()

func coldest_k() -> float:
	var now := _loop_now()
	return minf(now.loop_k, now.shut_k) if a_blade_is_shut() else now.loop_k

func step() -> void:
	var from_t := t
	var limit := engine_limit
	super()
	if t == from_t:
		return
	_engine_limit_in_step = limit
	_heated_from_t = from_t
	_heat_w_in_step = last_thrust * limit * float(loop.heat["drive_W"])
	loop.pass_time(_heat_w_in_step, t - from_t)
	if engine_limit > loop.engine_allowed() and loop.too_hot_for_the_engine():
		protected = true
		_limit_engine(loop.engine_allowed())

func _next_knot() -> float:
	return minf(super(), t + loop.seconds_until_the_limit(_command_thrust * engine_limit * float(loop.heat["drive_W"])))

func _cut_step_for_command() -> void:
	var ended_t := t
	var limit := engine_limit
	_limit_engine(_engine_limit_in_step)
	super()
	_limit_engine(limit)
	if t != ended_t:
		_heat_the_step_again_until(t)

func _heat_the_step_again_until(ends_t: float) -> void:
	loop.put_back(loop.before_step)
	loop.pass_time(_heat_w_in_step, maxf(0.0, ends_t - _heated_from_t))

func _limit_engine(share: float) -> void:
	engine_limit = share
	thrust_n = float(sc["ship"]["thrust_n"]) * share
	mdot = float(sc["ship"]["mdot_kg_s"]) * share

# ------------------------------------------------------------------------------------------------------------------------------- operations

func stop_the_pumps_of_a_blade() -> String:
	if loop.blades_fed <= 1.0:
		return "LAST_BLADE"
	_cut_step_for_command()
	loop.stop_a_blade()
	protected = false
	return ""

func ease_the_engine() -> void:
	_cut_step_for_command()
	_limit_engine(loop.engine_allowed())

## All blades are fed and the full engine is allowed again; a blade whose lithium has frozen refuses.
func start_the_pumps_again() -> String:
	if loop.frozen > 0.0:
		return "FROZEN"
	_cut_step_for_command()
	loop.start_all_blades()
	_limit_engine(1.0)
	return ""

func _berth() -> String:
	var leaves_t := ceilf(met)
	var was := phase
	var line := super()
	if was == "PORT" and phase == "MOORED":
		_heat_the_step_again_until(leaves_t)
		_heat_w_in_step = 0.0
		_heated_from_t = leaves_t
		loop.pass_time(0.0, t - leaves_t)
	return line

## Mission time of the arrival if the ship flies on from here with the cooling it has now; INF when it is not bound for a place.
func arrives_met() -> float:
	if phase == "PORT":
		return met
	if phase == "BRAKE":
		return t_arrive
	if target == "":
		return INF
	if _arrival_known_for != [t, thrust_n]:
		_arrival_known_for = [t, thrust_n]
		_arrival_met = t + float(_leg(target, s, t, leg_s)["time_s"])
	return _arrival_met

# ---------------------------------------------------------------------------------------------------------------------------- persistence

func save() -> Dictionary:
	return super().merged({"protected": protected, "hot_loop": _enc(loop.record()), "hot_loop_before": _enc(loop.before_step),
		"cooled_step": _enc(PackedFloat64Array([engine_limit, _engine_limit_in_step, _heat_w_in_step, _heated_from_t]))})

func restore(d: Dictionary) -> bool:
	if not super(d):
		return false
	var step_kept := _dec(d.get("cooled_step", ""))
	var now := _dec(d.get("hot_loop", ""))
	var before := _dec(d.get("hot_loop_before", ""))
	if step_kept.size() == 4 and now.size() == WfHotLoop.FIELDS.size() and before.size() == now.size():
		loop.put_back(now)
		loop.before_step = before
		_engine_limit_in_step = step_kept[1]
		_heat_w_in_step = step_kept[2]
		_heated_from_t = step_kept[3]
		_limit_engine(step_kept[0])
	elif not _restored_from_an_earlier_visit(_dec(d.get("cooling", ""))):
		return false
	protected = bool(d.get("protected", false))
	return true

## A practice kept before the blades had a ledger, or a voyage kept before its engine had a temperature: that one starts as warm as it burns.
func _restored_from_an_earlier_visit(cooling: PackedFloat64Array) -> bool:
	_heated_from_t = prev_t
	if cooling.is_empty():
		_limit_engine(1.0)
		_engine_limit_in_step = 1.0
		_heat_w_in_step = drive_heat_w()
		loop.start_at(maxf(loop.coldest_k, loop.settled_k(loop.blade_count, _heat_w_in_step)))
		return true
	if cooling.size() != 8:
		return false
	loop.start_at(cooling[4])
	loop.blades_fed = cooling[6]
	loop.shut_k = cooling[5]
	loop.before_step = loop.record()
	loop.blades_fed = cooling[0]
	loop.loop_k = cooling[1]
	loop.shut_k = cooling[2]
	_heat_w_in_step = cooling[7]
	_limit_engine(cooling[3])
	_engine_limit_in_step = minf(1.0, _heat_w_in_step / (last_thrust * float(loop.heat["drive_W"]))) if last_thrust > 0.0 else engine_limit
	return true
