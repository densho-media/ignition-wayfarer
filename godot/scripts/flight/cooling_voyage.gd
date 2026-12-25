class_name WfCoolingVoyage
extends WfVoyage
## A practice voyage whose engine is only as strong as its cooling (#249). One temperature stands for all the lithium that still flows:
## the drive heats it, the blades it flows through cool it with the fourth power of that temperature. Losing a blade takes its share of both
## the lithium and the cooling away; easing the engine scales thrust and propellant flow together, so guidance and arrival time follow from
## the flight itself. The numbers come from data/simulations/wf_cooling_exercise_v1.json (src/wayfarer/cooling_exercise.py).

const EXERCISE_PATHS := ["res://generated/wf_cooling_exercise_v1.json", "res://../data/simulations/wf_cooling_exercise_v1.json"]
const HEAT_STEP_S := 5.0
const SETTLED_K := 0.01
const LIMIT_REACHED_WITHIN_K := 1.0
const ONE_CLOCK_STEP_S := 1.0
const COOLING_FIELDS := ["blades_fed", "loop_k", "shut_k", "engine_limit", "_loop_k_before", "_shut_k_before", "_fed_in_step", "_heat_w_in_step"]

var exercise := {}
var heat := {}
var blade_count := 0
var pace := 1.0                          # how fast the exercise lets the clock run
var blades_fed := 0.0
var loop_k := 0.0                        # the lithium that flows, at the knot t
var shut_k := 0.0                        # the blade whose pumps stand
var engine_limit := 1.0                  # share of full thrust the flight may use
var protected := false                   # the engine eased itself at the limit
var _loop_k_before := 0.0
var _shut_k_before := 0.0
var _fed_in_step := 0.0
var _heat_w_in_step := 0.0
var _arrival_known_for := []
var _arrival_met := INF

static func load_exercise() -> Dictionary:
	for path: String in EXERCISE_PATHS:
		var file: String = ProjectSettings.globalize_path("res://").path_join(path.trim_prefix("res://")) if path.contains("..") else path
		if FileAccess.file_exists(file):
			var read = JSON.parse_string(FileAccess.get_file_as_string(file))
			if read is Dictionary:
				return read
	return {}

func prepare(numbers: Dictionary, voyage: WfVoyage) -> WfCoolingVoyage:
	exercise = numbers
	heat = numbers["heat"]
	blade_count = (numbers["blades"] as Array).size()
	setup_with(voyage.sc, voyage.tracks.catalogue)
	blades_fed = blade_count
	return self

func copy() -> WfFlightModel:
	var other := WfCoolingVoyage.new().prepare(exercise, self)
	other.restore(save())
	return other

## Flies from the berth to some hours into the burn, where the exercise begins with the loop at its working temperature.
func fly_into_the_burn() -> void:
	var lit_at := INF
	command_helm("go", exercise["flight"]["destination"])
	while phase != "LOST" and t < lit_at + float(exercise["flight"]["burn_before_the_fault_s"]):
		step()
		if phase == "BURN" and lit_at == INF:
			lit_at = t
	met = t
	loop_k = settled_k(blade_count, float(heat["drive_W"]))
	_loop_k_before = loop_k

# ------------------------------------------------------------------------------------------------------------------------------------- heat

func fed_share(fed := blades_fed) -> float:
	return fed / blade_count

func limit_w(fed := blades_fed) -> float:
	return float(heat["limit_W"]) * fed_share(fed)

## The share of full thrust whose heat the blades still fed can give off without rising above their working temperature.
func engine_allowed() -> float:
	return minf(1.0, limit_w() / float(heat["drive_W"]))

func engine_share() -> float:
	return last_thrust * engine_limit

func drive_heat_w() -> float:
	return engine_share() * float(heat["drive_W"])

func settled_k(fed: float, heat_w: float) -> float:
	return float(heat["sheet_K"]) * pow(heat_w / limit_w(fed), 0.25)

func _warming_k_s(temperature_k: float, fed: float, heat_w: float) -> float:
	var capacity_j_k := float(heat["lithium_kg"]) * float(heat["lithium_J_kgK"]) * fed_share(fed)
	return (heat_w - limit_w(fed) * pow(temperature_k / float(heat["sheet_K"]), 4.0)) / capacity_j_k

func _after(temperature_k: float, fed: float, heat_w: float, seconds: float) -> float:
	var goal := settled_k(fed, heat_w)
	var left := seconds
	var now := temperature_k
	while left > 0.0 and absf(now - goal) > SETTLED_K:
		var dt := minf(HEAT_STEP_S, left)
		var halfway := now + 0.5 * dt * _warming_k_s(now, fed, heat_w)
		now += dt * _warming_k_s(halfway, fed, heat_w)
		left -= dt
	return now

