class_name WfVisitRecord
extends RefCounted
## What a kept visit may hold (#442). A record comes back days later, perhaps into a newer game or damaged: each part is measured against
## the shape its owner reads, a part that does not fit is left out and named, and everything else goes on. The owner of a part still
## decides what its values mean. Keys beginning with "?" may be missing, "*" stands for any key, unknown keys do no harm.

const SCHEMA := 1
const NUMBER := 0.0
const TEXT := ""
const YES_OR_NO := false
const PAIR := [NUMBER, NUMBER]
const TRIPLE := [NUMBER, NUMBER, NUMBER]
const ONE_OF := "one of"
const MAY_BE_EMPTY := "may be empty"
const NOT_HERE := "not here"
const ANYTHING := {}
const NUMBERS := {"*": NUMBER}

const SERVICE_LOG := "service log"
const DONE_ON_A_WAY := {MAY_BE_EMPTY: true, "done": NUMBERS, "flown_m": NUMBER, "started_s": NUMBER, "?at": {"p": TRIPLE, "q": [NUMBER, NUMBER, NUMBER, NUMBER], "gas_kg": NUMBER, "reserve_kg": NUMBER}}
const DRONE_LEFT := {"docked": YES_OR_NO, "?parked": YES_OR_NO, "drone_p": TRIPLE, "drone_q": [NUMBER, NUMBER, NUMBER, NUMBER], "drone_kg": NUMBER, "reserve_kg": NUMBER}
const ON_FOOT := {"deck": PAIR, "heading": TRIPLE, "path": [PAIR], "leaves_by": [TRIPLE], "arrives_facing": TRIPLE, "escorting": YES_OR_NO}

const PARTS := {
	"walk": {ONE_OF: [
		{"on": "RING_A|RING_B", "at": TRIPLE, "heading": TRIPLE, "?from_the_roof": YES_OR_NO}, {"on": "RAIL", "s": NUMBER}, {"on": "RING_A|RING_B|HELM|AIRLOCK", "?at": NOT_HERE, "?suited": YES_OR_NO}]},
	"worker": {"?done": NUMBERS, "?profile": {"*": [NUMBER]}, "?catch": ANYTHING, "?log": ANYTHING},
	"inspection": {"?steps": NUMBERS, "?target": {"id": TEXT, "label": TEXT, "p": TRIPLE, "standoff": TRIPLE, "component": TEXT, "?yard_scan": TEXT}, "?result": ANYTHING,
		"?outside": {"hold": TEXT, "docked": YES_OR_NO, "drone_p": TRIPLE, "drone_q": [NUMBER, NUMBER, NUMBER, NUMBER], "drone_kg": NUMBER, "reserve_kg": NUMBER},
		"?egress": YES_OR_NO, "?reentering": YES_OR_NO, "?drone_gas_kg_at_release": NUMBER},
	"first_shift": {"begun_s": NUMBER, "?ended_s": NUMBER},
	"spacewalk": DONE_ON_A_WAY,
	"airlock": {"?outside": {"?u": NUMBER, "?cycle": {"?kpa": NUMBER, "?inner": NUMBER, "?outer": NUMBER, "?inner_goal": NUMBER, "?outer_goal": NUMBER}, "?tether": YES_OR_NO,
		"?clip": TRIPLE, "?been_out": YES_OR_NO, "?homeward": YES_OR_NO, "?drone": DRONE_LEFT}},
	"ring_exit": {"?suit": NUMBER, "?outside": {MAY_BE_EMPTY: true, "stage": "ROOF|RING|STILL", "along_m": NUMBER, "homeward": YES_OR_NO}},
	"practice": {ONE_OF: [{"?runs": NUMBER, "beat": TEXT, "blade": NUMBER, "to_fly": {"*": ANYTHING}, "arrivals": ANYTHING, "voyage": ANYTHING, "?since": NUMBER, "?until": NUMBER},
		{"?runs": NUMBER, "?voyage": NOT_HERE}]},
}

