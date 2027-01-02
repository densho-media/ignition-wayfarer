class_name WfCoolingVoyage
extends WfCooledVoyage
## The practice voyage of the helm's cooling exercise (#249): a flight of its own, some hours into the burn, whose clock runs as fast as the
## exercise lets it. The numbers come from data/simulations/wf_cooling_exercise_v1.json (src/wayfarer/cooling_exercise.py).

const EXERCISE_PATHS := ["res://generated/wf_cooling_exercise_v1.json", "res://../data/simulations/wf_cooling_exercise_v1.json"]

var exercise := {}
var pace := 1.0                          # how fast the exercise lets the clock run
var heat: Dictionary:
	get: return loop.heat
var blade_count: int:
	get: return loop.blade_count
var blades_fed: float:
	get: return loop.blades_fed
var loop_k: float:
	get: return loop.loop_k
	set(temperature_k): loop.loop_k = temperature_k

static func load_exercise() -> Dictionary:
	return WfHotLoop.read_numbers(EXERCISE_PATHS)

func prepare(numbers: Dictionary, voyage: WfVoyage) -> WfCoolingVoyage:
	exercise = numbers
	loop = WfHotLoop.new().setup(numbers["heat"], (numbers["blades"] as Array).size())
	setup_with(voyage.sc, voyage.tracks.catalogue)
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
	loop.start_at(settled_k(blade_count, float(heat["drive_W"])))

func limit_w(fed := blades_fed) -> float:
	return loop.limit_w(fed)

func settled_k(fed: float, heat_w: float) -> float:
	return loop.settled_k(fed, heat_w)

func engine_allowed() -> float:
	return loop.engine_allowed()

func engine_off() -> void:
	command_helm("throttle", 0.0)

func engine_on() -> String:
	return command_helm("guide")

func coasting() -> bool:
	return phase == "HAND" and throttle == 0.0

func warps() -> Array:
	return [pace]

func phase_name() -> String:
	return "COASTING, ENGINE OFF" if coasting() else super()
