class_name WfSenseCheck
extends RefCounted
## The rooms with something to do, played to the end (-- --check-sense-rooms --tour [--shots=DIR]): each by Use alone in front of what the visitor
## steps up to (with --touch by a finger on the panel's marked place), then left by the keys; --room=<name> plays one alone, --calm is reduced motion. A ship without them
## gets plain boxes in their places. Prints one WF_GODOT_SENSE line and quits.

const HEADLESS_WINDOW := Vector2i(1280, 720)
const WAIT_AT_MOST_S := 90.0
const EYE_LINE_M := 1.4
const LOOKS_AT_IT_RAD := 0.2
const BODY_ABOVE_DECK_M := 0.95
const EYE_SETTLES_TICKS := 30
const HALF_STAND_IN := 0.05
const LANE_U := -0.775                  # the middle of the corridor, where one walks past a shut bay
const OUT_OF_THE_SHUT_BAY_M := 0.9
const STAND_INS := {                    # degrees round ring B, family -> bow, along, height from the bay's middle on the deck
	"RB_DOCK_ROOM": [15.0, {"Dock": Vector3(1.0, 0, 1.0), "Robocrat_Head": Vector3(0.84, 0, 1.78), "Robocrat_Eyes": Vector3(0.7, 0, 1.79)}],
	"RB_SIGNAL_ROOM": [30.0, {"Signal_Key": Vector3(1.07, 0, 0.8), "Way_Earth": Vector3(1.38, -2.82, 1.58), "Way_Ship": Vector3(1.38, 2.82, 1.58)}],
	"RB_BRAIN_MACHINE": [45.0, {"Thinker_2": Vector3(0.52, 0, 1.3)}],
	"RB_SPIN_LAB": [75.0, {"Drop_Stand": Vector3(0.9, 1.2, 1.0), "Drop_Arm": Vector3(0.6, 1.2, 2.055)}],
}

var host: WfExcursion
var points: WfMachinePoints:
	get: return host.learning
var player: WfCheckPlayer
var fails: Array = []
var notes := {}

static func asked() -> bool:
	return "--check-sense-rooms" in OS.get_cmdline_user_args()

