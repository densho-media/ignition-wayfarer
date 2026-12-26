class_name WfReturnExercise
extends WfFlightExercise
## Propellant to come home (#253): the visitor chooses how fast the ship flies out to the Oort region, and the rocket equation decides how,
## and whether, it comes back (src/wayfarer/flight_exercises.py). The years pass in a time-lapse whose stages last as long as they are worth
## seeing.

const LASTS_S := {"faster": 2.2, "coast": 2.6, "slower": 2.2, "stay": 1.4}
const TURNS_IN_THE_COAST_FROM := 0.55
const SEEN_FROM_YAW := 2.35
const SEEN_FROM_PITCH := 0.28

var _start := PackedFloat64Array()
var _far := PackedFloat64Array()

func _options() -> int:
	return (numbers["trips"] as Array).size()

func _first_option() -> int:
	return 1

func _trip(which := option) -> Dictionary:
	return numbers["trips"][which]

func _get_ready() -> void:
	if _start.is_empty():
		_start = PackedFloat64Array(voyage.sample()["r"])
		voyage.stand_at(numbers["destination"])
		_far = PackedFloat64Array(voyage.sample()["r"])

func shows_the_map() -> bool:
	return false

func _run_begins() -> void:
	_helm.view.keep_with_visitor()
	_helm.yaw = SEEN_FROM_YAW
	_helm.pitch = SEEN_FROM_PITCH
	_helm.view.cut()

func _comes_home() -> bool:
	return _trip()["home"] != null

func _stages() -> Array:
	return ["out faster", "out coast", "out slower", "out stay"] + (["home faster", "home coast", "home slower"] if _comes_home() else [])

func _run_lasts_s() -> float:
	return _stages().reduce(func(sum, stage): return sum + LASTS_S[stage.get_slice(" ", 1)], 0.0)

func _outcome() -> Dictionary:
	return {}

## The moment of the time-lapse: the stage, its share, and what the ship has done by then.
func now() -> Dictionary:
	var left_s := run_s
	var passed_s := 0.0
	for stage: String in _stages():
		var way: Dictionary = _trip()[stage.get_slice(" ", 0)]
		var part := stage.get_slice(" ", 1)
		var lasts_s: float = LASTS_S[part]
		if left_s < lasts_s or stage == _stages().back():
			var share := clampf(left_s / lasts_s, 0.0, 1.0)
			return _within(way, part, share).merged({"stage": stage, "share": share, "passed_s": passed_s + share * float(way.get(part + "_s", 0.0))})
		left_s -= lasts_s
		passed_s += float(way.get(part + "_s", 0.0))
	return {}

static func _within(way: Dictionary, part: String, share: float) -> Dictionary:
	var up := float(way["faster_share"])
	var down := float(way["slower_share"])
	var speed := float(way["speed_share_of_c"])
	match part:
		"faster": return {"along": up * share * share, "speed": speed * share, "mass_kg": lerpf(way["start_kg"], way["cruising_kg"], share)}
		"coast": return {"along": lerpf(up, 1.0 - down, share), "speed": speed, "mass_kg": way["cruising_kg"]}
		"slower": return {"along": 1.0 - down * pow(1.0 - share, 2.0), "speed": speed * (1.0 - share), "mass_kg": lerpf(way["cruising_kg"], way["stopped_kg"], share)}
	return {"along": 1.0, "speed": 0.0, "mass_kg": way["stopped_kg"]}

func engine_share() -> float:
	return 1.0 if beat == "run" and now()["stage"].get_slice(" ", 1) in ["faster", "slower"] else 0.0

func refresh() -> void:
	super()
	_helm.solar.override_sample = _seen_now()
	_helm.solar.names.marks = []

func _seen_now() -> Dictionary:
	var out := WfVoyage._unit3(WfCelestialStates.between(_start, _far))
	var back := PackedFloat64Array([-out[0], -out[1], -out[2]])
	if beat != "run":
		return {"t": voyage.met, "r": Array(_far if beat == "result" and not _comes_home() else _start), "bow": out}
	var at := now()
	var homeward: bool = at["stage"].begins_with("home")
	var share: float = 1.0 - at["along"] if homeward else at["along"]
	var place := [0, 1, 2].map(func(i): return lerpf(_start[i], _far[i], share))
	return {"t": voyage.met, "r": place, "bow": _bow(at, back if homeward else out, out if homeward else back)}

