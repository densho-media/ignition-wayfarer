extends SceneTree
## The ride through the ship as still frames for the start page's film (tools/ride_film.py): outside, in through the hatch, along the trunk,
## down the tube, through the garden, the engines. The way inside is the walk's own boarding and access line.
## xvfb-run godot-4 --path godot --script res://scripts/review/ride.gd -- --excursion --part=outside|inside|garden|engines --out=<dir> [--from=0 --to=99999 --step=1]

const FPS := 24
const SETTLE_FRAMES := 1
const LOOK_AHEAD_M := 2.4
const EYE_ABOVE_DECK_M := 1.62
const LENS := {"outside": 42.0, "inside": 74.0, "engines": 42.0}

## Seconds, camera, point looked at: ship coordinates of the runtime model.
const FLIGHTS := {
	"outside": [
		[0.0, Vector3(300, 70, 210), Vector3(40, 0, 0)],
		[5.5, Vector3(196, 40, 150), Vector3(56, 2, 0)],
		[11.0, Vector3(104, 20, 96), Vector3(60, 0, 0)]],
	"engines": [
		[0.0, Vector3(-60, 26, 74), Vector3(-150, 0, 0)],
		[5.0, Vector3(-190, 20, 84), Vector3(-176, 0, 0)],
		[9.0, Vector3(-292, 46, 120), Vector3(-150, 0, 0)],
		[13.0, Vector3(-420, 110, 230), Vector3(-60, 0, 0)]]}
const IGNITION_S := 2.5

## The mark on the way inside reached at each second; the marks' metres are filled in from the lines.
const INSIDE_TIMES_S := {"start": 0.0, "junction": 12.0, "tube": 16.0, "deck": 20.0, "garden_door": 27.0}

## Seconds of each glide in the garden and the film set cameras it runs between, as shares of the way from the first to the second.
const GARDEN_GLIDES := [[5.0, "along", "wide", 0.0, 0.7], [4.0, "table", "along", -0.05, 0.08]]

var asked := {}

