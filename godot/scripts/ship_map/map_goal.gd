class_name WfMapGoal
extends RefCounted
## The place the visitor picked on the map and is being led to. The session keeps it, so the way goes on through the suit room, the airlock
## and the flight outside, and back again.

const KEPT_AS := "map_goal"

static func place() -> Dictionary:
	var id := str(WfSession.habitat.get(KEPT_AS, ""))
	return WfShipPlaces.by_id(id) if id != "" else {}

static func is_set() -> bool:
	return not place().is_empty()

static func lead_to(picked: Dictionary) -> void:
	WfSession.habitat[KEPT_AS] = picked["id"]

static func forget() -> void:
	WfSession.habitat.erase(KEPT_AS)

static func is_outside() -> bool:
	return WfShipPlaces.is_outside(place())
