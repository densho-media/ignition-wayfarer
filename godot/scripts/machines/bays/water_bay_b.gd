extends "res://scripts/machines/bays/water_bay.gd"
## The water bay of ring B: the ship's second water system.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_WATER_Membranes"
	stands_in = "Ring_2_Circ_Light_3_04"

func parts() -> Array:
	return super() + [WfMachinePart.make("Never joined", "sections", "Two water systems, never joined, so one leak cannot foul both.", WfMachineLook.WATER, WfTwinReasons.never_joined)]
