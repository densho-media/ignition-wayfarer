extends SceneTree
## Headless check of the ship's body alone (no scene, no ship): WfShipBodyProof on the packaged numbers of src/wayfarer/ship_body.py.
##   godot --headless --path godot --script res://scripts/systems/verify_ship_body.gd [-- <folder with the ring packages>]
## Prints one WF_GODOT_SHIP_BODY line and quits.

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var began := Time.get_ticks_msec()
	var found := WfShipBodyProof.new().run(args[0] if not args.is_empty() else "res://generated")
	found["notes"]["seconds"] = (Time.get_ticks_msec() - began) / 1000.0
	print("WF_GODOT_SHIP_BODY ", JSON.stringify(found, "", true, true))
	quit(0 if found["result"] == "PASS" else 1)
