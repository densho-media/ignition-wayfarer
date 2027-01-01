extends SceneTree
## Machines that only the game draws, as .glb for the Equipment page (src/wayfarer/export/equipment_gltf.py --transport reads the result).
##   godot-4 --headless --path godot --script res://scripts/review/equipment_models.gd -- <folder>

func _init() -> void:
	var folder: String = OS.get_cmdline_user_args()[0]
	var drone := WfTransportDroneModel.new(WfEvaPkg.load_package()["transport"]).drone()
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var failed := document.append_from_scene(drone, state)
	if failed == OK:
		failed = document.write_to_filesystem(state, folder.path_join("transport-drone.glb"))
	drone.free()
	quit(failed)
