extends SceneTree
## The ship in the hero look from given cameras, for the comparison sheet (tools/hero_sheet.py): the spacewalk's package and light, no
## astronaut. xvfb-run godot-4 --path godot --script res://scripts/review/hero_sheet.gd -- --views=<json> --fov=35 --out=<dir>

const SETTLE_FRAMES := 8

func _initialize() -> void:
	var asked := {}
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			asked[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	_shoot.call_deferred(JSON.parse_string(asked.views), float(asked.get("fov", "35")), asked.out)

func _shoot(views: Dictionary, fov_deg: float, out: String) -> void:
	DirAccess.make_dir_recursive_absolute(out)
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://generated/manifest_docked.json"))
	var hero: Dictionary = manifest.look.hero
	var look = load("res://scripts/hero_look.gd")
	var world := WorldEnvironment.new()
	world.environment = look.environment(hero)
	var ship: Node3D = load("res://generated/wayfarer_docked.glb").instantiate()
	load("res://scripts/ship_skin.gd").apply(ship, manifest)
	var camera := Camera3D.new()
	for n in [world, look.key_light(hero), look.fill_light(hero), ship, camera]:
		root.add_child(n)
	camera.fov = fov_deg
	camera.near = 0.5
	camera.far = 5000.0
	camera.make_current()
	for view in views:
		var v: Array = views[view]
		camera.look_at_from_position(Vector3(v[0], v[1], v[2]), Vector3(v[3], v[4], v[5]))
		for i in SETTLE_FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("%s.png" % view))
	quit()
