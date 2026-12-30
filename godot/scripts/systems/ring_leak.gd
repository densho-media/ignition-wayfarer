class_name WfRingLeak
extends RefCounted
## The air of one ring section with a hole in it (src/wayfarer/ring_leak.py): the runtime copy. It repeats the module's step on the packaged
## parameters and shows nothing unless it reproduces the packaged checkpoints. Kept in the session from the first hole on.

const FILE := "res://generated/wf_ring_leak.json"
const KEPT_AS := "ring_leak"
const LOSING := ["LEAKING", "FOAMING"]
const NEXT_HOLE_STEP := 3               # wall panels between one lesson's hole and the next one's

var p := {}
var kit := {}
var full_kg := 0.0
var state := {}                         # {phase, gas_kg, spent_kg, foam_left_s, hole_at, found, plates}
var _kit_id := ""

static func load_package(kit_id: String) -> WfRingLeak:
	if not FileAccess.file_exists(FILE):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var leak := WfRingLeak.new()
	leak.p = doc["params"]
	leak.kit = leak.p["kits"][kit_id]
	leak.full_kg = float(leak.kit["full_kg"])
	leak._kit_id = kit_id
	if not leak._reproduces(doc["checkpoints"][kit_id], float(doc["tolerance"])):
		push_error("RING LEAK: the model does not reproduce its reference")
		return null
	leak.state = (WfSession.habitat.get(KEPT_AS, {}) as Dictionary).get(kit_id, leak._whole())
	return leak

func _whole() -> Dictionary:
	return {"phase": "WHOLE", "gas_kg": full_kg, "spent_kg": 0.0, "foam_left_s": 0.0, "hole_at": 0, "found": false, "plates": 0}

func _reproduces(checkpoints: Array, tolerance: float) -> bool:
	state = _whole()
	for point in checkpoints:
		if point["does"] == "FOAMING":
			state["foam_left_s"] = float(p["foam_sets_s"])
		state["phase"] = point["does"]
		_advance(float(point["seconds"]))
		for amount in ["gas_kg", "spent_kg"]:
			if absf(float(state[amount]) - float(point[amount])) > tolerance * full_kg:
				return false
		if state["phase"] != point["phase"]:
			return false
	return true

func _advance(seconds: float) -> void:
	if state["phase"] in LOSING:
		var foaming: bool = state["phase"] == "FOAMING"
		var losing_s := minf(seconds, float(state["foam_left_s"])) if foaming else seconds
		state["gas_kg"] *= exp(-losing_s * float(p["full_outflow_kg_s"]) / full_kg)
		if foaming:
			state["foam_left_s"] -= losing_s
			if float(state["foam_left_s"]) <= 0.0:
				state["phase"] = "SEALED"
	elif state["phase"] == "REFILLING":
		var offered_kg := float(p["new_air_kg_s"]) * seconds
		var new_kg := minf(offered_kg, full_kg - float(state["gas_kg"]))
		state["gas_kg"] += new_kg
		state["spent_kg"] += new_kg
		if new_kg < offered_kg:
			state["gas_kg"] = full_kg
			state["phase"] = "PATCHED"

## Time goes on for the section, but never so far that people could come to harm in it.
func pass_time(seconds: float) -> void:
	if state["phase"] == "LEAKING":
		seconds = minf(seconds, maxf(full_kg / float(p["full_outflow_kg_s"]) * log(oxygen_kpa() / float(p["low_oxygen_kpa"])), 0.0))
	_advance(seconds)

func waits() -> bool:
	return state["phase"] == "LEAKING" and oxygen_kpa() <= float(p["low_oxygen_kpa"]) * 1.0001

func pressure_kpa() -> float:
	return float(p["pressure_kpa"]) * float(state["gas_kg"]) / full_kg

func full_oxygen_kpa() -> float:
	return float(p["pressure_kpa"]) * float(p["oxygen_share"])

func oxygen_kpa() -> float:
	return full_oxygen_kpa() * float(state["gas_kg"]) / full_kg

func presses_the_doors_shut() -> bool:
	return float(p["pressure_kpa"]) - pressure_kpa() > float(p["door_opens_below_kpa"])

func has_hole() -> bool:
	return state["phase"] != "WHOLE"

func make_a_hole() -> void:
	var before := state
	state = _whole()
	state.merge({"phase": "LEAKING", "plates": int(before["plates"]), "hole_at": (int(before["hole_at"]) + NEXT_HOLE_STEP) % int(p["wall_panels"])}, true)
	WfSession.habitat.get_or_add(KEPT_AS, {})[_kit_id] = state

func foam() -> void:
	state["phase"] = "FOAMING"
	state["foam_left_s"] = float(p["foam_sets_s"])

func let_air_in() -> void:
	state["phase"] = "REFILLING"

func plate_over() -> void:
	state["phase"] = "WHOLE"
	state["plates"] = int(state["plates"]) + 1
