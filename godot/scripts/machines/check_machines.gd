class_name WfMachinesCheck
extends RefCounted
## The machine panels as a visitor uses them (-- --check-machines --tour [--shots=DIR]): walk to the air unit, stop it, watch the ring's air until
## time waits, start it again, take it apart part by part, and leave by the keys. A machine that works another way has a file of its own name in
## checks/, whose touch(check, points, machine) uses it. With --with-coming-bays the machines whose bays are still to be built are there too.
## Prints one WF_GODOT_MACHINES line and quits.

const SEES_PAST_THE_WALL_M := 0.45     # the way in counts as clear only up to here within its reach, so a neighbour's wall is not taken for the machine
const OWN_CHECKS := "res://scripts/machines/checks"
const LEARNING_NEAR_M := 3.5
const WAIT_AT_MOST_S := 60.0
const HEADLESS_WINDOW := Vector2i(1280, 720)      # its own is too small to lay a panel out
const CLEARED_SHARE := 0.9

var host: WfExcursion
var fails: Array = []
var notes := {}
var player: WfCheckPlayer

static func asked() -> bool:
	return "--check-machines" in OS.get_cmdline_user_args()

func run(of: WfExcursion) -> void:
	host = of
	if DisplayServer.get_name() == "headless":
		host.get_tree().root.size = HEADLESS_WINDOW
	await frames(30)
	player = WfCheckPlayer.new(host)
	var points := host.learning
	var expected := WfMachinePoints.files().filter(func(file): return WfTrial.on(WfMachinePoints.COMING_BAYS) or is_nan(load(WfMachinePoints.FOLDER.path_join(file)).new().coming_at_deg))
	var standing := points.machines.map(func(q): return q["file"])
	expect(not expected.is_empty() and expected.all(func(file): return file in standing), "of the machines %s only %s stand in the ship" % [expected, standing])
	expect(points.stations.size() == points.doc["stations"].size(), "the learning points are not all there")
	for i in range(points.stations.size(), points.stations.size() + points.machines.size()):
		await _visit(points, i)
	fails.append_array(player.fails)
	print("WF_GODOT_MACHINES " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	host.get_tree().quit(0 if fails.is_empty() else 1)

func _visit(points: WfMachinePoints, i: int) -> void:
	var machine := points.machine_at(i)
	var first_offer := [-1]
	var reached := await player.walk_until(func():
		_leave_the_lesson()
		var now := host._learning_in_reach()
		if first_offer[0] < 0 and now >= 0 and host.actor.global_position.distance_to(points.centre(i)) < 3.0:
			first_offer[0] = now
		return now == i, func(): return points.centre(i), machine.reach_m - SEES_PAST_THE_WALL_M, machine.ring, machine.reach_m - 0.5)
	host.walk_override = Vector3.ZERO
	if not reached:
		fails.append("%s was not reached" % machine.name)
		return
	var shares_its_bay := range(points.stations.size()).any(func(s): return points.centre(s).distance_to(points.centre(i)) < LEARNING_NEAR_M)
	expect(not shares_its_bay or not points.is_machine(first_offer[0]), "the learning point of the bay is hidden behind %s" % machine.name)
	await frames(20)
	player.ex.face(points.centre(i) - (host.actor.global_position + host.ref_basis().y * host.EYE_UP))
	await frames(3)
	expect(host.use_label() == "Use · " + points.short_offer(i), "in front of %s Use offers '%s'" % [machine.name, host.use_label()])
	await player.shot("sign", points.centre_of(points.machines[i - points.stations.size()]["mesh"]))
	expect(machine.runs(), "%s does not run at the start" % machine.name)
	var began := Time.get_ticks_usec()
	host.use()
	notes["opened_ms"] = (Time.get_ticks_usec() - began) / 1000
	await frames(3)
	expect(points.sheet.visible and host._at_a_console(), "Use does not open the panel of %s" % machine.name)
	var own_check := OWN_CHECKS.path_join(points.machines[i - points.stations.size()]["file"])
	if ResourceLoader.exists(own_check):
		await load(own_check).new().touch(self, points, machine)
	else:
		await _touch(points, machine)
	await _open(points, machine)
	await _keys(points, machine)
	notes[machine.name] = {"distance_m": snappedf(host.actor.global_position.distance_to(points.centre(i)), 0.01)}

## The walk's Use on doors also says yes to the engineer, whose lessons keep Use for themselves.
func _leave_the_lesson() -> void:
	if host.mentor != null and host.mentor.has_the_word():
		host.mentor.ops()

func _touch(points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	var start := machine.dial()
	var stopped_s := live.log.now_s
	host.use()
	expect(not machine.runs(), "the lever does not stop %s" % machine.name)
	var crossed_h := [-1.0]
	await until(func():
		if crossed_h[0] < 0.0 and float(machine.dial()["now"]) > float(machine.dial()["good_to"]):
			crossed_h[0] = (live.log.now_s - stopped_s) / WfLiveRing.HOUR_S
		return machine.time_waits())
	expect(crossed_h[0] > 0.0 and float(machine.dial()["now"]) > float(start["now"]), "nothing gathers while %s stands still" % machine.name)
	notes["hours_to_the_limit"] = snappedf(crossed_h[0], 0.01)
	var waits_at := live.log.now_s
	await frames(60)
	expect(live.log.now_s == waits_at, "time goes on although people are unwell")
	live.keep_in_session()
	var again := WfLiveRing.new()
	expect(again.load_once() and is_equal_approx(again.co2_share("A"), live.co2_share("A")) and not again.is_on("A", "CO2"), "the session does not keep what the visitor did")
	host.use()
	expect(machine.runs(), "the lever does not start %s again" % machine.name)
	await until(func(): return float(machine.dial()["now"]) < CLEARED_SHARE * float(machine.dial()["good_to"]))
	expect(float(machine.dial()["now"]) < float(machine.dial()["good_to"]), "%s does not clear the air" % machine.name)

func _open(points: WfMachinePoints, machine: WfMachine) -> void:
	points.sheet.turn_to(WfMachineSheet.Page.OPEN)
	for part in machine.parts():
		host.use()
		await frames(3)
		expect(points.sheet.page == WfMachineSheet.Page.PART and points.sheet.title.text == part.name, "%s shows %s, not its %s" % [machine.name, points.sheet.title.text, part.name])
	host.use()
	host.use()
	expect(points.sheet.page == WfMachineSheet.Page.TOUCH, "%s is not put together again" % machine.name)

func _keys(points: WfMachinePoints, machine: WfMachine) -> void:
	var sheet := points.sheet
	if not WfInput.uses_touch_labels():
		var before := sheet.index_in_focus()
		await _press("player.move_back")
		expect(sheet.index_in_focus() >= 0 and sheet.index_in_focus() != before, "the keys do not go from place to place")
	await _press("exc.ops")
	expect(sheet.page == WfMachineSheet.Page.OPEN, "Ops does not open %s" % machine.name)
	await _press("ui.cancel")
	expect(sheet.page == WfMachineSheet.Page.TOUCH and sheet.visible, "Esc does not go one step back")
	await _press("ui.cancel")
	expect(not sheet.visible and points.open < 0, "Esc does not leave the panel")

func _press(action: String) -> void:
	for down in [true, false]:
		var key := InputEventAction.new()
		key.action = action
		key.pressed = down
		Input.parse_input_event(key)
		await frames(2)

func until(done: Callable) -> void:
	var left := int(WAIT_AT_MOST_S * Engine.physics_ticks_per_second)
	while not done.call() and left > 0:
		left -= 1
		await host.get_tree().physics_frame
	expect(left > 0, "waited %d s in vain" % int(WAIT_AT_MOST_S))

func frames(count: int) -> void:
	for i in count:
		await host.get_tree().process_frame

func expect(holds: bool, otherwise: String) -> void:
	if not holds:
		fails.append(otherwise)
