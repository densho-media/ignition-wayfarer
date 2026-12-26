class_name WfJourneyCheck
extends WfInspectionCheck
## #203 headless check (-- --check-journey --tour): one visitor carries their place, the habitat tour, what the engineer has shown and the
## flight through the walk, the helm and a spacewalk, by the touch buttons and keys. The place in either ring, on the trunk rail and in the
## helm seat comes back from the page store's text. Nobody goes outside while tugs pull, and a ship with somebody outside waits with its
## engine. Prints one WF_GODOT_JOURNEY line and quits.

const SAME_PLACE_M := 1.5
const FLIGHT_STEP_S := 60.0
const SEEN := "SECTOR_B2"

var voyage: WfVoyage

func _run() -> void:
	WfSession.fly("voyage")
	voyage = WfSession.flight
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	_expect(walk.tour != null and not walk.tour.kept()["done"].has(SEEN), "the walk opens as a new habitat tour")
	for checkpoint in walk.tour.checkpoints:
		if checkpoint["id"] == SEEN:
			checkpoint["done_s"] = WfSession.clock_s
	if walk.mentor != null:
		walk.mentor.kept["done"]["weight"] = true
	walk = await _stand_in_ring(walk, 0, 0.35)
	walk = await _stand_in_ring(walk, 1, 0.6)
	walk = await _stand_on_line(walk, {"on": "RAIL", "s": walk.lines["BOARD"].length() * 0.5})
	walk = await _stand_on_line(walk, {"on": "HELM"})
	if walk == null:
		return _end()
	await _leave_the_yard(walk)
	_end()

func _expect(held: bool, what: String) -> void:
	if not held:
		fail(what)

func _stand_in_ring(walk, k: int, share_of_the_lap: float):
	var circuit: Array = walk.stages["circuit"]["RING_" + "AB"[k]]["circuit_m"]
	var at := WfLine.g(circuit[int(circuit.size() * share_of_the_lap)])
	var place := {"on": "RING_" + "AB"[k], "at": [at.x, at.y, at.z], "heading": [1.0, 0.0, 0.0]}
	walk = await _by_way_of_the_helm(walk, place)
	if walk != null:
		var off_m := WfWalkPlace._across_the_deck_m(walk.actor.global_position, at)
		notes[place["on"]] = {"off_m": snappedf(off_m, 0.01)}
		_expect(walk.move == "WALK" and walk.walk_zone == place["on"] and off_m < SAME_PLACE_M, "the visitor stands again where they left %s (%s, %.2f m off)" % [place["on"], walk.walk_zone, off_m])
		_expect(walk.actor.standing, "the feet are on the deck of %s" % place["on"])
		_keeps_a_place_in_every_room(walk, WfFrames.ring_index(place["on"]))
		_keeps_the_place_while_it_leaves(walk)
	return walk

func _keeps_a_place_in_every_room(walk, k: int) -> void:
	for sector in range(1, WfRooms.SECTORS + 1):
		var middle := WfDeckWay.room_middle(walk, k, sector)
		_expect(WfWalkPlace.free_spot(walk, k, middle) == middle, "a visitor who left in the middle of room %s%d stands in that room again" % ["AB"[k], sector])

## The ship session can write its record in the frame in which a scene has left the tree and the next one has not come yet.
func _keeps_the_place_while_it_leaves(walk) -> void:
	WfSession.publish()
	var kept := WfSession.walk.duplicate(true)
	get_tree().root.remove_child(walk)
	WfSession.publish()
	_expect(WfSession.walk == kept, "a scene that has left writes no place (%s, %s)" % [kept, WfSession.walk])
	get_tree().root.add_child(walk)
	get_tree().current_scene = walk

func _stand_on_line(walk, place: Dictionary):
	if walk == null:
		return null
	walk = await _by_way_of_the_helm(walk, place)
	if walk != null:
		var back := WfWalkPlace.of(walk)
		notes[place["on"]] = back
		_expect(back.get("on") == place["on"] and absf(float(back.get("s", 0.0)) - float(place.get("s", 0.0))) < SAME_PLACE_M, "the visitor is again at %s (%s)" % [place, back])
	return walk