## The ship turns round while it coasts; stopped far out, its bow already points home.
func _bow(at: Dictionary, ahead: PackedFloat64Array, astern: PackedFloat64Array) -> PackedFloat64Array:
	match (at["stage"] as String).get_slice(" ", 1):
		"faster": return ahead
		"coast":
			var turned := smoothstep(TURNS_IN_THE_COAST_FROM, 1.0, at["share"])
			return WfVoyage._turned(ahead, astern, roundf(turned) if _calm else turned)
	return astern

func _tank_share(mass_kg: float) -> float:
	var ship: Dictionary = voyage.sc["ship"]
	return maxf(0.0, (mass_kg - float(ship["dry_kg"])) / (float(ship["m0_kg"]) - float(ship["dry_kg"])))

static func _of_light(share_of_c: float) -> String:
	return "%.1f %%" % (share_of_c * 100.0)

func _speed(which := option) -> String:
	return _of_light(_trip(which)["out"]["speed_share_of_c"])

func _card_ask() -> Dictionary:
	return {"words": "%s AU out to the Oort region, a stop there, and home again on the same tanks. How fast do we fly out? Set now: %s of light speed." % [grouped(numbers["distance_au"]), _speed()],
		"use": "Fly the years", "ops": "Other speed", "bars": _bars_of_the_tries(), "certainty": "A time-lapse. The engine burns four times: to go, to stop, to go home, to stop."}

const SAID := {"out faster": "The engine lights to leave.", "out coast": "Engine off. The ship coasts, then turns round to stop.", "out slower": "The same engine stops the ship.",
	"out stay": "Stopped, far from everything.", "home faster": "A third burn, for home.", "home coast": "Coasting home, and turning round once more.", "home slower": "The last burn stops the ship at home."}

func _card_run() -> Dictionary:
	var at := now()
	return {"words": "%s %.1f years since we left." % [SAID[at["stage"]], at["passed_s"] / (365.25 * WfVoyage.DAY_S)], "use": "Skip ahead",
		"bars": [["Speed", at["speed"] / _fastest(), _of_light(at["speed"]), -1.0], ["Propellant", _tank_share(at["mass_kg"]), "%d %%" % roundi(_tank_share(at["mass_kg"]) * 100.0), -1.0]]}

func _fastest() -> float:
	return float((numbers["trips"] as Array).back()["out"]["speed_share_of_c"])

func _card_result() -> Dictionary:
	return super().merged({"certainty": "Rocket equation with this ship's masses. Target: no engine has shown such an exhaust speed. Left out: any reserve, food, wear and dust."})

func _result_words() -> String:
	var trip := _trip(int(_this_try()["option"]))
	var said := "At %s of light speed" % _speed(int(_this_try()["option"]))
	if trip["home"] == null:
		return said + " the ship gets there first, and then its tanks are empty. There is no way home."
	var home := float(trip["home"]["speed_share_of_c"])
	if home < float(trip["out"]["speed_share_of_c"]) * 0.99:
		return said + " the trip out is fast, but the rest of the propellant brings us home at only %s. %.1f years in all, and the tanks are empty." % [_of_light(home), trip["years"]]
	if float(trip["left_share"]) > 0.0:
		return said + " we are home after %.1f years, with %d %% of the propellant left for whatever goes wrong." % [trip["years"], roundi(float(trip["left_share"]) * 100.0)]
	return said + " we are home after %.1f years, on the last of the propellant. On paper it closes, but nothing is left for a mistake." % trip["years"]

func _bar(did: Dictionary) -> Array:
	var trip := _trip(int(did["option"]))
	if trip["home"] == null:
		return [_speed(int(did["option"])), 1.0, "no way home", 0.0]
	var left := roundi(float(trip["left_share"]) * 100.0)
	return [_speed(int(did["option"])), float(trip["years"]) / _longest_years(), "%.1f years, %s" % [trip["years"], "%d %% left" % left if left > 0 else "tanks empty"], -1.0]

func _longest_years() -> float:
	return (numbers["trips"] as Array).reduce(func(most, trip): return maxf(most, trip["years"]) if trip["years"] != null else most, 0.0)

func _readings() -> Array:
	var seen := _seen_now()
	return ["The Sun is %s away" % WfFlightModel.dist_text(WfVoyage._length3(seen["r"][0], seen["r"][1], seen["r"][2]))]
