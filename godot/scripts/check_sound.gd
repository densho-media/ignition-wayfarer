class_name WfSoundCheck
extends WfInspectionCheck
## Headless check of what can be heard (-- --check-sound --tour): silent until asked, one switch at a time, steps and doors inside, the
## airlock falling quiet with its air, only suit and contact in vacuum, no replay when a perspective opens, the clamps and the engine
## through the hull at the helm. It reads the named sounds; the page's sound maker is heard by the browser check. Prints one
## WF_GODOT_SOUND line and quits.

const FLIGHT_STEP_S := 1.0

var heard := {}                         # sound -> times named
var in_vacuum_by_air := {}
var replayed: Array = []
var loudest_by_air := {}                # airlock state -> the chamber's loudest sound through the air
var _listener: WfSceneSounds = null
var _looked_at: Array = []
var _was_without_air := false
var _listened_first := false

func _physics_process(dt: float) -> void:
	super(dt)
	var now := WfSound.listener
	if now == null or is_same(now.voices, _looked_at):
		return
	_looked_at = now.voices
	if now != _listener:
		_listener = now
		_listened_first = false
	if not _listened_first and not now.voices.is_empty():
		_listened_first = true
		replayed += now.events.map(func(sound): return sound["kind"])
	for sound in now.voices + now.events:
		heard[sound["kind"]] = int(heard.get(sound["kind"], 0)) + 1
	if now is WfSpacewalkSounds and is_instance_valid(now.ops) and now.ops.airlock != null:
		_watch_the_air(now)

func _watch_the_air(outside: WfSpacewalkSounds) -> void:
	var built := outside.ops.airlock.built()
	var no_air := not built or outside.ops.airlock.cycle.in_vacuum()
	for sound in outside.voices + outside.events:
		if sound["by"] == WfSceneSounds.IN_AIR and sound["channel"] != "suit":
			if no_air and _was_without_air:
				in_vacuum_by_air[sound["kind"]] = sound["gain"]
			var state := outside.ops.airlock.cycle.state()
			loudest_by_air[state] = maxf(float(loudest_by_air.get(state, 0.0)), sound["gain"])
	_was_without_air = no_air

func _expect(held: bool, what: String) -> void:
	if not held:
		fail(what)

func _run() -> void:
	WfSession.fly("voyage")
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	_switches()
	await _steps_and_a_door(walk)
	await _pause()
	var ops = await _through_the_airlock(walk)
	if ops == null:
		return _end()
	WfInput.trigger("evaops.exit")
	walk = await _scene("excursion", ops)
	if walk == null:
		return _end()
	await _ticks(60)
	await _depart()
	_expect(in_vacuum_by_air.is_empty(), "sound came through the vacuum: %s" % in_vacuum_by_air)
	_expect(replayed.is_empty(), "opening a perspective replayed %s" % [replayed])
	_end()

func _switches() -> void:
	_expect(not WfSound.on and not WfSound.captions and WfSound.listener == null, "the ship is silent until asked")
	WfSound.press("cue")
	_expect(WfSound.on and WfSound.plays("cue") and not WfSound.plays("ship") and not WfSound.plays("voice"), "a switch pressed in silence starts that sound alone (%s)" % WfSound.settings())
	WfSound.press("cue")
	_expect(not WfSound.on, "the last sound switched off leaves silence")
	WfSound.press("on")
	_expect(WfSound.plays("ship") and WfSound.plays("suit") and not WfSound.plays("cue") and not WfSound.plays("voice"), "sound on starts ship and suit (%s)" % WfSound.settings())
	WfSound.press("captions")
	WfSound.press("on")
	_expect(WfSound.captions and not WfSound.on, "captions stay without sound")