## Leaves for the helm, puts `place` into the session as the page store would give it back, and returns.
func _by_way_of_the_helm(walk, place: Dictionary):
	if walk == null:
		return null
	WfInput.trigger("exc.helm")
	var helm = await _helm(walk)
	if helm == null:
		return null
	WfSession.walk = JSON.parse_string(JSON.stringify(place))
	WfSession.views.let_go("interior")
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	WfInput.trigger("helm.inside")
	walk = await _scene("excursion", helm)
	if walk == null:
		return null
	await _ticks(90)
	_expect(walk.tour != null and walk.tour.done_count() >= 1 and walk.tour.kept()["done"].has(SEEN), "the habitat tour goes on after the helm")
	_expect(walk.mentor == null or walk.mentor.kept["done"].has("weight"), "the engineer remembers what was shown")
	return walk

func _leave_the_yard(walk) -> void:
	WfInput.trigger("exc.helm")
	var helm = await _helm(walk)
	if helm == null:
		return
	_expect(voyage.phase == "MOORED" and WfSession.flight == voyage, "the followed ship is still moored at the Yard")
	WfInput.trigger("helm.clear")
	await _ticks(3)
	_expect(not helm.hud.visible and not helm.map.visible and helm.touch_state()["utility"].size() == 1, "one press clears the view at the helm")
	WfInput.trigger("helm.clear")
	await _ticks(3)
	_expect(helm.hud.visible, "the same press brings the panels back")
	voyage.command_helm("go", "MARS")
	await _ticks(3)
	_expect(voyage.phase == "TOW", "tugs pull the ship out (%s)" % voyage.phase)
	WfInput.trigger("helm.inside")
	walk = await _scene("excursion", helm)
	if walk == null:
		return
	await _ticks(30)
	WfInput.trigger("exc.eva")
	await _ticks(30)
	notes["held"] = walk.refusal
	_expect(WfSession.perspective == "interior" and WfSession.eva_hold() != "", "nobody goes outside while tugs pull")
	_fly_until("CLEAR")
	WfInput.trigger("exc.eva")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return
	await _ticks(30)
	_expect(not WfSession.flight_waits, "the ship drifts on beside the astronaut")
	_fly_until("TURN")
	await _ticks(5)
	var waits_at := voyage.met
	await _ticks(60)
	notes["waits"] = {"line": WfSession.flight_line(), "said": ops.messages[-1]["t"] if not ops.messages.is_empty() else ""}
	_expect(WfSession.flight_waits and voyage.met == waits_at and voyage.phase == "TURN", "the ship waits with its engine while somebody is outside (%s)" % voyage.phase)
	WfInput.trigger("evaops.exit")
	walk = await _scene("excursion", ops)
	if walk == null:
		return
	await _ticks(30)
	_expect(not WfSession.flight_waits and voyage.met > waits_at, "the flight goes on once everybody is inside")
	_expect(walk.tour != null and walk.tour.done_count() >= 1, "the habitat tour goes on after the spacewalk")
	_expect(clock_back == 0.0, "the ship clock never runs back")

func _fly_until(phase: String) -> void:
	for i in 20000:
		if voyage.phase == phase:
			return
		voyage.tick(FLIGHT_STEP_S)
	fail("the voyage did not come to %s (%s)" % [phase, voyage.phase])

func _helm(old: Node) -> Node:
	for i in 60 * 120:
		await get_tree().physics_frame
		var scene := get_tree().current_scene
		if scene != null and scene != old and scene.scene_file_path == WfSession.SCENES["helm"] and scene.is_node_ready() and WfSession.perspective == "helm":
			await _ticks(5)
			return scene
	fail("the helm did not open")
	return null

func _end() -> void:
	print("WF_GODOT_JOURNEY " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
