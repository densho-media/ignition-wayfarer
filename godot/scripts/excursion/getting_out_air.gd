class_name WfGettingOutAir
extends RefCounted
## The air, smoke and doors of the spine's heart in a practice (src/wayfarer/getting_out.py): the runtime copy. It repeats the module's step on the
## packaged parameters and offers nothing unless it reproduces the packaged checkpoints. The clock runs only while the visitor does something.

const FILE := "res://generated/wf_getting_out.json"
const OUT := "OUT"

var p := {}
var q := {}                             # the practice: where it begins, what stands open, what is wrong
var state := {}                         # {practice, at, open, clock_s, ending, gas_kg, burnt_kg}
var told := ""
var gives_way := false
var _steps_left := 0
var _steps := 0

static func load_package() -> WfGettingOutAir:
	if not FileAccess.file_exists(FILE):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var air := WfGettingOutAir.new()
	air.p = doc["params"]
	if not air._reproduces(doc["checkpoints"], float(doc["tolerance"])):
		push_error("GETTING OUT: the model does not reproduce its reference")
		return null
	return air

func _reproduces(checkpoints: Dictionary, tolerance: float) -> bool:
	for practice in checkpoints:
		for route in checkpoints[practice]:
			begin(practice)
			for point in checkpoints[practice][route]:
				do(point["does"])
				if state["at"] != point["at"] or state["ending"] != point["ending"] or Array(state["open"]) != Array(point["open"]):
					return false
				if absf(state["clock_s"] - float(point["clock_s"])) > tolerance * maxf(float(point["clock_s"]), 1.0):
					return false
				for amount in ["gas_kg", "burnt_kg"]:
					for room in point[amount]:
						if absf(state[amount][room] - float(point[amount][room])) > tolerance:
							return false
	return true

func begin(practice: String) -> void:
	q = p["practices"][practice]
	told = ""
	_steps_left = 0
	var gas_kg := {}
	var burnt_kg := {}
	for room in p["rooms_m3"]:
		var kpa := float(q.get("kpa", {}).get(room, p["lock_rests_at_kpa"] if room == "LOCK" else p["pressure_kpa"]))
		gas_kg[room] = float(p["air_kg_m3"]) * float(p["rooms_m3"][room]) * kpa / float(p["pressure_kpa"])
		burnt_kg[room] = 0.0
	state = {"practice": practice, "at": q["at"], "open": ["S"], "clock_s": 0.0, "ending": "", "gas_kg": gas_kg, "burnt_kg": burnt_kg}
	if q.has("fire"):
		for i in roundi(float(p["fire"]["burned_before_s"]) / float(p["step_s"])):
			_drift_smoke()
	state["open"] = _sorted(q["open"])

static func _sorted(names: Array) -> Array:
	var order := names.duplicate()
	order.sort()
	return order

# ---- what a visitor can read -------------------------------------------------------------------------------------------------------------------

func is_open(door: String) -> bool:
	return door in state["open"]

func is_jammed(door: String) -> bool:
	return door in q.get("jammed", [])

func is_busy() -> bool:
	return _steps_left > 0

func share_done() -> float:
	return 1.0 - float(_steps_left) / maxf(_steps, 1.0)

func danger() -> String:
	return q.get("hole", q.get("fire", ""))

func beyond(door: String, room: String) -> String:
	var between: Array = p["doors"][door]["between"]
	return between[1 - between.find(room)]

func doors_of(room: String) -> Array:
	return p["doors"].keys().filter(func(door): return room in p["doors"][door]["between"])

func joined(room: String) -> Array:
	var found := [room]
	var i := 0
	while i < found.size():
		for door in state["open"]:
			if found[i] in p["doors"][door]["between"] and not beyond(door, found[i]) in found:
				found.append(beyond(door, found[i]))
		i += 1
	return found

func kpa_in(room: String) -> float:
	return float(p["pressure_kpa"]) * state["gas_kg"][room] / (float(p["air_kg_m3"]) * float(p["rooms_m3"][room]))

func oxygen_kpa(room: String) -> float:
	var used_kg: float = state["burnt_kg"][room] * float(p["fire"]["oxygen_per_kg"])
	return kpa_in(room) * float(p["oxygen_share"]) * (1.0 - used_kg / (state["gas_kg"][room] * float(p["oxygen_mass_share"])))

