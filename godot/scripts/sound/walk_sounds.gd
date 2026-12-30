class_name WfWalkSounds
extends WfSceneSounds
## Inside the ship: air everywhere, so doors, hatches, drums and the life-support bay are heard from where they stand; the rings'
## bearings and the main engine come through the structure.

const RAIL_HAND_EVERY_M := 0.45
const HEARD_WITHIN_M := 30.0
const LIFE_SUPPORT := "Sector_Fit_Room_ECLSS_Bay"
const DOOR_WEIGHT := 0.2
const HATCH_WEIGHT := 0.8
const STEPS_FROM_M_S := 0.2
const JUST_SAID_S := 5.0

var host: WfExcursion
var _bays: Array = []                   # [mesh, ring index]

func _init(walk: WfExcursion) -> void:
	host = walk
	for record in host.manifest.get("nodes", []):
		if record.get("source_name", "") == LIFE_SUPPORT:
			var part := host.ship.find_child(record["node"], true, false) as Node3D
			if part != null:
				_bays.append([part, 1 if str(record["zone"]).ends_with("B") else 0])

func _listen(_dt: float) -> void:
	if host.actor == null or not host.camera.is_inside_tree():
		return
	ear = Transform3D(host.camera.global_basis.orthonormalized(), host.view_root.global_transform * host.actor.global_position)
	var on_a_deck := host.move == "WALK"
	voice("ventilation", "air", "ship", IN_AIR, 0.3 if on_a_deck else 0.2)
	for bay in _bays:
		if _bay_runs(bay[1]):
			_heard_at("life_support_%d" % bay[1], "machine", middle_of(bay[0]), 1.0)
	_rings_and_drums(on_a_deck)
	engine_through_the_ship(0.7)
	_doors()
	_own_body(on_a_deck)
	if host.airlock_visit != null and host.airlock_visit.chamber != null:
		airlock(host.airlock_visit.cycle, host.airlock_visit.chamber.global_transform * host.airlock_visit.chamber.at(1.4), 1.0, false)
	if turned("station", host.station_target):
		event("clamps" if host.station_target > 0.0 else "knock", "ship", THROUGH_STRUCTURE, 0.8, {"what": "" if host.station_target > 0.0 else "station:"})
	if host.learning != null:
		host.learning.sounds(self)
	_words()

func _bay_runs(ring: int) -> bool:
	return ring != 0 or host.equipment == null or host.equipment.air == null or host.equipment.air.removing()

func _heard_at(id: String, kind: String, place: Vector3, gain: float, more := {}) -> void:
	if ear.origin.distance_to(place) < HEARD_WITHIN_M:
		voice(id, kind, "ship", IN_AIR, gain, {"at": from_ear(place)}.merged(more))

func _rings_and_drums(on_a_deck: bool) -> void:
	for k in 2:
		var hub: Vector3 = host.frames[host.drum_ids[k]]["node"].global_position
		var spin: float = host.ctl.spin_frac
		_heard_at("bearing_%d" % k, "rumble", hub, 0.9 * spin)
		if on_a_deck and host.ring_index() == k:
			voice("deck", "rumble", "ship", THROUGH_STRUCTURE, 0.12 * spin)
		var drum: Dictionary = host.drum[k]
		if drum["mode"] == "RAMP":
			_heard_at("drum_%d" % k, "motor", hub, 0.7, {"tone": 0.6 + 0.6 * float(drum["t"]) / host.SYNC_S, "what": "transfer drum:"})

func _doors() -> void:
	for id in host.circ_doors:
		_leaf("door", id, host.circ_doors[id], DOOR_WEIGHT)
	for id in host.closures:
		_leaf("hatch", id, host.closures[id], HATCH_WEIGHT)

func _leaf(what: String, id: String, leaf: Dictionary, weight: float) -> void:
	var moves: bool = leaf["value"] != leaf["target"]
	var began_or_ended := turned(id, moves)
	if not moves and not began_or_ended or leaf["node"] == null:
		return
	var place := middle_of(leaf["node"])
	if ear.origin.distance_to(place) > HEARD_WITHIN_M:
		return
	var there := {"at": from_ear(place), "what": what}
	if moves:
		voice(id, "motor", "ship", IN_AIR, 0.5, there.merged({"tone": 1.3 - 0.6 * weight, "caption": "moving"}, true))
		if began_or_ended:
			event("latch", "ship", IN_AIR, 0.6, there)
	elif leaf["value"] <= 0.0:
		event("shut", "ship", IN_AIR, 0.9, there.merged({"tone": weight}))
	else:
		event("latch", "ship", IN_AIR, 0.4, there.merged({"caption": ""}))

func _own_body(on_a_deck: bool) -> void:
	if on_a_deck and host.loco != null and host.loco.rig.ok:
		var foot := turned("foot", int(host.loco.rig.phase * 2.0))
		if foot and host.loco.state == WfLocomotion.S.GROUND and host.loco.floor_speed() > STEPS_FROM_M_S:
			event("step", "ship", IN_AIR, 0.3 + 0.2 * host.loco.rig.gait_w, {"tone": host.loco.rig.gait_w})
		if rose("landings", host.loco.landings):
			event("land", "ship", IN_AIR, 0.7)
	elif host.move == "LINE" and turned("hand", [host.line.id, floori(host.ls / RAIL_HAND_EVERY_M)]) and absf(host.lv) > 0.0:
		event("hand", "ship", IN_AIR, 0.4)

func _words() -> void:
	if rose("said", host.refusal_t) and host.refusal_t > JUST_SAID_S:
		message = host.refusal
	var talk: WfMentorCard = host.mentor.card if host.mentor != null else null
	if talk != null and talk.visible:
		guidance = talk.words
	else:
		guidance = "\n".join([host._goal_text().get_slice("   ", 0), host._step_text()].filter(func(line): return line != ""))

func keep_on_screen(text: String) -> void:
	if text == host.refusal:
		host.refusal_t = maxf(host.refusal_t, 0.5)
	else:
		host._texts_read_again()
