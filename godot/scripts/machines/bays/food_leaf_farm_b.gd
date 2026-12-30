extends "res://scripts/machines/bays/food_leaf_farm.gd"
## The leaf and fruit farm of ring B.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_LEAF_Control_Board"
	stands_in = "Ring_2_Circ_Light_3_02"

func parts() -> Array:
	return super() + [WfMachinePart.make("Night hours", "clock", "Lamps run at night, when the ring needs less power.", WfFoodLook.LAMP, WfTwinReasons.night_hours)]
