extends "res://scripts/machines/bays/heat_pump.gd"
## The heat bay of ring B: the ship's second heat system.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_HEAT_Frame"
	stands_in = "Ring_2_Circ_Light_2_12"

func parts() -> Array:
	return super() + [WfMachinePart.make("The second system", "cooler", "The second heat system. The rings do not share it.", WfMachineLook.ink_of_heat(0.0), WfTwinReasons.cooler)]
