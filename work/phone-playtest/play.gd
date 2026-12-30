extends Node
## Playtest player (never part of the project): fingers, eyes and a stopwatch for one scripted run.
##   -- --play=/abs/job.gd --out=/abs/dir --density=2 --touch
## The job is a GDScript with `func play(p)`; `p` is this node. Everything is in UI px (CSS px on a phone) and visitor seconds.

const SMALL_PX := 44.0
const CELL_PX := 6.0
const SAMPLE_S := 0.1

var out := ""
var film_every_s := 0.0
var trace: Array = []                 # one row per SAMPLE_S
var events: Array = []                # [visitor s, what]
var screens: Array = []               # one clutter record per look()
var watched := {}                     # name -> Callable, sampled into the trace
var t := 0.0
var _finger := {}
var _sample_in := 0.0
var _film_at := 0.0
var _frame := 0
var _drawing := true
var _began_ms := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var job := _arg("--play=")
	if job == "":
		return
	out = _arg("--out=")
	DirAccess.make_dir_recursive_absolute(out)
	_run(job)

func _arg(prefix: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(prefix):
			return a.trim_prefix(prefix)
	return ""

func _run(job: String) -> void:
	WfInput.touch_intro_done = true
	WfInput.first_launch_done = true
	_began_ms = Time.get_ticks_msec()
	draw(false)
	await frames(20)
	WfInput.touch.dpr = float(_arg("--density=")) if _arg("--density=") != "" else 1.0
	WfInput.apply()
	var n := 0
	while WfInput.touch.state.is_empty() and n < 3000:
		await frames(1)
		n += 1
	await frames(20)
	print("PLAY scene ready after %d frames, %.1f real s; screen %s" % [n, (Time.get_ticks_msec() - _began_ms) / 1000.0, screen()])
	var script = load(job).new()
	add_child(script)
	await script.play(self)
	_write()
	get_tree().quit()

func _write() -> void:
	var real_s := (Time.get_ticks_msec() - _began_ms) / 1000.0
	var f := FileAccess.open(out.path_join("run.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({"screen": [screen().x, screen().y], "visitor_s": snappedf(t, 0.01), "real_s": real_s, "events": events, "screens": screens, "trace": trace}, "", false))
	print("PLAY done: %.1f visitor s in %.1f real s" % [t, real_s])

# ---- time -----------------------------------------------------------------------------------------------------------------------------

## The visitor's own seconds: at --fixed-fps 60 every frame is 1/60 s, also while the experience runs its ship time faster.
const FRAME_S := 1.0 / 60.0

func _process(_dt: float) -> void:
	if out == "":
		return
	t += FRAME_S
	_sample_in -= FRAME_S
	if _sample_in <= 0.0 and not watched.is_empty():
		_sample_in = SAMPLE_S
		var row := {"t": snappedf(t, 0.01)}
		for name in watched:
			row[name] = watched[name].call()
		trace.append(row)

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func wait(s: float) -> void:
	var until := t + s
	while t < until - 0.001:
		await get_tree().process_frame
		await _maybe_film()

func note(what: String) -> void:
	events.append([snappedf(t, 0.01), what])
	print("PLAY %6.2f (real %.1f) %s" % [t, (Time.get_ticks_msec() - _began_ms) / 1000.0, what])

## Drawing is off between pictures: the game then runs much faster than real time on this machine's software renderer.
func draw(on: bool) -> void:
	_drawing = on
	RenderingServer.render_loop_enabled = on

func _maybe_film() -> void:
	if film_every_s <= 0.0 or t < _film_at:
		return
	_film_at = t + film_every_s
	_frame += 1
	await snap("f%03d" % _frame)

func film(every_s: float) -> void:
	film_every_s = every_s
	_film_at = t

## One frame, the 3D at PICTURE_3D_SCALE and the interface at full sharpness: the whole ship takes 9 s a frame here at full scale.
const PICTURE_3D_SCALE := 0.5

func snap(name: String) -> void:
	get_viewport().scaling_3d_scale = PICTURE_3D_SCALE
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	RenderingServer.render_loop_enabled = _drawing

# ---- fingers --------------------------------------------------------------------------------------------------------------------------

func screen() -> Vector2:
	return get_viewport().get_visible_rect().size

func _send_touch(finger: int, at: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = finger
	e.position = at * get_tree().root.content_scale_factor
	e.pressed = down
	Input.parse_input_event(e)

func press(finger: int, at: Vector2) -> void:
	_finger[finger] = at
	_send_touch(finger, at, true)
	await get_tree().process_frame

func move(finger: int, to: Vector2, s := 0.1) -> void:
	var from: Vector2 = _finger[finger]
	var steps := maxi(1, roundi(s * 60.0))
	for i in steps:
		slide(finger, from.lerp(to, (i + 1.0) / steps))
		await wait(1.0 / 60.0)

func slide(finger: int, to: Vector2) -> void:
	var k: float = get_tree().root.content_scale_factor
	var e := InputEventScreenDrag.new()
	e.index = finger
	e.position = to * k
	e.relative = (to - _finger[finger]) * k
	_finger[finger] = to
	Input.parse_input_event(e)

func lift(finger: int) -> void:
	if _finger.has(finger):
		_send_touch(finger, _finger[finger], false)
		_finger.erase(finger)
	await get_tree().process_frame

func tap(at: Vector2, held_s := 0.08) -> void:
	await press(9, at)
	await wait(held_s)
	await lift(9)
	await wait(0.05)

func button(label: String) -> Dictionary:
	for b in WfInput.touch.buttons:
		if (str(b.label).begins_with(label) or str(b.id) == label) and (b.node as Control).is_visible_in_tree():
			return b
	return {}

## Presses a touch button (or any button of the scene or an open menu) by its words or action id, as a thumb would. False: not on screen.
func tap_button(label: String) -> bool:
	var at := place_of(label)
	if at == Vector2.INF:
		note("NOT ON SCREEN: " + label)
		return false
	note("tap " + label)
	await tap(at)
	return true

func place_of(label: String) -> Vector2:
	var b := button(label)
	if not b.is_empty():
		return WfInput.touch._rect(b).get_center()
	for c in _controls(get_tree().root):
		if c is BaseButton and _seen(c) and str(c.get("text")).begins_with(label):
			return c.get_global_rect().get_center()
	return Vector2.INF

## Holds a "hold" button (Brake, Up, Down) for some seconds.
func hold_button(label: String, s: float) -> bool:
	var at := place_of(label)
	if at == Vector2.INF:
		note("NOT ON SCREEN: " + label)
		return false
	await press(8, at)
	await wait(s)
	await lift(8)
	return true

const LEFT := 0
const RIGHT := 1

func _rest(finger: int) -> Vector2:
	return WfInput.touch._fixed_base() if finger == LEFT else WfInput.touch.rstick_rest

## The left (or right) thumb pushes its stick to `to` (x right, y up, 1 = the rim) and stays there until lift().
func thumb(finger: int, to: Vector2) -> void:
	var travel: Vector2 = Vector2(to.x, -to.y) * WfInput.touch.STICK_R
	if not _finger.has(finger):
		await press(finger, _rest(finger))
		await move(finger, _rest(finger) + travel, 0.08)
	else:
		slide(finger, _rest(finger) + travel)

func thumb_for(finger: int, to: Vector2, s: float) -> void:
	await thumb(finger, to)
	await wait(s)
	await lift(finger)

## A drag across the free part of the view, as for looking around.
func swipe(by: Vector2, s := 0.4, from := Vector2.INF) -> void:
	await press(2, screen() * Vector2(0.62, 0.45) if from == Vector2.INF else from)
	await move(2, _finger[2] + by, s)
	await lift(2)

# ---- a pilot who sees only the screen -----------------------------------------------------------------------------------------------------

const REACTS_IN_S := 0.3
const DECIDES_EVERY_S := 0.15
const CENTRED := 0.12                 # share of the half screen that counts as "in front of me"

## Turns a target to the middle of the picture with the right thumb and flies at it with the left, seeing the screen REACTS_IN_S late.
## Returns what a visitor would feel: seconds to face it and to arrive, the nearest approach, how often the turning direction changed.
func fly_to(target: Callable, me: Callable, within_m: float, limit_s: float, let_go_at_m := 0.0) -> Dictionary:
	var began := t
	var seen := []
	var faced := -1.0
	var arrived := -1.0
	var nearest := INF
	var swings := 0
	var last_side := 0.0
	var let_go := false
	while t - began < limit_s:
		var cam := get_viewport().get_camera_3d()
		var goal: Vector3 = target.call()
		var d: float = goal.distance_to(me.call())
		nearest = minf(nearest, d)
		var in_view := cam.global_transform.affine_inverse() * goal
		var at := (cam.unproject_position(goal) / screen() - Vector2(0.5, 0.5)) * 2.0 * Vector2(1, -1)
		if in_view.z >= 0.0:
			at = Vector2(1.5 if in_view.x >= 0.0 else -1.5, 0.0)
		seen.append([t, at, d])
		while seen.size() > 1 and seen[1][0] <= t - REACTS_IN_S:
			seen.pop_front()
		var sees: Vector2 = seen[0][1]
		if d < within_m:
			arrived = t - began
			break
		var aim := Vector2(clampf(sees.x * 1.6, -1, 1) if absf(sees.x) > CENTRED else 0.0, clampf(sees.y * 1.2, -1, 1) if absf(sees.y) > CENTRED * 1.6 else 0.0)
		if aim.x != 0.0 and signf(aim.x) != last_side:
			swings += 1 if last_side != 0.0 else 0
			last_side = signf(aim.x)
		if aim == Vector2.ZERO:
			if faced < 0.0:
				faced = t - began
			await lift(RIGHT)
		else:
			await thumb(RIGHT, aim)
		if sees.length() < 0.6 and seen[0][2] > let_go_at_m:
			await thumb(LEFT, Vector2(0, 1))
		else:
			if seen[0][2] <= let_go_at_m and not let_go:
				let_go = true
				note("let go at %.1f m" % d)
			await lift(LEFT)
		await wait(DECIDES_EVERY_S)
	await lift(LEFT)
	await lift(RIGHT)
	var result := {"faced_s": snappedf(faced, 0.01), "arrived_s": snappedf(arrived, 0.01), "nearest_m": snappedf(nearest, 0.01), "swings": swings}
	note("fly_to %s" % result)
	return result

# ---- what is on the screen ------------------------------------------------------------------------------------------------------------------

func _controls(n: Node) -> Array:
	var all := []
	for c in n.get_children():
		if c is SubViewport or c is CanvasLayer and not c.visible:
			continue
		if c is Control:
			all.append(c)
		all += _controls(c)
	return all

func _seen(c: Control) -> bool:
	if not c.is_visible_in_tree():
		return false
	var alpha := c.self_modulate.a
	var n: Node = c
	while n is CanvasItem:
		alpha *= (n as CanvasItem).modulate.a
		n = n.get_parent()
	return alpha > 0.05 and c.get_global_rect().intersects(Rect2(Vector2.ZERO, screen()))

func _words_of(c: Control) -> String:
	if c is RichTextLabel:
		return c.get_parsed_text()
	return c.text if c is Label or c is Button else ""

## Counts and measures the interface now (words drawn by hand with draw_string are not counted) and keeps the record under `name`.
func look(name: String, picture := true) -> Dictionary:
	var texts := []
	var targets := []
	for c in _controls(get_tree().root):
		if not _seen(c):
			continue
		var words := _words_of(c).strip_edges()
		if c is BaseButton:
			targets.append([words if words != "" else str(c.name), c.get_global_rect()])
		elif words != "":
			texts.append([words, c.get_global_rect()])
	var sticks := []
	var touch = WfInput.touch
	var round_px: Vector2 = Vector2.ONE * touch.STICK_R
	if touch.shown and str(touch.state.get("move", "")) != "":
		sticks.append(["left stick", Rect2(_rest(LEFT) - round_px, 2.0 * round_px)])
	if touch.shown and touch._turn_on():
		sticks.append(["right stick", Rect2(_rest(RIGHT) - round_px, 2.0 * round_px)])
	var overlaps := []
	var all := texts + targets + sticks
	for i in all.size():
		for j in range(i + 1, all.size()):
			var both: Rect2 = all[i][1].intersection(all[j][1])
			if both.size.x > 3.0 and both.size.y > 3.0 and not all[i][1].grow(1).encloses(all[j][1]) and not all[j][1].grow(1).encloses(all[i][1]):
				overlaps.append("%s x %s" % [all[i][0].left(28), all[j][0].left(28)])
	var row := {"name": name, "t": snappedf(t, 0.01), "buttons": targets.size(), "button_names": targets.map(func(b): return b[0]), "words": _count(texts), "button_words": _count(targets),
		"covered": snappedf(_share(texts + targets), 0.001), "covered_with_sticks": snappedf(_share(all), 0.001),
		"small": targets.filter(func(b): return minf(b[1].size.x, b[1].size.y) < SMALL_PX).map(func(b): return "%s %dx%d" % [b[0], b[1].size.x, b[1].size.y]),
		"off_screen": all.filter(func(b): return not Rect2(Vector2.ZERO, screen()).grow(1).encloses(b[1])).map(func(b): return b[0].left(40)),
		"overlaps": overlaps, "texts": texts.map(func(r): return r[0])}
	screens.append(row)
	print("LOOK %s: %d buttons, %d words + %d on buttons, %.0f %% covered (%.0f %% with sticks), small %s, off screen %s, overlaps %s" % [name, row.buttons, row.words, row.button_words,
		row.covered * 100.0, row.covered_with_sticks * 100.0, row.small, row.off_screen, row.overlaps])
	if picture:
		await snap(name)
	return row

static func _count(rows: Array) -> int:
	return rows.reduce(func(sum, row): return sum + row[0].split(" ", false).size(), 0)

func _share(rows: Array) -> float:
	var cells := {}
	var vs := screen()
	for row in rows:
		var r: Rect2 = row[1].intersection(Rect2(Vector2.ZERO, vs))
		for x in range(floori(r.position.x / CELL_PX), ceili(r.end.x / CELL_PX)):
			for y in range(floori(r.position.y / CELL_PX), ceili(r.end.y / CELL_PX)):
				cells[Vector2i(x, y)] = true
	return cells.size() * CELL_PX * CELL_PX / (vs.x * vs.y)
