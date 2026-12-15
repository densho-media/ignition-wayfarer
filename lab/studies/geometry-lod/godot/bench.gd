extends Node3D
## #126: one variant of the DOCKED ship at fixed views. Loads the ship (timed), then for each view holds the camera still, warms up and
## records wall-clock frame times, draw calls, objects and primitives in frame; then a dolly from near to far records primitives per
## step. Natively (xvfb, llvmpipe) it saves a still per view and per dolly step; on the web the page reads the WF_BENCH line.
##   godot --path <variant project> -- [--stills=<dir>] [--frames=N] [--warm=N] [--views=id,id] [--no-dolly] [--size=WxH]
##       [--lod-threshold=<px>]   the viewport's mesh_lod_threshold (Godot's default 1.0), the runtime knob of an adaptive quality
## The web page passes the same arguments in window.WF_BENCH_ARGS.

const CONFIG := "res://bench.json"
const CLEAR := Color(0.025, 0.035, 0.05, 1)

var cfg: Dictionary
var args: Dictionary = {"frames": 60, "warm": 20, "stills": "", "views": "", "dolly": true}
var camera := Camera3D.new()
var plan: Array = []
var step := -1
var phase := ""
var hold := 0
var last_us := 0
var record: Dictionary = {}
var samples: Dictionary = {}
var result := {"views": {}, "dolly": []}

func _ready() -> void:
	_read_args()
	cfg = JSON.parse_string(FileAccess.get_file_as_string(CONFIG))
	if args.has("size"):
		var wh: PackedStringArray = str(args.size).split("x")
		get_window().size = Vector2i(int(wh[0]), int(wh[1]))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if args.has("lod-threshold"):
		get_viewport().mesh_lod_threshold = float(args["lod-threshold"])
	result["lod_threshold_px"] = get_viewport().mesh_lod_threshold
	result["variant"] = cfg.variant
	result["load"] = _load_ship()
	_stage_lights()
	camera.near = 0.05
	camera.far = 4000.0
	camera.fov = float(cfg.get("fov_deg", 70.0))
	add_child(camera)
	camera.current = true
	var wanted: Array = Array(str(args.views).split(",", false))
	for v in cfg.views:
		if wanted.is_empty() or wanted.has(v.id):
			plan.append({"kind": "view", "id": v.id, "eye": _v(v.eye), "target": _v(v.target), "lamp": v.get("lamp", false)})
	if args.dolly and cfg.has("dolly"):
		var d: Dictionary = cfg.dolly
		for i in int(d.steps):
			var t := float(i) / float(int(d.steps) - 1)
			var dist := lerpf(float(d.near_m), float(d.far_m), pow(t, 2.0))
			var dir := (_v(d.eye_dir)).normalized()
			plan.append({"kind": "dolly", "id": "dolly_%02d" % i, "distance_m": dist, "eye": _v(d.target) + dir * dist,
				"target": _v(d.target), "lamp": false})
	_next()

func _read_args() -> void:
	var raw: Array = Array(OS.get_cmdline_user_args())
	if OS.has_feature("web"):
		var js = JavaScriptBridge.eval("JSON.stringify(window.WF_BENCH_ARGS || [])", true)
		raw = JSON.parse_string(str(js))
	for a in raw:
		var s := str(a)
		if s == "--no-dolly":
			args.dolly = false
		elif s.begins_with("--") and s.contains("="):
			var k := s.substr(2, s.find("=") - 2)
			var val := s.substr(s.find("=") + 1)
			args[k] = int(val) if k in ["frames", "warm"] else val

func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

