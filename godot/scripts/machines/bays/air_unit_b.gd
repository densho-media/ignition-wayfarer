extends "res://scripts/machines/bays/air_unit.gd"
## The air bay of ring B: ring A's air unit once more, with the same parts.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_AIR_Fan"
	stands_in = "Ring_2_Circ_Light_2_14"

func parts() -> Array:
	return super() + [WfMachinePart.make("One in each ring", "fan", "Same parts in both rings, so each can save the other.", WfMenuLook.AIR, WfTwinReasons.fan)]
