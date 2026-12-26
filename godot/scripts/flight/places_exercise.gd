class_name WfPlacesExercise
extends WfFlightExercise
## What the exercises share in which the visitor chooses where the ship is.

const NAMES := {"LUNA_YARD": "the Moon", "OORT": "the Oort region"}

func _options() -> int:
	return (numbers["places"] as Array).size()

func _first_option() -> int:
	return 1

func place_id(which := option) -> String:
	return numbers["places"][which]

func place_name(which := option) -> String:
	return NAMES.get(place_id(which), voyage.destinations[place_id(which)]["name"])

func _heading(which: int) -> String:
	return place_name(which).trim_prefix("the ")

func _stand_there() -> void:
	voyage.stand_at(place_id())
	if _helm.practice == self:
		_helm.practice_flight_changed()
