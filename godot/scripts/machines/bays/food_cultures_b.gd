extends "res://scripts/machines/bays/food_cultures.gd"
## The culture bay of ring B: the second set of tanks.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_CULT_Yeast"

func parts() -> Array:
	return super() + [WfMachinePart.make("The other ring's", "jar", "One spoiled tank is why there are always two.", WfFoodLook.PROTEIN, WfTwinReasons.spoiled_tank)]
