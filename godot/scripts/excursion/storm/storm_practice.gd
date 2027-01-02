class_name WfStormPractice
extends RefCounted
## The practice of a radiation storm (#457): a warning wherever the visitor is, the way to the refuge, what stays on, the door, and the dose.
## It runs as an assignment on the set-aside practice ship and is switched on by --with-storm-practice. Time on the way is the ship's own;
## the days behind the door pass quickly. PROTOTYPE, SIMULATION_ONLY.

const PART := "storm-practice"
const GROUP := "storm"
const PACKAGE := "res://generated/wf_storm_practice.json"
const REFUGE := "REFUGE"
const KEPT_AS := "storm"

const WARNING := "warning"
const ON_THE_WAY := "way"
const SHELTERED := "sheltered"
const OVER := "over"

const WHY := "The storm's protons need minutes to hours to reach the ship and go on for days. Nothing outside stops them. The refuge lies in the middle of the ship, behind water, food and tanks."
const CERTAINTY := "Measured: the great storm of August 1972, taken as if the ship were near the Earth. Estimate: the shielding, so every dose is a span from least to most. Open: where the ring's water lies, which makes its span so wide. Training only."
const ASKS := "Reach the refuge before the protons do."

const STARTS := [
	{"id": "storm-ring-a", "title": "Ring A", "place": "ring", "icon": "walk", "at": "ring_a", "perspective": "interior"},
	{"id": "storm-ring-b", "title": "Ring B", "place": "ring", "icon": "walk", "at": "ring_b", "perspective": "interior"},
	{"id": "storm-spine", "title": "The spine", "place": "spine", "icon": "float", "at": "spine", "perspective": "interior"},
	{"id": "storm-helm", "title": "The helm room", "place": "helm", "icon": "helm", "at": "helm_room", "perspective": "interior"},
	{"id": "storm-outside", "title": "Outside", "place": "outside", "icon": "outside", "at": "RINGS", "perspective": "exterior"}]

const LOADS := [
	{"id": "air", "title": "Air and cooling", "icon": "leaf", "without_it": "The air goes stale"},
	{"id": "tanks", "title": "Cold for the tanks", "icon": "cold", "without_it": "The fuel boils away"},
	{"id": "spin", "title": "Turning rings", "icon": "again", "without_it": "The rings would stop"},
	{"id": "garden", "title": "Garden lamps", "icon": "sunlight", "without_it": "Plants can rest in the dark"},
	{"id": "work", "title": "Kitchen, workshop", "icon": "workshop", "without_it": "Nobody is there"}]

static var _package := {}
static var _storm: WfRadiationStorm = null
static var _others := {}                 # place -> the model of somebody who stays there all the time
static var _counted := {}                # the state whose stays the model has added up

static func on() -> bool:
	return WfTrial.on(PART) and not package().is_empty()

static func package() -> Dictionary:
	if _package.is_empty() and FileAccess.file_exists(PACKAGE):
		_package = JSON.parse_string(FileAccess.get_file_as_string(PACKAGE))
	return _package

static func of(id: String) -> Dictionary:
	if not on():
		return {}
	for start in STARTS:
		if start["id"] == id:
			return start.merged({"group": GROUP, "title": "A radiation storm", "asks": ASKS, "why": WHY, "certainty": CERTAINTY}, true)
	return {}

static func under_way() -> bool:
	return WfAssignments.group() == GROUP

## The practice leads through two scenes: these acts belong to its way instead of leading off it.
static func is_on_the_way(act_or_scene: String) -> bool:
	return under_way() and beat() == ON_THE_WAY and act_or_scene in ["evaops.exit", "interior"]

# Where it begins ----------------------------------------------------------------------------------------------------------------------------

static func start_where_the_visitor_is() -> String:
	return _start_of(WfSession.assignments["free"] if WfSession.assignments.has("free") else WfSession.visit())

