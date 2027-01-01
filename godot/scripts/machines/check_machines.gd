class_name WfMachinesCheck
extends RefCounted
## The machine panels as a visitor uses them (-- --check-machines --tour [--shots=DIR]): walk to each machine, stop it, watch the ring until time
## waits, start it again, take it apart part by part, and leave by the keys. A machine that works another
## way has a file of its own name in checks/, whose touch(check, points, machine) uses it. Prints one WF_GODOT_MACHINES line and quits.

const OWN_CHECKS := "res://scripts/machines/checks"
const SEES_PAST_THE_WALL_M := 0.45     # the way in counts as clear only up to here within its reach, so a neighbour's wall is not taken for the machine
const WAIT_AT_MOST_S := 90.0
const HEADLESS_WINDOW := Vector2i(1280, 720)      # its own is too small to lay a panel out
const STATES_AT_MOST := 12
const LEARNING_POINT_WITHIN_M := 3.0

var host: WfExcursion
var fails: Array = []
var notes := {}
var player: WfCheckPlayer
var _hours_to_the_limit := 0.0

static func asked() -> bool:
	return "--check-machines" in OS.get_cmdline_user_args()

func run(of: WfExcursion) -> void:
	host = of
	if DisplayServer.get_name() == "headless":
		host.get_tree().root.size = HEADLESS_WINDOW
	await _frames(30)
	player = WfCheckPlayer.new(host)
	var points := host.learning
	var bays := range(points.stations.size(), points.stations.size() + points.machines.size()).filter(func(i): return not points.rooms().has(i) and not points.machine_at(i) is WfMakingRoom)
	_expect(bays.size() == WfMachinePoints.files().size() and not bays.is_empty(), "%d of %d machine files stand in the ship" % [bays.size(), WfMachinePoints.files().size()])
	_expect(points.stations.size() == points.doc["stations"].size(), "the learning points are not all there")
	for ring in ["RING_A", "RING_B"]:
		await _go_into(ring)
		for i in bays.filter(func(one): return points.machine_at(one).ring == ring and _is_asked_for(points.machine_at(one))):
			await _visit(points, i)
	fails.append_array(player.fails)
	print("WF_GODOT_MACHINES " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	host.get_tree().quit(0 if fails.is_empty() else 1)

## --machines=<part of a file's name> visits only those, --machines=RING_B one ring.
func _is_asked_for(machine: WfMachine) -> bool:
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--machines="):
			var part := argument.trim_prefix("--machines=")
			return part == machine.ring or machine.get_script().resource_path.get_file().contains(part)
	return true

## On a phone a message takes the goal line's place, and the marker leads on.
func _shows_the_way() -> bool:
	return host.hud_status.modulate.a > 0.0 and (host.hud_goal.visible or WfInput.compact() and host.tour_pointer.visible)

## On a phone the button carries the prompt's words.
func _shows_the_prompt() -> bool:
	return host.hud_prompt.visible or WfInput.compact()

func _go_into(ring: String) -> void:
	if host.walk_zone == ring:
		return
	var line: WfLine = host.lines["ACCESS_" + ring.right(1)]
	host.enter_line(line.id, line.length())
	host.enter_walk(ring)
	await _frames(30)

static func _called(machine: WfMachine) -> String:
	return machine.name if machine.letter() == "A" else "%s %s" % [machine.name, machine.letter()]

func _visit(points: WfMachinePoints, i: int) -> void:
	var machine := points.machine_at(i)
	var first_offer := [-1]
	var saw_the_way := [false]
	var had_no_prompt := [false]
	var reached := await player.walk_until(func():
		_leave_the_lesson()
		var now := host._learning_in_reach()
		had_no_prompt[0] = had_no_prompt[0] or not host._reads_a_prompt()
		saw_the_way[0] = saw_the_way[0] or _shows_the_way()
		if first_offer[0] < 0 and now >= 0 and host.actor.global_position.distance_to(points.centre(i)) < 3.0:
			first_offer[0] = now
		return now == i, func(): return points.centre(i), machine.reach_m - SEES_PAST_THE_WALL_M, machine.ring, machine.reach_m - 0.5)
	host.walk_override = Vector3.ZERO
	if not reached:
		fails.append("%s was not reached" % _called(machine))
		return
	if points.stations.any(func(station): return points.centre_of(station["mesh"]).distance_to(points.centre(i)) < LEARNING_POINT_WITHIN_M):
		_expect(not points.is_machine(first_offer[0]), "the learning point of the bay is hidden behind %s" % machine.name)
	await _frames(20)
	player.ex.face(points.centre(i) - (host.actor.global_position + host.ref_basis().y * host.EYE_UP))
	await _frames(3)
	_expect(host.use_label() == "Use · " + points.short_offer(i), "in front of %s Use offers '%s'" % [machine.name, host.use_label()])
	_expect(saw_the_way[0] or not had_no_prompt[0], "the way to %s is not shown" % machine.name)
	_expect(_shows_the_prompt() and not host.hud_goal.visible and not host.ring_map.visible and host.hud_status.modulate.a == 0.0, "more than the prompt is shown in front of %s" % machine.name)
	await player.shot("sign " + machine.name, points.centre_of(points.machines[i - points.stations.size()]["mesh"]))
	_expect(machine.runs(), "%s does not run at the start" % machine.name)
	var began := Time.get_ticks_usec()
	host.use()
	var opened_ms := (Time.get_ticks_usec() - began) / 1000
	await _frames(3)
	_expect(points.sheet.visible and host._at_a_console(), "Use does not open the panel of %s" % machine.name)
	var own_check := OWN_CHECKS.path_join(machine.get_script().resource_path.get_file())
	if ResourceLoader.exists(own_check):
		await load(own_check).new().touch(self, points, machine)
	else:
		await _touch(points, machine)
	await _open(points, machine)
	await _keys(points, machine)
	if machine.fire_practice != null:
		await _practise_a_fire(points, machine)
	await machine.check_in_the_room(self, points, i)
	notes[_called(machine)] = {"distance_m": snappedf(host.actor.global_position.distance_to(points.centre(i)), 0.01), "opened_ms": opened_ms, "hours_to_the_limit": _hours_to_the_limit}

## One bay closes, is flooded and opens again; its machine stops and starts with it, on the ring that all panels share, and no other bay closes.
func _practise_a_fire(points: WfMachinePoints, machine: WfMachine) -> void:
	var drill := machine.fire_practice
	var live := points.live
	var bay := host.bay_fronts.at(WfFrames.ring_index(machine.ring), points.centre(points.stations.size() + points.machines.find_custom(func(one): return one["machine"] == machine)))
	host.use()
	_press_place(points, "Practise a fire")
	_expect(points.sheet.machine == drill and drill._in_the_way() == "", "no fire can be practised beside %s: %s" % [machine.name, drill._in_the_way()])
	var ran := drill._equipment().filter(func(id): return live.is_on(machine.letter(), id))
	host.walk_override = Vector3.INF
	host.use()
	await _until(drill.is_on)
	host.walk_override = Vector3.ZERO
	_expect(drill.is_on() and not (drill.stops_something() and machine.runs()), "%s runs on while its bay closes" % machine.name)
	await _until(func(): return drill.fire.state["phase"] == "FLOODING")
	_expect(bay["shut"] == WfBayFronts.LATCHED and host.bay_fronts.bays.all(func(one): return one["shut"] == 0.0 or one["id"] == bay["id"]), "not only the bay of %s is shut" % machine.name)
	for id in ran:
		live.switch(machine.letter(), id, true)
	await _until(func(): return drill.fire.state["phase"] == "WAITING")
	_expect(not (drill.stops_something() and machine.runs()) and drill.fire.oxygen_share() <= float(drill.fire.p["fire_dies_at_oxygen_share"]) * 1.0001, "a fire could burn on in the bay of %s" % machine.name)
	await _until(func(): return drill.fire.state["phase"] == "AIRING")
	await player.shot("fire practice " + machine.name, points.centre(points.open))
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	_expect(WfBayFire.load_package(bay["id"]).state["phase"] == "AIRING", "the session does not keep the practice beside %s" % machine.name)
	WfSession.habitat[WfBayFire.KEPT_AS][bay["id"]] = drill.fire.state
	points.sheet.leave()
	host.use()
	_expect(points.sheet.machine == drill, "a shut bay offers the panel of %s" % machine.name)
	await _until(func(): return not drill.is_on())
	_expect((machine.runs() or not drill.stops_something()) and ran.all(func(id): return live.is_on(machine.letter(), id)), "%s does not start again after the practice" % machine.name)
	await _until(func(): return bay["shut"] == 0.0)
	_press_place(points, "Back to the machine")
	await _until(func(): return machine.people_feel() <= 0.0)
	points.sheet.leave()
	notes["practice " + _called(machine)] = {"co2_kg": snappedf(drill.fire.state["co2_kg"], 0.1), "new_air_kg": snappedf(drill.fire.state["new_air_kg"], 0.1), "co2_after": snappedf(live.co2_share(machine.letter()), 0.00001)}

func _press_place(points: WfMachinePoints, named: String) -> void:
	var at := points.sheet._choices.find_custom(func(place): return place.text == named)
	_expect(at >= 0, "there is no %s to press" % named)
	if at >= 0:
		points.sheet._choices[at].pressed.emit()

## The walk's Use on doors also says yes to the engineer, whose lessons keep Use for themselves.
func _leave_the_lesson() -> void:
	if host.mentor != null and host.mentor.has_the_word():
		host.mentor.ops()

func _pull(points: WfMachinePoints, machine: WfMachine) -> void:
	for lever in machine.stops_with:
		points.sheet.pull(lever)

func _touch(points: WfMachinePoints, machine: WfMachine) -> void:
	_hours_to_the_limit = 0.0
	if machine.dial().is_empty():
		await _go_through_the_states(points, machine)
		return
	var live := points.live
	var start := machine.dial()
	var stopped_s := live.log.now_s
	var name_before := points.sheet.main_name()
	host.use()
	_expect(points.sheet.main_name() != name_before, "Use does not throw the lever of %s" % machine.name)
	host.use()
	_pull(points, machine)
	_expect(not machine.runs(), "the levers do not stop %s" % machine.name)
	var crossed_h := [-1.0]
	await _until(func():
		if crossed_h[0] < 0.0 and float(machine.dial()["now"]) > float(machine.dial()["good_to"]):
			crossed_h[0] = (live.log.now_s - stopped_s) / WfLiveRing.HOUR_S
		return live.waits() != WfLiveRing.Waits.FOR_NOTHING)
	_expect(crossed_h[0] > 0.0 and float(machine.dial()["now"]) > float(start["now"]), "nothing gathers while %s stands still" % machine.name)
	_hours_to_the_limit = snappedf(crossed_h[0], 0.01)
	for other in points.machines.filter(func(one): return one["machine"].ring == machine.ring and not one["machine"].dial().is_empty()):
		_expect(is_equal_approx(other["machine"].people_feel(), machine.people_feel()), "%s and %s do not show the same ring" % [other["machine"].name, machine.name])
	await player.shot("stopped " + machine.name, points.centre(points.open))
	var waits_at := live.log.now_s
	await _frames(60)
	_expect(live.log.now_s == waits_at, "time goes on although people are unwell while %s stands still" % machine.name)
	live.keep_in_session()
	var again := WfLiveRing.new()
	_expect(again.load_once() and again.log.save() == live.log.save(), "the session does not keep what the visitor did")
	await _lamps_follow(points, machine.letter())
	_pull(points, machine)
	_expect(machine.runs(), "the levers do not start %s again" % machine.name)
	await _until(func(): return machine.people_feel() <= 0.0)

## A machine without a dial shows something new at every pull of its lever, until it is back where it began.
func _go_through_the_states(points: WfMachinePoints, machine: WfMachine) -> void:
	var began_with := machine.said()
	var told := [began_with]
	for pull in STATES_AT_MOST:
		host.use()
		await _frames(3)
		_expect(points.sheet.words.text == machine.said(), "the panel of %s does not say what the lever did" % machine.name)
		await player.shot("%s_%d" % [machine.name.to_snake_case(), pull], points.centre(points.open))
		if machine.said() == began_with:
			break
		_expect(not machine.said() in told, "%s says the same after another pull" % machine.name)
		told.append(machine.said())
	_expect(told.size() > 1 and machine.said() == began_with, "the lever of %s does not come round" % machine.name)
	notes[_called(machine) + " states"] = told.size()

func _lamps_follow(points: WfMachinePoints, ring: String) -> void:
	await _frames(2)
	var is_lit := points.live.has_power(ring, "LIGHT")
	for lamp: OmniLight3D in points.tells.lamps_on(ring, "LIGHT"):
		if (lamp.light_cull_mask != 0) != is_lit:
			fails.append("the ring's lamps do not follow their line")
			return

func _open(points: WfMachinePoints, machine: WfMachine) -> void:
	points.sheet.turn_to(WfMachineSheet.Page.OPEN)
	for part in machine.parts():
		host.use()
		await _frames(3)
		_expect(points.sheet.page == WfMachineSheet.Page.PART and points.sheet.title.text == part.name, "%s shows %s, not its %s" % [machine.name, points.sheet.title.text, part.name])
	host.use()
	host.use()
	_expect(points.sheet.page == WfMachineSheet.Page.TOUCH, "%s is not put together again" % machine.name)

func _keys(points: WfMachinePoints, machine: WfMachine) -> void:
	var sheet := points.sheet
	if not WfInput.uses_touch_labels():
		await _frames(3)
		var before := sheet.index_in_focus()
		await _press("player.move_back")
		if sheet.index_in_focus() == before:
			await _press("player.move_right")
		_expect(sheet.index_in_focus() >= 0 and sheet.index_in_focus() != before, "the keys do not go from place to place")
	await _press("exc.ops")
	_expect(sheet.page == WfMachineSheet.Page.OPEN, "Ops does not open %s" % machine.name)
	await _press("ui.cancel")
	_expect(sheet.page == WfMachineSheet.Page.TOUCH and sheet.visible, "Esc does not go one step back")
	await _press("ui.cancel")
	_expect(not sheet.visible and points.open < 0, "Esc does not leave the panel")

func _press(action: String) -> void:
	for down in [true, false]:
		var key := InputEventAction.new()
		key.action = action
		key.pressed = down
		Input.parse_input_event(key)
		await _frames(2)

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
