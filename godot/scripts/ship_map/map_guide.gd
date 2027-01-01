class_name WfMapGuide
extends RefCounted
## What the ship map asks the experience it is opened in: where the visitor is, where they are heading, and how to be led somewhere else.
## One guide per experience; the map itself is the same in all of them.

var host

func _init(h) -> void:
	host = h

func here() -> Dictionary:
	return WfShipPlaces.by_id(WfShipPlan.HELM)

func next_id() -> String:
	return str(WfMapGoal.place().get("id", ""))

func is_a_stop(_id: String) -> bool:
	return false

func is_seen(_id: String) -> bool:
	return false

func way_to(place: Dictionary) -> Array:
	return WfShipPlan.of_the_ship().way(here(), place)

func go(place: Dictionary) -> void:
	WfMapGoal.lead_to(place)

func can_ride_to(_place: Dictionary) -> bool:
	return false

func ride_to(_place: Dictionary) -> String:
	return ""

func drone_at() -> Vector3:
	return Vector3.INF

func to_do() -> Array:
	return []

func starts_with() -> WfShipView.Area:
	return WfShipView.Area.SHIP

func goes_on_foot() -> bool:
	return true

func map_action() -> String:
	return "exc.map"
