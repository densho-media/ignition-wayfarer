extends WfSenseRoom
## Robocrat dock: say hello to somebody who docks instead of sleeping, ask them and the ship's computer the same things, and lend a hand with a new
## arm. The Robocrat has no name and tells no story; its body is a placeholder until the makers of the world choose one.

const ASKED := [
	["Wake me every hour", "clock", "Done.", "No. You need sleep."],
	["Forget yesterday", "close", "Deleted.", "No. That day is mine."],
	["What do you want?", "why", "No wish found.", "To play that song right."],
]
const TURNS_PER_S := 1.6
const TURNS_AT_MOST_RAD := 1.1
const SEES_VISITORS_WITHIN_M := 3.2
const EYES := Color(0.55, 1.0, 0.86)

var asked := {}
var talk := -1                          # the question on the table
var arm_on := 0.0
var _head: Array[MeshInstance3D] = []
var _rest: Array[Transform3D] = []
var _neck: Vector3
var _turned_rad := 0.0
var _alive: WfSenseAlive

func _init() -> void:
	super()
	name = "Robocrat dock"
	icon = "plug"
	pack = "RB_DOCK_ROOM"
	stands_at = "Dock"
	reach_m = 1.95

func first_beat() -> String:
	return "docked"

func furnish() -> void:
	for family in ["Robocrat_Head", "Robocrat_Eyes"]:
		var part: MeshInstance3D = stage.part_of.call(family)
		_head.append(part)
		_rest.append(stage.global_transform.affine_inverse() * part.global_transform)
	_neck = stage.middle_of(_head[0])
	_head[1].material_override = WfShipPaint.glowing(EYES, 1.4, 0.3)
	stage.tree_exiting.connect(func(): _head[1].material_override = null)
	_alive = WfSenseAlive.new(turn_the_head)
	stage.add_child(_alive)

## The head follows whoever stands near, so the visitor is seen before a word is said; it keeps still for reduced motion.
func turn_the_head(dt: float) -> void:
	var visitor := stage.eye_in_the_room() - _neck
	var near := visitor.length() < SEES_VISITORS_WITHIN_M and not WfMachineLook.is_calm()
	var wanted := clampf(atan2(visitor.z, -visitor.x), -TURNS_AT_MOST_RAD, TURNS_AT_MOST_RAD) if near else 0.0
	var turned_now := move_toward(_turned_rad, wanted, TURNS_PER_S * dt)
	if turned_now == _turned_rad:
		return
	_turned_rad = turned_now
	var turn := Transform3D(Basis(Vector3.UP, _turned_rad), Vector3.ZERO)
	var about_the_neck := Transform3D(Basis.IDENTITY, _neck) * turn * Transform3D(Basis.IDENTITY, -_neck)
	for i in _head.size():
		_head[i].global_transform = stage.global_transform * about_the_neck * _rest[i]

func turned_rad() -> float:
	return _turned_rad

func shown() -> Dictionary:
	match beat:
		"docked":
			return {"head": name, "said": "Power in, heat out. It docks instead of sleeping, and it is awake.", "picture": WfSenseDockPicture.new(self), "choices": [main_choice("Say hello", "voice", go_to.bind("talk"))]}
		"talk":
			return {"head": "Ask them both", "said": "The ship's computer and the Robocrat hear the same words.", "picture": WfSenseTalkPicture.new(self), "choices": range(ASKED.size()).map(_question) + _after_all()}
		"arm":
			return {"head": "Lend a hand", "said": "The old arm is worn. Hold the new one steady.", "picture": WfSenseDockPicture.new(self), "choices": [main_choice("Put it on", "part_in", put_on)]}
	return {"head": "New arm, same person", "said": "“Thank you. I play better already.” The computer is a tool. A Robocrat is a person.", "picture": WfSenseDockPicture.new(self), "choices": [main_choice("Goodbye", "leave", say_goodbye)]}

func _question(i: int) -> Array:
	var tone := WfMenuPlace.Tone.ON if i == _next() else WfMenuPlace.Tone.PLAIN
	return choice(("✓ " if asked.has(i) else "") + ASKED[i][0], ASKED[i][1], ask.bind(i), tone)

func _next() -> int:
	return range(ASKED.size()).filter(func(i): return not asked.has(i)).reduce(func(first, i): return mini(first, i), ASKED.size())

func _after_all() -> Array:
	return [main_choice("It asks you something", "hands", go_to.bind("arm"))] if asked.size() == ASKED.size() else []

func ask(i: int) -> void:
	talk = i
	asked[i] = true
	turned.emit()

func put_on() -> void:
	arm_on = 1.0 if WfMachineLook.is_calm() else 0.0
	go_to("same")

func say_goodbye() -> void:
	asked.clear()
	talk = -1
	leaves.emit()

func step(dt: float) -> void:
	if beat == "same":
		arm_on = minf(arm_on + dt, 1.0)
