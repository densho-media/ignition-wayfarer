extends SceneTree
## #148: matched views of the worker route (ring A deck to the trunk work station), driven by the player's own inputs as WfWorkerCheck
## drives them, so a before and an after run stop at the same places. At each stop the body is at rest; the script holds the view, takes
## a still and records the frame times, draw calls, primitives and video memory. Deterministic with --fixed-fps 60 (the walk's physics
## advances one step per frame whatever the wall clock does). Between stops the 3-D rendering is off, so the route runs at physics speed.
##   xvfb-run -s "-screen 0 1280x720x24" godot-4 --path <play project> --fixed-fps 60 --resolution 1280x720 \
##     --script $PWD/lab/studies/route-lighting/route_views.gd -- --capture-route --graphics=high --out=<dir>

const HOLD_FRAMES := 90
const MEASURE_FRAMES := 120

var out_dir := ""
var I: Node
var h
var record := {"views": [], "fails": []}

func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out_dir = a.trim_prefix("--out=")
	DirAccess.make_dir_recursive_absolute(out_dir)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	I = root.get_node("WfInput")
	h = (load("res://scenes/excursion.tscn") as PackedScene).instantiate()
	root.add_child(h)
	_route.call_deferred()

func _frames(n: int) -> void:
	for i in n:
		await process_frame

func _ticks(n: int) -> void:
	for i in n:
		await physics_frame

## Turn the view to look along v (as WfExcursionCheck.face).
func _face(v: Vector3) -> void:
	var d: Vector3 = h.ref_basis().inverse() * v.normalized()
	h.yaw = atan2(-d.x, -d.z)
	h.pitch = asin(clampf(d.y, -1.0, 1.0))

func _wait_until(cond: Callable, limit_s: float, what: String) -> bool:
	for n in int(limit_s * 60.0):
		if cond.call():
			return true
		await _ticks(1)
	record.fails.append("timeout: " + what)
	return false

## Move along the current line to s by the hands' command (as WfExcursionCheck.line_to).
func _line_to(target: float, limit_s := 240.0, tol := 0.02) -> void:
	for n in int(limit_s * 60.0):
		var d: float = target - h.ls
		h.cmd_override = signf(d) if absf(d) > tol else 0.0
		await _ticks(1)
		if (absf(h.ls - target) <= tol and absf(h.lv) < 1e-9) or h.move != "LINE":
			break
	h.cmd_override = 0.0

func _press(id: String) -> void:
	if not I.trigger(id):
		record.fails.append("could not press " + id)
	await _ticks(3)

