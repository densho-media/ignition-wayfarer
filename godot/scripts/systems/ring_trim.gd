class_name WfRingTrim
extends RefCounted
## The balance of a ring (src/wayfarer/ring_trim.py): the runtime copy. It repeats the module's two ways of moving water on the packaged
## parameters and shows nothing unless it reproduces the packaged checkpoints. Kept in the session once a visitor has touched it.

const FILE := "res://generated/wf_ring_trim.json"
const KEPT_AS := {"RING_A": "ring_trim", "RING_B": "ring_trim_b"}
const SPREAD_OUT := -1
const NOWHERE := -1

var p := {}
var state := {}                         # {kg, place, by_itself}
var into := NOWHERE                     # the store a visitor pumps to; never kept, a hand valve shuts when it is let go
var turns := 1.0                        # which way the ring goes round: 1 toward growing angles, -1 the other way
var _ring := ""

static func load_package(ring := "RING_A") -> WfRingTrim:
	if not FileAccess.file_exists(FILE):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var trim := WfRingTrim.new()
	trim.p = doc["params"]
	if not trim._reproduces(doc["checkpoints"], float(doc["tolerance_kg"])):
		push_error("RING TRIM: the model does not reproduce its reference")
		return null
	trim._ring = ring
	trim.turns = float(doc["rings"][ring]["turns"])
	trim.p["places"] = doc["rings"][ring]["places"]
	trim.state = WfSession.habitat.get(KEPT_AS[ring], trim._even())
	return trim

func _even() -> Dictionary:
	return {"kg": p["tanks"].map(func(_tank): return float(p["tank_kg"])), "place": SPREAD_OUT, "by_itself": true}

func _reproduces(checkpoints: Array, tolerance_kg: float) -> bool:
	state = _even()
	for point in checkpoints:
		match point["does"]:
			"people": state["place"] = int(point["which"])
			"fill": _fill(int(point["which"]), float(point["seconds"]))
			"trim": _trim(float(point["seconds"]))
		var off := imbalance_kg_m() - Vector2(point["imbalance_kg_m"][0], point["imbalance_kg_m"][1])
		if off.length() > 1.0:              # a Vector2 holds 32-bit numbers
			return false
		for i in state["kg"].size():
			if absf(float(state["kg"][i]) - float(point["kg"][i])) > tolerance_kg:
				return false
	return true

static func _toward(angle_deg: float) -> Array:
	return [cos(deg_to_rad(angle_deg)), sin(deg_to_rad(angle_deg))]

func _pulls() -> Array:
	var x := 0.0
	var y := 0.0
	for i in p["tanks"].size():
		var out := _toward(float(p["tanks"][i]["angle_deg"]))
		x += float(state["kg"][i]) * float(p["radius_m"]) * out[0]
		y += float(state["kg"][i]) * float(p["radius_m"]) * out[1]
	if int(state["place"]) != SPREAD_OUT:
		var out := _toward(float(p["places"][int(state["place"])]["angle_deg"]))
		x += float(p["people_kg_m"]) * out[0]
		y += float(p["people_kg_m"]) * out[1]
	return [x, y]

## x towards the first store, y a quarter turn on.
func imbalance_kg_m() -> Vector2:
	var pulls := _pulls()
	return Vector2(pulls[0], pulls[1])

func _fill(tank: int, seconds: float) -> void:
	var kg: Array = state["kg"]
	var others := range(kg.size()).filter(func(i): return i != tank)
	var moved: float = float(p["pump_kg_s"]) * seconds
	for i in others:
		moved = minf(moved, float(kg[i]) * others.size())
	kg[tank] += moved
	for i in others:
		kg[i] -= moved / others.size()

func _trim(seconds: float) -> void:
	var pulls := _pulls()
	var changes: Array = p["tanks"].map(func(tank):
		var out := _toward(float(tank["angle_deg"]))
		return -2.0 / 3.0 * (pulls[0] * out[0] + pulls[1] * out[1]) / float(p["radius_m"]))
	var to_move: float = changes.reduce(func(sum, change): return sum + maxf(change, 0.0), 0.0)
	if to_move <= 0.0:
		return
	var done := minf(1.0, float(p["pump_kg_s"]) * seconds / to_move)
	for i in changes.size():
		state["kg"][i] += done * changes[i]

func pass_time(seconds: float) -> void:
	if state["by_itself"]:
		_trim(seconds)
	elif into != NOWHERE:
		_fill(into, seconds)

func off_kg_m() -> float:
	return imbalance_kg_m().length()

func wobble_mm() -> float:
	return off_kg_m() * float(p["at_limit_mm"]) / float(p["limit_kg_m"])

func pull_on_axle_n() -> float:
	return off_kg_m() * float(p["spin_rad_s"]) ** 2

func is_smooth() -> bool:
	return off_kg_m() <= float(p["smooth_kg_m"])

## The pumps stop minding the ring just as the people gather in the next place.
func leave_it_to_the_visitor() -> void:
	state["by_itself"] = false
	state["place"] = (int(state["place"]) + 1) % p["places"].size()
	WfSession.habitat[KEPT_AS[_ring]] = state

func mind_itself() -> void:
	state["by_itself"] = true
	into = NOWHERE

func pump_to(tank: int) -> void:
	into = NOWHERE if into == tank else tank