func run(of: WfExcursion, layer: CanvasLayer) -> void:
	host = of
	if DisplayServer.get_name() == "headless":
		host.get_tree().root.size = HEADLESS_WINDOW
	WfMachineLook._calm = WfMachineLook.is_calm() or "--calm" in OS.get_cmdline_user_args()
	await _frames(30)
	player = WfCheckPlayer.new(host)
	RenderingServer.render_loop_enabled = player.shots == ""
	notes["in_the_ship"] = points.rooms().size()
	if points.rooms().is_empty():
		points.open_the_rooms(_stand_in, layer)
	_expect(points.rooms().size() == WfSenseRoom.files().size(), "%d of %d rooms stand in the ring" % [points.rooms().size(), WfSenseRoom.files().size()])
	var line: WfLine = host.lines["ACCESS_B"]
	host.enter_line(line.id, line.length())
	host.enter_walk("RING_B")
	var play := {"Robocrat dock": _dock, "Signal room": _signal, "Ship brain": _brain, "Spin lab": _lab}
	var chosen := points.rooms().filter(func(i): return _is_asked_for(points.machine_at(i).name))
	for i in chosen:
		var room := points.machine_at(i) as WfSenseRoom
		if await _step_up_to(i, room):
			await play[room.name].call(room)
			await _leave(room)
			notes[room.name] = "played"
	fails.append_array(player.fails)
	_expect(not chosen.is_empty() and play.keys().filter(_is_asked_for).all(func(name): return notes.has(name)), "not every room was played: %s" % [notes.keys()])
	print("WF_GODOT_SENSE " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	host.get_tree().quit(0 if fails.is_empty() else 1)

func _is_asked_for(name: String) -> bool:
	var rooms := Array(OS.get_cmdline_user_args()).filter(func(argument): return argument.begins_with("--room="))
	return rooms.is_empty() or "--room=" + name == rooms[0]

func _stand_in(part: String) -> MeshInstance3D:
	for pack in STAND_INS:
		var family := part.trim_prefix("Prod_%s_" % pack)
		if STAND_INS[pack][1].has(family):
			return _box(deg_to_rad(STAND_INS[pack][0]), STAND_INS[pack][1][family])
	return null

func _box(angle_rad: float, place: Vector3) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.mesh = BoxMesh.new()
	made.mesh.size = Vector3.ONE * 2.0 * HALF_STAND_IN
	var shape := ArrayMesh.new()
	var arrays: Array = made.mesh.get_mesh_arrays()
	arrays[Mesh.ARRAY_VERTEX] = Transform3D(Basis.IDENTITY, place + Vector3.LEFT * OUT_OF_THE_SHUT_BAY_M) * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	shape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	made.mesh = shape
	var frame: Dictionary = host.frames[host.ring_ids[1]]
	var deck_m := float(host.dyn["rings"][1]["floor_radius_m"])
	var angle := angle_rad + float(host.stages["circuit"]["RING_B"]["phase_rad"])
	var down := Vector3(0, sin(angle), -cos(angle))
	(frame["node"] as Node3D).add_child(made)
	made.transform = Transform3D(Basis(Vector3.RIGHT, -down.cross(Vector3.RIGHT), -down), down * deck_m)
	return made

func _step_up_to(i: int, room: WfSenseRoom) -> bool:
	var target := room.stage.middle_of(points.machines[i - points.stations.size()]["mesh"])
	var along := room.stage.along_of(target)
	var stands := room.stage.at(target.x - room.steps_back_m if notes["in_the_ship"] > 0 else LANE_U, BODY_ABOVE_DECK_M, along)
	var feet := room.stage.for_the_eye(stands)
	var up := (room.stage.for_the_eye(room.stage.at(stands.x, 1.0 + BODY_ABOVE_DECK_M, along)) - feet).normalized()
	var body := host.actor.get_rid()
	for tick in 3:
		PhysicsServer3D.body_set_state(body, PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D(Basis(up.cross(Vector3.RIGHT), up, Vector3.RIGHT).orthonormalized(), feet))
		PhysicsServer3D.body_set_state(body, PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3.ZERO)
		await player.ticks(1)
	await player.ticks(30)
	var seen_at := room.stage.for_the_eye(room.stage.at(target.x, EYE_LINE_M, along))
	for again in 2:
		player.ex.face(seen_at - (host.actor.global_position + host.ref_basis().y * host.EYE_UP))
		await player.ticks(10)
	var ahead := -host.look_basis().z
	_expect(ahead.angle_to(seen_at - host.actor.global_position - host.ref_basis().y * host.EYE_UP) < LOOKS_AT_IT_RAD, "the visitor does not look at the %s but %s" % [room.name, ahead])
	var offered := host._learning_in_reach() == i
	_expect(offered, "nothing to do is offered in front of the %s: Use says '%s'" % [room.name, host.use_label()])
	if offered:
		_expect(host.use_label() == "Use · " + points.short_offer(i), "in front of the %s Use offers '%s'" % [room.name, host.use_label()])
		await _shot(room, "arrive")
		await _use()
		_expect(points.sheet.visible and points.open == i, "Use does not open the %s" % room.name)
	return offered

func _dock(room: WfSenseRoom) -> void:
	await _shot(room, "docked")
	await _use()
	_expect(room.beat == "talk", "hello leads to %s" % room.beat)
	for question in room.ASKED.size():
		await _use()
		_expect(room.talk == question, "Use asks question %d, not %d" % [room.talk, question])
		await _shot(room, "ask_%d" % question)
	await _use()
	_expect(room.beat == "arm", "after the questions comes %s" % room.beat)
	await _shot(room, "arm")
	await _use()
	await _until(func(): return room.arm_on >= 1.0)
	_expect(room.beat == "same", "the arm leads to %s" % room.beat)
	await _shot(room, "same")

func _signal(room: WfSenseRoom) -> void:
	_expect(room.places.size() > 2 and room.places[0]["light_s"] < 2.0 and room.places[-1]["light_s"] > 3600.0, "the light's times are %s" % [room.places])
	await _shot(room, "where")
	for place in room.places.size():
		await _use()
		_expect(room.here == place and room.beat == "alarm" and not points.sheet.visible, "Use leads to %s at place %d" % [room.beat, room.here])
		_expect(host.use_label() == "Use · Ask the Earth", "at the alarm Use offers '%s'" % host.use_label())
		await _shot(room, "alarm_%d" % place)
		await _use()
		if not room.answers_in_time():
			await player.ticks(120)
			await _shot(room, "waiting_%d" % place)
			_expect(room.beat == "waiting", "the answer is there before the light can be")
		if place == room.places.size() - 1:
			await _use()
		else:
			await _until(func(): return room.beat != "waiting")
		var expected := "earth" if room.answers_in_time() else "alone" if place == room.places.size() - 1 else "late"
		_expect(room.beat == expected and points.sheet.visible, "at %s it ends as %s" % [room.places[place]["name"], room.beat])
		await _shot(room, "end_%d" % place)
	notes["light_s"] = room.places.map(func(place): return snappedf(place["light_s"], 0.1))

func _brain(room: WfSenseRoom) -> void:
	for crack in room.HIDES_IN.size():
		var presses := 0
		while room.beat in ["part", "spot"] and presses < 16:
			if crack == 0:
				await _shot(room, "%s_%d" % [room.beat, presses])
			await _use()
			presses += 1
		_expect(room.beat == "crack", "feeling along the ship leads to %s" % room.beat)
		if crack == 0:
			await _shot(room, "crack")
			room.watch()
			await _until(func(): return room.crack >= 0.75)
			await _shot(room, "watched")
		await _use()
		await player.ticks(60)
		if crack == 0:
			await _shot(room, "sent")
		await _until(func(): return room.beat == "mended")
		if crack == 0:
			await _shot(room, "mended")
		await _use()

func _lab(room: WfSenseRoom) -> void:
	await _shot(room, "guess")
	for height in room.HEIGHTS_M:
		await _use()
		_expect(room.beat == "held" and not points.sheet.visible and room.height == height, "Use leads to %s with the ball %s" % [room.beat, room.height])
		await _shot(room, "held " + height)
		await _use()
		await player.ticks(20)
		await _shot(room, "falling " + height)
		await _until(func(): return room.beat == "landed")
		await _shot(room, "landed " + height)
		await _use()
		_expect(room.beat == "why" and points.sheet.visible, "after the fall Use leads to %s" % room.beat)
		await _shot(room, "why " + height)
	var spin: float = room.stage.spin_rad_s().length()
	var misses: Array = room.misses_m.values()
	notes["misses_m"] = misses.map(func(miss): return snappedf(miss, 0.001))
	_expect(absf(misses[0]) > absf(misses[1]) and absf(misses[1]) > absf(misses[2]), "a higher ball does not miss by more: %s" % [misses])
	_expect(is_equal_approx(spin, absf(float(host.frames[host.ring_ids[1]]["rate"]))), "the ball falls in another ring")
	# From rest h over the deck the ball trails the floor by about (2/3) w h sqrt(2h/r w^2), against the turning.
	var h: float = room.HEIGHTS_M["Knee high"] - room.BALL_M
	var by_hand: float = 2.0 / 3.0 * h * sqrt(2.0 * h / room.stage.floor_radius_m)
	notes["knee_high_by_hand_m"] = snappedf(by_hand, 0.001)
	_expect(absf(absf(misses[2]) - by_hand) < 0.15 * by_hand, "the knee-high ball misses by %.3f m, by hand %.3f m" % [misses[2], by_hand])
	var floor_goes := room.stage.spin_rad_s().cross(room.stage.at(0, 0, 0) - room.stage.on_the_axis())
	_expect(signf(floor_goes.z) == -signf(misses[0]), "the ball lands ahead of its line, not behind")

func _leave(room: WfSenseRoom) -> void:
	if not points.sheet.visible:
		points.close()
		await _frames(2)
		await _use()
	await _press("ui.cancel")
	_expect(not points.sheet.visible and points.open < 0 and room.beat == "", "Esc does not leave the %s" % room.name)

func _use() -> void:
	if points.sheet.visible and WfInput.compact():
		await _tap(points.sheet.main_place().get_global_rect().get_center())
	else:
		host.use()
	await _frames(3)

func _tap(at: Vector2) -> void:
	for down in [true, false]:
		var finger := InputEventScreenTouch.new()
		finger.position = at
		finger.pressed = down
		Input.parse_input_event(finger)
		await _frames(2)

func _press(action: String) -> void:
	for down in [true, false]:
		var key := InputEventAction.new()
		key.action = action
		key.pressed = down
		Input.parse_input_event(key)
		await _frames(2)

func _shot(room: WfSenseRoom, name: String) -> void:
	if player.shots != "":
		host.view_out = false
		await player.ticks(EYE_SETTLES_TICKS)
		RenderingServer.render_loop_enabled = true
		await player._shot(("%s %s" % [room.name, name]).to_snake_case().replace(" ", "_"))
		RenderingServer.render_loop_enabled = false

func _until(done: Callable) -> void:
	var left := int(WAIT_AT_MOST_S * Engine.physics_ticks_per_second)
	while not done.call() and left > 0:
		left -= 1
		await host.get_tree().physics_frame
	_expect(left > 0, "waited %d s in vain" % int(WAIT_AT_MOST_S))

func _frames(count: int) -> void:
	for i in count:
		await host.get_tree().process_frame

func _expect(holds: bool, otherwise: String) -> void:
	if not holds:
		fails.append(otherwise)
