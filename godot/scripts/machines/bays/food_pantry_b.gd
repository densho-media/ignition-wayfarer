extends "res://scripts/machines/bays/food_pantry.gd"
## The pantry of ring B, with the shelf of spares in its second room.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_PANTRY_A_Latches"
	stands_in = "Ring_2_Circ_Light_3_08"
	name = "Pantry and spares"

func parts() -> Array:
	return super() + [WfMachinePart.make("Spares", "converter", "Spares ride next to food. Both run out.", WfMenuLook.CHOSEN, WfTwinReasons.spares)]