func _load_ship() -> Dictionary:
	var out := {}
	var t0 := Time.get_ticks_usec()
	var ship: Node3D
	if cfg.get("runtime_gltf", false):
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		var err := doc.append_from_file(cfg.ship, state)
		out["parse_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
		ship = doc.generate_scene(state) as Node3D
		out["error"] = err
	else:
		var packed := load(cfg.ship) as PackedScene
		out["parse_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
		var t1 := Time.get_ticks_usec()
		ship = packed.instantiate() as Node3D
		out["instantiate_ms"] = (Time.get_ticks_usec() - t1) / 1000.0
	add_child(ship)
	out["load_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
	var meshes := ship.find_children("*", "MeshInstance3D", true, false)
	var tris := 0
	for m in meshes:
		var mesh: Mesh = (m as MeshInstance3D).mesh
		if mesh == null:
			continue
		for s in mesh.get_surface_count():
			var rs: Dictionary = RenderingServer.mesh_get_surface(mesh.get_rid(), s)
			tris += int(rs.get("index_count", rs.get("vertex_count", 0))) / 3
	out["mesh_instances"] = meshes.size()
	out["lod0_triangles"] = tris
	return out

func _stage_lights() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = CLEAR
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.32, 0.34, 0.38)
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.1
	sun.shadow_enabled = false
	sun.rotation_degrees = Vector3(-38.0, 32.0, 0.0)
	add_child(sun)
	var lamp := OmniLight3D.new()
	lamp.name = "CameraLamp"
	lamp.omni_range = 9.0
	lamp.light_energy = 0.35
	camera.add_child(lamp)

func _next() -> void:
	step += 1
	if step >= plan.size():
		_finish()
		return
	var p: Dictionary = plan[step]
	var up := Vector3.UP if absf((p.target - p.eye).normalized().y) < 0.98 else Vector3.FORWARD
	camera.global_transform = Transform3D(Basis.IDENTITY, p.eye).looking_at(p.target, up)
	(camera.get_node("CameraLamp") as OmniLight3D).visible = p.lamp
	record = {"id": p.id}
	samples = {"ms": [], "calls": [], "prims": [], "objects": []}
	phase = "warm"
	hold = int(args.warm) if p.kind == "view" else 3
	last_us = Time.get_ticks_usec()

func _process(_delta: float) -> void:
	if step < 0 or step >= plan.size():
		return
	var now := Time.get_ticks_usec()
	var dt := (now - last_us) / 1000.0
	last_us = now
	var p: Dictionary = plan[step]
	if phase == "warm":
		hold -= 1
		if hold <= 0:
			phase = "measure"
			hold = int(args.frames) if p.kind == "view" else 1
		return
	if phase == "measure":
		samples.ms.append(dt)
		samples.calls.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		samples.prims.append(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
		samples.objects.append(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME))
		hold -= 1
		if hold <= 0:
			_close(p)
		return

func _close(p: Dictionary) -> void:
	var ms: Array = samples.ms.duplicate()
	ms.sort()
	record["primitives"] = samples.prims.max()
	record["draw_calls"] = samples.calls.max()
	record["objects"] = samples.objects.max()
	if p.kind == "view":
		record["frames"] = ms.size()
		record["frame_ms_median"] = ms[ms.size() / 2]
		record["frame_ms_p95"] = ms[int(ms.size() * 0.95)]
		record["video_mem_mb"] = Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0
		record["buffer_mem_mb"] = Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0
	else:
		record["distance_m"] = p.distance_m
	if str(args.stills) != "":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [args.stills, p.id])
	if p.kind == "view":
		result.views[p.id] = record
		print("WF_BENCH_VIEW ", JSON.stringify(record))
	else:
		result.dolly.append(record)
	phase = ""
	_next()

func _finish() -> void:
	result["memory"] = {"static_mb": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		"video_mb": Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		"buffer_mb": Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0,
		"texture_mb": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0}
	result["renderer"] = RenderingServer.get_video_adapter_name()
	result["size"] = [get_window().size.x, get_window().size.y]
	result["args"] = args
	print("WF_BENCH ", JSON.stringify(result))
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.WF_BENCH_DONE = true", true)
	else:
		get_tree().quit(0)
