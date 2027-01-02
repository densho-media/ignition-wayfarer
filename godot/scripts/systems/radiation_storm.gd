class_name WfRadiationStorm
extends RefCounted
## A great solar storm, place by place (src/wayfarer/radiation_storm.py): the runtime copy. It adds up what a person gets on the way from place to
## place and offers nothing unless it reproduces the packaged checkpoints. The storm practice (#457, excursion/storm) shows it.

const FILE := "res://generated/wf_radiation_storm.json"
const ORGANS := ["marrow", "skin"]

var p := {}
var storm := {}
var where := {}                         # the ship's distance from the Sun, one of p.distance.places
var hours_after_light := 0.0
var got_msv := {}                       # {organ: [least, most]}

static func load_package(storm_code: String, place_in_space: String, path := FILE) -> WfRadiationStorm:
	if not FileAccess.file_exists(path):
		return null
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not doc["params"]["storms"].has(storm_code) or not doc["params"]["distance"]["places"].has(place_in_space):
		return null
	var model := WfRadiationStorm.new()
	model.p = doc["params"]
	model.storm = model.p["storms"][storm_code]
	model.where = model.p["distance"]["places"][place_in_space]
	if not model._reproduces(doc["checkpoints"][storm_code][place_in_space], float(doc["tolerance"])):
		push_error("RADIATION STORM: the model does not reproduce its reference")
		return null
	model.begin()
	return model

func begin() -> void:
	hours_after_light = 0.0
	got_msv = {}
	for organ in ORGANS:
		got_msv[organ] = [0.0, 0.0]

func _reproduces(checkpoints: Array, tolerance: float) -> bool:
	begin()
	for point in checkpoints:
		stay(point["place"], float(point["hours"]))
		for organ in ORGANS:
			for end in 2:
				var wanted := float(point[organ][end])
				if absf(float(got_msv[organ][end]) - wanted) > tolerance * maxf(wanted, 1.0):
					return false
	return true

## Share of one burst that has arrived so many hours after the first flare was seen.
func dose_share(burst: Dictionary, at_h: float) -> float:
	var arrived_for_h := at_h - float(burst["after_h"]) - float(where["first_protons_after_light_h"])
	if arrived_for_h <= 0.0:
		return 0.0
	var stretched_h := float(burst["scale_h"]) * pow(float(where["au"]), float(p["distance"]["course_stretches_as_power"]))
	return 1.0 - exp(-pow(arrived_for_h / stretched_h, float(burst["shape"])))

## Any time in one place in one go: stays add up, in whatever pieces the time is cut.
func stay(place: String, hours: float) -> void:
	var until_h := hours_after_light + hours
	var powers: Array = p["distance"]["fluence_falls_as_power"]
	var weaker := [pow(float(where["au"]), -float(powers[1])), pow(float(where["au"]), -float(powers[0]))]
	for i in (storm["bursts"] as Array).size():
		var share := dose_share(storm["bursts"][i], until_h) - dose_share(storm["bursts"][i], hours_after_light)
		for organ in ORGANS:
			for end in 2:
				got_msv[organ][end] += weaker[end] * share * float(storm["msv"][place][organ][i][end])
	hours_after_light = until_h

func hours_until_first_protons() -> float:
	return maxf(float(where["first_protons_after_light_h"]) - hours_after_light, 0.0)
