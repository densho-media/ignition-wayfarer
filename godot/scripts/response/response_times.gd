class_name WfResponseTimes
extends RefCounted
## Reads from a row of pictures when the first change is seen, when full speed is reached and when the motion has ended. Pictures and
## physics steps count from the press (the stop from letting go, after a tap from the press); -1 means it never happens.

const SEEN_FROM_PX := 2.0
const LIGHT_SEEN_FROM := 0.05
const FULL_SHARE := 0.95
const REST_SHARE := 0.05
const SLOWEST := {"way": 0.02, "rise": 0.02, "halt": 0.02, "turn": 0.005, "look": 0.005}
const TAP_S := 0.2
const STEADY_S := 0.25

var _pictures: Array[Dictionary]
var _pressed_at: int
var _released_at: int
var _dt: float

func _init(pictures: Array[Dictionary], pressed_at: int, released_at: int, seconds_per_picture: float) -> void:
	_pictures = pictures
	_pressed_at = pressed_at
	_released_at = released_at
	_dt = seconds_per_picture

func of(motion: String) -> Dictionary:
	var speeds := _speeds(motion)
	var was_a_tap := (_released_at - _pressed_at) * _dt <= TAP_S
	var full_speed := _peak(speeds, _pressed_at, speeds.size()) if was_a_tap else _steady(speeds)
	var answers: bool = full_speed > SLOWEST[motion]
	var first := {"at": -1, "seen_in": ""}
	if answers:
		first = _first_slowing(speeds) if motion == "halt" else _first_change()
	var full := -1
	var stop := -1
	if answers:
		full = _first_at_least(speeds, FULL_SHARE * full_speed) if motion != "halt" else -1
		stop = _last_above(speeds, REST_SHARE * full_speed) + 1
	return {"first": _count(first["at"], _pressed_at), "seen_in": first["seen_in"], "full": _count(full, _pressed_at),
		"stop": _count(stop, _pressed_at if was_a_tap else _released_at) if stop < speeds.size() else _count(-1, 0),
		"full_speed": snappedf(full_speed, 0.001), "still_pictures": _still_pictures(motion, was_a_tap)}

func _count(at: int, since: int) -> Dictionary:
	if at < 0:
		return {"pictures": -1, "steps": -1, "ms": -1}
	return {"pictures": at - since, "steps": _pictures[at]["step"] - _pictures[since]["step"], "ms": roundi((at - since) * _dt * 1000.0)}

func _first_change() -> Dictionary:
	var breath := {"scenery_px": _breath("scenery_px"), "figure_px": _breath("figure_px")}
	var brightest_before := PackedFloat64Array()
	for light in _pictures[0]["lights"].size():
		brightest_before.append(_pictures.slice(0, _pressed_at + 1).map(func(picture): return float(picture["lights"][light])).max())
	for at in range(_pressed_at + 1, _pictures.size()):
		var seen_in := []
		for marks in breath:
			if _moved_px(marks, _pressed_at, at) > SEEN_FROM_PX + breath[marks][mini(at - _pressed_at, breath[marks].size() - 1)]:
				seen_in.append({"scenery_px": "view", "figure_px": "body"}[marks])
		for light in brightest_before.size():
			if float(_pictures[at]["lights"][light]) > brightest_before[light] + LIGHT_SEEN_FROM:
				seen_in.append("lights")
				break
		if not seen_in.is_empty():
			return {"at": at, "seen_in": " and ".join(seen_in)}
	return {"at": -1, "seen_in": ""}

func _first_slowing(speeds: PackedFloat64Array) -> Dictionary:
	for at in range(_pressed_at + 1, speeds.size()):
		if speeds[at] < FULL_SHARE * speeds[_pressed_at]:
			return {"at": at, "seen_in": "body"}
	return {"at": -1, "seen_in": ""}

## How far the marks wander by themselves within each number of pictures, before the press.
func _breath(marks: String) -> PackedFloat64Array:
	var farthest := PackedFloat64Array([0.0])
	for apart in range(1, _pressed_at):
		var px := farthest[-1]
		for at in range(0, _pressed_at - apart, 2):
			px = maxf(px, _moved_px(marks, at, at + apart))
		farthest.append(px)
	return farthest

func _moved_px(marks: String, from: int, to: int) -> float:
	var before: PackedVector2Array = _pictures[from][marks]
	var after: PackedVector2Array = _pictures[to][marks]
	var farthest := 0.0
	for mark in mini(before.size(), after.size()):
		if before[mark] != Vector2.INF and after[mark] != Vector2.INF:
			farthest = maxf(farthest, before[mark].distance_to(after[mark]))
	return farthest

func _speeds(motion: String) -> PackedFloat64Array:
	var apart := maxi(1, roundi(1.0 / Engine.physics_ticks_per_second / _dt))
	var speeds := PackedFloat64Array()
	speeds.resize(_pictures.size())
	for at in range(apart, _pictures.size()):
		speeds[at] = _moved(motion, at - apart, at) / (apart * _dt)
	return speeds

func _moved(motion: String, from: int, to: int) -> float:
	var before: Dictionary = _pictures[from]
	var after: Dictionary = _pictures[to]
	var by: Vector3 = after["body"].origin - before["body"].origin
	match motion:
		"way", "halt":
			return by.length()
		"rise":
			return absf(by.dot(after["up"]))
		"turn":
			var up: Vector3 = after["up"]
			return absf((before["body"].basis.z as Vector3).slide(up).signed_angle_to((after["body"].basis.z as Vector3).slide(up), up))
		_:
			return (before["eye"] as Basis).get_rotation_quaternion().angle_to((after["eye"] as Basis).get_rotation_quaternion())

func _steady(speeds: PackedFloat64Array) -> float:
	var last := speeds.slice(maxi(_pressed_at, _released_at - roundi(STEADY_S / _dt)) + 1, _released_at + 1)
	var sum := 0.0
	for speed in last:
		sum += speed
	return sum / maxf(last.size(), 1.0)

func _peak(speeds: PackedFloat64Array, from: int, to: int) -> float:
	var highest := 0.0
	for at in range(from, to):
		highest = maxf(highest, speeds[at])
	return highest

func _first_at_least(speeds: PackedFloat64Array, speed: float) -> int:
	for at in range(_pressed_at + 1, speeds.size()):
		if speeds[at] >= speed:
			return at
	return -1

func _last_above(speeds: PackedFloat64Array, speed: float) -> int:
	for at in range(speeds.size() - 1, _pressed_at, -1):
		if speeds[at] > speed:
			return at
	return _pressed_at

## The share of pictures at steady speed that show nothing new (%).
func _still_pictures(motion: String, was_a_tap: bool) -> int:
	if was_a_tap:
		return -1
	var still := 0
	var from := maxi(_pressed_at, _released_at - roundi(STEADY_S / _dt)) + 1
	var usual := _moved(motion, from, _released_at) / maxf(_released_at - from, 1.0)
	for at in range(from, _released_at + 1):
		if _moved(motion, at - 1, at) < usual * 0.1:
			still += 1
	return roundi(100.0 * still / (_released_at + 1 - from))
