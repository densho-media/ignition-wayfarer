extends SceneTree
## Headless check of the radiation storm alone (no scene, no ship): every packaged storm at every distance must reproduce its checkpoints. Development tool:
##   godot --headless --path godot --script res://scripts/systems/verify_radiation_storm.gd -- <path to wf_radiation_storm.json>

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var path: String = args[0] if args.size() > 0 else WfRadiationStorm.FILE
	var doc: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	var failed := [] if doc != null else ["no package at " + path]
	var reproduced := 0
	if doc != null:
		for storm_code in doc["params"]["storms"]:
			for place_in_space in doc["params"]["distance"]["places"]:
				if WfRadiationStorm.load_package(storm_code, place_in_space, path) == null:
					failed.append(storm_code + " at " + place_in_space)
				else:
					reproduced += 1
	print("RADIATION_STORM_VERIFY ", JSON.stringify({"result": "PASS" if failed.is_empty() else "FAIL", "reproduced": reproduced, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
