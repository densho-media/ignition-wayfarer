extends WfAirlockCheck
var out := ""
var took: Array = []
var film := 0
var every := 1
var _last := Transform3D()
var _was := ""

func _run() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--film="):
			out = a.trim_prefix("--film=")
	DirAccess.make_dir_recursive_absolute(out)
	WfInput.touch_intro_done = true
	WfSession.fly("voyage")
	RenderingServer.frame_post_draw.connect(_shot)
	film = 0
	var walk = await _scene("excursion")
	await _ticks(30)
	await _into_the_chamber(walk)
	var voyage: WfVoyage = WfSession.flight
	voyage.command_helm("go", "MARS")
	await _ticks(3)
	_fly_until(voyage, "CLEAR")
	await _ticks(60)
	pass
	_film("out", 1)
	await _frames(4)
	await press_walk(walk, "Use · suit up")
	var ops = await _scene("exterior", walk)
	await _frames(40)
	_film("out", 10)
	await _comes_to(ops, "CABIN")
	film = 0
	await press_eva(ops, "evaops.interact")
	await _comes_to(ops, "VACUUM")
	await press_eva(ops, "evaops.interact")
	await _comes_to(ops, "OUTER_OPEN")
	pass
	_film("way", 45)
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 90.0)
	film = 0
	await _back_through_the_hatch(ops)
	pass
	_film("in", 1)
	await _frames(4)
	await press_eva(ops, "evaops.interact")
	walk = await _scene("excursion", ops)
	await _frames(40)
	film = 0
	FileAccess.open(out.path_join("views.json"), FileAccess.WRITE).store_string(JSON.stringify(took))
	print("FILM done ", took.size(), " fails ", fails)
	get_tree().quit()

# draws only the filmed frames; needs --fixed-fps, and must go if the game gets GPU particles
func _process(_dt: float) -> void:
	if film > 0:
		film += 1
	RenderingServer.render_loop_enabled = film > 0 and film % every == 0

func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _film(name: String, step: int) -> void:
	_was = name
	every = step
	film = 1

func _shot() -> void:
	if film == 0:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var v := cam.global_transform
	var file := "%s_%04d.jpg" % [_was, film]
	get_viewport().get_texture().get_image().save_jpg(out.path_join(file), 0.8)
	took.append({"file": file, "scene": WfSession.perspective, "p": [v.origin.x, v.origin.y, v.origin.z], "f": [-v.basis.z.x, -v.basis.z.y, -v.basis.z.z],
		"moved_m": snappedf(v.origin.distance_to(_last.origin), 0.001), "turned_deg": snappedf(rad_to_deg((-v.basis.z).angle_to(-_last.basis.z)), 0.1), "fov": cam.fov})
	_last = v