func _seconds_until_the_limit(heat_w: float) -> float:
	var highest := float(heat["highest_K"])
	if settled_k(blades_fed, heat_w) <= highest:
		return INF
	var now := loop_k
	var seconds := 0.0
	while now < highest:
		now += ONE_CLOCK_STEP_S * _warming_k_s(now, blades_fed, heat_w)
		seconds += ONE_CLOCK_STEP_S
	return maxf(ONE_CLOCK_STEP_S, seconds - ONE_CLOCK_STEP_S)

func loop_k_now() -> float:
	return _after(_loop_k_before, _fed_in_step, _heat_w_in_step, met - prev_t) if met > prev_t and met < t else loop_k

func shut_k_now() -> float:
	return _after(_shut_k_before, blade_count - _fed_in_step, 0.0, met - prev_t) if met > prev_t and met < t and _fed_in_step < blade_count else shut_k

func a_blade_is_shut() -> bool:
	return blades_fed < blade_count

func coldest_k() -> float:
	return minf(loop_k_now(), shut_k_now()) if a_blade_is_shut() else loop_k_now()

# ----------------------------------------------------------------------------------------------------------------------------------- flight

func step() -> void:
	super()
	_fed_in_step = blades_fed
	_heat_w_in_step = drive_heat_w()
	_loop_k_before = loop_k
	_shut_k_before = shut_k
	_warm_through_the_step()
	if a_blade_is_shut() and engine_limit > engine_allowed() and loop_k >= float(heat["highest_K"]) - 2.0 * LIMIT_REACHED_WITHIN_K:
		protected = true
		_limit_engine(engine_allowed())

func _warm_through_the_step() -> void:
	loop_k = _after(_loop_k_before, _fed_in_step, _heat_w_in_step, t - prev_t)
	if _fed_in_step < blade_count:
		shut_k = _after(_shut_k_before, blade_count - _fed_in_step, 0.0, t - prev_t)

func _next_knot() -> float:
	var knot := super()
	return minf(knot, t + _seconds_until_the_limit(_command_thrust * engine_limit * float(heat["drive_W"]))) if a_blade_is_shut() else knot

func _cut_step_for_command() -> void:
	var ends := t
	super()
	if t != ends:
		_warm_through_the_step()

func _limit_engine(share: float) -> void:
	engine_limit = share
	thrust_n = float(sc["ship"]["thrust_n"]) * share
	mdot = float(sc["ship"]["mdot_kg_s"]) * share

func stop_the_pumps_of_a_blade() -> void:
	_cut_step_for_command()
	blades_fed = blade_count - 1
	shut_k = loop_k
	protected = false

func ease_the_engine() -> void:
	_cut_step_for_command()
	_limit_engine(engine_allowed())

## The two bodies of lithium mix, and the full engine is allowed again.
func start_the_pumps_again() -> void:
	_cut_step_for_command()
	loop_k = lerpf(shut_k, loop_k, fed_share())
	blades_fed = blade_count
	_limit_engine(1.0)

func engine_off() -> void:
	command_helm("throttle", 0.0)

func engine_on() -> String:
	return command_helm("guide")

func coasting() -> bool:
	return phase == "HAND" and throttle == 0.0

## Mission time of the arrival if the ship flies on from here with the cooling it has now.
func arrives_met() -> float:
	if phase == "PORT":
		return met
	if phase == "BRAKE":
		return t_arrive
	if _arrival_known_for != [t, thrust_n]:
		_arrival_known_for = [t, thrust_n]
		_arrival_met = t + float(_leg(target, s, t, leg_s)["time_s"])
	return _arrival_met

func warps() -> Array:
	return [pace]

func phase_name() -> String:
	return "COASTING, ENGINE OFF" if coasting() else super()

func save() -> Dictionary:
	var cooling := PackedFloat64Array()
	for field in COOLING_FIELDS:
		cooling.append(get(field))
	return super().merged({"cooling": _enc(cooling), "protected": protected})

func restore(d: Dictionary) -> bool:
	var cooling := _dec(d.get("cooling", ""))
	if cooling.size() != COOLING_FIELDS.size() or not super(d):
		return false
	for i in COOLING_FIELDS.size():
		set(COOLING_FIELDS[i], cooling[i])
	protected = bool(d.get("protected", false))
	_limit_engine(engine_limit)
	return true
