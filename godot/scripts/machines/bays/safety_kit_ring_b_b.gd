extends WfSafetyKit

func _init() -> void:
	super("B180b", "Prod_RB_SAFE_B_Board", "Ring_2_Circ_Light_2_10")
	ring = "RING_B"

func parts() -> Array:
	return super() + [WfMachinePart.make("Closed sections", "sections", "Nine closed sections, so one hole never empties the ring.", WfMenuLook.AIR, WfTwinReasons.sections)]