static func _start_of(visit: Dictionary) -> String:
	if visit["perspective"] != "interior":
		return "storm-outside" if visit["perspective"] == "exterior" else "storm-helm"
	match str(visit["walk"].get("on", "RING_A")):
		"RING_A", "ACCESS_A": return "storm-ring-a"
		"RING_B", "ACCESS_B": return "storm-ring-b"
		"HELM": return "storm-helm"
	return "storm-spine"

static func practice_visit(id: String) -> Dictionary:
	var own: Dictionary = WfSession.assignments["free"]
	var kept := {"habitat": {WfMapGoal.KEPT_AS: REFUGE, "engineer": {"done": {}, "met": true}}}
	if id == "storm-outside":
		kept["spacewalk"] = {"at": own["spacewalk"]["at"] if _start_of(own) == id and own["spacewalk"].has("at") else _beside_the_rings()}
	elif _start_of(own) == id and not own["walk"].is_empty() and own["perspective"] == "interior":
		kept["walk"] = own["walk"]
	else:
		kept["walk"] = _usual_place(id)
	return kept

static func _usual_place(id: String) -> Dictionary:
	match id:
		"storm-helm": return {"on": "HELM"}
		"storm-spine": return {"on": "RAIL", "s": _rail_s_at(float(package()["starts_at"][id]))}
	var at: Vector3 = WfShipPlaces.by_id(package()["starts_at"][id])["p"]
	return {"on": WfShipPlaces.by_id(package()["starts_at"][id])["zone"], "at": [at.x, at.y, at.z], "heading": [0.0, at.z, -at.y]}

static func _rail_s_at(x_m: float) -> float:
	var end: Dictionary = WfShipPlan.of_the_ship().stages["boarding"]["line"][-1]
	return float(end["s_m"]) - absf(x_m - float(end["p"][0]))

static func _beside_the_rings() -> Dictionary:
	var stop := WfShipPlaces.by_id(package()["starts_at"]["storm-outside"])
	var at: Vector3 = stop["p"]
	var facing := Basis.looking_at(stop["look"] - at, Vector3.UP).get_rotation_quaternion()
	var pack := WfEvaPkg.load_package()
	return {"p": [at.x, at.y, at.z], "q": [facing.x, facing.y, facing.z, facing.w],
		"gas_kg": float(pack["backpack"]["gas"]["usable_kg"]), "reserve_kg": float(pack["suit"]["reserve"]["usable_kg"])}

# What has happened so far -------------------------------------------------------------------------------------------------------------------

static func begin() -> void:
	_others = {}
	WfSession.assignments[KEPT_AS] = {"beat": WARNING, "stays": [], "asleep": []}

static func state() -> Dictionary:
	return WfSession.assignments.get(KEPT_AS, {})

static func fits(kept) -> bool:
	return kept is Dictionary and kept.get("beat") in [WARNING, ON_THE_WAY, SHELTERED, OVER] and kept.get("asleep") is Array \
		and (kept["beat"] in [WARNING, ON_THE_WAY] or kept.get("shut_at_h") is float) and kept.get("stays") is Array \
		and kept["stays"].all(func(stay): return stay is Array and stay.size() == 2 and stay[0] is String and stay[1] is float)

static func beat() -> String:
	return state().get("beat", "")

static func go() -> void:
	state()["beat"] = ON_THE_WAY

static func spend(place: String, hours: float) -> void:
	storm().stay(place, hours)
	var stays: Array = state()["stays"]
	if stays.is_empty() or stays[-1][0] != place:
		stays.append([place, 0.0])
	stays[-1][1] += hours

static func finish_the_work_first() -> void:
	spend(of(WfAssignments.under_way())["place"], float(package()["late_h"]))
	go()

static func came_late() -> bool:
	return float(state().get("shut_at_h", 0.0)) > float(storm().where["first_protons_after_light_h"])

static func is_late() -> bool:
	return storm().hours_until_first_protons() <= 0.0

