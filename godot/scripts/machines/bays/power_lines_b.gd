extends "res://scripts/machines/bays/power_lines.gd"
## The power bay of ring B.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_POWER_Frame"

func parts() -> Array:
	return super() + [WfMachinePart.make("Beside the farm", "leaf", "It sits beside the farm, the largest load.", WfMachineLook.GOOD, WfTwinReasons.beside_the_farm)]
