extends "res://scripts/machines/bays/ring_exit_a.gd"
## The control post of ring exit B: ring A's way out once more, in a ring that turns the other way.

func _init() -> void:
	super()
	ring = "RING_B"
	bay = "Prod_RB_EXIT_POST_Console_desk"
	stands_in = "Ring_2_Circ_Light_1_10"
