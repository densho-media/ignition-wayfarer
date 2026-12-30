extends "res://scripts/machines/bays/ring_balance.gd"
## The balance bay of ring B, which turns the other way.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_BAL_Pumps"
	stands_in = "Ring_2_Circ_Light_3_14"

func parts() -> Array:
	return super() + [WfMachinePart.make("Two rings", "lap", "Both rings must match, or the ship begins to turn.", WfMachineLook.GOOD, WfTwinReasons.both_match)]