const IN_THE_HABITAT := {
	"tour": {MAY_BE_EMPTY: true, "done": NUMBERS, "walked": {"*": [NUMBER]}, "walked_m": NUMBER, "started_s": NUMBER, "suggested": TEXT},
	"engineer": {"done": ANYTHING, "met": YES_OR_NO, "?came": YES_OR_NO,
		"?life": {MAY_BE_EMPTY: true, "beat": TEXT, "complete": YES_OR_NO, "leaves_w": ANYTHING, "stopped_or_started_s": NUMBER, "?log": SERVICE_LOG},
		"?off_the_round": {"at_s": NUMBER, "on_foot": ON_FOOT, "going_back": YES_OR_NO, "leads_to": TEXT, "topic": TEXT, "talk": TEXT}},
	"crew": NUMBERS,
	"live_ring": {"layout": TEXT, "log": SERVICE_LOG},
	"rings_helping": {"mine": "A|B", "beat": NUMBER, "home": {"A": NUMBER, "B": NUMBER}, "?was_on": [TEXT], "?lamps": NUMBERS},
	"ring_trim": {"kg": [NUMBER], "place": NUMBER, "by_itself": YES_OR_NO},
	"ring_trim_b": {"kg": [NUMBER], "place": NUMBER, "by_itself": YES_OR_NO},
	"ring_match": {"way": TEXT, "water_kg": NUMBER, "slower_rpm": NUMBER},
	"ring_leak": {"*": {"phase": TEXT, "gas_kg": NUMBER, "spent_kg": NUMBER, "foam_left_s": NUMBER, "hole_at": NUMBER, "found": YES_OR_NO, "plates": NUMBER}},
	"bay_fire": {"*": {"phase": TEXT, "co2_kg": NUMBER, "waited_s": NUMBER, "new_air_kg": NUMBER, "practices": NUMBER, "stopped": [TEXT]}},
	"atlas": [TEXT],
	"map_goal": TEXT,
	"tried": ANYTHING,
	"suit_worn": NUMBER,
}

const FLIGHTS := {
	"voyage": {"source": TEXT, "numbers": TEXT, "vectors": {"*": TEXT}, "texts": {"phase": TEXT, "*": TEXT}, "?log": [null], "?last_port": ANYTHING, "?warp_i": NUMBER},
	"training": {"source": TEXT, "s": TEXT, "x": TEXT, "?log": [null], "?warp_i": NUMBER},
}

const STAND_TOGETHER := [["worker", "inspection", "first_shift"], ["live_ring", "rings_helping"]]

const IN_WORDS := {"walk": "your place inside", "worker": "your first shift", "inspection": "your first shift", "first_shift": "your first shift", "spacewalk": "the stops outside",
	"airlock": "your place in the airlock", "ring_exit": "your place on the ring's roof", "practice": "the exercise at the helm", "tour": "the places seen in the rings",
	"engineer": "the engineer's lessons", "live_ring": "the rings' air and machines", "rings_helping": "the rings' air and machines", "ring_trim": "the rings' balance",
	"ring_trim_b": "the rings' balance", "ring_match": "the rings' balance", "ring_leak": "the leak practice", "bay_fire": "the fire practice", "atlas": "the Atlas",
	"map_goal": "the goal on the map", "tried": "the things you tried", "habitat": "the places seen in the rings", "flight": "the voyage (the ship is back at the Yard)",
	"assignments": "the missions you did", "mission": "the mission under way"}

var visit := {}
var left_out: Array[String] = []
var damaged := false
var _flies := ""

## `flies` is the fingerprint of the voyage this game flies; a voyage that another ship began cannot go on.
static func read(text: String, flies: String) -> WfVisitRecord:
	var record := WfVisitRecord.new()
	record._flies = flies
	var json := JSON.new()
	if text == "":
		return record
	if json.parse(text) != OK or not json.data is Dictionary or not _is_number(json.data.get("schema")) or int(json.data["schema"]) != SCHEMA:
		record.damaged = true
		return record
	record.visit = record._visit(json.data)
	record.visit["assignments"] = record._assignments(json.data.get("assignments", {}))
	return record

func in_words() -> String:
	if damaged:
		return "Your saved visit could not be read, so a new one begins."
	if left_out.is_empty():
		return ""
	return "Your visit goes on. The save was from an older ship or damaged, so these begin afresh: %s." % ", ".join(left_out)

func _leave_out(part: String) -> void:
	if not IN_WORDS.has(part):
		return
	if not IN_WORDS[part] in left_out:
		left_out.append(IN_WORDS[part])

