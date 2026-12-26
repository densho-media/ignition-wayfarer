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

## WfVoyage._leg works the same place out with single numbers, for speed: the arrival point stands on the near side of the body, off the line of approach, on the side the Sun lights; the orbit carries the ship onward past the body.
func _arrival_orbit(d: Dictionary, body: PackedFloat64Array, ahead: PackedFloat64Array) -> Dictionary:
	if d["kind"] == "POINT":
		return {"at": ahead, "along": ahead, "speed_m_s": 0.0}
	var sunward := PackedFloat64Array([-body[0], -body[1], -body[2]])
	var on := _dot(sunward, ahead)
	var side := _unit3(PackedFloat64Array([sunward[0] - on * ahead[0], sunward[1] - on * ahead[1], sunward[2] - on * ahead[2]]))
	var off := deg_to_rad(float(guidance["arrival_off_axis_deg"]))
	var at := PackedFloat64Array([0.0, 0.0, 0.0])
	var along := PackedFloat64Array([0.0, 0.0, 0.0])
	for i in 3:
		at[i] = sin(off) * side[i] - cos(off) * ahead[i]
		along[i] = cos(off) * side[i] + sin(off) * ahead[i]
	var gm := float(sc["gm_m3_s2"].get(d["body"], 0.0))
	return {"at": at, "along": along, "speed_m_s": sqrt(gm / float(d["radius_m"])) if d["kind"] == "ORBIT" else 0.0}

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
