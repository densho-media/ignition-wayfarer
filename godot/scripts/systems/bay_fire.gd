class_name WfBayFire
extends RefCounted
## Fire practice in one machine bay of a ring (src/wayfarer/bay_fire.py): the runtime copy. It repeats the module's step on the packaged parameters
## and offers nothing unless it reproduces the packaged checkpoints. Kept in the session from the first practice on.

const FILE := "res://generated/wf_bay_fire.json"
const KEPT_AS := "bay_fire"

var p := {}
var bay := {}
var state := {}                         # {phase, co2_kg, waited_s, new_air_kg, practices, stopped}
var _code := ""

static func load_package(code: String) -> WfBayFire:
	if not FileAccess.file_exists(FILE):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	if not doc["params"]["bays"].has(code):
		return null
	var fire := WfBayFire.new()
	fire.p = doc["params"]
	fire.bay = fire.p["bays"][code]
	fire._code = code
	if not fire._reproduces(doc["checkpoints"][code], float(doc["tolerance"])):
		push_error("BAY FIRE: the model does not reproduce its reference")
		return null
	fire.state = (WfSession.habitat.get(KEPT_AS, {}) as Dictionary).get(code, fire._ready_state())
	return fire

func _ready_state() -> Dictionary:
	return {"phase": "OPEN", "co2_kg": 0.0, "waited_s": 0.0, "new_air_kg": 0.0, "practices": 0, "stopped": []}

func _reproduces(checkpoints: Array, tolerance: float) -> bool:
	state = _ready_state()
	state["phase"] = "FLOODING"
	for point in checkpoints:
		pass_time(float(point["seconds"]))
		for amount in ["co2_kg", "waited_s", "new_air_kg"]:
			if absf(float(state[amount]) - float(point[amount])) > tolerance * maxf(float(point[amount]), 1.0):
				return false
		if state["phase"] != point["phase"] or absf(oxygen_share() - float(point["oxygen_share"])) > tolerance:
			return false
	return true

func is_on() -> bool:
	return state["phase"] != "OPEN"

func close_the_bay(stopped: Array) -> void:
	var before := int(state["practices"])
	state = _ready_state()
	state.merge({"phase": "CLOSING", "practices": before, "stopped": stopped}, true)
	WfSession.habitat.get_or_add(KEPT_AS, {})[_code] = state

func call_off() -> void:
	state["phase"] = "OPEN"

func flood() -> void:
	state["phase"] = "FLOODING"

## Any time ahead in one go: a phase that ends on the way hands the rest of the time to the next one.
func pass_time(seconds: float) -> void:
	for turn in [["FLOODING", "co2_kg", float(p["co2_kg_s"]), float(bay["co2_kg"]), "WAITING"], ["WAITING", "waited_s", 1.0, float(p["waits_s"]), "AIRING"],
			["AIRING", "new_air_kg", float(p["new_air_kg_s"]), float(bay["new_air_kg"]), "OPEN"]]:
		if state["phase"] != turn[0]:
			continue
		var needs_s: float = (turn[3] - float(state[turn[1]])) / turn[2]
		if seconds < needs_s:
			state[turn[1]] += turn[2] * seconds
			return
		state[turn[1]] = turn[3]
		state["phase"] = turn[4]
		seconds -= needs_s

func co2_share() -> float:
	var volume := float(bay["volume_m3"])
	return (1.0 - exp(-float(state["co2_kg"]) / (float(p["co2_kg_m3"]) * volume))) * exp(-float(state["new_air_kg"]) / (float(p["air_kg_m3"]) * volume))

func oxygen_share() -> float:
	return float(p["oxygen_share"]) * (1.0 - co2_share())

func co2_left_kg() -> float:
	return co2_share() * float(p["co2_kg_m3"]) * float(bay["volume_m3"])

func fire_can_burn() -> bool:
	return oxygen_share() > float(p["fire_dies_at_oxygen_share"]) * 1.0001 and float(state["waited_s"]) == 0.0
