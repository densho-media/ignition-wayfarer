extends WfMachine
## A quiet cabin of ring A: slide its door shut and the pumps, far away on soft mounts, are gone. The door of the room moves along.

const DOOR := "Prod_RA15_QUIET_Door_2"
const DOOR_TRAVEL_M := 0.74             # along the ring, from beside the opening to over it
const DOOR_RADIUS_M := 28.15            # the corridor deck's, where the travel is measured
const DOOR_MOVES_S := 1.2
const OPENS_AGAIN_S := 3.0
const PUMPS_HEARD := 0.16               # of the sound of a machine beside the listener; PROTOTYPE
const DOOR_TAKES_DB := 35.0             # estimate: a sealed cabin front, lab/studies/habitat-bays

var _shut := false
var _door: MeshInstance3D = null
var _stands: Transform3D
var _over_the_opening := 0.0
var _way: Tween = null

func _init() -> void:
	name = "Quiet cabin"
	icon = "berths"
	bay = "Prod_RA15_QUIET_Front_2"
	stands_in = "Ring_1_Circ_Light_1_02"
	sign_faces_x = -1.0

func settle_in(points: WfMachinePoints) -> void:
	_door = points.part(DOOR)
	if _door != null:
		_stands = _door.transform

func is_shut() -> bool:
	return _shut

func pace_h_s() -> float:
	return SHIP_TIME_H_S

func throw_the_lever() -> void:
	_shut = not _shut
	_slide(1.0 if _shut else 0.0, DOOR_MOVES_S)

func let_go() -> void:
	if _shut:
		_shut = false
		_slide(0.0, OPENS_AGAIN_S)

func _slide(to: float, takes_s: float) -> void:
	if _door == null:
		return
	if _way != null:
		_way.kill()
	_way = _door.create_tween()
	_way.tween_method(_place_the_door, _over_the_opening, to, takes_s).set_trans(Tween.TRANS_SINE)

func _place_the_door(shut: float) -> void:
	_over_the_opening = shut
	_door.transform = Transform3D(Basis(Vector3.RIGHT, shut * DOOR_TRAVEL_M / DOOR_RADIUS_M), Vector3.ZERO) * _stands

func said() -> String:
	return "The door is shut. The pumps are gone." if _shut else "The door is open. Far away the pumps hum."

func lever_name() -> String:
	return "Open the door" if _shut else "Close the door"

func lever_icon() -> String:
	return "leave" if _shut else "shut"

func sounds(heard: WfWalkSounds) -> void:
	heard.voice("quiet_cabin_pumps", "machine", "ship", WfSceneSounds.IN_AIR, PUMPS_HEARD * (db_to_linear(-DOOR_TAKES_DB) if _shut else 1.0), {"tone": 0.7, "what": "far away:"})

func touch_picture() -> WfMenuPicture:
	return WfQuietPicture.new(self, _shut)

func opened_says() -> String:
	return "Five things keep a sleeper's room quiet. Press one to see why. Loudness is estimated, not measured."

func parts() -> Array:
	var loud := WfMenuLook.WARNING
	return [
		WfMachinePart.make("Soft mounts", "spring", "The pump shakes on springs. The wall stays still.", loud.lerp(WfMenuLook.AIR, 0.25), WfQuietReasons.soft_mounts),
		WfMachinePart.make("Distance", "distance", "No machine stands near the beds.", loud.lerp(WfMenuLook.AIR, 0.5), WfQuietReasons.distance),
		WfMachinePart.make("Sealed door", "shut", "Sound slips through any gap. The seal leaves none.", loud.lerp(WfMenuLook.AIR, 0.75), WfQuietReasons.sealed_door),
		WfMachinePart.make("Lined walls", "sections", "Soft walls swallow a sound. Hard ones throw it back.", WfMenuLook.AIR, WfQuietReasons.lined_walls),
		WfMachinePart.make("Floating bed", "berths", "The bed stands on soft feet. A step in the corridor does not reach you.", WfMachineLook.GOOD, WfQuietReasons.floating_bed),
	]

func check_in_the_room(check: WfMachinesCheck, points: WfMachinePoints, index: int) -> void:
	if _door == null:
		return
	await check._until(func(): return _over_the_opening == 0.0)
	var stood := _door.transform.origin
	points.advance(index)
	points.sheet.pull(0)
	await check._until(func(): return _over_the_opening == 1.0)
	check._expect(absf(_door.transform.origin.distance_to(stood) - DOOR_TRAVEL_M) < 0.02, "the cabin's door does not slide over its opening")
	points.close()
	await check.player.shot("quiet_cabin_door_in_the_room", points.centre(index))
	await check._until(func(): return _over_the_opening == 0.0)
	check._expect(_door.transform.origin.is_equal_approx(stood), "the cabin's door does not open again")
