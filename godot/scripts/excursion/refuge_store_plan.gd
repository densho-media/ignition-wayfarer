class_name WfRefugeStorePlan
extends RefCounted
## The ways into the storm refuge and the storeroom as src/wayfarer/refuge_store.py lays them (wf_refuge_store.json, PROTOTYPE), and the
## switches that start them: --with-refuge-store opens both rooms from the trunk; --with-start-at-refuge begins the walk beside them,
## --with-start-under-thrust on the trunk ladder with the drive on. The storm practice (WfStormPractice) opens them too.

const PART := "refuge-store"
const STARTS_BESIDE_THEM := "start-at-refuge"
const STARTS_UNDER_THRUST := "start-under-thrust"
const FILE := "res://generated/wf_refuge_store.json"

static var _read := {}

static func on() -> bool:
	return [PART, STARTS_BESIDE_THEM, STARTS_UNDER_THRUST, WfStormPractice.PART].any(WfTrial.on) and not plan().is_empty()

static func plan() -> Dictionary:
	if _read.is_empty() and FileAccess.file_exists(FILE):
		_read = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _read

static func room(id: String) -> Dictionary:
	return plan()["rooms"][id]

static func way(id: String, under_thrust: bool) -> Array:
	return plan()["ways"][_state(under_thrust)][id]

static func hatch_stops_m(under_thrust: bool) -> Array:
	return room("store")["hatch_stops_m"][_state(under_thrust)]

static func _state(under_thrust: bool) -> String:
	return "under_thrust" if under_thrust else "weightless"

static func middle_of_the_port(id: String) -> Vector3:
	return Vector3(float(room(id)["port"]["x_m"]), 0.0, 0.0)

static func outward(id: String) -> Vector3:
	var angle := deg_to_rad(float(room(id)["port"]["angle_deg"]))
	return WfLine.g([0.0, cos(angle), sin(angle)])
