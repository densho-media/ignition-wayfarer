class_name WfRingMatch
extends RefCounted
## Two rings of unequal mass and what keeps the ship from turning along (src/wayfarer/ring_match.py): the runtime copy. It repeats the module's step on
## the packaged parameters and shows nothing unless it reproduces the packaged checkpoints. One state for both balance bays, kept in the session.

const FILE := "res://generated/wf_ring_match.json"
const KEPT_AS := "ring_match"
const RPM := TAU / 60.0
const WATER := "water"
const SPEED := "speed"
const A_LONG_TIME_S := 1e9

var p := {}
var _untouched := {}

static func load_package() -> WfRingMatch:
	if not FileAccess.file_exists(FILE):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var rings := WfRingMatch.new()
	rings.p = doc["params"]
	if not rings._reproduces(doc["checkpoints"], float(doc["tolerance"])):
		push_error("RING MATCH: the model does not reproduce its reference")
		return null
	rings._untouched = rings._after({"way": WATER, "water_kg": 0.0, "slower_rpm": 0.0}, A_LONG_TIME_S)
	return rings

func _reproduces(checkpoints: Array, tolerance: float) -> bool:
	var now := _unmatched()
	for point in checkpoints:
		now["way"] = point["way"]
		now = _after(now, float(point["seconds"]))
		for amount in ["water_kg", "slower_rpm"]:
			if absf(float(now[amount]) - float(point[amount])) > tolerance * maxf(absf(float(point[amount])), 1.0):
				return false
		if absf(_left_over_n_m_s(now) - float(point["left_over_n_m_s"])) > 1e-6 * float(p["allowed_residual_N_m_s"]):
			return false
	return true

func _unmatched() -> Dictionary:
	return {"way": "", "water_kg": 0.0, "slower_rpm": 0.0}

func state() -> Dictionary:
	return WfSession.habitat.get(KEPT_AS, _untouched)

func _after(was: Dictionary, seconds: float) -> Dictionary:
	return {"way": was["way"],
		"water_kg": move_toward(float(was["water_kg"]), float(p["water_needed_kg"]) if was["way"] == WATER else 0.0, float(p["pump_kg_s"]) * seconds),
		"slower_rpm": move_toward(float(was["slower_rpm"]), float(p["slower_needed_rpm"]) if was["way"] == SPEED else 0.0, float(p["motor_rpm_s"]) * seconds)}

func pass_time(seconds: float) -> void:
	if WfSession.habitat.has(KEPT_AS):
		WfSession.habitat[KEPT_AS] = _after(state(), seconds)

## The practice begins as the rings were built: one heavier than the other and nothing done about it.
func leave_them_as_built() -> void:
	WfSession.habitat[KEPT_AS] = _unmatched()

func match_by(way: String) -> void:
	WfSession.habitat[KEPT_AS] = state().merged({"way": way}, true)

func back_to_the_pumps() -> void:
	WfSession.habitat.erase(KEPT_AS)

func _left_over_n_m_s(now: Dictionary) -> float:
	var light := (float(p["inertia_kg_m2"][p["lighter"]]) + float(now["water_kg"]) * float(p["water_radius_m"]) ** 2) * float(p["rpm"]) * RPM
	return float(p["inertia_kg_m2"][p["heavier"]]) * (float(p["rpm"]) - float(now["slower_rpm"])) * RPM - light

func _deg_h(momentum_n_m_s: float) -> float:
	return rad_to_deg(momentum_n_m_s / float(p["ship_roll_inertia_kg_m2"])) * 3600.0

func ship_turns_deg_h() -> float:
	return absf(_deg_h(_left_over_n_m_s(state())))

func as_built_deg_h() -> float:
	return absf(_deg_h(_left_over_n_m_s(_unmatched())))

func still_enough_deg_h() -> float:
	return _deg_h(float(p["allowed_residual_N_m_s"]))

func ship_is_still() -> bool:
	return ship_turns_deg_h() <= still_enough_deg_h()

func rpm(ring: String) -> float:
	return float(p["rpm"]) - (float(state()["slower_rpm"]) if ring == p["heavier"] else 0.0)

func water_kg(ring: String) -> float:
	return float(state()["water_kg"]) if ring == p["lighter"] else 0.0