func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			asked[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	_ride.call_deferred()

func _ride() -> void:
	DirAccess.make_dir_recursive_absolute(asked.out)
	match asked.part:
		"inside": await _inside()
		"garden": await _garden()
		_: await _flight(asked.part)
	quit()

func _frames(seconds: float) -> Array:
	return range(int(asked.get("from", "0")), mini(int(asked.get("to", "99999")), int(seconds * FPS) + 1), int(asked.get("step", "1")))

func _keep(frame: int) -> void:
	for i in SETTLE_FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(str(asked.out).path_join("%s_%04d.png" % [asked.part, frame]))

func _flight(part: String) -> void:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://generated/manifest_docked.json"))
	var engines: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://generated/wf_eva_ops.json")).get("engines", {})
	var look = load("res://scripts/hero_look.gd")
	var world := WorldEnvironment.new()
	world.environment = look.environment(manifest.look.hero)
	var glow = load("res://scripts/flight/engine_glow.gd").new(engines)
	var camera := Camera3D.new()
	for n in [world, look.key_light(manifest.look.hero), look.fill_light(manifest.look.hero), load("res://generated/wayfarer_docked.glb").instantiate(), glow, camera]:
		root.add_child(n)
	glow.set_process(false)
	camera.fov = LENS[part]
	camera.near = 0.3
	camera.far = 6000.0
	camera.make_current()
	var keys: Array = FLIGHTS[part]
	for frame in _frames(keys[-1][0]):
		var t := float(frame) / FPS
		if part == "engines":
			glow._shown_power = smoothstep(IGNITION_S, IGNITION_S + 1.6, t)
			glow._show()
		camera.look_at_from_position(_through(keys, t, 1), _through(keys, t, 2))
		await _keep(frame)

## A smooth curve through the keys (cubic, clamped at both ends).
func _through(keys: Array, t: float, column: int) -> Vector3:
	var i := 0
	while i < keys.size() - 2 and t > float(keys[i + 1][0]):
		i += 1
	var before: Array = keys[maxi(i - 1, 0)]
	var after: Array = keys[mini(i + 2, keys.size() - 1)]
	var span := float(keys[i + 1][0]) - float(keys[i][0])
	return (keys[i][column] as Vector3).cubic_interpolate_in_time(keys[i + 1][column], before[column], after[column],
		clampf((t - float(keys[i][0])) / span, 0.0, 1.0), span, minf(float(before[0]) - float(keys[i][0]), -0.001), maxf(float(after[0]) - float(keys[i][0]), span + 0.001))

func _inside() -> void:
	var walk := await _walk_without_visitor()
	var way := _way_inside(walk)
	var up: Vector3 = way.up[0]
	for frame in range(0, int(INSIDE_TIMES_S.garden_door * FPS) + 1):
		var s := _reached(way, float(frame) / FPS)
		var here := _along(way, s)
		var ahead := ((_along(way, s + LOOK_AHEAD_M).p as Vector3) - (here.p as Vector3)).normalized()
		up = up.lerp(here.up, 0.12)
		up = (up - ahead * up.dot(ahead)).normalized()
		if frame in _frames(INSIDE_TIMES_S.garden_door):
			walk.camera.look_at_from_position(here.p, (here.p as Vector3) + ahead, up)
			await _keep_lit(walk, frame)

func _garden() -> void:
	var walk := await _walk_without_visitor()
	var cameras := {}
	for film_set in walk.manifest.look.film_sets.sets:
		if film_set.id == "garden":
			for c in film_set.cameras:
				cameras[c.id] = c
	var began := 0
	for glide in GARDEN_GLIDES:
		var frames := int(glide[0] * FPS)
		var a: Dictionary = cameras[glide[1]]
		var b: Dictionary = cameras[glide[2]]
		for i in frames:
			if began + i in _frames(1e3):
				var share := lerpf(glide[3], glide[4], smoothstep(0.0, 1.0, float(i) / frames))
				walk.camera.look_at_from_position(_vector(a.at).lerp(_vector(b.at), share), _vector(a.look).lerp(_vector(b.look), share),
					_vector(a.up).lerp(_vector(b.up), share))
				await _keep_lit(walk, began + i)
		began += frames

func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func _keep_lit(walk, frame: int) -> void:
	walk._lamp_t = 1.0
	walk._update_lamps()
	await _keep(frame)

func _walk_without_visitor() -> Node:
	var walk = load("res://scenes/excursion.tscn").instantiate()
	root.add_child(walk)
	for i in 5:
		await process_frame
	walk.set_process(false)
	walk.set_physics_process(false)
	for layer in root.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	walk.body_vis.visible = false
	for scale_figures in walk.ship.find_children("Characters", "", true, false):
		scale_figures.visible = false
	for closure in walk.closures.values() + walk.circ_doors.values():
		closure["value"] = 1.0
	walk._apply_mechanisms()
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.fov = LENS.inside
	camera.near = 0.03
	camera.far = 2000.0
	walk.lamp.reparent(camera, false)
	camera.make_current()
	walk.camera = camera
	return walk

func _way_inside(walk) -> Dictionary:
	var way := {"p": [], "up": [], "s": [], "marks": {"start": 0.0}}
	var board = walk.lines["BOARD"]
	var access = walk.lines["ACCESS_A"]
	_append(way, board, 0.0, float(board.marks["RING_A"]))
	way.marks["junction"] = way.s[-1]
	_append(way, access, 0.0, float(access.marks["run"]))
	way.marks["tube"] = way.s[-1]
	var circuit: Dictionary = walk.stages["circuit"]["RING_A"]
	var centre := Vector3(float(walk.dyn["rings"][0]["centre_x_m"]), 0, 0)
	var eyes: Array = circuit["circuit_m"].map(func(q): return _eye_over(Vector3(q[0], q[2], -q[1]), centre))
	var landing: Array = circuit["landing_m"].map(func(q): return _eye_over(Vector3(q[0], q[2], -q[1]), centre))
	for eye in landing:
		_add(way, eye, _inward(eye, centre))
	way.marks["deck"] = way.s[-1]
	for i in range(eyes.size() - 1, -1, -1):
		if eyes[i].distance_to(way.p[-1]) < 2.0 or way.marks.has("walking"):
			way.marks["walking"] = true
			_add(way, eyes[i], _inward(eyes[i], centre))
			if not way.marks.has("garden_door") and _is_at(eyes[i], circuit, "CIRC.A3P"):
				way.marks["garden_door"] = way.s[-1]

	return way

func _is_at(eye: Vector3, circuit: Dictionary, door_id: String) -> bool:
	for door in circuit["doors"]:
		if door["id"] == door_id:
			var c: Array = door["centre_m"]
			return eye.distance_to(Vector3(c[0], c[2], -c[1])) < 1.6
	return false

func _eye_over(floor_point: Vector3, centre: Vector3) -> Vector3:
	return floor_point + _inward(floor_point, centre) * EYE_ABOVE_DECK_M

func _inward(point: Vector3, centre: Vector3) -> Vector3:
	return Vector3(0, centre.y - point.y, centre.z - point.z).normalized()

func _append(way: Dictionary, line, from_s: float, to_s: float) -> void:
	var s := from_s
	while s < to_s:
		var at: Array = line.at(s)
		_add(way, at[0], at[1])
		s += 0.25
	_add(way, line.at(to_s)[0], line.at(to_s)[1])

func _add(way: Dictionary, p: Vector3, up: Vector3) -> void:
	way.s.append(0.0 if way.p.is_empty() else float(way.s[-1]) + p.distance_to(way.p[-1]))
	way.p.append(p)
	way.up.append(up)

func _along(way: Dictionary, s: float) -> Dictionary:
	var i: int = clampi(way.s.bsearch(s) - 1, 0, way.s.size() - 2)
	var span := maxf(float(way.s[i + 1]) - float(way.s[i]), 1e-6)
	var f := (s - float(way.s[i])) / span
	return {"p": (way.p[i] as Vector3).lerp(way.p[i + 1], f), "up": (way.up[i] as Vector3).lerp(way.up[i + 1], clampf(f, 0.0, 1.0))}

func _reached(way: Dictionary, t: float) -> float:
	var names: Array = INSIDE_TIMES_S.keys()
	for i in names.size() - 1:
		if t <= INSIDE_TIMES_S[names[i + 1]]:
			return lerpf(way.marks[names[i]], way.marks[names[i + 1]], inverse_lerp(INSIDE_TIMES_S[names[i]], INSIDE_TIMES_S[names[i + 1]], t))
	return way.s[-1]
