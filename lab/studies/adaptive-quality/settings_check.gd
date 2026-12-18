extends SceneTree
## #124 fixture: the Graphics setting through the WfInput autoload. Cycles every setting on a desktop and on a touch-first phone
## (DPR 3), reads what reached the root viewport, checks that the setting is saved apart from the controls profile and that a
## pinned -- --graphics=<setting> is never saved. Prints one JSON line.
## Run: godot-4 --headless --path <play project> --script <abs path>/settings_check.gd [-- --graphics=low]

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var I: Node = root.get_node("WfInput")
	var q: Node = I.quality
	var out := {"pinned": q.pinned, "rows": [], "fails": []}
	for touch_first in [false, true]:
		I.touch.primary = touch_first
		I.touch.dpr = 3.0 if touch_first else 1.0
		for _i in q.SETTINGS.size():
			q.next_setting()
			out.rows.append({"touch_first": touch_first, "setting": q.setting, "mode": q.mode, "rungs": q.ladder.rungs.size(),
				"scale": snappedf(root.scaling_3d_scale, 0.001), "lod_px": root.mesh_lod_threshold})
	for r in out.rows:
		var want_mode: String = r.setting if r.setting != "default" else ("auto" if r.touch_first else "high")
		if r.mode != want_mode:
			out.fails.append("mode %s for %s" % [r.mode, r.setting])
		if r.scale < q.SCALE_MIN - 1e-3 or r.scale > 1.0 + 1e-3:
			out.fails.append("scale %s out of bounds" % r.scale)
		if r.mode == "high" and r.lod_px != 1.0:
			out.fails.append("high must keep full LOD detail")
	var saved := ConfigFile.new()
	var has_file := saved.load(q.SETTINGS_PATH) == OK
	if q.pinned and has_file and saved.get_value("graphics", "setting", "") != "default":
		out.fails.append("a pinned setting was saved")
	if not q.pinned and not has_file:
		out.fails.append("the setting was not saved")
	var controls := ConfigFile.new()
	if controls.load(I.profile_path) == OK and controls.has_section("graphics"):
		out.fails.append("graphics written into the control profile")
	out["result"] = "PASS" if out.fails.is_empty() else "FAIL"
	print(JSON.stringify(out))
	quit()