func _visit(kept: Dictionary) -> Dictionary:
	var out := {"clock_s": maxf(0.0, kept["clock_s"]) if _is_number(kept.get("clock_s")) else 0.0, "on_shift": kept.get("on_shift") is bool and kept["on_shift"],
		"perspective": kept["perspective"] if kept.get("perspective") is String and WfSession.SCENES.has(kept["perspective"]) else ""}
	out.merge(_fitting(kept, PARTS))
	out["habitat"] = {}
	if kept.get("habitat", {}) is Dictionary:
		out["habitat"] = _fitting(kept.get("habitat", {}), IN_THE_HABITAT)
	else:
		_leave_out("habitat")
	out["flight_kind"] = "training" if str(kept.get("flight_kind", "")) == "training" else "voyage"
	out["flight"] = _flight(kept.get("flight", {}), out["flight_kind"])
	out["flight_days"] = kept["flight_days"] if not out["flight"].is_empty() and _is_number(kept.get("flight_days")) else 0.0
	return out

func _fitting(kept: Dictionary, shapes: Dictionary) -> Dictionary:
	var out := {}
	var fallen := []
	for part in shapes:
		if not kept.has(part) or kept[part] is Dictionary and kept[part].is_empty():
			continue
		if fits(kept[part], shapes[part]):
			out[part] = kept[part]
		else:
			fallen.append(part)
			_leave_out(part)
	for group in STAND_TOGETHER:
		if group.any(func(part): return part in fallen):
			for part in group:
				out.erase(part)
	return out

func _flight(kept, kind: String) -> Dictionary:
	if kept is Dictionary and kept.is_empty():
		return {}
	if fits(kept, FLIGHTS[kind]) and (kind != "voyage" or kept["source"] == _flies):
		return kept
	if not fits(kept, {"texts": {"phase": "MOORED"}}):
		_leave_out("flight")
	return {}

## The visitor's own visit, set aside while a mission runs on its practice ship, is a visit as well; a mission without it cannot end.
func _assignments(kept) -> Dictionary:
	if not kept is Dictionary:
		_leave_out("assignments")
		return {}
	var out := {}
	if fits(kept.get("done", {}), NUMBERS):
		out["done"] = kept.get("done", {})
	else:
		_leave_out("assignments")
	if not kept.has("free"):
		return out
	var own: Dictionary = kept["free"] if kept["free"] is Dictionary else {}
	if own.is_empty():
		_leave_out("walk")
	out["free"] = _visit(own)
	if out["free"]["perspective"] == "":
		out["free"]["perspective"] = "interior"
	if not kept.has("under_way"):
		return out
	if kept["under_way"] is String and not WfAssignments.of(kept["under_way"]).is_empty():
		out["under_way"] = kept["under_way"]
		if kept.get("seen") is String:
			out["seen"] = kept["seen"]
		if fits(kept.get("drone_left"), {"gas_kg": NUMBER, "at_s": NUMBER}):
			out["drone_left"] = kept["drone_left"]
		if WfStormPractice.fits(kept.get(WfStormPractice.KEPT_AS)):
			out[WfStormPractice.KEPT_AS] = kept[WfStormPractice.KEPT_AS]
	else:
		_leave_out("mission")
	return out

static func _is_number(value) -> bool:
	return (value is float or value is int) and is_finite(value)

static func fits(value, shape) -> bool:
	match typeof(shape):
		TYPE_NIL:
			return true
		TYPE_FLOAT:
			return _is_number(value)
		TYPE_BOOL:
			return value is bool
		TYPE_STRING:
			if shape == SERVICE_LOG:
				return value is String and WfServiceLog.goes_on(value)
			return value is String and (shape == TEXT or value in shape.split("|"))
		TYPE_ARRAY:
			return value is Array and (shape.size() == 1 or value.size() == shape.size()) and range(value.size()).all(func(i): return fits(value[i], shape[mini(i, shape.size() - 1)]))
		TYPE_DICTIONARY:
			return _fits_by_key(value, shape)
	return false

static func _fits_by_key(value, shape: Dictionary) -> bool:
	if shape.has(ONE_OF):
		return shape[ONE_OF].any(func(one): return fits(value, one))
	if not value is Dictionary:
		return false
	if shape.has(MAY_BE_EMPTY) and value.is_empty():
		return true
	for key: String in shape:
		if key in ["*", MAY_BE_EMPTY]:
			continue
		var field := key.trim_prefix("?")
		if value.has(field):
			if not fits(value[field], shape[key]):
				return false
		elif not key.begins_with("?"):
			return false
	if shape.has("*"):
		for key in value:
			if not shape.has(key) and not shape.has("?" + str(key)) and not fits(value[key], shape["*"]):
				return false
	return true
