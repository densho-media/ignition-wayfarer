class_name WfMakingCheck
extends RefCounted
## The making rooms as a visitor uses them (-- --check-making --with-ring-b-making --tour [--shots=DIR]): stand before each room in ring B, open it
## with Use, do its work to the end by its own buttons, see its rule and leave. Prints one WF_GODOT_MAKING line and quits.

const HEADLESS_WINDOW := Vector2i(1280, 720)
const WAIT_AT_MOST_S := 60.0

var host: WfExcursion
var points: WfMakingPoints
var sheet: WfMakingSheet
var fails: Array = []
var notes := {}

static func asked() -> bool:
	return "--check-making" in OS.get_cmdline_user_args()

func run(of: WfExcursion) -> void:
	host = of
	if DisplayServer.get_name() == "headless":
		host.get_tree().root.size = HEADLESS_WINDOW
	await _frames(30)
	points = host.learning
	sheet = points.sheet
	var player := WfCheckPlayer.new(host)
	var works := {"fabrication": _fabrication, "lattice": _lattice, "drone": _drones, "burn": _burn}
	host.enter_line("ACCESS_B", host.lines["ACCESS_B"].length())
	host.enter_walk("RING_B")
	await _frames(10)
	for i in range(points.stations.size(), points.stations.size() + points.machines.size()):
		var room := points.machine_at(i) as WfMakingRoom
		if room == null:
			continue
		if not await player.walk_until(func(): return host._learning_in_reach() == i, func(): return points.centre(i), room.reach_m, "RING_B"):
			fails.append("%s was not reached" % room.name)
			continue
		host.walk_override = Vector3.ZERO
		await _frames(20)
		_expect(host.use_label() == "Use · " + points.short_offer(i), "before the %s Use offers '%s'" % [room.name, host.use_label()])
		await player.shot(room.id, points.centre(i))
		host.use()
		await _frames(3)
		_expect(sheet.visible and sheet.machine == room, "Use does not open the %s" % room.name)
		await works[room.id].call(room)
		works.erase(room.id)
		await _see_the_rule(room)
	_expect(works.is_empty(), "rooms not visited: " + ", ".join(works.keys()))
	fails.append_array(player.fails)
	print("WF_GODOT_MAKING " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	points = null
	host.get_tree().quit(0 if fails.is_empty() else 1)

func _fabrication(room: WfMakingRoom) -> void:
	var grams: float = room.all_g()
	await _press("Print a sleeve")
	_expect(room.refused and room.cut < 0, "the printer makes a sleeve out of too little stock")
	var fits := false
	var passes := 0
	await _press("Put the worn part in")
	await _press("Print a sleeve")
	while not fits and passes < 8:
		await _until(func(): return room.does == room.Does.NOTHING)
		_expect(is_equal_approx(room.all_g(), grams), "%.1f g of metal became %.1f g" % [grams, room.all_g()])
		fits = room.tried == room.Known.SNUG
		if not fits:
			passes += 1 if sheet.main_name() == "Mill the hole" else 0
			host.use()
			await _frames(3)
	_expect(fits, "the sleeve never fits")
	notes["passes"] = passes
	notes["metal_g"] = snappedf(room.all_g(), 0.1)

func _lattice(room: WfMakingRoom) -> void:
	await _press("Heat on")
	await _until(func(): return room._misses_the_magnet())
	_expect(room.field_T() == 0.0, "the sample makes a field without a magnet")
	await _press("Bring the magnet")
	await _until(func(): return room.locked)
	_expect(room.times() == 1.0 and not room.runs(), "too hot, the lattice still works")
	await _press("Heat off")
	await _until(func(): return not room.locked)
	await _until(func():
		var too_cold: bool = room.kelvin < 1000.0
		if too_cold != room.heats:
			room.turn_the_heater(too_cold)
		return room.held_it)
	notes["field_T"] = snappedf(room.field_T(), 0.01)
	_expect(room.times() > 0.5 * float(room.numbers["times_at_most"]), "held warm, the field is only %.1f times the magnet's" % room.times())

func _drones(room: WfMakingRoom) -> void:
	await _press("Send a person first")
	_expect(room.trip == room.Trip.DOCKED, "a person goes before the drone has looked")
	for button in ["Open the drone", "Take the arm off", "Shut the lid"]:
		await _press(button)
	_expect(room.open, "the drone is shut without an arm")
	for button in ["Put the new arm on", "Shut the lid", "Send it out"]:
		await _press(button)
	await _until(func(): return room.trip == room.Trip.DOCKED)
	_expect(room.done == [room.Job.FILTER], "the drone does not change the filter")
	await _press("Send it out")
	await _until(func(): return room.trip == room.Trip.DOCKED)
	_expect(room.looked and not room.finished_all(), "the drone opens the stuck door")
	await _press("Send a person")
	await _until(func(): return room.trip == room.Trip.DOCKED)
	_expect(room.finished_all(), "the person does not finish the job")

func _burn(room: WfMakingRoom) -> void:
	for button in ["Strap in", "Stop the ring"]:
		await _press(button)
	await _until(func(): return room.step == room.Step.FLOATS)
	_expect(room.floor_g() == 0.0 and room.aft_g() == 0.0, "weight stays although the ring stands")
	for button in ["Aft wall", "Fire the engine"]:
		await _press(button)
	await _until(func(): return room.step == room.Step.BURNS)
	_expect(room.floor_g() == 0.0 and room.aft_g() > 1.0, "the engine does not press aft")
	await _press("Stop the engine")
	await _until(func(): return room.step == room.Step.FLOATS_AGAIN)
	await _press("Turn the ring")
	await _until(func(): return room.step == room.Step.DONE)
	_expect(room.floor_g() > 0.0, "the weight does not come back")

func _see_the_rule(room: WfMakingRoom) -> void:
	await _press("The rule")
	_expect(sheet.page == WfMachineSheet.Page.PART and sheet.words.text.begins_with(room.rule().name), "the %s does not show its rule" % room.name)
	sheet.step_back()
	_expect(sheet.page == WfMachineSheet.Page.TOUCH and sheet.visible, "back from the rule does not lead to the %s" % room.name)
	sheet.step_back()
	await _frames(3)
	_expect(not sheet.visible and points.open < 0, "the %s does not close" % room.name)

func _press(called: String) -> void:
	await _frames(3)
	for place in sheet.map.places():
		if place.text == called:
			place.pressed.emit()
			await _frames(3)
			return
	fails.append("%s has no '%s', only %s" % [sheet.title.text, called, sheet.map.places().map(func(place): return place.text)])

func _until(done: Callable) -> void:
	var left := int(WAIT_AT_MOST_S * Engine.physics_ticks_per_second)
	while not done.call() and left > 0:
		left -= 1
		await host.get_tree().physics_frame
	_expect(left > 0, "%s: waited %d s in vain at '%s'" % [sheet.title.text, int(WAIT_AT_MOST_S), sheet.words.text])

func _frames(count: int) -> void:
	for i in count:
		await host.get_tree().process_frame

func _expect(holds: bool, otherwise: String) -> void:
	if not holds:
		fails.append(otherwise)
