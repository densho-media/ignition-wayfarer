class_name WfShipBody
extends WfCooledVoyage
## The visitor's own voyage with the ship's body (#444): the engine heats the lithium, the blades cool it and the plant beside it, the plant
## feeds the buses, the buses feed the rings. A runtime copy of the links of src/wayfarer/ship_state.py on the numbers of
## data/simulations/wf_ship_body_v1.json (src/wayfarer/ship_body.py). Flown instead of the plain voyage with --with-ship-body.

const PART := "ship-body"
const NUMBER_PATHS := ["res://generated/wf_ship_body_v1.json", "res://../data/simulations/wf_ship_body_v1.json"]

var numbers := {}
var power: WfShipPower

static func load_numbers() -> Dictionary:
	return WfHotLoop.read_numbers(NUMBER_PATHS)

func setup_with(scenario: Dictionary, catalogue: WfSolarCatalogue) -> WfVoyage:
	if numbers.is_empty():
		numbers = load_numbers()
	var heat: Dictionary = numbers["heat"]
	loop = WfHotLoop.new().setup(heat, int(numbers["blades"]), float(heat["clock_waits_K"]), float(heat["freezes_K"]))
	power = WfShipPower.new().setup(numbers)
	return super(scenario, catalogue)

func reset() -> void:
	super()
	power.start()

func copy() -> WfFlightModel:
	var other := WfShipBody.new()
	other.numbers = numbers
	other.setup_with(sc, tracks.catalogue)
	other.restore(save())
	return other

func blades_fed_share() -> float:
	return loop.blades_fed / loop.blade_count

func thrust_now_n() -> float:
	return last_thrust * _engine_limit_in_step * float(sc["ship"]["thrust_n"])

func step() -> void:
	super()
	power.enter_phase("BURN" if phase == "HAND" and last_thrust > 0.0 else phase, prev_t, blades_fed_share())

func _berth() -> String:
	var leaves_t := ceilf(met)
	var line := super()
	power.enter_phase(phase, leaves_t, blades_fed_share())
	return line

func stop_the_pumps_of_a_blade() -> String:
	var refused := super()
	if refused == "":
		power.switch_off_what_does_not_fit(t, blades_fed_share())
	return refused

func loads_off(step_id: String) -> void:
	_cut_step_for_command()
	power.loads_off(step_id, t)

func loads_back(step_id: String) -> String:
	_cut_step_for_command()
	return power.loads_back(step_id, t, blades_fed_share())

## What a panel can show of engine, blades and power now, under the names of Ship.glance() in src/wayfarer/ship_state.py. null: nobody knows.
func glance() -> Dictionary:
	var lithium := _loop_now()
	var arrives := arrives_met()
	return {"now_s": met, "phase": phase, "target": target, "port": port,
		"engine": {"thrust_N": thrust_now_n(), "limit_share": engine_limit, "eased_itself": protected, "arrives_s": null if is_inf(arrives) else arrives},
		"hot_loop": {"temperature_K": lithium.loop_k, "blades_fed": int(loop.blades_fed), "blades": loop.blade_count, "highest_K": float(loop.heat["highest_K"]),
			"shut_blade_K": lithium.shut_k if a_blade_is_shut() else null, "frozen": lithium.frozen > 0.0},
		"power": {"needed_W": power.needed_w(), "available_W": power.available_w(blades_fed_share()), "rating_W": null, "switched_off": power.switched_off().duplicate(),
			"coolers_rested_h": power.coolers_rested_s(met) / 3600.0}}

func save() -> Dictionary:
	return super().merged({"power": power.save()})

func restore(d: Dictionary) -> bool:
	if not super(d):
		return false
	if d.has("power"):
		power.restore(d["power"])
	else:
		power.start()
		power.enter_phase(phase, t, blades_fed_share())
	return true
