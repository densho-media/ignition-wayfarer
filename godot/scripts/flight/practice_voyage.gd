class_name WfPracticeVoyage
extends WfVoyage
## The practice ship of the exercises on distance and speed (#253): the real flight model with a clock that runs at the exercise's own pace, a
## burn that ends when it was asked to, and a way to stand at a destination without the trip there.

const EXERCISE_PATHS := ["res://generated/wf_flight_exercises_v1.json", "res://../data/simulations/wf_flight_exercises_v1.json"]

const SHORT_OF_AN_EMPTY_POINT_M := 1000.0

var pace := 1.0
var burn_ends_t := INF

static func load_exercises() -> Dictionary:
	for path: String in EXERCISE_PATHS:
		var file: String = ProjectSettings.globalize_path("res://").path_join(path.trim_prefix("res://")) if path.contains("..") else path
		if FileAccess.file_exists(file):
			var read = JSON.parse_string(FileAccess.get_file_as_string(file))
			if read is Dictionary:
				return read
	return {}

## Flies from the berth to where the ship points along its course and the main engine may light.
func fly_to_the_ignition(id: String) -> void:
	command_helm("go", id)
	while phase != "LOST" and not (phase == "TURN" and t >= turn_t1):
		step()
	met = t

func stand_at(id: String) -> void:
	reset()
	if id == port:
		return
	target = id
	var there := destination_place(id, t)
	var orbit := _arrival_orbit(destinations[id], there, _unit3(PackedFloat64Array([there[0] - s[0], there[1] - s[1], there[2] - s[2]])))
	arrive_at = orbit["at"]
	arrive_along = orbit["along"]
	s = arrival_goal(t).slice(0, 6) + PackedFloat64Array([s[6], 0.0, 0.0])
	if destinations[id]["kind"] == "POINT":
		for i in 3:
			s[i] -= SHORT_OF_AN_EMPTY_POINT_M * arrive_at[i]
	prev_s = s.duplicate()
	target = ""
	port = id
	phase = "PORT"
	_hold_bow(arrive_along)

func _burn() -> void:
	if t >= burn_ends_t:
		mode = "HAND"
		throttle = 0.0
		_hold_bow(last_dir)
		_enter("HAND")
		return
	super()
	if phase == "BURN":
		_event_t = burn_ends_t

func warp() -> float:
	return pace

func shows_a_scene() -> bool:
	return false

func light_time_to_earth_s() -> float:
	var way := rel_body("EARTH", sample())
	return _length3(way[0], way[1], way[2]) / c_light

func from_sun_m() -> float:
	var here: Array = sample()["r"]
	return _length3(here[0], here[1], here[2])