static func sheltered_h() -> float:
	return maxf(storm().hours_after_light - float(state().get("shut_at_h", 0.0)), 0.0)

static func hours_left() -> float:
	return lasts_h() - sheltered_h()

static func shut_the_door() -> void:
	state()["beat"] = SHELTERED
	state()["shut_at_h"] = storm().hours_after_light

static func end_the_storm() -> void:
	state()["beat"] = OVER
	WfAssignments.finish(result_words())

static func share_of_the_warning_left() -> float:
	return storm().hours_until_first_protons() / float(storm().where["first_protons_after_light_h"])

## The model of the visitor's own dose: every stay so far, added up again after a reload.
static func storm() -> WfRadiationStorm:
	if _storm == null or not is_same(_counted, state()):
		_storm = WfRadiationStorm.load_package(package()["storm"], package()["place_in_space"])
		_counted = state()
		for stay in state().get("stays", []):
			_storm.stay(stay[0], stay[1])
	return _storm

static func own_dose_msv() -> Array:
	return storm().got_msv["marrow"]

## Somebody who stayed in one place from the first light of the flare until now.
static func dose_at_msv(place: String) -> Array:
	var now_h := storm().hours_after_light
	if not _others.has(place) or _others[place].hours_after_light > now_h:
		_others[place] = WfRadiationStorm.load_package(package()["storm"], package()["place_in_space"])
	_others[place].stay(place, now_h - _others[place].hours_after_light)
	return _others[place].got_msv["marrow"]

static func limit_msv() -> float:
	return float(storm().p["limits"]["one_storm_msv"])

static func lasts_h() -> float:
	return float(package()["lasts_h"])

# What stays on ------------------------------------------------------------------------------------------------------------------------------

static func is_asleep(load_id: String) -> bool:
	return load_id in state()["asleep"]

static func switch_load(load_id: String) -> void:
	if is_asleep(load_id):
		state()["asleep"].erase(load_id)
	else:
		state()["asleep"].append(load_id)

static func has_to_run(load_id: String) -> bool:
	return package()["has_to_run"][load_id]

static func missing() -> Array:
	return LOADS.filter(func(load): return has_to_run(load["id"]) and is_asleep(load["id"]))

static func runs_for_nobody() -> Array:
	return LOADS.filter(func(load): return not has_to_run(load["id"]) and not is_asleep(load["id"]))

# Words --------------------------------------------------------------------------------------------------------------------------------------

static func minutes_left() -> int:
	return maxi(floori(storm().hours_until_first_protons() * 60.0), 1)

static func time_words() -> String:
	return "The storm is here" if is_late() else "%d min until the storm" % minutes_left()

static func _time_words(hours: float) -> String:
	return "%d minutes" % roundi(hours * 60.0) if hours < 1.0 else "%.1f hours" % hours

static func span_words(msv: Array) -> String:
	return "%s to %s mSv" % [_number(msv[0]), _number(msv[1])]

static func _number(msv: float) -> String:
	var whole := roundi(msv if msv < 100.0 else snappedf(msv, 10.0))
	return str(whole) if whole < 1000 else "%d,%03d" % [whole / 1000, whole % 1000]

static func result_words() -> String:
	var own := own_dose_msv()
	var a_year_msv := float(storm().p["limits"]["earth_year_msv"])
	var years := [roundi(own[0] / a_year_msv), roundi(own[1] / a_year_msv)]
	return "%s You got %s, as much as %d to %d years on Earth give." % [
		"You were behind the door before the storm came." if not came_late() else "The door shut %s after the flare." % _time_words(float(state()["shut_at_h"])), span_words(own), years[0], years[1]]

static func goal_line() -> String:
	return "%s · %s" % [{WARNING: "Radiation storm", ON_THE_WAY: "To the refuge", SHELTERED: "In the refuge", OVER: "The storm is over"}[beat()], time_words() if beat() in [WARNING, ON_THE_WAY] else "door shut"]