func sight_m(room: String) -> float:
	var soot_kg_m3: float = state["burnt_kg"][room] * float(p["fire"]["soot_share"]) / float(p["rooms_m3"][room])
	return float(p["fire"]["lit_sign_contrast"]) / (float(p["fire"]["soot_dims_m2_kg"]) * soot_kg_m3) if soot_kg_m3 > 0.0 else INF

func presses_kn(door: String) -> float:
	var between: Array = p["doors"][door]["between"]
	return absf(kpa_in(between[0]) - kpa_in(between[1])) * float(p["doors"][door]["leaf_m2"])

func is_level(door: String) -> bool:
	return presses_kn(door) * 1000.0 <= float(p["hand_n"])

func lost_air_kg() -> float:
	var held_kg := 0.0
	for room in p["rooms_m3"]:
		held_kg += float(p["air_kg_m3"]) * float(p["rooms_m3"][room]) - state["gas_kg"][room]
	return held_kg

## How long a fire or a hole shut in with the rooms joined to it goes on: the fire on their oxygen, the hole until nobody could breathe there.
func danger_lasts_s() -> float:
	var rooms := joined(danger())
	if q.has("fire"):
		var spare_kg := 0.0
		for room in rooms:
			spare_kg += state["gas_kg"][room] * float(p["oxygen_mass_share"]) * (1.0 - float(p["fire_dies_at_oxygen_share"]) / float(p["oxygen_share"])) \
				- state["burnt_kg"][room] * float(p["fire"]["oxygen_per_kg"])
		return spare_kg / (float(p["fire"]["oxygen_per_kg"]) * float(p["fire"]["burns_kg_s"]))
	return _full_kg(rooms) / float(p["full_outflow_kg_s"]) * log(oxygen_kpa(danger()) / float(p["low_oxygen_kpa"]))

# ---- what a visitor does -----------------------------------------------------------------------------------------------------------------------

func do(what: String) -> void:
	start(what)
	go_on(_steps_left)

func start(what: String) -> void:
	told = what
	var verb := verb_told()
	var target := target_told()
	var seconds := float(p["hands"]["door_s"])
	match verb:
		"wait": seconds = float(p["hands"]["wait_s"])
		"level": seconds = float(p["hands"]["level_at_most_s"])
		"go": seconds = float(p["ways_m"][_door_to(target)]) / float(p["hands"]["float_m_s"])
	gives_way = verb == "open" and not is_jammed(target) and is_level(target)
	_steps = roundi(seconds / float(p["step_s"]))
	_steps_left = _steps

func verb_told() -> String:
	return told.get_slice(" ", 0)

func target_told() -> String:
	return told.get_slice(" ", 1) if " " in told else ""

func _door_to(room: String) -> String:
	return doors_of(state["at"]).filter(func(door): return beyond(door, state["at"]) == room)[0]

func go_on(steps: int) -> void:
	var levels := verb_told() == "level"
	for i in mini(steps, _steps_left):
		_step(target_told() if levels else "")
		_steps_left -= 1
		if state["ending"] != "":
			_steps_left = 0
			return
		if levels and presses_kn(target_told()) * 1000.0 <= float(p["hand_n"]) * float(p["hands"]["level_to_share"]):
			_steps_left = 0
			return
	if _steps_left == 0:
		_bring_about()

func _bring_about() -> void:
	var target := target_told()
	match verb_told():
		"open":
			if gives_way:
				state["open"] = _sorted(state["open"] + [target])
				var rooms := joined(p["doors"][target]["between"][0])
				_share_out(rooms, _gas_kg(rooms))
		"shut":
			state["open"] = state["open"].filter(func(door): return door != target)
		"go":
			state["at"] = target
			state["ending"] = _verdict()

func _verdict() -> String:
	if sight_m(state["at"]) < float(p["fire"]["lost_below_m"]):
		return "LOST_IN_SMOKE"
	if state["at"] != "FRONT":
		return ""
	if danger() != "" and "REFUGE" in joined(danger()):
		return "REFUGE_LEFT_OPEN"
	return "BOTH_DOORS_OPEN" if is_open("L1") and is_open("L2") else OUT

