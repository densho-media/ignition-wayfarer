extends WfSafetyKit

func _init() -> void:
	super("B180a", "Prod_RB_SAFE_A_Board", "Ring_2_Circ_Light_2_08")
	ring = "RING_B"

func parts() -> Array:
	return super() + [WfMachinePart.make("Closed sections", "sections", "Nine closed sections, so one hole never empties the ring.", WfMenuLook.AIR, WfTwinReasons.sections)]
