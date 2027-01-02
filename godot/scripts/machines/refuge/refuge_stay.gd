class_name WfRefugeStay
extends RefCounted
## One stay of twelve people behind the refuge's shut door, shared by the panels of its machines (WfRefugeMachine). It only moves WfRefugeLife; what
## less water in the wall means comes ready from refuge_wall.py. Each panel begins with the door just shut.

const WALL_FILE := "res://generated/wf_refuge_wall.json"
const STEPS_A_FRAME := 12               # a slow device lets fewer hours pass, never a longer step
const UNWELL_SHARE_OF_OXYGEN_LOST := 0.5    # people begin to fail half way to the limit, PROTOTYPE
const FAN_CASE := "FAN"

var life: WfRefugeLife
var wall_rows: Array = []
var st := {}
var _due_s := 0.0
var _seen := {}

static func load_package() -> WfRefugeStay:
	var model := WfRefugeLife.load_package()
	if model == null or not FileAccess.file_exists(WALL_FILE):
		return null
	var stay := WfRefugeStay.new()
	stay.life = model
	stay.wall_rows = JSON.parse_string(FileAccess.get_file_as_string(WALL_FILE))["rows"]
	stay.begin()
	return stay

func begin() -> void:
	st = life.start()
	_due_s = 0.0
	_seen = {}

func hours() -> float:
	return st["t_s"] / WfRefugeLife.HOUR_S

func planned_h() -> float:
	return life.p["hours"]

func apply(event: Array) -> void:
	life.apply(st, event)
	_seen = {}

func seen() -> Dictionary:
	if _seen.is_empty():
		_seen = life.readout(st)
	return _seen

func runs(load_id: String) -> bool:
	return load_id in seen()["runs"]

func pass_hours(passing_h: float, until_h := INF) -> void:
	_due_s = minf(_due_s + passing_h * WfRefugeLife.HOUR_S, STEPS_A_FRAME * WfRefugeLife.STEP_S)
	while _due_s >= WfRefugeLife.STEP_S and hours() < until_h and not harms():
		life.step(st)
		_due_s -= WfRefugeLife.STEP_S
		_seen = {}

func cartridges_h() -> float:
	return _lasts_h("co2_room", "co2_kg_s")

func oxygen_h() -> float:
	return _lasts_h("oxygen", "o2_kg_s")

func _lasts_h(store: String, rate: String) -> float:
	return st["left"][store] / (st["people"] * life.p["effort"] * life.p[rate]) / WfRefugeLife.HOUR_S

func air_is_cleaned() -> bool:
	return runs("FAN") and st["left"]["co2_room"] > 0.0

func oxygen_flows() -> bool:
	return not st["failed"]["OXYGEN"] and st["left"]["oxygen"] > 0.0

## A limit is passed and what would bring the room back under it does not work: time waits.
func harms() -> bool:
	var over := life.passed(seen())
	return "co2" in over and not air_is_cleaned() or "oxygen" in over and not oxygen_flows() or "feels_like" in over or "wet_bulb" in over

func air() -> Dictionary:
	var now: float = seen()["co2_kPa"]
	var limit: Dictionary = life.p["limits"]
	return {"now": now, "good_to": limit["co2_mean_kPa"], "bad_from": limit["co2_kPa"], "ends_at": limit["co2_kPa"] * 1.25, "says": "%.1f kPa CO₂" % now}

func oxygen_lost() -> Dictionary:
	var full: float = life.p["oxygen_Pa"] / 1000.0
	var room: float = full - float(life.p["limits"]["oxygen_kPa"])
	return {"now": maxf(full - seen()["oxygen_kPa"], 0.0), "good_to": room * UNWELL_SHARE_OF_OXYGEN_LOST, "bad_from": room, "ends_at": room * 1.25, "says": "%.0f kPa O₂" % seen()["oxygen_kPa"]}

func people_feel() -> float:
	return maxf(WfMachineLook.unwell(air()), WfMachineLook.unwell(oxygen_lost()))

## The hours from a stopped fan to the limit, from the packaged case.
func without_fan_h() -> float:
	var case: Dictionary = life.doc["cases"][life.doc["cases"].find_custom(func(one): return one["id"] == FAN_CASE)]
	return case["result"]["lasts_h"] - case["events"][0][0]
