class_name WfSuitRoomPlan
extends RefCounted
## The suit room beside the EVA airlock as data/suit_room.toml lays it out (wf_suit_room.json, PROTOTYPE), in the game's axes: the ways a body
## takes through it and which of its suits the visitor wears. Without the room (--without-suit-room) the trunk leads straight into the airlock.

const PART := "suit-room"
const FILE := "res://generated/wf_suit_room.json"
const SLOWS_BEFORE_THE_OPENING_M := 0.15
const STEPS_BETWEEN := 6
const WORN := "suit_worn"

static var _read := {}

static func on() -> bool:
	return WfTrial.on(PART) and not plan().is_empty()

static func plan() -> Dictionary:
	if _read.is_empty() and FileAccess.file_exists(FILE):
		_read = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _read

static func worn() -> int:
	return int(WfSession.habitat.get(WORN, 0))

static func wear(suit: int) -> void:
	WfSession.habitat[WORN] = suit

static func point(at: Array) -> Vector3:
	return WfLine.g(at)

static func hatch() -> Vector3:
	return point(plan()["lock_passage"]["hatch_m"])

static func junction() -> Vector3:
	return point(plan()["lock_passage"]["junction_m"])

static func from_the_lock() -> Vector3:
	return (hatch() - junction()).normalized()

static func is_in_the_lock(at: Vector3) -> bool:
	return (at - junction()).dot(from_the_lock()) < float(plan()["lock_passage"]["door_from_junction_m"])

static func faces(suit: int) -> Vector3:
	var across: Array = plan()["stands"][suit]["faces_yz"]
	return point([0.0, across[0], across[1]])

static func soles(suit: int) -> Vector3:
	var at: Array = plan()["stands"][suit]["at_yz_m"]
	return point([hatch().x + float(plan()["soles_above_floor_m"]), at[0], at[1]])

## The rigid frame of a hanging suit: head to the bow, the visor to the wall.
static func stand(suit: int) -> Transform3D:
	var front := faces(suit)
	return Transform3D(Basis(Vector3.RIGHT.cross(front), Vector3.RIGHT, front), soles(suit))

## Straight along the trunk from where its rail lets go, then through the passage into the room.
static func trunk_way(leaves_the_rail: Vector3, dt: float) -> WfLine:
	var way: Array = plan()["trunk_passage"]["way"]
	var opening := point(way[0]["at_m"])
	var before_it := opening + (leaves_the_rail - opening).limit_length(SLOWS_BEFORE_THE_OPENING_M)
	var along_the_trunk := [leaves_the_rail, before_it].map(func(at: Vector3): return {"at_m": [at.x, -at.z, at.y], "head": way[0]["head"], "phase": "trunk"})
	return _line(along_the_trunk + way, "hatch", dt)

static func climb_way(suit: int, dt: float) -> WfLine:
	var middle: Array = [plan()["trunk_passage"]["way"][-1]]
	return _line(middle + plan()["stands"][suit]["climb"], "", dt, _climb_haste())

static func suited_way(suit: int, dt: float) -> WfLine:
	return _line(plan()["stands"][suit]["suited"], "passage", dt)

static func back(way: Array) -> Array:
	var turned := way.duplicate()
	turned.reverse()
	return turned

static func home_way(suit: int, dt: float) -> WfLine:
	return _line(back(plan()["stands"][suit]["suited"]), "", dt)

static func climb_out_way(suit: int, dt: float) -> WfLine:
	var middle: Array = [plan()["trunk_passage"]["way"][-1]]
	return _line(back(middle + plan()["stands"][suit]["climb"]), "", dt, _climb_haste())

static func _climb_haste() -> float:
	return float(plan()["pace"]["climb_haste"])

## A line through the plan's poses with rounded bends; its door stands just behind the last pose before the first one called `door_before`.
static func _line(poses: Array, door_before: String, dt: float, haste := 1.0) -> WfLine:
	var way := WfLine.new()
	way.id = WfAirlockVisit.LINE_ID
	way.marks["hatch"] = 0.0
	var at := poses.map(func(pose): return point(pose["at_m"]))
	var head := poses.map(func(pose): return point(pose["head"]))
	for i in poses.size():
		if i > 0:
			for k in range(1, STEPS_BETWEEN):
				var share := float(k) / STEPS_BETWEEN
				var before: Vector3 = at[maxi(i - 2, 0)]
				var after: Vector3 = at[mini(i + 1, at.size() - 1)]
				WfAirlockVisit.go_on(way, (at[i - 1] as Vector3).cubic_interpolate(at[i], before, after, share),
					(head[i - 1] as Vector3).lerp(head[i], share).normalized(), poses[i]["phase"])
			if door_before != "" and poses[i]["phase"] == door_before and way.marks["hatch"] == 0.0:
				way.marks["hatch"] = float(way.s[-STEPS_BETWEEN])
		WfAirlockVisit.go_on(way, at[i], head[i], poses[i]["phase"])
	way.s = way.s.map(func(travel): return float(travel) / haste)
	way.finish(dt)
	return way