func _view(name: String) -> void:
	RenderingServer.render_loop_enabled = true
	printerr("ROUTE at %s move %s line %s s %.2f" % [name, h.move, h.line.id if h.line != null else "", h.ls])
	await _frames(HOLD_FRAMES)
	var times: Array[float] = []
	var calls: Array[float] = []
	var prims: Array[float] = []
	var last := Time.get_ticks_usec()
	for i in MEASURE_FRAMES:
		await process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		last = now
		calls.append(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		prims.append(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	times.sort()
	var lit := 0
	for l in h.lamps:
		if l.visible:
			lit += 1
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(out_dir.path_join(name + ".png"))
	var cam: Transform3D = h.camera.global_transform
	record.views.append({"view": name, "frame_ms_p50": snappedf(times[times.size() / 2], 0.01), "frame_ms_p95": snappedf(times[int(times.size() * 0.95)], 0.01),
		"draw_calls": int(calls.max()), "primitives": int(prims.max()),
		"video_mem_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"lamps_on": lit, "camera": [snappedf(cam.origin.x, 0.01), snappedf(cam.origin.y, 0.01), snappedf(cam.origin.z, 0.01)],
		"physics_frame": Engine.get_physics_frames(), "quality": I.quality.snapshot()})
	printerr("ROUTE view %s %s" % [name, JSON.stringify(record.views[-1])])
	RenderingServer.render_loop_enabled = false

## Exploration only (--try=key,ambient=0.1,head=0.2,ssao,exposure=0.9): presentation changes applied after the walk is ready, so a variant
## can be judged before it is written into the walk.
func _try(spec: String) -> void:
	var env: Environment = h.world_env.environment
	for part in spec.split(",", false):
		var kv := part.split("=")
		match kv[0]:
			"key":
				var by_zone := {}
				for r in h.manifest["nodes"]:
					by_zone[r["node"]] = str(r.get("zone", ""))
				for mi in h.find_children("*", "VisualInstance3D", true, false):
					var z: String = by_zone.get(str(mi.name).get_slice(".", 0), "")
					if not (z == "EXTERIOR" or z == "SHELL"):
						mi.layers = 2
				for l in h.find_children("*", "DirectionalLight3D", true, false):
					l.light_cull_mask = 1
			"ambient":
				env.ambient_light_energy = float(kv[1])
			"head":
				h.lamp.light_energy = float(kv[1])
			"ssao":
				env.ssao_enabled = true
			"exposure":
				env.tonemap_exposure = float(kv[1])
			"near":
				lamp_cap = int(kv[1])
				process_frame.connect(_cap_lamps)
			"lamp":
				for l in h.lamps:
					l.light_energy *= float(kv[1])

var lamp_cap := 16

func _cap_lamps() -> void:
	var on: Array = h.lamps.filter(func(l): return l.visible)
	if on.size() <= lamp_cap:
		return
	var eye: Vector3 = h.camera.global_position
	on.sort_custom(func(a, b): return a.global_position.distance_to(eye) < b.global_position.distance_to(eye))
	for l in on.slice(lamp_cap):
		l.visible = false

func _route() -> void:
	await _ticks(30)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--try="):
			_try(a.trim_prefix("--try="))
	var W = h.worker
	await _view("1_deck")
	await _press("exc.use")
	var hold: float = h.line.marks["hold"]
	var half: float = (h.ls + hold) * 0.5
	I.set_virtual("player.move_forward", 1.0)
	for i in 60 * 240:
		await _ticks(1)
		if h.ls <= half:
			break
	I.set_virtual("player.move_forward", 0.0)
	await _wait_until(func(): return absf(h.lv) < 1e-6, 30.0, "rest in the crew tube")
	await _view("2_crew_tube")
	I.set_virtual("player.move_forward", 1.0)
	for i in 60 * 240:
		await _ticks(1)
		if absf(h.ls - hold) < 1e-6 and absf(h.lv) < 1e-9:
			break
	I.set_virtual("player.move_forward", 0.0)
	await _press("exc.use")
	await _wait_until(func(): return h.drum[0]["mode"] == "DESPUN" and h.closures[h._port_gate(0)]["value"] >= 1.0, 30.0, "drum despun")
	_face(-h.line.tangent(h.ls))
	await _view("3_transfer_drum")
	I.set_virtual("player.move_forward", 1.0)
	for i in 60 * 60:
		await _ticks(1)
		if h.line.id == "BOARD":
			break
	I.set_virtual("player.move_forward", 0.0)
	await _ticks(30)
	var B = h.lines["BOARD"]
	_face(-B.tangent(h.ls))
	await _view("4_trunk_port")
	await _line_to(B.nearest_s(Vector3(73.4, 0, 0)))
	_face(-B.tangent(h.ls))
	await _view("5_trunk_handholds")
	await _line_to(B.nearest_s(Vector3(W.station_x, 0, 0)))
	_face(W.station_n * 0.8 - B.tangent(h.ls) * 0.6)
	await _view("6_work_station")
	var f := FileAccess.open(out_dir.path_join("route_views.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(record, "  "))
	f.close()
	print("ROUTE_VIEWS " + JSON.stringify({"views": record.views.size(), "fails": record.fails}))
	quit(0 if record.fails.is_empty() else 1)