func _harm() -> String:
	for room in [state["at"], "REFUGE"]:
		if oxygen_kpa(room) <= float(p["low_oxygen_kpa"]):
			return "THIN_AIR"
	return "SMOKE_IN_THE_REFUGE" if sight_m("REFUGE") < float(p["fire"]["lost_below_m"]) else ""

# ---- one step of the world ---------------------------------------------------------------------------------------------------------------------

func _full_kg(rooms: Array) -> float:
	return float(p["air_kg_m3"]) * _volume_m3(rooms)

func _volume_m3(rooms: Array) -> float:
	return rooms.reduce(func(sum, room): return sum + float(p["rooms_m3"][room]), 0.0)

func _gas_kg(rooms: Array) -> float:
	return rooms.reduce(func(sum, room): return sum + state["gas_kg"][room], 0.0)

func _share_out(rooms: Array, gas_kg: float) -> void:
	var volume_m3 := _volume_m3(rooms)
	for room in rooms:
		state["gas_kg"][room] = gas_kg * float(p["rooms_m3"][room]) / volume_m3

func _drift_smoke() -> void:
	var step_s := float(p["step_s"])
	state["burnt_kg"][q["fire"]] += float(p["fire"]["burns_kg_s"]) * step_s
	for door in state["open"]:
		var one: String = p["doors"][door]["between"][0]
		var other: String = p["doors"][door]["between"][1]
		var through_m3 := float(p["fire"]["air_through_an_open_door_m_s"]) * float(p["doors"][door]["clear_m2"]) / 2.0 * step_s
		var moved_kg: float = through_m3 * (state["burnt_kg"][one] / float(p["rooms_m3"][one]) - state["burnt_kg"][other] / float(p["rooms_m3"][other]))
		state["burnt_kg"][one] -= moved_kg
		state["burnt_kg"][other] += moved_kg

func _valve_kg_s(high_kpa: float, low_kpa: float) -> float:
	var k := float(p["heat_capacity_ratio"])
	var ratio := maxf(low_kpa / high_kpa, pow(2.0 / (k + 1.0), k / (k - 1.0)))
	var density := float(p["air_kg_m3"]) * high_kpa / float(p["pressure_kpa"])
	return float(p["valve_m2"]) * sqrt(2.0 * k / (k - 1.0) * high_kpa * 1000.0 * density * (pow(ratio, 2.0 / k) - pow(ratio, (k + 1.0) / k)))

func _let_air_through(door: String) -> void:
	var between: Array = p["doors"][door]["between"]
	var first_is_higher := kpa_in(between[0]) >= kpa_in(between[1])
	var high: String = between[0] if first_is_higher else between[1]
	var low: String = between[1] if first_is_higher else between[0]
	var high_side := joined(high)
	var low_side := joined(low)
	var high_m3 := _volume_m3(high_side)
	var low_m3 := _volume_m3(low_side)
	var high_kg := _gas_kg(high_side)
	var low_kg := _gas_kg(low_side)
	var to_level_kg := (kpa_in(high) - kpa_in(low)) / float(p["pressure_kpa"]) * float(p["air_kg_m3"]) * high_m3 * low_m3 / (high_m3 + low_m3)
	var moved_kg := minf(_valve_kg_s(kpa_in(high), kpa_in(low)) * float(p["step_s"]), to_level_kg)
	var smoke_kg: float = moved_kg * state["burnt_kg"][high] / state["gas_kg"][high]
	state["burnt_kg"][high] -= smoke_kg
	state["burnt_kg"][low] += smoke_kg
	_share_out(high_side, high_kg - moved_kg)
	_share_out(low_side, low_kg + moved_kg)

func _step(valve: String) -> void:
	if q.has("hole"):
		var rooms := joined(q["hole"])
		_share_out(rooms, _gas_kg(rooms) * exp(-float(p["step_s"]) * float(p["full_outflow_kg_s"]) / _full_kg(rooms)))
	if q.has("fire"):
		_drift_smoke()
	if valve != "":
		_let_air_through(valve)
	state["clock_s"] += float(p["step_s"])
	state["ending"] = _harm()