func _steps_and_a_door(walk) -> void:
	Input.action_press("player.move_forward")
	await _ticks(180)
	Input.action_release("player.move_forward")
	_expect(heard.has("step") and heard.has("air") and heard.has("rumble"), "steps, ventilation and the bearings are heard in the ring (%s)" % heard)
	_expect(WfSound.told.has("step"), "the steps are named to the sound maker")
	var door := _nearest_door(walk)
	for aim in [1.0, 0.0]:
		if walk.circ_doors[door]["target"] != aim:
			walk._toggle_door(door)
		await _until(func(): return walk.circ_doors[door]["value"] == aim, 10.0)
		await _ticks(10)
	_expect(heard.has("machine"), "life support is heard from its bay (%s)" % heard)
	_expect(heard.has("latch") and heard.has("shut"), "a door is heard opening and shutting (%s)" % heard)
	notes["caption"] = WfSound.caption_text()
	_expect(WfSound.caption_text().contains("door closes with a thud"), "the door is written on screen (%s)" % WfSound.caption_text())

func _nearest_door(walk) -> String:
	var near := ""
	for id in walk.circ_doors:
		if walk.circ_doors[id]["node"] != null and (near == "" or _off(walk, id) < _off(walk, near)):
			near = id
	return near

func _off(walk, door: String) -> float:
	return (walk.view_root.global_transform * walk.actor.global_position).distance_to(WfSceneSounds.middle_of(walk.circ_doors[door]["node"]))

func _pause() -> void:
	WfInput.overlay.open_codex()
	await _ticks(10)
	_expect(get_tree().paused and WfSound.still(), "a paused ship is still")
	WfInput.overlay.open_sound()
	_expect(not WfSound.still(), "the sound switches are heard while they are open")
	WfInput.overlay._close_sound()
	_expect(WfSound.still(), "back in the controls the ship is still again")
	WfInput.overlay._leave_modal()
	await _ticks(10)
	_expect(not get_tree().paused and not WfSound.still(), "the ship goes on")

func _through_the_airlock(walk):
	walk.enter_line("BOARD", float(walk.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]) + 0.8)
	await _ticks(5)
	await press_walk(walk, "Use · into the airlock")
	await _until(func(): return walk.line.id == WfAirlockVisit.LINE_ID, 20.0)
	Input.action_press("player.move_forward")
	await _until(func(): return walk.airlock_visit.at_the_suit(), 60.0)
	Input.action_release("player.move_forward")
	await _ticks(5)
	await press_walk(walk, "Use · suit up")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _until(func(): return ops.airlock.cycle.state() == "CABIN", 30.0)
	await press_eva(ops, "evaops.interact")
	await _until(func(): return ops.airlock.cycle.state() == "VACUUM", 40.0)
	await press_eva(ops, "evaops.interact")
	await _until(func(): return ops.airlock.cycle.state() == "OUTER_OPEN", 20.0)
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0, 90.0)
	notes["loudest_by_air"] = loudest_by_air
	_expect(heard.has("vent") and heard.has("breath") and heard.has("fan") and heard.has("grip"), "the airlock's air, breath, fan and gloves are heard (%s)" % heard)
	_expect(float(loudest_by_air.get("VENTING", 0.0)) > 0.0 and float(loudest_by_air.get("OUTER_OPENING", 0.0)) == 0.0, "the airlock falls quiet with its air (%s)" % loudest_by_air)
	return ops

func _depart() -> void:
	WfSession.switch("helm")
	var opened := await _until(func(): return WfSound.listener is WfHelmSounds and not WfSound.listener.voices.is_empty(), 60.0)
	_expect(opened >= 0.0, "the helm is heard")
	for kind in ["clamps", "departure", "ignition", "engine"]:
		heard.erase(kind)
	var voyage: WfVoyage = WfSession.flight
	voyage.command_helm("go", "MARS")
	await _until(func(): return voyage.phase == "TOW", 10.0)
	await _ticks(20)
	_expect(heard.has("clamps") and heard.has("departure") and heard.has("strain"), "the departure is heard through the hull (%s)" % heard)
	for i in 20000:
		if voyage.phase == "BURN":
			break
		voyage.tick(FLIGHT_STEP_S)
	await _until(func(): return voyage.thrusting(), 30.0)
	await _ticks(20)
	_expect(heard.has("ignition") and heard.has("engine"), "the engine is heard through the hull (%s, %s)" % [voyage.phase, heard])

func _end() -> void:
	notes["heard"] = heard
	print("WF_GODOT_SOUND " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
